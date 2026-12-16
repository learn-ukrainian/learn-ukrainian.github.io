"""Build the merged A1 plan 4.1 word list (`registry/atlas/a1-v9/words.json`) from Git files only.

Merges the 2,144 rows of `registry/atlas/a1-v1-inventory.json` and the 321 entries of
`curriculum/l2-uk-en/evidence/a1/_words.yaml`, assigns each entry its first lesson in
`plans/a1-plan-v4.md`, leaves out entries used only in old module 45, keeps every existing
`wc_` card ID from `selection.json`, `pilot.json`, the identity registry, and any prior
`words.json`, and mints new opaque `wc_` IDs once for the remainder.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import re
import secrets
import subprocess
import unicodedata
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import yaml

from scripts.curriculum.evidence.lock import atomic_write

from .paradigm import is_clean, nonstandard, tag_parts
from .sources import ACUTE, Refusal, SourceReaders, require

ROOT = Path(__file__).resolve().parents[3]
WORDS_FILE = "registry/atlas/a1-v9/words.json"
INVENTORY = "registry/atlas/a1-v1-inventory.json"
WORD_STORE = "curriculum/l2-uk-en/evidence/a1/_words.yaml"
PLAN = "plans/a1-plan-v4.md"
CURRICULUM = "curriculum/l2-uk-en/curriculum.yaml"
SELECTION = "registry/atlas/a1/selection.json"
PILOT = "registry/atlas/a1-v9/pilot.json"
IDENTITY_DIR = "registry/atlas/identity"
SCHEMA = "a1-v9-words.v1"

ALPHABET = "0123456789abcdefghjkmnpqrstvwxyz"
CARD_ID_RE = re.compile(r"wc_[0-9a-hjkmnp-tv-z]{12}")
MOD_SLUG_RE = re.compile(r"a1-v1/([^/]+)/vocabulary\.yaml")
TRAILING_PUNCT_RE = re.compile(r"[!?.…]+$")
PHRASE_WORD_RE = re.compile(r"[А-ЯІЇЄҐа-яіїєґ'ʼ’]+")

# Decided rows where automatic resolution picks the wrong reading for the A1 lesson.
# Each key maps to a list of specs: an override for the word's own row (`add` omitted/False)
# and/or any number of added rows (`add: True`).
DECIDED_ROWS: dict[str, list[dict[str, Any]]] = {
    "друга": [
        {
            "entry": 105874,
            "pos": "adj",
            "lemma": "другий",
            "kind": "word",
            "reason": None,
            "why": "Lesson 31 telling time ('Зараз друга'): form of ordinal другий, not noun друг.",
        },
        {
            "add": True,
            "word": "друга",
            "entry": 105869,
            "pos": "noun",
            "lemma": "друг",
            "kind": "word",
            "lesson": 50,
            "reason": None,
            "why": "Lessons 50–51 ('Я знаю друга', 'Я чекаю друга'): object form of noun друг.",
        },
    ],
    "п'ята": [
        {
            "entry": 328660,
            "pos": "adj",
            "lemma": "п'ятий",
            "kind": "word",
            "reason": None,
            "why": "Lesson 31 telling time ('Зараз п'ята'): form of ordinal п'ятий, not noun п'ята (heel).",
        },
    ],
    "папір": [
        {
            "entry": 261346,
            "pos": "noun",
            "lemma": "папір",
            "kind": "word",
            "reason": None,
            "why": "A1 teaches the material (VESUM 261346, gen. паперу), not the document (261345).",
        },
    ],
    "злито": [
        {
            "entry": None,
            "pos": "adv",
            "lemma": None,
            "kind": "word",
            "reason": "no_vesum_entry",
            "why": "Lesson 4 pronunciation adverb ('Читай злито'), not verb злити; VESUM has no adverb entry.",
        },
    ],
    "бувай": [
        {
            "entry": None,
            "pos": None,
            "lemma": None,
            "kind": "phrase",
            "reason": None,
            "why": "Farewell formula ('Бувай!'); the card of бувати does not explain the farewell.",
        },
    ],
    "смачного": [
        {
            "entry": None,
            "pos": None,
            "lemma": None,
            "kind": "phrase",
            "reason": None,
            "why": "Lesson 46 set expression ('Смачного!'); СУМ-20 mirror under смачний gives it as a fixed wish.",
        },
    ],
    "з задоволенням": [
        {
            "word": "із задоволенням",
            "entry": None,
            "pos": None,
            "lemma": None,
            "kind": "phrase",
            "reason": None,
            "why": "Правопис 2019 § 25 п. 2: із before initial з- (свистячий).",
        },
    ],
    "а у тебе": [
        {
            "word": "а в тебе",
            "entry": None,
            "pos": None,
            "lemma": None,
            "kind": "phrase",
            "reason": None,
            "why": "Правопис 2019 § 23 п. 2.6: в after vowel а before consonant т; A1 plan writes «А в тебе?».",
        },
    ],
    "брати душ": [
        {
            "word": "приймати душ",
            "entry": None,
            "pos": None,
            "lemma": None,
            "kind": "phrase",
            "reason": None,
            "why": "Ukrainian collocation attested in school textbooks (5–11 kl., e.g. 5-klas-etyka, 6/7-klas-zdorovia, 8-klas-ukrmova); «брати душ» has 0 hits.",
        },
    ],
    "та": [
        {
            "add": True,
            "word": "та",
            "entry": 387967,
            "pos": "adj",
            "lemma": "той",
            "kind": "word",
            "lesson": 20,
            "reason": None,
            "why": "Lesson 20 demonstrative ('Та книга стара'): second use beside conjunction та (W-052).",
        },
    ],
    "його": [
        {
            "add": True,
            "word": "його",
            "entry": 60367,
            "pos": "noun",
            "lemma": "він",
            "kind": "word",
            "lesson": 12,
            "reason": None,
            "why": "Lessons 12, 50 ('Його звати…', 'Я чекаю його'): form of він beside possessive його (W-232).",
        },
    ],
    "її": [
        {
            "add": True,
            "word": "її",
            "entry": 65760,
            "pos": "noun",
            "lemma": "вона",
            "kind": "word",
            "lesson": 12,
            "reason": None,
            "why": "Lessons 12, 50 ('Її звати…', 'Я знаю її'): form of вона beside possessive її (W-278).",
        },
    ],
    "це": [
        {
            "add": True,
            "word": "це",
            "entry": 416048,
            "pos": "adj",
            "lemma": "цей",
            "kind": "word",
            "lesson": 20,
            "reason": None,
            "why": "Lesson 20 neuter demonstrative ('Це вікно'): form of цей beside pronoun це (W-286).",
        },
    ],
    "що": [
        {
            "add": True,
            "word": "що",
            "entry": 429016,
            "pos": "conj",
            "lemma": "що",
            "kind": "word",
            "lesson": 57,
            "reason": None,
            "why": "Lesson 57 conjunction ('Я думаю, що все готово'): conj 429016 beside pronoun що (W-164).",
        },
    ],
    "сім'я": [
        {
            "add": True,
            "word": "сім'я",
            "entry": 359285,
            "pos": "noun",
            "lemma": "сім'я",
            "kind": "word",
            "lesson": 3,
            "reason": None,
            "why": "Lesson 3 stress contrast ('Сі́м'я і сім'я́'): neuter noun 359285 beside feminine сім'я́ (W-138).",
        },
    ],
    "скільки": [
        {
            "entry": 360599,
            "pos": "numr",
            "lemma": "скільки",
            "kind": "word",
            "reason": None,
            "why": "Lesson 19 ('Скільки коштує?', 'Скільки тобі років?'): numeral 360599, not adverb 360598.",
        },
    ],
    "ото": [
        {
            "entry": None,
            "pos": None,
            "lemma": None,
            "kind": "word",
            "reason": "no_vesum_entry",
            "why": "Lesson 20 lists ото as neuter of отой, but УМІФ/СУМ-20 give оте; must not carry particle 258160.",
        },
    ],
    "хочу": [
        {
            "entry": 414329,
            "pos": "verb",
            "lemma": "хотіти",
            "kind": "word",
            "reason": None,
            "why": "Lesson 26 present tense of хотіти (414329), not хтіти (415170).",
        },
    ],
    "хочеш": [
        {
            "entry": 414329,
            "pos": "verb",
            "lemma": "хотіти",
            "kind": "word",
            "reason": None,
            "why": "Lesson 26 present tense of хотіти (414329), not хтіти (415170).",
        },
    ],
    "хоче": [
        {
            "entry": 414329,
            "pos": "verb",
            "lemma": "хотіти",
            "kind": "word",
            "reason": None,
            "why": "Lesson 26 present tense of хотіти (414329), not хтіти (415170).",
        },
    ],
    "хочемо": [
        {
            "entry": 414329,
            "pos": "verb",
            "lemma": "хотіти",
            "kind": "word",
            "reason": None,
            "why": "Lesson 26 present tense of хотіти (414329), not хтіти (415170).",
        },
    ],
    "хочете": [
        {
            "entry": 414329,
            "pos": "verb",
            "lemma": "хотіти",
            "kind": "word",
            "reason": None,
            "why": "Lesson 26 present tense of хотіти (414329), not хтіти (415170).",
        },
    ],
    "хочуть": [
        {
            "entry": 414329,
            "pos": "verb",
            "lemma": "хотіти",
            "kind": "word",
            "reason": None,
            "why": "Lesson 26 present tense of хотіти (414329), not хтіти (415170).",
        },
    ],
    "сьома": [
        {
            "entry": 380434,
            "pos": "adj",
            "lemma": "сьомий",
            "kind": "word",
            "reason": None,
            "why": "Lesson 31 telling time ('Зараз сьома'): ordinal сьомий (380434), not instrumental of сім.",
        },
    ],
    "лавра": [
        {
            "entry": 183425,
            "pos": "noun",
            "lemma": "лавра",
            "kind": "name",
            "reason": None,
            "why": "Lesson 65 ('Я хочу побачити Лавру в Києві'): monastery in Kyiv (VESUM 183425 лавра), not the river Лавра (183424).",
        },
    ],
    "пане": [
        {
            "entry": 260752,
            "pos": "noun",
            "lemma": "пан",
            "kind": "word",
            "reason": None,
            "why": "Lesson 52 vocative ('Добрий день, пане Іване!'): noun пан (260752), not паня.",
        },
    ],
    "друзі": [
        {
            "entry": 105869,
            "pos": "noun",
            "lemma": "друг",
            "kind": "word",
            "reason": None,
            "why": "Lesson 57 ('Друзі, добрий день!'): plural/vocative of друг (105869), not друза.",
        },
    ],
    "ранку": [
        {
            "entry": 330855,
            "pos": "noun",
            "lemma": "ранок",
            "kind": "word",
            "reason": None,
            "why": "Lesson 31 ('О сьомій ранку'): genitive of ранок (330855), not ранка.",
        },
    ],
    "гривні": [
        {
            "entry": 83682,
            "pos": "noun",
            "lemma": "гривня",
            "kind": "word",
            "reason": None,
            "why": "Lesson 19 ('Дві гривні'): form of гривня (83682), not гривна.",
        },
    ],
    "зустрінемося": [
        {
            "entry": 150972,
            "pos": "verb",
            "lemma": "зустрітися",
            "kind": "word",
            "reason": None,
            "why": "Lesson 61 ('Давай зустрінемося о п'ятій'): future of зустрітися (150972), not зустрінутися.",
        },
    ],
    "відколи": [
        {
            "entry": 55066,
            "pos": "adv",
            "lemma": "відколи",
            "kind": "word",
            "reason": None,
            "why": "Lesson 54 direct questions ('Відколи ти тут?'): adverb 55066, not conjunction 55067.",
        },
    ],
    "один бік": [
        {
            "word": "в один бік",
            "entry": None,
            "pos": None,
            "lemma": None,
            "kind": "phrase",
            "reason": None,
            "why": "Lesson 43 ('В один бік чи туди й назад?'): taught phrase is в один бік.",
        },
    ],
}


def normalize_key(text: str) -> str:
    """Comparison key: NFC, no stress marks, ASCII apostrophe, lowercase, no trailing `! ? . …`."""
    cleaned = unicodedata.normalize("NFC", text).replace(ACUTE, "")
    cleaned = cleaned.replace("’", "'").replace("ʼ", "'").replace("`", "'")
    cleaned = " ".join(cleaned.strip().lower().split())
    return TRAILING_PUNCT_RE.sub("", cleaned).strip()


def _clean_display(text: str) -> str:
    cleaned = unicodedata.normalize("NFC", text).replace(ACUTE, "")
    cleaned = cleaned.replace("’", "'").replace("ʼ", "'").replace("`", "'")
    return " ".join(cleaned.strip().split())


def read_repo_bytes(root: Path, rel: str) -> bytes:
    path = root / rel
    if path.exists():
        return path.read_bytes()
    if (root / ".git").exists():
        try:
            return subprocess.check_output(
                ["git", "-C", str(root), "show", f"HEAD:{rel}"],
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            raise FileNotFoundError(str(path)) from exc
    raise FileNotFoundError(str(path))


def _list_plan_files(root: Path) -> list[str]:
    """Return sorted repo-relative paths matching `plans/a1-plan-v4*.md` on disk or in `HEAD`."""
    rels: set[str] = set()
    plans_dir = root / "plans"
    if plans_dir.is_dir():
        for path in plans_dir.glob("a1-plan-v4*.md"):
            if path.is_file():
                rels.add(f"plans/{path.name}")
    if (root / ".git").exists():
        try:
            listing = subprocess.check_output(
                ["git", "-C", str(root), "ls-tree", "--name-only", "HEAD", "plans/"],
                stderr=subprocess.DEVNULL,
                timeout=30,
            ).decode("utf-8")
        except subprocess.CalledProcessError, subprocess.TimeoutExpired:
            listing = ""
        for line in listing.splitlines():
            rel = line.strip()
            if rel.startswith("plans/") and fnmatch.fnmatch(rel.removeprefix("plans/"), "a1-plan-v4*.md"):
                rels.add(rel)
    return sorted(rels)


def _list_identity_files(root: Path) -> list[str]:
    """Return sorted repo-relative paths matching `registry/atlas/identity/*.json` on disk or in `HEAD`."""
    rels: set[str] = set()
    identity_dir = root / IDENTITY_DIR
    if identity_dir.is_dir():
        for path in identity_dir.glob("*.json"):
            if path.is_file():
                rels.add(f"{IDENTITY_DIR}/{path.name}")
    if (root / ".git").exists():
        try:
            listing = subprocess.check_output(
                ["git", "-C", str(root), "ls-tree", "--name-only", "HEAD", f"{IDENTITY_DIR}/"],
                stderr=subprocess.DEVNULL,
                timeout=30,
            ).decode("utf-8")
        except subprocess.CalledProcessError, subprocess.TimeoutExpired:
            listing = ""
        for line in listing.splitlines():
            rel = line.strip()
            if rel.startswith(f"{IDENTITY_DIR}/") and fnmatch.fnmatch(rel.removeprefix(f"{IDENTITY_DIR}/"), "*.json"):
                rels.add(rel)
    return sorted(rels)


def parse_plan_lessons(plan_text: str) -> tuple[dict[int, list[int]], dict[str, int]]:
    """Return `(old_module_to_lessons, section1_word_to_first_lesson)` from `plans/a1-plan-v4.md`."""
    old_to_lessons: dict[int, list[int]] = defaultdict(list)
    for line in plan_text.splitlines():
        if not re.match(r"^\|\s*\d+\s*\|", line):
            continue
        cols = [col.strip() for col in line.strip().strip("|").split("|")]
        if len(cols) < 5:
            continue
        lesson = int(cols[0])
        old_col = cols[-2]
        for token in re.findall(r"\d+", old_col):
            old_to_lessons[int(token)].append(lesson)
    sec1_first: dict[str, int] = {}
    if "## Section 1 in detail" in plan_text:
        sec1 = plan_text.split("## Section 1 in detail", 1)[1]
        if "## Open items" in sec1:
            sec1 = sec1.split("## Open items", 1)[0]
        current_lesson: int | None = None
        for line in sec1.splitlines():
            heading = re.match(r"^### Lesson (\d+)\.", line)
            if heading:
                current_lesson = int(heading.group(1))
                continue
            words_line = re.match(r"^- \*\*Words to (?:read|use|recognise):\*\*\s*(.+)$", line)
            if words_line and current_lesson is not None:
                raw = words_line.group(1).strip().rstrip(".")
                for item in raw.split(","):
                    key = normalize_key(item)
                    if key:
                        sec1_first.setdefault(key, current_lesson)
    return dict(old_to_lessons), sec1_first


CYRILLIC_RE = re.compile(r"[А-ЯІЇЄҐа-яіїєґ]")
PAREN_GLOSS_RE = re.compile(r"\([^)]*\)")
PLAN_WORDS_LINE_RE = re.compile(r"^- \*\*Words to (?:read|use|recognise):\*\*\s*(.+)$")
LESSON_HEADING_RE = re.compile(r"^### Lesson (\d+)\.")


def _extract_plan_items(raw: str) -> list[str]:
    """Extract ordered Ukrainian word/phrase keys from one plan `Words to ...` bullet line."""
    no_gloss = PAREN_GLOSS_RE.sub("", raw).replace("`", "").strip().rstrip(".")
    out: list[str] = []
    for chunk in re.split(r"[,;/]", no_gloss):
        text = chunk.strip()
        if not CYRILLIC_RE.search(text):
            continue
        # Strip leading English framing prose (e.g. "and four form words for Lesson 14: ім'я").
        if ":" in text and not CYRILLIC_RE.search(text.split(":", 1)[0]):
            text = text.split(":", 1)[1].strip()
        # Split pairs joined by English "and"/"or" or spaced dash ("стіл – столи").
        for sub in re.split(r"\s+(?:and|or|in)\s+|\s+[–—]\s+", text):
            cleaned = re.sub(r"\b[A-Za-z][A-Za-z0-9'-]*\b", "", sub).strip()
            if not CYRILLIC_RE.search(cleaned):
                continue
            key = normalize_key(cleaned)
            if key:
                out.append(key)
    return out


def parse_plan_word_order(root: Path = ROOT) -> dict[int, dict[str, int]]:
    """Return `{lesson_number: {normalized_word: order_index}}` from `plans/a1-plan-v4*.md`."""
    order: dict[int, dict[str, int]] = {}
    for rel in _list_plan_files(root):
        try:
            text = read_repo_bytes(root, rel).decode("utf-8")
        except FileNotFoundError:
            continue
        if rel == PLAN:
            if "## Section 1 in detail" not in text:
                continue
            text = text.split("## Section 1 in detail", 1)[1]
            if "## Open items" in text:
                text = text.split("## Open items", 1)[0]
        current_lesson: int | None = None
        for line in text.splitlines():
            heading = LESSON_HEADING_RE.match(line)
            if heading:
                current_lesson = int(heading.group(1))
                continue
            words_line = PLAN_WORDS_LINE_RE.match(line)
            if words_line and current_lesson is not None:
                bucket = order.setdefault(current_lesson, {})
                for key in _extract_plan_items(words_line.group(1)):
                    bucket.setdefault(key, len(bucket))
    return order


def _load_existing_ids(
    root: Path,
    inventory: dict[str, Any],
    existing_words: dict[str, Any] | None,
) -> dict[str, Any]:
    """Collect existing `wc_` IDs read-only from selection, pilot, identity registry, and prior words.json."""
    sel_by_word_id: dict[str, str] = {}
    by_sp_entry: dict[tuple[str, int], str] = {}
    by_sp_pos_candidates: dict[tuple[str, str], set[str]] = defaultdict(set)
    reserved: set[str] = set()

    try:
        sel_raw = read_repo_bytes(root, SELECTION)
    except FileNotFoundError:
        sel_raw = None
    if sel_raw is not None:
        selection = json.loads(sel_raw.decode("utf-8"))
        for rec in selection.get("records") or []:
            card_id = rec.get("card_id")
            if not card_id:
                continue
            reserved.add(card_id)
            sel_by_word_id[rec["word_id"]] = card_id
            sp = normalize_key(rec["text"])
            eid = (rec.get("entry") or {}).get("entry_id")
            if eid is not None:
                by_sp_entry[(sp, int(eid))] = card_id
            if rec.get("pos"):
                by_sp_pos_candidates[(sp, rec["pos"])].add(card_id)

    try:
        pilot_raw = read_repo_bytes(root, PILOT)
    except FileNotFoundError:
        pilot_raw = None
    if pilot_raw is not None:
        pilot = json.loads(pilot_raw.decode("utf-8"))
        for group in (pilot.get("homonym_cards") or {}).values():
            for card in group.get("cards") or []:
                if card.get("card_id"):
                    reserved.add(card["card_id"])

    for rel in _list_identity_files(root):
        try:
            id_raw = read_repo_bytes(root, rel)
        except FileNotFoundError:
            continue
        doc = json.loads(id_raw.decode("utf-8"))
        for entry in doc.get("entries") or []:
            card_id = entry.get("card_id")
            if not card_id:
                continue
            reserved.add(card_id)
            if entry.get("state") != "active":
                continue
            kac = entry.get("key_at_creation") or {}
            sp = normalize_key(kac.get("spelling") or "")
            pos = kac.get("pos")
            if sp and pos:
                by_sp_pos_candidates[(sp, pos)].add(card_id)
            for sk in kac.get("source_keys") or []:
                key_val = str(sk.get("key") or "")
                if sk.get("source_id") == "vesum" and key_val.startswith("vesum:entry:"):
                    eid = int(key_val.rsplit(":", 1)[1])
                    by_sp_entry.setdefault((sp, eid), card_id)

    for row in inventory.get("rows") or []:
        mapping = row.get("mapping") or {}
        pm = mapping.get("pilot") or {}
        if pm.get("reason") == "authenticated_pilot_match" and pm.get("card_id") and mapping.get("entry_id"):
            sp = normalize_key(mapping.get("lemma") or row["key"])
            by_sp_entry.setdefault((sp, int(mapping["entry_id"])), pm["card_id"])
            reserved.add(pm["card_id"])

    by_sp_pos = {key: next(iter(ids)) for key, ids in by_sp_pos_candidates.items() if len(ids) == 1}

    prior_by_sig: dict[tuple[str, str, int | None], str] = {}
    prior_by_key_unique: dict[str, set[str]] = defaultdict(set)
    if existing_words:
        for row in existing_words.get("rows") or []:
            card_id = row.get("card_id")
            if not card_id or not CARD_ID_RE.fullmatch(card_id):
                continue
            reserved.add(card_id)
            k = normalize_key(row["word"])
            prior_by_sig[(k, row.get("pos") or "", row.get("entry"))] = card_id
            prior_by_key_unique[k].add(card_id)
    prior_by_key = {key: next(iter(ids)) for key, ids in prior_by_key_unique.items() if len(ids) == 1}

    return {
        "sel_by_word_id": sel_by_word_id,
        "by_sp_entry": by_sp_entry,
        "by_sp_pos": by_sp_pos,
        "prior_by_sig": prior_by_sig,
        "prior_by_key": prior_by_key,
        "reserved": reserved,
    }


def _mint_card_id(used: set[str]) -> str:
    while True:
        candidate = "wc_" + "".join(secrets.choice(ALPHABET) for _ in range(12))
        if candidate not in used:
            used.add(candidate)
            return candidate


def _inventory_pos(rows: list[dict[str, Any]], context_pos: dict[str, str]) -> str | None:
    mapped = {str(r["mapping"]["pos"]) for r in rows if r["mapping"].get("pos")}
    if len(mapped) == 1:
        return next(iter(mapped))
    inferred = set()
    for r in rows:
        raw = (r.get("source") or {}).get("pos")
        if raw and raw in context_pos:
            inferred.add(context_pos[raw])
    return next(iter(inferred)) if len(inferred) == 1 else None


def _is_withheld_store_record(item: dict[str, Any]) -> bool:
    """True when a `_words.yaml` record is marked not for learners (`learner: false`)."""
    if item.get("learner") is False:
        return True
    forms = item.get("forms") or []
    return bool(forms) and all(f.get("learner") is False for f in forms)


def _is_proper_only_word(token: str, readers: Any) -> bool:
    """True when VESUM knows `token` as a proper name and has no clean common-word reading."""
    if readers is None or not hasattr(readers, "analyses") or not token:
        return False
    cap_analyses = readers.analyses(token)
    low_analyses = readers.analyses(token.lower()) if token.lower() != token else []
    all_analyses = [*cap_analyses, *low_analyses]
    if not all_analyses:
        return False
    has_prop = any("prop" in tag_parts(a["tags"]) and nonstandard(a["tags"]) is None for a in all_analyses)
    has_common = any(is_clean(a["tags"]) for a in all_analyses)
    return has_prop and not has_common


def _phrase_display(
    norm_key: str,
    raw_candidates: list[str],
    *,
    is_holiday: bool = False,
    readers: Any = None,
) -> str:
    """Format a phrase headword as running text while keeping capital letters in names and feasts."""
    for raw in raw_candidates:
        cleaned = TRAILING_PUNCT_RE.sub("", _clean_display(raw)).strip()
        if not cleaned or normalize_key(cleaned) != norm_key:
            continue
        tokens = PHRASE_WORD_RE.findall(cleaned)
        if any(tok[:1].isupper() for tok in tokens[1:]):
            return cleaned
        if is_holiday and cleaned[:1].isupper():
            return cleaned
        if tokens and tokens[0][:1].isupper() and _is_proper_only_word(tokens[0], readers):
            return cleaned
    return norm_key


def _inventory_display(
    norm_key: str,
    rows: list[dict[str, Any]],
    kind: str,
    *,
    store_rows: list[dict[str, Any]] | None = None,
    readers: Any = None,
) -> str:
    if kind == "name":
        for r in rows:
            lemma = (r.get("mapping") or {}).get("lemma")
            if lemma and normalize_key(lemma) == norm_key:
                return _clean_display(lemma)
        for r in rows:
            src = r.get("source") or {}
            src_word = src.get("word") or src.get("lemma")
            if src_word and normalize_key(str(src_word)) == norm_key:
                return _clean_display(str(src_word))
    is_holiday = any("/holidays/" in str(r.get("id") or "") for r in rows)
    if kind == "phrase":
        raw_cands = [
            str((r.get("source") or {}).get("word") or "") for r in rows if (r.get("source") or {}).get("word")
        ]
        for item in store_rows or []:
            raw = item.get("text") or item.get("lemma")
            if raw:
                raw_cands.append(str(raw))
        return _phrase_display(norm_key, raw_cands, is_holiday=is_holiday, readers=readers)
    if kind == "word" and is_holiday:
        for r in rows:
            src = r.get("source") or {}
            src_word = src.get("word") or src.get("lemma")
            if src_word:
                cleaned = _clean_display(str(src_word))
                if cleaned[:1].isupper() and normalize_key(cleaned) == norm_key:
                    return cleaned
        if readers is not None and hasattr(readers, "ulif_entries"):
            ulifs = [e for e in readers.ulif_entries(norm_key) if e.get("status") == "ok" and e.get("headword")]
            if ulifs and all(str(e["headword"])[:1].isupper() for e in ulifs):
                cleaned = _clean_display(str(ulifs[0]["headword"]))
                if normalize_key(cleaned) == norm_key:
                    return cleaned
    return norm_key


def _row_lesson(
    norm_key: str,
    inv_rows: list[dict[str, Any]],
    mod_num: dict[str, int],
    old_to_lessons: dict[int, list[int]],
    sec1_first: dict[str, int],
) -> tuple[int | None, set[int]]:
    old_mods: set[int] = set()
    lessons: list[int] = []
    for r in inv_rows:
        match = MOD_SLUG_RE.search(r["id"])
        if match and match.group(1) in mod_num:
            num = mod_num[match.group(1)]
            old_mods.add(num)
            lessons.extend(old_to_lessons.get(num, []))
    if norm_key in sec1_first:
        lessons.append(sec1_first[norm_key])
    return (min(lessons) if lessons else None), old_mods


def _is_single_word_phrase(row: dict[str, Any]) -> bool:
    """True for a row marked `phrase` that is a single word (not multi-word and not a slash pair like `в/у`)."""
    if row["kind"] != "phrase":
        return False
    text = str(row["word"]).strip()
    return bool(text) and " " not in text and "/" not in text


def _vesum_lookup_key(word: str) -> str:
    return normalize_key(word).rstrip("!?.…")


def _resolve_vesum_name(row: dict[str, Any], readers: Any) -> tuple[str, str] | None:
    """Resolve an entryless `name` row via VESUM `:prop` entries.

    Returns `(lemma_key, lemma_display)` when the row is an inflected form (e.g. vocative «Олено»)
    pointing to a single proper-name lemma with multiple `:prop` entries; otherwise updates `row`
    in place and returns None.
    """
    raw = str(row["word"]).strip()
    key = _vesum_lookup_key(raw)
    analyses = list(readers.analyses(raw))
    if raw and raw[0].islower():
        cap = raw[:1].upper() + raw[1:]
        analyses.extend(readers.analyses(cap))
    prop_analyses = [a for a in analyses if "prop" in tag_parts(a["tags"]) and nonstandard(a["tags"]) is None]
    if not prop_analyses:
        return None
    own_prop = sorted(
        {
            (int(a["entry_id"]), _clean_display(str(a["lemma"])), str(a["pos"]))
            for a in prop_analyses
            if normalize_key(a["lemma"]) == key
        }
    )
    if len(own_prop) == 1:
        eid, lemma_disp, pos = own_prop[0]
        row["entry"] = eid
        row["pos"] = pos
        row["word"] = lemma_disp
        row["reason"] = None
        return None
    if len(own_prop) > 1:
        row["pos"] = None
        row["reason"] = "several_dictionary_entries"
        return None

    prop_lemmas = sorted({(normalize_key(a["lemma"]), _clean_display(str(a["lemma"]))) for a in prop_analyses})
    if len(prop_lemmas) == 1:
        lemma_key, lemma_disp = prop_lemmas[0]
        prop_eids = sorted({(int(a["entry_id"]), str(a["pos"])) for a in prop_analyses})
        row["reason"] = None
        if len(prop_eids) == 1:
            row["entry"], row["pos"] = prop_eids[0]
            row["_lemma"] = lemma_disp
            return None
        row["pos"] = prop_eids[0][1]
        return lemma_key, lemma_disp
    row["pos"] = None
    row["reason"] = "form_several_headwords"
    return None


def _resolve_vesum_unresolved(row: dict[str, Any], readers: Any) -> bool:
    """Resolve an entryless row using VESUM clean entries, correcting POS when needed.

    Returns True when VESUM matched the spelling (resolved an entry or recorded a VESUM reason).
    """
    key = _vesum_lookup_key(row["word"])
    analyses = readers.analyses(key)
    own = sorted(
        {
            (int(a["entry_id"]), str(a["pos"]))
            for a in analyses
            if normalize_key(a["lemma"]) == key and is_clean(a["tags"])
        }
    )
    if own:
        if row.get("pos"):
            same_pos = [item for item in own if item[1] == row["pos"]]
            if len(same_pos) == 1:
                row["entry"], row["pos"] = same_pos[0]
                return True
            if len(same_pos) > 1:
                row["pos"] = None
                row["reason"] = "several_dictionary_entries"
                return True
        if len(own) == 1:
            row["entry"], row["pos"] = own[0]
            return True
        row["pos"] = None
        row["reason"] = "several_dictionary_entries"
        return True

    clean_forms = sorted(
        {(int(a["entry_id"]), str(a["lemma"]), str(a["pos"])) for a in analyses if is_clean(a["tags"])}
    )
    if len(clean_forms) == 1:
        eid, lemma, pos = clean_forms[0]
        row["entry"] = eid
        row["pos"] = pos
        row["_lemma"] = lemma
        return True
    distinct_lemmas = {normalize_key(lem) for _, lem, _ in clean_forms}
    if len(distinct_lemmas) > 1:
        row["pos"] = None
        row["reason"] = "form_several_headwords"
        return True
    if len(clean_forms) > 1:
        row["pos"] = None
        row["reason"] = "several_dictionary_entries"
        return True
    if analyses:
        row["reason"] = "vesum_nonstandard_only"
        return True
    return False


def _apply_decided_rows(draft_rows: list[dict[str, Any]]) -> None:
    """Apply `DECIDED_ROWS` overrides and additions to rows present in `draft_rows`."""
    present_keys = {normalize_key(row["word"]) for row in draft_rows}
    for row in draft_rows:
        key = normalize_key(row["word"])
        specs = DECIDED_ROWS.get(key) or ()
        own_spec = next((spec for spec in specs if not spec.get("add")), None)
        if own_spec is None:
            continue
        if own_spec.get("word") and normalize_key(own_spec["word"]) != key:
            row["_prior_key"] = key
            row["word"] = own_spec["word"]
        row["entry"] = own_spec["entry"]
        row["pos"] = own_spec["pos"]
        row["kind"] = own_spec["kind"]
        row["reason"] = own_spec["reason"]
        row["_lemma"] = own_spec.get("lemma")
        row["_decided"] = True
        if row["entry"] is not None:
            row.pop("_curated_vesum", None)
    for key, specs in DECIDED_ROWS.items():
        if key not in present_keys:
            continue
        for spec in specs:
            if not spec.get("add"):
                continue
            draft_rows.append(
                {
                    "word": spec["word"],
                    "pos": spec["pos"],
                    "entry": spec["entry"],
                    "kind": spec["kind"],
                    "lesson": spec.get("lesson"),
                    "word_id": None,
                    "reason": spec["reason"],
                    "_lemma": spec.get("lemma"),
                    "_decided": True,
                }
            )


def _apply_form_and_vesum_rules(
    draft_rows: list[dict[str, Any]],
    *,
    readers: Any = None,
    existing_words: dict[str, Any] | None = None,
) -> tuple[
    dict[int, tuple[str, str, int, str | None, str]],
    dict[int, tuple[str, str, str]],
]:
    """Apply decided rows, VESUM entry resolution, name vocatives, and inflected form rules.

    Returns `(form_targets, key_targets)`:
    - `form_targets`: `row_index -> (lemma_key, lemma_display, entry_id, pos, kind)`
    - `key_targets`: `row_index -> (target_key, target_display, target_kind)` for name vocatives
      pointing to a proper-name headword with multiple `:prop` entries.
    """
    _apply_decided_rows(draft_rows)

    prior_by_key: dict[str, dict[str, Any]] = {}
    prior_by_cid: dict[str, dict[str, Any]] = {}
    if existing_words:
        for prow in existing_words.get("rows") or []:
            if prow.get("card_id"):
                prior_by_cid[str(prow["card_id"])] = prow
            prior_by_key.setdefault(normalize_key(prow["word"]), prow)

    key_targets: dict[int, tuple[str, str, str]] = {}

    # Step 1: Resolve entryless words, single-word `phrase` rows, and `name` rows via VESUM
    # (or preserve prior VESUM/display resolutions when running offline).
    for idx, row in enumerate(draft_rows):
        if row.get("_decided"):
            continue
        key = normalize_key(row["word"])
        if readers is None and existing_words and row["kind"] == "word":
            prow = prior_by_key.get(key)
            if prow is not None and str(prow.get("word") or "")[:1].isupper() and row["word"][:1].islower():
                row["word"] = str(prow["word"])

        if row["kind"] == "name" and row["entry"] is None:
            if readers is not None:
                name_link = _resolve_vesum_name(row, readers)
                if name_link is not None:
                    key_targets[idx] = (name_link[0], name_link[1], "name")
            elif existing_words:
                prow = prior_by_key.get(key)
                if prow is not None:
                    if prow.get("word") and normalize_key(prow["word"]) == key:
                        row["word"] = prow["word"]
                    if prow.get("entry") is not None:
                        row["entry"] = int(prow["entry"])
                        row["pos"] = prow.get("pos")
                        row["reason"] = prow.get("reason")
                        if prow.get("form_of") and str(prow["form_of"]) in prior_by_cid:
                            row["_lemma"] = prior_by_cid[str(prow["form_of"])]["word"]
                    elif prow.get("form_of") and str(prow["form_of"]) in prior_by_cid:
                        trow = prior_by_cid[str(prow["form_of"])]
                        row["pos"] = prow.get("pos")
                        row["reason"] = prow.get("reason")
                        key_targets[idx] = (normalize_key(trow["word"]), trow["word"], "name")
                    elif prow.get("reason"):
                        row["reason"] = prow.get("reason")
            continue

        single_phrase = _is_single_word_phrase(row)
        if row["entry"] is not None or (row["kind"] != "word" and not single_phrase):
            continue
        if readers is not None:
            if row["reason"] is None:
                if _resolve_vesum_unresolved(row, readers) and single_phrase:
                    row["kind"] = "word"
            elif row["reason"] == "several_dictionary_entries":
                analyses = readers.analyses(_vesum_lookup_key(row["word"]))
                has_own = any(normalize_key(a["lemma"]) == key and is_clean(a["tags"]) for a in analyses)
                clean_lemmas = {normalize_key(a["lemma"]) for a in analyses if is_clean(a["tags"])}
                if not has_own and len(clean_lemmas) >= 2:
                    row["reason"] = "form_several_headwords"
        elif existing_words:
            prow = prior_by_key.get(key)
            if prow is None:
                continue
            if single_phrase and prow.get("kind") == "word":
                row["kind"] = "word"
            if row["reason"] is None:
                if prow.get("entry") is not None:
                    row["entry"] = int(prow["entry"])
                    row["pos"] = prow.get("pos")
                    row["reason"] = prow.get("reason")
                    if prow.get("form_of") and str(prow["form_of"]) in prior_by_cid:
                        row["_lemma"] = prior_by_cid[str(prow["form_of"])]["word"]
                elif prow.get("reason"):
                    row["reason"] = prow.get("reason")
                    if prow.get("pos") is None:
                        row["pos"] = None
            elif row["reason"] == "several_dictionary_entries" and prow.get("reason") == "form_several_headwords":
                row["reason"] = "form_several_headwords"

    # Step 2: Identify inflected form rows (`word` != lemma of its VESUM entry).
    form_targets: dict[int, tuple[str, str, int, str | None, str]] = {}
    for idx, row in enumerate(draft_rows):
        if idx in key_targets or row["entry"] is None or row.get("_curated_vesum"):
            continue
        key = _vesum_lookup_key(row["word"])
        entry_id = int(row["entry"])
        lemma_raw: str | None = row.get("_lemma")
        if readers is not None and not row.get("_decided"):
            e_forms = readers.entry_forms(entry_id)
            if e_forms and e_forms[0].get("lemma"):
                lemma_raw = str(e_forms[0]["lemma"])
        if not lemma_raw:
            continue
        lemma_key = normalize_key(lemma_raw)
        if lemma_key == key:
            continue

        if readers is not None and row["kind"] != "name" and not row.get("_decided"):
            analyses = readers.analyses(key)
            pos_filter = row.get("pos")
            own_clean = sorted(
                {
                    (int(a["entry_id"]), str(a["pos"]))
                    for a in analyses
                    if normalize_key(a["lemma"]) == key
                    and is_clean(a["tags"])
                    and (not pos_filter or a["pos"] == pos_filter)
                }
            )
            if own_clean:
                if len(own_clean) == 1:
                    row["entry"], row["pos"] = own_clean[0]
                else:
                    row["entry"] = None
                    row["pos"] = None
                    row["reason"] = "several_dictionary_entries"
                continue
            matching_lemmas = {
                normalize_key(a["lemma"])
                for a in analyses
                if is_clean(a["tags"]) and (not pos_filter or a["pos"] == pos_filter)
            }
            if len(matching_lemmas) > 1:
                row["entry"] = None
                row["pos"] = None
                row["reason"] = "form_several_headwords"
                continue

        lemma_display = _clean_display(lemma_raw) if row["kind"] == "name" else lemma_key
        form_targets[idx] = (lemma_key, lemma_display, entry_id, row.get("pos"), row["kind"])

    return form_targets, key_targets


def build_word_list(
    root: Path = ROOT,
    *,
    existing_words: dict[str, Any] | None = None,
    readers: Any = None,
) -> dict[str, Any]:
    """Build the canonical A1 plan 4.1 word list document from Git inputs and (when available) VESUM."""
    inv_bytes = read_repo_bytes(root, INVENTORY)
    store_bytes = read_repo_bytes(root, WORD_STORE)
    plan_bytes = read_repo_bytes(root, PLAN)
    cur_bytes = read_repo_bytes(root, CURRICULUM)

    inventory = json.loads(inv_bytes.decode("utf-8"))
    word_store = yaml.safe_load(store_bytes.decode("utf-8"))
    plan_text = plan_bytes.decode("utf-8")
    curriculum = yaml.safe_load(cur_bytes.decode("utf-8"))

    a1_v1_modules = curriculum["levels"]["a1-v1"]["modules"]
    mod_num = {slug: idx + 1 for idx, slug in enumerate(a1_v1_modules)}
    old_to_lessons, sec1_first = parse_plan_lessons(plan_text)
    context_pos: dict[str, str] = (inventory.get("normalization") or {}).get("context_pos") or {}

    if existing_words is None and (root / WORDS_FILE).exists():
        existing_words = json.loads((root / WORDS_FILE).read_text())
    id_tables = _load_existing_ids(root, inventory, existing_words)

    inv_by_key: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in inventory["rows"]:
        inv_by_key[normalize_key(row["key"])].append(row)

    store_by_key: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in word_store["words"]:
        text = item.get("lemma") or item.get("text")
        require(text, f"word_store_missing_text:{item.get('id')}")
        if _is_withheld_store_record(item):
            continue
        store_by_key[normalize_key(text)].append(item)

    all_keys = sorted(set(inv_by_key) | set(store_by_key))
    left_out_45: list[str] = []
    draft_rows: list[dict[str, Any]] = []

    for key in all_keys:
        inv_rows = inv_by_key.get(key, [])
        store_rows = store_by_key.get(key, [])
        lesson, old_mods = _row_lesson(key, inv_rows, mod_num, old_to_lessons, sec1_first)

        # Old module 45 has no A1 lesson: words used only there (not in _words.yaml or Section 1) are left out.
        if not store_rows and old_mods == {45} and key not in sec1_first:
            left_out_45.append(key)
            continue

        # Curated VESUM-backed entries from `_words.yaml` keep their exact POS, VESUM entry, and word_id.
        vesum_store = [
            item
            for item in store_rows
            if isinstance(item.get("entry"), dict) and item["entry"].get("source") == "vesum"
        ]
        if vesum_store:
            for item in vesum_store:
                proper = any("prop" in f["tags"].split(":") for f in item.get("forms") or [])
                inv_name = any(r["mapping"]["kind"] == "name" for r in inv_rows)
                kind = "name" if (proper or inv_name) else "word"
                word = _clean_display(item["lemma"])
                draft_rows.append(
                    {
                        "word": word,
                        "pos": item.get("pos"),
                        "entry": int(item["entry"]["entry_id"]),
                        "kind": kind,
                        "lesson": lesson,
                        "word_id": item["id"],
                        "reason": None,
                        "_curated_vesum": True,
                    }
                )
            continue

        # Formula entries from `_words.yaml` (no VESUM entry) or inventory-only entries.
        if store_rows and not inv_rows:
            item = store_rows[0]
            raw_text = str(item.get("text") or item.get("lemma") or key)
            row_kind = "phrase" if item.get("kind") == "formula" or " " in key else "word"
            text = (
                _phrase_display(key, [raw_text], readers=readers)
                if row_kind == "phrase" and " " in key
                else _clean_display(raw_text)
            )
            draft_rows.append(
                {
                    "word": text,
                    "pos": item.get("pos"),
                    "entry": None,
                    "kind": row_kind,
                    "lesson": lesson,
                    "word_id": item["id"],
                    "reason": None,
                }
            )
            continue

        inv_kinds = {r["mapping"]["kind"] for r in inv_rows}
        resolved_eids = sorted({int(r["mapping"]["entry_id"]) for r in inv_rows if r["mapping"].get("entry_id")})
        ambig_rows = [r for r in inv_rows if r["mapping"]["resolution"] == "ambiguous"]
        all_candidates = sorted({int(c) for r in inv_rows for c in (r["mapping"].get("candidates") or [])})

        # Determine kind: name > phrase > word.
        if "name" in inv_kinds:
            kind = "name"
        elif (
            " " in key
            or inv_kinds <= {"phrase", "slash_alternatives"}
            or any(item.get("kind") == "formula" for item in store_rows)
        ):
            kind = "phrase"
        else:
            kind = "word"

        entry_id: int | None = None
        reason: str | None = None
        if len(resolved_eids) > 1:
            reason = "several_dictionary_entries"
        elif len(resolved_eids) == 1:
            # If another row for the same key was ambiguous with candidates disjoint from this entry
            # (e.g. `чи` conj vs part), treat the key as having several VESUM entries.
            eid = resolved_eids[0]
            disjoint = any(r["mapping"].get("candidates") and eid not in r["mapping"]["candidates"] for r in ambig_rows)
            if disjoint:
                reason = "several_dictionary_entries"
            else:
                entry_id = eid
        elif ambig_rows or len(all_candidates) > 1:
            reason = "several_dictionary_entries"

        pos = _inventory_pos(inv_rows, context_pos) if reason != "several_dictionary_entries" else None
        word = _inventory_display(key, inv_rows, kind, store_rows=store_rows, readers=readers)
        word_id = store_rows[0]["id"] if store_rows else None
        resolved_lemmas = sorted(
            {
                _clean_display(str(r["mapping"]["lemma"]))
                for r in inv_rows
                if r["mapping"].get("lemma") and r["mapping"].get("entry_id") == entry_id
            }
        )
        inv_lemma = resolved_lemmas[0] if len(resolved_lemmas) == 1 else None

        draft_rows.append(
            {
                "word": word,
                "pos": pos,
                "entry": entry_id,
                "kind": kind,
                "lesson": lesson,
                "word_id": word_id,
                "reason": reason,
                "_lemma": inv_lemma,
            }
        )

    form_targets, key_targets = _apply_form_and_vesum_rules(draft_rows, readers=readers, existing_words=existing_words)

    # Index existing non-form headword rows and add missing headword rows for linked forms.
    form_indices = set(form_targets) | set(key_targets)
    head_by_key_entry: dict[tuple[str, int], dict[str, Any]] = {}
    head_by_key_kind_unassigned: dict[tuple[str, str], dict[str, Any]] = {}
    heads_by_key_kind: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for idx, row in enumerate(draft_rows):
        if idx in form_indices:
            continue
        k = normalize_key(row["word"])
        heads_by_key_kind[(k, row["kind"])].append(row)
        if row["entry"] is not None:
            head_by_key_entry.setdefault((k, int(row["entry"])), row)
        else:
            head_by_key_kind_unassigned.setdefault((k, row["kind"]), row)

    missing_heads: dict[tuple[str, int], dict[str, Any]] = {}
    missing_key_heads: dict[tuple[str, str], dict[str, Any]] = {}
    form_row_to_head: dict[int, dict[str, Any]] = {}
    for idx, (lemma_key, lemma_display, entry_id, pos, kind) in form_targets.items():
        form_row = draft_rows[idx]
        target = head_by_key_entry.get((lemma_key, entry_id))
        if target is None:
            target = head_by_key_kind_unassigned.get((lemma_key, kind))
        if target is None:
            target = missing_heads.get((lemma_key, entry_id))
            if target is None:
                target = {
                    "word": lemma_display,
                    "pos": pos,
                    "entry": entry_id,
                    "kind": kind,
                    "lesson": form_row.get("lesson"),
                    "word_id": None,
                    "reason": None,
                }
                missing_heads[(lemma_key, entry_id)] = target
            else:
                cur_l = target.get("lesson")
                new_l = form_row.get("lesson")
                if new_l is not None and (cur_l is None or new_l < cur_l):
                    target["lesson"] = new_l
        form_row_to_head[idx] = target

    for idx, (target_key, target_display, target_kind) in key_targets.items():
        form_row = draft_rows[idx]
        cands = heads_by_key_kind.get((target_key, target_kind), [])
        target_row: dict[str, Any] | None = None
        if len(cands) == 1:
            target_row = cands[0]
        elif len(cands) > 1 and form_row.get("pos"):
            pos_cands = [c for c in cands if c.get("pos") == form_row["pos"]]
            if len(pos_cands) == 1:
                target_row = pos_cands[0]
        if target_row is None and not cands:
            target_row = missing_key_heads.get((target_key, target_kind))
            if target_row is None:
                target_row = {
                    "word": target_display,
                    "pos": form_row.get("pos"),
                    "entry": None,
                    "kind": target_kind,
                    "lesson": form_row.get("lesson"),
                    "word_id": None,
                    "reason": "several_dictionary_entries" if target_kind == "name" else None,
                }
                missing_key_heads[(target_key, target_kind)] = target_row
        if target_row is not None:
            if form_row["entry"] is None and target_row.get("entry") is not None:
                form_row["entry"] = target_row["entry"]
            if form_row["pos"] is None and target_row.get("pos") is not None:
                form_row["pos"] = target_row["pos"]
            form_row_to_head[idx] = target_row

    for added in missing_heads.values():
        draft_rows.append(added)
    for added in missing_key_heads.values():
        draft_rows.append(added)

    # Assign card IDs in passes over all rows (headwords before forms inside each pass):
    # 1. Authoritative exact matches (word_id, spelling+entry, spelling+pos)
    # 2. Prior exact signature matches (current key and renamed _prior_key)
    # 3. Prior fallback by spelling alone, only when that prior row was not matched by another row
    # 4. Newly minted IDs last
    used_ids: set[str] = set()
    matched_prior_ids: set[str] = set()
    reserved_ids: set[str] = set(id_tables["reserved"])
    existing_count = 0
    minted_count = 0

    def claim(candidate: str | None) -> str | None:
        if candidate and candidate not in used_ids:
            used_ids.add(candidate)
            reserved_ids.add(candidate)
            return candidate
        return None

    def mark_prior_matched(row: dict[str, Any]) -> None:
        key = normalize_key(row["word"])
        pos = row["pos"] or ""
        entry = row["entry"]
        for lookup_key in (key, row.get("_prior_key")):
            if not lookup_key:
                continue
            prior_cid = id_tables["prior_by_sig"].get((lookup_key, pos, entry))
            if prior_cid:
                matched_prior_ids.add(prior_cid)

    ordered_for_ids = [r for i, r in enumerate(draft_rows) if i not in form_indices] + [
        draft_rows[i] for i in sorted(form_indices)
    ]

    for row in ordered_for_ids:
        if row["word_id"]:
            cid = claim(id_tables["sel_by_word_id"].get(row["word_id"]))
            if cid is not None:
                row["card_id"] = cid
                existing_count += 1
                mark_prior_matched(row)

    for row in ordered_for_ids:
        if "card_id" in row or row["entry"] is None:
            continue
        key = normalize_key(row["word"])
        cid = claim(id_tables["by_sp_entry"].get((key, row["entry"])))
        if cid is not None:
            row["card_id"] = cid
            existing_count += 1
            mark_prior_matched(row)

    for row in ordered_for_ids:
        if "card_id" in row or not row["pos"]:
            continue
        key = normalize_key(row["word"])
        cid = claim(id_tables["by_sp_pos"].get((key, row["pos"])))
        if cid is not None:
            row["card_id"] = cid
            existing_count += 1
            mark_prior_matched(row)

    for row in ordered_for_ids:
        if "card_id" in row:
            continue
        key = normalize_key(row["word"])
        pos = row["pos"] or ""
        entry = row["entry"]
        cid = claim(id_tables["prior_by_sig"].get((key, pos, entry)))
        prior_key = row.get("_prior_key")
        if cid is None and prior_key:
            cid = claim(id_tables["prior_by_sig"].get((prior_key, pos, entry)))
        if cid is not None:
            row["card_id"] = cid
            minted_count += 1

    for row in ordered_for_ids:
        if "card_id" in row:
            continue
        key = normalize_key(row["word"])
        cand = id_tables["prior_by_key"].get(key)
        cid = claim(cand) if cand not in matched_prior_ids else None
        prior_key = row.get("_prior_key")
        if cid is None and prior_key:
            cand = id_tables["prior_by_key"].get(prior_key)
            cid = claim(cand) if cand not in matched_prior_ids else None
        if cid is not None:
            row["card_id"] = cid
            minted_count += 1

    for row in ordered_for_ids:
        if "card_id" in row:
            continue
        cid = _mint_card_id(reserved_ids)
        used_ids.add(cid)
        row["card_id"] = cid
        minted_count += 1

    for idx, target in form_row_to_head.items():
        draft_rows[idx]["form_of"] = target["card_id"]

    for row in draft_rows:
        row.pop("_lemma", None)
        row.pop("_curated_vesum", None)
        row.pop("_decided", None)
        row.pop("_prior_key", None)

    draft_rows.sort(
        key=lambda r: (
            r["lesson"] is None,
            r["lesson"] if r["lesson"] is not None else 0,
            normalize_key(r["word"]),
            r["pos"] or "",
            r["card_id"],
        )
    )

    counts = {
        "total": len(draft_rows),
        "headwords": sum(1 for r in draft_rows if not r.get("form_of")),
        "linked_forms": sum(1 for r in draft_rows if r.get("form_of")),
        "words": sum(1 for r in draft_rows if r["kind"] == "word"),
        "phrases": sum(1 for r in draft_rows if r["kind"] == "phrase"),
        "names": sum(1 for r in draft_rows if r["kind"] == "name"),
        "multiword": sum(1 for r in draft_rows if " " in normalize_key(r["word"])),
        "without_entry": sum(1 for r in draft_rows if r["entry"] is None),
        "several_dictionary_entries": sum(1 for r in draft_rows if r["reason"] == "several_dictionary_entries"),
        "left_out_old_module_45": len(left_out_45),
        "existing_card_ids": existing_count,
        "minted_card_ids": minted_count,
    }
    sources_meta = input_digests(
        root,
        preloaded={
            INVENTORY: inv_bytes,
            WORD_STORE: store_bytes,
            PLAN: plan_bytes,
            CURRICULUM: cur_bytes,
        },
    )
    return {
        "schema": SCHEMA,
        "sources": sources_meta,
        "counts": counts,
        "left_out_old_module_45": sorted(left_out_45),
        "rows": draft_rows,
    }


def input_digests(root: Path = ROOT, *, preloaded: dict[str, bytes] | None = None) -> dict[str, Any]:
    """Return SHA-256 digests of every Git input read by `words.json` (used for both writing and checking)."""
    cache = preloaded or {}

    def _bytes(rel: str) -> bytes:
        return cache[rel] if rel in cache else read_repo_bytes(root, rel)

    plan_files = {rel: hashlib.sha256(_bytes(rel)).hexdigest() for rel in _list_plan_files(root)}
    identity_files = {rel: hashlib.sha256(_bytes(rel)).hexdigest() for rel in _list_identity_files(root)}
    out: dict[str, Any] = {
        "inventory": INVENTORY,
        "inventory_sha256": hashlib.sha256(_bytes(INVENTORY)).hexdigest(),
        "word_store": WORD_STORE,
        "word_store_sha256": hashlib.sha256(_bytes(WORD_STORE)).hexdigest(),
        "plan": PLAN,
        "plan_sha256": hashlib.sha256(_bytes(PLAN)).hexdigest(),
        "plan_files": plan_files,
        "curriculum": CURRICULUM,
        "curriculum_sha256": hashlib.sha256(_bytes(CURRICULUM)).hexdigest(),
        "identity_files": identity_files,
    }
    for key, rel in (("selection", SELECTION), ("pilot", PILOT)):
        try:
            data = _bytes(rel)
        except FileNotFoundError:
            pass
        else:
            out[key] = rel
            out[f"{key}_sha256"] = hashlib.sha256(data).hexdigest()
    return out


def check_committed_word_list(root: Path = ROOT, out: Path | None = None) -> dict[str, Any]:
    """Verify committed `words.json` invariants always, and byte-parity only when recorded input digests match."""
    target = out or (root / WORDS_FILE)
    if not target.exists():
        raise Refusal("words_list_missing")
    doc = json.loads(target.read_text())
    rows = doc.get("rows")
    require(isinstance(rows, list), "words_list_rows_malformed")
    card_ids = [r.get("card_id") for r in rows]
    require(
        all(isinstance(cid, str) and CARD_ID_RE.fullmatch(cid) for cid in card_ids)
        and len(card_ids) == len(set(card_ids)),
        "words_list_invalid_card_ids",
    )
    counts = doc.get("counts")
    require(isinstance(counts, dict), "words_list_counts_malformed")
    expected_counts = {
        "total": len(rows),
        "headwords": sum(1 for r in rows if not r.get("form_of")),
        "linked_forms": sum(1 for r in rows if r.get("form_of")),
        "words": sum(1 for r in rows if r["kind"] == "word"),
        "phrases": sum(1 for r in rows if r["kind"] == "phrase"),
        "names": sum(1 for r in rows if r["kind"] == "name"),
        "multiword": sum(1 for r in rows if " " in normalize_key(r["word"])),
        "without_entry": sum(1 for r in rows if r["entry"] is None),
        "several_dictionary_entries": sum(1 for r in rows if r["reason"] == "several_dictionary_entries"),
        "left_out_old_module_45": len(doc.get("left_out_old_module_45") or []),
    }
    for key, val in expected_counts.items():
        require(counts.get(key) == val, f"words_list_count_mismatch:{key}")
    require(
        isinstance(counts.get("existing_card_ids"), int)
        and isinstance(counts.get("minted_card_ids"), int)
        and counts["existing_card_ids"] + counts["minted_card_ids"] == len(rows),
        "words_list_count_mismatch:card_id_totals",
    )

    recorded = doc.get("sources") or {}
    current = input_digests(root)
    word_store_matches = recorded.get("word_store_sha256") == current["word_store_sha256"]
    selection_matches = (
        "selection_sha256" in current and recorded.get("selection_sha256") == current["selection_sha256"]
    )
    all_inputs_match = recorded == current
    if all_inputs_match:
        write_word_list(root, out=target, check=True)
    return {
        "doc": doc,
        "inputs_match": all_inputs_match,
        "word_store_matches": word_store_matches,
        "selection_matches": selection_matches,
    }


def write_word_list(
    root: Path = ROOT,
    out: Path | None = None,
    *,
    check: bool = False,
    readers: Any = None,
) -> dict[str, Any]:
    """Generate and write `registry/atlas/a1-v9/words.json`, or check it is up to date."""
    target = out or (root / WORDS_FILE)
    existing = json.loads(target.read_text()) if target.exists() else None
    if readers is not None:
        doc = build_word_list(root, existing_words=existing, readers=readers)
    elif not check and root.resolve() == ROOT.resolve():
        with ExitStack() as stack:
            live_readers: Any = None
            try:
                live_readers = SourceReaders(root, stack)
            except Refusal:
                live_readers = None
            doc = build_word_list(root, existing_words=existing, readers=live_readers)
    else:
        doc = build_word_list(root, existing_words=existing, readers=None)
    payload = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if check:
        if not target.exists() or target.read_text() != payload:
            raise Refusal("words_list_drift")
        return doc
    atomic_write(target, payload.encode("utf-8"))
    return doc
