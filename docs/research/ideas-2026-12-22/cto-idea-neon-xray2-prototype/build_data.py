#!/usr/bin/env python3
"""Build static real-data shards for the Text X-Ray + Atlas + Practice prototype.

Reads directly from canonical project sources (never invents Ukrainian, never
uses Russian sources or SUM-11):
  - registry/lexicon/heritage_pairs.yaml
  - scripts/lexicon/calque_corrections.py
  - site/src/data/lexicon-browse-meta.json (usageSources, #9603)
  - data/atlas.db
  - data/vesum.db
  - data/sources.db (ulif_forms, puls_cefr, grinchenko, style_guide)
  - data/movne_pytannya.db (not_russianism verdicts)
  - data/ua-gec/ (grammarly/ua-gec, CC BY 4.0)

Emits separate JSON shards under ./data/ (fetched over HTTP just like the live
site) plus ./data/offline-mirror.js as a file:// fallback when a browser opens
index.html directly from disk.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sqlite3
import subprocess
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

PROTO_DIR = Path(__file__).resolve().parent
REPO_ROOT = PROTO_DIR.parents[3]
DATA_OUT = PROTO_DIR / "data"

ANN_RE = re.compile(r"\{([^{}]*?)=>([^{}]*?):::error_type=([^{}]*?)\}")
WORD_RE = re.compile(r"[А-ЩЬЮЯЄІЇҐа-щьюяєіїґ]+(?:[-'’ʼ][А-ЩЬЮЯЄІЇҐа-щьюяєіїґ]+)*")
VOWELS = "аеєиіїоуюяАЕЄИІЇОУЮЯ"
ACUTE = "\u0301"
FORBIDDEN_RE = re.compile(r"сум-11|sum-11|sum11", re.IGNORECASE)


def find_common_repo_root() -> Path:
    """Resolve the repository root (handling git worktrees without host paths)."""
    try:
        common = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "--git-common-dir"],
            text=True,
        ).strip()
        common_path = Path(common)
        if not common_path.is_absolute():
            common_path = (REPO_ROOT / common_path).resolve()
        if common_path.name == ".git":
            return common_path.parent
    except Exception:
        pass
    return REPO_ROOT


def resolve_data_file(rel: str, data_root: Path | None) -> Path:
    candidates = []
    if data_root is not None:
        candidates.append(data_root / rel)
    candidates.append(REPO_ROOT / "data" / rel)
    common = find_common_repo_root()
    if common != REPO_ROOT:
        candidates.append(common / "data" / rel)
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(f"Required project data not found for data/{rel}")


def resolve_sources_and_vesum(data_root: Path | None) -> tuple[Path, Path]:
    try:
        from lu_machinery.storage.topology import resolve_store

        src = resolve_store("sources", REPO_ROOT)
        ves = resolve_store("vesum", REPO_ROOT)
        if hasattr(src, "path") and hasattr(ves, "path"):
            return Path(src.path), Path(ves.path)
    except Exception:
        pass
    return resolve_data_file("sources.db", data_root), resolve_data_file("vesum.db", data_root)


def open_ro(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def git_read_text(rel_path: str) -> str:
    local = REPO_ROOT / rel_path
    if local.exists():
        return local.read_text(encoding="utf-8")
    return subprocess.check_output(["git", "-C", str(REPO_ROOT), "show", f"HEAD:{rel_path}"], text=True)


def norm_key(word: str) -> str:
    return (
        word.replace(ACUTE, "")
        .replace("\u0300", "")
        .replace("’", "'")
        .replace("ʼ", "'")
        .replace("`", "'")
        .strip()
        .lower()
    )


def strip_stress(text: str) -> str:
    return text.replace(ACUTE, "").replace("\u0300", "")


def vowel_index_from_stressed(stressed: str) -> int | None:
    """Return 0-based vowel index matching PracticeStress.tsx."""
    if ACUTE not in stressed:
        return None
    v_idx = -1
    for i, ch in enumerate(stressed):
        if ch in VOWELS:
            v_idx += 1
            if i + 1 < len(stressed) and stressed[i + 1] == ACUTE:
                return v_idx
    return None


def parse_ua_gec_paragraph(raw: str) -> tuple[str, str, list[dict[str, Any]]]:
    src_parts: list[str] = []
    tgt_parts: list[str] = []
    anns: list[dict[str, Any]] = []
    last = 0
    s_pos = 0
    t_pos = 0
    for m in ANN_RE.finditer(raw):
        prefix = raw[last : m.start()]
        src_parts.append(prefix)
        tgt_parts.append(prefix)
        s_pos += len(prefix)
        t_pos += len(prefix)
        err, cor, tag = m.group(1), m.group(2), m.group(3).strip()
        anns.append(
            {
                "error": err,
                "correction": cor,
                "errorType": tag,
                "start": s_pos,
                "end": s_pos + len(err),
                "targetStart": t_pos,
                "targetEnd": t_pos + len(cor),
            }
        )
        src_parts.append(err)
        tgt_parts.append(cor)
        s_pos += len(err)
        t_pos += len(cor)
        last = m.end()
    src_parts.append(raw[last:])
    tgt_parts.append(raw[last:])
    return "".join(src_parts), "".join(tgt_parts), anns


# Curated, verified, non-sensitive, human-written UA-GEC exercise specifications.
# Every passage is loaded verbatim from data/ua-gec/ at build time.
EXERCISE_SPECS: list[dict[str, Any]] = [
    {
        "id": "uagec-a2-travel-0000",
        "level": "A2",
        "titleUk": "Подорожі містами й країнами",
        "topicUk": "Подорожі та досвід",
        "focusTags": ["case", "calque"],
        "layer": "gec-only",
        "partition": "train",
        "docId": "0000",
        "annotatorId": "1",
        "paraIndex": 16,
        "dualAnnotatorConfirmed": True,
        "targets": [
            {
                "annIndices": [0],
                "acceptedFixes": ["іншими містами"],
                "ruleId": None,
                "categoryUk": "Відмінок і керування (G/Case)",
                "explanationUk": "Після дієслова «подорожувати» українська вимагає орудного відмінка без прийменника «по»: подорожувати іншими містами (підтверджено обома редакторами UA-GEC).",
                "practiceLemmas": ["місто", "подорожувати"],
            },
            {
                "annIndices": [1],
                "acceptedFixes": ["країнами"],
                "ruleId": None,
                "categoryUk": "Відмінок (G/Case)",
                "explanationUk": "Однорідний член речення узгоджується в орудному відмінку: «іншими містами та країнами».",
                "practiceLemmas": ["країна"],
            },
        ],
    },
    {
        "id": "uagec-a2-observatory-0350",
        "level": "A2",
        "titleUk": "Обсерваторія «Липневий ранок»",
        "topicUk": "Наука в Україні",
        "focusTags": ["case", "spelling"],
        "layer": "gec-only",
        "partition": "train",
        "docId": "0350",
        "annotatorId": "1",
        "paraIndex": 1,
        "dualAnnotatorConfirmed": False,
        "targets": [
            {
                "annIndices": [0],
                "acceptedFixes": ["уже"],
                "ruleId": None,
                "categoryUk": "Милозвучність (Правопис 2019, § 20)",
                "explanationUk": "Після паузи (коми) та приголосного перед наступним приголосним уживаємо «уже» замість «вже».",
                "practiceLemmas": ["уже"],
            },
            {
                "annIndices": [1],
                "acceptedFixes": ["світу"],
                "ruleId": None,
                "categoryUk": "Родовий відмінок (G/Case)",
                "explanationUk": "У конструкції «топ-20 обсерваторій світу» потрібен родовий відмінок іменника «світ» — «світу», а не місцевий «світі».",
                "practiceLemmas": ["світ", "дослідження"],
            },
        ],
    },
    {
        "id": "uagec-b1-office-1026",
        "level": "B1",
        "titleUk": "Офіс і перехід на роботу з дому",
        "topicUk": "Робота й побут",
        "focusTags": ["calque", "case"],
        "layer": "gec-fluency",
        "partition": "train",
        "docId": "1026",
        "annotatorId": "1",
        "paraIndex": 20,
        "dualAnnotatorConfirmed": False,
        "targets": [
            {
                "annIndices": [0, 1, 2],
                "acceptedFixes": ["в мої обов’язки", "у мої обов’язки", "в мої обов'язки", "у мої обов'язки"],
                "ruleId": None,
                "categoryUk": "Керування дієслова (G/Prep + G/Case)",
                "explanationUk": "Стійке дієслівне керування: «входити в (у) обов’язки» (знахідний відмінок), а не «до обов’язків».",
                "practiceLemmas": ["обов'язок"],
            },
            {
                "annIndices": [3],
                "acceptedFixes": ["Відчинити"],
                "ruleId": "rule-vidkryvaty-dveri",
                "categoryUk": "Лексична сполучуваність / калька (F/Collocation)",
                "explanationUk": "Двері, вікна та ворота в українській мові відчиняють, а не відкривають (Антоненко-Давидович, «Як ми говоримо»; Заболотний, 5 кл.).",
                "practiceLemmas": ["відчиняти", "відчинити", "двері"],
            },
        ],
    },
    {
        "id": "uagec-b1-attitude-1199",
        "level": "B1",
        "titleUk": "Ставлення до навчання й мотивація",
        "topicUk": "Навчання та психологія",
        "focusTags": ["calque"],
        "layer": "gec-fluency",
        "partition": "train",
        "docId": "1199",
        "annotatorId": "1",
        "paraIndex": 3,
        "dualAnnotatorConfirmed": False,
        "targets": [
            {
                "annIndices": [0],
                "acceptedFixes": ["ставлення"],
                "ruleId": "rule-vidnoshennia",
                "categoryUk": "Калька в окремому значенні (F/Collocation)",
                "explanationUk": "У значенні позиції чи погляду на щось уживаємо «ставлення до цього», а не «відношення» (Антоненко-Давидович; Авраменко, 7 кл.).",
                "practiceLemmas": ["ставлення"],
            },
            {
                "annIndices": [2],
                "acceptedFixes": ["навантажували"],
                "ruleId": None,
                "categoryUk": "Калька (F/Calque)",
                "explanationUk": "Замість калькованого «нагружали» в українській літературній мові вживаємо «навантажували».",
                "practiceLemmas": ["навантажувати", "відраза"],
            },
        ],
    },
    {
        "id": "uagec-b2-community-0319",
        "level": "B2–C1",
        "titleUk": "Освіта в громаді та норми Правопису 2019",
        "topicUk": "Освіта й громада",
        "focusTags": ["calque", "spelling"],
        "layer": "gec-fluency",
        "partition": "train",
        "docId": "0319",
        "annotatorId": "1",
        "paraIndex": 3,
        "dualAnnotatorConfirmed": False,
        "targets": [
            {
                "annIndices": [0],
                "acceptedFixes": ["розв’язання", "розв'язання"],
                "ruleId": "rule-vyrishennia-problem",
                "categoryUk": "Сполучуваність / калька (F/Collocation)",
                "explanationUk": "Задачі й проблеми розв’язують («розв’язання проблем»), тоді як «вирішення» стосується ухвалення рішення чи волевиявлення.",
                "practiceLemmas": ["розв'язання", "проблема"],
            },
            {
                "annIndices": [1],
                "acceptedFixes": ["суспільно орієнтоване"],
                "ruleId": None,
                "categoryUk": "Правопис складних слів (Правопис 2019)",
                "explanationUk": "Прислівник «суспільно» з дієприкметником або прикметником («суспільно орієнтоване») пишемо окремо, без дефіса.",
                "practiceLemmas": ["суспільство"],
            },
            {
                "annIndices": [2],
                "acceptedFixes": ["проєкт"],
                "ruleId": None,
                "categoryUk": "Правопис іншомовних слів (Правопис 2019, § 126)",
                "explanationUk": "За чинним Українським правописом 2019 року звук [j] у слові «проєкт» передаємо літерою «є».",
                "practiceLemmas": ["проєкт"],
            },
        ],
    },
    {
        "id": "uagec-b2-tech-0798",
        "level": "B2–C1",
        "titleUk": "Обчислювальні ресурси й точність слововживання",
        "topicUk": "Технології",
        "focusTags": ["calque", "case"],
        "layer": "gec-fluency",
        "partition": "train",
        "docId": "0798",
        "annotatorId": "1",
        "paraIndex": 7,
        "dualAnnotatorConfirmed": False,
        "targets": [
            {
                "annIndices": [0],
                "acceptedFixes": ["за сучасними мірками"],
                "ruleId": None,
                "categoryUk": "Прийменникове керування (G/Prep)",
                "explanationUk": "Замість калькованої конструкції «по сучасним міркам» нормативна українська вимагає «за сучасними мірками».",
                "practiceLemmas": ["сучасний", "мірка"],
            },
            {
                "annIndices": [1],
                "acceptedFixes": ["кілька", "декілька"],
                "ruleId": "rule-paru-rokiv",
                "categoryUk": "Калька в окремому значенні (F/Calque)",
                "explanationUk": "Слово «пара» означає два парні предмети (пара взуття). Для приблизної кількості років чи хвилин уживаємо «кілька» або «декілька».",
                "practiceLemmas": ["кілька"],
            },
            {
                "annIndices": [2],
                "acceptedFixes": ["вдома", "удома"],
                "ruleId": None,
                "categoryUk": "Стилістика та норма (F/Style)",
                "explanationUk": "У літературній українській мові для значення місця перевагу надаємо прислівнику «вдома» (або «удома»).",
                "practiceLemmas": ["вдома"],
            },
        ],
    },
]


SAMPLE_TEXTS: list[dict[str, Any]] = [
    {
        "id": "sample-office-calques",
        "titleUk": "Лист із офісу (кальки, омографи й Щит спадщини)",
        "badgeUk": "Кальки + наголоси",
        "sourceUk": "Навчальний зразок на правилах heritage_pairs.yaml, #9603 usageSources та Грінченка (1907)",
        "text": (
            "Надіюся, що у листопаді на цьому міроприємстві ви зможете приймати участь особисто. "
            "Я рахую, що наша вірна відповідь і чесне відношення до справи допоможуть знайти вирішення проблеми. "
            "Будь ласка, відкрийте вікно, включіть світло і перевірте, чи наші плани співпадають. "
            "Старий замок біля міста, гірська дорога й нові роботи колег чекають на нас протягом тижня."
        ),
    },
    {
        "id": "sample-uagec-real",
        "titleUk": "Справжній текст із UA-GEC (Офіс і робота з дому)",
        "badgeUk": "UA-GEC · B1",
        "sourceUk": "UA-GEC (CC BY 4.0), gec-fluency/train/1026.a1.ann, абз. 21",
        "text": None,  # Populated verbatim from UA-GEC 1026.a1.ann#20 at build time
    },
    {
        "id": "sample-clean-shield",
        "titleUk": "Чиста українська (0 хибних попереджень)",
        "badgeUk": "Щит спадщини",
        "sourceUk": "Перевірка захисту питомих значень (вірний друг, відкрити крамницю, надіятися, свобідний, горнятко)",
        "text": (
            "Надіюся, що мій вірний друг не буде вагатися й завітає у листопаді. "
            "Уранці ми хочемо відкрити крамницю, поставити на стіл горнятко кави й спокійно рахувати прибуток. "
            "Свобідний вибір і чиста мова тримають громаду разом."
        ),
    },
]


def load_heritage_pairs() -> list[dict[str, Any]]:
    raw = yaml.safe_load(git_read_text("registry/lexicon/heritage_pairs.yaml"))
    return raw.get("pairs", raw) if isinstance(raw, dict) else raw


def build_rules(
    browse_meta: dict[str, Any],
    heritage_pairs: list[dict[str, Any]],
    sconn: sqlite3.Connection,
    mp_conn: sqlite3.Connection,
) -> dict[str, Any]:
    usage_records = browse_meta.get("usageSources", {}).get("records", {})
    hp_by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for pair in heritage_pairs:
        lbl = norm_key(str(pair.get("calqueLabel", "")))
        if lbl:
            hp_by_label[lbl].append(pair)

    def first_citation(lemma_key: str, fallback: str) -> tuple[str, str | None]:
        rec = usage_records.get(lemma_key)
        if rec:
            for j in rec.get("judgments") or []:
                return j["locator"], j.get("passageSha256")
            for c in rec.get("citations") or []:
                return c["locator"], None
        for p in hp_by_label.get(lemma_key, []):
            for blk in (p.get("normativeSupport") or []) + (p.get("currentNormSupport") or []):
                if blk.get("locator"):
                    return blk["locator"], None
            cits = p.get("citations") or []
            if cits:
                return str(cits[0]), None
        return fallback, None

    # Shared rule definitions compiled from heritage_pairs.yaml + calque_corrections.py + #9603 usageSources.
    # Every sense_restricted rule carries an explicit context regex so authentic senses never false-positive.
    # Use explicit Ukrainian letter lookarounds (JS \b is ASCII-only).
    wb_l = r"(?<![А-ЩЬЮЯЄІЇҐа-щьюяєіїґ'’ʼ])"
    wb_r = r"(?![А-ЩЬЮЯЄІЇҐа-щьюяєіїґ'’ʼ])"
    calque_rules: list[dict[str, Any]] = [
        {
            "id": "rule-miropryiemstvo",
            "scope": "lemma",
            "severity": "red",
            "headword": "міроприємство",
            "pattern": rf"{wb_l}міроприємств(?:о|а|у|ом|і|ам|ами|ах)?{wb_r}",
            "replacements": ["захід", "подія"],
            "defaultFixByForm": {
                "міроприємство": "захід",
                "міроприємства": "заходи",
                "міроприємству": "заходу",
                "міроприємством": "заходом",
                "міроприємстві": "заході",
                "міроприємств": "заходів",
                "міроприємствам": "заходам",
                "міроприємствами": "заходами",
                "міроприємствах": "заходах",
            },
            "nativeLemma": "захід",
            "nativeSlug": "захід",
            "titleUk": "Лексична калька (поза літературною нормою)",
            "explanationUk": "Замість калькованого «міроприємство» українська норма вимагає «захід» (у множині — «заходи») або «подія».",
        },
        {
            "id": "rule-pryimaty-uchast",
            "scope": "phrase",
            "severity": "red",
            "headword": "приймати участь",
            "pattern": rf"{wb_l}(?:прийма(?:ти|ю|єш|є|ємо|єте|ють|в|ла|ли)|прийня(?:ти|в|ла|ли))\s+участь{wb_r}",
            "replacements": ["брати участь", "взяти участь"],
            "defaultFixByForm": {
                "приймати участь": "брати участь",
                "приймаю участь": "беру участь",
                "приймаєш участь": "береш участь",
                "приймає участь": "бере участь",
                "приймаємо участь": "беремо участь",
                "приймаєте участь": "берете участь",
                "приймають участь": "беруть участь",
                "приймав участь": "брав участь",
                "приймала участь": "брала участь",
                "приймали участь": "брали участь",
                "прийняти участь": "взяти участь",
                "прийняв участь": "взяв участь",
                "прийняла участь": "взяла участь",
                "прийняли участь": "взяли участь",
            },
            "nativeLemma": "брати",
            "nativeSlug": "брати",
            "titleUk": "Фразеологічна калька",
            "explanationUk": "Усталене українське словосполучення — «брати участь» / «взяти участь», а не «приймати участь».",
        },
        {
            "id": "rule-spivpadaty",
            "scope": "lemma",
            "severity": "red",
            "headword": "співпадати",
            "pattern": rf"{wb_l}співпада(?:ти|є|ють|в|ла|ли){wb_r}",
            "replacements": ["збігатися"],
            "defaultFixByForm": {
                "співпадати": "збігатися",
                "співпадає": "збігається",
                "співпадають": "збігаються",
                "співпадав": "збігався",
                "співпадала": "збігалася",
                "співпадали": "збігалися",
            },
            "nativeLemma": "збігатися",
            "nativeSlug": "збігатися",
            "titleUk": "Лексична калька",
            "explanationUk": "Нормативний український відповідник — «збігатися» (наприклад, «плани збігаються», «дані збігаються»).",
        },
        {
            "id": "rule-virna-vidpovid",
            "scope": "sense",
            "severity": "yellow",
            "headword": "вірний",
            "pattern": rf"{wb_l}вірн(?:а|е|ий|і|у|ого|им|их){wb_r}(?=\s+(?:відповід|рішенн|варіант|шлях|крок|висновок))",
            "replacements": ["правильний", "слушний"],
            "defaultFixByForm": {
                "вірна": "правильна",
                "вірне": "правильне",
                "вірний": "правильний",
                "вірні": "правильні",
                "вірну": "правильну",
                "вірного": "правильного",
                "вірним": "правильним",
                "вірних": "правильних",
            },
            "nativeLemma": "правильний",
            "nativeSlug": "правильний",
            "titleUk": "Застереження щодо окремого значення",
            "explanationUk": "«Вірний» — питоме слово в значенні «відданий» (вірний друг). Для відповіді чи рішення вживаємо «правильний» або «слушний».",
        },
        {
            "id": "rule-vidkryvaty-dveri",
            "scope": "sense",
            "severity": "yellow",
            "headword": "відкривати",
            "pattern": rf"{wb_l}відкри(?:ти|йте|й|ває|вати|в|ла|ли){wb_r}(?=\s+(?:двер|вікн|кватирк|ворот|брам))",
            "replacements": ["відчинити", "відчиняти"],
            "defaultFixByForm": {
                "відкрити": "відчинити",
                "відкрийте": "відчиніть",
                "відкрий": "відчини",
                "відкриває": "відчиняє",
                "відкривати": "відчиняти",
                "відкрив": "відчинив",
                "відкрила": "відчинила",
                "відкрили": "відчинили",
            },
            "nativeLemma": "відчиняти",
            "nativeSlug": "відчиняти",
            "titleUk": "Застереження щодо сполучуваності",
            "explanationUk": "Крамницю чи рахунок «відкривають», але двері, вікна й ворота в українській мові «відчиняють».",
        },
        {
            "id": "rule-vkliuchyty-svitlo",
            "scope": "sense",
            "severity": "yellow",
            "headword": "включити",
            "pattern": rf"{wb_l}включ(?:ити|іть|и|ає|ати|ив|ила){wb_r}(?=\s+(?:світл|ламп|телевізор|комп|радіо|прилад|чайник|музик))",
            "replacements": ["увімкнути", "вмикати"],
            "defaultFixByForm": {
                "включити": "увімкнути",
                "включіть": "увімкніть",
                "включи": "увімкни",
                "включає": "вмикає",
                "включати": "вмикати",
                "включив": "увімкнув",
                "включила": "увімкнула",
            },
            "nativeLemma": "увімкнути",
            "nativeSlug": "увімкнути",
            "titleUk": "Застереження щодо окремого значення",
            "explanationUk": "Пункт можна «включити» до списку, але світло й прилади — «увімкнути» (або «вмикати»).",
        },
        {
            "id": "rule-vidnoshennia",
            "scope": "sense",
            "severity": "yellow",
            "headword": "відношення",
            "pattern": rf"{wb_l}відношенн(?:я|ям|ю|і){wb_r}(?=\s+до{wb_r})",
            "replacements": ["ставлення", "стосунок"],
            "defaultFixByForm": {
                "відношення": "ставлення",
                "відношенням": "ставленням",
                "відношенню": "ставленню",
                "відношенні": "ставленні",
            },
            "nativeLemma": "ставлення",
            "nativeSlug": "ставлення",
            "titleUk": "Застереження щодо окремого значення",
            "explanationUk": "«Відношення» доречне в математиці («числове відношення»). Щодо людей, навчання чи справи вживаємо «ставлення до …» або «стосунок до …».",
        },
        {
            "id": "rule-vyrishennia-problem",
            "scope": "sense",
            "severity": "yellow",
            "headword": "вирішення",
            "pattern": rf"{wb_l}вирішенн(?:я|ям|ю){wb_r}(?=\s+(?:[а-яіїєґ'’]+\s+){{0,2}}(?:проблем|задач|рівнян))",
            "replacements": ["розв’язання", "розв'язання"],
            "defaultFixByForm": {
                "вирішення": "розв’язання",
                "вирішенням": "розв’язанням",
                "вирішенню": "розв’язанню",
            },
            "nativeLemma": "розв'язання",
            "nativeSlug": "розв-язання",
            "titleUk": "Застереження щодо сполучуваності",
            "explanationUk": "Проблеми й задачі розв’язують («розв’язання проблеми»); «вирішення» вживають щодо ухвалення рішення.",
        },
        {
            "id": "rule-rakhuвати-shcho",
            "scope": "sense",
            "severity": "yellow",
            "headword": "рахувати",
            "pattern": rf"{wb_l}раху(?:ю|єш|є|ємо|єте|ють){wb_r}(?=,\s*що{wb_r})",
            "replacements": ["вважати"],
            "defaultFixByForm": {
                "рахую": "вважаю",
                "рахуєш": "вважаєш",
                "рахує": "вважає",
                "рахуємо": "вважаємо",
                "рахуєте": "вважаєте",
                "рахують": "вважають",
            },
            "nativeLemma": "вважати",
            "nativeSlug": "вважати",
            "titleUk": "Застереження щодо окремого значення",
            "explanationUk": "«Рахувати» означає лічити гроші чи числа. Для висловлення думки («я …, що») вживаємо «вважати».",
        },
        {
            "id": "rule-paru-rokiv",
            "scope": "sense",
            "severity": "yellow",
            "headword": "пара",
            "pattern": rf"{wb_l}пар(?:у|и){wb_r}(?=\s+(?:рок|хвилин|годин|днів|тижн|місяц|слів))",
            "replacements": ["кілька", "декілька"],
            "defaultFixByForm": {
                "пару": "кілька",
                "пари": "кількох",
            },
            "nativeLemma": "кілька",
            "nativeSlug": "кілька",
            "titleUk": "Застереження щодо окремого значення",
            "explanationUk": "«Пара» — два парні предмети (пара черевиків). Для приблизної кількості часу чи предметів уживаємо «кілька» або «декілька».",
        },
        {
            "id": "rule-na-protiazi",
            "scope": "sense",
            "severity": "yellow",
            "headword": "на протязі",
            "pattern": rf"{wb_l}на\s+протязі{wb_r}(?=\s+(?:годин|дн|тижн|місяц|рок|семестр|урок|життя|останн|кількох))",
            "replacements": ["протягом", "упродовж", "впродовж"],
            "defaultFixByForm": {
                "на протязі": "протягом",
            },
            "nativeLemma": "протягом",
            "nativeSlug": "протягом",
            "titleUk": "Застереження щодо окремого значення",
            "explanationUk": "«На протязі» означає на струмені повітря. Для тривалості часу вживаємо «протягом», «упродовж» або «впродовж».",
        },
    ]

    for rule in calque_rules:
        loc, digest = first_citation(norm_key(rule["headword"]), "heritage_pairs.yaml")
        rule["locator"] = loc
        rule["passageSha256"] = digest

    # Heritage Shield entries verified from movne_pytannya.db (not_russianism) + Hrinchenko (1907) + VESUM/ULIF
    shield_targets = [
        ("надіятися", 65, "надіятися"),
        ("свобідний", 54, "свобідний"),
        ("горнятко", 32, "горнятко"),
        ("листопад", None, "листопад"),
        ("вагатися", None, "вагатися"),
    ]
    heritage_shield: list[dict[str, Any]] = []
    for lemma, mp_id, gr_word in shield_targets:
        gr_row = sconn.execute(
            "SELECT word, definition FROM grinchenko WHERE word = ? COLLATE NOCASE LIMIT 1",
            (gr_word,),
        ).fetchone()
        mp_note = None
        if mp_id is not None:
            mpr = mp_conn.execute(
                "SELECT id, verdict_type, reasoning FROM movne_word_pairs WHERE id = ?",
                (mp_id,),
            ).fetchone()
            if mpr:
                mp_note = f"Мовне питання #{mpr['id']} ({mpr['verdict_type']})"
        sources_list = ["VESUM", "ULIF"]
        if gr_row:
            sources_list.append("Словник Грінченка (1907–1909)")
        if mp_note:
            sources_list.append(mp_note)
        heritage_shield.append(
            {
                "lemma": lemma,
                "sources": sources_list,
                "grinchenkoWord": gr_row["word"] if gr_row else None,
                "noteUk": (
                    f"«{lemma}» — засвідчене українське слово, а не росіянізм. "
                    f"Зафіксовано в: {', '.join(sources_list)}."
                ),
            }
        )

    return {
        "schema": "xray-rules.v1",
        "generatedAt": datetime.now(UTC).isoformat(timespec="seconds"),
        "sourceSummary": {
            "heritagePairsCount": len(heritage_pairs),
            "usageSourcesCount": len(usage_records),
            "usageSourcesSchema": browse_meta.get("usageSources", {}).get("schema"),
            "calqueRulesCount": len(calque_rules),
            "heritageShieldCount": len(heritage_shield),
        },
        "calqueRules": calque_rules,
        "heritageShield": heritage_shield,
    }


def build_exercises(ua_gec_root: Path) -> dict[str, Any]:
    meta_by_id: dict[str, dict[str, str]] = {}
    with (ua_gec_root / "data" / "metadata.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            meta_by_id[row["id"]] = row

    exercises: list[dict[str, Any]] = []
    sample_1026_text: str | None = None

    for spec in EXERCISE_SPECS:
        ann_path = (
            ua_gec_root
            / "data"
            / spec["layer"]
            / spec["partition"]
            / "annotated"
            / f"{spec['docId']}.a{spec['annotatorId']}.ann"
        )
        if not ann_path.exists():
            raise FileNotFoundError(f"UA-GEC file missing: {ann_path.name}")
        paras = [x.strip() for x in ann_path.read_text(encoding="utf-8").split("\n\n") if x.strip()]
        raw = paras[spec["paraIndex"]]
        src_text, tgt_text, anns = parse_ua_gec_paragraph(raw)
        if spec["docId"] == "1026":
            sample_1026_text = src_text

        targets_out: list[dict[str, Any]] = []
        for t_idx, tspec in enumerate(spec["targets"]):
            idxs = tspec["annIndices"]
            first_ann = anns[idxs[0]]
            last_ann = anns[idxs[-1]]
            span_start = first_ann["start"]
            span_end = last_ann["end"]
            error_span = src_text[span_start:span_end]
            # Derive the exact annotator correction over the span
            if len(idxs) == 1:
                ann_fix = first_ann["correction"]
            else:
                # Reconstruct exact corrected substring between first and last annotation
                pieces = []
                cursor = span_start
                for i in idxs:
                    a = anns[i]
                    if a["start"] > cursor:
                        pieces.append(src_text[cursor : a["start"]])
                    pieces.append(a["correction"])
                    cursor = a["end"]
                ann_fix = "".join(pieces)

            accepted = list(dict.fromkeys([ann_fix, *tspec["acceptedFixes"]]))
            targets_out.append(
                {
                    "targetId": f"{spec['id']}-t{t_idx + 1}",
                    "start": span_start,
                    "end": span_end,
                    "errorText": error_span,
                    "primaryFix": ann_fix,
                    "acceptedFixes": accepted,
                    "uaGecTypes": list(dict.fromkeys(anns[i]["errorType"] for i in idxs)),
                    "ruleId": tspec["ruleId"],
                    "categoryUk": tspec["categoryUk"],
                    "explanationUk": tspec["explanationUk"],
                    "practiceLemmas": tspec["practiceLemmas"],
                }
            )

        meta = meta_by_id.get(spec["docId"], {})
        exercises.append(
            {
                "id": spec["id"],
                "level": spec["level"],
                "titleUk": spec["titleUk"],
                "topicUk": spec["topicUk"],
                "focusTags": spec["focusTags"],
                "sourceText": src_text,
                "correctedText": tgt_text,
                "provenance": {
                    "corpus": "UA-GEC (grammarly/ua-gec, CC BY 4.0)",
                    "layer": spec["layer"],
                    "partition": spec["partition"],
                    "docId": spec["docId"],
                    "annotatorId": f"a{spec['annotatorId']}",
                    "paraIndex": spec["paraIndex"],
                    "isNativeAuthor": meta.get("is_native") == "1",
                    "submissionType": meta.get("submission_type", "text_donation"),
                    "dualAnnotatorConfirmed": spec["dualAnnotatorConfirmed"],
                    "sourceSha256": hashlib.sha256(src_text.encode("utf-8")).hexdigest()[:16],
                },
                "targets": targets_out,
            }
        )

    for sample in SAMPLE_TEXTS:
        if sample["id"] == "sample-uagec-real":
            if not sample_1026_text:
                raise RuntimeError("Failed to populate real UA-GEC sample text")
            sample["text"] = sample_1026_text

    return {
        "schema": "ua-gec-exercises.v1",
        "generatedAt": datetime.now(UTC).isoformat(timespec="seconds"),
        "attribution": "UA-GEC (Syvokon, Nahorna et al., UNLP 2023), CC BY 4.0",
        "exercises": exercises,
        "samples": SAMPLE_TEXTS,
    }


def collect_needed_tokens(rules_data: dict[str, Any], exercises_data: dict[str, Any]) -> set[str]:
    tokens: set[str] = set()
    for ex in exercises_data["exercises"]:
        for txt in (ex["sourceText"], ex["correctedText"]):
            for w in WORD_RE.findall(txt):
                tokens.add(norm_key(w))
        for t in ex["targets"]:
            for fix in t["acceptedFixes"]:
                for w in WORD_RE.findall(fix):
                    tokens.add(norm_key(w))
            for lem in t["practiceLemmas"]:
                tokens.add(norm_key(lem))
    for s in exercises_data["samples"]:
        for w in WORD_RE.findall(s["text"]):
            tokens.add(norm_key(w))
    for r in rules_data["calqueRules"]:
        for w in WORD_RE.findall(r["headword"]):
            tokens.add(norm_key(w))
        tokens.add(norm_key(r["nativeLemma"]))
        for rep in r["replacements"]:
            for w in WORD_RE.findall(rep):
                tokens.add(norm_key(w))
        for k, v in r["defaultFixByForm"].items():
            for w in WORD_RE.findall(k + " " + v):
                tokens.add(norm_key(w))
    for sh in rules_data["heritageShield"]:
        tokens.add(norm_key(sh["lemma"]))
    return {t for t in tokens if t}


def build_forms_and_atlas(
    tokens: set[str],
    rules_data: dict[str, Any],
    browse_meta: dict[str, Any],
    heritage_pairs: list[dict[str, Any]],
    vconn: sqlite3.Connection,
    sconn: sqlite3.Connection,
    aconn: sqlite3.Connection,
) -> tuple[dict[str, Any], dict[str, Any]]:
    forms_out: dict[str, dict[str, Any]] = {}
    all_lemmas: set[str] = set(tokens)

    # 1. VESUM form -> lemmas + POS (using indexed exact/titlecase lookups)
    for tok in sorted(tokens):
        variants = list(dict.fromkeys([tok, tok.capitalize(), tok.replace("'", "’"), tok.capitalize().replace("'", "’")]))
        ph = ",".join("?" for _ in variants)
        vrows = vconn.execute(
            f"SELECT DISTINCT lemma, pos, tags FROM forms WHERE word_form IN ({ph})",
            tuple(variants),
        ).fetchall()
        lemmas = sorted({r["lemma"] for r in vrows if ":bad" not in (r["tags"] or "")})
        bad_lemmas = sorted({r["lemma"] for r in vrows if ":bad" in (r["tags"] or "")})
        pos_list = sorted({r["pos"] for r in vrows if r["pos"] and ":bad" not in (r["tags"] or "")})
        for l in lemmas:
            all_lemmas.add(norm_key(l))
        for l in bad_lemmas:
            all_lemmas.add(norm_key(l))

        # 2. ULIF exact form stress (indexed lookup; case-folded dedup so only real homographs remain)
        urows = sconn.execute(
            f"SELECT DISTINCT form_stressed, grammatical_tags FROM ulif_forms WHERE form_unstressed IN ({ph})",
            tuple(variants),
        ).fetchall()
        stressed_variants = sorted({r["form_stressed"].lower() for r in urows if r["form_stressed"]})

        # Single-syllable words do not need an acute mark
        vowel_count = sum(1 for ch in tok if ch in VOWELS)
        stress_status = "none"
        stressed_single = None
        if vowel_count <= 1:
            stress_status = "monosyllabic"
        elif len(stressed_variants) == 1:
            stress_status = "unambiguous"
            stressed_single = stressed_variants[0]
        elif len(stressed_variants) > 1:
            stress_status = "homograph"

        forms_out[tok] = {
            "vesum": bool(lemmas),
            "vesumBad": bool(bad_lemmas) and not bool(lemmas),
            "lemmas": lemmas if lemmas else bad_lemmas,
            "pos": pos_list,
            "stressStatus": stress_status,
            "stressed": stressed_single,
            "stressVariants": stressed_variants if stress_status == "homograph" else [],
        }

    # 3. PULS CEFR by lemma (indexed COLLATE NOCASE)
    cefr_by_lemma: dict[str, str] = {}
    cefr_order = {"A1": 1, "A2": 2, "B1": 3, "B2": 4, "C1": 5}
    for lem in sorted(all_lemmas):
        prows = sconn.execute(
            "SELECT level FROM puls_cefr WHERE word = ? COLLATE NOCASE",
            (lem,),
        ).fetchall()
        levels = [r["level"] for r in prows if r["level"] in cefr_order]
        if levels:
            cefr_by_lemma[lem] = min(levels, key=lambda lv: cefr_order[lv])

    # Attach CEFR to form entries
    for tok, rec in forms_out.items():
        cefr = cefr_by_lemma.get(tok)
        if not cefr:
            for l in rec["lemmas"]:
                c = cefr_by_lemma.get(norm_key(l))
                if c:
                    cefr = c
                    break
        rec["cefr"] = cefr

    # 4. Real Word Atlas cards from data/atlas.db + #9603 usageSources + heritage_pairs frames + ULIF stress
    usage_records = browse_meta.get("usageSources", {}).get("records", {})
    hp_by_native: dict[str, list[dict[str, Any]]] = defaultdict(list)
    hp_by_calque: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for pair in heritage_pairs:
        hp_by_native[norm_key(str(pair.get("nativeLemma", "")))].append(pair)
        hp_by_calque[norm_key(str(pair.get("calqueLabel", "")))].append(pair)

    cards_by_slug: dict[str, dict[str, Any]] = {}
    lemma_to_slug: dict[str, str] = {}
    atlas_total = int(aconn.execute("SELECT COUNT(*) FROM articles").fetchone()[0])

    # Query articles matching any needed lemma
    for lem in sorted(all_lemmas):
        arows = aconn.execute(
            "SELECT slug, display_head, lemma, pos, gloss, cefr, heritage_classification "
            "FROM articles WHERE lower(lemma) = ? LIMIT 3",
            (lem,),
        ).fetchall()
        if not arows and "'" in lem:
            arows = aconn.execute(
                "SELECT slug, display_head, lemma, pos, gloss, cefr, heritage_classification "
                "FROM articles WHERE lower(lemma) = ? LIMIT 3",
                (lem.replace("'", "’"),),
            ).fetchall()
        if not arows:
            continue
        arow = arows[0]
        slug = arow["slug"]
        lemma_to_slug[lem] = slug
        if slug in cards_by_slug:
            continue

        prow = aconn.execute(
            "SELECT payload_json FROM article_payloads WHERE slug = ? LIMIT 1",
            (slug,),
        ).fetchone()
        payload = json.loads(prow["payload_json"]) if prow else {}

        # Extract safe meaning (NEVER SUM-11!)
        meaning_text = None
        meaning_source = None
        enr = payload.get("enrichment") if isinstance(payload.get("enrichment"), dict) else {}
        def_cards = enr.get("definition_cards") if isinstance(enr.get("definition_cards"), list) else []
        for pref_id, pref_label in [("ulif", "ULIF"), ("sum20", "СУМ-20"), ("vts", "ВТС (довідково)")]:
            for dc in def_cards:
                if isinstance(dc, dict) and dc.get("id") == pref_id:
                    defs = dc.get("definitions") or []
                    if defs and isinstance(defs[0], str) and defs[0].strip():
                        cand = defs[0].strip()
                        if not FORBIDDEN_RE.search(cand):
                            meaning_text = cand[:240]
                            meaning_source = pref_label
                            break
            if meaning_text:
                break
        if not meaning_text and arow["gloss"] and not FORBIDDEN_RE.search(str(arow["gloss"])):
            meaning_text = str(arow["gloss"])[:220]
            meaning_source = "Атлас слів"

        # Extract ULIF headword stress (indexed)
        head_variants = list(dict.fromkeys([arow["lemma"], arow["lemma"].lower(), arow["lemma"].replace("'", "’")]))
        hph = ",".join("?" for _ in head_variants)
        u_head = sconn.execute(
            f"SELECT DISTINCT form_stressed FROM ulif_forms WHERE form_unstressed IN ({hph}) AND is_lemma = 1",
            tuple(head_variants),
        ).fetchall()
        head_stresses = sorted({r["form_stressed"].lower() for r in u_head if r["form_stressed"]})
        if not head_stresses:
            u_any = sconn.execute(
                f"SELECT DISTINCT form_stressed FROM ulif_forms WHERE form_unstressed IN ({hph}) LIMIT 4",
                tuple(head_variants),
            ).fetchall()
            head_stresses = sorted({r["form_stressed"].lower() for r in u_any if r["form_stressed"]})

        # Extract VESUM sample paradigm forms (indexed)
        v_forms = vconn.execute(
            f"SELECT DISTINCT word_form, tags FROM forms WHERE lemma IN ({hph}) AND tags NOT LIKE '%:bad%' LIMIT 6",
            tuple(head_variants),
        ).fetchall()
        sample_forms = [r["word_form"] for r in v_forms]

        # Extract active course appearances (skip retired folk/readings tracks)
        retired_tracks = {"folk", "readings"}
        course_usage = payload.get("course_usage") if isinstance(payload.get("course_usage"), list) else []
        courses = []
        for cu in course_usage:
            if len(courses) >= 4:
                break
            if isinstance(cu, dict):
                lvl = str(cu.get("level") or cu.get("track") or "").strip()
                mod = str(cu.get("module") or cu.get("slug") or cu.get("title") or "").strip()
                if lvl.lower() in retired_tracks or mod.lower().startswith(("folk", "readings")):
                    continue
                if lvl or mod:
                    courses.append(f"{lvl} · {mod}".strip(" ·"))

        # Synonyms from payload sections if present
        synonyms: list[str] = []
        sections = payload.get("sections") if isinstance(payload.get("sections"), dict) else {}
        syn_sec = sections.get("synonyms")
        if isinstance(syn_sec, list):
            for s_item in syn_sec[:6]:
                if isinstance(s_item, str):
                    synonyms.append(s_item)
                elif isinstance(s_item, dict) and s_item.get("lemma"):
                    synonyms.append(str(s_item["lemma"]))

        # #9603 usage proof if present
        u_proof = usage_records.get(norm_key(arow["lemma"]))
        usage_box = None
        if u_proof:
            loc = None
            sha = None
            if u_proof.get("judgments"):
                loc = u_proof["judgments"][0].get("locator")
                sha = u_proof["judgments"][0].get("passageSha256")
            elif u_proof.get("citations"):
                loc = u_proof["citations"][0].get("locator")
            usage_box = {
                "kind": u_proof.get("kind"),
                "corrections": u_proof.get("corrections") or [],
                "sense": u_proof.get("sense") or "",
                "locator": loc,
                "passageSha256": sha[:16] if sha else None,
            }

        # Practice heritage drills attached to this native or calque lemma
        heritage_drills: list[dict[str, Any]] = []
        for pair in hp_by_native.get(norm_key(arow["lemma"]), []) + hp_by_calque.get(norm_key(arow["lemma"]), []):
            for fr in (pair.get("frames") or [])[:1]:
                if fr.get("sentence_with_slot") and fr.get("answer_form") and fr.get("calque_form"):
                    heritage_drills.append(
                        {
                            "pairId": f"hp-{pair.get('nativeSlug')}-{norm_key(pair.get('calqueLabel', ''))}",
                            "calqueForm": fr["calque_form"],
                            "answerForm": fr["answer_form"],
                            "sentenceWithSlot": fr["sentence_with_slot"],
                            "rationaleUk": pair.get("rationaleUk") or pair.get("rationale") or "",
                            "citation": (pair.get("citations") or ["heritage_pairs.yaml"])[0],
                        }
                    )

        # Practice stress drill (only when unambiguous ULIF stress with >=2 vowels)
        stress_drill = None
        if len(head_stresses) == 1:
            v_idx = vowel_index_from_stressed(head_stresses[0])
            plain = strip_stress(head_stresses[0])
            if v_idx is not None and sum(1 for ch in plain if ch in VOWELS) >= 2:
                stress_drill = {
                    "word": plain,
                    "stressed": head_stresses[0],
                    "stressVowelIndex": v_idx,
                }

        cards_by_slug[slug] = {
            "slug": slug,
            "lemma": arow["lemma"],
            "displayHead": arow["display_head"] or arow["lemma"],
            "stressedHeads": head_stresses,
            "pos": arow["pos"],
            "cefr": arow["cefr"] or cefr_by_lemma.get(norm_key(arow["lemma"])),
            "meaning": meaning_text,
            "meaningSource": meaning_source,
            "heritageClassification": arow["heritage_classification"],
            "usageBox": usage_box,
            "sampleForms": sample_forms,
            "synonyms": synonyms,
            "courses": courses,
            "atlasUrl": f"https://learn-ukrainian.github.io/lexicon/{slug}/",
            "practiceUrl": f"https://learn-ukrainian.github.io/practice/?lemmaId={slug}",
            "heritageDrills": heritage_drills[:2],
            "stressDrill": stress_drill,
        }

    # Link atlasSlug onto form entries when unambiguous (exactly one distinct Atlas slug reachable)
    for tok, rec in forms_out.items():
        if tok in lemma_to_slug:
            rec["atlasSlug"] = lemma_to_slug[tok]
            rec["attestation"] = "atlas_attested"
        else:
            reachable = {lemma_to_slug[norm_key(l)] for l in rec["lemmas"] if norm_key(l) in lemma_to_slug}
            if len(reachable) == 1:
                rec["atlasSlug"] = next(iter(reachable))
                rec["attestation"] = "atlas_attested"
            elif rec["vesum"]:
                rec["atlasSlug"] = None
                rec["attestation"] = "vesum_form"
            else:
                rec["atlasSlug"] = None
                rec["attestation"] = "unverified"

    forms_payload = {
        "schema": "vesum-ulif-forms.v1",
        "generatedAt": datetime.now(UTC).isoformat(timespec="seconds"),
        "formCount": len(forms_out),
        "forms": forms_out,
    }
    atlas_payload = {
        "schema": "atlas-cards.v1",
        "generatedAt": datetime.now(UTC).isoformat(timespec="seconds"),
        "atlasTotalArticles": atlas_total,
        "cardCount": len(cards_by_slug),
        "cards": cards_by_slug,
    }
    return forms_payload, atlas_payload


def assert_clean_outputs(payloads: dict[str, Any]) -> None:
    for name, obj in payloads.items():
        blob = json.dumps(obj, ensure_ascii=False)
        if FORBIDDEN_RE.search(blob):
            raise RuntimeError(f"Forbidden SUM-11 reference leaked into {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=None, help="Optional directory holding project SQLite/UA-GEC data.")
    args = parser.parse_args()

    sources_db, vesum_db = resolve_sources_and_vesum(args.data_root)
    atlas_db = resolve_data_file("atlas.db", args.data_root)
    mp_db = resolve_data_file("movne_pytannya.db", args.data_root)
    ua_gec_root = resolve_data_file("ua-gec", args.data_root)

    browse_meta = json.loads(git_read_text("site/src/data/lexicon-browse-meta.json"))
    heritage_pairs = load_heritage_pairs()

    sconn = open_ro(sources_db)
    vconn = open_ro(vesum_db)
    aconn = open_ro(atlas_db)
    mp_conn = open_ro(mp_db)
    try:
        rules_data = build_rules(browse_meta, heritage_pairs, sconn, mp_conn)
        exercises_data = build_exercises(ua_gec_root)
        tokens = collect_needed_tokens(rules_data, exercises_data)
        forms_data, atlas_data = build_forms_and_atlas(
            tokens, rules_data, browse_meta, heritage_pairs, vconn, sconn, aconn
        )
    finally:
        sconn.close()
        vconn.close()
        aconn.close()
        mp_conn.close()

    # Verify every primary/accepted fix word in UA-GEC exercises is VESUM-attested
    missing_vesum_fixes = []
    for ex in exercises_data["exercises"]:
        for t in ex["targets"]:
            for w in WORD_RE.findall(t["primaryFix"]):
                k = norm_key(w)
                if not forms_data["forms"].get(k, {}).get("vesum"):
                    missing_vesum_fixes.append((ex["id"], t["primaryFix"], w))
    if missing_vesum_fixes:
        raise RuntimeError(f"Unattested Ukrainian fix words: {missing_vesum_fixes}")

    payloads = {
        "xray-rules.v1.json": rules_data,
        "ua-gec-exercises.v1.json": exercises_data,
        "vesum-ulif-forms.v1.json": forms_data,
        "atlas-cards.v1.json": atlas_data,
    }
    assert_clean_outputs(payloads)

    DATA_OUT.mkdir(parents=True, exist_ok=True)
    for fname, obj in payloads.items():
        (DATA_OUT / fname).write_text(
            json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    # Offline file:// mirror (only consulted when fetch() fails on file:// protocol)
    mirror_bundle = {
        "rules": rules_data,
        "exercises": exercises_data,
        "forms": forms_data,
        "atlas": atlas_data,
    }
    (DATA_OUT / "offline-mirror.js").write_text(
        "// Auto-generated by build_data.py — file:// fallback only; HTTP mode fetches ./data/*.json.\n"
        "window.__XRAY_OFFLINE_MIRROR__ = "
        + json.dumps(mirror_bundle, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )

    print(
        f"Built real-data shards in {DATA_OUT.name}/: "
        f"rules={len(rules_data['calqueRules'])}+{len(rules_data['heritageShield'])}shield, "
        f"exercises={len(exercises_data['exercises'])}, "
        f"forms={forms_data['formCount']}, "
        f"atlas_cards={atlas_data['cardCount']} (of {atlas_data['atlasTotalArticles']})"
    )


if __name__ == "__main__":
    main()
