#!/usr/bin/env python3
"""Enrich the Word Atlas lexicon manifest with source-verified dictionary data.

For each lemma in ``site/src/data/lexicon-manifest.json`` this adds an
``enrichment`` block built from DETERMINISTIC local-dictionary lookups (no LLM,
no fabrication):

- **morphology** — full VESUM paradigm (``data/vesum.db``), forms decoded into
  human-readable Ukrainian grammatical labels, with optional stress display
  forms bound to the lemma and grammatical slot in ULIF, then the tagged stress oracle.
- **meaning** — legacy single-source meaning kept for compatibility.
- **definition_cards** — public meaning cards from ВТС and СУМ-20 only
  (СУМ-11, the Soviet-era dictionary, is excluded — decolonization decision
  2026-06-26), with an optional Грінченко (1907) heritage-attestation card
  always last.
- **cefr** — PULS CEFR lookup when available, otherwise a visibly labelled
  GRAC-frequency estimate for entries outside PULS.
- **literary_attestation** — exact-form literary corpus hit when available.
- **synonyms** — sense-separated offline mphdict groups from the Ukrainian
  synonym database, preserving their original set boundaries.
- **sections.synonyms / sections.antonyms / sections.idioms / sections.proverbs
  / sections.usage_notes / sections.form_notes** — mphdict synonym groups and
  local dictionary rows (Вікісловник antonyms; Фразеологічний; Приповідки;
  davydov-family usage essays; compact orthography/Holoskevych/orthoepy form
  strip).
- **heritage warning alternatives** — slovnyk.me correction dictionaries
  (Антоненко-Давидович chips when corrective, «Неправильно-правильно», Штепа
  чужослів). Full usage essays live in ``sections.usage_notes`` (#6463 davydov;
  #6460 linguistic_norm / khreshchatyk; voloschak / foreign_shtepa full notes
  when corrective).
- **etymology** — offline mphdict ЕСУМ roots, with the source volume/page
  citation and bibliography retained from the dictionary export.

Every field carries its ``source`` so the UI can attribute it. Lemmas with no
dictionary hit simply get an empty enrichment and the UI keeps its honest
"not yet available" note. Multi-word phrases are skipped for single-lemma
morphology and etymology.

Run from the repo root (needs ``data/`` which is excluded from worktrees)::

    .venv/bin/python scripts/lexicon/enrich_manifest.py --write

Bare invocation and ``--help`` refuse / print usage without rewriting the
gitignored manifest (``#5393``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import hashlib
import html
import json
import os
import random
import re
import sqlite3
import sys
import tempfile
import time
import unicodedata
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote, urlsplit

import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from lu_machinery.lib.readonly_sqlite import SQLiteConnection
from lu_machinery.lib.readonly_sqlite import open_readonly as _open_readonly
from lu_machinery.storage.paths import artifact_path

from scripts.lexicon.atlas_wikipedia_intro import atlas_wikipedia_ok_as_intro
from scripts.lexicon.build_data_manifest import _lemma_key, _slug_for_url
from scripts.lexicon.build_kaikki_lookup import KAIKKI_SOURCE
from scripts.lexicon.build_kaikki_lookup import _clean_gloss as _clean_translation_gloss
from scripts.lexicon.build_kaikki_lookup import lookup_key as kaikki_lookup_key
from scripts.lexicon.calque_corrections import (
    CURATED_CALQUES,
    PHRASAL_CALQUES,
    SENSE_RESTRICTED_CALQUES,
)
from scripts.lexicon.heritage_classifier import classify_lemma, compute_warning_severity, reviewed_judgments
from scripts.lexicon.lemma_normalization import strip_acute_stress
from scripts.lexicon.load_relation_candidates import load_approved_synonym_verdicts
from scripts.lexicon.manifest_fingerprint import DEFAULT_FINGERPRINT, write_fingerprint
from scripts.lexicon.manifest_io import (
    GATE_ANNOTATIONS_CARRIED,
    GATE_REJECTED,
    GATE_SKIPPED_OFFLINE,
    SOURCE_WITHDRAWN_UNVERIFIED,
)
from scripts.lexicon.paradigm_stress import resolve_paradigm_stress
from scripts.lexicon.source_attribution import (
    BALLA_LABEL,
    CORRECTION_DICTIONARIES_LABEL,
    DAVYDOV_LABEL,
    E2U_LABEL,
    ESUM_LABEL,
    GOROH_LABEL,
    GRINCHENKO_LABEL,
    MPHDICT_SYNONYMS_LABEL,
    PHRASEOLOGY_LABEL,
    PROVERBS_LABEL,
    SLUG_ACADEMIC_LABELS,
    SUM20_ACADEMIC_LABEL,
    SUM20_SHORT_LABEL,
    SYNONYMS_LABEL,
    ULIF_DICTUA_LABEL,
    ULIF_DICTUA_URL,
    VTS_ACADEMIC_LABEL,
    VTS_SHORT_LABEL,
    WIKIDATA_LABEL,
    apply_entry_attribution,
    attach_official_url,
    cites_soviet_dictionary_outside_context,
    join_academic_source_labels,
    normalize_academic_label,
    remap_url_list,
    soviet_citation_learner_violation,
    withhold_legacy_soviet_citations,
)
from scripts.mphdict import mphdict_etymology, mphdict_synonyms, mphdict_synonyms_available
from scripts.verification.vesum import verify_lemma, verify_word
from scripts.wiki.slovnyk_me import normalize_word, primary_synonym_sense_text

MANIFEST = ROOT / "site" / "src" / "data" / "lexicon-manifest.json"


@lru_cache(maxsize=1)
def _resolve_primary_checkout() -> Path | None:
    """Primary checkout root via the shared ``.git`` common dir (#6571).

    Dispatch worktrees sparse-exclude the large ``data/`` artifacts, so they
    live only in the primary checkout. Resolve that root from git (works on any
    operator's machine) instead of a hardcoded absolute path. Returns None
    outside a git repo so callers fall back honestly.
    """
    try:
        from lu_machinery.guardrails.worktree_containment import (
            NotAGitRepositoryError,
            resolve_main_root,
        )
    except ImportError:  # scripts/ stripped from sys.path
        from lu_machinery.guardrails.worktree_containment import (  # type: ignore[no-redef]
            NotAGitRepositoryError,
            resolve_main_root,
        )
    try:
        return resolve_main_root(ROOT)
    except NotAGitRepositoryError:
        return None


_SOURCES_DB_CANDIDATE = ROOT / "data" / "sources.db"
if not _SOURCES_DB_CANDIDATE.is_file() or _SOURCES_DB_CANDIDATE.stat().st_size < 1_000_000:
    _primary = _resolve_primary_checkout()
    if _primary is not None and (_primary / "data" / "sources.db").is_file():
        _SOURCES_DB_CANDIDATE = _primary / "data" / "sources.db"
SOURCES_DB = Path(os.environ.get("SOURCES_DB_PATH", str(_SOURCES_DB_CANDIDATE)))
KAIKKI_LOOKUP = ROOT / "data" / "lexicon" / "kaikki_uk_lookup.json"
WIKI_REFERENCE_CACHE = ROOT / "data" / "lexicon" / "cache" / "wiki_reference.json"
GRAC_FREQUENCY_CACHE = ROOT / "data" / "lexicon" / "cache" / "grac_frequency.json"


def _default_slovnyk_cache() -> Path:
    override = os.environ.get("LEXICON_SLOVNYK_CACHE")
    if override:
        return Path(override).expanduser()

    local = ROOT / "data" / "lexicon" / "slovnyk_cache"
    if local.exists():
        return local

    parts = ROOT.parts
    if ".worktrees" in parts:
        main_root = Path(*parts[: parts.index(".worktrees")])
        main_cache = main_root / "data" / "lexicon" / "slovnyk_cache"
        if main_cache.exists():
            return main_cache

    return local


SLOVNYK_CACHE = _default_slovnyk_cache()

_CYRILLIC_WORD_CHARS = "A-Za-zА-Яа-яЄєІіЇїҐґ0-9'’ʼ-"
_LATIN_RE = re.compile(r"[A-Za-z]")
_CYRILLIC_RE = re.compile(r"[А-Яа-яЄєІіЇїҐґ]")
_UKRAINIAN_TEXT_RE = re.compile(r"^[А-Яа-яЄєІіЇїҐґ'’ʼ -]+$")
_STRESS_MARK_RE = re.compile("[\u0300\u0301]")
_NON_CACHE_CHARS_RE = re.compile(r"[^0-9A-Za-zА-Яа-яЄєІіЇїҐґ'’ʼ-]+")
_SOURCE_TAIL_RE = re.compile(r"\s+Джерело:.*$", flags=re.IGNORECASE | re.DOTALL)
_IDIOM_DOT_PLACEHOLDER = "<DOT>"
_IDIOM_ABBREVIATIONS_WITH_INTERNAL_DOTS = (
    "і т. ін.",
    "і т. д.",
    "т. ін.",
    "т. д.",
    "перев.",
    "зі сл.",
)
# slovnyk.me is Cloudflare-fronted and rate-limits bursts (429). 0.12s (~8 req/s) tripped
# it: 429 -> _SlovnykTransientError -> never cached -> re-fetched every run (#3097). 0.34s
# (~3 req/s) is Cloudflare-friendly for sustained scraping; the mirror builder can override
# via LEXICON_SLOVNYK_DELAY. Paired with Retry-After + exponential backoff in _fetch_slovnyk_entry.
_SLOVNYK_DELAY_SECONDS = float(os.environ.get("LEXICON_SLOVNYK_DELAY", "0.34"))
_SLOVNYK_MAX_RETRIES = int(os.environ.get("LEXICON_SLOVNYK_MAX_RETRIES", "5"))
_SLOVNYK_BACKOFF_BASE_SECONDS = 1.5
_SLOVNYK_BACKOFF_CAP_SECONDS = 90.0
_SLOVNYK_USER_AGENT = (
    "learn-ukrainian-word-atlas/1.0 (noncommercial educational per-lemma lookup; issue #2985; "
    "+https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)"
)
_STRESS_SOURCE = "ukrainian-word-stress"
_CEFR_SOURCE = "PULS CEFR"
_CEFR_ESTIMATED_SOURCE = "estimated (GRAC frequency)"
_LITERARY_SOURCE = "literary_fts"
_TRANSLATION_SOURCE = "dmklinger"
_SUM20_COVERED_INITIALS = set("абвгґдеєжзиіїйклмнопр")
_UKRAINIAN_WORD_RE = re.compile(r"^[А-Яа-яЄєІіЇїҐґ'’ʼ-]+$")
_UKRAINIAN_VOWELS = set("аеєиіїоуюяАЕЄИІЇОУЮЯ")
_IPA_STRESS_RE = re.compile(r"[ˈˌ]")
_IPA_PRIMARY_STRESS_RE = re.compile(r"ˈ")
_IPA_NON_SYLLABIC_MARK_RE = re.compile(r"[\u032f\u0311]")
_IPA_VOWEL_RE = re.compile(r"[aeiouyɐɑɒæɛɜɞɘəɚɝɨɪɯɵøœɔɤʊʉɾ]+", flags=re.IGNORECASE)
_KAIKKI_GARBLED_ETYMOLOGY_RE = re.compile(r"\bEtymology tree\b|\[Term\?\]", flags=re.IGNORECASE)
_GRAC_WORDLIST_URL = "https://sketch.uacorpus.org/bonito/run.cgi/wordlist"
_GRAC_CORPUS = "grac19a"
_GRAC_BATCH_SIZE = 25

_SLOVNYK_DICT_LABELS: dict[str, str] = dict(SLUG_ACADEMIC_LABELS)
# Fetch the academic synonym dictionary (sense-split on slovnyk.me). Karavansky
# remains optional/secondary; primary is ``synonyms`` (СУМ synonym dictionary).
_SLOVNYK_LOOKUP_SLUGS = tuple(slug for slug in _SLOVNYK_DICT_LABELS if slug not in {"synonyms_karavansky"})
_SLOVNYK_IDIOM_SLUGS = ("phraseology",)
_SLOVNYK_PROVERB_SLUGS = ("proverbs",)
# Full essays as sections.usage_notes. #6463 wired davydov; #6460 adds the
# other two P0 usage-essay slugs named on the hub design (same section family,
# same extractor).
_SLOVNYK_USAGE_NOTE_SLUGS = ("davydov", "linguistic_norm", "khreshchatyk")
# P1 corrective dicts (#6460, hub design §6 «voloschak/shtepa full notes when
# corrective»): the full note joins usage_notes only when the cache row is
# corrective — i.e. it carries a native replacement, the same signal that
# drives the warning chips. Non-corrective rows stay chips-or-nothing; no
# plain gloss dumps are admitted to the essay section.
_SLOVNYK_USAGE_NOTE_CORRECTIVE_SLUGS = ("voloschak", "foreign_shtepa")
_SLOVNYK_WARNING_SLUGS = ("davydov", "voloschak", "foreign_shtepa")
_USAGE_NOTE_MIN_BODY_CHARS = 40
# Corrective notes are telegraphic wrong→right pairs («Відщепенець. Відступник.»,
# «конекція. Лучба, сполука, зв'язок.») — the essay minimum would filter out
# nearly every attested entry, so corrective items use a small floor instead;
# the upstream corrective gate (a native replacement must be extractable) is
# what actually keeps junk out.
_CORRECTIVE_NOTE_MIN_BODY_CHARS = 3
# Compact form/pronunciation strip (#6465): the orthographic norm, the 1929
# Holoskevych spelling for heritage comparison, and the orthoepic (pronunciation)
# transcription. Entries are single short lines, not essays — the leading bare
# headword is stripped (like usage_notes); no title split, no essay parsing.
_SLOVNYK_FORM_NOTE_SLUGS = ("orthography", "holoskevych", "orthoepy")
_FORM_NOTE_MIN_BODY_CHARS = 3
_SLOVNYK_UKRENG_SLUG = "ukreng"
_SLOVNYK_UKRENG_LABEL = BALLA_LABEL
_SLOVNYK_UKRENG_SOURCE = BALLA_LABEL
_GOROH_TRANSLATION_SOURCE = GOROH_LABEL
_E2U_TRANSLATION_SOURCE = E2U_LABEL
_E2U_DELAY_SECONDS = float(os.environ.get("LEXICON_E2U_DELAY", "0.34"))
_E2U_USER_AGENT = (
    "learn-ukrainian-word-atlas/1.0 (noncommercial educational per-lemma lookup; "
    "+https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)"
)
_WIKIDATA_TRANSLATION_SOURCE = WIKIDATA_LABEL
_WIKIDATA_DELAY_SECONDS = float(os.environ.get("LEXICON_WIKIDATA_DELAY", "0.34"))
_WIKIDATA_USER_AGENT = (
    "learn-ukrainian-word-atlas/1.0 (noncommercial educational; Wikidata wbsearch/entity per lemma; "
    "+https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues)"
)
_SLOVNYK_BASE = "https://slovnyk.me"
# v3 (#6524 P1): bumped because every schema_version==2 cache file on disk was
# written by the pre-fix `" ".join(...)` article-text join (#6465's root-cause
# fix landed without a schema bump), so v2 rows can carry corrupted `text` for
# any dictionary whose page uses inline mid-word markup (letter-level <u>/<sup>
# in orthoepy is the confirmed case; nothing rules out other slugs). The
# migration branch below already resets `lookups` to `{}` and forces a refetch
# whenever `schema_version != _SLOVNYK_CACHE_SCHEMA_VERSION` -- bumping this
# constant is what actually triggers that reset for every existing v2 row.
# `scripts/lexicon/migrate_slovnyk_cache_v3.py` applies the same reset directly
# to on-disk cache files (no network needed) to purge the residue immediately
# instead of waiting for each lemma's next live touch.
# v4 (#6809, operator GO 2026-08-16): bumped because the Aug 14-15 cache run
# wrote `ukreng: null` known-miss rows that a live slovnyk.me lookup
# contradicts for ~57% of a 40-slug random sample -- there is no TTL/
# re-attest path for a cached miss, so those false negatives can never
# self-heal (#6840 fixed two extraction bugs feeding this same symptom, but
# the stale-negative-cache root cause is separate and needs the wholesale
# reset below). Same lever as v3: this bump makes `_slovnyk_cache()` discard
# every non-current row (v3 `ukreng: null` included) and refetch live.
# `scripts/lexicon/migrate_slovnyk_cache_v4.py` applies that reset directly
# to on-disk cache files. The live 19k-slug refetch itself is a separate,
# later drive step -- this bump only makes existing rows retryable.
_SLOVNYK_CACHE_SCHEMA_VERSION = 4
_OFFLINE_VALUES = {"1", "true", "yes", "on"}
_WARNING_CLASSIFICATIONS = {"russianism", "sovietism", "surzhyk"}

_SYNONYM_LABEL_WORDS = {
    "ант",
    "г",
    "див",
    "діал",
    "д",
    "жм",
    "зах",
    "з",
    "заст",
    "збірн",
    "зневажл",
    "жарт",
    "ід",
    "ім",
    "іс",
    "кн",
    "книжн",
    "лайл",
    "нар",
    "ок",
    "перен",
    "пестл",
    "поет",
    "пор",
    "предик",
    "пр",
    "підсил",
    "р",
    "рідко",
    "рідше",
    "розм",
    "с",
    "син",
    "уроч",
    "фам",
    "фольк",
    "част",
}
_WARNING_ALT_STOP_WORDS = {"див"}
_SYNONYM_STOP_STARTS = {
    "від",
    "для",
    "з",
    "за",
    "зі",
    "із",
    "коли",
    "на",
    "про",
    "сл",
    "у",
    "який",
    "яка",
    "яке",
    "які",
    "як",
}
_SYNONYM_LABEL_RE = re.compile(
    r"\b(" + "|".join(re.escape(word) for word in sorted(_SYNONYM_LABEL_WORDS, key=len, reverse=True)) + r")\.?\b",
    flags=re.IGNORECASE,
)

_last_slovnyk_fetch = 0.0
_last_e2u_fetch = 0.0
_last_wikidata_fetch = 0.0
_stressifier: Any | None = None

# Same-sense A1 allowlist. A synonym is emitted only when it is both present in
# a source row and included here for the lemma's course gloss sense.
_A1_SENSE_SYNONYMS: dict[str, tuple[str, ...]] = {
    "абетка": ("алфавіт", "азбука"),
    "актор": ("артист", "лицедій", "комедіант", "виконавець"),
    "батько": ("тато", "отець", "татусь", "татко"),
    "вранці": ("зранку", "ранком", "рано"),
    "вставати": ("зводитися", "підводитися", "підхоплюватися"),
    "вчитель": ("педагог", "викладач", "вихователь", "навчитель"),
    "гарний": ("красивий", "вродливий", "хороший", "гожий"),
    "добре": ("гаразд", "нормально", "непогано", "незле", "славно"),
    "дім": ("будинок", "хата", "домівка"),
    "книга": ("книжка",),
    "ліжко": ("постіль",),
    "літера": ("буква",),
    "мама": ("мати", "матуся", "мамуся"),
    "навчатися": ("вчитися", "учитися"),
    "нарешті": ("зрештою", "врешті-решт"),
    "поспішати": ("спішити", "квапитися"),
    "потім": ("тоді", "далі"),
    "привіт": ("вітання", "привітання", "уклін", "поклін"),
    "робота": ("праця",),
    "сон": ("сновидіння",),
    "спочатку": ("спершу",),
    "стілець": ("крісло", "стільчик"),
    "тато": ("батько", "татусь"),
    "фото": ("фотографія", "світлина", "знімок", "фотознімок"),
    "чудово": ("блискуче", "прекрасно", "чудесно"),
}

_SYNONYM_HEADWORD_POS_OVERRIDES: dict[str, str] = {
    "добре": "adv",
    "голосний": "noun",
    "привіт": "noun",
}

_MANIFEST_POS_TO_VESUM_POS: dict[str, str] = {
    "adjective": "adj",
    "adj": "adj",
    "adverb": "adv",
    "adv": "adv",
    "infinitive": "verb",
    "noun": "noun",
    "proper noun": "noun",
    "verb": "verb",
}

_BALLA_LOOKUPS: dict[str, tuple[str, ...]] = {
    "дім": ("house",),
    "книга": ("book",),
    "ліжко": ("bed",),
    "літера": ("letter",),
    "мама": ("mother",),
    "навчатися": ("study",),
    "нарешті": ("finally",),
    "поспішати": ("hurry",),
    "потім": ("then",),
    "робота": ("work",),
    "сон": ("dream",),
    "спочатку": ("first",),
    "стілець": ("chair",),
    "тато": ("father", "dad"),
    "фото": ("photo", "photograph"),
    "чудово": ("wonderful", "great", "fine"),
}

# Transparent learner-facing glosses for common particles/interjections where
# the Ukrainian dictionaries have exact definition cards but the local bilingual
# and Kaikki/Wiktionary sources have no English row. Keep this small and
# high-confidence; never pretend these are dictionary imports.
_CURATED_LEARNER_TRANSLATIONS: dict[str, tuple[str, ...]] = {
    "ого": ("wow", "whoa"),
}

_BALLA_REVERSE_SOURCE = "Балла EN→UK reverse exact"
_BALLA_REVERSE_MAX_HEADWORDS = 1
_BALLA_REVERSE_UKRAINIAN_TOKEN_RE = re.compile(r"[А-Яа-яЄєІіЇїҐґ][А-Яа-яЄєІіЇїҐґ'’ʼ-]*")
_BALLA_REVERSE_SURFACE_GLOSS_RE = re.compile(r"surface gloss='([^']+)'")
_BALLA_REVERSE_SOURCE_POS_RE = re.compile(r"pos='([^']+)'")
_BALLA_REVERSE_HINT_SPLIT_RE = re.compile(r"[,;/]")
_BALLA_REVERSE_LEADING_LABEL_RE = re.compile(
    r"^\s*(?:\d+\.?\s*)?(?:(?:n|v|adj|adv|prep|pron|conj|interj|num|part|abbr)\.?\s+)+",
    flags=re.IGNORECASE,
)
_BALLA_REVERSE_HEADWORD_RE = re.compile(r"[a-z][a-z -]{1,39}", flags=re.IGNORECASE)
_BALLA_REVERSE_STOP_TOKENS = {
    "а",
    "або",
    "без",
    "біля",
    "в",
    "від",
    "до",
    "за",
    "з",
    "зі",
    "із",
    "на",
    "над",
    "не",
    "під",
    "по",
    "при",
    "про",
    "та",
    "у",
    "чи",
    "як",
    "амер",
    "англ",
    "бот",
    "буд",
    "військ",
    "грам",
    "див",
    "зоол",
    "іст",
    "книжн",
    "лінгв",
    "мед",
    "мін",
    "мор",
    "муз",
    "перен",
    "поет",
    "розм",
    "спорт",
    "тех",
    "тж",
    "фіз",
    "хім",
    "церк",
    "юр",
}

_BLOCKED_SYNONYMS = {
    "java",
    "ma",
    "hot seat",
    "електричний стілець",
    "стілець смерті",
    "жахливо",
    "лихо",
    "умбра",
    "палена умбра",
    "темно-коричневий",
    "шоколад",
    "хризантема флористів",
    "флористська хризантема",
}

# #3116 — curated PER-LEMMA wrong-sense synonym exclusions. Each listed word is
# authentic Ukrainian (Грінченко/ЕСУМ-attested, NOT a Russianism) that the
# Karavansky synset over-includes under a sense the lemma does NOT carry. It is
# excluded only for that specific lemma — NEVER globally (cf. _BLOCKED_SYNONYMS) —
# so the word stays valid for the lemmas where it IS correct. This is the
# блискучий/кам'янка heritage lesson: fix the wrong (lemma, sense) pair, never
# stoplist a valid word.
#   шлях → кам'яниця: Грінченко = "Каменное строеніе" (stone building) / sparrow
#          trap; ЕСУМ adds the stone-bramble berry — no road sense. The road term
#          is кам'янка (Грінченко sense 4: "Шосе. Кам'янкою їхати").
#   річка → звір: Грінченко звір I = "Овраг, лощина" (ravine), звір II = "зверь"
#          (beast) — neither is a river.
_WRONG_SENSE_SYNONYMS: dict[str, frozenset[str]] = {
    "шлях": frozenset({"кам'яниця"}),
    "річка": frozenset({"звір"}),
    "берегиня": frozenset(
        {
            "русалка",
            "німфа",
            "наяда",
            "мавка",
            "лісна",
            "лісниця",
            "віла",
            "ундина",
            "сирена",
        }
    ),
}

# #3197 — Вікісловник's explicit antonym column carries pedagogical noise the POS
# gate alone can't catch: alphabet meta-pairs (а→зет), co-hyponyms / paradigm
# members dressed as opposites (дочка→матка, він→ми), wrong-sense opposites
# (газ→гальмо, ім'я→неслава) and Russian contamination (не→да). Mirror the #3168
# _WRONG_SENSE_SYNONYMS lesson: curated per-lemma filter, NEVER a global stoplist.
# Two layers, both checked via the sources MCP (VESUM / russian_shadow):
#   _DROP_ANTONYM_LEMMAS — lemmas whose ENTIRE antonym set is noise:
#     а→зет (letter-name sequence); брат (no lexical antonym — сестра is the
#     gendered pair, not an opposite); він→ми (pronoun paradigm, not opposition —
#     the contrast is вона); газ→гальмо (holds only for the accelerator-pedal
#     sense, misleading for газ="gas"); мавпа (no opposite — оригінал/красуня are
#     folk-insult noise); не→да (да: check_russian_shadow matches_russian=1.0 and
#     absent from VESUM → Russian); так ("не так" are negations, the real opposite
#     ні is absent); четвер (a weekday has no opposite — "день тижня" is a
#     hypernym); ім'я→неслава (wrong-sense: ім'я="name", not "good repute"); шлях
#     (same family as #3168 — стежка is a co-hyponym; obstacle terms aren't
#     opposites of a path).
#   _WRONG_ANTONYMS — per-lemma term drops where SOME opposites survive:
#     дочка: keep син; drop the мати-variants + матка (female-animal / uterus /
#       queen-bee senses, not a daughter-opposite) + батько/падчірка (relatives);
#     друг: keep ворог/недруг; drop екс (slang) + нелюб (archaic, off-sense);
#     село: keep місто; drop міщанство/град + город (СУМ-20 / ВТС sense =
#       kitchen-garden plot, NOT city — false friend with Russian город);
#     тло: keep фігура (figure↔ground); drop сильвета/сильветка (silhouette).
_DROP_ANTONYM_LEMMAS: frozenset[str] = frozenset(
    {
        "а",
        "брат",
        "він",
        "газ",
        "мавпа",
        "не",
        "так",
        "четвер",
        "ім'я",
        "шлях",
    }
)

_WRONG_ANTONYMS: dict[str, frozenset[str]] = {
    "дочка": frozenset(
        {
            "мати",
            "батько",
            "падчірка",
            "матка",
            "матінка",
            "мама",
            "матір",
            "матірка",
            "матуся",
            "матіночка",
            "матусенька",
        }
    ),
    "друг": frozenset({"екс", "нелюб"}),
    "село": frozenset({"міщанство", "град", "город"}),
    "тло": frozenset({"сильвета", "сильветка"}),
}

_COMPOSITIONAL_ETYMOLOGY_EXCLUSIONS = {
    "а тебе?",
    "а у тебе?",
    "до побачення!",
    "добрий вечір",
    "доброго ранку",
    "добрий день",
    "дуже приємно",
    "на все добре",
    "як справи?",
}

_DERIVATIONAL_ETYMOLOGY_BASES: dict[str, tuple[str, ...]] = {
    "добре": ("добрий", "добро"),
    "чудово": ("чудо", "чудовий"),
    "пізно": ("пізній",),
    "нормально": ("нормальний", "норма"),
    "сьома": ("сьомий", "сім"),
    "сьомий": ("сім",),
    "навчатися": ("навчати", "вчити", "учити"),
    "навчати": ("вчити", "учити"),
    "вмиватися": ("вмивати", "мити"),
    "вмивати": ("мити",),
    "збиратися": ("збирати", "брати"),
    "збирати": ("брати",),
    "одягатися": ("одягати", "одяг"),
    "одягати": ("одяг",),
    "повертатися": ("повертати", "вертати"),
    "повертати": ("вертати",),
}

_ORDINAL_ETYMOLOGY_BASES: dict[str, tuple[str, ...]] = {
    "перша": ("перший", "один"),
    "перше": ("перший", "один"),
    "перший": ("один",),
    "друга": ("другий", "два"),
    "друге": ("другий", "два"),
    "другий": ("два",),
    "третя": ("третій", "три"),
    "третє": ("третій", "три"),
    "третій": ("три",),
    "четверта": ("четвертий", "чотири"),
    "четверте": ("четвертий", "чотири"),
    "четвертий": ("чотири",),
    "п'ята": ("п'ятий", "п'ять"),
    "п'яте": ("п'ятий", "п'ять"),
    "п'ятий": ("п'ять",),
    "шоста": ("шостий", "шість"),
    "шосте": ("шостий", "шість"),
    "шостий": ("шість",),
    "сьома": ("сьомий", "сім"),
    "сьоме": ("сьомий", "сім"),
    "сьомий": ("сім",),
    "восьма": ("восьмий", "вісім"),
    "восьме": ("восьмий", "вісім"),
    "восьмий": ("вісім",),
    "дев'ята": ("дев'ятий", "дев'ять"),
    "дев'яте": ("дев'ятий", "дев'ять"),
    "дев'ятий": ("дев'ять",),
}

# VESUM tag token → human-readable Ukrainian grammatical label.
_TAG_LABELS: dict[str, str] = {
    "v_naz": "називний",
    "v_rod": "родовий",
    "v_dav": "давальний",
    "v_zna": "знахідний",
    "v_oru": "орудний",
    "v_mis": "місцевий",
    "v_kly": "кличний",
    "s": "однина",
    "p": "множина",
    "m": "чол.",
    "f": "жін.",
    "n": "сер.",
    "pres": "теперішній",
    "futr": "майбутній",
    "past": "минулий",
    "impf": "наказовий",
    "impr": "наказовий",
    "inf": "інфінітив",
    "1": "1 ос.",
    "2": "2 ос.",
    "3": "3 ос.",
    # Безособова форма на -но/-то (читано, написано …) — dict_uk tagset doc
    # (``doc/tags.txt`` @ github.com/brown-uk/dict_uk): "impers    безособова
    # форма". Without this entry ``_decode_tag`` drops the token silently and
    # ``verb:imperf:impers`` (1619 × -но, 183 × -то in VESUM) decodes to ``""``,
    # which used to wipe the whole verb paradigm in ``_build_verb_paradigm``
    # (#7611).
    "impers": "безособова форма",
}

_POS_LABELS: dict[str, str] = {
    "noun": "іменник",
    "verb": "дієслово",
    "adj": "прикметник",
    "adv": "прислівник",
    "numr": "числівник",
    "prep": "прийменник",
    "conj": "сполучник",
    "part": "частка",
    "pron": "займенник",
    "intj": "вигук",
}

# VESUM style/register markers → learner-facing Ukrainian label. Forms carrying any
# of these are non-standard/stylistic and must NOT render inline with the modern
# paradigm (#4891 — корисная «нестягнена» read as ordinary «жін., називний» beside
# корисна). Marker semantics are quoted verbatim from the official dict_uk tagset
# doc (``doc/tags.txt`` @ github.com/brown-uk/dict_uk), cross-checked against
# ground-truth forms in ``data/vesum.db``:
#   long  L40 "нестягнені форми прикметників" · L32 "наказові форми на -іте"
#         · L61 "звортні дієприслівники на -ся"
#   arch  L114 "застаріле/архаїчне/(інколи) діалектне"
#   short L39 "короткі форми прикметників" · L31 "короткі форми дієслів 3-ї особи…"
#   rare  L112 "другий зн. в. для істот (в президенти), плюс декілька рідкісних форм"
#   slang L115 "сленг та (проф)жаргонізми"
#   coll  L113 "розмовне слово/розмовна форма (наразі не генеруємо на виході)"
#   obsc  L118 "обсценне"
#   bad   L109 "покруч"
#   alt   L116 "альтернативне написання (не за чинним правописом)"
#   up19  L121 "за правописом 2019 (на виході вилучаємо)"
#   up92  L120 "за правописом 1992 (на виході конвертуємо в alt)"
# `ns` (L92 "множинний іменник") is DELIBERATELY EXCLUDED: it is a grammatical
# sub-class (pluralia tantum — двері, окуляри, ножиці, гроші), whose plural forms
# ARE the modern literary norm; segregating it would empty those paradigms.
# `coll`/`bad` never appear in our VESUM build ("не генеруємо на виході") but are
# mapped for completeness so any future dictionary refresh stays labelled.
_STYLE_MARKER_LABELS: dict[str, str] = {
    "long": "нестягнена форма",
    "arch": "застаріла форма",
    "short": "коротка форма",
    "rare": "рідковживана форма",
    "slang": "сленгова форма",
    "coll": "розмовна форма",
    "obsc": "обсценна форма",
    "bad": "спотворена форма",
    "alt": "альтернативне написання",
    "subst": "нестандартна форма",
    "up19": "форма за правописом 2019 року",
    "up92": "форма за правописом 1992 року",
}

# Tokens that move a form out of the modern paradigm. Equal to the verified-label keys
# today, kept as a distinct set so a future VESUM style flag can be segregated (falling
# back to the generic label below) BEFORE its Ukrainian label is authored — without ever
# silently reclassifying a grammatical token. Grammatical sub-tags (rev/adjp/pasv/actv/
# comps/compc/impers/xp1/xp2/nv/ns …) are deliberately absent.
_STYLE_MARKERS: frozenset[str] = frozenset(_STYLE_MARKER_LABELS)

# Never guess a description for a marker we have not verified (#M-4): an unlabelled but
# segregated marker gets this honest generic label rather than a fabricated meaning.
_GENERIC_STYLE_MARKER_LABEL = "інша маркована форма"

# Cap on rows shipped per paradigm section. ``form_count`` is reported AFTER the cap
# so it never disagrees with the rows actually rendered (pre-#4891 it reported the
# uncapped total → «41 форм» beside 40 rows for корисний).
_MORPHOLOGY_FORM_CAP = 40

_NOUN_CASE_ORDER = (
    "називний",
    "родовий",
    "давальний",
    "знахідний",
    "орудний",
    "місцевий",
    "кличний",
)
_NOUN_GENDERS = {"чол.", "жін.", "сер."}
_NUMBERS = ("однина", "множина")
_PERSONS = ("1", "2", "3")
_VERB_TENSES = ("теперішній", "майбутній")
_PAST_KEYS = ("чол.", "жін.", "сер.", "множина")


def _decode_tag(tag: str) -> str:
    """Turn a raw VESUM tag into a short human label, dropping noise tokens."""
    parts = [p for p in tag.split(":") if p not in {"verb", "noun", "adj", "adv"}]
    labels = [_TAG_LABELS[p] for p in parts if p in _TAG_LABELS]
    # De-dup while preserving order.
    seen: set[str] = set()
    out = [x for x in labels if not (x in seen or seen.add(x))]
    return ", ".join(out)


def _style_markers_in_tag(tag: str) -> list[str]:
    """Style/register markers present in a raw VESUM tag, in tag-token order.

    Matches whole colon-delimited tokens (never substrings) so grammatical tokens
    are never mistaken for a marker. Returns ``[]`` for a plain modern-paradigm tag.
    """
    return [token for token in tag.split(":") if token in _STYLE_MARKERS]


def _split_label(label: str) -> list[str]:
    return [part.strip() for part in label.split(",") if part.strip()]


def _join_variants(forms: list[str]) -> str:
    seen: set[str] = set()
    variants = [form for form in forms if form and not (form in seen or seen.add(form))]
    return " / ".join(variants)


def _is_infinitive_form(form: str) -> bool:
    return form.endswith(("ти", "тися", "тись"))


def _parse_noun_label(label: str) -> tuple[str, str] | None:
    parts = _split_label(label)
    if len(parts) != 2:
        return None
    head, case = parts
    if case not in _NOUN_CASE_ORDER:
        return None
    if head in _NOUN_GENDERS:
        return case, "singular"
    if head == "множина":
        return case, "plural"
    return None


def _build_noun_paradigm(forms: list[dict[str, str]]) -> dict | None:
    cells: dict[str, dict[str, list[str]]] = {case: {"singular": [], "plural": []} for case in _NOUN_CASE_ORDER}
    for row in forms:
        parsed = _parse_noun_label(row.get("label", ""))
        if not parsed:
            return None
        case, number = parsed
        cells[case][number].append(row.get("form", ""))

    cases: dict[str, dict[str, str]] = {}
    for case in _NOUN_CASE_ORDER:
        singular = _join_variants(cells[case]["singular"])
        plural = _join_variants(cells[case]["plural"])
        if not singular or not plural:
            return None
        cases[case] = {"singular": singular, "plural": plural}
    return {"kind": "noun", "cases": cases}


def _parse_person_slot(parts: list[str]) -> tuple[str, str] | None:
    if len(parts) != 3 or parts[1] not in _NUMBERS:
        return None
    person = parts[2].removesuffix(" ос.").strip()
    if person not in _PERSONS:
        return None
    return parts[1], person


_IMPERSONAL_LABEL = _TAG_LABELS["impers"]


def _build_verb_paradigm(forms: list[dict[str, str]]) -> dict | None:
    """Build a structured verb paradigm, quarantining bad rows instead of the
    whole paradigm (#7611). A form whose label is empty, unmapped, or an
    unrecognized cell under a known tense/mood head is dropped on its own —
    it is never silently folded into another field, and it never wipes the
    forms that *did* decode cleanly.
    """
    infinitive: list[str] = []
    tenses: dict[str, dict[str, dict[str, list[str]]]] = {
        tense: {number: {person: [] for person in _PERSONS} for number in _NUMBERS} for tense in _VERB_TENSES
    }
    imperative: dict[str, dict[str, list[str]]] = {number: {person: [] for person in _PERSONS} for number in _NUMBERS}
    past: dict[str, list[str]] = {key: [] for key in _PAST_KEYS}
    impersonal: list[str] = []

    for row in forms:
        form = row.get("form", "")
        label = row.get("label", "")
        parts = _split_label(label)
        if label == "інфінітив":
            # VESUM also emits short/non-primary raw-tag variants under the same
            # decoded label; keep the structured infinitive to actual -ти forms.
            if _is_infinitive_form(form):
                infinitive.append(form)
            continue
        if _IMPERSONAL_LABEL in parts:
            # Безособова форма на -но/-то (читано, написано …) has no person,
            # number, or tense cells of its own — first-class field, not a
            # tense/imperative/past slot.
            impersonal.append(form)
            continue
        if len(parts) == 2 and parts[0] == "минулий" and parts[1] in past:
            past[parts[1]].append(form)
            continue
        if parts and parts[0] == "наказовий":
            parsed = _parse_person_slot(parts)
            if parsed:
                number, person = parsed
                imperative[number][person].append(form)
            # else: unrecognized cell under a known mood head — quarantine
            # this row only, keep building the rest of the paradigm.
            continue
        if parts and parts[0] in tenses:
            parsed = _parse_person_slot(parts)
            if parsed:
                number, person = parsed
                tenses[parts[0]][number][person].append(form)
            continue
        # Empty label (unmapped VESUM tag token) or an unrecognized non-empty
        # label: quarantine this one form. A non-empty unknown label stays
        # diagnostic — it is dropped, never guessed into a structured field.
        continue

    infinitive_value = _join_variants(infinitive)
    if not infinitive_value:
        return None

    collapsed_tenses: dict[str, dict[str, dict[str, str]]] = {}
    for tense in _VERB_TENSES:
        has_tense = any(tenses[tense][number][person] for number in _NUMBERS for person in _PERSONS)
        if not has_tense:
            continue
        tense_cells: dict[str, dict[str, str]] = {number: {} for number in _NUMBERS}
        for number in _NUMBERS:
            for person in _PERSONS:
                value = _join_variants(tenses[tense][number][person])
                if value:
                    tense_cells[number][person] = value
        collapsed_tenses[tense] = tense_cells

    collapsed_imperative: dict[str, dict[str, str]] = {}
    for number in _NUMBERS:
        for person in _PERSONS:
            value = _join_variants(imperative[number][person])
            if not value:
                continue
            collapsed_imperative.setdefault(number, {})[person] = value

    collapsed_past: dict[str, str] = {}
    if any(past.values()):
        for key in _PAST_KEYS:
            value = _join_variants(past[key])
            if value:
                collapsed_past[key] = value

    impersonal_value = _join_variants(impersonal)

    if not collapsed_tenses and not collapsed_imperative and not collapsed_past and not impersonal_value:
        return None

    paradigm: dict[str, object] = {"kind": "verb", "infinitive": infinitive_value}
    if collapsed_tenses:
        paradigm["tenses"] = collapsed_tenses
    if collapsed_imperative:
        paradigm["imperative"] = collapsed_imperative
    if collapsed_past:
        paradigm["past"] = collapsed_past
    if impersonal_value:
        paradigm["impersonal"] = impersonal_value
    return paradigm


def _participle_analysis(forms: Sequence[Mapping[str, object]]) -> tuple[str, str] | None:
    """Return the unambiguous VESUM voice/aspect for a participle form set."""
    tags = {str(row.get("tags") or "") for row in forms}
    voices = {
        voice
        for marker, voice in (("pasv", "passive"), ("actv", "active"))
        if any("adjp" in tag.split(":") and marker in tag.split(":") for tag in tags)
    }
    aspects = {
        aspect
        for marker, aspect in (("perf", "perfective"), ("imperf", "imperfective"))
        if any(marker in tag.split(":") for tag in tags)
    }
    if len(voices) != 1 or len(aspects) != 1:
        return None
    return next(iter(voices)), next(iter(aspects))


_PARTICIPLE_PARENT_RE = re.compile(
    r"\b(?:дієпр\.?|дієприкметник)\b.*?\bдо\s+([А-Яа-яЄєІіЇїҐґ'’ʼ-]+)",
    re.IGNORECASE,
)


def _participle_parent_from_hints(hints: Sequence[object]) -> str | None:
    """Extract a VESUM-attested infinitive from a sourced Ukrainian definition.

    A VESUM participle analysis records voice and aspect but not the generating
    verb.  Dictionary wording such as ``Дієпр. пас. мин. ч. до прийняти`` is
    the deterministic parent source; require an infinitive VESUM analysis
    before presenting it to a learner.
    """
    for hint in hints:
        if not isinstance(hint, str):
            continue
        match = _PARTICIPLE_PARENT_RE.search(strip_acute_stress(hint))
        if not match:
            continue
        parent = match.group(1)
        try:
            analyses = verify_word(parent)
        except Exception:
            continue
        if any(
            str(row.get("pos") or "") == "verb" and "inf" in str(row.get("tags") or "").split(":") for row in analyses
        ):
            return parent
    return None


def _entry_participle_hints(entry: Mapping[str, object]) -> list[str]:
    """Collect source-definition text that can name a participle's parent verb."""
    hints: list[str] = []
    gloss = entry.get("gloss")
    if isinstance(gloss, str):
        hints.append(gloss)
    enrichment = entry.get("enrichment")
    if not isinstance(enrichment, Mapping):
        return hints
    meaning = enrichment.get("meaning")
    if isinstance(meaning, Mapping):
        definitions = meaning.get("definitions")
        if isinstance(definitions, list):
            for definition in definitions:
                if isinstance(definition, str):
                    hints.append(definition)
                elif isinstance(definition, Mapping):
                    for key in ("text", "definition", "value"):
                        value = definition.get(key)
                        if isinstance(value, str):
                            hints.append(value)
    cards = enrichment.get("definition_cards")
    if isinstance(cards, list):
        for card in cards:
            if not isinstance(card, Mapping):
                continue
            definitions = card.get("definitions")
            if isinstance(definitions, list):
                hints.extend(item for item in definitions if isinstance(item, str))
    return hints


def _build_participle_paradigm(
    forms: Sequence[Mapping[str, object]],
    *,
    parent_hints: Sequence[object] = (),
    available_lemmas: set[str] | None = None,
) -> dict[str, str] | None:
    analysis = _participle_analysis(forms)
    if analysis is None:
        return None
    voice, aspect = analysis
    paradigm: dict[str, str] = {"kind": "participle", "voice": voice, "aspect": aspect}
    parent = _participle_parent_from_hints(parent_hints)
    if parent:
        paradigm["verb"] = parent
        if available_lemmas is not None and _lemma_key(parent) in available_lemmas:
            paradigm["verb_url_slug"] = _slug_for_url(parent)
    return paradigm


def _build_paradigm(pos_raw: str, forms: list[dict[str, str]]) -> dict | None:
    if pos_raw == "noun":
        return _build_noun_paradigm(forms)
    if pos_raw == "verb":
        return _build_verb_paradigm(forms)
    return None


def get_apostrophe_variants(word: str) -> list[str]:
    """Generate apostrophe variants for source rows with inconsistent encoding."""
    variants = {word}
    for char in ("'", "’", "ʼ"):
        if char in word:
            for replacement in ("'", "’", "ʼ"):
                variants.add(word.replace(char, replacement))
    return sorted(variants)


def _unescape_html_entities(text: str) -> str:
    """Unescape HTML entities, including double-escaped ones."""
    if not text:
        return text
    previous = text
    for _ in range(3):
        current = html.unescape(previous)
        if current == previous:
            break
        previous = current
    return previous.replace("\u00a0", " ")


def _phase1_offline_mode() -> bool:
    return os.environ.get("LEXICON_SLOVNYK_OFFLINE", "").strip().casefold() in _OFFLINE_VALUES


@contextmanager
def slovnyk_offline_env() -> Iterator[None]:
    """Force slovnyk offline mode for one CLI run, restoring the prior value on exit."""
    previous = os.environ.get("LEXICON_SLOVNYK_OFFLINE")
    os.environ["LEXICON_SLOVNYK_OFFLINE"] = "1"
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("LEXICON_SLOVNYK_OFFLINE", None)
        else:
            os.environ["LEXICON_SLOVNYK_OFFLINE"] = previous


def clean_html_entities(text: str) -> str:
    """Unescape HTML entities, including double-escaped ones, and normalise spaces."""
    return re.sub(r"\s+", " ", _unescape_html_entities(text)).strip()


def clean_gloss(gloss: str) -> str:
    """Strip pedagogical ``chunk`` annotations from user-facing glosses."""
    if not gloss:
        return gloss
    text = clean_html_entities(gloss)
    text = re.sub(r"\s+[—-]\s*[^—-]*\bchunk\b.*$", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\bchunk\b", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+,", ",", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" ,;:—-")


def _clean_html_entities_in_obj(value: object) -> object:
    """Recursively unescape text fields before writing the generated manifest."""
    if isinstance(value, str):
        return clean_html_entities(value)
    if isinstance(value, list):
        return [_clean_html_entities_in_obj(v) for v in value]
    if isinstance(value, dict):
        return {k: _clean_html_entities_in_obj(v) for k, v in value.items()}
    return value


def _manifest_lemma_key(lemma: str) -> str:
    return _lookup_key(strip_acute_stress(lemma)).casefold()


def _merge_unique_dicts(
    target: dict[str, Any],
    source: dict[str, Any],
    field: str,
    identity_fields: tuple[str, ...],
) -> None:
    source_items = source.get(field)
    if not isinstance(source_items, list):
        return
    target_items = target.setdefault(field, [])
    if not isinstance(target_items, list):
        target[field] = target_items = []
    seen = {
        tuple(str(item.get(key) or "") for key in identity_fields) for item in target_items if isinstance(item, dict)
    }
    for item in source_items:
        if not isinstance(item, dict):
            continue
        identity = tuple(str(item.get(key) or "") for key in identity_fields)
        if identity in seen:
            continue
        seen.add(identity)
        target_items.append(item)


def _merge_duplicate_manifest_entry(target: dict[str, Any], source: dict[str, Any]) -> None:
    _merge_unique_dicts(target, source, "course_usage", ("track", "module_num", "slug"))
    _merge_unique_dicts(target, source, "atlas_normalizations", ("kind", "source_lemma", "target_lemma"))
    variants = target.setdefault("slug_variants", [])
    for variant in source.get("slug_variants", []):
        if not isinstance(variant, str):
            continue
        clean_variant = strip_acute_stress(variant)
        if clean_variant == target.get("lemma"):
            continue
        if isinstance(variants, list) and clean_variant not in variants:
            variants.append(clean_variant)
    for field, value in source.items():
        if field in {"lemma", "url_slug", "course_usage", "atlas_normalizations", "slug_variants"}:
            continue
        if field not in target or target[field] in (None, "", [], {}):
            target[field] = value


def _normalize_manifest_entries(manifest: dict[str, Any]) -> int:
    """Strip acute stress from manifest lemma keys and merge resulting duplicates."""
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        return 0
    normalized_entries: list[Any] = []
    by_key: dict[str, dict[str, Any]] = {}
    changes = 0
    for entry in entries:
        if not isinstance(entry, dict):
            normalized_entries.append(entry)
            continue
        raw_lemma = entry.get("lemma")
        if not isinstance(raw_lemma, str):
            normalized_entries.append(entry)
            continue
        lemma = strip_acute_stress(raw_lemma)
        if lemma != raw_lemma:
            entry["lemma"] = lemma
            changes += 1
        slug = _slug_for_url(lemma)
        if entry.get("url_slug") != slug:
            entry["url_slug"] = slug
            changes += 1
        key = _manifest_lemma_key(lemma)
        existing = by_key.get(key)
        if existing is not None:
            _merge_duplicate_manifest_entry(existing, entry)
            changes += 1
            continue
        by_key[key] = entry
        normalized_entries.append(entry)
    if changes:
        manifest["entries"] = sorted(
            normalized_entries,
            key=lambda item: str(item.get("lemma") or "") if isinstance(item, dict) else "",
        )
    return changes


class _SlovnykArticleParser(HTMLParser):
    """Extract only the dictionary article from a slovnyk.me direct-entry page.

    Also records each top-level ``<p>`` as a ``paragraphs`` entry with whether it
    is wrapped in ``<strong>``/``<b>`` (the proverbs dictionary bolds the saying
    and leaves its plain-text gloss paragraph unbolded, #6462). This is additive:
    ``article_parts``/``h1_parts``/``title_parts`` are unchanged, so every other
    slug's flattened-text extraction keeps its existing behavior. The page's
    ``rel=canonical`` link is not retained: it only ever fed ``source_url``, and
    slovnyk.me now publishes that link as ``http``.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.h1_parts: list[str] = []
        self.article_parts: list[str] = []
        self.paragraphs: list[dict[str, Any]] = []
        self._in_title = False
        self._in_article_section = False
        self._in_article = False
        self._in_h1 = False
        self._p_buffer: list[str] | None = None
        self._p_strong_depth = 0
        self._p_has_strong = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = {key: value or "" for key, value in attrs}
        if tag == "title":
            self._in_title = True
        if tag == "section" and attr.get("id") in {"dictionary-acticle", "dictionary-article"}:
            self._in_article_section = True
        if tag == "article" and self._in_article_section:
            self._in_article = True
        if tag == "h1" and self._in_article:
            self._in_h1 = True
        if tag in {"p", "li", "br", "div", "h1", "h2", "h3", "small"} and self._in_article:
            self.article_parts.append("\n")
        if tag == "p" and self._in_article:
            self._p_buffer = []
            self._p_strong_depth = 0
            self._p_has_strong = False
        if tag in {"strong", "b"} and self._p_buffer is not None:
            self._p_strong_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "h1":
            self._in_h1 = False
        if tag == "article" and self._in_article:
            self._in_article = False
        if tag == "section" and self._in_article_section:
            self._in_article_section = False
        if tag in {"p", "li", "br", "div", "h1", "h2", "h3", "small"} and self._in_article:
            self.article_parts.append("\n")
        if tag in {"strong", "b"} and self._p_buffer is not None:
            self._p_strong_depth = max(0, self._p_strong_depth - 1)
        if tag == "p" and self._p_buffer is not None:
            text = "".join(self._p_buffer).strip()
            if text:
                self.paragraphs.append({"text": text, "strong": self._p_has_strong})
            self._p_buffer = None

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_article:
            self.article_parts.append(data)
        if self._p_buffer is not None:
            self._p_buffer.append(data)
            if self._p_strong_depth > 0 and data.strip():
                self._p_has_strong = True
        if self._in_h1:
            self.h1_parts.append(data)


def _strip_stress(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", clean_html_entities(str(text or "")))
    normalized = _STRESS_MARK_RE.sub("", normalized)
    return unicodedata.normalize("NFC", normalized)


def _count_vowels(text: str) -> int:
    return sum(1 for char in text if char in _UKRAINIAN_VOWELS)


def _get_stressifier() -> Any:
    global _stressifier
    if _stressifier is None:
        from ukrainian_word_stress import Stressifier, StressSymbol

        _stressifier = Stressifier(stress_symbol=StressSymbol.CombiningAcuteAccent)
    return _stressifier


@lru_cache(maxsize=32768)
def _stress_word(word: str) -> str:
    clean = _strip_stress(word).strip()
    if not clean or _has_whitespace(clean) or not _UKRAINIAN_WORD_RE.fullmatch(clean) or _count_vowels(clean) < 2:
        return ""
    try:
        stressed = str(_get_stressifier()(clean))
    except Exception:
        return ""
    if not _STRESS_MARK_RE.search(stressed):
        return ""
    if _strip_stress(stressed).casefold() != clean.casefold():
        return ""
    return stressed


def _stress_display_form(form: str) -> str:
    text = str(form or "").strip()
    if not text:
        return ""
    variants = [part.strip() for part in text.split(" / ")]
    if len(variants) > 1:
        stressed_variants = [_stress_display_form(part) or part for part in variants]
        if stressed_variants == variants:
            return ""
        return " / ".join(stressed_variants)
    return _stress_word(text)


def _collect_string_values(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        out: list[str] = []
        for item in value.values():
            out.extend(_collect_string_values(item))
        return out
    if isinstance(value, list):
        out: list[str] = []
        for item in value:
            out.extend(_collect_string_values(item))
        return out
    return []


_LEMMA_EDGE_PUNCTUATION = ' .,…?!;:()[]{}«»"“”'


def _base_lemma(lemma: str) -> str:
    if "/" not in lemma:
        return lemma
    return lemma.split("/", 1)[0].strip(_LEMMA_EDGE_PUNCTUATION)


def _slovnyk_lookup_word(lemma: str) -> str:
    base = _lookup_key(lemma).strip(_LEMMA_EDGE_PUNCTUATION)
    # Pair/aspectual & inflection-paired lemmas ("варити / зварити",
    # "березень / березня") have NO combined slovnyk.me entry, so the joined
    # string misses every dictionary (and the miss gets cached). Look up the
    # first (imperfective / base) form, which carries the canonical article.
    # This also re-keys the cache file, bypassing the previously cached miss.
    if "/" in base:
        base = base.split("/", 1)[0].strip(_LEMMA_EDGE_PUNCTUATION)
    return base


def _slovnyk_cache_path(lemma: str) -> Path:
    stem = _NON_CACHE_CHARS_RE.sub("-", _slovnyk_lookup_word(lemma)).strip("-")
    return SLOVNYK_CACHE / f"{stem or 'empty'}.json"


def _entry_text_without_headword(text: str, lemma: str, headword: str | None = None) -> str:
    cleaned = clean_html_entities(text)
    seen_candidates: set[str] = set()
    for candidate in (headword, lemma, _slovnyk_lookup_word(lemma)):
        if not candidate:
            continue
        normalized_candidate = _strip_stress(candidate).casefold()
        if normalized_candidate in seen_candidates:
            continue
        seen_candidates.add(normalized_candidate)
        pattern = re.compile(rf"^\s*{re.escape(_strip_stress(candidate))}\b", flags=re.IGNORECASE)
        if pattern.search(_strip_stress(cleaned)):
            cleaned = pattern.sub("", _strip_stress(cleaned), count=1).strip()
    return cleaned


# Sense honesty tags (#6437 PR2). Sourced senses keep dictionary provenance;
# AI-minimum / truncated learner text must be labelled so it is never silently
# thin. LINT-001 reads ``completeness: truncated``; LINT-004 (later) will read
# ``source`` provenance including ``ai_minimum``.
SENSE_SOURCE_AI_MINIMUM = "ai_minimum"
SENSE_SOURCE_SOURCED = frozenset(
    {
        "sum20_vetted",
        "btc",
        "dmklinger",
        "manual_native",
        "rag_verified",
    }
)
SENSE_COMPLETENESS_COMPLETE = "complete"
SENSE_COMPLETENESS_TRUNCATED = "truncated"
SENSE_COMPLETENESS_DRAFT = "draft"
SENSE_COMPLETENESS_VALUES = frozenset(
    {
        SENSE_COMPLETENESS_COMPLETE,
        SENSE_COMPLETENESS_TRUNCATED,
        SENSE_COMPLETENESS_DRAFT,
    }
)


def apply_sense_honesty_tags(
    sense: dict[str, Any],
    *,
    truncated: bool = False,
    ai_minimum: bool = False,
) -> dict[str, Any]:
    """Stamp honest ``completeness`` / ``source`` labels on a sense-shaped dict.

    Call whenever enrich emits or mutates a ``senses[]`` row after a hard cap or
    an AI-minimum gloss write. Does not invent gloss text — it only labels.

    ``ai_minimum`` never overwrites a dictionary-backed ``source`` already in
    ``SENSE_SOURCE_SOURCED`` (provenance beats the thin-gloss flag).
    """
    out = dict(sense)
    if truncated:
        out["completeness"] = SENSE_COMPLETENESS_TRUNCATED
    elif ai_minimum and out.get("completeness") not in SENSE_COMPLETENESS_VALUES:
        out["completeness"] = SENSE_COMPLETENESS_DRAFT
    if ai_minimum and out.get("source") not in SENSE_SOURCE_SOURCED:
        out["source"] = SENSE_SOURCE_AI_MINIMUM
    return out


def truncate_with_honesty(text: str, limit: int) -> tuple[str, bool]:
    """Hard-cap prose and report whether truncation occurred (#6437 honesty).

    Prefer this over bare ``_truncate_text`` when the caller can stamp
    ``completeness: truncated`` (or ``apply_sense_honesty_tags``) on the
    surrounding record. Returns ``(text, truncated)``.
    """
    cleaned = clean_html_entities(text)
    if len(cleaned) <= limit:
        return cleaned, False
    return _truncate_text(text, limit), True


# Sense text fields enrich may safely hard-cap: short pedagogy annotations.
# Never ``uk_source_def`` (immutable raw ingestion text, #6437 schema doc) and
# never ``learner_uk``/``learner_en`` (the drill content itself) — those stay
# author-controlled; enrich only guards against a runaway annotation.
_SENSE_HONESTY_CAPPED_FIELDS = ("en_disambiguation", "grammar_notes")
_SENSE_HONESTY_CAP = 300


def apply_manifest_sense_honesty(entry: dict[str, Any]) -> None:
    """Wire the #6437 honesty helpers into the enrich emit path (PR3).

    ``enrich_entry`` is the last deterministic gate before a manifest write,
    so it is the real call site for the PR2 helpers: hard-cap an oversized
    pedagogy annotation with ``truncate_with_honesty`` (never the immutable
    ``uk_source_def`` or the ``learner_uk``/``learner_en`` drill content
    itself), then stamp ``apply_sense_honesty_tags`` so a sense with no
    recorded dictionary provenance is honestly labelled ``ai_minimum``
    instead of silently thin. Mutates ``entry["senses"]`` in place; entries
    without a ``senses`` array (most of the production manifest) are left
    untouched.
    """
    senses = entry.get("senses")
    if not isinstance(senses, list):
        return
    for index, sense in enumerate(senses):
        if not isinstance(sense, dict):
            continue
        truncated = False
        tagged = dict(sense)
        for field in _SENSE_HONESTY_CAPPED_FIELDS:
            value = tagged.get(field)
            if isinstance(value, str):
                clipped, was_cut = truncate_with_honesty(value, _SENSE_HONESTY_CAP)
                if was_cut:
                    tagged[field] = clipped
                    truncated = True
        ai_minimum = not truncated and not tagged.get("source")
        if truncated or ai_minimum:
            tagged = apply_sense_honesty_tags(tagged, truncated=truncated, ai_minimum=ai_minimum)
        senses[index] = tagged


def _truncate_text(text: str, limit: int) -> str:
    """Hard-cap prose when a limit is intentional (idioms, excerpts).

    Prefer breaking at a numbered dictionary sense boundary (e.g. `` 7》``) or a
    sentence end so learners never see mid-word / mid-sense cutoffs. Dictionary
    definition cards should pass ``limit=None`` to ``_definition_body`` instead
    of relying on this for primary VTS/СУМ text (#6437).

    Callers that can carry sense-level honesty metadata should use
    ``truncate_with_honesty`` + ``apply_sense_honesty_tags`` so truncated text
    is never silently thin.
    """
    cleaned = clean_html_entities(text)
    if len(cleaned) <= limit:
        return cleaned
    window = cleaned[:limit]
    # Prefer last complete numbered sense (Ukrainian dict mark 》 or ASCII >>).
    sense_break = max(window.rfind("》"), window.rfind(">>"))
    if sense_break > limit // 3:
        # Keep through end of previous sense body (char before next sense number).
        cut = window.rfind(" ", 0, sense_break)
        if cut > limit // 4:
            return window[:cut].rstrip(" ;,") + "…"
    for sep in (". ", "! ", "? ", "; "):
        pos = window.rfind(sep)
        if pos > limit // 3:
            return window[: pos + 1].rstrip() + "…"
    return cleaned[: limit - 1].rstrip() + "…"


def _parse_slovnyk_entry(
    page_html: str,
    *,
    lemma: str,
    lookup_word: str,
    slug: str,
    url: str,
) -> dict[str, Any] | None:
    parser = _SlovnykArticleParser()
    parser.feed(page_html)
    # Empty-string join (#6465): article_parts already carries explicit "\n" entries
    # at every block-tag boundary (see handle_starttag/handle_endtag above), so block
    # separation survives. A space-join instead corrupted any text split mid-word by
    # an inline tag — e.g. the orthoepy dictionary's letter-level <u>/<sup> phonetic
    # markup turned "книга" into "кн и га". The structured ``paragraphs`` field below
    # already used an empty-string join for the same reason; this aligns article_text
    # with that established, correct pattern.
    article_text = clean_html_entities("".join(parser.article_parts))
    if not article_text:
        return None
    headword = clean_html_entities(" ".join(parser.h1_parts)) or lookup_word
    title = clean_html_entities(" ".join(parser.title_parts)) or headword
    row: dict[str, Any] = {
        "dictionary_slug": slug,
        "dictionary_label": _SLOVNYK_DICT_LABELS.get(slug, slug),
        "word": headword,
        # The https locator the caller requested. Never the page canonical:
        # slovnyk.me publishes that as http, which _valid_slovnyk_positive rejects.
        "source_url": url,
        "title": title,
        # Store the full attested article (#6736): the former 5000-char cap
        # amputated the longest multi-sense VTS/СУМ-20 articles mid-text, and
        # card builders can only quote what the cache kept. Display-length
        # decisions belong to the consumers, not to raw ingestion.
        "text": article_text,
        "query": lemma,
        "lookup_word": lookup_word,
    }
    if parser.paragraphs:
        # Per-<p> bold/plain structure (#6462): lets a consumer like the proverbs
        # extractor pair a bold saying with its following plain-text gloss without
        # re-fetching the page — the flattened ``text`` above already lost that
        # boundary once joined with " ".join(...).
        row["paragraphs"] = [
            {"text": clean_html_entities(p["text"]), "strong": bool(p["strong"])} for p in parser.paragraphs
        ]
    return row


class _SlovnykCacheCollision(ValueError):
    """Distinct lookup identities share a cache filename; refuse publication."""


class _SlovnykTransientError(Exception):
    """Retryable slovnyk.me lookup failure that must not be cached as a miss."""


def _polite_slovnyk_delay() -> None:
    global _last_slovnyk_fetch
    if _last_slovnyk_fetch:
        elapsed = time.monotonic() - _last_slovnyk_fetch
        if elapsed < _SLOVNYK_DELAY_SECONDS:
            time.sleep(_SLOVNYK_DELAY_SECONDS - elapsed)
    _last_slovnyk_fetch = time.monotonic()


def _polite_e2u_delay() -> None:
    global _last_e2u_fetch
    if _last_e2u_fetch:
        elapsed = time.monotonic() - _last_e2u_fetch
        if elapsed < _E2U_DELAY_SECONDS:
            time.sleep(_E2U_DELAY_SECONDS - elapsed)
    _last_e2u_fetch = time.monotonic()


def _polite_wikidata_delay() -> None:
    global _last_wikidata_fetch
    if _last_wikidata_fetch:
        elapsed = time.monotonic() - _last_wikidata_fetch
        if elapsed < _WIKIDATA_DELAY_SECONDS:
            time.sleep(_WIKIDATA_DELAY_SECONDS - elapsed)
    _last_wikidata_fetch = time.monotonic()


def _parse_retry_after(value: str | None) -> float | None:
    """Parse a ``Retry-After`` header (delta-seconds form; Cloudflare uses integers)."""
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return None


def _slovnyk_backoff_sleep(attempt: int, retry_after: float | None) -> None:
    """Sleep before a retry: honor Retry-After, else exponential backoff + jitter."""
    if retry_after is not None:
        delay = retry_after
    else:
        delay = min(_SLOVNYK_BACKOFF_CAP_SECONDS, _SLOVNYK_BACKOFF_BASE_SECONDS * (2**attempt))
    time.sleep(delay + random.uniform(0.0, 0.5))


@dataclass(frozen=True)
class _SlovnykOutcome:
    """Opt-in transport evidence; never inferred from a legacy null cache row."""

    status: str
    row: dict[str, Any] | None = None
    http_status: int | None = None


def _valid_slovnyk_positive(row: Any, slug: str, lookup_word: str) -> bool:
    """Validate identity and direct source locator without changing parser semantics."""
    if not isinstance(row, dict) or row.get("dictionary_slug") != slug:
        return False
    if not all(isinstance(row.get(key), str) and row[key].strip() for key in ("word", "text", "source_url")):
        return False
    try:
        url = urlsplit(row["source_url"])
    except ValueError:
        return False
    prefix = f"/dict/{slug}/"
    return (
        url.scheme == "https"
        and url.netloc == "slovnyk.me"
        and not url.query
        and not url.fragment
        and url.path.startswith(prefix)
        and normalize_word(unquote(url.path[len(prefix) :])) == lookup_word
        and row.get("lookup_word", lookup_word) == lookup_word
    )


def _fetch_slovnyk_outcome(lemma: str, lookup_word: str, slug: str, *, validate: bool = True) -> _SlovnykOutcome:
    """Bounded foreground transport; first access/unsupported HTTP and parse stop."""
    if _phase1_offline_mode() or not lookup_word:
        return _SlovnykOutcome("pending")
    url = f"{_SLOVNYK_BASE}/dict/{slug}/{quote(lookup_word)}"
    for attempt in range(_SLOVNYK_MAX_RETRIES + 1):
        _polite_slovnyk_delay()
        try:
            response = requests.get(url, timeout=20, headers={"User-Agent": _SLOVNYK_USER_AGENT}, allow_redirects=False)
        except requests.RequestException:
            if attempt < _SLOVNYK_MAX_RETRIES:
                _slovnyk_backoff_sleep(attempt, None)
                continue
            return _SlovnykOutcome("transient_error")
        code = response.status_code
        if code == 404:
            return _SlovnykOutcome("not_found", http_status=code)
        if code in {408, 425, 429} or 500 <= code <= 599:
            if attempt < _SLOVNYK_MAX_RETRIES:
                _slovnyk_backoff_sleep(attempt, _parse_retry_after(response.headers.get("Retry-After")))
                continue
            return _SlovnykOutcome("transient_error", http_status=code)
        if code != 200:
            return _SlovnykOutcome("blocked", http_status=code)
        try:
            row = _parse_slovnyk_entry(response.text, lemma=lemma, lookup_word=lookup_word, slug=slug, url=url)
        except (ValueError, TypeError):
            return _SlovnykOutcome("parse_error", http_status=code)
        if row is None or (validate and not _valid_slovnyk_positive(row, slug, lookup_word)):
            return _SlovnykOutcome("parse_error", http_status=code)
        return _SlovnykOutcome("positive", row, code)
    return _SlovnykOutcome("transient_error")


def _fetch_slovnyk_entry(lemma: str, lookup_word: str, slug: str) -> dict[str, Any] | None:
    """Compatible tolerant lookup: row/None, or the established transient exception.

    Strict evidence belongs to the opt-in mirror channel. Tolerant callers keep
    their existing ambiguous None contract and never receive new stop exceptions.
    """
    outcome = _fetch_slovnyk_outcome(lemma, lookup_word, slug, validate=False)
    if outcome.status in {"blocked", "transient_error"}:
        raise _SlovnykTransientError("slovnyk.me request unavailable")
    return outcome.row


def _load_slovnyk_cache_file(path: Path) -> dict[str, Any] | None:
    """Read a cache file's raw JSON with no version gate.

    Internal building block only. ``_slovnyk_cache()`` is the one caller
    allowed to see a stale ``schema_version`` -- it owns the v1 partial-migrate
    / v2+ wholesale-discard-and-refetch logic below. Every other reader must go
    through ``_load_current_slovnyk_cache_file()`` instead, or it will happily
    hand back a v2 row with corrupted `text` (#6524).
    """
    try:
        cache = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return cache if isinstance(cache, dict) else None


def _load_current_slovnyk_cache_file(path: Path) -> dict[str, Any] | None:
    """Read a cache file iff it is already on the current schema version.

    The single version-gated accessor for every *read-only* slovnyk.me cache
    consumer (definition/synonym extraction, anchor backfills, the build-time
    mirror's "already cached" check, ...). A stale v1/v2 row must never look
    authoritative to these callers -- it must look like a cache miss, so the
    row either gets skipped (never healed by that read path) or, for the
    mirror, gets queued for a real ``_slovnyk_cache()`` refetch. See #6524.
    """
    cache = _load_slovnyk_cache_file(path)
    if cache is None or cache.get("schema_version") != _SLOVNYK_CACHE_SCHEMA_VERSION:
        return None
    return cache


def _new_slovnyk_cache(lemma: str, lookup_word: str) -> dict[str, Any]:
    return {
        "schema_version": _SLOVNYK_CACHE_SCHEMA_VERSION,
        "lemma": lemma,
        "lookup_word": lookup_word,
        "fetched_at": dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat(),
        "lookups": {},
    }


def _atomic_slovnyk_json(path: Path, value: Any) -> None:
    """Publish fsynced JSON, preserving existing bytes until atomic replacement.

    Follow dictionary_acquisition's file/directory fsync ordering; unique sibling
    temporary files also protect tolerant enrichment callers from temp collisions.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _resolved_slovnyk_lookup(cache: dict[str, Any], slug: str, lookup_word: str) -> bool:
    """A positive row or identity-bound observed 404 resolves a current lookup."""
    row = cache["lookups"].get(slug)
    if _valid_slovnyk_positive(row, slug, lookup_word):
        return True
    misses = cache.get("not_found")
    return (
        bool(lookup_word)
        and slug in cache["lookups"]
        and row is None
        and isinstance(misses, dict)
        and misses.get(slug) == {"http_status": 404, "lookup_word": lookup_word}
    )


def _slovnyk_cache(
    lemma: str, *, outcomes: dict[str, _SlovnykOutcome] | None = None, slugs: Sequence[str] | None = None
) -> dict[str, Any]:
    """Read/populate tolerant cache; only the foreground mirror opts into evidence."""
    if outcomes is not None:
        return _strict_slovnyk_cache(lemma, outcomes, slugs if slugs is not None else _SLOVNYK_LOOKUP_SLUGS)
    lookup_word = _slovnyk_lookup_word(lemma)
    path = _slovnyk_cache_path(lemma)
    cache = _load_slovnyk_cache_file(path)
    changed = False
    if cache and cache.get("lookup_word") == lookup_word:
        if cache.get("schema_version") in (1, 3):
            raw_lookups = cache.get("lookups")
            if isinstance(raw_lookups, dict):
                cache["lookups"] = {slug: row for slug, row in raw_lookups.items() if row is not None}
            else:
                cache["lookups"] = {}
            cache["schema_version"] = _SLOVNYK_CACHE_SCHEMA_VERSION
            changed = True
        elif cache.get("schema_version") != _SLOVNYK_CACHE_SCHEMA_VERSION:
            cache = _new_slovnyk_cache(lemma, lookup_word)
            changed = True
        lookups = cache.setdefault("lookups", {})
        if not isinstance(lookups, dict):
            lookups = {}
            cache["lookups"] = lookups
            changed = True
    else:
        cache = _new_slovnyk_cache(lemma, lookup_word)
        lookups = cache["lookups"]

    if _phase1_offline_mode():
        return cache

    for slug in _SLOVNYK_LOOKUP_SLUGS:
        if slug in lookups:
            continue
        try:
            lookups[slug] = _fetch_slovnyk_entry(lemma, lookup_word, slug) if lookup_word else None
        except _SlovnykTransientError:
            continue
        changed = True

    if changed:
        _atomic_slovnyk_json(path, cache)
    return cache


def _reusable_slovnyk_cache(cache: Any, lemma: str, lookup_word: str) -> bool:
    """Reuse same-lookup aliases only when their cache filenames also agree."""
    if (
        not isinstance(cache, dict)
        or cache.get("schema_version") != _SLOVNYK_CACHE_SCHEMA_VERSION
        or not isinstance(cache.get("lemma"), str)
        or _slovnyk_lookup_word(cache["lemma"]) != lookup_word
        or _slovnyk_cache_path(cache["lemma"]) != _slovnyk_cache_path(lemma)
        or cache.get("lookup_word") != lookup_word
        or not isinstance(cache.get("lookups"), dict)
    ):
        return False
    try:
        return dt.datetime.fromisoformat(cache["fetched_at"]).tzinfo is not None
    except (KeyError, ValueError, TypeError):
        return False


def _strict_slovnyk_cache(lemma: str, outcomes: dict[str, _SlovnykOutcome], slugs: Sequence[str]) -> dict[str, Any]:
    """Persist strict positives/misses per result; preserve partial work on stops.

    Legacy nulls are unproven and refetched. Observed 404s carry identity-bound
    evidence; offline/empty targets stay pending. The mirror holds its target lock.
    """
    lookup_word = _slovnyk_lookup_word(lemma)
    path = _slovnyk_cache_path(lemma)
    cache = _load_slovnyk_cache_file(path)
    if cache and isinstance(cache.get("lookup_word"), str) and cache["lookup_word"] != lookup_word:
        raise _SlovnykCacheCollision("cache filename collision between distinct lookup identities")
    if not _reusable_slovnyk_cache(cache, lemma, lookup_word):
        cache = _new_slovnyk_cache(lemma, lookup_word)
    for slug in slugs:
        row = cache["lookups"].get(slug)
        if _resolved_slovnyk_lookup(cache, slug, lookup_word):
            outcomes[slug] = _SlovnykOutcome("reused", row)
            continue
        outcome = _fetch_slovnyk_outcome(lemma, lookup_word, slug)
        if outcome.status in {"positive", "not_found"}:
            cache["lookups"][slug] = outcome.row
            if not isinstance(cache.get("not_found"), dict):
                cache["not_found"] = {}
            if outcome.status == "not_found":
                cache["not_found"][slug] = {"http_status": 404, "lookup_word": lookup_word}
            else:
                cache["not_found"].pop(slug, None)
            try:
                _atomic_slovnyk_json(path, cache)
                if _load_current_slovnyk_cache_file(path) != cache:
                    raise OSError("cache persistence mismatch")
            except OSError:
                outcomes[slug] = _SlovnykOutcome("error", http_status=outcome.http_status)
                break
        outcomes[slug] = outcome
        if outcome.status in {"blocked", "parse_error"}:
            break
    return cache


def _cache_lookup(cache: dict[str, Any] | None, slug: str) -> dict[str, Any] | None:
    if not isinstance(cache, dict):
        return None
    lookups = cache.get("lookups")
    if not isinstance(lookups, dict):
        return None
    row = lookups.get(slug)
    return row if isinstance(row, dict) and row.get("text") else None


def _cache_has_lookup(cache: dict[str, Any] | None, slug: str) -> bool:
    if not isinstance(cache, dict):
        return False
    lookups = cache.get("lookups")
    return isinstance(lookups, dict) and slug in lookups


def _cache_store_lookup(lemma: str, cache: dict[str, Any], slug: str, row: dict[str, Any] | None) -> None:
    if _phase1_offline_mode():
        return
    lookups = cache.setdefault("lookups", {})
    if not isinstance(lookups, dict):
        return
    lookups[slug] = row
    if isinstance(cache.get("not_found"), dict):
        cache["not_found"].pop(slug, None)
    path = _slovnyk_cache_path(lemma)
    _atomic_slovnyk_json(path, cache)


@lru_cache(maxsize=4096)
def _vesum_word_analyses(word: str) -> tuple[tuple[str, str], ...]:
    """Return immutable ``(lemma, pos)`` VESUM analyses for one word form."""
    try:
        rows = verify_word(word)
    except Exception:
        return ()
    analyses = {
        (str(row.get("lemma") or ""), str(row.get("pos") or "")) for row in rows if row.get("lemma") and row.get("pos")
    }
    return tuple(sorted(analyses))


def _vesum_word_poses(word: str) -> set[str]:
    return {pos for _lemma, pos in _vesum_word_analyses(word)}


def _vesum_base_lemma(word: str) -> str | None:
    """Resolve an inflected surface form to its VESUM base lemma (моєму → мій,
    п'ємо → пити) ONLY when that base is unambiguous. If the form maps to several
    distinct lemmas — a homograph, e.g. «став» → стати (verb) / став (noun) — return
    None rather than guess, so we never show an unrelated word's definition. Also
    returns None when the word is already its own lemma or VESUM has no analysis."""
    surface = _lookup_key(word).casefold()
    bases = {lemma for lemma, _pos in _vesum_word_analyses(surface) if lemma and lemma.casefold() != surface}
    return next(iter(bases)) if len(bases) == 1 else None


def _vesum_base_lemma_for_entry_pos(word: str, entry_pos: object) -> str | None:
    """Resolve an inflected form to a VESUM base matching the entry POS."""
    target_pos = _MANIFEST_POS_TO_VESUM_POS.get(_lookup_key(str(entry_pos or "")))
    if not target_pos:
        return None
    surface = _lookup_key(word).casefold()
    bases = {
        lemma
        for lemma, pos in _vesum_word_analyses(surface)
        if lemma and lemma.casefold() != surface and pos == target_pos
    }
    return next(iter(bases)) if len(bases) == 1 else None


def _base_lookup_for_entry(lemma: str, entry_pos: object) -> str | None:
    base = _vesum_base_lemma_for_entry_pos(lemma, entry_pos)
    if not base or _has_whitespace(base):
        return None
    direct = _lookup_key(_base_lemma(lemma)).casefold()
    base_key = _lookup_key(base).casefold()
    return base if base_key and base_key != direct else None


def _with_base_source_label(block: dict[str, Any], base_form: str) -> dict[str, Any]:
    labeled = dict(block)
    source = str(labeled.get("source") or "").strip()
    label = f"base form {base_form}"
    labeled["source"] = f"{source} ({label})" if source else label
    return labeled


@lru_cache(maxsize=8192)
def _slovnyk_base_row(base_lemma: str, slug: str) -> dict[str, Any] | None:
    """Fetch a slovnyk.me row for a resolved base lemma, deduped within a run so a
    base shared by many forms (мій ← моєму, мого, моїй …) is fetched once."""
    lookup_word = _slovnyk_lookup_word(base_lemma)
    if not lookup_word:
        return None
    try:
        return _fetch_slovnyk_entry(base_lemma, lookup_word, slug)
    except _SlovnykTransientError:
        return None


def _safe_synonym_set(lemma: str) -> set[str]:
    return {_lookup_key(item) for item in _A1_SENSE_SYNONYMS.get(_lookup_key(lemma), ())}


def _headword_pos_for_synonyms(lemma: str, entry_pos: str | None = None) -> str | None:
    normalized = _lookup_key(lemma)
    if normalized in _SYNONYM_HEADWORD_POS_OVERRIDES:
        return _SYNONYM_HEADWORD_POS_OVERRIDES[normalized]

    mapped_pos = _MANIFEST_POS_TO_VESUM_POS.get(_lookup_key(entry_pos or ""))
    if mapped_pos:
        return mapped_pos

    lookup_word = _slovnyk_lookup_word(lemma)
    if not lookup_word or " " in lookup_word:
        return None
    poses = _vesum_word_poses(lookup_word)
    if len(poses) == 1:
        return next(iter(poses))
    return None


def _candidate_is_headword_variant(lemma: str, candidate: str, headword_pos: str) -> bool:
    headword = _slovnyk_lookup_word(lemma)
    headword_lemmas = {analysis_lemma for analysis_lemma, pos in _vesum_word_analyses(headword) if pos == headword_pos}
    if not headword_lemmas:
        headword_lemmas = {_lookup_key(variant) for variant in _split_lemma_variants(_strip_stress(lemma))}
    return any(
        pos == headword_pos and analysis_lemma in headword_lemmas
        for analysis_lemma, pos in _vesum_word_analyses(candidate)
    )


def _candidate_matches_headword_pos(candidate: str, headword_pos: str) -> bool:
    return any(pos == headword_pos for _lemma, pos in _vesum_word_analyses(candidate))


def _synonym_body(text: str, lemma: str, headword: str | None, slug: str | None = None) -> str:
    body = _SOURCE_TAIL_RE.sub("", _entry_text_without_headword(text, lemma, headword))
    body = primary_synonym_sense_text(body, slug or "")
    body = re.split(r"\s+[—–]\s+[А-ЯІЇЄҐA-Z]", body, maxsplit=1)[0]
    body = re.sub(r"\((діал|розм|заст|д|з)\.?\)", r" \1. ", body, flags=re.IGNORECASE)
    body = re.sub(
        r"\((?:про|який|яка|яке|які|на|зі сл\.|сл\.|від|для|у|в)\b[^)]*\)",
        " ",
        body,
        flags=re.IGNORECASE,
    )
    body = re.sub(r"\([^)]*\)", " ", body)
    return body


def _clean_synonym_candidate(candidate: str, lemma: str) -> str | None:
    term = _strip_stress(candidate)
    term = term.replace("�", " ")
    term = re.sub(r"<[^>]+>", " ", term)
    term = term.replace("(", ",").replace(")", ",")
    term = _SYNONYM_LABEL_RE.sub(" ", term)
    term = re.sub(r"\s+", " ", term).strip()
    term = term.strip(' \t\r\n.,;:!?/\\[]{}«»"“”<>')
    term = term.casefold()
    if not term or term in _BLOCKED_SYNONYMS:
        return None
    if _LATIN_RE.search(term) or not _UKRAINIAN_TEXT_RE.fullmatch(term):
        return None
    words = term.split()
    if len(words) > 3 or words[0] in _SYNONYM_STOP_STARTS:
        return None
    for label in _SYNONYM_LABEL_WORDS:
        if term == label or term.startswith(f"{label} "):
            return None
    for variant in _split_lemma_variants(_strip_stress(lemma)):
        normalized_variant = variant.casefold()
        if term == normalized_variant or _contains_whole_token(term, normalized_variant):
            return None
    excluded = _WRONG_SENSE_SYNONYMS.get(_base_lemma(lemma).casefold())
    if excluded:
        normalized = term.replace("’", "'").replace("ʼ", "'").replace("`", "'")
        if normalized in excluded:
            return None
    return term


def _is_safe_slovnyk_synonym(
    lemma: str,
    candidate: str,
    headword_pos: str,
    *,
    require_allowlist: bool = False,
) -> bool:
    if require_allowlist and candidate not in _safe_synonym_set(lemma):
        return False
    if not _candidate_matches_headword_pos(candidate, headword_pos):
        return False
    return not _candidate_is_headword_variant(lemma, candidate, headword_pos)


def _extract_qualifier(text: str) -> str | None:
    lower_text = text.lower()
    if re.search(r"\bдіал\b\.?|\bд\.", lower_text):
        return "діал."
    if re.search(r"\bрозм\b\.?", lower_text):
        return "розм."
    if re.search(r"\bзаст\b\.?|\bз\.", lower_text):
        return "заст."
    if re.search(r"\bрідше\b\.?", lower_text):
        return "рідше"
    if re.search(r"\bрідко\b\.?", lower_text):
        return "рідко"
    return None


def _synonyms_from_slovnyk_row(
    row: dict[str, Any],
    lemma: str,
    headword_pos: str,
    *,
    require_allowlist: bool = False,
) -> list[str]:
    body = _synonym_body(
        str(row.get("text") or ""),
        lemma,
        str(row.get("word") or ""),
        str(row.get("dictionary_slug") or ""),
    )
    chunks = re.split(r"[,;/]", body)
    out: list[str] = []
    seen: set[str] = set()
    for chunk in chunks:
        for part in re.split(r"[()]", chunk):
            qualifier = _extract_qualifier(part)
            term = _clean_synonym_candidate(part, lemma)
            if (
                term
                and term not in seen
                and _is_safe_slovnyk_synonym(
                    lemma,
                    term,
                    headword_pos,
                    require_allowlist=require_allowlist,
                )
            ):
                seen.add(term)
                term_with_tag = f"{term} ({qualifier})" if qualifier else term
                out.append(term_with_tag)
    return out


def _base_word(term: str) -> str:
    return term.split(" (")[0]


def _ulif_has_tables(conn: SQLiteConnection) -> bool:
    try:
        return bool(
            conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ulif_dictua_entries'").fetchone()
        )
    except sqlite3.OperationalError:
        return False


def _synonyms_ulif(conn: SQLiteConnection, lemma: str) -> dict[str, Any] | None:
    """Extract sense-split synonym groups directly from authoritative ULIF DictUA in sources.db."""
    if not _ulif_has_tables(conn):
        return None
    normalized = _lookup_key(strip_acute_stress(lemma))
    try:
        entry = conn.execute(
            "SELECT id, canonical_headword FROM ulif_dictua_entries WHERE normalized_query = ? AND status = 'ok'",
            (normalized,),
        ).fetchone()
        if not entry:
            return None

        rows = conn.execute(
            "SELECT source_order, payload_json FROM ulif_dictua_sections WHERE entry_id = ? AND kind = 'synonyms' ORDER BY source_order",
            (entry[0],),
        ).fetchall()
    except sqlite3.OperationalError:
        return None

    if not rows:
        return None

    lemma_key = _lookup_key(strip_acute_stress(lemma))
    excluded = _WRONG_SENSE_SYNONYMS.get(_base_lemma(lemma).casefold())
    synsets: list[dict[str, Any]] = []
    flat_items: list[str] = []
    seen_flat: set[str] = set()
    synset_id = 0

    for _source_order, payload_json in rows:
        try:
            data = json.loads(payload_json)
        except Exception:
            continue
        terms = data.get("terms") or []
        register_labels = data.get("register_labels") or []
        citations = data.get("citations") or []

        members: list[dict[str, Any]] = []
        for term_obj in terms:
            raw_term = term_obj.get("text") if isinstance(term_obj, dict) else str(term_obj)
            if not raw_term:
                continue
            # Term text in ULIF is often ALLCAPS with stress, e.g. "КНИ́ЖКА" -> "кни́жка", or "[ ІНАКИЙ ]"
            cleaned_raw = re.sub(r"^[\[\]\s]+|[\[\]\s]+$", "", raw_term)
            stressed = cleaned_raw.strip().lower()
            clean_lemma = _strip_stress(stressed).casefold()
            key = _lookup_key(clean_lemma)
            if not clean_lemma or key == lemma_key or clean_lemma in _BLOCKED_SYNONYMS:
                continue
            if excluded:
                norm_term = clean_lemma.replace("’", "'").replace("ʼ", "'").replace("`", "'")
                if norm_term in excluded:
                    continue
            if not _vesum_valid_synonym(clean_lemma):
                continue

            member: dict[str, Any] = {
                "lemma": clean_lemma,
                "stressed": stressed,
            }
            if register_labels:
                member["register"] = register_labels[0]
            members.append(member)
            if clean_lemma not in seen_flat:
                seen_flat.add(clean_lemma)
                flat_items.append(clean_lemma)

        if not members:
            continue

        synset_id += 1
        synset: dict[str, Any] = {
            "id": synset_id,
            "members": members,
        }
        if citations:
            # First citation is typically the definition/gloss
            synset["gloss"] = {"text": str(citations[0])}
        synsets.append(synset)

    if not flat_items:
        return None

    return {
        "items": flat_items[:48],
        "synsets": synsets,
        "source": ULIF_DICTUA_LABEL,
        "source_urls": [ULIF_DICTUA_URL],
    }


def _stress_ulif(conn: SQLiteConnection, lemma: str) -> dict[str, str] | None:
    """Authoritative lexicographical stress from ULIF DictUA."""
    if not _ulif_has_tables(conn):
        return None
    normalized = _lookup_key(strip_acute_stress(lemma))
    try:
        row = conn.execute(
            "SELECT canonical_headword FROM ulif_dictua_entries WHERE normalized_query = ? AND status = 'ok'",
            (normalized,),
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    if not row or not row[0]:
        return None

    raw_hw = str(row[0]).strip()
    hw = re.sub(r"\s+\d+$", "", raw_hw).strip()
    if not hw:
        return None

    if _strip_stress(hw).casefold() != normalized:
        return None

    if _STRESS_MARK_RE.search(unicodedata.normalize("NFKD", hw)):
        return {
            "form": hw,
            "source": ULIF_DICTUA_LABEL,
        }
    return None


def _synonyms_slovnyk_sense_groups(
    lemma: str,
    cache: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Parse sense-split synonym groups from slovnyk.me ``/dict/synonyms/``.

    Each paragraph is one sense nest: stressed headwords (often in CAPS) with
    optional parenthetical glosses and a citation tail. Emits mphdict-compatible
    ``synsets`` so the Atlas UI can render sense cards, not a flat chip dump.
    """
    cache = cache if cache is not None else _slovnyk_cache(lemma)
    row = _cache_lookup(cache, "synonyms")
    if not row:
        return None
    raw = clean_html_entities(str(row.get("text") or "")).strip()
    raw = re.sub(r"\s*Джерело:.*$", "", raw)
    if not raw:
        return None
    # Prefer paragraph-like splits after sentence-ending citation ``).``
    paragraphs = re.split(r"(?<=\.)\s+(?=[А-ЯІЇЄҐA-Z])", raw)
    if len(paragraphs) < 2:
        paragraphs = [raw]

    lemma_key = _lookup_key(lemma)
    synsets: list[dict[str, Any]] = []
    flat_items: list[str] = []
    seen_flat: set[str] = set()
    synset_id = 0
    for para in paragraphs:
        para = re.sub(r"\s+", " ", para).strip()
        if len(para) < 8:
            continue
        # Members: sequences with combining acute or ALLCAPS-ish Ukrainian heads.
        # Capture token + optional (gloss) and optional register tag.
        member_pat = re.compile(
            r"(?P<head>[А-ЯІЇЄҐа-яіїєґ'’́-]{2,40})"
            r"(?:\s*\((?P<gloss>[^)]{1,120})\))?"
            r"(?:\s+(?P<reg>рідше|рідко|підсил\.?|діал\.?|розм\.?|підсил))?",
        )
        members: list[dict[str, Any]] = []
        seen_members: set[str] = set()
        sense_gloss: str | None = None
        for match in member_pat.finditer(para):
            head = match.group("head").strip()
            # Keep heads that look dictionary-stressed or title-ish
            if "́" not in head and not re.search(r"[А-ЯІЇЄҐ]{2,}", head):
                continue
            clean = _strip_stress(head)
            key = _lookup_key(clean)
            if not key or key == lemma_key or key in seen_members:
                if key == lemma_key and match.group("gloss") and not sense_gloss:
                    sense_gloss = match.group("gloss").strip()
                continue
            if len(clean.split()) > 3:
                continue
            if not _UKRAINIAN_TEXT_RE.fullmatch(clean.casefold()):
                continue
            seen_members.add(key)
            lemma_form = clean.casefold()
            excluded = _WRONG_SENSE_SYNONYMS.get(_base_lemma(lemma).casefold())
            if excluded:
                normalized = lemma_form.replace("’", "'").replace("ʼ", "'").replace("`", "'")
                if normalized in excluded:
                    continue
            if lemma_form in _BLOCKED_SYNONYMS:
                continue
            member: dict[str, Any] = {
                "lemma": lemma_form,
                "stressed": head,
            }
            gloss_text = (match.group("gloss") or "").strip()
            # Parenthetical alternate head (УЧОРА́ШНІЙ) is not a sense gloss.
            if gloss_text and not re.fullmatch(r"[А-ЯІЇЄҐ́'’-]+", gloss_text.replace(" ", "")):
                member["gloss"] = {"text": gloss_text}
                if sense_gloss is None:
                    sense_gloss = gloss_text
            members.append(member)
            if lemma_form not in seen_flat:
                seen_flat.add(lemma_form)
                flat_items.append(lemma_form)
        if not members:
            continue
        synset_id += 1
        synset: dict[str, Any] = {"id": synset_id, "members": members}
        if sense_gloss:
            synset["gloss"] = {"text": sense_gloss}
        synsets.append(synset)

    if not flat_items:
        # Fall back to legacy flat chip extraction.
        headword_pos = _headword_pos_for_synonyms(lemma) or ""
        flat = _synonyms_from_slovnyk_row(row, lemma, headword_pos)
        if not flat:
            return None
        return {
            "items": flat[:24],
            "source": SYNONYMS_LABEL,
            "source_urls": [str(row.get("source_url") or "")] if row.get("source_url") else [],
        }

    mirror_url = str(row.get("source_url") or "")
    official_urls, mirror_urls = remap_url_list([mirror_url] if mirror_url else [])
    block: dict[str, Any] = {
        "items": flat_items[:48],
        "synsets": synsets,
        "source": SYNONYMS_LABEL,
    }
    if official_urls:
        block["source_urls"] = official_urls
    if mirror_urls:
        block["mirror_source_urls"] = mirror_urls
    return block


def _synonyms_mphdict(lemma: str) -> dict[str, Any] | None:
    """Return offline mphdict synonym groups without flattening sense boundaries."""
    result = mphdict_synonyms(lemma)
    if not result:
        return None
    synsets = result.get("synsets")
    if not isinstance(synsets, list) or not synsets:
        return None

    lookup_key = _lookup_key(lemma)
    items: list[str] = []
    seen: set[str] = set()
    excluded = _WRONG_SENSE_SYNONYMS.get(_base_lemma(lemma).casefold())
    for synset in synsets:
        if not isinstance(synset, dict):
            continue
        members = synset.get("members")
        if not isinstance(members, list):
            continue
        for member in members:
            if not isinstance(member, dict):
                continue
            member_lemma = str(member.get("lemma") or "").strip()
            if not member_lemma or _lookup_key(member_lemma) == lookup_key:
                continue
            if excluded:
                norm_cand = member_lemma.casefold().replace("’", "'").replace("ʼ", "'").replace("`", "'")
                if norm_cand in excluded:
                    continue
            if member_lemma not in seen:
                seen.add(member_lemma)
                items.append(member_lemma)
    if not items:
        return None

    out_synsets: list[dict[str, Any]] = synsets
    if excluded:
        clean_synsets: list[dict[str, Any]] = []
        for synset in synsets:
            if not isinstance(synset, dict):
                continue
            members = synset.get("members")
            if not isinstance(members, list):
                continue
            valid_members: list[dict[str, Any]] = []
            for member in members:
                if not isinstance(member, dict):
                    continue
                member_lemma = str(member.get("lemma") or "").strip()
                norm_cand = member_lemma.casefold().replace("’", "'").replace("ʼ", "'").replace("`", "'")
                if norm_cand in excluded:
                    continue
                valid_members.append(member)
            if valid_members:
                synset_copy = dict(synset)
                synset_copy["members"] = valid_members
                clean_synsets.append(synset_copy)
        if not clean_synsets:
            return None
        out_synsets = clean_synsets

    return {
        "items": items[:24],
        "synsets": out_synsets,
        "source": MPHDICT_SYNONYMS_LABEL,
    }


def _clean_atlas_chip_candidate(candidate: str, lemma: str) -> str | None:
    term = _strip_stress(candidate)
    term = re.sub(r"<[^>]+>", " ", term)
    term = re.sub(r"\s+", " ", term).strip()
    term = term.strip(' \t\r\n.,;:!?/\\[]{}«»"“”<>')
    term = term.casefold()
    if not term or term in _BLOCKED_SYNONYMS:
        return None
    if _LATIN_RE.search(term) or not _UKRAINIAN_TEXT_RE.fullmatch(term):
        return None
    words = term.split()
    if len(words) > 4:
        return None
    for variant in _split_lemma_variants(_strip_stress(lemma)):
        if term == variant.casefold():
            return None
    return term


def _wiktionary_has_antonyms_column(conn: SQLiteConnection) -> bool:
    try:
        return any(row[1] == "antonyms" for row in conn.execute("PRAGMA table_info(wiktionary)"))
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return False
        raise


def _candidate_matches_entry_pos(candidate: str, entry_pos: str | None) -> bool:
    mapped_pos = _MANIFEST_POS_TO_VESUM_POS.get(_lookup_key(entry_pos or ""))
    if not mapped_pos or _has_whitespace(candidate):
        return True
    return _candidate_matches_headword_pos(candidate, mapped_pos)


def _antonyms_ulif(
    conn: SQLiteConnection,
    lemma: str,
    *,
    entry_pos: str | None = None,
) -> dict[str, Any] | None:
    """Antonym chips from authoritative ULIF DictUA antonym rows."""
    if not _ulif_has_tables(conn):
        return None

    source_term = _canonical_synonym_term(lemma)
    if not source_term or not _vesum_valid_synonym(source_term):
        return None

    base_key = _base_lemma(lemma).casefold().replace("’", "'").replace("ʼ", "'").replace("`", "'")
    if base_key in _DROP_ANTONYM_LEMMAS:
        return None
    wrong_terms = _WRONG_ANTONYMS.get(base_key)

    normalized = _lookup_key(strip_acute_stress(lemma))
    try:
        entry = conn.execute(
            "SELECT id FROM ulif_dictua_entries WHERE normalized_query = ? AND status = 'ok'",
            (normalized,),
        ).fetchone()
        if not entry:
            return None

        rows = conn.execute(
            "SELECT source_order, payload_json FROM ulif_dictua_sections WHERE entry_id = ? AND kind = 'antonyms' ORDER BY source_order",
            (entry[0],),
        ).fetchall()
    except sqlite3.OperationalError:
        return None

    if not rows:
        return None

    items: list[str] = []
    seen: set[str] = set()

    for _source_order, payload_json in rows:
        try:
            data = json.loads(payload_json)
        except Exception:
            continue
        for r in data.get("rows", []):
            if not isinstance(r, dict):
                continue
            r_kind = r.get("kind")
            candidates: list[str] = []
            if r_kind == "paired_sense":
                l_terms = [
                    t.get("text", "") if isinstance(t, dict) else str(t) for t in r.get("left", {}).get("terms", [])
                ]
                r_terms = [
                    t.get("text", "") if isinstance(t, dict) else str(t) for t in r.get("right", {}).get("terms", [])
                ]
                l_cleans = [_strip_stress(t).casefold() for t in l_terms if t]
                r_cleans = [_strip_stress(t).casefold() for t in r_terms if t]

                if normalized in l_cleans:
                    candidates.extend(r_terms)
                elif normalized in r_cleans:
                    candidates.extend(l_terms)
            elif r_kind == "relation_note":
                text = str(r.get("text") or "")
                if "~" in text:
                    for clause in re.split(r"[;,]", text):
                        if "~" not in clause:
                            continue
                        parts = clause.split("~")
                        if len(parts) != 2:
                            continue
                        left_part = re.sub(r"^[□◘○.\s]+|[□◘○.\s]+$", "", re.sub(r"\(.*?\)", "", parts[0]))
                        right_part = re.sub(r"^[□◘○.\s]+|[□◘○.\s]+$", "", re.sub(r"\(.*?\)", "", parts[1]))
                        left_words = [_strip_stress(w).strip().casefold() for w in re.split(r"//", left_part)]
                        right_words = [_strip_stress(w).strip().casefold() for w in re.split(r"//", right_part)]
                        if normalized in left_words:
                            candidates.extend(right_words)
                        elif normalized in right_words:
                            candidates.extend(left_words)

            for raw_cand in candidates:
                clean_cand = re.sub(r"^[\[\]\s]+|[\[\]\s]+$", "", str(raw_cand))
                term = _clean_atlas_chip_candidate(clean_cand, lemma)
                if not term or term in seen or not _vesum_valid_synonym(term):
                    continue
                if len(term) < 2 or term in {"ти", "до", "на", "за", "по"}:
                    continue
                if wrong_terms:
                    norm_term = term.replace("’", "'").replace("ʼ", "'").replace("`", "'")
                    if norm_term in wrong_terms:
                        continue
                if _candidate_matches_entry_pos(term, entry_pos):
                    seen.add(term)
                    items.append(term)

    if not items:
        return None

    return {
        "items": items[:12],
        "source": ULIF_DICTUA_LABEL,
        "source_urls": [ULIF_DICTUA_URL],
    }


def _antonyms_wiktionary(
    conn: SQLiteConnection,
    lemma: str,
    *,
    entry_pos: str | None = None,
) -> dict[str, Any] | None:
    """Antonym chips from explicit Wiktionary antonym rows, omitted when empty."""
    if not _wiktionary_has_antonyms_column(conn):
        return None

    source_term = _canonical_synonym_term(lemma)
    if not source_term or not _vesum_valid_synonym(source_term):
        return None

    # #3197 — per-lemma pedagogy filter over the raw Вікісловник antonym column.
    base_key = _base_lemma(lemma).casefold().replace("’", "'").replace("ʼ", "'").replace("`", "'")
    if base_key in _DROP_ANTONYM_LEMMAS:
        return None
    wrong_terms = _WRONG_ANTONYMS.get(base_key)

    items: list[str] = []
    seen: set[str] = set()
    try:
        for variant in _etymology_lookup_variants(_base_lemma(lemma)):
            row = conn.execute(
                "SELECT antonyms FROM wiktionary WHERE word = ? COLLATE NOCASE AND antonyms != '' LIMIT 1",
                (variant,),
            ).fetchone()
            if not row:
                continue
            try:
                candidates = json.loads(row[0] or "[]")
            except (TypeError, ValueError):
                candidates = []
            if not isinstance(candidates, list):
                continue
            for candidate in candidates:
                term = _clean_atlas_chip_candidate(str(candidate), lemma)
                if not term or term in seen or not _vesum_valid_synonym(term):
                    continue
                if wrong_terms:
                    normalized = term.replace("’", "'").replace("ʼ", "'").replace("`", "'")
                    if normalized in wrong_terms:
                        continue
                if _candidate_matches_entry_pos(term, entry_pos):
                    seen.add(term)
                    items.append(term)
            if items:
                break
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return None
        raise

    if not items:
        return None
    return {
        "items": items[:12],
        "source": "Вікісловник: explicit antonym list",
        "source_urls": [f"https://uk.wiktionary.org/wiki/{quote(_base_lemma(lemma))}"],
    }


def _protect_idiom_abbreviation_periods(text: str) -> str:
    protected = text
    for abbreviation in _IDIOM_ABBREVIATIONS_WITH_INTERNAL_DOTS:
        pattern = re.escape(abbreviation).replace(r"\ ", r"\s+")
        protected = re.sub(
            pattern,
            lambda match: match.group(0).replace(".", _IDIOM_DOT_PLACEHOLDER),
            protected,
            flags=re.IGNORECASE,
        )
    return protected


def _restore_idiom_abbreviation_periods(text: str) -> str:
    return text.replace(_IDIOM_DOT_PLACEHOLDER, ".")


def _split_idiom_text(text: str, lemma: str, headword: str | None) -> tuple[str, str] | None:
    body = _SOURCE_TAIL_RE.sub("", _entry_text_without_headword(text, lemma, headword))
    body = clean_html_entities(body).strip(" .")
    if not body:
        return None
    protected_body = _protect_idiom_abbreviation_periods(body)
    match = re.match(r"(.{3,220}?\.)\s+(.+)", protected_body, flags=re.DOTALL)
    if match:
        phrase = _restore_idiom_abbreviation_periods(match.group(1)).strip(" .")
        definition = _restore_idiom_abbreviation_periods(match.group(2)).strip()
    else:
        words = body.split()
        phrase = " ".join(words[: min(len(words), 8)]).strip(" .")
        definition = " ".join(words[min(len(words), 8) :]).strip() or body
    if not phrase:
        return None
    # Keep full idiom definitions + examples when feasible (#6437). Old 650-char
    # cap cut mid-sentence (e.g. «…дотеп…»). Soft-cap only extreme outliers.
    return phrase, _truncate_text(definition, 4000) if len(definition) > 4000 else definition


def _parse_phraseology_items(text: str, lemma: str) -> list[dict[str, str]]:
    """Split a slovnyk.me phraseology article into one item per idiom head.

    Heads carry combining acute stress (́). Abbreviations like «і т. ін.» /
    «зі сл.» are protected so they do not create false head boundaries.
    """
    body = _clean_phraseology_text(text)
    body = re.sub(r"\s*Джерело:.*$", "", body)
    for variant in _split_lemma_variants(lemma):
        body = re.sub(rf"^{re.escape(variant)}\s+", "", body, count=1, flags=re.IGNORECASE)
    protected = _protect_idiom_abbreviation_periods(body)
    pattern = re.compile(
        r"(?P<head>[^.]{2,100}?́[^.]{0,80}?)\.\s+"
        r"(?P<body>.*?)(?=(?:[^.]{0,80}?́[^.]{0,80}?)\.\s+|$)",
        re.DOTALL,
    )
    items: list[dict[str, str]] = []
    seen: set[str] = set()
    for match in pattern.finditer(protected):
        head = _restore_idiom_abbreviation_periods(re.sub(r"\s+", " ", match.group("head"))).strip(" .")
        definition = _restore_idiom_abbreviation_periods(re.sub(r"\s+", " ", match.group("body"))).strip()
        # If definition leaked into head after protected abbreviations, split it.
        leak = re.match(
            r"^(?P<head>.+?(?:ін\.|д\.))\s+(?P<rest>[А-ЯІЇЄҐ«\"“(—–-].+)$",
            head,
        )
        if leak:
            head = leak.group("head").strip(" .")
            definition = f"{leak.group('rest')} {definition}".strip()
        if len(head) < 3 or len(definition) < 12:
            continue
        if "́" not in head or len(head) > 110:
            continue
        key = _lookup_key(head)
        if key in seen:
            continue
        seen.add(key)
        items.append(
            {
                "text": head,
                "phrase": head,
                "definition": definition if len(definition) <= 4000 else _truncate_text(definition, 4000),
                "source": PHRASEOLOGY_LABEL,
            }
        )
    return items


def _idioms_slovnyk(lemma: str, cache: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Phraseology cards from the slovnyk.me Фразеологічний page (multi-item)."""
    cache = cache if cache is not None else _slovnyk_cache(lemma)
    row = _cache_lookup(cache, "phraseology")
    if not row:
        return None
    items = _parse_phraseology_items(str(row.get("text") or ""), lemma)
    if not items:
        # Fall back to single-item split for oddly formatted pages.
        split = _split_idiom_text(str(row.get("text") or ""), lemma, str(row.get("word") or ""))
        if not split:
            return None
        phrase, definition = split
        items = [
            {
                "text": phrase,
                "phrase": phrase,
                "definition": definition if len(definition) <= 4000 else _truncate_text(definition, 4000),
                "source": PHRASEOLOGY_LABEL,
            }
        ]
    mirror_url = str(row.get("source_url") or "")
    for item in items:
        attach_official_url(
            item,
            mirror_url=mirror_url,
            slug="phraseology",
            word=str(row.get("word") or lemma),
        )
    official_urls, mirror_urls = remap_url_list([mirror_url] if mirror_url else [])
    block: dict[str, Any] = {
        "items": items,
        "source": PHRASEOLOGY_LABEL,
    }
    if official_urls:
        block["source_urls"] = official_urls
    if mirror_urls:
        block["mirror_source_urls"] = mirror_urls
    return block


def _parse_proverb_items(paragraphs: list[dict[str, Any]], lemma: str) -> list[dict[str, Any]]:
    """Pair each bold saying paragraph on slovnyk.me's proverbs page with its
    following plain-text gloss paragraph(s), one item per saying (#6462).

    The proverbs dictionary (``Приповідки або українсько-народня філософія``)
    renders every saying as a single ``<p><strong>…</strong></p>`` immediately
    followed by zero or more plain ``<p>`` paragraphs that paraphrase it — a
    multi-sentence gloss (e.g. «Значіння, як і сказано. Байдуже про роботу…»)
    is one gloss, not two proverbs, so pairing must use the ``<p>`` boundary
    (``paragraphs``) rather than sentence-ending periods in flattened text.
    An occasional two-line rhymed couplet (bold first line, plain second line
    with no true gloss) is a known false-gloss edge case — the raw HTML gives
    no distinguishing signal from a real paraphrase, so it is accepted as a
    gloss rather than invented as split proverb text.
    """
    items: list[dict[str, Any]] = []
    seen: set[str] = set()
    headword = _strip_stress(lemma).casefold()
    current: dict[str, Any] | None = None
    gloss_parts: list[str] = []

    def _flush() -> None:
        if current is None:
            return
        gloss = " ".join(gloss_parts).strip()
        if gloss:
            current["gloss"] = gloss
        items.append(current)

    for para in paragraphs:
        text = re.sub(r"\s+", " ", str(para.get("text") or "")).strip(" .")
        if not text:
            continue
        if para.get("strong"):
            _flush()
            key = _lookup_key(text)
            if key in seen or key == headword:
                current = None
                gloss_parts = []
                continue
            seen.add(key)
            current = {"text": text, "source": PROVERBS_LABEL}
            gloss_parts = []
        elif current is not None:
            gloss_parts.append(text if text.endswith((".", "!", "?")) else f"{text}.")
    _flush()
    return items


def _proverbs_slovnyk(lemma: str, cache: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Приповідки (folk-proverb) items from the slovnyk.me proverbs page (#6462)."""
    cache = cache if cache is not None else _slovnyk_cache(lemma)
    row = _cache_lookup(cache, "proverbs")
    if not row:
        return None
    paragraphs = row.get("paragraphs")
    if not isinstance(paragraphs, list):
        return None
    items = _parse_proverb_items(paragraphs, lemma)
    if not items:
        return None
    mirror_url = str(row.get("source_url") or "")
    for item in items:
        attach_official_url(item, mirror_url=mirror_url, slug="proverbs", word=str(row.get("word") or lemma))
    official_urls, mirror_urls = remap_url_list([mirror_url] if mirror_url else [])
    block: dict[str, Any] = {
        "items": items,
        "source": PROVERBS_LABEL,
    }
    if official_urls:
        block["source_urls"] = official_urls
    if mirror_urls:
        block["mirror_source_urls"] = mirror_urls
    return block


def _strip_leading_headword_once(text: str, lemma: str, headword: str | None = None) -> str:
    """Remove the dictionary headword once from the start of an essay body.

    Unlike ``_entry_text_without_headword``, this does not re-scan remaining
    text for the same lemma (which would eat the capitalised first word of a
    Davydov topic title such as «Що, який, котрий…»).
    """
    cleaned = re.sub(r"\s+", " ", clean_html_entities(text)).strip()
    head = _strip_stress(headword or lemma).strip()
    if not head:
        return cleaned
    return re.sub(
        rf"^{re.escape(head)}\b[\s:–—-]*",
        "",
        cleaned,
        count=1,
        flags=re.IGNORECASE,
    ).strip()


def _split_usage_note_title(body: str) -> tuple[str | None, str]:
    """Split an optional short topic header from a Davydov essay body (#6463).

    «Як ми говоримо» articles usually open with the forms under discussion
    (e.g. «Що, який, котрий, которий» / «Говорити й казати») then the prose
    essay. A failed split keeps the full body as ``text`` with no title —
    never invents a header.
    """
    body = re.sub(r"\s+", " ", body).strip()
    if not body:
        return None, ""
    # Body must start with a capital (or opening quote). Allowing a lowercase
    # word would eat trailing title forms such as «…, которий» before «У…».
    match = re.match(
        r"^(.{2,120}?)\s+([А-ЯІЇЄҐ«].+)$",
        body,
        flags=re.DOTALL,
    )
    if not match:
        return None, body
    title = match.group(1).strip(" ,;:—-")
    rest = match.group(2).strip()
    if not title or not rest:
        return None, body
    # Titles are form-lists / short topic lines, never multi-sentence prose.
    if "." in title or "!" in title or "?" in title:
        return None, body
    if len(title) > 100 or len(title.split()) > 14:
        return None, body
    # Prefer titles that look like alternative-form lists or multiword topics.
    if not (
        "," in title
        or " і " in title
        or " й " in title
        or " чи " in title
        or "—" in title
        or " " in title
        or "(" in title
    ):
        return None, body
    return title, rest


def _usage_note_item_from_row(row: dict[str, Any], lemma: str, *, corrective: bool = False) -> dict[str, Any] | None:
    """Build one usage-note item from a davydov-family slovnyk cache row.

    Family slugs: davydov, linguistic_norm, khreshchatyk (P0 essays); the P1
    corrective slugs voloschak / foreign_shtepa pass through with
    ``corrective=True`` (gated upstream on corrective content) — telegraphic
    wrong→right notes get the small corrective body floor and no essay title
    split. The row's ``dictionary_label`` / slug picks the academic source;
    this helper does not invent essay text.
    """
    raw = _SOURCE_TAIL_RE.sub("", str(row.get("text") or "")).strip()
    if not raw:
        return None
    body = _strip_leading_headword_once(raw, lemma, str(row.get("word") or ""))
    min_chars = _CORRECTIVE_NOTE_MIN_BODY_CHARS if corrective else _USAGE_NOTE_MIN_BODY_CHARS
    if len(body) < min_chars:
        return None
    if corrective:
        # Correction entries have no topic header to split off; forcing the
        # essay title split here would invent structure they do not carry.
        title, essay = None, body
    else:
        title, essay = _split_usage_note_title(body)
        if len(essay) < _USAGE_NOTE_MIN_BODY_CHARS:
            # Title split left a stub — keep the unsplit body.
            title, essay = None, body
    slug = str(row.get("dictionary_slug") or "davydov")
    source = str(row.get("dictionary_label") or SLUG_ACADEMIC_LABELS.get(slug) or DAVYDOV_LABEL)
    item: dict[str, Any] = {
        "text": essay,
        "source": source,
    }
    if title:
        item["title"] = title
    mirror_url = str(row.get("source_url") or "")
    attach_official_url(
        item,
        mirror_url=mirror_url,
        slug=slug,
        word=str(row.get("word") or lemma),
    )
    return item


def _usage_notes_slovnyk(lemma: str, cache: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Usage / style-norm essays from the davydov family (#6463, #6460).

    Full Антоненко-Давидович «Як ми говоримо» text, plus «Літературне
    слововживання» and «Уроки державної мови» (Хрещатик) when a cache row
    exists, become learner section items (not warning-only). The P1 corrective
    dicts («Неправильно-правильно», Штепа чужослів) contribute their full note
    only when the row is corrective (hub design §6); non-corrective rows are
    not admitted. Corrective alternative chips remain on the separate
    ``_warning_slovnyk`` path — chips only, never a second full-text dump of
    the same essay.
    """
    cache = cache if cache is not None else _slovnyk_cache(lemma)
    items: list[dict[str, Any]] = []
    mirror_urls_raw: list[str] = []
    sources: list[str] = []
    for slug in (*_SLOVNYK_USAGE_NOTE_SLUGS, *_SLOVNYK_USAGE_NOTE_CORRECTIVE_SLUGS):
        corrective = slug in _SLOVNYK_USAGE_NOTE_CORRECTIVE_SLUGS
        row = _cache_lookup(cache, slug)
        if not row:
            continue
        if corrective and not _warning_alternatives_from_row(row, lemma):
            # voloschak / foreign_shtepa: full note only when the row is
            # corrective (carries a native replacement). A row without one is
            # not a style-norm essay and must not inflate the section.
            continue
        item = _usage_note_item_from_row(row, lemma, corrective=corrective)
        if not item:
            continue
        items.append(item)
        mirror = str(row.get("source_url") or "")
        if mirror:
            mirror_urls_raw.append(mirror)
        source = str(item.get("source") or "")
        if source and source not in sources:
            sources.append(source)
    if not items:
        return None
    official_urls, mirror_urls = remap_url_list(mirror_urls_raw)
    block: dict[str, Any] = {
        "items": items,
        "source": join_academic_source_labels(sources) if sources else DAVYDOV_LABEL,
    }
    if official_urls:
        block["source_urls"] = official_urls
    if mirror_urls:
        block["mirror_source_urls"] = mirror_urls
    return block


def _form_note_item_from_row(row: dict[str, Any], slug: str) -> dict[str, Any] | None:
    """Build one compact form/pronunciation item from a slovnyk cache row (#6465).

    The parsed article text always repeats the page's bare ``<h1>`` headword
    before the actual (stressed / transcribed) entry line, e.g. "книга кни́га
    іменник жіночого роду" — strip that leading duplicate once, same as the
    usage-note essay path, so the item keeps only the attested form itself.
    Holoskevych entries follow the headword directly with a comma (e.g. "Що,
    чого́, …") rather than the ":"/"–" the shared stripper already eats, so a
    leading comma is trimmed too, scoped to this extractor only.
    """
    raw = _SOURCE_TAIL_RE.sub("", str(row.get("text") or "")).strip()
    text = _strip_leading_headword_once(raw, str(row.get("word") or ""), str(row.get("word") or ""))
    text = text.lstrip(", ").strip()
    if len(text) < _FORM_NOTE_MIN_BODY_CHARS:
        return None
    source = str(row.get("dictionary_label") or SLUG_ACADEMIC_LABELS.get(slug) or slug)
    item: dict[str, Any] = {
        "dictionary": slug,
        "text": text,
        "source": source,
    }
    mirror_url = str(row.get("source_url") or "")
    attach_official_url(item, mirror_url=mirror_url, slug=slug, word=str(row.get("word") or ""))
    return item


def _form_notes_slovnyk(lemma: str, cache: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Compact orthography/Holoskevych/orthoepy form strip (#6465).

    Complements VESUM morphology, never replaces it: the orthographic-norm
    spelling, the 1929 Holoskevych heritage spelling, and the orthoepic
    (pronunciation) transcription, one short item per dictionary that has a
    cached row for this lemma.
    """
    cache = cache if cache is not None else _slovnyk_cache(lemma)
    items: list[dict[str, Any]] = []
    mirror_urls_raw: list[str] = []
    sources: list[str] = []
    for slug in _SLOVNYK_FORM_NOTE_SLUGS:
        row = _cache_lookup(cache, slug)
        if not row:
            continue
        item = _form_note_item_from_row(row, slug)
        if not item:
            continue
        items.append(item)
        mirror = str(row.get("source_url") or "")
        if mirror:
            mirror_urls_raw.append(mirror)
        source = str(item.get("source") or "")
        if source and source not in sources:
            sources.append(source)
    if not items:
        return None
    official_urls, mirror_urls = remap_url_list(mirror_urls_raw)
    block: dict[str, Any] = {
        "items": items,
        "source": join_academic_source_labels(sources),
    }
    if official_urls:
        block["source_urls"] = official_urls
    if mirror_urls:
        block["mirror_source_urls"] = mirror_urls
    return block


_PHRASEOLOGY_MARKUP_REPLACEMENTS = (
    ("[']", ""),
    ("[/']", ""),
    ("≤", ""),
    ("≥", ""),
    ("{{</fras>}}", ""),
    ("{{", ""),
    ("}}", ""),
)


def _clean_phraseology_text(text: str) -> str:
    cleaned = clean_html_entities(str(text or ""))
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    for old, new in _PHRASEOLOGY_MARKUP_REPLACEMENTS:
        cleaned = cleaned.replace(old, new)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _leading_phraseology_phrase(definition: str, headword: str) -> str:
    cleaned_definition = _clean_phraseology_text(definition)
    protected = _protect_idiom_abbreviation_periods(cleaned_definition)
    match = re.match(r"(.{3,220}?\.)\s+", protected)
    if match:
        return _restore_idiom_abbreviation_periods(match.group(1)).strip(" .")
    return _clean_phraseology_text(headword).strip(" .")


def _phrase_contains_lemma(phrase: str, lemma: str) -> bool:
    clean_phrase = _lookup_key(_clean_phraseology_text(phrase))
    variants = [_lookup_key(variant) for variant in _split_lemma_variants(_base_lemma(lemma))]
    variants = [variant for variant in variants if variant]
    if any(_contains_whole_token(clean_phrase, variant) for variant in variants):
        return True
    if _has_whitespace(clean_phrase):
        tokens = re.findall(rf"[{_CYRILLIC_WORD_CHARS}]+", clean_phrase)
        expected = set(variants)
        for token in tokens:
            if any(analysis_lemma in expected for analysis_lemma, _pos in _vesum_word_analyses(token)):
                return True
    return False


def _phraseology_definition_body(definition: str, phrase: str) -> str:
    body = _clean_phraseology_text(definition)
    if phrase:
        pattern = re.compile(rf"^\s*{re.escape(_clean_phraseology_text(phrase))}\.?\s*", flags=re.IGNORECASE)
        body = pattern.sub("", body, count=1).strip()
    body = re.sub(r"^\d+\.\s*", "", body)
    if not body:
        return ""
    # Prefer complete idiom gloss + examples; only soft-cap pathological outliers (#6437).
    return _truncate_text(body, 4000) if len(body) > 4000 else body


_FRAZEOLOHICHNYI_FTS_AVAILABLE: dict[str, bool] = {}
_FRAZEOLOHICHNYI_FTS_WARN_LOGGED = False


def _db_cache_key(conn: SQLiteConnection) -> str | None:
    """Stable per-database cache key: the main DB file path, or ``None`` for
    in-memory/temporary (pathless) databases — those are never cached.

    Index-availability verdicts are properties of the DATABASE, not the
    process — a process-global cache would let DB A's verdict leak onto
    DB B (codex review of #4514, finding 2). Pathless DBs get no key at
    all: an ``id(conn)``-based sentinel is reused by the allocator after
    the connection closes, leaking a stale verdict onto an unrelated new
    connection (codex re-review, reproduced).
    """
    try:
        for _seq, name, path in conn.execute("PRAGMA database_list"):
            if name == "main":
                return path or None
    except sqlite3.Error:
        pass
    return None


def _cache_verdict(cache: dict[str, bool], key: str | None, verdict: bool) -> bool:
    """Record an availability verdict for file-backed DBs; pathless DBs
    (key=None) are never cached."""
    if key is not None:
        cache[key] = verdict
    return verdict


def _is_connection_readonly(conn: SQLiteConnection) -> bool:
    try:
        val = conn.execute("PRAGMA user_version;").fetchone()[0]
        conn.execute(f"PRAGMA user_version = {val};")
        return False
    except sqlite3.Error:
        return True


def _ensure_frazeolohichnyi_fts(conn: SQLiteConnection) -> bool:
    global _FRAZEOLOHICHNYI_FTS_WARN_LOGGED
    key = _db_cache_key(conn)
    cached = _FRAZEOLOHICHNYI_FTS_AVAILABLE.get(key)
    if cached is not None:
        return cached

    # 1. Verify SQLite runtime supports trigram (3.34+)
    if sqlite3.sqlite_version_info < (3, 34, 0):
        return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, False)

    # Check if frazeolohichnyi table exists
    try:
        cur = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='frazeolohichnyi'")
        if not cur.fetchone():
            return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, False)
    except sqlite3.Error:
        return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, False)

    # Check if index table exists
    try:
        cur = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='frazeolohichnyi_fts'")
        exists = cur.fetchone() is not None
    except sqlite3.Error:
        return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, False)

    if exists:
        try:
            row = conn.execute("SELECT COUNT(*) FROM frazeolohichnyi_fts_docsize").fetchone()
            if row and row[0] == 0:
                if _is_connection_readonly(conn):
                    if not _FRAZEOLOHICHNYI_FTS_WARN_LOGGED:
                        print(
                            "Warning: frazeolohichnyi_fts table is missing and connection is read-only. Falling back to LIKE.",
                            file=sys.stderr,
                        )
                        _FRAZEOLOHICHNYI_FTS_WARN_LOGGED = True
                    return False

                conn.execute(
                    "INSERT INTO frazeolohichnyi_fts(rowid, word, definition) "
                    "SELECT id, word, definition FROM frazeolohichnyi"
                )
            return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, True)
        except sqlite3.Error as e:
            if not _FRAZEOLOHICHNYI_FTS_WARN_LOGGED:
                print(
                    f"Warning: Failed to verify/populate frazeolohichnyi_fts ({e}). Falling back to LIKE.",
                    file=sys.stderr,
                )
                _FRAZEOLOHICHNYI_FTS_WARN_LOGGED = True
            return False

    if _is_connection_readonly(conn):
        if not _FRAZEOLOHICHNYI_FTS_WARN_LOGGED:
            print(
                "Warning: frazeolohichnyi_fts table is missing and connection is read-only. Falling back to LIKE.",
                file=sys.stderr,
            )
            _FRAZEOLOHICHNYI_FTS_WARN_LOGGED = True
        return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, False)

    try:
        conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS frazeolohichnyi_fts USING fts5("
            "word, definition, content='frazeolohichnyi', content_rowid='id', tokenize='trigram'"
            ")"
        )
        conn.execute(
            "INSERT INTO frazeolohichnyi_fts(rowid, word, definition) SELECT id, word, definition FROM frazeolohichnyi"
        )
        return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, True)
    except sqlite3.Error as e:
        if not _FRAZEOLOHICHNYI_FTS_WARN_LOGGED:
            print(
                f"Warning: Failed to create/populate frazeolohichnyi_fts ({e}). Falling back to LIKE.", file=sys.stderr
            )
            _FRAZEOLOHICHNYI_FTS_WARN_LOGGED = True
        return _cache_verdict(_FRAZEOLOHICHNYI_FTS_AVAILABLE, key, False)


def _idioms_frazeolohichnyi(conn: SQLiteConnection, lemma: str, *, limit: int = 3) -> dict[str, Any] | None:
    """Phraseology rows from local DB, matched on the idiom phrase not loose definition mentions."""
    variants = [_lookup_key(variant) for variant in _split_lemma_variants(_base_lemma(lemma))]
    variants = [variant for variant in variants if variant]
    if not variants:
        return None

    rows: list[tuple[str, str, str]] = []
    seen_ids: set[int] = set()
    try:
        for variant in variants:
            use_fts = len(variant) >= 3 and _ensure_frazeolohichnyi_fts(conn)
            cursor = None
            if use_fts:
                try:
                    # The FTS subquery only NARROWS the scanned rows; the
                    # original lower()+LIKE predicate stays in SQL so the
                    # emitted row set — including the LIMIT-80 cutoff — is
                    # identical to the fallback by construction (trigram
                    # folds Cyrillic case, SQLite lower() does not; codex
                    # review of #4514, finding 1).
                    query_val = '"' + variant.replace('"', '""') + '"'
                    cursor = conn.execute(
                        "SELECT id, word, definition, source FROM frazeolohichnyi "
                        "WHERE id IN ("
                        "  SELECT rowid FROM frazeolohichnyi_fts WHERE frazeolohichnyi_fts MATCH ?"
                        ") AND (lower(word) LIKE ? OR lower(definition) LIKE ?) "
                        "ORDER BY id LIMIT 80",
                        (query_val, f"%{variant}%", f"%{variant}%"),
                    )
                except sqlite3.Error:
                    cursor = None

            if cursor is None:
                cursor = conn.execute(
                    "SELECT id, word, definition, source FROM frazeolohichnyi "
                    "WHERE lower(word) LIKE ? OR lower(definition) LIKE ? LIMIT 80",
                    (f"%{variant}%", f"%{variant}%"),
                )

            for row in cursor:
                row_id = int(row[0])
                if row_id in seen_ids:
                    continue
                seen_ids.add(row_id)
                rows.append((str(row[1] or ""), str(row[2] or ""), str(row[3] or "")))
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return None
        raise

    items: list[dict[str, str]] = []
    seen_phrases: set[str] = set()
    for headword, definition, source in rows:
        phrase = _leading_phraseology_phrase(definition, headword)
        if not phrase or not _phrase_contains_lemma(phrase, lemma):
            continue
        phrase = _truncate_text(phrase, 160)
        key = _lookup_key(phrase)
        if key in seen_phrases:
            continue
        seen_phrases.add(key)
        items.append(
            {
                "text": phrase,
                "phrase": phrase,
                "definition": _phraseology_definition_body(definition, phrase),
                "source": source or "Фразеологічний словник української мови",
                "source_url": "",
            }
        )
        if len(items) >= limit:
            break

    if not items:
        return None
    return {
        "items": items,
        "source": "Фразеологічний словник української мови",
        "source_urls": [],
    }


def _merge_idiom_sections(*sections: dict[str, Any] | None) -> dict[str, Any] | None:
    items: list[dict[str, str]] = []
    sources: list[str] = []
    urls: list[str] = []
    seen: set[str] = set()
    for section in sections:
        if not section:
            continue
        for item in section.get("items", []):
            if not isinstance(item, dict):
                continue
            phrase = str(item.get("phrase") or item.get("text") or "").strip()
            key = _lookup_key(phrase)
            if not phrase or key in seen:
                continue
            seen.add(key)
            items.append(item)
        if section.get("source"):
            sources.append(str(section["source"]))
        urls.extend(str(url) for url in section.get("source_urls", []) if url)
    if not items:
        return None
    return {
        "items": items[:4],
        "source": " + ".join(dict.fromkeys(sources)),
        "source_urls": list(dict.fromkeys(urls)),
    }


def _idioms_ulif(conn: SQLiteConnection, lemma: str) -> dict[str, Any] | None:
    """Extract authoritative phraseology/idioms with citations from ULIF DictUA."""
    if not _ulif_has_tables(conn):
        return None
    normalized = _lookup_key(strip_acute_stress(lemma))
    try:
        entry = conn.execute(
            "SELECT id FROM ulif_dictua_entries WHERE normalized_query = ? AND status = 'ok'",
            (normalized,),
        ).fetchone()
        if not entry:
            return None

        rows = conn.execute(
            "SELECT source_order, payload_json FROM ulif_dictua_sections WHERE entry_id = ? AND kind = 'phraseology' ORDER BY source_order",
            (entry[0],),
        ).fetchall()
    except sqlite3.OperationalError:
        return None

    if not rows:
        return None

    items: list[dict[str, Any]] = []
    seen_phrases: set[str] = set()

    for _source_order, payload_json in rows:
        try:
            data = json.loads(payload_json)
        except Exception:
            continue
        terms = data.get("terms") or []
        text = str(data.get("text") or "").strip()
        if not terms or not text:
            continue

        head_term = terms[0].get("text") if isinstance(terms[0], dict) else str(terms[0])
        phrase = re.split(r"\(", head_term, maxsplit=1)[0].strip()
        phrase = re.sub(r"\s+", " ", phrase)
        phrase = re.sub(r"\u0301+", "\u0301", phrase)

        norm_p = _strip_stress(phrase).casefold()
        if not norm_p or norm_p in seen_phrases:
            continue
        seen_phrases.add(norm_p)

        definition = text
        if len(definition) > 4000:
            definition = _truncate_text(definition, 4000)

        items.append(
            {
                "text": phrase,
                "phrase": phrase,
                "definition": definition,
                "source": ULIF_DICTUA_LABEL,
                "source_url": ULIF_DICTUA_URL,
            }
        )

    if not items:
        return None

    return {
        "items": items,
        "source": ULIF_DICTUA_LABEL,
        "source_urls": [ULIF_DICTUA_URL],
    }


def _idioms(
    conn: SQLiteConnection,
    lemma: str,
    cache: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    return _merge_idiom_sections(
        _idioms_ulif(conn, lemma),
        _idioms_slovnyk(lemma, cache),
        _idioms_frazeolohichnyi(conn, lemma),
    )


def _warning_alternatives_from_row(row: dict[str, Any], lemma: str) -> list[str]:
    text = _SOURCE_TAIL_RE.sub(
        "", _entry_text_without_headword(str(row.get("text") or ""), lemma, str(row.get("word") or ""))
    )
    if not text:
        return []
    slug = str(row.get("dictionary_slug") or "")
    if slug in {"davydov", "voloschak"}:
        if slug == "davydov" and not re.search(
            r"неправильно|російськ|кальк|відповідником|не було|не слід|не треба|краще",
            text,
            flags=re.IGNORECASE,
        ):
            return []
        match = re.search(r"[—-]\s*([^.;:]+)", text)
        if match:
            text = match.group(1)
        else:
            match = re.search(r"\b(?:є|буде|кажемо|вживайте)\s+([^.;:]+)", text, flags=re.IGNORECASE)
            if match:
                text = match.group(1)
    else:
        text = re.split(r"[.;]", text, maxsplit=1)[0]
    text = re.split(
        r"\s+(?:Коли|Особовий|Російськ\w*|Українськ\w*|Слово|Такого|Відповідником)\b",
        text,
        maxsplit=1,
    )[0]

    out: list[str] = []
    seen: set[str] = set()
    for chunk in re.split(r"[,;/]|\s+або\s+|\s+чи\s+", text, flags=re.IGNORECASE):
        term = _strip_stress(chunk).strip(' \t\r\n.,;:!?()[]{}«»"“”').casefold()
        term = re.sub(r"\s+", " ", term)
        if not term or term in _WARNING_ALT_STOP_WORDS:
            continue
        if term.startswith("див ") or _LATIN_RE.search(term) or not _UKRAINIAN_TEXT_RE.fullmatch(term):
            continue
        if len(term.split()) > 3:
            continue
        if term == _slovnyk_lookup_word(lemma).casefold():
            continue
        if term not in seen:
            seen.add(term)
            out.append(term)
    return out[:6]


def _warning_slovnyk(lemma: str, cache: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """Wrong/foreign → Ukrainian correction from slovnyk.me warning dictionaries."""
    cache = cache if cache is not None else _slovnyk_cache(lemma)
    alternatives: list[str] = []
    seen: set[str] = set()
    evidence: list[dict[str, str]] = []
    for slug in _SLOVNYK_WARNING_SLUGS:
        row = _cache_lookup(cache, slug)
        if not row:
            continue
        row_alternatives = _warning_alternatives_from_row(row, lemma)
        if not row_alternatives:
            continue
        for alternative in row_alternatives:
            if alternative not in seen:
                seen.add(alternative)
                alternatives.append(alternative)
        evidence.append(
            {
                "source": str(row.get("dictionary_label") or _SLOVNYK_DICT_LABELS[slug]),
                "url": str(row.get("source_url") or ""),
                "detail": _truncate_text(str(row.get("text") or ""), 280),
            }
        )
    if not alternatives:
        return None
    return {
        "alternatives": alternatives,
        "source": CORRECTION_DICTIONARIES_LABEL,
        "evidence": evidence,
    }


def _clear_unsourced_warning(status: dict[str, Any]) -> dict[str, Any]:
    if not (status.get("is_russianism") or str(status.get("classification") or "") in _WARNING_CLASSIFICATIONS):
        return status
    clean_status = dict(status)
    clean_status["classification"] = "unknown"
    clean_status["is_russianism"] = False
    clean_status["calque_warning"] = None
    clean_status["attestations"] = [
        attestation
        for attestation in clean_status.get("attestations", [])
        if not (
            isinstance(attestation, dict)
            and attestation.get("source") in {"standard_alternative", "lt_replacements", "heritage_spec"}
        )
    ]
    return clean_status


def _merge_slovnyk_warning(status: dict[str, Any], warning: dict[str, Any] | None) -> dict[str, Any]:
    if not warning:
        return _clear_unsourced_warning(status)
    status = dict(status)
    attestations = list(status.get("attestations") or [])
    existing_alternatives = {
        str(attestation.get("ref"))
        for attestation in attestations
        if isinstance(attestation, dict) and attestation.get("source") == "standard_alternative"
    }
    for alternative in warning.get("alternatives", []):
        if alternative in existing_alternatives:
            continue
        attestations.append(
            {
                "source": "standard_alternative",
                "ref": alternative,
                "detail": "slovnyk.me correction dictionary alternative",
            }
        )
    for row in warning.get("evidence", []):
        if not isinstance(row, dict):
            continue
        attestations.append(
            {
                "source": "slovnyk_me_correction",
                "ref": row.get("url") or row.get("source") or "slovnyk.me",
                "detail": row.get("detail") or row.get("source") or "",
            }
        )
    alternatives = list(dict.fromkeys(str(item) for item in warning.get("alternatives", []) if item))
    classification = status.get("classification")
    if classification not in _WARNING_CLASSIFICATIONS:
        classification = "russianism"
    status.update(
        {
            "classification": classification,
            "attestations": attestations,
            "is_russianism": True,
            "calque_warning": {"standard_alternatives": alternatives},
        }
    )
    return status


_HERITAGE_PAIRS_DATA_CACHE = None


def _get_heritage_pairs_data() -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]], dict[str, str]]:
    """Return (pairs_by_calque, pairs_by_native, rationale_uk_map) from heritage_pairs.yaml."""
    global _HERITAGE_PAIRS_DATA_CACHE
    if _HERITAGE_PAIRS_DATA_CACHE is not None:
        return _HERITAGE_PAIRS_DATA_CACHE

    import yaml

    path = ROOT / "registry" / "lexicon" / "heritage_pairs.yaml"
    by_calque: dict[str, dict[str, Any]] = {}
    by_native: dict[str, list[dict[str, Any]]] = {}
    rationale_uk: dict[str, str] = {}

    if path.exists():
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            pairs = data.get("pairs", [])
            for p in pairs:
                label = p.get("calqueLabel")
                if not label:
                    continue
                rat_uk = p.get("rationaleUk")
                if rat_uk:
                    rationale_uk[label] = rat_uk

                surfaces = p.get("calqueSurfaces") or []
                corrections = list(p.get("corrections") or [])
                native_lemma = p.get("nativeLemma") or p.get("nativeSlug")

                pair_entry = {
                    "calque": label,
                    "kind": p.get("kind", "lexical"),
                    "corrections": corrections,
                    "note": str(p.get("rationale", "")),
                    "noteUk": str(rat_uk or ""),
                    "calque_sense": str(p.get("calqueSense", "")) if p.get("calqueSense") else None,
                    "authentic_sense": str(p.get("authenticSense", "")) if p.get("authenticSense") else None,
                    "source": list(p.get("citations") or []),
                    "evidence": list(p.get("citations") or []),
                    "judgments": reviewed_judgments(p),
                    "heritage_guard": "data/lexicon/heritage_pairs.yaml",
                }

                keys = [label] + [s for s in surfaces if s]
                for k in keys:
                    if k in by_calque:
                        existing = by_calque[k]
                        if existing.get("kind") == "sense_restricted" and pair_entry.get("kind") != "sense_restricted":
                            for corr in pair_entry.get("corrections") or []:
                                if corr not in existing["corrections"]:
                                    existing["corrections"].append(corr)
                            continue
                        if pair_entry.get("kind") == "sense_restricted" and existing.get("kind") != "sense_restricted":
                            for corr in existing.get("corrections") or []:
                                if corr not in pair_entry["corrections"]:
                                    pair_entry["corrections"].append(corr)
                            by_calque[k] = pair_entry
                            continue
                    by_calque[k] = pair_entry

                # For reverse lookup:
                targets = corrections + ([native_lemma] if native_lemma else [])
                for t in targets:
                    if t not in by_native:
                        by_native[t] = []
                    by_native[t].append(pair_entry)
        except Exception as e:
            print(f"WARN: Failed to load heritage_pairs.yaml in enrich_manifest: {e}", file=sys.stderr)

    _HERITAGE_PAIRS_DATA_CACHE = (by_calque, by_native, rationale_uk)
    return _HERITAGE_PAIRS_DATA_CACHE


def _curated_calque(lemma: str, base: str) -> dict[str, Any] | None:
    """Curated §6 calque card from exact dataset lookups only."""
    by_calque, _, rationale_uk_map = _get_heritage_pairs_data()
    for key in (lemma, base):
        if key in CURATED_CALQUES:
            row = CURATED_CALQUES[key]
            pair = by_calque.get(key) or {}
            res = {
                "kind": str(row.get("kind", "participle")),
                "corrections": list(row["corrections"]),
                "note": str(row["note"]),
                "source": list(row["source"]),
                "evidence": list(row.get("evidence", [])),
                "heritage_guard": str(row.get("heritage_guard", "")),
            }
            # #9603: the heritage pair's reviewed judgments may bind the claim.
            if pair.get("judgments"):
                res["judgments"] = list(pair["judgments"])
            rat_uk = rationale_uk_map.get(key)
            if rat_uk:
                res["noteUk"] = rat_uk
            return res

    for key in (lemma, base):
        if key in SENSE_RESTRICTED_CALQUES:
            row = SENSE_RESTRICTED_CALQUES[key]
            res = {
                "kind": "sense_restricted",
                "corrections": list(row["corrections"]),
                "calque_sense": str(row["calque_sense"]),
                "authentic_sense": str(row["authentic_sense"]),
                "note": str(row["note"]),
                "source": list(row["source"]),
                "evidence": list(row.get("evidence", [])),
                "heritage_guard": str(row.get("heritage_guard", "")),
            }
            rat_uk = rationale_uk_map.get(key)
            if rat_uk:
                res["noteUk"] = rat_uk
            return res

    if lemma in PHRASAL_CALQUES:
        row = PHRASAL_CALQUES[lemma]
        res = {
            "kind": "phrasal",
            "corrections": list(row["corrections"]),
            "note": str(row["note"]),
            "source": list(row["source"]),
            "evidence": list(row.get("evidence", [])),
            "heritage_guard": str(row.get("heritage_guard", "")),
        }
        rat_uk = rationale_uk_map.get(lemma)
        if rat_uk:
            res["noteUk"] = rat_uk
        return res

    for key in (lemma, base):
        if key in by_calque:
            row = by_calque[key]
            res = {
                "kind": str(row.get("kind", "lexical")),
                "corrections": list(row["corrections"]),
                "note": str(row["note"]),
                "source": list(row["source"]),
                "evidence": list(row.get("evidence", [])),
                "heritage_guard": str(row.get("heritage_guard", "")),
            }
            if row.get("noteUk"):
                res["noteUk"] = row["noteUk"]
            if row.get("judgments"):
                res["judgments"] = list(row["judgments"])
            if row.get("calque_sense"):
                res["calque_sense"] = row["calque_sense"]
            if row.get("authentic_sense"):
                res["authentic_sense"] = row["authentic_sense"]
            return res

    return None


def _reverse_calques(lemma: str, base: str) -> list[dict[str, Any]] | None:
    """Find calques where this lemma is the recommended correction."""
    results: list[dict[str, Any]] = []
    seen_calques: set[str] = set()
    _, by_native, rationale_uk_map = _get_heritage_pairs_data()

    for key in (lemma, base):
        if key in by_native:
            for pair in by_native[key]:
                calque = pair["calque"]
                if calque not in seen_calques:
                    seen_calques.add(calque)
                    res = {
                        "calque": calque,
                        "kind": str(pair.get("kind", "lexical")),
                        "note": str(pair.get("note", "")),
                        "source": list(pair.get("source", [])),
                    }
                    if pair.get("calque_sense"):
                        res["calque_sense"] = pair["calque_sense"]
                    if pair.get("noteUk"):
                        res["noteUk"] = pair["noteUk"]
                    results.append(res)

    for calque_dict in (CURATED_CALQUES, SENSE_RESTRICTED_CALQUES, PHRASAL_CALQUES):
        for calque, row in calque_dict.items():
            if calque in seen_calques:
                continue
            corrections = row.get("corrections", [])
            if lemma in corrections or base in corrections:
                seen_calques.add(calque)
                kind = row.get("kind", "participle")
                if calque_dict is SENSE_RESTRICTED_CALQUES:
                    kind = "sense_restricted"
                elif calque_dict is PHRASAL_CALQUES:
                    kind = "phrasal"

                result = {
                    "calque": calque,
                    "kind": str(kind),
                    "note": str(row.get("note", "")),
                    "source": list(row.get("source", [])),
                }
                if "calque_sense" in row:
                    result["calque_sense"] = str(row["calque_sense"])

                rat_uk = rationale_uk_map.get(calque)
                if rat_uk:
                    result["noteUk"] = rat_uk

                results.append(result)

    return results if results else None


def _entry_scoped_heritage_status(status: dict[str, Any]) -> dict[str, Any]:
    clean_status = dict(status)
    clean_status.pop("sovietization_risk", None)
    return clean_status


def _vesum_attested_from_morphology(morphology: dict[str, Any] | None) -> bool:
    if not isinstance(morphology, dict):
        return False
    return str(morphology.get("source") or "").upper() == "VESUM" and int(morphology.get("form_count") or 0) > 0


def _max_definition_sovietization_risk(cards: list[dict[str, Any]]) -> int:
    risks = [int(card.get("sovietization_risk") or 0) for card in cards if isinstance(card, dict)]
    return max(risks, default=0)


def _finalize_heritage_status(
    status: dict[str, Any],
    *,
    morphology: dict[str, Any] | None,
    definition_cards: list[dict[str, Any]],
    headword: str | None = None,
) -> dict[str, Any]:
    finalized = dict(status)
    vesum_attested = bool(finalized.get("vesum_attested")) or _vesum_attested_from_morphology(morphology)
    max_sovietization_risk = _max_definition_sovietization_risk(definition_cards)
    finalized["vesum_attested"] = vesum_attested
    finalized["warning_severity"] = compute_warning_severity(
        finalized,
        vesum_attested=vesum_attested,
        max_sovietization_risk=max_sovietization_risk,
        headword=headword,
    )
    return finalized


def _is_slovnyk_warning_candidate(entry: dict[str, Any], status: dict[str, Any]) -> bool:
    return bool(
        entry.get("primary_source") == "surzhyk_to_avoid"
        or status.get("is_russianism")
        or str(status.get("classification") or "") in _WARNING_CLASSIFICATIONS
    )


def _paradigm_row_kind(row: dict[str, Any]) -> str | None:
    """``modern`` or ``marked`` for a VESUM row a word card shows; ``None`` when dropped.

    The Russian-pattern ``-ться`` infinitive is never a card form.
    """
    form = row.get("word_form") or ""
    raw_tag = row.get("tags") or ""
    if not form or ("inf" in raw_tag.split(":") and form.endswith("ться")):
        return None
    return "marked" if _style_markers_in_tag(raw_tag) else "modern"


def _morphology(
    lemma: str,
    *,
    parent_hints: Sequence[object] = (),
    available_lemmas: set[str] | None = None,
) -> dict | None:
    """Full VESUM paradigm for a single-token lemma, decoded and de-duplicated.

    Style/register-marked forms (нестягнені, застарілі, розмовні … — any tag token
    in ``_STYLE_MARKER_LABELS``) are partitioned into ``marked_forms`` so they never
    render inline with the modern paradigm (#4891). The main ``forms``, ``form_count``
    and ``paradigm`` describe the modern (unmarked) paradigm only; ``marked_forms``
    carries ``{form, label, marker, marker_label, stress?}`` rows with the Ukrainian
    style label, and ``marked_form_count`` its post-cap length. Both keys are omitted
    when the lemma has no marked forms, so unmarked lemmas are unaffected.
    """
    if " " in lemma.strip():
        return None  # phrases have no single-lemma paradigm
    try:
        forms = verify_lemma(lemma)
    except Exception:
        return None
    if not forms:
        return None
    pos_raw = forms[0].get("pos") or ""
    seen: set[tuple[str, str]] = set()
    seen_marked: set[tuple[str, str, str]] = set()
    decoded: list[dict[str, str]] = []
    marked: list[dict[str, str]] = []
    # Every modern reading of a spelling votes on its display stress, including
    # one the forms list drops as a same-label duplicate (an aspect pair such as
    # ви́сипатися / висипа́тися, or a VESUM homonym).
    readings_by_form: dict[str, list[dict[str, Any] | None]] = {}
    for row in forms:
        kind = _paradigm_row_kind(row)
        if kind is None:
            continue
        form = row["word_form"]
        raw_tag = row.get("tags") or ""
        label = _decode_tag(raw_tag)
        if kind == "marked":
            marker = _style_markers_in_tag(raw_tag)[0]
            marked_key = (form, label, marker)
            if marked_key in seen_marked:
                continue
            seen_marked.add(marked_key)
            marked_row = {
                "form": form,
                "label": label,
                "tags": raw_tag,
                "marker": marker,
                "marker_label": _STYLE_MARKER_LABELS.get(marker, _GENERIC_STYLE_MARKER_LABEL),
            }
            stress = resolve_paradigm_stress(lemma, form, raw_tag, row.get("pos") or pos_raw)
            if stress:
                marked_row["stress"] = stress["form"]
                marked_row["stress_source"] = stress["source"]
            marked.append(marked_row)
            continue
        stress = resolve_paradigm_stress(lemma, form, raw_tag, row.get("pos") or pos_raw)
        readings_by_form.setdefault(form, []).append(stress)
        key = (form, label)
        if key in seen:
            continue
        seen.add(key)
        decoded_row = {"form": form, "label": label, "tags": raw_tag}
        if stress:
            decoded_row["stress"] = stress["form"]
            decoded_row["stress_source"] = stress["source"]
        decoded.append(decoded_row)
    if not decoded and not marked:
        return None
    forms_out = decoded[:_MORPHOLOGY_FORM_CAP]
    morphology = {
        "pos": _POS_LABELS.get(pos_raw, pos_raw),
        "form_count": len(forms_out),
        "forms": forms_out,
        "source": "VESUM",
    }
    paradigm = _build_participle_paradigm(
        forms,
        parent_hints=parent_hints,
        available_lemmas=available_lemmas,
    ) or _build_paradigm(pos_raw, decoded)
    if paradigm:
        morphology["paradigm"] = paradigm
    # A display map has no slot key and covers the whole paradigm, not just the
    # capped rows: publish only agreement across ALL modern readings of that
    # spelling. A missing reading in one slot cannot borrow another's stress.
    stressed_forms: dict[str, str] = {}
    stress_sources: set[str] = set()
    for form, readings in readings_by_form.items():
        choices = {reading["form"] if reading else "" for reading in readings}
        if len(choices) == 1 and "" not in choices:
            stressed_forms[form] = choices.pop()
            stress_sources.update(part for reading in readings if reading for part in reading["source"].split("+"))
    if paradigm:
        for form in _collect_string_values(paradigm):
            variants = form.split(" / ")
            if len(variants) > 1 and all(variant in stressed_forms for variant in variants):
                stressed_forms[form] = " / ".join(stressed_forms[variant] for variant in variants)
    if stressed_forms:
        morphology["stress"] = {"source": "+".join(sorted(stress_sources)), "forms": stressed_forms}
    if marked:
        marked_out = marked[:_MORPHOLOGY_FORM_CAP]
        morphology["marked_forms"] = marked_out
        morphology["marked_form_count"] = len(marked_out)
    return morphology


# Foreign-script (kana / CJK / hangul) detector. Вікісловник occasionally leaks a
# "запис кирилицею <foreign word>" transliteration note that is pure noise for a
# Ukrainian learner-facing meaning — drop any definition that contains such glyphs.
_NON_UKRAINIAN_SCRIPT_RE = re.compile(r"[぀-ヿ㐀-鿿가-힯]")


def _clean_wiki_def(raw: str) -> str:
    """Strip Вікісловник wiki-markup noise (templates, quote leaks, refs)."""
    text = _unescape_html_entities(raw)
    text = re.sub(r"<br\s*/?>", " ", text, flags=re.IGNORECASE)
    # [\s\S] (not .) so multi-line comments are stripped too — `.` stops at the
    # first newline, leaking the rest of a multi-line comment (CodeQL
    # py/bad-tag-filter). Input is trusted Вікісловник DB text, but match fully.
    text = re.sub(r"<!--[\s\S]*?-->", "", text)
    # Strip residual HTML/XML tags (<ref>, <span title=…>, </text>) that leak from
    # Вікісловник wikitext — the [|{}\[] split below does NOT cut on `<`, so these
    # survived into learner-facing meanings (#2882 spot-check garbage).
    text = re.sub(r"<[^>]*>", " ", text)
    text = re.sub(r"\{\{[^{}]*\}\}", "", text)
    text = re.split(r"\.\s{2,}", text)[0]  # cut a leaked quotation after the def
    text = re.split(r"[|{}\[]", text)[0]  # cut residual template/ref markers
    text = re.sub(r"\s+", " ", text).strip()
    return text.strip(" .,;:—-")


def _clean_wiki_defs(raw: str | None) -> list[str]:
    try:
        arr = json.loads(raw or "[]")
    except (ValueError, TypeError):
        return []
    out: list[str] = []
    for d in arr:
        cleaned = _clean_wiki_def(str(d))
        # Reject residual tag fragments (lone `<`/`>` after stripping) and
        # foreign-script transliteration noise — better an empty meaning than garbage.
        if "<" in cleaned or ">" in cleaned:
            continue
        if _NON_UKRAINIAN_SCRIPT_RE.search(cleaned):
            continue
        if len(cleaned) >= 6 and cleaned not in out:
            out.append(cleaned)
    return out[:3]


def _split_lemma_variants(lemma: str) -> list[str]:
    variants: list[str] = []
    for part in re.split(r"[/,]", lemma):
        word = part.strip()
        if not word:
            continue
        variants.extend(get_apostrophe_variants(word))
    seen: set[str] = set()
    return [v for v in variants if not (v.casefold() in seen or seen.add(v.casefold()))]


def _whole_token_pattern(term: str) -> re.Pattern[str]:
    return re.compile(
        rf"(?<![{_CYRILLIC_WORD_CHARS}]){re.escape(term)}(?![{_CYRILLIC_WORD_CHARS}])",
        re.IGNORECASE,
    )


def _contains_whole_token(text: str, term: str) -> bool:
    return bool(_whole_token_pattern(term).search(text))


def _normalise_synonym(raw: str) -> str:
    text = clean_html_entities(str(raw))
    text = text.replace("`", "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = text.strip(' \t\r\n.,;:!?()[]{}«»"“”')
    return text.casefold()


def _candidate_allowed(lemma: str, candidate: str) -> bool:
    term = _normalise_synonym(candidate)
    if not term or term in _BLOCKED_SYNONYMS:
        return False
    if _LATIN_RE.search(term) or not _UKRAINIAN_TEXT_RE.fullmatch(term):
        return False
    if len(term.split()) > 2:
        return False
    for variant in _split_lemma_variants(lemma):
        if term == variant.casefold() or _contains_whole_token(term, variant.casefold()):
            return False
    return _lookup_key(term) in _safe_synonym_set(lemma)


def _add_candidate(
    out: list[str],
    seen: set[str],
    lemma: str,
    candidate: str,
) -> None:
    term = _normalise_synonym(candidate)
    if _candidate_allowed(lemma, term) and term not in seen:
        seen.add(term)
        out.append(term)


def _synonyms_from_balla(conn: SQLiteConnection, lemma: str, out: list[str], seen: set[str]) -> None:
    allowed = _A1_SENSE_SYNONYMS.get(_lookup_key(lemma), ())
    lookup_words = _BALLA_LOOKUPS.get(_lookup_key(lemma), ())
    if not allowed or not lookup_words:
        return
    for lookup_word in lookup_words:
        rows = conn.execute(
            "SELECT definition, text FROM balla_en_uk WHERE word = ?",
            (lookup_word,),
        ).fetchall()
        for definition, text in rows:
            haystack = clean_html_entities(f"{definition or ''} {text or ''}").casefold()
            for candidate in allowed:
                if _contains_whole_token(haystack, candidate.casefold()):
                    _add_candidate(out, seen, lemma, candidate)


def _sense_correct_synonyms(conn: SQLiteConnection, lemma: str) -> list[str]:
    """Return source-attested synonyms for the lemma's A1 sense, capped at six."""
    out: list[str] = []
    seen: set[str] = set()
    _synonyms_from_balla(conn, lemma, out, seen)
    return out[:6]


def _meaning(
    conn: SQLiteConnection,
    lemma: str,
    *,
    kaikki_lookup: dict[str, dict[str, Any]] | None = None,
) -> dict | None:
    """Modern Ukrainian meaning: Вікісловник (clean, + synonyms) → kaikki fallback.

    СУМ-11 (the Soviet-era dictionary, 1970-80) is intentionally NEVER used as a
    source — decolonization decision 2026-06-26. Грінченко is likewise NOT used
    here — its 1907 glosses are Russian and must not surface in rendered Atlas
    pages. After Вікісловник, fall through to kaikki only.
    """
    word = lemma.strip()
    row = None
    for variant in _split_lemma_variants(word):
        row = conn.execute(
            "SELECT definitions FROM wiktionary WHERE word = ? LIMIT 1",
            (variant,),
        ).fetchone()
        if row:
            break
    if row:
        defs = _clean_wiki_defs(row[0])
        if defs:
            block: dict[str, object] = {"definitions": defs, "source": "Вікісловник"}
            syns = _sense_correct_synonyms(conn, word)
            if syns:
                block["synonyms"] = syns
            return block
    return _kaikki_meaning(kaikki_lookup or {}, lemma)


def _definition_body(
    text: object,
    *,
    headword: str | None = None,
    strip_leading_headword: bool = False,
    limit: int | None = None,
) -> str:
    """Normalize dictionary definition prose for a card.

    Default is **no length cap** (#6437 / operator 2026-08-08): a 900-char hard
    cut was amputating multi-sense VTS/СУМ articles mid-definition (e.g. свіжий
    sense 6…). Pass an explicit ``limit`` only for non-primary surfaces that
    intentionally need a short string.
    """
    body = _SOURCE_TAIL_RE.sub("", clean_html_entities(str(text or "")))
    if strip_leading_headword and headword:
        pattern = re.compile(rf"^\s*{re.escape(headword)}\b\s*", flags=re.IGNORECASE)
        body = pattern.sub("", body, count=1)
    body = re.sub(r"\s+", " ", clean_html_entities(body)).strip()
    if not body:
        return ""
    if limit is None:
        return body
    return _truncate_text(body, limit)


def _extract_first_sense_from_definition(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^[-,а-яіїєґ'\s]+,\s+[а-яіїєґ.]+\s*", "", cleaned)
    m = re.search(r"(?:^|\s)1\.\s*(?P<sense>.*?)(?=(?:\s+[2-9]\.|\s+\d+\.|$))", cleaned, re.DOTALL)
    if m:
        return m.group("sense").strip()
    return cleaned


# --- «див.» cross-reference resolution (issue #4220) ------------------------
# Dictionary sources (СУМ-20/ВТС) sometimes define a lemma ONLY by a
# cross-reference — «ЗАХОВАТИ див. заховувати» — so the atlas card ships with no
# usable meaning (58 grow rows deferred as flag:gloss-unresolved in the #4888
# ledger). When a built card's body reduces to a bare «див. X», resolve it ONE
# level deep: fetch X's card from the SAME source and ship X's verbatim body with
# an honest provenance prefix. Fail-closed — chains, missing targets, and any real
# inline text are left untouched (no invented glosses).
_DEFINITION_XREF_RE = re.compile(
    r"^(?P<pre>.*?)\bдив\.\s+(?P<targets>.+?)\s*\.?\s*$",
    flags=re.IGNORECASE | re.DOTALL,
)
_DEFINITION_SAME_AS_RE = re.compile(
    r"\bте\s+саме\s*,?\s+що\s+(?P<target>[А-Яа-яЄєІіЇїҐґ'’ʼ-]+)(?=\s*(?:[.;]|$))",
    flags=re.IGNORECASE,
)
_DEFINITION_ANTONYM_RE = re.compile(
    r"(?:^|[.;])\s*(?P<marker>протилежне|прот\.)\s+(?!до\b)(?P<targets>"
    r"[А-Яа-яЄєІіЇїҐґ'’ʼ-]+(?:\s*,\s*[А-Яа-яЄєІіЇїҐґ'’ʼ-]+){0,2})"
    r"(?=\s*(?:[.;(]|$))",
    flags=re.IGNORECASE,
)
# Grammar abbreviations that may sit between the headword echo and «див.» in a
# cross-reference-only entry (e.g. «ЗАХОВАТИ, док. див. заховувати»); any other
# word before «див.» means the card carries real definitional text → not xref-only.
_XREF_STOPWORDS = frozenset(
    {
        "док",
        "докон",
        "недок",
        "невідм",
        "незм",
        "перех",
        "неперех",
        "безос",
        "розм",
        "заст",
        "діал",
        "ім",
        "прикм",
        "присл",
        "с",
        "ч",
        "ж",
        "і",
        "й",
        "та",
        "чи",
    }
)
# A genuine cross-reference lists at most a few target lemmas; more word-tokens
# after «див.» means a real definition that merely mentions «див.» → leave it.
_XREF_MAX_TARGETS = 3


def _normalise_xref_targets(raw_targets: str) -> list[str]:
    """Normalize the lexical targets shared by the ``див.`` pointer parsers."""
    targets: list[str] = []
    seen: set[str] = set()
    for raw in re.split(r"[,\s;/]+", raw_targets):
        token = re.sub(r"[^А-Яа-яЄєІіЇїҐґ'’ʼ\-]", "", _strip_stress(raw)).strip("-'’ʼ").casefold()
        if not token or token.rstrip(".") in _XREF_STOPWORDS or token in seen:
            continue
        seen.add(token)
        targets.append(token)
    return targets


def _xref_target_lemmas(body: str, lemma: str) -> list[str]:
    """Return the target lemma(s) when ``body`` is ONLY a «див. X» cross-reference.

    A cross-reference-only body is the headword echo (optionally with a grammar
    tag), the literal «див.», then one or more target lemmas — and nothing else.
    Targets come back destressed + casefolded, in source order. Any real
    definitional text before or after «див.» yields ``[]`` (fail-closed)."""
    norm = _strip_stress(str(body or "")).strip()
    if not norm:
        return []
    match = _DEFINITION_XREF_RE.match(norm)
    if not match:
        return []
    pre = re.sub(r"[.,;()«»\"'’ʼ\s]+", " ", match.group("pre")).strip().casefold()
    allowed_echo = {
        _strip_stress(lemma).strip().casefold(),
        _strip_stress(_slovnyk_lookup_word(lemma)).strip().casefold(),
    }
    for token in pre.split():
        if token in allowed_echo or token.rstrip(".") in _XREF_STOPWORDS:
            continue
        return []
    targets = _normalise_xref_targets(match.group("targets"))
    return targets if 0 < len(targets) <= _XREF_MAX_TARGETS else []


def _definition_synonym_targets(body: str, lemma: str) -> list[tuple[str, str]]:
    """Extract high-precision synonym pointers from one definition row.

    This deliberately reuses the #4903 bare-``див.`` parser rather than matching
    every occurrence of that token in prose. ``Те саме, що X`` is likewise
    limited to one lexical target ending at a definition boundary.
    """
    targets = [(target, "див.") for target in _xref_target_lemmas(body, lemma)]
    match = _DEFINITION_SAME_AS_RE.search(_strip_stress(body))
    if match:
        same_as_targets = _normalise_xref_targets(match.group("target"))
        if len(same_as_targets) == 1:
            targets.append((same_as_targets[0], "Те саме, що"))
    return list(dict.fromkeys(targets))


def _definition_antonym_targets(body: str) -> list[tuple[str, str]]:
    """Extract explicit ``протилежне`` / ``прот.`` lemma pointers.

    СУМ-20 spells the relation as ``протилежне X``; VTS abbreviates
    it as ``прот. X``. A target is accepted only when it ends at a definition
    boundary, and ``протилежне до`` is deliberately excluded because it is
    ordinary prose rather than a lexicographer's antonym pointer.
    """
    targets: list[tuple[str, str]] = []
    for match in _DEFINITION_ANTONYM_RE.finditer(_strip_stress(body)):
        marker = match.group("marker").casefold()
        pattern = "прот." if marker == "прот." else "протилежне"
        for target in _normalise_xref_targets(match.group("targets")):
            targets.append((target, pattern))
    return list(dict.fromkeys(targets))


def _verb_aspect(word: str) -> str | None:
    """Return ``'perf'`` / ``'imperf'`` when VESUM verb analyses of ``word`` agree
    on one aspect, else ``None`` (non-verb, ambiguous, or unknown)."""
    try:
        rows = verify_word(word)
    except Exception:
        return None
    aspects: set[str] = set()
    for row in rows:
        if str(row.get("pos") or "") != "verb":
            continue
        tags = set(str(row.get("tags") or "").split(":"))
        if "imperf" in tags:
            aspects.add("imperf")
        elif "perf" in tags:
            aspects.add("perf")
    return next(iter(aspects)) if len(aspects) == 1 else None


def _xref_provenance_prefix(lemma: str, target: str) -> str:
    """Honest provenance note prefixed to a resolved «див.» card body. Keeps the
    cross-reference visible; for an aspect pair renders the standard «докон./недок.
    до X» form (the dominant class — perfective lemmas glossed by their
    imperfective)."""
    lemma_aspect = _verb_aspect(lemma)
    target_aspect = _verb_aspect(target)
    if lemma_aspect and target_aspect and lemma_aspect != target_aspect:
        label = "докон." if lemma_aspect == "perf" else "недок."
        return f"({label} до {target} / див. {target}) "
    return f"(див. {target}) "


def _resolve_definition_xref(
    card: dict[str, Any],
    lemma: str,
    fetch_target: Callable[[str], dict[str, Any] | None],
) -> dict[str, Any] | None:
    """One-level «див.» resolution for a built definition card.

    When ``card``'s body is only a «див. X» cross-reference, fetch X's card in the
    SAME source via ``fetch_target`` (which MUST itself skip resolution — that is
    what keeps this exactly one level deep) and return a resolved copy: X's
    verbatim body prefixed with a provenance note. Returns ``None`` — leaving the
    caller's original card in place — when the body is not a bare cross-reference,
    or the target is missing / empty / itself a «див.» (chain). Never invents text."""
    definitions = card.get("definitions") or []
    body = str(definitions[0]) if definitions else ""
    targets = _xref_target_lemmas(body, lemma)
    if not targets:
        return None
    for target in targets:
        resolved_lemma = _vesum_base_lemma(target) or target
        target_card = fetch_target(resolved_lemma)
        if not target_card:
            continue
        if (card.get("role") == "mirror_candidate") != (target_card.get("role") == "mirror_candidate"):
            continue
        target_defs = target_card.get("definitions") or []
        target_body = str(target_defs[0]).strip() if target_defs else ""
        if not target_body or _xref_target_lemmas(target_body, resolved_lemma):
            continue  # target missing/empty or itself a «див.» → refuse the chain
        resolved = dict(card)
        resolved["definitions"] = [f"{_xref_provenance_prefix(lemma, resolved_lemma)}{target_body}"]
        resolved["cross_reference"] = {
            "raw": re.sub(r"\s+", " ", _strip_stress(body)).strip(),
            "target": resolved_lemma,
        }
        return resolved
    return None


def _sum20_in_coverage(lemma: str) -> bool:
    lookup = _slovnyk_lookup_word(lemma)
    if not lookup or _has_whitespace(lookup):
        return False
    return lookup[0].casefold() in _SUM20_COVERED_INITIALS


def _sum20_official_rows(lookup_word: str) -> tuple[dict[str, Any], ...]:
    """Read only the canonical store; a refusal must propagate to the caller."""
    from scripts.lexicon.sum20_lookup import lookup_sum20_articles

    return tuple(lookup_sum20_articles(lookup_word)) if lookup_word else ()


def _sum20_official_definition_card(lookup_word: str) -> dict[str, Any] | None:
    """Build a local card with the shared homonym-prefix match and mirror role."""
    definitions: list[str] = []
    official_url = ""
    mirror_url = ""
    role = "sum20_official"
    for row in _sum20_official_rows(lookup_word):
        if row.get("role") == "mirror_candidate":
            definition = _definition_body(row.get("definition"), headword=lookup_word, strip_leading_headword=True)
            if definition:
                definitions.append(definition)
                mirror_url = mirror_url or str(row.get("url") or "")
                role = "mirror_candidate"
            continue
        senses = row.get("senses")
        if not isinstance(senses, list):
            continue
        row_definitions: list[str] = []
        for sense in senses:
            if not isinstance(sense, Mapping):
                continue
            definition = _definition_body(sense.get("definition"))
            if not definition:
                continue
            labels = sense.get("register_labels")
            if isinstance(labels, list):
                register_labels = [label.strip() for label in labels if isinstance(label, str) and label.strip()]
                if register_labels:
                    definition = f"{' '.join(register_labels)} {definition}"
            row_definitions.append(definition)
        if not row_definitions:
            continue
        if len(row_definitions) > 1:
            row_definitions = [
                " ".join(f"{index}. {definition}" for index, definition in enumerate(row_definitions, 1))
            ]
        definitions.extend(row_definitions)
        official_url = official_url or str(row.get("url") or "")

    if not definitions:
        return None
    card: dict[str, Any] = {
        "id": "sum20",
        "source": SUM20_ACADEMIC_LABEL,
        "source_pill": SUM20_SHORT_LABEL,
        "note": "сучасний тлумачний словник",
        "definitions": definitions,
    }
    if role == "mirror_candidate":
        attach_official_url(card, mirror_url=mirror_url, slug="newsum", word=lookup_word)
        card["role"] = role
    elif official_url:
        card["source_url"] = official_url
    return card


def _sum20_definition_card(
    lemma: str,
    cache: dict[str, Any] | None = None,
    *,
    resolve_xref: bool = True,
) -> dict[str, Any] | None:
    if not _sum20_in_coverage(lemma):
        return None
    lookup_word = _slovnyk_lookup_word(lemma)
    official_card = _sum20_official_definition_card(lookup_word)
    if official_card is not None:
        if resolve_xref:
            resolved = _resolve_definition_xref(
                official_card,
                lemma,
                lambda target: _sum20_official_definition_card(_slovnyk_lookup_word(target)),
            )
            if resolved is not None:
                return resolved
        return official_card
    return None


def _vts_store_rows(lookup_word: str) -> tuple[dict[str, Any], ...]:
    """Read admitted VTS rows from ``slovnyk_me_entries``; never fetches or writes.

    These include articles imported from the dictionary-acquisition staging, which
    have no per-lemma cache file; only rows whose text matches its SHA-256 qualify. An absent store is a local miss; other store
    refusals propagate, as for the canonical СУМ-20 reader.
    """
    from scripts.lexicon.sum20_store import Sum20StoreError, open_sources

    key = normalize_word(lookup_word)
    if not key:
        return ()
    try:
        conn = open_sources(repository_root=ROOT)
    except Sum20StoreError as error:
        if error.reason == "store_missing":
            return ()
        raise
    try:
        rows = conn.execute(
            "SELECT word, text, source_url, dictionary_slug, content_sha256 FROM slovnyk_me_entries "
            "WHERE dictionary_slug = 'vts' AND normalized_word = ? AND text != '' ORDER BY id",
            (key,),
        ).fetchall()
    except sqlite3.OperationalError:
        return ()  # a store without the slovnyk.me table has no VTS rows
    finally:
        conn.close()
    # Only full witnesses: a bounded snippet row never stands in for the article.
    return tuple(
        dict(row) for row in rows
        if hashlib.sha256(row["text"].encode("utf-8")).hexdigest() == row["content_sha256"]
    )


def _vts_definition_card(
    lemma: str,
    cache: dict[str, Any] | None = None,
    *,
    resolve_xref: bool = True,
) -> dict[str, Any] | None:
    """Великий тлумачний словник (VTS) — a modern, Ukrainian-only explanatory
    dictionary on slovnyk.me: the per-lemma cache, then admitted sources.db rows, then a
    live fetch (cached per lookup word). Shown as the
    top definition card, with СУМ-20 below. Non-Soviet replacement for the removed
    СУМ-11 source (decolonization decision 2026-06-26). For inflected-form entries it
    falls back to the base lemma's entry via _slovnyk_base_row."""
    lookup_word = _slovnyk_lookup_word(lemma)
    if not lookup_word:
        return None
    cached_present = isinstance(cache, dict) and "vts" in (cache.get("lookups") or {})
    row = _cache_lookup(cache, "vts") if cache is not None else None
    if not row:
        # Admitted local rows (including acquisition-staging imports) before any fetch.
        row = next(iter(_vts_store_rows(lookup_word)), None)
    if not row and not cached_present:
        transient = False
        try:
            row = _fetch_slovnyk_entry(lemma, lookup_word, "vts")
        except _SlovnykTransientError:
            transient = True
            row = None
        if cache is not None and not transient and not _phase1_offline_mode():
            _cache_store_lookup(lemma, cache, "vts", row)
    if not row:
        # Inflected-form entry → fetch the VTS definition of its base lemma.
        base = _vesum_base_lemma(lemma)
        if base:
            row = _slovnyk_base_row(base, "vts")
    if not row:
        return None
    text = _definition_body(
        row.get("text"),
        headword=str(row.get("word") or lookup_word),
        strip_leading_headword=True,
    )
    if not text:
        return None
    card = {
        "id": "vts",
        "source": VTS_ACADEMIC_LABEL,
        "source_pill": VTS_SHORT_LABEL,
        "note": "Великий тлумачний словник сучасної української мови",
        "definitions": [text],
    }
    mirror_url = str(row.get("source_url") or "")
    attach_official_url(
        card,
        mirror_url=mirror_url,
        slug="vts",
        word=str(row.get("word") or lookup_word),
    )
    if resolve_xref:
        resolved = _resolve_definition_xref(
            card,
            lemma,
            lambda target: _vts_definition_card(target, resolve_xref=False),
        )
        if resolved is not None:
            return resolved
    return card


def _grinchenko_definition_row(conn: SQLiteConnection, lemma: str) -> str | None:
    """Return the attested headword spelling if ``lemma`` exists in Грінченко, else None."""
    for variant in _split_lemma_variants(lemma):
        row = conn.execute(
            "SELECT word FROM grinchenko WHERE word = ? AND definition != '' LIMIT 1",
            (variant,),
        ).fetchone()
        if row and row[0]:
            headword = clean_html_entities(str(row[0])).strip()
            if headword:
                return headword
    return None


# Fixed (non-headword) Ukrainian words in the Грінченко heritage-card template
# below (#6510 P1 fix). The headword changes per lemma; this prose does not, but
# it still runs through the same VESUM gate on every call rather than being
# assumed correct — ``_vesum_word_analyses`` is itself lru_cached per word, so
# after the first real card build this costs a handful of dict reads, not a query.
_GRINCHENKO_TEMPLATE_WORDS: tuple[str, ...] = (
    "засвідчено",
    "в",
    "словнику",
    "Грінченка",
    "Це",
    "один",
    "із",
    "найповніших",
    "домодерних",
    "реєстрів",
    "української",
    "лексики",
)


def _vesum_verified(word: str) -> bool:
    """Fail-closed VESUM presence check for one word.

    Tries the exact surface form first, then casefolded: VESUM stores most word
    forms lowercase, so a sentence-initial capital like "Це" is pure orthography,
    not a distinct word, while a proper noun like "Грінченка" verifies on its
    exact (capitalized) form.
    """
    return bool(_vesum_word_analyses(word)) or bool(_vesum_word_analyses(word.casefold()))


def _grinchenko_template_verified() -> bool:
    """VESUM-gate the fixed prose in the Грінченко heritage card (#6510 P1 fix)."""
    return all(_vesum_verified(word) for word in _GRINCHENKO_TEMPLATE_WORDS)


def _grinchenko_definition_card(
    conn: SQLiteConnection,
    lemma: str,
) -> dict[str, Any] | None:
    """Heritage attestation card for Б. Грінченка «Словарь української мови» (1907).

    #6464. Source choice: the offline ``grinchenko`` table (same digitized 1907 text
    already used by heritage_classifier.py / search_grinchenko_1907), NOT a live
    slovnyk.me ``/dict/hrinchenko/`` scrape — verified via WebFetch that the mirror
    reproduces the identical raw entry, and search_slovnyk_me already blocks
    re-fetching Грінченко because it is "already indexed locally". Offline avoids a
    network dependency in CI and duplicate provenance for the same source.

    Content choice: Грінченко's entries gloss Ukrainian headwords IN RUSSIAN — it was
    compiled as a Ukrainian-Russian dictionary under the Ems-era restrictions.
    Verified live on multiple samples (прапор → "Знамя"; хата → "Дом, изба, хижина";
    серце → "Сердце... Гнев"). Reproducing that prose as a learner "definition" would
    put Russian-language text in a max-immersion Ukrainian product — worse than the
    already-excluded Soviet-era СУМ-11, which is at least Ukrainian-language. This
    card therefore never surfaces the raw ``definition`` column: it states only the
    verified fact of pre-Soviet attestation (headword found in the 1907 registry),
    never a translated or paraphrased gloss (#M-4: no invented/untranslated text).
    """
    headword = _grinchenko_definition_row(conn, lemma)
    if not headword:
        # Inflected-form entries (e.g. водою) resolve to their VESUM base lemma —
        # Грінченко only carries dictionary (base) headwords.
        base = _vesum_base_lemma(lemma)
        if base and base != lemma:
            headword = _grinchenko_definition_row(conn, base)
    if not headword:
        return None
    # #6510 P1 fix (cross-family review of #6464): the prior version interpolated
    # the DB ``word`` into this template with no morphological verification. Both
    # the DB-sourced headword and the hand-authored fixed prose must be attested
    # VESUM word forms before any Ukrainian text reaches a learner — either
    # failing DROPS the card (fail closed) rather than emitting unverified
    # Ukrainian (#M-4: no invented/unverified text).
    if not _vesum_verified(headword) or not _grinchenko_template_verified():
        return None
    return {
        "id": "grinchenko",
        "source": GRINCHENKO_LABEL,
        "source_pill": "Грінченко (1907)",
        "note": "домодерна фіксація · не переклад",
        "heritage": True,
        "definitions": [
            f"«{headword}» засвідчено в словнику Б. Грінченка (1907). "
            "Це один із найповніших домодерних реєстрів української лексики."
        ],
    }


def _definition_cards(
    conn: SQLiteConnection,
    lemma: str,
    *,
    cache: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    # СУМ-11 (Soviet-era dictionary) is intentionally excluded — decolonization
    # decision 2026-06-26. Show clean modern Ukrainian dictionaries: VTS (Великий
    # тлумачний словник) on top, СУМ-20 below — both when available. Inflected-form
    # entries resolve to their base lemma inside each builder. Грінченко (1907) is an
    # optional heritage attestation card, always last (#6464) — never primary.
    vts = _vts_definition_card(lemma, cache)
    sum20 = _sum20_definition_card(lemma, cache)
    grinchenko = _grinchenko_definition_card(conn, lemma)

    if vts and sum20:
        vts_text = (vts.get("definitions") or [""])[0].strip()
        sum20_text = (sum20.get("definitions") or [""])[0].strip()
        vts_is_dialect = bool(re.search(r"(?:^|[,\s(])(?:діал|заст)\.?", vts_text))
        sum20_is_dialect = bool(re.search(r"^\s*(?:[-,а-яіїєґ]+\s+)*1\.\s*(?:діал|заст)\.?", sum20_text)) or (
            bool(re.search(r"(?:^|[,\s(])(?:діал|заст)\.?", sum20_text)) and "1." not in sum20_text
        )
        if vts_is_dialect and not sum20_is_dialect:
            cards = [card for card in (sum20, vts, grinchenko) if card]
        else:
            cards = [card for card in (vts, sum20, grinchenko) if card]
    else:
        cards = [card for card in (vts, sum20, grinchenko) if card]
    return cards


_SYNONYM_ADDITION_CAP = 8
_ANTONYM_ADDITION_CAP = 8
_HOMONYM_ADDITION_CAP = 8
_PARONYM_ADDITION_CAP = 8


def _canonical_synonym_term(value: object) -> str | None:
    """Return a destressed, apostrophe-normalized Ukrainian synonym candidate."""
    term = _lookup_key(_strip_stress(clean_html_entities(str(value or "")))).strip().casefold()
    return term if term and _UKRAINIAN_WORD_RE.fullmatch(term) else None


def _read_cached_slovnyk_rows(lemma: str) -> dict[str, Any]:
    """Read a pre-existing slovnyk.me cache entry without fetching or writing.

    Stale-schema rows are treated as a miss (empty dict), not surfaced --
    they must never feed definition/homonym generation directly (#6524).
    """
    cache = _load_current_slovnyk_cache_file(_slovnyk_cache_path(lemma))
    return cache if isinstance(cache, dict) else {}


def _dictionary_definition_rows(
    conn: SQLiteConnection,
    lemma: str,
    *,
    cache: dict[str, Any] | None = None,
    include_grinchenko: bool = False,
) -> list[dict[str, Any]]:
    """Return local definition rows with the evidence metadata needed for gates.

    SUM-20 comes only from the canonical reader. Other dictionaries use the
    supplied cache or a read-only cache read. This helper never turns synonym extraction into a
    network fetch or a cache/database write.
    """
    cache = cache if cache is not None else _read_cached_slovnyk_rows(lemma)
    rows: list[dict[str, Any]] = []
    for article in _sum20_official_rows(_slovnyk_lookup_word(lemma)):
        text = _definition_body(article.get("definition"))
        if text:
            payload = {
                "source": SUM20_SHORT_LABEL, "text": text,
                "source_url": str(article.get("url") or ""), "sovietization_risk": 0,
            }
            if article.get("role") == "mirror_candidate":
                attach_official_url(payload, mirror_url=str(article.get("url") or ""),
                                    slug="newsum", word=_slovnyk_lookup_word(lemma))
                payload["role"] = "mirror_candidate"
            rows.append(payload)
    for slug, source in (("vts", "ВТС"),):
        row = _cache_lookup(cache, slug)
        if not row:
            continue
        text = _definition_body(
            row.get("text"),
            headword=str(row.get("word") or lemma),
            strip_leading_headword=True,
        )
        if text:
            row_payload: dict[str, Any] = {
                "source": source,
                "text": text,
                "sovietization_risk": 0,
            }
            mirror_url = str(row.get("source_url") or "")
            if mirror_url:
                attach_official_url(
                    row_payload,
                    mirror_url=mirror_url,
                    slug="vts",
                    word=str(row.get("word") or lemma),
                )
            rows.append(row_payload)

    if include_grinchenko:
        try:
            for variant in _split_lemma_variants(lemma):
                for definition, _source in conn.execute(
                    "SELECT definition, source FROM grinchenko WHERE word = ? AND definition != ''",
                    (variant,),
                ).fetchall():
                    text = _definition_body(definition)
                    if text:
                        rows.append(
                            {
                                "source": "Грінченко",
                                "text": text,
                                "source_url": "",
                                "sovietization_risk": 0,
                            }
                        )
        except sqlite3.Error:
            pass
    return rows


def _vesum_valid_synonym(term: str) -> bool:
    """Fail closed unless VESUM recognizes the emitted term as its own lemma."""
    try:
        term_key = _lookup_key(term)
        return any(_lookup_key(str(row.get("lemma") or "")) == term_key for row in verify_word(term))
    except Exception:
        return False


def _definition_pointer_relations(
    conn: SQLiteConnection,
    lemma: str,
    *,
    cache: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Vein 1: lexicographer-authored ``Те саме, що`` / ``див.`` relations."""
    relations: list[dict[str, Any]] = []
    for row in _dictionary_definition_rows(
        conn,
        lemma,
        cache=cache,
    ):
        for target, pattern in _definition_synonym_targets(str(row["text"]), lemma):
            item = _canonical_synonym_term(target)
            if not item or not _vesum_valid_synonym(item):
                continue
            relation: dict[str, Any] = {
                "item": item,
                "source": row["source"],
                "pattern": pattern,
                "vein": 1,
            }
            if row.get("source_url"):
                relation["source_url"] = row["source_url"]
            if row.get("mirror_source_url"):
                relation["mirror_source_url"] = row["mirror_source_url"]
            if row.get("role") == "mirror_candidate":
                relation["role"] = "mirror_candidate"
            relations.append(relation)
    return relations


def _manifest_headwords(manifest: dict[str, Any]) -> dict[str, str]:
    """Map canonical manifest headword variants to their display forms."""
    headwords: dict[str, str] = {}
    for entry in manifest.get("entries", []):
        lemma = str(entry.get("lemma") or "")
        for variant in _split_lemma_variants(lemma):
            term = _canonical_synonym_term(variant)
            if term:
                headwords.setdefault(term, term)
    return headwords


def _manifest_relation_aliases(manifest: dict[str, Any]) -> dict[str, str]:
    """Resolve manifest form aliases to their canonical lemma via route slugs.

    Relation-pair rows retain their source lemmas, while the rendered manifest
    must attach them to canonical Atlas pages.  Form entries carry their target
    route in ``form_of.url_slug``; resolving through that route keeps relation
    rendering aligned with the Atlas alias contract rather than guessing from
    a display string.
    """
    canonical_by_slug: dict[str, str] = {}
    entries = [entry for entry in manifest.get("entries", []) if isinstance(entry, dict)]
    for entry in entries:
        if entry.get("form_of"):
            continue
        lemma = _canonical_synonym_term(entry.get("lemma"))
        slug = str(entry.get("url_slug") or "").strip()
        if lemma and slug:
            canonical_by_slug[slug] = lemma

    aliases: dict[str, str] = {}
    for entry in entries:
        alias = _canonical_synonym_term(entry.get("lemma"))
        if not alias:
            continue
        form_of = entry.get("form_of")
        target: str | None = None
        if isinstance(form_of, dict):
            target = canonical_by_slug.get(str(form_of.get("url_slug") or "").strip())
            target = target or _canonical_synonym_term(form_of.get("lemma"))
        if target is None:
            target = _canonical_synonym_term(entry.get("lemma"))
        if target:
            aliases[alias] = target
    return aliases


def _definition_pointer_relations_by_headword(
    conn: SQLiteConnection,
    manifest: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Precompute pointer relations and safe reciprocal manifest-headword pairs."""
    headwords = _manifest_headwords(manifest)
    by_headword: dict[str, list[dict[str, Any]]] = {}
    for entry in manifest.get("entries", []):
        lemma = str(entry.get("lemma") or "")
        source_key = _canonical_synonym_term(lemma)
        if not source_key:
            continue
        relations = _definition_pointer_relations(
            conn,
            lemma,
        )
        if relations:
            by_headword.setdefault(source_key, []).extend(relations)
        for relation in relations:
            target_key = str(relation["item"])
            if target_key not in headwords or not _vesum_valid_synonym(source_key):
                continue
            reciprocal = dict(relation)
            reciprocal["item"] = headwords[source_key]
            reciprocal["direction"] = "reciprocal"
            by_headword.setdefault(target_key, []).append(reciprocal)
    return by_headword


def _definition_antonym_relations(
    conn: SQLiteConnection,
    lemma: str,
    *,
    cache: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Lexicographer-authored antonym pointers, VESUM-gated at both ends."""
    source_term = _canonical_synonym_term(lemma)
    if not source_term or not _vesum_valid_synonym(source_term):
        return []

    relations: list[dict[str, Any]] = []
    for row in _dictionary_definition_rows(
        conn,
        lemma,
        cache=cache,
    ):
        for target, pattern in _definition_antonym_targets(str(row["text"])):
            item = _canonical_synonym_term(target)
            if not item or item == source_term or not _vesum_valid_synonym(item):
                continue
            relation: dict[str, Any] = {
                "item": item,
                "source": row["source"],
                "pattern": pattern,
                "vein": 1,
                "gate": {"vesum": "both valid"},
            }
            if row.get("source_url"):
                relation["source_url"] = row["source_url"]
            if row.get("mirror_source_url"):
                relation["mirror_source_url"] = row["mirror_source_url"]
            if row.get("role") == "mirror_candidate":
                relation["role"] = "mirror_candidate"
            relations.append(relation)
    return relations


def _definition_antonym_relations_by_headword(
    conn: SQLiteConnection,
    manifest: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Precompute explicit antonym pointers and symmetric manifest-headword pairs."""
    headwords = _manifest_headwords(manifest)
    by_headword: dict[str, list[dict[str, Any]]] = {}
    for entry in manifest.get("entries", []):
        lemma = str(entry.get("lemma") or "")
        source_key = _canonical_synonym_term(lemma)
        if not source_key:
            continue
        relations = _definition_antonym_relations(
            conn,
            lemma,
        )
        if relations:
            by_headword.setdefault(source_key, []).extend(relations)
        for relation in relations:
            target_key = str(relation["item"])
            if target_key not in headwords:
                continue
            reciprocal = dict(relation)
            reciprocal["item"] = headwords[source_key]
            reciprocal["direction"] = "reciprocal"
            by_headword.setdefault(target_key, []).append(reciprocal)
    return by_headword


# Numbered dictionary headwords encode lexical homonyms consecutively in one
# definition (for example ``КОСА́¹ … КОСА́² …``). They use superscript digits.
# Keep this separate from ordinary sense numbers (``1.``, ``2.``): only a
# superscript immediately following an all-capital headword is a homonym marker.
_HOMONYM_SUPERSCRIPT_TO_INT = {
    "¹": 1,
    "²": 2,
    "³": 3,
    "⁴": 4,
    "⁵": 5,
    "⁶": 6,
    "⁷": 7,
    "⁸": 8,
    "⁹": 9,
}
HOMONYM_DIGIT_RE = re.compile(r"(?P<homonym_no>[¹²³⁴⁵⁶⁷⁸⁹])")
_HOMONYM_HEADWORD_RE = re.compile(
    rf"(?P<surface>(?:[А-ЯҐІЇЄ'’ʼ-][\u0300\u0301]?)+)\s*{HOMONYM_DIGIT_RE.pattern}"
    r"(?=\s*(?:[,.;:—-]|$))"
)
_HOMONYM_NOUN_RE = re.compile(r",\s*(?P<gender>ч|ж|с|мн)\.(?P<body>.*)", flags=re.IGNORECASE | re.DOTALL)
_HOMONYM_POS_RE = re.compile(
    r"\b(?P<marker>прикм|присл|числ|займ|прийм|спол|част|виг|док|недок)\.(?P<body>.*)",
    flags=re.IGNORECASE | re.DOTALL,
)
_HOMONYM_POS_LABELS = {
    "прикм": "прикметник",
    "присл": "прислівник",
    "числ": "числівник",
    "займ": "займенник",
    "прийм": "прийменник",
    "спол": "сполучник",
    "част": "частка",
    "виг": "вигук",
    "док": "дієслово",
    "недок": "дієслово",
}
_HOMONYM_LEADING_QUALIFIERS_RE = re.compile(
    r"^\s*(?:,\s*)?(?:(?:діал|заст|розм|рідко|спец|поет|перен|розмовне|мет)\.\s*)*",
    flags=re.IGNORECASE,
)
_HOMONYM_LEADING_SENSE_NO_RE = re.compile(r"^\s*\d+\s*\.\s*")
_HOMONYM_LEADING_GRAMMAR_RE = re.compile(
    r"^\s*(?:род|дав|знах|ор|місц|клич)\.\s*[А-Яа-яЄєІіЇїҐґ\u0300\u0301]+\.\s*",
    flags=re.IGNORECASE,
)


def _homonym_pos_and_gloss(fragment: str) -> tuple[str, str] | None:
    """Extract a dictionary POS and short first-definition gloss from one block.

    Membership is accepted only when both values are explicit. This deliberately
    declines malformed number runs instead of turning an ordinary polysemous
    sense list into a homonym relation.
    """
    pos = ""
    body = ""
    noun_match = _HOMONYM_NOUN_RE.search(fragment)
    if noun_match:
        gender = noun_match.group("gender").casefold()
        if gender == "мн":
            pos = "іменник, множина"
        else:
            gender_label = {"ч": "чол.", "ж": "жін.", "с": "сер."}[gender]
            pos = f"іменник, {gender_label} р."
        body = noun_match.group("body")
    else:
        pos_match = _HOMONYM_POS_RE.search(fragment)
        if not pos_match:
            # Adjective heads normally use the compact ``-ий, а, е.`` form.
            adjective_match = re.match(r"\s*,\s*[^.]{0,48},\s*[аеєі]\.\s*(?P<body>.*)", fragment)
            if adjective_match:
                pos = "прикметник"
                body = adjective_match.group("body")
            else:
                return None
        else:
            marker = pos_match.group("marker").casefold()
            pos = _HOMONYM_POS_LABELS[marker]
            body = pos_match.group("body")

    # The source can place a register marker before its first sense number
    # (``мет. 1. …``) or a case-government note after it (``1. род. а. …``).
    # Peel only these header conventions, never prose inside the definition.
    for _ in range(3):
        body = _HOMONYM_LEADING_QUALIFIERS_RE.sub("", body)
        body = _HOMONYM_LEADING_SENSE_NO_RE.sub("", body)
        body = _HOMONYM_LEADING_GRAMMAR_RE.sub("", body)
    if not body:
        return None
    gloss = re.split(r"(?<=[.!?])\s+(?=[А-ЯҐІЇЄ])", body, maxsplit=1)[0].strip()
    gloss = _truncate_text(gloss, 180)
    return (pos, gloss) if gloss else None


def _numbered_homonym_members(text: str, surface: str) -> list[dict[str, Any]]:
    """Parse one dictionary article's explicitly numbered same-surface heads."""
    surface_key = _canonical_synonym_term(surface)
    if not surface_key:
        return []
    matches = [
        match
        for match in _HOMONYM_HEADWORD_RE.finditer(text)
        if _canonical_synonym_term(_strip_stress(match.group("surface"))) == surface_key
    ]
    members: list[dict[str, Any]] = []
    seen_numbers: set[int] = set()
    for index, match in enumerate(matches):
        number = _HOMONYM_SUPERSCRIPT_TO_INT[match.group("homonym_no")]
        if number in seen_numbers:
            return []
        seen_numbers.add(number)
        block_end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        pos_and_gloss = _homonym_pos_and_gloss(text[match.end() : block_end])
        if pos_and_gloss is None:
            return []
        pos, gloss = pos_and_gloss
        members.append(
            {
                "word": surface_key,
                "homonym_no": number,
                "gloss": gloss,
                "pos": pos,
            }
        )
    return members if len(members) >= 2 else []


def _homonym_dictionary_rows(
    conn: SQLiteConnection,
    lemma: str,
    *,
    cache: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    """Return full official СУМ-20 rows; never fetch or mutate a slovnyk cache.

    Unlike ordinary definition cards, a homonym set cannot be truncated at the
    first 900 characters: later numbered heads are part of the same evidence.
    """
    rows: list[dict[str, str]] = []
    for article in _sum20_official_rows(_slovnyk_lookup_word(lemma)):
        text = str(article.get("article_text") or article.get("definition") or "")
        if text:
            payload = {"source": SUM20_SHORT_LABEL, "text": _definition_body(text, limit=20_000)}
            if article.get("url"):
                payload["source_url"] = str(article["url"])
            if article.get("role") == "mirror_candidate":
                attach_official_url(payload, mirror_url=str(article.get("url") or ""),
                                    slug="newsum", word=_slovnyk_lookup_word(lemma))
                payload["role"] = "mirror_candidate"
            rows.append(payload)
    return rows


def _homonym_relations(
    conn: SQLiteConnection,
    lemma: str,
    *,
    cache: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Emit numbered lexical-homonym siblings, gated by dictionary and VESUM.

    СУМ-20 numbering establishes the semantic set. VESUM does not encode those
    homonym indices, so it can honestly gate only the shared surface as a valid
    lemma; an invented ``two VESUM lemmas`` threshold would reject the recorded
    sets for ``ключ``, ``лист``, and ``стан``.
    """
    source_term = _canonical_synonym_term(lemma)
    if not source_term:
        return []
    best_row: dict[str, str] | None = None
    best_members: list[dict[str, Any]] = []
    for row in _homonym_dictionary_rows(conn, lemma, cache=cache):
        members = _numbered_homonym_members(row["text"], source_term)
        if len(members) > len(best_members):
            best_row = row
            best_members = members
    if not best_row:
        return []
    if not all(_vesum_valid_synonym(str(member["word"])) for member in best_members):
        return []

    # An unnumbered Atlas entry names the lead (lowest-numbered) dictionary
    # head. The relation lists only the other numbered lexical headwords from
    # the official СУМ-20 source when its numbered run is available.
    lead_number = min(int(member["homonym_no"]) for member in best_members)
    relations: list[dict[str, Any]] = []
    for member in best_members:
        if int(member["homonym_no"]) == lead_number:
            continue
        relation: dict[str, Any] = {
            **member,
            "source": best_row["source"],
            "pattern": "numbered homonym headword",
            "vein": 1,
            "gate": {"vesum": "valid lemma"},
        }
        if best_row["source_url"]:
            relation["source_url"] = best_row["source_url"]
        if best_row.get("mirror_source_url"):
            relation["mirror_source_url"] = best_row["mirror_source_url"]
        if best_row.get("role") == "mirror_candidate":
            relation["role"] = "mirror_candidate"
        relations.append(relation)
    return relations


def _homonym_relations_by_headword(
    conn: SQLiteConnection,
    manifest: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Precompute each manifest headword's dictionary-numbered homonym set."""
    by_headword: dict[str, list[dict[str, Any]]] = {}
    for entry in manifest.get("entries", []):
        lemma = str(entry.get("lemma") or "")
        source_key = _canonical_synonym_term(lemma)
        if not source_key:
            continue
        relations = _homonym_relations(conn, lemma)
        if relations:
            by_headword[source_key] = relations
    return by_headword


def _paronym_pair_members(value: object) -> list[tuple[str, str]]:
    """Parse semicolon-delimited ``word/word`` pairs from a curated ZNO field."""
    pairs: list[tuple[str, str]] = []
    for raw_pair in str(value or "").split(";"):
        members = [_canonical_synonym_term(member) for member in raw_pair.split("/")]
        if len(members) != 2 or not all(members) or members[0] == members[1]:
            continue
        pairs.append((members[0], members[1]))
    return pairs


def _paronym_cache_distinction(definition: object, target: str) -> str:
    """Return the cache sentence that distinguishes the confusable target."""
    text = re.sub(r"\s+", " ", clean_html_entities(str(definition or ""))).strip()
    if not text:
        return ""
    target_re = re.compile(rf"^\s*{re.escape(target)}\s*[—–-]\s*(.+)", flags=re.IGNORECASE)
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        match = target_re.match(sentence)
        if match:
            return _truncate_text(match.group(1).strip(), 240)
    return _truncate_text(text, 300)


def _paronym_relations(
    conn: SQLiteConnection,
    lemma: str,
) -> list[dict[str, Any]]:
    """Emit VESUM-gated paronym pairs from ZNO and the existing open cache.

    ZNO pairs are ordered first because they are exam-validated. The cache can
    then supplement a pair with a compact semantic distinction; neither source
    invents a distinction where its raw record does not provide one.
    """
    source_term = _canonical_synonym_term(lemma)
    if not source_term or not _vesum_valid_synonym(source_term):
        return []
    relations: list[dict[str, Any]] = []

    try:
        zno_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(zno_tasks)").fetchall()}
        document_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(zno_documents)").fetchall()}
        if {"year", "task_no", "task_subtype", "paronym_pair"} <= zno_columns:
            if {"document_id"} <= zno_columns and "url" in document_columns:
                rows = conn.execute(
                    """
                    SELECT t.year, t.task_no, t.paronym_pair, d.url
                    FROM zno_tasks AS t
                    LEFT JOIN zno_documents AS d ON d.id = t.document_id
                    WHERE t.task_subtype = 'paronym' OR trim(t.paronym_pair) != ''
                    """
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT year, task_no, paronym_pair, ''
                    FROM zno_tasks
                    WHERE task_subtype = 'paronym' OR trim(paronym_pair) != ''
                    """
                ).fetchall()
            for year, task_no, pair_text, source_url in rows:
                for first, second in _paronym_pair_members(pair_text):
                    if source_term not in {first, second}:
                        continue
                    other = second if source_term == first else first
                    if not _vesum_valid_synonym(other):
                        continue
                    relation: dict[str, Any] = {
                        "word": other,
                        "source": "ЗНО",
                        "pattern": "exam-tested paronym pair",
                        "vein": 1,
                        "exam_provenance": f"ЗНО {year}, завдання №{task_no}",
                        "gate": {"vesum": "both valid"},
                    }
                    if str(source_url or "").strip():
                        relation["source_url"] = str(source_url)
                    relations.append(relation)
    except sqlite3.Error:
        pass

    try:
        cache_columns = {str(row[1]) for row in conn.execute("PRAGMA table_info(paronyms_cache)").fetchall()}
        if {"word_a", "word_b", "definition"} <= cache_columns:
            for first_raw, second_raw, definition in conn.execute(
                "SELECT word_a, word_b, definition FROM paronyms_cache"
            ).fetchall():
                first = _canonical_synonym_term(first_raw)
                second = _canonical_synonym_term(second_raw)
                if not first or not second or source_term not in {first, second}:
                    continue
                other = second if source_term == first else first
                if not _vesum_valid_synonym(other):
                    continue
                relation = {
                    "word": other,
                    "distinction": _paronym_cache_distinction(definition, other),
                    "source": "paronyms_cache",
                    "pattern": "cached paronym distinction",
                    "vein": 2,
                    "gate": {"vesum": "both valid"},
                }
                relations.append(relation)
    except sqlite3.Error:
        pass
    return relations


def _paronym_relations_by_headword(
    conn: SQLiteConnection,
    manifest: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    """Precompute VESUM-gated ZNO/cache paronym pairs for manifest headwords."""
    by_headword: dict[str, list[dict[str, Any]]] = {}
    for entry in manifest.get("entries", []):
        lemma = str(entry.get("lemma") or "")
        source_key = _canonical_synonym_term(lemma)
        if not source_key:
            continue
        relations = _paronym_relations(conn, lemma)
        if relations:
            by_headword[source_key] = relations
    return by_headword


def _corpus_relation_pairs_by_headword(
    conn: SQLiteConnection,
    manifest: dict[str, Any],
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    """Read VESUM-gated relation-pair corpus facts for Atlas headwords.

    Only explicitly approved corpus rows are eligible for rendering, and both
    recorded lemmas are re-checked here. This makes the Atlas safe if a stale
    or manually edited row no longer satisfies the exact-lemma contract.
    Corpus provenance stays separate from legacy dictionary veins.
    """
    headwords = _manifest_headwords(manifest)
    aliases = _manifest_relation_aliases(manifest)
    by_headword: dict[str, dict[str, list[dict[str, Any]]]] = {}
    try:
        rows = conn.execute(
            """
            SELECT relation, word_a, word_b, gloss_a, gloss_b, source, source_url
            FROM relation_pairs
            WHERE review_status = 'approved'
            ORDER BY relation, word_a, word_b, gloss_a, gloss_b, source
            """
        ).fetchall()
    except sqlite3.Error:
        return by_headword

    for relation_raw, word_a_raw, word_b_raw, gloss_a_raw, gloss_b_raw, source_raw, source_url_raw in rows:
        relation = str(relation_raw or "").strip().casefold()
        if relation not in {"synonym", "antonym", "paronym", "homonym"}:
            continue
        word_a = _canonical_synonym_term(word_a_raw)
        word_b = _canonical_synonym_term(word_b_raw)
        if not word_a or not word_b or not (_vesum_valid_synonym(word_a) and _vesum_valid_synonym(word_b)):
            continue
        word_a = aliases.get(word_a, word_a)
        word_b = aliases.get(word_b, word_b)
        source = f"relation_pairs/{str(source_raw or '').strip()}"
        if source == "relation_pairs/":
            continue
        source_url = str(source_url_raw or "").strip()
        gloss_a = str(gloss_a_raw or "").strip()
        gloss_b = str(gloss_b_raw or "").strip()

        def append(
            headword: str,
            other: str,
            other_gloss: str,
            *,
            corpus_relation: str = relation,
            corpus_source: str = source,
            corpus_source_url: str = source_url,
        ) -> None:
            if headword not in headwords:
                return
            relation_data: dict[str, Any] = {
                "source": corpus_source,
                "pattern": "corpus relation pair",
                "vein": 3,
                "gate": {"vesum": "both valid"},
            }
            if corpus_source_url:
                relation_data["source_url"] = corpus_source_url
            if corpus_relation in {"synonym", "antonym"}:
                relation_data["item"] = other
            elif corpus_relation == "paronym":
                relation_data["word"] = other
                if other_gloss:
                    relation_data["distinction"] = other_gloss
            elif not other_gloss:
                # A homonym needs an independently authored gloss to be useful;
                # do not manufacture a number or a part of speech for the UI.
                return
            else:
                relation_data["word"] = other
                relation_data["gloss"] = other_gloss
            by_headword.setdefault(headword, {}).setdefault(corpus_relation, []).append(relation_data)

        if relation == "homonym" and word_a == word_b:
            for gloss in dict.fromkeys(gloss for gloss in (gloss_a, gloss_b) if gloss):
                append(word_a, word_a, gloss)
            continue
        if word_a == word_b:
            continue
        append(word_a, word_b, gloss_b)
        append(word_b, word_a, gloss_a)
    return by_headword


def _relation_source_label(relation: dict[str, Any], item: str) -> str:
    """Record pair-level provenance in the existing rendered ``source`` field."""
    source = normalize_academic_label(str(relation.get("source") or ""))
    # A relation with no/blank source must not render a leading-colon label.
    label = f"{source}: {relation['pattern']} → {item}" if source else f"{relation['pattern']} → {item}"
    if relation.get("direction"):
        label += " (reciprocal)"
    # The internal verification diagnostic is not learner source evidence.
    return label


def _safe_relation_for_merge(relation: dict[str, Any]) -> dict[str, Any] | None:
    """Keep allowed source clauses of a pointer without publishing gate diagnostics."""
    safe = {key: value for key, value in relation.items() if key != "gate"}
    source = str(safe.get("source") or "")
    if source:
        clauses = [re.sub(r"\s*\[gate: [^\]]*\]", "", part).strip() for part in source.split(" + ")]
        allowed = [part for part in clauses if part and not cites_soviet_dictionary_outside_context(part)]
        if not allowed:
            return None
        safe["source"] = " + ".join(allowed)
    if cites_soviet_dictionary_outside_context(safe.get("source_url")):
        safe.pop("source_url", None)
    if cites_soviet_dictionary_outside_context(safe):
        return None
    return safe


def _append_relation_source_urls(
    merged: dict[str, Any],
    source_urls: list[str],
    relation: dict[str, Any],
) -> None:
    raw = str(relation.get("source_url") or "").strip()
    if not raw:
        return
    official, mirrors = remap_url_list([raw])
    source_urls.extend(url for url in official if url not in source_urls)
    if mirrors:
        mirror_urls = [str(url) for url in merged.get("mirror_source_urls", []) if str(url).strip()]
        mirror_urls.extend(url for url in mirrors if url not in mirror_urls)
        merged["mirror_source_urls"] = list(dict.fromkeys(mirror_urls))


def _merge_synonym_relations(
    existing: dict[str, Any] | None,
    relations: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Merge the two precision-ordered synonym veins into the rendered schema."""
    merged = dict(existing or {})
    items = [str(item) for item in merged.get("items", []) if str(item).strip()]
    seen = {key for item in items if (key := _canonical_synonym_term(_base_word(item))) is not None}
    source_urls = [str(url) for url in merged.get("source_urls", []) if str(url).strip()]
    source_labels: list[str] = []
    additions = 0

    for relation in sorted(relations, key=lambda item: int(item.get("vein") or 99)):
        item = _canonical_synonym_term(relation.get("item"))
        if not item:
            continue
        item_was_present = item in seen
        if not item_was_present:
            if additions >= _SYNONYM_ADDITION_CAP:
                continue
            seen.add(item)
            items.append(item)
            additions += 1
        label = _relation_source_label(relation, item)
        if label not in source_labels:
            source_labels.append(label)
        if relation.get("source_url") and relation["source_url"] not in source_urls:
            _append_relation_source_urls(merged, source_urls, relation)

    if not items:
        return None
    if source_labels:
        original = str(merged.get("source") or "").strip()
        merged["source"] = " + ".join(part for part in (original, *source_labels) if part)
    elif not merged.get("source"):
        merged["source"] = ""
    merged["items"] = items
    if source_urls:
        merged["source_urls"] = list(dict.fromkeys(source_urls))
    else:
        merged.pop("source_urls", None)
    return merged


def _merge_antonym_relations(
    existing: dict[str, Any] | None,
    relations: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Merge VESUM-gated antonym pointers into the rendered section schema."""
    merged = dict(existing or {})
    items = [str(item) for item in merged.get("items", []) if str(item).strip()]
    seen = {key for item in items if (key := _canonical_synonym_term(_base_word(item))) is not None}
    source_urls = [str(url) for url in merged.get("source_urls", []) if str(url).strip()]
    source_labels: list[str] = []
    additions = 0

    for relation in sorted(relations, key=lambda item: int(item.get("vein") or 99)):
        item = _canonical_synonym_term(relation.get("item"))
        if not item:
            continue
        item_was_present = item in seen
        if not item_was_present:
            if additions >= _ANTONYM_ADDITION_CAP:
                continue
            seen.add(item)
            items.append(item)
            additions += 1
        label = _relation_source_label(relation, item)
        if label not in source_labels:
            source_labels.append(label)
        if relation.get("source_url") and relation["source_url"] not in source_urls:
            _append_relation_source_urls(merged, source_urls, relation)

    if not items:
        return None
    if source_labels:
        original = str(merged.get("source") or "").strip()
        merged["source"] = " + ".join(part for part in (original, *source_labels) if part)
    elif not merged.get("source"):
        merged["source"] = ""
    merged["items"] = items
    if source_urls:
        merged["source_urls"] = list(dict.fromkeys(source_urls))
    else:
        merged.pop("source_urls", None)
    return merged


def _are_glosses_similar(g1: str, g2: str) -> bool:
    """Compare two glosses using case-insensitive SequenceMatcher ratio on normalized text and content token Jaccard similarity."""

    def clean(s: str) -> str:
        s = _strip_stress(s).lower()
        # Keep only alphanumeric characters and spaces
        s = "".join(c for c in s if c.isalnum() or c.isspace())
        return " ".join(s.split())

    c1 = clean(g1)
    c2 = clean(g2)
    if not c1 or not c2:
        return False
    if c1 == c2:
        return True

    # Check SequenceMatcher ratio
    from difflib import SequenceMatcher

    ratio = SequenceMatcher(None, c1, c2).ratio()
    if ratio < 0.85:
        return False

    # Check content-token Jaccard similarity
    # A small UA stopword set to be subtracted (grammatical particles, prepositions, conjunctions)
    # Structural words like 'сімейства', 'частина' stay (are NOT in this stopword set).
    ua_stopwords = {
        "і",
        "та",
        "й",
        "у",
        "в",
        "на",
        "за",
        "з",
        "із",
        "зі",
        "до",
        "для",
        "про",
        "без",
        "від",
        "через",
        "під",
        "над",
        "перед",
        "по",
        "при",
        "як",
        "що",
        "це",
        "о",
        "об",
        "а",
        "але",
        "чи",
        "бо",
    }

    t1 = set(c1.split()) - ua_stopwords
    t2 = set(c2.split()) - ua_stopwords

    jaccard = 0.0 if not t1 or not t2 else len(t1 & t2) / len(t1 | t2)
    return jaccard >= 0.5


def _merge_homonym_relations(
    existing: dict[str, Any] | None,
    relations: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Merge numbered and explicitly glossed corpus homonym relations."""
    # Note: 'existing' is always None in practice, so the seeding loop is omitted.
    merged = dict(existing or {})
    items: list[dict[str, Any]] = []
    seen: set[tuple[str, int | None, str]] = set()

    source_urls = [str(url) for url in merged.get("source_urls", []) if str(url).strip()]
    source_labels: list[str] = []
    additions = 0

    def relation_order(item: dict[str, Any]) -> tuple[int, int, str, str]:
        try:
            raw_number = item.get("homonym_no")
            number = int(raw_number) if raw_number is not None else 0
        except (TypeError, ValueError):
            number = 0
        try:
            vein = int(item.get("vein") or 99)
        except (TypeError, ValueError):
            vein = 99
        return (
            vein,
            number,
            str(item.get("gloss") or ""),
            str(item.get("source") or ""),
        )

    for relation in sorted(relations, key=relation_order):
        word = _canonical_synonym_term(relation.get("word"))
        try:
            raw_number = relation.get("homonym_no")
            number = int(raw_number) if raw_number is not None else None
        except (TypeError, ValueError):
            number = None
        gloss = str(relation.get("gloss") or "").strip()
        pos = str(relation.get("pos") or "").strip()
        if not word or not gloss or (number is not None and (number < 1 or not pos)) or (number is None and pos):
            continue
        key = (word, number, gloss)

        # Check if we have already seen a similar gloss for this homonym word
        is_duplicate = False
        for seen_word, _, seen_gloss in seen:
            if seen_word == word and _are_glosses_similar(seen_gloss, gloss):
                is_duplicate = True
                break

        if not is_duplicate:
            if additions >= _HOMONYM_ADDITION_CAP:
                continue
            seen.add(key)
            item = {"word": word, "gloss": gloss}
            if number is not None:
                item["homonym_no"] = number
                item["pos"] = pos
            if relation.get("pattern") == "corpus relation pair":
                item["source"] = normalize_academic_label(str(relation.get("source") or ""))
            items.append(item)
            additions += 1

            label = (
                _relation_source_label(relation, word)
                if relation.get("pattern") == "corpus relation pair"
                else f"{relation['source']}: numbered homonym headwords"
            )
            if label not in source_labels:
                source_labels.append(label)
            if relation.get("source_url") and relation["source_url"] not in source_urls:
                _append_relation_source_urls(merged, source_urls, relation)

    if not items:
        return None
    if source_labels:
        original = str(merged.get("source") or "").strip()
        merged["source"] = " + ".join(part for part in (original, *source_labels) if part)
    elif not merged.get("source"):
        merged["source"] = ""
    merged["items"] = items
    if source_urls:
        merged["source_urls"] = list(dict.fromkeys(source_urls))
    else:
        merged.pop("source_urls", None)
    return merged


def _paronym_relation_source_label(relation: dict[str, Any]) -> str:
    """Record paronym provenance without conflating it with a distinction."""
    exam_provenance = str(relation.get("exam_provenance") or "").strip()
    if exam_provenance:
        return exam_provenance
    return f"{relation['source']}: {relation['pattern']}"


def _merge_paronym_relations(
    existing: dict[str, Any] | None,
    relations: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Merge ordered paronym pairs into the distinction-bearing rendered schema."""
    merged = dict(existing or {})
    items: list[dict[str, Any]] = []
    item_indexes: dict[str, int] = {}
    for raw_item in merged.get("items", []):
        if not isinstance(raw_item, dict):
            continue
        word = _canonical_synonym_term(raw_item.get("word"))
        if not word or word in item_indexes:
            continue
        item: dict[str, Any] = {"word": word}
        distinction = str(raw_item.get("distinction") or "").strip()
        if distinction:
            item["distinction"] = distinction
        provenance = raw_item.get("exam_provenance", [])
        if isinstance(provenance, str):
            provenance = [provenance]
        if isinstance(provenance, list):
            values = [str(value).strip() for value in provenance if str(value).strip()]
            if values:
                item["exam_provenance"] = list(dict.fromkeys(values))
        item_indexes[word] = len(items)
        items.append(item)

    source_urls = [str(url) for url in merged.get("source_urls", []) if str(url).strip()]
    source_labels: list[str] = []
    additions = 0
    for relation in sorted(
        relations,
        key=lambda item: (int(item.get("vein") or 99), str(item.get("word") or "")),
    ):
        word = _canonical_synonym_term(relation.get("word"))
        if not word:
            continue
        index = item_indexes.get(word)
        if index is None:
            if additions >= _PARONYM_ADDITION_CAP:
                continue
            index = len(items)
            item_indexes[word] = index
            items.append({"word": word})
            additions += 1
        item = items[index]
        distinction = str(relation.get("distinction") or "").strip()
        if distinction and not item.get("distinction"):
            item["distinction"] = distinction
        exam_provenance = str(relation.get("exam_provenance") or "").strip()
        if exam_provenance:
            values = item.setdefault("exam_provenance", [])
            if exam_provenance not in values:
                values.append(exam_provenance)
        label = _paronym_relation_source_label(relation)
        if label not in source_labels:
            source_labels.append(label)
        if relation.get("source_url") and relation["source_url"] not in source_urls:
            _append_relation_source_urls(merged, source_urls, relation)

    if not items:
        return None
    if source_labels:
        original = str(merged.get("source") or "").strip()
        merged["source"] = " + ".join(part for part in (original, *source_labels) if part)
    elif not merged.get("source"):
        merged["source"] = ""
    merged["items"] = items
    if source_urls:
        merged["source_urls"] = list(dict.fromkeys(source_urls))
    else:
        merged.pop("source_urls", None)
    return merged


def _lookup_key(value: str) -> str:
    """Match Goroh headwords without stress marks or apostrophe variants."""
    normalized = unicodedata.normalize("NFKD", clean_html_entities(str(value or "")))
    normalized = _STRESS_MARK_RE.sub("", normalized)
    normalized = unicodedata.normalize("NFC", normalized)
    normalized = normalized.replace("`", "'").replace("’", "'").replace("ʼ", "'")
    return re.sub(r"\s+", " ", normalized).strip().casefold()


def _etymology_lookup_variants(lemma: str) -> list[str]:
    variants = [lemma.strip(), _lookup_key(lemma)]
    variants.extend(_split_lemma_variants(lemma))
    for variant in list(variants):
        key = _lookup_key(variant)
        if not key or _has_whitespace(key):
            continue
        variants.extend(get_apostrophe_variants(key))
        if key.startswith("в") and len(key) > 2:
            variants.append("у" + key[1:])
        if key.startswith("у") and len(key) > 2:
            variants.append("в" + key[1:])
    seen: set[str] = set()
    return [v for v in variants if v and not (v.casefold() in seen or seen.add(v.casefold()))]


def _append_unique_candidate(out: list[str], seen: set[str], candidate: str, original: str) -> None:
    key = _lookup_key(candidate)
    if not key or key == original or key in seen or _has_whitespace(key):
        return
    seen.add(key)
    out.append(key)


def _direct_etymology_base_candidates(word: str) -> list[str]:
    candidates: list[str] = []
    key = _lookup_key(word)
    if not key:
        return candidates
    candidates.extend(_DERIVATIONAL_ETYMOLOGY_BASES.get(key, ()))
    candidates.extend(_ORDINAL_ETYMOLOGY_BASES.get(key, ()))

    if key.endswith(("ся", "сь")) and len(key) > 4:
        candidates.append(key[:-2])
    if key.endswith("е") and len(key) > 3:
        candidates.append(f"{key[:-1]}ий")
    if key.endswith("о") and len(key) > 3:
        stem = key[:-1]
        candidates.append(f"{stem}ий")
        if stem.endswith("н"):
            candidates.append(f"{stem}ій")
    for prefix in ("пере", "від", "над", "під", "при", "роз", "без", "по", "за", "до", "ви", "з", "в", "у"):
        if key.startswith(prefix) and len(key) > len(prefix) + 3:
            candidates.append(key[len(prefix) :])
            break
    if key.endswith("ати") and len(key) > 5:
        candidates.append(key[:-3])
    if key.endswith("ити") and len(key) > 5:
        candidates.append(key[:-3])
    return candidates


def _has_whitespace(value: str) -> bool:
    return bool(re.search(r"\s", str(value or "").strip()))


def _missing_table(exc: sqlite3.OperationalError) -> bool:
    return "no such table" in str(exc).casefold()


def _load_kaikki_lookup(path: Path | None = None) -> dict[str, dict[str, Any]]:
    """Load the compact Kaikki lookup, requiring the published artifact by default.

    Prefer the immutable kaikki side DB when ``LEXICON_KAIKKI_SIDE_DB`` is set
    (runner PR1) — workers never reparse the global JSON file.
    """
    side = os.environ.get("LEXICON_KAIKKI_SIDE_DB", "").strip()
    if side:
        from scripts.lexicon.runner.side_db import KaikkiSideDb

        return KaikkiSideDb(Path(side)).as_mapping_proxy()  # type: ignore[return-value]
    source = path if path is not None else artifact_path("lexicon_kaikki", "lexicon/kaikki_uk_lookup.json")
    data = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Kaikki lookup must be a JSON object: {source}")
    return data


def _kaikki_row(lookup: dict[str, dict[str, Any]], lemma: str) -> dict[str, Any] | None:
    if not lookup or _has_whitespace(lemma):
        return None
    for variant in _etymology_lookup_variants(lemma):
        row = lookup.get(kaikki_lookup_key(variant))
        if isinstance(row, dict):
            return row
    return None


def _kaikki_pronunciation(lookup: dict[str, dict[str, Any]], lemma: str) -> dict[str, str] | None:
    row = _kaikki_row(lookup, lemma)
    if not row:
        return None
    ipa_values = row.get("ipa")
    if not isinstance(ipa_values, list):
        return None
    for value in ipa_values:
        ipa = clean_html_entities(str(value or "")).strip()
        if ipa:
            return {"ipa": ipa, "source": KAIKKI_SOURCE}
    return None


def _ipa_stressed_syllable_index(ipa: str) -> int | None:
    primary = _IPA_PRIMARY_STRESS_RE.search(ipa)
    if not primary:
        return None
    before_stress = _IPA_STRESS_RE.sub("", ipa[: primary.start()])
    cleaned = _IPA_NON_SYLLABIC_MARK_RE.sub("", before_stress)
    return len(_IPA_VOWEL_RE.findall(cleaned))


def _stress_lemma_vowel(lemma: str, stressed_syllable_index: int) -> str:
    clean = _strip_stress(lemma).strip()
    if not clean or _has_whitespace(clean) or not _UKRAINIAN_WORD_RE.fullmatch(clean):
        return ""
    vowel_positions = [index for index, char in enumerate(clean) if char in _UKRAINIAN_VOWELS]
    if not vowel_positions or stressed_syllable_index >= len(vowel_positions):
        return ""
    position = vowel_positions[stressed_syllable_index]
    return clean[: position + 1] + "\u0301" + clean[position + 1 :]


def _kaikki_stress(lookup: dict[str, dict[str, Any]], lemma: str) -> dict[str, str] | None:
    row = _kaikki_row(lookup, lemma)
    if not row:
        return None
    ipa_values = row.get("ipa")
    if not isinstance(ipa_values, list):
        return None
    clean = _strip_stress(lemma).strip()
    vowel_count = _count_vowels(clean)
    if vowel_count < 1:
        return None
    for value in ipa_values:
        ipa = clean_html_entities(str(value or "")).strip()
        if not ipa:
            continue
        ipa_without_stress = _IPA_STRESS_RE.sub("", _IPA_NON_SYLLABIC_MARK_RE.sub("", ipa))
        ipa_vowel_count = len(_IPA_VOWEL_RE.findall(ipa_without_stress))
        if ipa_vowel_count != vowel_count:
            continue
        stressed_syllable_index = _ipa_stressed_syllable_index(ipa)
        if stressed_syllable_index is None and vowel_count == 1:
            stressed_syllable_index = 0
        if stressed_syllable_index is None:
            continue
        form = _stress_lemma_vowel(clean, stressed_syllable_index)
        if form and _strip_stress(form).casefold() == clean.casefold():
            return {"form": form, "source": KAIKKI_SOURCE, "ipa": ipa}
    return None


def _kaikki_meaning(lookup: dict[str, dict[str, Any]], lemma: str) -> dict[str, object] | None:
    row = _kaikki_row(lookup, lemma)
    if not row:
        return None
    glosses = row.get("glosses")
    if not isinstance(glosses, list):
        return None
    definitions: list[str] = []
    seen: set[str] = set()
    for gloss in glosses:
        text = re.sub(r"\s+", " ", clean_html_entities(str(gloss or "")).strip())
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        definitions.append(_truncate_text(text, 600))
    if not definitions:
        return None
    return {
        "definitions": definitions[:6],
        "source": KAIKKI_SOURCE,
        "note": "English Wiktionary gloss fallback; direct per-lemma row.",
    }


def _kaikki_etymology_text_is_usable(text: str) -> bool:
    if not text:
        return False
    return not _KAIKKI_GARBLED_ETYMOLOGY_RE.search(text)


# Decolonization guard (#M-13 / .claude/rules/ukrainian-linguistics.md §1,§6): a Ukrainian etymology
# must never be framed via Russian/Belarusian comparison. "Old East Slavic" / "East Slavic" are the
# correct decolonized terms and contain neither marker, so they pass; a "Compare Russian …" /
# "Belarusian …" Kaikki etymology is rejected (section falls to honestly `uncovered`) rather than
# surfaced with imperial framing.
_KAIKKI_IMPERIAL_COMPARISON_RE = re.compile(
    # English base country names, adjectives, and plurals (Russia/Russian/Russians, Belarus/…),
    r"\b(Russia|Russian|Russians|Belarus|Belarusian|Belarusians|Belorussia|Belorussian|Byelorussia|Byelorussian)\b"
    # plus embedded Cyrillic imperial references (Kaikki etymology prose often embeds them, e.g.
    # рф → "Російська Федерація"). Word-anchored (\b) so it does NOT false-positive on Амвросій
    # (Ambrose) or on legitimate Moscow-referent words (москва/москвич), which carry honest
    # compositional etymologies rather than imperial framing of a Ukrainian concept.
    r"|\b(росі[яюїє]|російськ|росіян|малоросі|рф|білорус)",
    re.IGNORECASE,
)


# Ukrainian dictionary prose marks stress with combining acute/grave (Малоро́сія, Росі́я). Strip only
# those before the imperial-comparison match so accented Cyrillic still matches; the precomposed
# letters ї/й (U+0457/U+0439) are untouched — only U+0301/U+0300 are removed.
_KAIKKI_STRESS_MARKS = str.maketrans("", "", "́̀")  # combining acute + grave (stress)


def _kaikki_etymology_is_decolonized(text: str) -> bool:
    return not _KAIKKI_IMPERIAL_COMPARISON_RE.search(text.translate(_KAIKKI_STRESS_MARKS))


def _kaikki_etymology(lookup: dict[str, dict[str, Any]], lemma: str) -> dict | None:
    row = _kaikki_row(lookup, lemma)
    if not row:
        return None
    raw = clean_html_entities(str(row.get("etymology_text") or "").strip())
    # No mid-word hard slice; soft-cap only when extremely long (#6437).
    text = raw if len(raw) <= 4000 else _truncate_text(raw, 4000)
    if not _kaikki_etymology_text_is_usable(text):
        return None
    if not _kaikki_etymology_is_decolonized(text):
        return None
    return {"text": text, "source": KAIKKI_SOURCE}


def _kaikki_translation(lookup: dict[str, dict[str, Any]], lemma: str) -> dict[str, object] | None:
    """English translation glosses from Wiktionary/kaikki (§11 fallback after dmklinger).

    Form-of / misspelling / spelling-variant meta-glosses are already dropped at
    build time (`build_kaikki_lookup.extract_glosses`), so these are real translations.
    """
    row = _kaikki_row(lookup, lemma)
    if not row:
        return None
    glosses = row.get("glosses")
    if not isinstance(glosses, list):
        return None
    english: list[str] = []
    seen: set[str] = set()
    for gloss in glosses:
        text = clean_html_entities(str(gloss or "")).strip()
        if not text:
            continue
        key = text.casefold()
        if key not in seen:
            seen.add(key)
            english.append(text)
    if not english:
        return None
    return {"en": english[:6], "source": KAIKKI_SOURCE}


def _mphdict_etymology(lemma: str) -> dict[str, Any] | None:
    """Adapt the rich mphdict root query to the compact Atlas etymology block."""
    result = mphdict_etymology(lemma)
    if not result:
        return None
    roots = result.get("roots")
    if not isinstance(roots, list) or not roots:
        return None
    root = roots[0]
    if not isinstance(root, dict):
        return None
    citation = root.get("citation")
    citation_display = citation.get("display") if isinstance(citation, dict) else ""
    source = ESUM_LABEL
    if citation_display:
        source = f"{source}, {citation_display}"
    etymons = root.get("etymons")
    headword = ""
    etymon_count = 0
    if isinstance(etymons, list):
        etymon_count = len(etymons)
        for etymon in etymons:
            if isinstance(etymon, dict) and etymon.get("is_head"):
                headword = str(etymon.get("stressed") or etymon.get("lemma") or "").strip()
                break
    match = root.get("match")
    direct_headword = isinstance(match, dict) and bool(match.get("is_direct_headword"))
    article_kind = "Стаття ЕСУМ" if direct_headword else "Зіставлення у статті ЕСУМ"
    label = f"{article_kind}: {headword or lemma}; етимонів: {etymon_count}."
    return {
        "text": label,
        "source": source,
        "mphdict_root": {
            "id": root.get("id"),
            "match": root.get("match"),
            "citation": citation,
            "bibliography": root.get("bibliography", []),
        },
    }


def _with_base_etymology_label(etymology: dict, base_form: str) -> dict:
    labeled = dict(etymology)
    source = str(labeled.get("source") or "").strip()
    label = f"etymology of base form {base_form}"
    labeled["source"] = f"{source} ({label})" if source else label
    return labeled


def _etymology_text_is_displayable(text: str) -> bool:
    """Reject OCR-amputated / mid-token ESUM stubs (e.g. «свіжа во-»)."""
    cleaned = clean_html_entities(str(text or "")).strip()
    if len(cleaned) < 8:
        return False
    # Trailing hyphen / dash with no closing quote → cut mid-word.
    if re.search(r"[-–—]\s*$", cleaned):
        return False
    # Unbalanced guillemets / quotes often mark cut dictionary lines.
    return cleaned.count("«") == cleaned.count("»")


def _etymology(
    conn: SQLiteConnection, lemma: str, kaikki_lookup: dict[str, dict[str, Any]] | None = None
) -> dict | None:
    """ЕСУМ etymology from offline mphdict (primary, authoritative); falls back to a decolonized,
    source-marked Kaikki/Wiktionary etymology for lemmas mphdict lacks (Option C, #5263). The Горох
    mirror and the legacy ЕСУМ FTS table stay OFF (mirror labels banned; ЕСУМ redundant with mphdict)."""
    lookup_word = _lookup_key(_base_lemma(lemma))
    if lookup_word in _COMPOSITIONAL_ETYMOLOGY_EXCLUSIONS:
        return None
    primary = _mphdict_etymology(lemma)
    if primary and _etymology_text_is_displayable(str(primary.get("text") or "")):
        return primary
    fallback = _kaikki_etymology(kaikki_lookup or {}, lemma)
    if fallback and _etymology_text_is_displayable(str(fallback.get("text") or "")):
        return fallback
    return None


_GRAC_FREQUENCY_CACHE_DATA: dict[str, Any] | None = None
_GRAC_FREQUENCY_CACHE_DIRTY = False
_CEFR_ESTIMATE_LEVEL_BY_KEY: dict[str, dict[str, Any]] = {}


def _puls_cefr(conn: SQLiteConnection, lemma: str) -> dict[str, str] | None:
    for variant in _split_lemma_variants(lemma):
        try:
            row = conn.execute(
                "SELECT level, pos, text FROM puls_cefr WHERE word = ? COLLATE NOCASE AND level != '' LIMIT 1",
                (variant,),
            ).fetchone()
        except sqlite3.OperationalError as exc:
            if _missing_table(exc):
                return None
            raise
        if row and row[0]:
            block = {"level": str(row[0]).strip().upper(), "source": _CEFR_SOURCE}
            if row[1]:
                block["pos"] = clean_html_entities(str(row[1]).strip())
            if row[2]:
                block["text"] = clean_html_entities(str(row[2]).strip())
            return block
    return None


def _load_grac_frequency_cache(path: Path | None = None) -> dict[str, Any]:
    global _GRAC_FREQUENCY_CACHE_DATA
    path = path or GRAC_FREQUENCY_CACHE
    if _GRAC_FREQUENCY_CACHE_DATA is not None:
        return _GRAC_FREQUENCY_CACHE_DATA
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    _GRAC_FREQUENCY_CACHE_DATA = data if isinstance(data, dict) else {}
    return _GRAC_FREQUENCY_CACHE_DATA


def _write_grac_frequency_cache(path: Path | None = None) -> None:
    global _GRAC_FREQUENCY_CACHE_DIRTY
    path = path or GRAC_FREQUENCY_CACHE
    if not _GRAC_FREQUENCY_CACHE_DIRTY or _GRAC_FREQUENCY_CACHE_DATA is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_GRAC_FREQUENCY_CACHE_DATA, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _GRAC_FREQUENCY_CACHE_DIRTY = False


def _grac_lookup_key(lemma: str) -> str:
    return _strip_stress(_base_lemma(lemma)).strip()


def _grac_word_candidates(word: str) -> list[str]:
    candidates: list[str] = []
    for variant in get_apostrophe_variants(word):
        candidates.append(variant)
        candidates.append(variant.casefold())
    seen: set[str] = set()
    return [c for c in candidates if c and not (c in seen or seen.add(c))]


def _fetch_grac_frequency_batch(words: list[str]) -> dict[str, dict[str, Any] | None]:
    if _phase1_offline_mode():
        return {word: None for word in words}

    candidates_by_word = {word: _grac_word_candidates(word) for word in words}
    candidate_to_words: dict[str, list[str]] = {}
    for word, candidates in candidates_by_word.items():
        for candidate in candidates:
            candidate_to_words.setdefault(candidate, []).append(word)
    if not candidate_to_words:
        return {word: None for word in words}

    pattern = "^(?:" + "|".join(re.escape(candidate) for candidate in candidate_to_words) + ")$"
    try:
        response = requests.get(
            _GRAC_WORDLIST_URL,
            params={
                "corpname": _GRAC_CORPUS,
                "wlattr": "word",
                "wlpat": pattern,
                "wlminfreq": 1,
                "wlmaxitems": max(10, len(candidate_to_words) + 10),
                "format": "json",
            },
            headers={"User-Agent": _SLOVNYK_USER_AGENT},
            timeout=30,
        )
        response.raise_for_status()
        items = response.json().get("Items", [])
    except (requests.RequestException, ValueError):
        return {word: None for word in words}

    best_by_word: dict[str, dict[str, Any] | None] = {word: None for word in words}
    for item in items:
        form = str(item.get("str") or "")
        freq = int(item.get("frq") or 0)
        rel_freq = float(item.get("relfreq") or 0.0)
        for word in candidate_to_words.get(form, []):
            current = best_by_word[word]
            if not current or rel_freq > float(current.get("rel_freq") or 0.0):
                best_by_word[word] = {"word": form, "freq": freq, "rel_freq": rel_freq}
    return best_by_word


def _ensure_grac_frequency_cache(words: list[str]) -> None:
    global _GRAC_FREQUENCY_CACHE_DIRTY
    cache = _load_grac_frequency_cache()
    missing = [word for word in words if word not in cache]
    if _phase1_offline_mode():
        return

    for start in range(0, len(missing), _GRAC_BATCH_SIZE):
        batch = missing[start : start + _GRAC_BATCH_SIZE]
        results = _fetch_grac_frequency_batch(batch)
        for word in batch:
            cache[word] = results.get(word)
        _GRAC_FREQUENCY_CACHE_DIRTY = True
        _write_grac_frequency_cache()


def _prepare_cefr_estimates(conn: SQLiteConnection, manifest: dict[str, Any]) -> None:
    """Prepare labelled CEFR estimates from GRAC frequency for non-PULS lemmas.

    Mapping rationale: estimates use GRAC relative-frequency quantiles within the
    current Atlas lemmas that lack PULS. Top 20% -> A1, then A2/B1/B2, and the
    lowest positive-frequency 20% -> C1. This keeps very common words out of
    advanced bands without pretending the estimate is authoritative.
    """
    _CEFR_ESTIMATE_LEVEL_BY_KEY.clear()
    words: list[str] = []
    for entry in manifest.get("entries", []):
        lemma = str(entry.get("lemma") or "")
        word = _grac_lookup_key(lemma)
        if not word or _has_whitespace(word) or not _UKRAINIAN_WORD_RE.fullmatch(word):
            continue
        if _puls_cefr(conn, lemma):
            continue
        words.append(word)

    unique_words = sorted(set(words), key=str.casefold)
    _ensure_grac_frequency_cache(unique_words)
    cache = _load_grac_frequency_cache()
    scored: list[tuple[str, float, int, str]] = []
    for word in unique_words:
        row = cache.get(word)
        if not isinstance(row, dict):
            continue
        rel_freq = float(row.get("rel_freq") or 0.0)
        freq = int(row.get("freq") or 0)
        if rel_freq <= 0.0 or freq <= 0:
            continue
        scored.append((word, rel_freq, freq, str(row.get("word") or word)))

    scored.sort(key=lambda item: (-item[1], item[0].casefold()))
    total = len(scored)
    if not total:
        return
    bands = ("A1", "A2", "B1", "B2", "C1")
    for index, (word, rel_freq, freq, grac_word) in enumerate(scored):
        band_index = min(4, int(index * len(bands) / total))
        _CEFR_ESTIMATE_LEVEL_BY_KEY[word] = {
            "level": bands[band_index],
            "rel_freq": rel_freq,
            "freq": freq,
            "grac_word": grac_word,
            "rank": index + 1,
            "total": total,
        }


def _estimated_cefr(lemma: str) -> dict[str, str] | None:
    word = _grac_lookup_key(lemma)
    estimate = _CEFR_ESTIMATE_LEVEL_BY_KEY.get(word)
    if not estimate:
        return None
    level = str(estimate["level"])
    rel_freq = float(estimate["rel_freq"])
    rank = int(estimate["rank"])
    total = int(estimate["total"])
    return {
        "level": level,
        "source": _CEFR_ESTIMATED_SOURCE,
        "text": f"{level} (орієнтовно / estimated; GRAC {rel_freq:.2f}/million, rank {rank}/{total})",
    }


def _cefr(conn: SQLiteConnection, lemma: str) -> dict[str, str] | None:
    return _puls_cefr(conn, lemma) or _estimated_cefr(lemma)


def _parse_translations(raw: object) -> list[str]:
    """Parse a dmklinger `translations` cell (JSON array of English gloss strings)."""
    if not raw:
        return []
    try:
        data = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    out: list[str] = []
    for item in data:
        text = re.sub(r"\s+", " ", clean_html_entities(str(item)).strip())
        text = _clean_translation_gloss(text)
        if text:
            out.append(text)
    return out


_BALLA_REVERSE_INDEX: dict[int, dict[str, list[tuple[str, str | None]]]] = {}
# Runner PR1: immutable side-DB handles replace whole-table Python indexes.
_BALLA_SIDE_DB: Any = None
_DMKLINGER_SIDE_DB: Any = None


def _install_balla_side_db(side_db: Any | None) -> None:
    """Install a Balla reverse side-DB for this process (no whole-table dict)."""
    global _BALLA_SIDE_DB
    _BALLA_SIDE_DB = side_db


def _install_dmklinger_side_db(side_db: Any | None) -> None:
    """Install a dmklinger side-DB for this process (no whole-table dict)."""
    global _DMKLINGER_SIDE_DB, _DMKLINGER_INDEX
    _DMKLINGER_SIDE_DB = side_db
    _DMKLINGER_INDEX = None  # force side-DB path / reload


def _balla_reverse_headword(word: object) -> str | None:
    headword = re.sub(r"\s+", " ", clean_html_entities(str(word or "")).strip()).casefold()
    if not headword or "~" in headword:
        return None
    if not _BALLA_REVERSE_HEADWORD_RE.fullmatch(headword):
        return None
    return headword


def _balla_reverse_definition_segments(definition: object) -> list[str]:
    text = clean_html_entities(str(definition or ""))
    text = re.sub(r"\([^)]*\)", " ", text)
    segments: list[str] = []
    for segment in re.split(r"\[m\d+\]|\d+\)|[;,]", text):
        cleaned = _BALLA_REVERSE_LEADING_LABEL_RE.sub("", segment).strip()
        if not cleaned or "—" in cleaned or "~" in cleaned or _LATIN_RE.search(cleaned):
            continue
        segments.append(cleaned)
    return segments


def _balla_reverse_candidate_keys(token: str) -> list[tuple[str, str | None]]:
    key = _lookup_key(token)
    if len(key) < 3 or key in _BALLA_REVERSE_STOP_TOKENS:
        return []
    analyses = _vesum_word_analyses(token)
    if not analyses:
        return [(key, None)]
    out: list[tuple[str, str | None]] = []
    seen: set[tuple[str, str | None]] = set()
    for lemma, pos in analyses:
        lemma_key = _lookup_key(lemma)
        if len(lemma_key) < 3 or lemma_key in _BALLA_REVERSE_STOP_TOKENS:
            continue
        item = (lemma_key, pos or None)
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def _load_balla_reverse_index(conn: SQLiteConnection) -> dict[str, list[tuple[str, str | None]]]:
    """Legacy whole-table index. Prefer :func:`_install_balla_side_db` (runner PR1).

    When a side DB is installed, this returns an empty dict and callers must use
    :func:`_balla_reverse_lookup` instead (see ``_balla_reverse_translation``).
    """
    if _BALLA_SIDE_DB is not None:
        return {}
    cache_key = id(conn)
    cached = _BALLA_REVERSE_INDEX.get(cache_key)
    if cached is not None:
        return cached
    index: dict[str, list[tuple[str, str | None]]] = {}
    seen: set[tuple[str, str, str | None]] = set()
    try:
        # Bounded batches — never materialize the full table via fetchall.
        cursor = conn.execute("SELECT word, definition FROM balla_en_uk ORDER BY word")
        while True:
            rows = cursor.fetchmany(2000)
            if not rows:
                break
            for word, definition in rows:
                headword = _balla_reverse_headword(word)
                if not headword:
                    continue
                for segment in _balla_reverse_definition_segments(definition):
                    tokens = _BALLA_REVERSE_UKRAINIAN_TOKEN_RE.findall(segment)
                    if len(tokens) != 1:
                        continue
                    for key, pos in _balla_reverse_candidate_keys(tokens[0]):
                        seen_key = (key, headword, pos)
                        if seen_key in seen:
                            continue
                        seen.add(seen_key)
                        index.setdefault(key, []).append((headword, pos))
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            _BALLA_REVERSE_INDEX[cache_key] = {}
            return {}
        raise
    _BALLA_REVERSE_INDEX[cache_key] = index
    return index


def _balla_reverse_lookup(conn: SQLiteConnection, lemma_key: str) -> list[tuple[str, str | None]]:
    """Look up Balla reverse candidates without requiring a whole-table Python dict."""
    if _BALLA_SIDE_DB is not None:
        return list(_BALLA_SIDE_DB.lookup(lemma_key))
    return list(_load_balla_reverse_index(conn).get(lemma_key, []))


def _balla_reverse_hint_keys(gloss_hints: object) -> set[str]:
    if not isinstance(gloss_hints, set | list | tuple):
        return set()
    out: set[str] = set()
    for hint in gloss_hints:
        for part in _BALLA_REVERSE_HINT_SPLIT_RE.split(str(hint or "")):
            cleaned = clean_html_entities(part).strip().casefold()
            cleaned = re.sub(r"^(?:to|a|an|the)\s+", "", cleaned)
            cleaned = re.sub(r"\s+", " ", cleaned)
            if _BALLA_REVERSE_HEADWORD_RE.fullmatch(cleaned):
                out.add(cleaned)
    return out


def _surface_gloss_hints(entry: dict[str, Any]) -> set[str]:
    hints: set[str] = set()
    if isinstance(entry.get("gloss"), str) and entry["gloss"].strip():
        hints.add(str(entry["gloss"]))
    normalizations = entry.get("atlas_normalizations")
    if not isinstance(normalizations, list):
        return hints
    for normalization in normalizations:
        if not isinstance(normalization, dict):
            continue
        reason = str(normalization.get("reason") or "")
        pos_match = _BALLA_REVERSE_SOURCE_POS_RE.search(reason)
        source_pos = pos_match.group(1).casefold() if pos_match else ""
        if source_pos.startswith("noun"):
            continue
        hints.update(match.group(1) for match in _BALLA_REVERSE_SURFACE_GLOSS_RE.finditer(reason))
    return hints


def _balla_reverse_translation(
    conn: SQLiteConnection,
    lemma: str,
    *,
    entry_pos: object = None,
    gloss_hints: object = None,
) -> dict[str, object] | None:
    allowed_headwords = _balla_reverse_hint_keys(gloss_hints)
    if not allowed_headwords:
        return None
    target_pos = _MANIFEST_POS_TO_VESUM_POS.get(_lookup_key(str(entry_pos or "")))
    target_keys = {_lookup_key(variant) for variant in _split_lemma_variants(lemma)}
    target_keys = {key for key in target_keys if key}
    if not target_keys:
        return None

    english: list[str] = []
    seen: set[str] = set()
    for key in sorted(target_keys):
        for headword, vesum_pos in _balla_reverse_lookup(conn, key):
            if headword not in allowed_headwords:
                continue
            if target_pos and vesum_pos and vesum_pos != target_pos:
                continue
            if headword in seen:
                continue
            seen.add(headword)
            english.append(headword)
            if len(english) > _BALLA_REVERSE_MAX_HEADWORDS:
                return None
    if not english:
        return None
    return {
        "en": english,
        "source": _BALLA_REVERSE_SOURCE,
        "note": (
            "Reverse lookup from an exact Ukrainian token in Балла EN→UK, "
            "validated by the source learner gloss; skipped when ambiguous."
        ),
    }


_DMKLINGER_INDEX: dict[str, list[tuple[str, str]]] | None = None


def _dmklinger_key(word: str) -> str:
    """Normalize a word for dmklinger matching: strip stress marks + casefold.

    dmklinger_uk_en stores STRESSED headwords (e.g. `робо́та`, `бу́ти`) while
    manifest lemmas are unstressed — so an exact match misses ~93%. Both sides
    are reduced to a stress-free, casefolded key.
    """
    return _strip_stress(word).strip().casefold()


def _load_dmklinger_index(conn: SQLiteConnection) -> dict[str, list[tuple[str, str]]]:
    """Load dmklinger_uk_en once, keyed by stress-stripped/casefolded headword.

    Legacy whole-table path. Prefer :func:`_install_dmklinger_side_db` (runner PR1).
    """
    global _DMKLINGER_INDEX
    if _DMKLINGER_SIDE_DB is not None:
        return {}
    if _DMKLINGER_INDEX is not None:
        return _DMKLINGER_INDEX
    index: dict[str, list[tuple[str, str]]] = {}
    try:
        cursor = conn.execute("SELECT word, pos, translations FROM dmklinger_uk_en")
        while True:
            rows = cursor.fetchmany(2000)
            if not rows:
                break
            for word, pos, translations in rows:
                key = _dmklinger_key(str(word or ""))
                if key:
                    index.setdefault(key, []).append((pos, translations))
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            _DMKLINGER_INDEX = {}
            return _DMKLINGER_INDEX
        raise
    _DMKLINGER_INDEX = index
    return index


def _dmklinger_lookup(conn: SQLiteConnection, lemma_key: str) -> list[tuple[str, str]]:
    """Look up dmklinger rows without requiring a whole-table Python dict."""
    if _DMKLINGER_SIDE_DB is not None:
        return list(_DMKLINGER_SIDE_DB.lookup(lemma_key))
    return list(_load_dmklinger_index(conn).get(lemma_key, []))


_SLOVNYK_UKRENG_PREFIX_LABELS = {
    "ав",
    "анат",
    "архіт",
    "астр",
    "біол",
    "бот",
    "військ",
    "геогр",
    "геол",
    "г",
    "гірн",
    "грам",
    "діал",
    "див",
    "док",
    "ек",
    "ел",
    "жарт",
    "збірн",
    "зоол",
    "інформ",
    "іст",
    "комп",
    "кул",
    "лінгв",
    "мат",
    "мед",
    "мет",
    "мін",
    "мн",
    "мор",
    "муз",
    "недок",
    "невідм",
    "перен",
    "побут",
    "поет",
    "політ",
    "прийм",
    "род",
    "розм",
    "с",
    "спец",
    "спорт",
    "тех",
    "текст",
    "тж",
    "тк",
    "фіз",
    "фізіол",
    "філол",
    "філос",
    "хім",
    "церк",
    "відм",
    "в",
    "спол",
    "лит",
    # #6809: attested slovnyk.me ukreng label abbreviations that were missing
    # here. Each blocked an otherwise-extractable English gloss in the cached
    # 6323-slug missing-translation residual (e.g. «анчоус іхт. anchovy»,
    # «аршин заст. arshine», «ай! виг. oh!», «дрохва орн. bustard»,
    # «алібі невідм. юр. alibi», «інтерферон біохім. interferon»).
    "амер",
    "арт",
    "архт",
    "бакт",
    "безос",
    "біохім",
    "брит",
    "буд",
    "бух",
    "виг",
    "дит",
    "друк",
    "ент",
    "жив",
    "заст",
    "знев",
    "ірон",
    "іхт",
    "карт",
    "кін",
    "ком",
    "лог",
    "літ",
    "мисл",
    "міф",
    "мист",
    "опт",
    "орн",
    "пестл",
    "прикм",
    "преф",
    "пр",
    "присл",
    "рідк",
    "сад",
    "скороч",
    "театр",
    "уроч",
    "фарм",
    "фін",
    "вірш",
    "фон",
    "фот",
    "юр",
    "яд",
}


def _ukreng_strip_aspect_prefix(body: str) -> str:
    """Remove leading imperfective/perfective aspect pair(s) from ukreng body text."""
    return re.sub(
        r"^недок\.\s+.+?,\s+док\.\s+(?:\S+(?:,\s+\S+)*)?\s*",
        "",
        body,
        count=1,
        flags=re.IGNORECASE,
    )


def _ukreng_prefix_lemma_tokens(lemma: str) -> set[str]:
    return {_strip_stress(variant).casefold() for variant in _split_lemma_variants(lemma) if variant}


def _ukreng_prefix_is_label(prefix: str, *, lemma: str = "") -> bool:
    """Return True when Cyrillic text before the English gloss is label-only."""
    cleaned = re.sub(r"\([^)]*\)", " ", prefix)
    if "див." in cleaned.casefold():
        cleaned = re.sub(r"^.*?див\.\s*", " ", cleaned, count=1, flags=re.IGNORECASE)
        cleaned = re.sub(r"^[^—–-]+(?:[—–-]\s*)?", " ", cleaned, count=1)
    cleaned = re.sub(r"^в\s+спол\.\s+\S+(?:\s+як\s*)?", " ", cleaned, flags=re.IGNORECASE)
    words = re.findall(r"[А-Яа-яЄєІіЇїҐґ]+|\d+", cleaned.casefold())
    skip = _ukreng_prefix_lemma_tokens(lemma)
    words = [word for word in words if word not in skip]
    if not words:
        return True
    return all(word in _SLOVNYK_UKRENG_PREFIX_LABELS or word.isdigit() for word in words)


def _slovnyk_ukreng_body_chunks(body: str) -> list[str]:
    """Split ukreng body text into sense-sized chunks in deterministic order."""
    chunks: list[str] = []
    aspect_stripped = _ukreng_strip_aspect_prefix(body)
    for part in re.split(r";|\n", aspect_stripped):
        part = part.strip()
        if not part:
            continue
        for sense in re.split(r"(?<=\))\s*(?=\d+\))", part):
            sense = sense.strip()
            if sense:
                chunks.append(sense)
    return chunks


def _clean_ukreng_gloss(candidate: str) -> str | None:
    cleaned = clean_html_entities(candidate)
    cleaned = re.sub(r"\b(?:also|fig|figurative|literally|lit)\.?\b", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\(\s*(?:pl|sg|plural|singular)\.?\s*\)", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(' \t\r\n.,;:!?()[]{}«»"“”▪•–—·*~')
    cleaned = re.sub(r"^(?:to|a|an|the)\s+", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip(' \t\r\n.,;:!?()[]{}«»"“”▪•–—·*~')
    # A sense boundary the chunker cannot split on (no preceding ")" before the
    # next "2)") leaves the next sense's number glued to the gloss tail
    # («амброзія міф. ambrosia 2) бот. ragweed» -> "ambrosia 2"). Strip a
    # trailing standalone sense number; "vitamin B12"-style tokens keep their
    # digits because this requires whitespace before the number.
    cleaned = re.sub(r"\s+\d+$", "", cleaned)
    if not cleaned or not _LATIN_RE.search(cleaned) or re.search(r"[А-Яа-яЄєІіЇїҐґ]", cleaned):
        return None
    if len(cleaned.split()) > 5:
        return None
    return cleaned


def _slovnyk_ukreng_glosses(row: dict[str, Any], lemma: str, *, limit: int = 6) -> list[str]:
    text = str(row.get("text") or "")
    if not text:
        return []
    body = _SOURCE_TAIL_RE.sub("", _entry_text_without_headword(text, lemma, str(row.get("word") or "")))
    out: list[str] = []
    seen: set[str] = set()
    for chunk in _slovnyk_ukreng_body_chunks(body):
        chunk = re.sub(r"^\s*\d+\)?\.?\s*", "", chunk.strip())
        if not chunk:
            continue
        first_latin = _LATIN_RE.search(chunk)
        if not first_latin or not _ukreng_prefix_is_label(chunk[: first_latin.start()], lemma=lemma):
            continue
        english_part = chunk[first_latin.start() :]
        first_cyrillic = re.search(r"[А-Яа-яЄєІіЇїҐґ]", english_part)
        if first_cyrillic:
            english_part = english_part[: first_cyrillic.start()]
        english_part = re.sub(r"\([^)]*\)", " ", english_part)
        english_part = re.split(r"\s+—", english_part, maxsplit=1)[0]
        for candidate in re.split(r",|/|\bor\b", english_part, flags=re.IGNORECASE):
            gloss = _clean_ukreng_gloss(candidate)
            if not gloss:
                continue
            key = gloss.casefold()
            if key in seen:
                continue
            seen.add(key)
            out.append(gloss)
            if len(out) >= limit:
                return out
    return out


def _slovnyk_ukreng_row(lemma: str, cache: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(cache, dict):
        return None
    if _cache_has_lookup(cache, _SLOVNYK_UKRENG_SLUG):
        return _cache_lookup(cache, _SLOVNYK_UKRENG_SLUG)
    lookup_word = _slovnyk_lookup_word(lemma)
    if not lookup_word:
        return None
    try:
        row = _fetch_slovnyk_entry(lemma, lookup_word, _SLOVNYK_UKRENG_SLUG)
    except _SlovnykTransientError:
        return None
    if isinstance(row, dict):
        row["dictionary_label"] = _SLOVNYK_UKRENG_LABEL
    _cache_store_lookup(lemma, cache, _SLOVNYK_UKRENG_SLUG, row)
    return row


def _slovnyk_ukreng_translation(lemma: str, cache: dict[str, Any] | None) -> dict[str, object] | None:
    row = _slovnyk_ukreng_row(lemma, cache)
    if not row:
        return None
    glosses = _slovnyk_ukreng_glosses(row, lemma)
    if not glosses:
        return None
    block: dict[str, object] = {
        "en": glosses,
        "source": _SLOVNYK_UKRENG_SOURCE,
    }
    mirror_url = str(row.get("source_url") or "").strip()
    attach_official_url(block, mirror_url=mirror_url, slug=_SLOVNYK_UKRENG_SLUG, word=lemma)
    return block


def _is_learner_english_text(value: object) -> bool:
    """Accept an English learner gloss, never a Ukrainian-only dictionary note."""
    return isinstance(value, str) and bool(value.strip()) and bool(_LATIN_RE.search(value))


def _is_cyrillic_only_gloss(value: object) -> bool:
    return (
        isinstance(value, str)
        and bool(value.strip())
        and bool(_CYRILLIC_RE.search(value))
        and not _LATIN_RE.search(value)
    )


def _entry_has_learner_english_anchor(entry: dict[str, Any]) -> bool:
    gloss = entry.get("gloss")
    if _is_learner_english_text(gloss):
        return True
    enrichment = entry.get("enrichment")
    if not isinstance(enrichment, dict):
        return False
    translation = enrichment.get("translation")
    if isinstance(translation, dict):
        terms = translation.get("en")
        if isinstance(terms, list) and any(_is_learner_english_text(term) for term in terms):
            return True
    meaning = enrichment.get("meaning")
    if isinstance(meaning, dict) and meaning.get("source") == KAIKKI_SOURCE:
        definitions = meaning.get("definitions")
        if isinstance(definitions, list) and any(_is_learner_english_text(item) for item in definitions):
            return True
    return False


def apply_participle_presentation(
    entry: dict[str, Any],
    *,
    parent_hints: Sequence[object] = (),
    available_lemmas: set[str] | None = None,
) -> bool:
    """Attach VESUM-backed participle morphology to a candidate or Atlas entry.

    This deliberately does not generate a gloss.  It only turns a VESUM
    ``adjp:pasv`` / ``adjp:actv`` analysis plus an attested dictionary parent
    into learner-facing morphology before promotion or during enrichment.
    """
    lemma = str(entry.get("lemma") or "").strip()
    if not lemma:
        return False
    hints = [*parent_hints, *_entry_participle_hints(entry)]
    morphology = _morphology(lemma, parent_hints=hints, available_lemmas=available_lemmas)
    if not isinstance(morphology, dict):
        return False
    paradigm = morphology.get("paradigm")
    if not isinstance(paradigm, dict) or paradigm.get("kind") != "participle":
        return False
    enrichment_raw = entry.get("enrichment")
    enrichment: dict[str, Any] = dict(enrichment_raw) if isinstance(enrichment_raw, Mapping) else {}
    enrichment["morphology"] = morphology
    sources = list(enrichment.get("sources") or []) if isinstance(enrichment.get("sources"), list) else []
    if "VESUM" not in sources:
        sources.append("VESUM")
    enrichment["sources"] = sorted(sources)
    entry["enrichment"] = enrichment
    return True


def promotion_entry_gate_violations(entries: Sequence[Mapping[str, Any]]) -> list[str]:
    """Return deterministic learner-gloss and participle violations for new entries."""
    violations: list[str] = []
    for entry in entries:
        lemma = str(entry.get("lemma") or "<missing lemma>")
        if _is_cyrillic_only_gloss(entry.get("gloss")):
            violations.append(f"{lemma}: top-level learner gloss is Cyrillic-only; English gloss required")
        try:
            analyses = verify_word(lemma)
        except Exception:
            continue
        analysis = _participle_analysis(analyses)
        if analysis is None:
            continue
        expected_voice, expected_aspect = analysis
        enrichment = entry.get("enrichment")
        morphology = enrichment.get("morphology") if isinstance(enrichment, Mapping) else None
        paradigm = morphology.get("paradigm") if isinstance(morphology, Mapping) else None
        if not isinstance(paradigm, Mapping) or paradigm.get("kind") != "participle":
            violations.append(f"{lemma}: VESUM participle requires participle presentation")
            continue
        if paradigm.get("voice") != expected_voice or paradigm.get("aspect") != expected_aspect:
            violations.append(f"{lemma}: participle presentation disagrees with VESUM voice/aspect")
        parent = _participle_parent_from_hints(_entry_participle_hints(entry))
        if parent and paradigm.get("verb") != parent:
            violations.append(f"{lemma}: VESUM participle dictionary parent {parent!r} is missing")
    return violations


def _fill_learner_english_anchor_from_slovnyk_cache(
    entry: dict[str, Any],
    lemma: str,
    slovnyk_cache: dict[str, Any] | None,
) -> bool:
    """Fill a missing learner English anchor from a cached slovnyk ukreng row (#4515).

    Offline-safe (#5114): only rows with cached ``text`` are consulted; never
    live-fetch or invent a gloss.
    """
    if _entry_has_learner_english_anchor(entry):
        return False
    row = _cache_lookup(slovnyk_cache, _SLOVNYK_UKRENG_SLUG)
    if not row:
        return False
    glosses = _slovnyk_ukreng_glosses(row, lemma)
    if not glosses:
        return False
    translation: dict[str, object] = {
        "en": glosses,
        "source": _SLOVNYK_UKRENG_SOURCE,
    }
    mirror_url = str(row.get("source_url") or "").strip()
    attach_official_url(translation, mirror_url=mirror_url, slug=_SLOVNYK_UKRENG_SLUG, word=lemma)
    enrichment = entry.get("enrichment")
    if not isinstance(enrichment, dict):
        enrichment = {}
        entry["enrichment"] = enrichment
    enrichment["translation"] = translation
    sources = set(enrichment.get("sources") or [])
    sources.add(_SLOVNYK_UKRENG_SOURCE)
    enrichment["sources"] = sorted(sources)
    return True


@functools.cache
def query_goroh_translate(lemma: str) -> list[str]:
    """Wrapper around rag.source_query.goroh_translate to support caching and unit test mocking."""
    if _phase1_offline_mode():
        return []

    try:
        from scripts.rag.source_query import goroh_translate

        return goroh_translate(lemma) or []
    except Exception:
        return []


def _goroh_translation(lemma: str) -> dict[str, object] | None:
    """English translations for a Ukrainian lemma via goroh.pp.ua (#6876)."""
    for variant in _split_lemma_variants(lemma):
        glosses = query_goroh_translate(variant)
        if not glosses:
            continue
        cleaned: list[str] = []
        seen: set[str] = set()
        for g in glosses:
            g = g.strip()
            if not g or not _is_learner_english_text(g):
                continue
            key = g.casefold()
            if key not in seen:
                seen.add(key)
                cleaned.append(g)
        if not cleaned:
            continue
        block: dict[str, object] = {
            "en": cleaned[:6],
            "source": _GOROH_TRANSLATION_SOURCE,
        }
        mirror_url = f"https://goroh.pp.ua/Переклад/{quote(variant, safe='')}"
        attach_official_url(block, mirror_url=mirror_url, word=variant)
        return block
    return None


_E2U_REVERSE_POS_MAP: dict[str, str] = {
    "n": "noun",
    "noun": "noun",
    "імен": "noun",
    "іменник": "noun",
    "ім": "noun",
    "ч": "noun",
    "ж": "noun",
    "с": "noun",
    "чол": "noun",
    "жін": "noun",
    "сер": "noun",
    "v": "verb",
    "vb": "verb",
    "verb": "verb",
    "дієсл": "verb",
    "дієслово": "verb",
    "infinitive": "verb",
    "adj": "adj",
    "a": "adj",
    "adjective": "adj",
    "прикм": "adj",
    "прикметник": "adj",
    "adv": "adv",
    "adverb": "adv",
    "присл": "adv",
    "прислівник": "adv",
}


def _normalize_e2u_uk_headword(hw: str) -> str:
    """Normalize a Ukrainian headword from e2u (strip stress, parenthetical morphology, expand ||, casefold)."""
    cleaned = _strip_stress(hw)
    cleaned = re.sub(r"\([^)]*\)", " ", cleaned)
    cleaned = cleaned.replace("||", "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned.casefold()


def _extract_e2u_uk_glosses(raw_translation: str, *, limit: int = 6) -> list[str]:
    """Extract English glosses from a UK-headword translation text."""
    text = clean_html_entities(str(raw_translation or "")).strip()
    text = re.sub(r"<[^>]+>", " ", text)
    if not text:
        return []
    first_latin = _LATIN_RE.search(text)
    if not first_latin:
        return []
    english_part = text[first_latin.start() :]
    first_cyrillic = _CYRILLIC_RE.search(english_part)
    if first_cyrillic:
        english_part = english_part[: first_cyrillic.start()]
    english_part = re.sub(r"\([^)]*\)", " ", english_part)
    english_part = re.split(r"\s+[—–-]\s+", english_part, maxsplit=1)[0]
    out: list[str] = []
    seen: set[str] = set()
    for chunk in re.split(r";|\n", english_part):
        chunk = re.sub(r"^\s*\d+[\).]\s*", "", chunk.strip())
        for candidate in re.split(r",|/|\bor\b", chunk, flags=re.IGNORECASE):
            candidate = re.sub(r"^(?:[a-zA-Z]{1,6}\.\s*)+", "", candidate.strip())
            candidate = re.sub(
                r"^(?:[mfnvd]|adj|adv|prep|conj|interj|phr)\b[\s:.-]*",
                "",
                candidate.strip(),
                flags=re.IGNORECASE,
            )
            gloss = _clean_ukreng_gloss(candidate)
            if not gloss or not _is_learner_english_text(gloss):
                continue
            key = gloss.casefold()
            if key in seen:
                continue
            seen.add(key)
            out.append(gloss)
            if len(out) >= limit:
                return out
    return out


_E2U_POS_TAG_RE = re.compile(
    r"(?:"
    r"\b(n|v|vb|a|ч|ж|с|ім|імен|дієсл|прикм|присл|чол|жін|сер|adj|adv)\."
    r"|"
    r"\b(noun|verb|adjective|adverb|infinitive|дієслово|прикметник|прислівник|іменник)\b"
    r"|"
    r"\b(adj|adv|дієсл|прикм|присл|імен|чол|жін|сер)\b"
    r")",
    flags=re.IGNORECASE,
)


def _e2u_extract_row_pos(text: str) -> str | None:
    """Extract and normalize POS tag from an e2u translation string or None if unmapped."""
    cleaned = clean_html_entities(text)
    match = _E2U_POS_TAG_RE.search(cleaned)
    if match:
        tag = next((g.lower() for g in match.groups() if g is not None), None)
        if tag:
            return _E2U_REVERSE_POS_MAP.get(tag)
    return None


@functools.cache
def query_e2u_uk_en(lemma: str) -> list[dict[str, str]]:
    """Wrapper around rag.source_query.e2u_translate to support caching and unit test mocking."""
    if _phase1_offline_mode():
        return []

    try:
        _polite_e2u_delay()
        from scripts.rag.source_query import e2u_translate

        headers = {"User-Agent": _E2U_USER_AGENT}
        return e2u_translate(lemma, exact=False, headers=headers) or []
    except Exception:
        return []


def _e2u_translation(lemma: str, *, entry_pos: object = None) -> dict[str, object] | None:
    """English translations for a Ukrainian lemma via e2u.org.ua (#4387)."""
    # Step 1 & 2: Preferred UK-headword exact match across all variants
    for variant in _split_lemma_variants(lemma):
        rows = query_e2u_uk_en(variant)
        if not rows:
            continue
        variant_key = _strip_stress(variant).strip().casefold()
        uk_glosses: list[str] = []
        seen: set[str] = set()
        for row in rows:
            hw = str(row.get("headword") or "")
            if not _CYRILLIC_RE.search(hw):
                continue
            if _normalize_e2u_uk_headword(hw) != variant_key:
                continue
            for gloss in _extract_e2u_uk_glosses(str(row.get("translation") or "")):
                key = gloss.casefold()
                if key not in seen:
                    seen.add(key)
                    uk_glosses.append(gloss)
                    if len(uk_glosses) >= 6:
                        break
            if len(uk_glosses) >= 6:
                break
        if uk_glosses:
            block: dict[str, object] = {
                "en": uk_glosses[:6],
                "source": _E2U_TRANSLATION_SOURCE,
            }
            e2u_url = f"https://e2u.org.ua/s?w={quote(variant, safe='')}&dicts=all"
            attach_official_url(block, mirror_url=e2u_url, word=variant)
            return block

    # Step 4: EN reverse match only if UK-headword exact produced nothing
    target_pos = _E2U_REVERSE_POS_MAP.get(_lookup_key(str(entry_pos or ""))) or _MANIFEST_POS_TO_VESUM_POS.get(
        _lookup_key(str(entry_pos or ""))
    )
    for variant in _split_lemma_variants(lemma):
        rows = query_e2u_uk_en(variant)
        if not rows:
            continue
        distinct_en_headwords: dict[str, str] = {}
        for row in rows:
            hw = str(row.get("headword") or "").strip()
            # Must be EN headword: no Cyrillic, has Latin
            if not hw or _CYRILLIC_RE.search(hw) or not _LATIN_RE.search(hw):
                continue
            translation_text = clean_html_entities(str(row.get("translation") or ""))
            # Must contain Ukrainian token as a whole word
            if not _contains_whole_token(translation_text, variant):
                continue
            # POS filter: if target_pos is present and row has POS, check if they agree
            if target_pos:
                row_pos = _e2u_extract_row_pos(translation_text)
                if row_pos and row_pos != target_pos:
                    continue
            clean_hw = _clean_ukreng_gloss(hw) or hw
            if not clean_hw or not _is_learner_english_text(clean_hw):
                continue
            key = clean_hw.casefold()
            if key not in distinct_en_headwords:
                distinct_en_headwords[key] = clean_hw

        if len(distinct_en_headwords) == 1:
            unique_headword = next(iter(distinct_en_headwords.values()))
            block = {
                "en": [unique_headword],
                "source": _E2U_TRANSLATION_SOURCE,
            }
            e2u_url = f"https://e2u.org.ua/s?w={quote(variant, safe='')}&dicts=all"
            attach_official_url(block, mirror_url=e2u_url, word=variant)
            return block

    return None


def _wikidata_get_text(prop_dict: Any, lang: str) -> str:
    if not isinstance(prop_dict, dict):
        return ""
    val = prop_dict.get(lang)
    if isinstance(val, dict):
        return str(val.get("value") or "").strip()
    if isinstance(val, str):
        return val.strip()
    return ""


def _wikidata_get_sitelink_title(sitelinks: Any, site: str) -> str:
    if not isinstance(sitelinks, dict):
        return ""
    val = sitelinks.get(site)
    if isinstance(val, dict):
        return str(val.get("title") or "").strip()
    if isinstance(val, str):
        return val.strip()
    return ""


def _wikidata_get_p31_qids(claims: Any) -> list[str]:
    if not isinstance(claims, dict):
        return []
    p31 = claims.get("P31")
    if not p31:
        return []
    qids: list[str] = []
    if isinstance(p31, list):
        for item in p31:
            if isinstance(item, str):
                qids.append(item)
            elif isinstance(item, dict):
                if "mainsnak" in item and isinstance(item["mainsnak"], dict):
                    snak = item["mainsnak"]
                    datavalue = snak.get("datavalue")
                    if isinstance(datavalue, dict):
                        val = datavalue.get("value")
                        if isinstance(val, dict) and "id" in val:
                            qids.append(str(val["id"]))
                        elif isinstance(val, str):
                            qids.append(val)
                elif "id" in item and str(item["id"]).startswith("Q") and "$" not in str(item["id"]):
                    qids.append(str(item["id"]))
    return qids


def _fold_wikidata_translit(text: str) -> str:
    s = text.casefold()
    s = re.sub(r"['ʼ`\-\s\(\)\[\]\"«».,;:!?]+", "", s)
    s = s.replace("shch", "sh").replace("sch", "sh")
    s = s.replace("kh", "h").replace("gh", "h")
    s = s.replace("zh", "z").replace("ts", "c").replace("ch", "c")
    s = s.replace("ya", "ia").replace("yu", "iu").replace("ye", "ie")
    s = s.replace("g", "h").replace("y", "i").replace("j", "i")
    return s


def _is_wikidata_transliteration(uk_text: str, en_text: str) -> bool:
    from scripts.etymology.transliterate import transliterate

    uk_translit = transliterate(uk_text)
    uk_folded = _fold_wikidata_translit(uk_translit)
    en_folded = _fold_wikidata_translit(en_text)
    if uk_folded and uk_folded == en_folded:
        return True
    if len(uk_folded) >= 4:
        for word in re.findall(r"[A-Za-z0-9'ʼ`\-]+", en_text):
            if _fold_wikidata_translit(word) == uk_folded:
                return True
    return False


def _is_wikidata_scientific_binomial(en_label: str, entity: dict[str, Any]) -> bool:
    s = en_label.strip()
    p31_qids = _wikidata_get_p31_qids(entity.get("claims"))
    if "Q16521" in p31_qids:
        return True
    uk_desc = _wikidata_get_text(entity.get("descriptions"), "uk").casefold()
    en_desc = _wikidata_get_text(entity.get("descriptions"), "en").casefold()
    taxon_desc_pattern = r"\b(?:species of|genus of|subspecies of|family of|taxon|вид |рід )\b"
    if re.search(taxon_desc_pattern, uk_desc) or re.search(taxon_desc_pattern, en_desc):
        return True
    if re.match(r"^[A-Z][a-z]+\s+[A-Z][a-z]+$", s):
        return True
    return bool(
        re.match(r"^[A-Z][a-z]+\s+[a-z]+$", s)
        and (
            "reptile" in en_desc
            or "plant" in en_desc
            or "animal" in en_desc
            or "bird" in en_desc
            or "fish" in en_desc
            or "insect" in en_desc
            or "fungus" in en_desc
            or "рослин" in uk_desc
            or "тварин" in uk_desc
            or "птахів" in uk_desc
            or "риб" in uk_desc
            or "комах" in uk_desc
            or "плазунів" in uk_desc
        )
    )


_WIKIDATA_NOISE_P31 = frozenset(
    {
        "Q4167410",  # disambiguation page
        "Q13406463",  # list article
        "Q11266439",  # template
        "Q11424",  # film
        "Q202866",  # animated film
        "Q24856",  # film series
        "Q5398426",  # television series
        "Q526877",  # television program
        "Q21191270",  # TV episode
        "Q7725634",  # literary work
        "Q571",  # book
        "Q8261",  # novel
        "Q47461344",  # written work
        "Q7366",  # song
        "Q482994",  # album
        "Q134556",  # single
        "Q2188189",  # musical work
        "Q523",  # star
        "Q67206785",  # Bayer object
        "Q3863",  # asteroid
        "Q318",  # galaxy
        "Q16521",  # taxon
        "Q95074",  # fictional character
        "Q15632617",  # fictional entity
        "Q21070568",  # character in work
    }
)

_WIKIDATA_TITLE_QUALIFIER_RE = re.compile(
    r"\((?:фільм|кінофільм|телесеріал|серіал|пісня|альбом|сингл|зоря|зірка|сузір['ʼ’]?я|астероїд|значення|film|tv series|television series|song|album|single|star|constellation|asteroid|disambiguation)\b",
    re.IGNORECASE,
)

_WIKIDATA_UK_NOISE_PATTERNS = (
    re.compile(r"\bфільм\b", re.IGNORECASE),
    re.compile(r"\bкінофільм\b", re.IGNORECASE),
    re.compile(r"\bтелефільм\b", re.IGNORECASE),
    re.compile(r"\bмультфільм\b", re.IGNORECASE),
    re.compile(r"\bкороткометраж", re.IGNORECASE),
    re.compile(r"\bтелесеріал\b", re.IGNORECASE),
    re.compile(r"\bсеріал\b", re.IGNORECASE),
    re.compile(r"\bмінісеріал\b", re.IGNORECASE),
    re.compile(r"\bміні-серіал\b", re.IGNORECASE),
    re.compile(r"\bвебсеріал\b", re.IGNORECASE),
    re.compile(r"\bпісня\b", re.IGNORECASE),
    re.compile(r"\bсингл\b", re.IGNORECASE),
    re.compile(r"\bальбом\b", re.IGNORECASE),
    re.compile(r"\bдиск\b", re.IGNORECASE),
    re.compile(r"\bтрек\b", re.IGNORECASE),
    re.compile(r"\bсаундтрек\b", re.IGNORECASE),
    re.compile(r"\bзоря\b", re.IGNORECASE),
    re.compile(r"\bзірка\b", re.IGNORECASE),
    re.compile(r"\bастероїд\b", re.IGNORECASE),
    re.compile(r"\bгалактика\b", re.IGNORECASE),
    re.compile(r"сузір['ʼ’]?я", re.IGNORECASE),
    re.compile(r"\bкомета\b", re.IGNORECASE),
    re.compile(r"\bекзопланета\b", re.IGNORECASE),
    re.compile(r"\bповість\b", re.IGNORECASE),
    re.compile(r"\bроман\b", re.IGNORECASE),
    re.compile(r"\bоповідання\b", re.IGNORECASE),
    re.compile(r"\bп['ʼ’]?єса\b", re.IGNORECASE),
    re.compile(r"\bпоема\b", re.IGNORECASE),
    re.compile(r"сторінка значень", re.IGNORECASE),
    re.compile(r"\bперсонаж\b", re.IGNORECASE),
)

_WIKIDATA_EN_NOISE_PATTERNS = (
    re.compile(r"\bfilm\b", re.IGNORECASE),
    re.compile(r"\bmovie\b", re.IGNORECASE),
    re.compile(r"\btelevision series\b", re.IGNORECASE),
    re.compile(r"\btv series\b", re.IGNORECASE),
    re.compile(r"\bminiseries\b", re.IGNORECASE),
    re.compile(r"\bweb series\b", re.IGNORECASE),
    re.compile(r"\bepisode\b", re.IGNORECASE),
    re.compile(r"\bsong\b", re.IGNORECASE),
    re.compile(r"\bsingle\b", re.IGNORECASE),
    re.compile(r"\balbum\b", re.IGNORECASE),
    re.compile(r"\btrack\b", re.IGNORECASE),
    re.compile(r"\bsoundtrack\b", re.IGNORECASE),
    re.compile(r"\bstar\b", re.IGNORECASE),
    re.compile(r"\basteroid\b", re.IGNORECASE),
    re.compile(r"\bgalaxy\b", re.IGNORECASE),
    re.compile(r"\bconstellation\b", re.IGNORECASE),
    re.compile(r"\bcomet\b", re.IGNORECASE),
    re.compile(r"\bexoplanet\b", re.IGNORECASE),
    re.compile(r"\bnovella\b", re.IGNORECASE),
    re.compile(r"\bnovel\b", re.IGNORECASE),
    re.compile(r"\bshort story\b", re.IGNORECASE),
    re.compile(r"\bplay by\b", re.IGNORECASE),
    re.compile(r"\bpoem by\b", re.IGNORECASE),
    re.compile(r"\bbook by\b", re.IGNORECASE),
    re.compile(r"\bdisambiguation page\b", re.IGNORECASE),
    re.compile(r"\bfictional character\b", re.IGNORECASE),
    re.compile(r"\bcharacter in\b", re.IGNORECASE),
)


_WIKIDATA_THEONYM_P31 = frozenset(
    {
        "Q55138169",  # Slavic water spirit / Slavic mythological character
        "Q178885",  # deity / divinity / god / goddess
        "Q205985",  # goddess
        "Q2239243",  # Slavic deity
        "Q13002305",  # mythological figure
        "Q22906782",  # mythological character
        "Q188554",  # mythological entity / mythological being
        "Q4271324",  # spirit
        "Q3774780",  # mythical character
        "Q13410712",  # mythical entity
        "Q1006509",  # Slavic mythological character
    }
)


def _is_wikidata_theonym_entity(entity: dict[str, Any]) -> bool:
    p31_qids = set(_wikidata_get_p31_qids(entity.get("claims")))
    return bool(p31_qids & _WIKIDATA_THEONYM_P31)


def _is_wikidata_noise_entity(entity: dict[str, Any]) -> bool:
    p31_qids = set(_wikidata_get_p31_qids(entity.get("claims")))
    if p31_qids & _WIKIDATA_NOISE_P31:
        return True

    uk_label = _wikidata_get_text(entity.get("labels"), "uk")
    en_label = _wikidata_get_text(entity.get("labels"), "en")
    uk_sitelink = _wikidata_get_sitelink_title(entity.get("sitelinks"), "ukwiki")
    uk_desc = _wikidata_get_text(entity.get("descriptions"), "uk")
    en_desc = _wikidata_get_text(entity.get("descriptions"), "en")

    all_titles = f"{uk_label} {en_label} {uk_sitelink}"
    if _WIKIDATA_TITLE_QUALIFIER_RE.search(all_titles):
        return True

    uk_text = f"{uk_label} {uk_desc}"
    en_text = f"{en_label} {en_desc}"

    if any(pat.search(uk_text) for pat in _WIKIDATA_UK_NOISE_PATTERNS):
        return True
    return any(pat.search(en_text) for pat in _WIKIDATA_EN_NOISE_PATTERNS)


@functools.cache
def query_wikidata_uk_en(lemma: str) -> list[dict[str, Any]]:
    """Wrapper around rag.source_query Wikidata helpers to support caching and unit test mocking."""
    if _phase1_offline_mode():
        return []

    try:
        _polite_wikidata_delay()
        from scripts.rag.source_query import wikidata_get_entities, wikidata_search_entities

        headers = {"User-Agent": _WIKIDATA_USER_AGENT}
        search_hits = wikidata_search_entities(lemma, language="uk", limit=5, headers=headers)
        if not search_hits:
            return []
        qids = [str(hit.get("id")) for hit in search_hits if hit.get("id")]
        if not qids:
            return []
        _polite_wikidata_delay()
        entities = wikidata_get_entities(
            qids,
            languages=["uk", "en"],
            props=["labels", "descriptions", "claims", "sitelinks"],
            headers=headers,
        )
        return [entities[qid] for qid in qids if qid in entities and isinstance(entities[qid], dict)]
    except Exception:
        return []


def _wikidata_translation(lemma: str) -> dict[str, object] | None:
    """English translations for a Ukrainian lemma via Wikidata (#4387)."""
    for variant in _split_lemma_variants(lemma):
        norm_variant = _strip_stress(variant).strip().casefold()
        if not norm_variant:
            continue
        entities = query_wikidata_uk_en(variant)
        if not entities:
            continue
        distinct_en_labels: dict[str, tuple[str, str]] = {}
        for ent in entities:
            if not isinstance(ent, dict):
                continue
            qid = str(ent.get("id") or "").strip()
            if not qid:
                continue

            # Step 2: Keep iff sitelinks.ukwiki.title exact-equals the variant
            uk_sitelink = _wikidata_get_sitelink_title(ent.get("sitelinks"), "ukwiki")
            uk_sitelink_norm = _strip_stress(uk_sitelink).strip().casefold()
            if uk_sitelink_norm != norm_variant:
                continue

            # Step 3: Drop conditions
            en_label = _wikidata_get_text(ent.get("labels"), "en")
            if not en_label or not _is_learner_english_text(en_label):
                continue
            if _is_wikidata_scientific_binomial(en_label, ent):
                continue
            if _is_wikidata_transliteration(norm_variant, en_label) and not _is_wikidata_theonym_entity(ent):
                continue
            if _is_wikidata_noise_entity(ent):
                continue

            clean_hw = _clean_ukreng_gloss(en_label) or en_label
            if not clean_hw or not _is_learner_english_text(clean_hw):
                continue
            if len(clean_hw.split()) > 6:
                continue

            key = clean_hw.casefold()
            if key not in distinct_en_labels:
                distinct_en_labels[key] = (clean_hw, qid)

        # Step 4: exactly 1 distinct English label -> return it
        if len(distinct_en_labels) == 1:
            label, qid = next(iter(distinct_en_labels.values()))
            block = {
                "en": [label],
                "source": _WIKIDATA_TRANSLATION_SOURCE,
                "source_url": f"https://www.wikidata.org/wiki/{qid}",
            }
            return block

    return None


def _translation(
    conn: SQLiteConnection,
    lemma: str,
    kaikki_lookup: dict[str, dict[str, Any]] | None = None,
    *,
    entry_pos: object = None,
    gloss_hints: object = None,
    slovnyk_cache: dict[str, Any] | None = None,
) -> dict[str, object] | None:
    """English translations for a Ukrainian lemma (Переклад, §11).

    Primary source is the dmklinger UK→EN dictionary (`dmklinger_uk_en`) — a curated
    bilingual dictionary, preferred for precision. When dmklinger has no entry, fall
    back to Wiktionary/kaikki translation glosses (form-of/misspelling meta-glosses are
    stripped at build time). Балла is EN→UK only, so reverse lookup is used only when an
    exact Ukrainian token resolves to one unique English headword that matches an
    existing learner-gloss hint from the source entry. When slovnyk.me has a cached or
    fetched ukreng entry, that is used next. When all previous sources miss, fall back
    to goroh.pp.ua translation (#6876). When goroh misses, fall back to e2u.org.ua
    translation (#4387). When e2u misses, fall back to Wikidata (#4387). Returns up to six glosses.
    """
    for variant in _split_lemma_variants(lemma):
        rows = _dmklinger_lookup(conn, _dmklinger_key(variant))
        if not rows:
            continue
        english: list[str] = []
        seen: set[str] = set()
        pos: str | None = None
        for row_pos, raw in rows:
            if pos is None and row_pos:
                pos = clean_html_entities(str(row_pos).strip())
            for gloss in _parse_translations(raw):
                key = gloss.casefold()
                if key not in seen:
                    seen.add(key)
                    english.append(gloss)
        if english:
            block: dict[str, object] = {"en": english[:6], "source": _TRANSLATION_SOURCE}
            if pos:
                block["pos"] = pos
            return block
    kaikki_translation = _kaikki_translation(kaikki_lookup or {}, lemma)
    if kaikki_translation:
        return kaikki_translation
    balla_translation = _balla_reverse_translation(
        conn,
        lemma,
        entry_pos=entry_pos,
        gloss_hints=gloss_hints,
    )
    if balla_translation:
        return balla_translation
    slovnyk_translation = _slovnyk_ukreng_translation(lemma, slovnyk_cache)
    if slovnyk_translation:
        return slovnyk_translation
    goroh_translation = _goroh_translation(lemma)
    if goroh_translation:
        return goroh_translation
    e2u_translation = _e2u_translation(lemma, entry_pos=entry_pos)
    if e2u_translation:
        return e2u_translation
    wikidata_translation = _wikidata_translation(lemma)
    if wikidata_translation:
        return wikidata_translation

    for variant in _split_lemma_variants(lemma):
        curated = _CURATED_LEARNER_TRANSLATIONS.get(_lookup_key(variant).casefold())
        if curated:
            return {
                "en": list(curated),
                "source": "curated learner gloss",
            }
    return None


def _fts_phrase(term: str) -> str:
    cleaned = term.replace('"', " ").strip()
    return f'"{cleaned}"' if cleaned else ""


def _snap_excerpt_to_word_boundary(text: str, start: int, end: int) -> tuple[int, int]:
    """Avoid mid-word starts/ends (e.g. «…оволення», «світоч л…»)."""
    n = len(text)
    start = max(0, min(start, n))
    end = max(start, min(end, n))
    if start > 0 and not text[start - 1].isspace():
        # Move start forward to next whitespace (drop partial leading word).
        ws = text.find(" ", start)
        start = ws + 1 if ws != -1 and ws < end else 0
    if end < n and not text[end - 1 : end].isspace() and not text[end : end + 1].isspace():
        # Move end backward to previous whitespace (drop partial trailing word).
        ws = text.rfind(" ", start, end)
        if ws != -1 and ws > start:
            end = ws
    return start, end


def _literary_excerpt(text: str, lemma: str, *, radius: int = 280) -> str:
    """Context window around the lemma hit for literary attestation.

    Prefer whole short chunks / full sentences containing the lemma. Never start
    or end mid-word (#6437; e.g. свіжий «…оволення…світоч л…»).
    """
    cleaned = re.sub(r"\s+", " ", clean_html_entities(text)).strip()
    term = _strip_stress(lemma).casefold()
    cleaned_stripped = _strip_stress(cleaned)
    match = _whole_token_pattern(term).search(cleaned_stripped.casefold())
    if not match:
        return ""
    # Short literary chunks: show the full passage rather than a window.
    if len(cleaned_stripped) <= 900:
        return cleaned_stripped
    # Prefer the full sentence that contains the lemma when it is reasonably sized.
    sent_start = cleaned_stripped.rfind(". ", 0, match.start())
    sent_start = 0 if sent_start == -1 else sent_start + 2
    sent_end = cleaned_stripped.find(". ", match.end())
    sent_end = len(cleaned_stripped) if sent_end == -1 else sent_end + 1
    sentence = cleaned_stripped[sent_start:sent_end].strip()
    if 40 <= len(sentence) <= 700:
        return sentence
    start = max(0, match.start() - radius)
    end = min(len(cleaned_stripped), match.end() + radius)
    # Expand to nearby sentence boundaries when close.
    if start > 0:
        boundary = cleaned_stripped.rfind(". ", 0, start + 1)
        if boundary != -1 and start - boundary < 100:
            start = boundary + 2
    if end < len(cleaned_stripped):
        boundary = cleaned_stripped.find(". ", end)
        if boundary != -1 and boundary - end < 100:
            end = boundary + 1
    start, end = _snap_excerpt_to_word_boundary(cleaned_stripped, start, end)
    excerpt = cleaned_stripped[start:end].strip()
    if start > 0:
        excerpt = "…" + excerpt
    if end < len(cleaned_stripped):
        excerpt += "…"
    return excerpt


_CURATED_LITERARY_CHUNKS: dict[str, str] = {
    "берегиня": "feaa5fa7_c0557",
}


def _literary_attestation(conn: SQLiteConnection, lemma: str) -> dict[str, Any] | None:
    if _has_whitespace(lemma):
        return None
    term = _strip_stress(_slovnyk_lookup_word(lemma)).casefold()
    curated_chunk = _CURATED_LITERARY_CHUNKS.get(term)
    if curated_chunk:
        try:
            row = conn.execute(
                """
                SELECT
                    l.chunk_id,
                    l.author,
                    l.work,
                    l.title,
                    l.year,
                    l.text
                FROM literary_texts l
                WHERE l.chunk_id = ?
                LIMIT 1
                """,
                (curated_chunk,),
            ).fetchone()
            if row:
                chunk_id, author, work, title, year, text = row
                excerpt = ""
                for t in (term, "берегинь", "берегиню", "берегиням", "берегині"):
                    if _contains_whole_token(_strip_stress(str(text or "")).casefold(), t):
                        excerpt = _literary_excerpt(str(text or ""), t)
                        if excerpt:
                            break
                if not excerpt:
                    excerpt = _literary_excerpt(str(text or ""), term)
                if excerpt:
                    label_parts = [str(part).strip() for part in (author, work or title) if str(part or "").strip()]
                    if year:
                        label_parts.append(str(year))
                    source_url = ""
                    try:
                        su_row = conn.execute(
                            "SELECT source_url FROM literary_texts WHERE chunk_id = ? LIMIT 1",
                            (str(chunk_id or ""),),
                        ).fetchone()
                        if su_row:
                            source_url = str(su_row[0] or "")
                    except sqlite3.OperationalError:
                        source_url = ""
                    return {
                        "text": excerpt,
                        "source": _LITERARY_SOURCE,
                        "source_label": " · ".join(label_parts) if label_parts else _LITERARY_SOURCE,
                        "chunk_id": str(chunk_id or ""),
                        "source_url": source_url,
                    }
        except sqlite3.OperationalError:
            pass

    query = _fts_phrase(term)
    if not query:
        return None
    try:
        rows = conn.execute(
            """
            SELECT
                l.chunk_id,
                l.author,
                l.work,
                l.title,
                l.year,
                l.text
            FROM literary_fts
            JOIN literary_texts l ON literary_fts.rowid = l.id
            WHERE literary_fts MATCH ?
            LIMIT 20
            """,
            (query,),
        ).fetchall()
    except sqlite3.OperationalError as exc:
        if _missing_table(exc):
            return None
        raise
    for chunk_id, author, work, title, year, text in rows:
        if not _contains_whole_token(_strip_stress(str(text or "")).casefold(), term):
            continue
        excerpt = _literary_excerpt(str(text or ""), term)
        if not excerpt:
            continue
        label_parts = [str(part).strip() for part in (author, work or title) if str(part or "").strip()]
        if year:
            label_parts.append(str(year))
        source_url = ""
        try:
            su_row = conn.execute(
                "SELECT source_url FROM literary_texts WHERE chunk_id = ? LIMIT 1",
                (str(chunk_id or ""),),
            ).fetchone()
            if su_row:
                source_url = str(su_row[0] or "")
        except sqlite3.OperationalError:
            source_url = ""
        return {
            "text": excerpt,
            "source": _LITERARY_SOURCE,
            "source_label": " · ".join(label_parts) if label_parts else _LITERARY_SOURCE,
            "chunk_id": str(chunk_id or ""),
            "source_url": source_url,
        }
    return None


_WIKI_REFERENCE_CACHE_DATA: dict[str, Any] | None = None
_WIKI_REFERENCE_CACHE_DIRTY = False


def _load_wiki_reference_cache(path: Path | None = None) -> dict[str, Any]:
    global _WIKI_REFERENCE_CACHE_DATA
    path = path or WIKI_REFERENCE_CACHE
    if _WIKI_REFERENCE_CACHE_DATA is not None:
        return _WIKI_REFERENCE_CACHE_DATA
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    _WIKI_REFERENCE_CACHE_DATA = data if isinstance(data, dict) else {}
    return _WIKI_REFERENCE_CACHE_DATA


def _write_wiki_reference_cache(path: Path | None = None) -> None:
    global _WIKI_REFERENCE_CACHE_DIRTY
    path = path or WIKI_REFERENCE_CACHE
    if not _WIKI_REFERENCE_CACHE_DIRTY or _WIKI_REFERENCE_CACHE_DATA is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_WIKI_REFERENCE_CACHE_DATA, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    _WIKI_REFERENCE_CACHE_DIRTY = False


@functools.cache
def query_wikipedia(title: str) -> dict[str, Any] | None:
    """Wrapper around rag.source_query.wikipedia_summary to support unit test mocking.

    Cached: a full-manifest enrich (~2K+ lemmas, many sharing a base form after
    `_base_lemma`/`_strip_stress` reduction) would otherwise fire one live HTTP
    request to uk.wikipedia per lemma. The cache dedupes repeated base forms and
    avoids re-hammering the API within a run (None results are cached too, so a
    missing article is not re-requested). Tests replace the whole function via
    monkeypatch, so the cache does not interfere with mocking.
    """
    if _phase1_offline_mode():
        return None

    try:
        from scripts.rag.source_query import wikipedia_summary

        return wikipedia_summary(title)
    except Exception:
        return None


def _cached_wikipedia_summary(title: str) -> dict[str, Any] | None:
    global _WIKI_REFERENCE_CACHE_DIRTY
    cache = _load_wiki_reference_cache()
    if title in cache:
        cached = cache[title]
        return cached if isinstance(cached, dict) else None
    if _phase1_offline_mode():
        return None

    wiki_data = query_wikipedia(title)
    cache[title] = wiki_data if isinstance(wiki_data, dict) else None
    _WIKI_REFERENCE_CACHE_DIRTY = True
    _write_wiki_reference_cache()
    return wiki_data if isinstance(wiki_data, dict) else None


def _wiki_reference(lemma: str, literary_attestation: dict | None = None) -> dict[str, Any] | None:
    """Fetch uk.wikipedia summary and generate uk.wiktionary and uk.wikisource links."""
    clean_lemma = _strip_stress(_base_lemma(lemma)).strip()
    wiki_data = _cached_wikipedia_summary(clean_lemma)
    if not wiki_data:
        return None

    wiktionary_url = f"https://uk.wiktionary.org/wiki/{quote(clean_lemma)}"
    wikisource_url = f"https://uk.wikisource.org/wiki/{quote(clean_lemma)}" if literary_attestation else None

    ref: dict[str, Any] = {
        "wiktionary_url": wiktionary_url,
        "wikisource_url": wikisource_url,
        "attribution": "Матеріали з Вікіпедії та Вікісловника, надані на умовах ліцензії CC BY-SA 4.0.",
    }
    # #7379: exact-title hits may still teach the rusalka-kin identity. Drop
    # that Wikipedia card; keep Wiktionary/Wikisource. Do not invent a gloss.
    if atlas_wikipedia_ok_as_intro(clean_lemma, wiki_data):
        ref["wikipedia"] = {
            "title": wiki_data.get("title", ""),
            "summary": wiki_data.get("extract", ""),
            "url": wiki_data.get("url", ""),
        }
    return ref


def _wikipedia_one_line_gloss(raw: object) -> str:
    text = re.sub(r"\s+", " ", clean_html_entities(str(raw or ""))).strip()
    if not text:
        return ""
    sentence = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)[0].strip()
    return sentence[:300].strip(" ;,")


def _proper_noun_wikipedia_meaning(lemma: str) -> dict[str, object] | None:
    clean_lemma = _strip_stress(_base_lemma(lemma)).strip()
    wiki_data = _cached_wikipedia_summary(clean_lemma)
    if not wiki_data or not atlas_wikipedia_ok_as_intro(clean_lemma, wiki_data):
        return None
    gloss = _wikipedia_one_line_gloss(wiki_data.get("extract"))
    if not gloss:
        return None
    return {"definitions": [gloss], "source": "Вікіпедія"}


def _is_proper_noun_entry(entry: dict[str, Any]) -> bool:
    return "proper noun" in str(entry.get("pos") or "").casefold()


def _single_word_etymology_coverage(manifest: dict) -> tuple[int, int]:
    entries = [
        entry for entry in manifest.get("entries", []) if entry.get("lemma") and not _has_whitespace(entry.get("lemma"))
    ]
    covered = sum(1 for entry in entries if (entry.get("enrichment") or {}).get("etymology"))
    return covered, len(entries)


# --- #5077 preserve-vs-retract section semantics ---------------------------------
# enrich_entry recomputes gated sections from scratch each run. Offline (or after a
# schema-version cache reset, or a transient lookup error) a gate that CANNOT run
# returns empty and silently overwrites the previously-confirmed published section
# (809 stripped + 1,748 shrunk on the 2026-07-13 8,552 go-live). The contract below
# distinguishes THREE outcomes per section so a gate that did not run preserves the
# existing content while a gate that ran keeps its authoritative retractions.


def _section_item_key(item: object) -> str | None:
    """Canonical identity for one rendered section item (string chip or relation dict).

    Synonym/antonym chips are strings, optionally ``"word (qualifier)"``; homonym,
    paronym and idiom items are dicts. The qualifier is stripped so a purely cosmetic
    re-tag (``дорога (діал.)`` -> ``дорога``) is not counted as a lost item. The bare
    term is then run through the same canonicalization as synonym terms
    (``_strip_stress`` then ``_lookup_key`` apostrophe folding + whitespace collapse +
    strip + casefold) so a difference only in stress marks (``мали́й``/``малий``) or
    apostrophe style (``бабу’ся``/``бабу'ся``) never splits one member into two keys.
    """
    if isinstance(item, str):
        return _lookup_key(_strip_stress(_base_word(item))) or None
    if isinstance(item, dict):
        for field in ("word", "target", "lemma", "phrase", "text", "definition"):
            value = item.get(field)
            if isinstance(value, str) and value.strip():
                return _lookup_key(_strip_stress(_base_word(value))) or None
    return None


def _section_item_keys(section: object) -> set[str]:
    if not isinstance(section, dict):
        return set()
    keys: set[str] = set()
    for item in section.get("items") or []:
        key = _section_item_key(item)
        if key:
            keys.add(key)
    return keys


def _section_loses_items(existing: object, new: object) -> bool:
    """True iff a confirmed item present in ``existing`` is absent from ``new``."""
    return bool(_section_item_keys(existing) - _section_item_keys(new))


def _slovnyk_gate_ran(cache: dict[str, Any] | None, slugs: Sequence[str]) -> bool:
    """Whether the slovnyk.me gate for a section depending on ``slugs`` could
    consult its data source this run (#5077).

    Online the live source is always fetched, so the gate ran. Offline it ran only
    if the per-lemma cache already holds at least one of the section's OWN slugs —
    a lemma whose cache is missing every relevant slug (schema reset, never fetched)
    is one the offline gate could NOT consult, so its section must be preserved.

    Per-slug is load-bearing (#5077 review finding 1): a generic ``bool(lookups)``
    treats a partial cache holding only unrelated slugs (e.g. the davydov warning
    slug) as "the synonym gate ran" and lets it retract a section its source was
    never consulted for. The gate ran for a section only when the section's own
    source is present.
    """
    if not _phase1_offline_mode():
        return True
    return any(_cache_has_lookup(cache, slug) for slug in slugs)


def _resolve_gated_section(
    new_section: dict[str, Any] | None,
    existing_section: dict[str, Any] | None,
    *,
    gate_ran: bool,
) -> tuple[dict[str, Any] | None, str | None]:
    """Apply the #5077 preserve-vs-retract contract to one gated section.

    Three explicitly-distinguished outcomes:
      * gate ran, no confirmed item lost   -> ran-and-confirmed: take the new section
        (additions welcome); no provenance marker (default, keeps the diff minimal).
      * gate ran, confirmed item(s) dropped -> ran-and-rejected: the retraction is
        authoritative (for example, a rejected cross-sense legacy relation); take
        the new section (may be ``None`` when everything was retracted); mark ``rejected``.
      * gate did NOT run -> did-not-run: never retract a confirmed item (PRESERVE the
        existing section when the recomputation would drop one), and ALWAYS mark
        ``skipped-offline`` so the audit trail records the non-consultation, not only
        the losses (#5077 review finding 4).

    Returns ``(section_or_None, provenance_or_None)``.
    """
    loses = _section_loses_items(existing_section, new_section)
    if gate_ran:
        return new_section, (GATE_REJECTED if loses else None)
    resolved = existing_section if loses else (new_section or existing_section)
    return resolved, (GATE_SKIPPED_OFFLINE if resolved else None)


# #5121 — antonym pointer ANNOTATIONS (the СУМ-20/ВТС "протилежне → X" source segments
# plus their source_urls) come from the per-lemma slovnyk cache slugs below. Item
# MEMBERSHIP is Вікісловник + local-db and offline-safe, so its gate always runs; the
# annotation augmentation is NOT — an offline run with a cold cache recomputes the same
# items without their published annotation pointers. This is the #5077 preserve contract
# applied one level down, at annotation granularity, with membership left untouched.
_SLOVNYK_ANTONYM_ANNOTATION_SLUGS = ("newsum", "vts")


def _annotation_segment_item(segment: str) -> str | None:
    """Canonical item a rendered pointer-annotation ``source`` segment points at.

    Pointer segments render as ``"<dict>: <pattern> → <item>[ (reciprocal)][ [gate: …]]"``
    (see :func:`_relation_source_label`). The base Вікісловник label carries no ``→`` and
    is not a pointer annotation, so it returns ``None`` — only per-item pointer segments
    are carry-over candidates.
    """
    marker = " → "
    idx = segment.rfind(marker)
    if idx == -1:
        return None
    tail = segment[idx + len(marker) :]
    for cut in (" (reciprocal)", " [gate:"):
        pos = tail.find(cut)
        if pos != -1:
            tail = tail[:pos]
    # Key it exactly as _section_item_keys keys the rendered items so both sides of the
    # membership match normalize identically (base word, stress-stripped, casefolded).
    return _section_item_key(tail.strip())


def _carry_over_pointer_annotations(
    new_section: dict[str, Any] | None,
    baseline_section: dict[str, Any] | None,
    *,
    gate_ran: bool,
) -> tuple[dict[str, Any] | None, str | None]:
    """Carry a baseline section's pointer annotations forward when the annotation
    source could not be consulted this run (#5121).

    Item MEMBERSHIP is untouched — ``new_section`` already holds the offline-safe items
    computed from local sources. Only the secondary annotation layer is restored, and only
    per-item: a baseline pointer segment is carried iff its item survives in ``new_section``
    (match by canonical term), so an item absent from the baseline gains no phantom
    annotation. Returns ``(section, provenance_or_None)``; provenance is ``None`` whenever
    nothing was carried, keeping a normal run's diff minimal.
    """
    if gate_ran or not new_section or not isinstance(baseline_section, dict):
        return new_section, None
    new_keys = _section_item_keys(new_section)
    existing_segments = {seg.strip() for seg in str(new_section.get("source") or "").split(" + ") if seg.strip()}
    carried_segments: list[str] = []
    for raw in str(baseline_section.get("source") or "").split(" + "):
        seg = raw.strip()
        if not seg or seg in existing_segments or seg in carried_segments:
            continue
        item_key = _annotation_segment_item(seg)
        if item_key is None or item_key not in new_keys:
            continue  # base label, or a pointer at a non-member item — no phantom carry
        carried_segments.append(seg)
    if not carried_segments:
        return new_section, None
    resolved = dict(new_section)
    base_source = str(resolved.get("source") or "").strip()
    resolved["source"] = " + ".join(part for part in (base_source, *carried_segments) if part)
    # source_urls are per-(dictionary, lemma), shared across a source's items, not per-item;
    # membership is protected so every carried item's source survives — carry the baseline
    # annotation URLs the fresh recompute lacks (its own Вікісловник URL already dedups out).
    urls = [str(url) for url in resolved.get("source_urls", []) if str(url).strip()]
    for raw_url in baseline_section.get("source_urls") or []:
        url = str(raw_url).strip()
        if url and url not in urls:
            urls.append(url)
    if urls:
        resolved["source_urls"] = list(dict.fromkeys(urls))
    return resolved, GATE_ANNOTATIONS_CARRIED


def _ordered_sections(sections: dict[str, object], baseline: dict[str, Any]) -> dict[str, object]:
    """Emit sections in the baseline manifest's key order so a pure-preserve run
    serializes byte-identical to its baseline (#5077 review finding 3).

    The recompute rebuilds ``sections`` in a fixed apply order (synonyms, antonyms,
    homonyms, paronyms, idioms, proverbs, usage_notes, form_notes). When the entry
    already had published sections in a different order, that reorder alone produced
    spurious byte diffs on runs that changed nothing. Keys present in the baseline keep
    the baseline's order; keys new to this entry follow in canonical apply order.
    """
    ordered: dict[str, object] = {}
    for name in baseline:
        if name in sections:
            ordered[name] = sections[name]
    for name, value in sections.items():
        if name not in ordered:
            ordered[name] = value
    return ordered


def enrich_entry(
    entry,
    conn,
    kaikki_lookup,
    *,
    pointer_synonym_relations: list[dict[str, Any]] | None = None,
    pointer_antonym_relations: list[dict[str, Any]] | None = None,
    pointer_homonym_relations: list[dict[str, Any]] | None = None,
    pointer_paronym_relations: list[dict[str, Any]] | None = None,
    available_lemmas: set[str] | None = None,
) -> bool:
    """Enrich a single manifest entry, honoring the caller's offline setting.
    Returns True if any enrichment was attached. Extracted from enrich() so the
    same per-lemma enrichment runs on delta lemmas (#3675 P2)."""
    published_sections = entry.get("sections") if isinstance(entry.get("sections"), dict) else {}
    projected, legacy_withholding = withhold_legacy_soviet_citations(entry)
    entry.clear()
    entry.update(projected)
    normalized_lemma = strip_acute_stress(str(entry["lemma"]))
    if normalized_lemma != entry["lemma"]:
        entry["lemma"] = normalized_lemma
        entry["url_slug"] = _slug_for_url(normalized_lemma)
    if entry.get("gloss"):
        entry["gloss"] = clean_gloss(str(entry["gloss"]))
    lemma = entry["lemma"]
    base = _base_lemma(lemma)
    entry_pos = entry.get("pos")
    gloss_hints = _surface_gloss_hints(entry)
    fallback_base = _base_lookup_for_entry(lemma, entry_pos)
    slovnyk_cache = _slovnyk_cache(lemma)
    definition_cards = _definition_cards(
        conn,
        lemma,
        cache=slovnyk_cache,
    )
    sum20_card = next((c for c in definition_cards if c.get("id") == "sum20"), None)
    if sum20_card:
        existing_gloss = str(entry.get("gloss") or "").strip()
        if (
            not existing_gloss
            or existing_gloss.startswith("діал.")
            or existing_gloss.startswith("заст.")
            or "діал." in existing_gloss
            or "заст." in existing_gloss
            or existing_gloss.casefold() == "русалка"
            or existing_gloss.casefold().startswith("русалка.")
            or existing_gloss.casefold().startswith("русалка")
            or _contains_whole_token(existing_gloss.casefold(), "русалка")
        ):
            sum20_defs = sum20_card.get("definitions") or []
            if sum20_defs:
                first_sense = _extract_first_sense_from_definition(sum20_defs[0])
                if first_sense and not (first_sense.startswith("діал.") or first_sense.startswith("заст.")):
                    entry["gloss"] = first_sense
    heritage_status = classify_lemma(lemma)
    warning = _warning_slovnyk(lemma, slovnyk_cache) if _is_slovnyk_warning_candidate(entry, heritage_status) else None
    entry["heritage_status"] = _entry_scoped_heritage_status(_merge_slovnyk_warning(heritage_status, warning))
    curated_calque = _curated_calque(lemma, base)
    if curated_calque:
        entry["heritage_status"]["curated_calque"] = curated_calque
        # §6 decolonization moat note (PR1: active-present-participle calques only)
        # Emits native replacement(s) + source citation (Antonenko davydov/p145 + heritage guard)
        # for Atlas page §6 stylistic warning layer. See calque_corrections + issue #3098.
        note_dict = {
            "corrections": list(curated_calque.get("corrections", [])),
            "note": str(curated_calque.get("note", "")),
            "source": list(curated_calque.get("source", [])),
            "citation": "Антоненко-Давидович «Як ми говоримо» (davydov via MCP query_slovnyk_me + p145 prose via get_chunk_context; search_heritage guard applied)",
        }
        if "noteUk" in curated_calque:
            note_dict["noteUk"] = curated_calque["noteUk"]
        entry["heritage_status"]["§6_note"] = note_dict

    reverse_calques = _reverse_calques(lemma, base)
    if reverse_calques:
        entry["heritage_status"]["reverse_calques"] = reverse_calques

    pronunciation = _kaikki_pronunciation(kaikki_lookup, lemma)
    if pronunciation:
        entry["pronunciation"] = pronunciation
    else:
        entry.pop("pronunciation", None)
    # #5077: the hydrated/published sections are the preserve baseline. Capture them
    # BEFORE recomputing so a gate that did not run can restore its confirmed content
    # instead of silently overwriting it with an offline-empty recomputation.
    existing_sections = entry.get("sections")
    # A published section that cites Soviet-era evidence is never a preserve baseline
    # (#8990, rule #M-6): the recompute wins, or the section stays held when it cannot run.
    soviet_withheld = set(legacy_withholding["by_section"]) & set(published_sections)
    baseline_sections = existing_sections if isinstance(existing_sections, dict) else {}
    # mphdict synonym groups are a local primary source.  A missing database is
    # the only did-not-run state; a present database with no matching set is an
    # authoritative empty result and may retract stale legacy chips.
    ulif_synonyms = _synonyms_ulif(conn, base)
    if not ulif_synonyms and fallback_base:
        ulif_synonyms = _synonyms_ulif(conn, fallback_base)
        if ulif_synonyms:
            ulif_synonyms = _with_base_source_label(ulif_synonyms, fallback_base)
    slovnyk_synonyms = _synonyms_slovnyk_sense_groups(base, slovnyk_cache)
    if not slovnyk_synonyms and fallback_base:
        slovnyk_synonyms = _synonyms_slovnyk_sense_groups(fallback_base, slovnyk_cache)
    synonyms_gate_ran = (
        bool(ulif_synonyms)
        or bool(slovnyk_synonyms)
        or _ulif_has_tables(conn)
        or mphdict_synonyms_available()
        or _slovnyk_gate_ran(slovnyk_cache, ("synonyms",))
    )
    idioms_gate_ran = _ulif_has_tables(conn) or _slovnyk_gate_ran(slovnyk_cache, _SLOVNYK_IDIOM_SLUGS)
    sections: dict[str, object] = {}
    gate_provenance: dict[str, str] = {}

    def _apply_section(name: str, new_section: dict[str, Any] | None, *, gate_ran: bool) -> None:
        resolved, outcome = _resolve_gated_section(new_section, baseline_sections.get(name), gate_ran=gate_ran)
        if name in soviet_withheld and _section_loses_items(published_sections[name], resolved):
            # Withdrawal is mandatory, but an unavailable replacement gate did not verify it.
            outcome = GATE_REJECTED if gate_ran else SOURCE_WITHDRAWN_UNVERIFIED
        if resolved:
            sections[name] = resolved
        if outcome:
            gate_provenance[name] = outcome

    # Prefer authoritative ULIF sense-split groups; fall back to slovnyk.me, then mphdict chips.
    synonyms = ulif_synonyms or slovnyk_synonyms
    if not synonyms:
        synonyms = _synonyms_mphdict(base)
        if not synonyms and fallback_base:
            synonyms = _synonyms_mphdict(fallback_base)
            if synonyms:
                synonyms = _with_base_source_label(synonyms, fallback_base)
    # Definition-pointer / closed-map synonyms (#5331): when the caller precomputed
    # reciprocal maps (enrich / worker_enrich / fill_local), merge them; otherwise
    # fall back to the per-lemma forward extractor (same contract as antonyms).
    synonym_relations = (
        pointer_synonym_relations
        if pointer_synonym_relations is not None
        else _definition_pointer_relations(
            conn,
            lemma,
            cache=slovnyk_cache,
        )
    )
    synonym_relations = [
        safe for relation in synonym_relations if (safe := _safe_relation_for_merge(relation)) is not None
    ]
    synonyms = _merge_synonym_relations(synonyms, synonym_relations)
    _apply_section("synonyms", synonyms, gate_ran=synonyms_gate_ran)
    antonyms = _antonyms_ulif(conn, base, entry_pos=entry_pos)
    if not antonyms and fallback_base:
        antonyms = _antonyms_ulif(conn, fallback_base, entry_pos=entry_pos)
        if antonyms:
            antonyms = _with_base_source_label(antonyms, fallback_base)
    if not antonyms:
        antonyms = _antonyms_wiktionary(conn, base, entry_pos=entry_pos)
        if not antonyms and fallback_base:
            antonyms = _antonyms_wiktionary(conn, fallback_base, entry_pos=entry_pos)
            if antonyms:
                antonyms = _with_base_source_label(antonyms, fallback_base)
    antonym_relations = (
        pointer_antonym_relations
        if pointer_antonym_relations is not None
        else _definition_antonym_relations(
            conn,
            lemma,
            cache=slovnyk_cache,
        )
    )
    antonym_relations = [
        safe for relation in antonym_relations if (safe := _safe_relation_for_merge(relation)) is not None
    ]
    antonyms = _merge_antonym_relations(antonyms, antonym_relations)
    # #5121: item membership is Вікісловник + local-db (offline-safe, gate always runs),
    # but the СУМ-20/ВТС pointer ANNOTATIONS ride the per-lemma slovnyk cache. When that
    # cache could not be consulted (offline + no newsum/vts slug), carry the published
    # pointer annotations forward per-item rather than silently dropping them; online or
    # cache-present the fresh recompute wins and nothing is carried.
    antonym_annotation_gate_ran = _slovnyk_gate_ran(slovnyk_cache, _SLOVNYK_ANTONYM_ANNOTATION_SLUGS)
    antonyms, antonym_annotation_outcome = _carry_over_pointer_annotations(
        antonyms, baseline_sections.get("antonyms"), gate_ran=antonym_annotation_gate_ran
    )
    # Antonyms are Вікісловник + lexicographer-pointer driven (local db); the membership
    # gate always runs, so authoritative local retractions apply even offline (finding 2).
    _apply_section("antonyms", antonyms, gate_ran=True)
    if antonym_annotation_outcome and "antonyms" in sections:
        # Distinct key so the annotation carry-over sits ALONGSIDE the membership outcome
        # and stays invisible to the item-count shrink gate (which reads real section names).
        gate_provenance["antonyms_annotations"] = antonym_annotation_outcome
    homonym_relations = (
        pointer_homonym_relations
        if pointer_homonym_relations is not None
        else _homonym_relations(
            conn,
            lemma,
            cache=slovnyk_cache,
        )
    )
    homonym_relations = [
        safe for relation in homonym_relations if (safe := _safe_relation_for_merge(relation)) is not None
    ]
    homonyms = _merge_homonym_relations(None, homonym_relations)
    # Homonyms come from СУМ numbering + approved corpus relation pairs (local db); the
    # gate always runs, so an offline run updates from local data (finding 2).
    _apply_section("homonyms", homonyms, gate_ran=True)
    paronym_relations = (
        pointer_paronym_relations if pointer_paronym_relations is not None else _paronym_relations(conn, lemma)
    )
    paronym_relations = [
        safe for relation in paronym_relations if (safe := _safe_relation_for_merge(relation)) is not None
    ]
    paronyms = _merge_paronym_relations(None, paronym_relations)
    # Paronyms come from local ZNO/cache pairs only (no slovnyk.me), so their gate runs
    # fully offline — retractions here are always authoritative.
    _apply_section("paronyms", paronyms, gate_ran=True)
    idioms = _idioms(conn, lemma, slovnyk_cache)
    _apply_section("idioms", idioms, gate_ran=idioms_gate_ran)
    proverbs_gate_ran = _slovnyk_gate_ran(slovnyk_cache, _SLOVNYK_PROVERB_SLUGS)
    proverbs = _proverbs_slovnyk(lemma, slovnyk_cache)
    if not proverbs and fallback_base:
        proverbs = _proverbs_slovnyk(fallback_base, slovnyk_cache)
    _apply_section("proverbs", proverbs, gate_ran=proverbs_gate_ran)
    usage_notes_gate_ran = _slovnyk_gate_ran(
        slovnyk_cache, _SLOVNYK_USAGE_NOTE_SLUGS + _SLOVNYK_USAGE_NOTE_CORRECTIVE_SLUGS
    )
    usage_notes = _usage_notes_slovnyk(lemma, slovnyk_cache)
    if not usage_notes and fallback_base:
        usage_notes = _usage_notes_slovnyk(fallback_base, slovnyk_cache)
    _apply_section("usage_notes", usage_notes, gate_ran=usage_notes_gate_ran)
    form_notes_gate_ran = _slovnyk_gate_ran(slovnyk_cache, _SLOVNYK_FORM_NOTE_SLUGS)
    form_notes = _form_notes_slovnyk(lemma, slovnyk_cache)
    if not form_notes and fallback_base:
        form_notes = _form_notes_slovnyk(fallback_base, slovnyk_cache)
    _apply_section("form_notes", form_notes, gate_ran=form_notes_gate_ran)
    if sections:
        entry["sections"] = _ordered_sections(sections, baseline_sections)
    else:
        entry.pop("sections", None)
    # gate_provenance is a CURRENT-RUN snapshot: it replaces any prior map wholesale so
    # each field reflects this run's consultation status (rejected / skipped-offline),
    # which is exactly the signal the verify_manifest shrink gate reads. It is not a
    # history log — a section confirmed this run drops its stale prior marker by design
    # (#5077 review finding 4; replacement chosen over a `previous` key for the smaller
    # diff and because the shrink gate only ever consults the current status).
    if gate_provenance:
        entry["gate_provenance"] = gate_provenance
    else:
        entry.pop("gate_provenance", None)
    block: dict[str, object] = {}
    ulif_stress = _stress_ulif(conn, lemma)
    if ulif_stress:
        block["stress"] = ulif_stress
    else:
        stressed_lemma = _stress_display_form(lemma)
        if stressed_lemma:
            block["stress"] = {"form": stressed_lemma, "source": _STRESS_SOURCE}
        else:
            kaikki_stress = _kaikki_stress(kaikki_lookup, lemma)
            if kaikki_stress:
                block["stress"] = kaikki_stress
    cefr = _cefr(conn, lemma)
    if cefr:
        block["cefr"] = cefr
    morph = _morphology(
        base,
        parent_hints=_entry_participle_hints(entry),
        available_lemmas=available_lemmas,
    )
    if morph:
        block["morphology"] = morph
    entry["heritage_status"] = _finalize_heritage_status(
        entry["heritage_status"],
        morphology=morph,
        definition_cards=definition_cards,
        headword=lemma,
    )
    meaning = _meaning(conn, lemma, kaikki_lookup=kaikki_lookup)
    if not meaning and fallback_base:
        meaning = _meaning(
            conn,
            fallback_base,
            kaikki_lookup=kaikki_lookup,
        )
        if meaning:
            meaning = _with_base_source_label(meaning, fallback_base)
    if _is_proper_noun_entry(entry):
        meaning = _proper_noun_wikipedia_meaning(lemma) or meaning
    if meaning:
        block["meaning"] = meaning
    if definition_cards:
        block["definition_cards"] = definition_cards
    etym = _etymology(conn, base, kaikki_lookup)
    if not etym and fallback_base:
        etym = _etymology(conn, fallback_base, kaikki_lookup)
        if etym:
            etym = _with_base_etymology_label(etym, fallback_base)
    if etym:
        block["etymology"] = etym
    literary = _literary_attestation(conn, lemma)
    if literary:
        block["literary_attestation"] = literary
    translation = _translation(
        conn,
        lemma,
        kaikki_lookup,
        entry_pos=entry_pos,
        gloss_hints=gloss_hints,
        slovnyk_cache=slovnyk_cache,
    )
    if not translation and fallback_base:
        fallback_slovnyk_cache = _slovnyk_cache(fallback_base)
        translation = _translation(
            conn,
            fallback_base,
            kaikki_lookup,
            entry_pos=entry_pos,
            gloss_hints=gloss_hints,
            slovnyk_cache=fallback_slovnyk_cache,
        )
        if translation:
            translation = _with_base_source_label(translation, fallback_base)
    if translation:
        block["translation"] = translation
    if block:
        sources = {v["source"] for v in block.values() if isinstance(v, dict) and v.get("source")}
        for card in definition_cards:
            if card.get("source"):
                sources.add(str(card["source"]))
        for section in sections.values():
            if isinstance(section, dict) and section.get("source"):
                sources.add(str(section["source"]))
        block["sources"] = sorted(sources)
        entry["enrichment"] = block
    else:
        entry.pop("enrichment", None)

    filled_anchor = _fill_learner_english_anchor_from_slovnyk_cache(entry, lemma, slovnyk_cache)

    apply_manifest_sense_honesty(entry)

    wiki_ref = _wiki_reference(lemma, block.get("literary_attestation"))
    if wiki_ref:
        entry["wiki_reference"] = wiki_ref
    else:
        entry.pop("wiki_reference", None)

    # Source blocks can belong to shared caches. Normalize the produced entry
    # without rewriting those inputs or the generic recovery-byte writer.
    attributed = deepcopy(entry)
    attribution_changed = apply_entry_attribution(attributed)
    if attribution_changed:
        entry.clear()
        entry.update(attributed)
    violation = soviet_citation_learner_violation(entry)
    if violation:
        raise ValueError(f"newly enriched entry {lemma!r} has an unflagged СУМ-11 citation: {violation}")
    return bool(block or sections or pronunciation or wiki_ref or filled_anchor or attribution_changed)


def enrich(
    manifest_path: Path | None = None,
    fingerprint_path: Path | None = None,
) -> tuple[int, int]:
    """Enrich the Atlas manifest, honoring the caller's offline setting.

    When ``LEXICON_USE_RUNNER=1``, delegates to the PR1 offline runner (streaming
    staging, sealed CEFR/relations, side DBs, hard-capped workers). Otherwise
    uses the sealed CEFR + relation phases in-process (same semantics; foundation
    for #5331) with optional side DBs under ``data/lexicon/side/``.
    """
    target_manifest = Path(manifest_path) if manifest_path is not None else MANIFEST
    target_fingerprint = Path(fingerprint_path) if fingerprint_path is not None else DEFAULT_FINGERPRINT
    if os.environ.get("LEXICON_USE_RUNNER", "").strip() in {"1", "true", "yes", "on"}:
        from scripts.lexicon.runner.memory import MemoryPolicy
        from scripts.lexicon.runner.offline_engine import enrich_offline_slice

        work = ROOT / "data" / "lexicon" / "runner_work"
        # offline_engine warms GRAC via ``_ensure_grac_frequency_cache`` before seal.
        result = enrich_offline_slice(
            manifest_path=target_manifest,
            sources_db=SOURCES_DB,
            kaikki_json=artifact_path("lexicon_kaikki", "lexicon/kaikki_uk_lookup.json"),
            work_dir=work,
            output_path=target_manifest,
            grac_cache=_load_grac_frequency_cache(),
            memory_policy=MemoryPolicy(),
            require_memory_self_test=True,
        )
        if result.get("error"):
            # Includes the paradigm stress gate; the runner wrote no manifest.
            raise ValueError(f"offline runner refused: {result['error']}: {result.get('detail')}")
        return int(result["completed"]), int(result["entry_count"])

    from scripts.lexicon.runner.phase_cefr import (
        apply_sealed_cefr_to_engine_cache,
        cefr_candidate_words,
        load_sealed_cefr_map,
        sealed_cefr_precompute,
    )
    from scripts.lexicon.runner.phase_relations import (
        extract_and_close_relations,
        load_closed_relations_by_headword,
    )
    from scripts.lexicon.runner.side_db import (
        BallaReverseSideDb,
        DmklingerSideDb,
        KaikkiSideDb,
        build_balla_reverse_side_db,
        build_dmklinger_side_db,
        build_kaikki_side_db,
    )
    from scripts.lexicon.runner.stream_manifest import (
        StreamingCandidateWriter,
        stage_manifest_to_sqlite,
        stream_manifest_entries_sqlite,
    )

    side_dir = ROOT / "data" / "lexicon" / "side"
    side_dir.mkdir(parents=True, exist_ok=True)
    work_dir = ROOT / "data" / "lexicon" / "runner_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    staged = stage_manifest_to_sqlite(target_manifest, work_dir / "staged_manifest.sqlite")
    # Reviewed synonym verdicts are first-class corpus facts for the manifest.
    load_approved_synonym_verdicts(SOURCES_DB)
    conn = _open_readonly(SOURCES_DB)
    enriched = 0
    entries: list[dict[str, Any]] = []
    citation_violations: list[str] = []
    try:
        balla_art = build_balla_reverse_side_db(
            conn,
            side_dir / "balla_reverse.sqlite",
            candidate_keys=_balla_reverse_candidate_keys,
            headword_fn=_balla_reverse_headword,
            segment_fn=_balla_reverse_definition_segments,
            token_re=_BALLA_REVERSE_UKRAINIAN_TOKEN_RE,
        )
        dmk_art = build_dmklinger_side_db(
            conn,
            side_dir / "dmklinger.sqlite",
            key_fn=_dmklinger_key,
        )
        kaikki_art = build_kaikki_side_db(
            artifact_path("lexicon_kaikki", "lexicon/kaikki_uk_lookup.json"), side_dir / "kaikki.sqlite"
        )
        _install_balla_side_db(BallaReverseSideDb(Path(balla_art.path)))
        _install_dmklinger_side_db(DmklingerSideDb(Path(dmk_art.path)))
        kaikki_lookup = KaikkiSideDb(Path(kaikki_art.path)).as_mapping_proxy()

        entries = list(stream_manifest_entries_sqlite(Path(staged["path"])))
        _normalize_manifest_entries({"entries": entries})
        available_lemmas = {
            _lemma_key(str(entry.get("lemma") or "")) for entry in entries if str(entry.get("lemma") or "").strip()
        }

        cefr_path = work_dir / "seals" / "cefr.sqlite"
        unique_words = cefr_candidate_words(
            (str(e.get("lemma") or "") for e in entries),
            puls_cefr_fn=lambda lemma: _puls_cefr(conn, lemma),
            grac_lookup_key_fn=_grac_lookup_key,
        )
        _ensure_grac_frequency_cache(unique_words)
        sealed_cefr_precompute(
            lemmas=(str(e.get("lemma") or "") for e in entries),
            puls_cefr_fn=lambda lemma: _puls_cefr(conn, lemma),
            grac_lookup_key_fn=_grac_lookup_key,
            grac_cache=_load_grac_frequency_cache(),
            output_db=cefr_path,
        )
        apply_sealed_cefr_to_engine_cache(load_sealed_cefr_map(cefr_path), _CEFR_ESTIMATE_LEVEL_BY_KEY)

        headwords = _manifest_headwords({"entries": entries})
        rel_path = work_dir / "seals" / "relations.sqlite"
        extract_and_close_relations(
            entries=entries,
            extractors={
                "synonym": lambda entry: _definition_pointer_relations(conn, str(entry.get("lemma") or "")),
                "antonym": lambda entry: _definition_antonym_relations(conn, str(entry.get("lemma") or "")),
                "homonym": lambda entry: _homonym_relations(conn, str(entry.get("lemma") or "")),
                "paronym": lambda entry: _paronym_relations(conn, str(entry.get("lemma") or "")),
            },
            headwords=headwords,
            canonical_term_fn=_canonical_synonym_term,
            vesum_valid_fn=_vesum_valid_synonym,
            output_db=rel_path,
            reciprocal_kinds=frozenset({"synonym", "antonym"}),
        )
        pointer_synonym_relations = load_closed_relations_by_headword(rel_path, kind="synonym")
        pointer_antonym_relations = load_closed_relations_by_headword(rel_path, kind="antonym")
        pointer_homonym_relations = load_closed_relations_by_headword(rel_path, kind="homonym")
        pointer_paronym_relations = load_closed_relations_by_headword(rel_path, kind="paronym")
        # Corpus pairs remain a separate map (same as legacy enrich); closure seal
        # covers dictionary pointer reciprocity. Corpus edges are cohort-local.
        corpus_relations = _corpus_relation_pairs_by_headword(conn, {"entries": entries})

        for entry in entries:
            entry_key = _canonical_synonym_term(str(entry.get("lemma") or ""))
            corpus_for_entry = corpus_relations.get(entry_key or "", {})
            try:
                if enrich_entry(
                    entry,
                    conn,
                    kaikki_lookup,
                    pointer_synonym_relations=[
                        *pointer_synonym_relations.get(entry_key or "", []),
                        *corpus_for_entry.get("synonym", []),
                    ],
                    pointer_antonym_relations=[
                        *pointer_antonym_relations.get(entry_key or "", []),
                        *corpus_for_entry.get("antonym", []),
                    ],
                    pointer_homonym_relations=[
                        *pointer_homonym_relations.get(entry_key or "", []),
                        *corpus_for_entry.get("homonym", []),
                    ],
                    pointer_paronym_relations=[
                        *pointer_paronym_relations.get(entry_key or "", []),
                        *corpus_for_entry.get("paronym", []),
                    ],
                    available_lemmas=available_lemmas,
                ):
                    enriched += 1
            except ValueError as exc:
                if not str(exc).startswith("newly enriched entry "):
                    raise
                citation_violations.append(f"{entry['lemma']!r}: {exc}")
    finally:
        conn.close()
        _install_balla_side_db(None)
        _install_dmklinger_side_db(None)
        _BALLA_REVERSE_INDEX.clear()

    if citation_violations:
        raise ValueError("unflagged citations in enriched entries:\n" + "\n".join(citation_violations))

    from scripts.lexicon.validate_paradigm_stress import validate_manifest_stress

    stress_report = validate_manifest_stress({"entries": entries}, verify_lemma_fn=verify_lemma)
    print(f"Paradigm stress: {stress_report['disagreement_count']} disagreements / {stress_report['rows']} rows")
    if stress_report["disagreement_count"]:
        raise ValueError(
            "paradigm stress disagrees with lemma+tag authority: " + json.dumps(stress_report, ensure_ascii=False)
        )

    fingerprint_payload = write_fingerprint(target_fingerprint, root=ROOT)
    with StreamingCandidateWriter(
        target_manifest,
        meta={
            "enrichment_generated": True,
            "manifest_fingerprint": {
                "schema_version": fingerprint_payload["schema_version"],
                "fingerprint": fingerprint_payload["fingerprint"],
            },
            "cohort_digest": staged["cohort_digest"],
        },
    ) as writer:
        for entry in entries:
            writer.write_entry(_clean_html_entities_in_obj(entry))  # type: ignore[arg-type]
    return enriched, len(entries)


def apply_cached_usage_notes(manifest: dict[str, Any]) -> int:
    """Fill empty usage notes from matching v4 cache files; never fetch or write caches.

    Preserve populated sections and every unrelated field. Missing, incompatible,
    or mismatched caches provide no evidence and leave the entry untouched.
    """
    added = 0
    for entry in manifest["entries"]:
        sections = entry.get("sections") or {}
        if (sections.get("usage_notes") or {}).get("items"):
            continue
        lemma = entry["lemma"]
        cache = _load_current_slovnyk_cache_file(_slovnyk_cache_path(lemma))
        if not cache or cache.get("lookup_word") != _slovnyk_lookup_word(lemma):
            continue
        notes = _usage_notes_slovnyk(lemma, cache)
        if notes:
            sections["usage_notes"] = notes
            entry["sections"] = sections
            # This section now has positive local evidence.
            entry.get("gate_provenance", {}).pop("usage_notes", None)
            added += 1
    return added


def apply_cached_proverbs(manifest: dict[str, Any]) -> int:
    """Fill empty proverbs from matching current caches without fetching."""
    added = 0
    for entry in manifest["entries"]:
        sections = entry.get("sections") or {}
        if (sections.get("proverbs") or {}).get("items"):
            continue
        lemma = entry["lemma"]
        cache = _load_current_slovnyk_cache_file(_slovnyk_cache_path(lemma))
        if not cache or cache.get("lookup_word") != _slovnyk_lookup_word(lemma):
            continue
        proverbs = _proverbs_slovnyk(lemma, cache)
        if proverbs and proverbs.get("items"):
            sections["proverbs"] = proverbs
            entry["sections"] = sections
            entry.get("gate_provenance", {}).pop("proverbs", None)
            added += 1
    return added


def apply_cached_synsets(manifest: dict[str, Any]) -> int:
    """Fill empty sense groups, preserving existing flat synonyms and metadata."""
    added = 0
    for entry in manifest["entries"]:
        sections = entry.get("sections") or {}
        synonyms = sections.get("synonyms") or {}
        if synonyms.get("synsets"):
            continue
        lemma = entry["lemma"]
        cache = _load_current_slovnyk_cache_file(_slovnyk_cache_path(lemma))
        if not cache or cache.get("lookup_word") != _slovnyk_lookup_word(lemma):
            continue
        synsets = _synonyms_slovnyk_sense_groups(lemma, cache)
        if synsets and synsets.get("synsets"):
            synonyms["synsets"] = synsets["synsets"]
            for key in ("items", "source", "source_urls"):
                if key not in synonyms and key in synsets:
                    synonyms[key] = synsets[key]
            sections["synonyms"] = synonyms
            entry["sections"] = sections
            entry.get("gate_provenance", {}).pop("synonyms", None)
            added += 1
    return added


# Screen the printed text itself. A bare pioneer reference is ambiguous.
_STAGE_A_IDEOLOGY = re.compile(
    r"(?<![^\W\d_])(?:ленін|більшов|радянськ|соціалістичн|комуністичн|пролетар|маркс|комсомол|"
    r"колективіз|срср|кпрс|кпу|вкп|жовтнев|усуспільнення засобів виробництва|авангардна роль)"
)


def _screen_stage_a(lemma: str, pos: str, text: str) -> str:
    """Check the printed words without rewriting the quotation."""
    from scripts.lexicon.source_heteronyms import is_pointer_only, plain
    from scripts.verification.vesum import verify_words

    if not text.strip() or is_pointer_only(text) or _xref_target_lemmas(text, lemma):
        return "pointer_only"
    body = plain(text)
    if _STAGE_A_IDEOLOGY.search(body) or cites_soviet_dictionary_outside_context(text):
        return "soviet_framing"
    if "давньоруськ" in body:
        return "needs_historical_context"
    if re.fullmatch(r"\((?:(?:у|в|за|з) [^;–—]+|.*фразеологічн.*|.*фразеологізм.*)\)", body):
        return "usage_without_meaning"
    # Usage abbreviations are printed labels, not inflected vocabulary.
    prose = re.sub(r"(?<!\w)(?:перев|арх|діал|заст|розм|рідко|спец|спорт|літ|мед|мат|метеор|муз|хім|признач|знач|стос)\.", "", body)
    tokens = re.findall(r"[^\W\d_]+(?:[’ʼ'-][^\W\d_]+)*", prose)
    if not tokens or re.search("[a-zыэёъ]", body):
        return "unsupported_wording"
    words = verify_words([lemma, *tokens])
    if not any(row["lemma"] == lemma and row["pos"] == pos for row in words[lemma]):
        return "vesum_head_or_pos"
    if not all(words.values()):
        return "vesum_word"
    named = set(CURATED_CALQUES) | set(SENSE_RESTRICTED_CALQUES) | set(PHRASAL_CALQUES)
    named.update(_get_heritage_pairs_data()[0])
    if (named.intersection(words) or any(row["lemma"] in named for rows in words.values() for row in rows)
            or any(" " in phrase and f" {phrase} " in f" {' '.join(tokens)} " for phrase in named)):
        return "named_calque"
    return ""


def stage_a_reading(
    conn: SQLiteConnection, lemma: str, pos: str, stress: str | None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str]:
    """Return a secure reading, its optional card and one mutually exclusive disposition."""
    from scripts.lexicon.source_heteronyms import (
        ULIF_LABEL,
        ULIF_URL,
        LookupUnavailable,
        checked_reading,
        definition_digest,
        official_gap,
        qualify_register,
    )

    try:
        tag = {"adjective": "adj", "adverb": "adv"}.get(pos, pos)
        reading, reason = checked_reading(conn, lemma, tag, stress)
        if not reading:
            return None, None, reason
        text = reading["meaning"]
        if not isinstance(text, str):
            return reading, None, "missing_ulif_field"
        card: dict[str, Any] | None
        if text.strip():
            card = {"id": "ulif-short", "source": ULIF_LABEL, "source_url": ULIF_URL, "definitions": [text]}
        else:
            card, reason = official_gap(conn, reading)
            if not card:
                return reading, None, reason
        if reason := _screen_stage_a(lemma, tag, card["definitions"][0]):
            return reading, None, reason
        if reason := qualify_register(conn, reading, card):
            return reading, None, reason
        card["binding"] = {key: value for key, value in reading.items() if key != "meaning"}
        card["binding"].update(pos=pos, ulif_gap=not text.strip())
        card["projection_sha256"] = definition_digest(card)
        return reading, card, card["id"]
    except (OSError, sqlite3.Error, ValueError, TypeError, KeyError) as exc:
        raise LookupUnavailable(f"Stage A source read failed for {lemma}") from exc


def _audited_roles(index: dict[str, Any], supplement: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Disjoint author packets, with independent disputes taking precedence."""
    from scripts.lexicon.source_heteronyms import LookupUnavailable

    items = index["readings"] + supplement["new_rows"]
    disputed = set(supplement["disputed_entry_ids_to_hold"])
    ids = {item["entry_id"] for item in items}
    roles = {item["slug"]: item for item in items}
    if (supplement["baseline_proof_sha256"] != index["author_role_proof_sha256"]
            or len(ids) != len(items) or len(roles) != len(items) or not disputed <= ids):
        raise LookupUnavailable("Stage A role audit identity mismatch")
    # Keep excerpts in the sealed source packets. Each census row references
    # the exact packet and source record without duplicating review prose.
    keys = ("entry_id", "role", "short_text_sha256", "source_response_sha256",
            "role_input_index", "adjudication_result_sha256")
    return {
        slug: {**{k: item[k] for k in keys}, "disputed": item["entry_id"] in disputed}
        for slug, item in roles.items()
    }


def _qualify_short(
    reading: dict[str, Any], role: dict[str, Any] | None,
) -> str:
    """The parser's short field also contains spelling notes and pointers."""
    from scripts.lexicon.source_heteronyms import LookupUnavailable

    if role is None:
        return "missing_role"
    if (role["entry_id"] != reading["entry_id"]
            or role["source_response_sha256"] != reading["response_sha256"]
            or role["short_text_sha256"] != hashlib.sha256(reading["meaning"].encode()).hexdigest()):
        raise LookupUnavailable("Stage A role and selected ULIF source disagree")
    if role.get("disputed") and role["role"] == "meaning":
        return "role_disputed"
    return "" if role["role"] == "meaning" else "role_" + role["role"]


_STAGE_A_KAIKKI_POS = {
    "noun": "noun", "verb": "verb", "adj": "adj", "adjective": "adj", "adv": "adv", "adverb": "adv",
}
_STAGE_A_RARE_TAGS = frozenset({"rare", "archaic", "dated", "obsolete", "dialectal", "historical"})
_STAGE_A_SKIP_SENSE_TAGS = frozenset({"form-of", "alt-of", "misspelling", "soft-redirect"})
_STAGE_A_RUSSIAN_LETTERS_RE = re.compile(r"[ыэёъЫЭЁЪ]")
_STAGE_A_TOKEN_RE = re.compile(r"[А-Яа-яІіЇїЄєҐґ\u0301’ʼ'-]+")
_STAGE_A_ABBREV_GLOSS_RE = re.compile(
    r"^(?:dim|aug|pl|sg|gen|dat|acc|ins|loc|voc|perf|impf|masc|fem|neut|"
    r"obs|arch|dial|coll|fig|lit|poet|bot|zool|anat|med|tech|chem|phys|math|"
    r"mus|mil|eccl|hist|geog|attr|adv|adj|prep|conj|part|interj|pron|num)\.?$",
    re.IGNORECASE,
)
_STAGE_A_DANGLING_ETYM_RE = re.compile(
    r"^(?:(?:the\s+)?same\s+as\s+etymology\s+\d+\b|see\s+etymology\s+\d+\b|see\s+.+$)",
    re.IGNORECASE,
)
_STAGE_A_SUM20_MARKED_RE = re.compile(
    r"(?:^|[\s,(])(заст|діал|рідко|розм|спец|текст|нар\.-поет|вульг|зневажл|жарт)(?:\.|[\s,)]|$)",
)
_STAGE_A_ULIF_ITALIC_CONNECTOR_RE = re.compile(
    r"^(?:і|й|або|чи|рідше|тж|також|перев\.|і т\.\s*ін\.|та\s+ін\.)$",
)


def _stage_a_clean_ulif_text(text: str) -> str:
    """Normalize repeated combining acutes and token spacing in ULIF phraseology."""
    cleaned = re.sub(r"\u0301+", "\u0301", text.replace("\xa0", " "))
    cleaned = re.sub(r"\s+([,.;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"([(\[«“])\s+", r"\1", cleaned)
    cleaned = re.sub(r"\s+([)\]»”])", r"\1", cleaned)
    cleaned = re.sub(r"(?<=[^\W\d_])\s+-\s+(?=[^\W\d_])", "-", cleaned)
    cleaned = re.sub(r"\s+’\s+", "’", cleaned)
    return re.sub(r"\s+", " ", cleaned).strip()


def _stage_a_clean_etymology_text(text: str) -> str:
    """Strip Kaikki wrapper noise and reject dangling pointer-only etymologies."""
    etym = clean_html_entities(text.strip())
    if etym.startswith("Etymology tree\n"):
        parts = [part.strip() for part in etym.split("\n\n") if part.strip()]
        etym = parts[-1] if len(parts) > 1 else ""
    etym = re.sub(
        r"^See the etymology of the corresponding lemma form\.?\s*",
        "",
        etym,
        flags=re.IGNORECASE,
    ).strip()
    if not etym or _STAGE_A_DANGLING_ETYM_RE.match(etym):
        return ""
    if not (_kaikki_etymology_text_is_usable(etym) and _kaikki_etymology_is_decolonized(etym)):
        return ""
    if _STAGE_A_IDEOLOGY.search(etym.lower()) or cites_soviet_dictionary_outside_context(etym):
        return ""
    return etym


def _stage_a_clean_english_glosses(raw_en: Any) -> list[str]:
    """Drop bare abbreviation labels (e.g. 'Dim') and stray sense numbers from English glosses."""
    if not isinstance(raw_en, list):
        return []
    cleaned: list[str] = []
    for item in raw_en:
        if not isinstance(item, str):
            continue
        text = re.sub(r"\s+", " ", item).strip()
        if not text:
            continue
        # Split inline sense numbers like "sterilizer 2. pressure bomb" if present.
        sub_parts = re.split(r"\s+[2-9]\.\s+", text) if re.search(r"\s+[2-9]\.\s+", text) else [text]
        for part in sub_parts:
            part = re.sub(r"^\d+\.\s*", "", part).strip()
            if not part or _STAGE_A_ABBREV_GLOSS_RE.match(part) or re.fullmatch(r"\d+[.)]?", part):
                continue
            if part not in cleaned:
                cleaned.append(part)
    return cleaned


def _stage_a_kaikki_index(
    lemmas: set[str], *, path: Path | None = None,
) -> tuple[dict[tuple[str, str], list[dict[str, Any]]], set[str]]:
    """Index stressed-headword Kaikki/Wiktionary rows for exact case-sensitive lemmas.

    Returns ``(by_lemma_pos, capitalized_proper_lemmas)`` so proper-noun Wiktionary
    entries (e.g. ``Одіссея``) never leak into common-noun articles (``одіссея``).
    """
    source_path = path
    if source_path is None:
        env_path = os.environ.get("KAIKKI_UK_JSONL_PATH")
        source_path = Path(env_path) if env_path else (Path.home() / ".cache" / "learn-ukrainian-kaikki" / "kaikki-uk.jsonl")
    if not source_path.is_file():
        print(
            f"WARNING: Stage A Kaikki JSONL not found at {source_path}; "
            "per-reading Kaikki English/etymology and proper-noun cross-checks are unavailable",
            file=sys.stderr,
        )
        return {}, set()
    lower_targets = {lemma.lower() for lemma in lemmas}
    by_lemma_pos: dict[tuple[str, str], list[dict[str, Any]]] = {}
    proper_lemmas: set[str] = set()
    with source_path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if not isinstance(obj, dict):
                continue
            word = str(obj.get("word") or "").strip()
            if not word or word.lower() not in lower_targets:
                continue
            raw_pos = str(obj.get("pos") or "").strip().lower()
            if word != word.lower() or raw_pos == "name":
                proper_lemmas.add(word.lower())
            if word not in lemmas:
                continue
            pos = _STAGE_A_KAIKKI_POS.get(raw_pos)
            if not pos:
                continue
            canons = sorted({
                str(f.get("form") or "").strip().lower()
                for f in (obj.get("forms") or [])
                if isinstance(f, dict) and "canonical" in (f.get("tags") or []) and str(f.get("form") or "").strip()
            })
            if not canons:
                continue
            glosses: list[str] = []
            non_rare_glosses: list[str] = []
            all_tags: list[set[str]] = []
            for sense in obj.get("senses") or []:
                if not isinstance(sense, dict):
                    continue
                tags = {str(t) for t in (sense.get("tags") or [])}
                if tags & _STAGE_A_SKIP_SENSE_TAGS:
                    continue
                sense_glosses = _stage_a_clean_english_glosses(sense.get("glosses"))
                if not sense_glosses:
                    continue
                all_tags.append(tags)
                is_rare_sense = bool(tags & _STAGE_A_RARE_TAGS)
                for gloss in sense_glosses:
                    if gloss not in glosses:
                        glosses.append(gloss)
                    if not is_rare_sense and gloss not in non_rare_glosses:
                        non_rare_glosses.append(gloss)
            etym = _stage_a_clean_etymology_text(str(obj.get("etymology_text") or ""))
            by_lemma_pos.setdefault((word, pos), []).append({
                "canons": canons,
                "glosses": glosses,
                "non_rare_glosses": non_rare_glosses,
                "non_rare_senses": sum(1 for tags in all_tags if not (tags & _STAGE_A_RARE_TAGS)),
                "all_rare": bool(all_tags) and all(bool(tags & _STAGE_A_RARE_TAGS) for tags in all_tags),
                "etymology": etym,
            })
    return by_lemma_pos, proper_lemmas


def _stage_a_sum20_reading_stats(conn: SQLiteConnection, lemma: str) -> dict[str, dict[str, Any]]:
    """Collect per-stressed-headword СУМ-20 register marker, text length, and mirror order."""
    from scripts.wiki.sum20_official import normalize_sum20_lookup

    key_lookup = normalize_sum20_lookup(lemma)
    out: dict[str, dict[str, Any]] = {}
    try:
        rows = conn.execute(
            "SELECT stressed_headword, grammar, definition_text, article_text "
            "FROM sum20_articles WHERE normalized_lookup_key=? "
            "AND (quarantine_reason IS NULL OR quarantine_reason='')",
            (key_lookup,),
        ).fetchall()
    except sqlite3.Error:
        rows = []
    for hw, gram, dtxt, atxt in rows:
        key = str(hw or "").lower().strip()
        if not key:
            continue
        header = str(gram or "").lower()
        body = str(atxt or dtxt or "")
        first_sense = body[:140].lower()
        mark = _STAGE_A_SUM20_MARKED_RE.search(header) or _STAGE_A_SUM20_MARKED_RE.search(first_sense.split(".")[0])
        out[key] = {"marked": mark.group(1) if mark else None, "len": len(body), "mirror_first": False}
    try:
        mirror_rows = conn.execute(
            "SELECT article_text FROM sum20_mirror_articles WHERE normalized_lookup_key=?",
            (key_lookup,),
        ).fetchall()
    except sqlite3.Error:
        mirror_rows = []
    head_pat = re.compile(r"\b([А-ЯІЇЄҐ][А-ЯІЇЄҐ\u0301\-'’]+)(?=,|\s+\d|\s+[а-яіїєґ])")
    lemma_l = lemma.lower()
    for (atxt,) in mirror_rows:
        txt = str(atxt or "")
        hits = [
            (m.start(), m.group(1))
            for m in head_pat.finditer(txt)
            if m.group(1).replace("\u0301", "").lower() == lemma_l and "\u0301" in m.group(1)
        ]
        for i, (pos_idx, hw) in enumerate(hits):
            end = hits[i + 1][0] if i + 1 < len(hits) else len(txt)
            seg = txt[pos_idx:end]
            key = hw.lower()
            m_end = re.search(r"\.\s+(?=[А-ЯІЇЄҐ])", seg)
            head_snippet = (seg[:m_end.start()] if m_end else seg[:120]).lower()
            # Also check leading register tags right after "1." (e.g. "1. заст., розм.")
            s1_match = re.search(r"\b1\.\s+([^.]{1,50})", seg[:180])
            s1_prefix = s1_match.group(1).lower() if s1_match else ""
            mark = _STAGE_A_SUM20_MARKED_RE.search(head_snippet) or (
                _STAGE_A_SUM20_MARKED_RE.match(s1_prefix.strip()) if s1_prefix else None
            )
            prev = out.get(key)
            if not prev or len(seg) > prev["len"]:
                out[key] = {
                    "marked": mark.group(1) if mark else (prev["marked"] if prev else None),
                    "len": len(seg),
                    "mirror_first": (i == 0),
                }
            else:
                if i == 0:
                    prev["mirror_first"] = True
                if not prev["marked"] and mark:
                    prev["marked"] = mark.group(1)
    return out


def _stage_a_balla_cross_matches_sibling(
    conn: SQLiteConnection,
    glosses: list[str],
    own_meaning: str,
    sibling_meanings: list[str],
) -> bool:
    """Detect a single-word Kaikki gloss whose Balla EN->UK translation names a sibling reading."""
    if len(glosses) != 1 or not sibling_meanings:
        return False
    word = glosses[0].strip().lower()
    if not re.fullmatch(r"[a-z]{2,24}", word):
        return False
    try:
        rows = conn.execute(
            "SELECT definition FROM balla_en_uk WHERE lower(word)=? LIMIT 3",
            (word,),
        ).fetchall()
    except sqlite3.Error:
        return False
    if not rows:
        return False
    balla_tokens = {
        tok.replace("\u0301", "").lower()
        for (defn,) in rows
        for tok in _STAGE_A_TOKEN_RE.findall(str(defn or ""))
        if len(tok.replace("\u0301", "")) >= 3
    }
    stop = {"від", "для", "про", "при", "над", "під", "без", "або", "який", "щось", "хтось"}
    own_tokens = {
        tok.replace("\u0301", "").lower()
        for tok in _STAGE_A_TOKEN_RE.findall(own_meaning)
        if len(tok.replace("\u0301", "")) >= 3 and tok.replace("\u0301", "").lower() not in stop
    }
    sib_tokens = {
        tok.replace("\u0301", "").lower()
        for sm in sibling_meanings
        for tok in _STAGE_A_TOKEN_RE.findall(sm)
        if len(tok.replace("\u0301", "")) >= 3 and tok.replace("\u0301", "").lower() not in stop
    }
    return bool(sib_tokens & balla_tokens) and not bool(own_tokens & balla_tokens)


def _stage_a_kaikki_matches(
    kaikki_index: dict[tuple[str, str], list[dict[str, Any]]],
    lemma: str, pos: str, head: str, *, allow_dual_stress: bool = False,
) -> list[dict[str, Any]]:
    tag = _STAGE_A_KAIKKI_POS.get(pos, pos)
    records = kaikki_index.get((lemma, tag)) or []
    head_l = head.lower()
    exact = [rec for rec in records if rec["canons"] == [head_l]]
    if exact:
        return exact
    if allow_dual_stress and len(records) == 1 and head_l in records[0]["canons"]:
        return records
    return []


def _stage_a_reading_translation(
    conn: SQLiteConnection, lemma: str, pos: str, head: str,
    kaikki_index: dict[tuple[str, str], list[dict[str, Any]]], *,
    allow_dual_stress: bool = False,
    multi_reading: bool = False,
    sum20_stats: dict[str, dict[str, Any]] | None = None,
    own_meaning: str = "",
    sibling_meanings: list[str] | None = None,
    sibling_heads: list[str] | None = None,
) -> dict[str, Any] | None:
    """Return stressed-headword-bound English from Kaikki/Wiktionary or dmklinger."""
    bilingual_pos = {"adj": "adjective", "adv": "adverb"}.get(pos, pos)
    head_l = head.lower()
    s20 = sum20_stats or {}
    own_s20 = s20.get(head_l)
    own_marked = own_s20["marked"] if own_s20 else None
    is_rare_sum20 = own_marked in {"заст", "рідко", "діал"}

    matches = _stage_a_kaikki_matches(kaikki_index, lemma, pos, head, allow_dual_stress=allow_dual_stress)
    glosses: list[str] = []
    for rec in matches:
        source_glosses = rec["non_rare_glosses"] if (multi_reading and is_rare_sum20) else rec["glosses"]
        for gloss in source_glosses:
            if gloss not in glosses:
                glosses.append(gloss)
    if glosses:
        if (
            multi_reading
            and is_rare_sum20
            and _stage_a_balla_cross_matches_sibling(conn, glosses, own_meaning, sibling_meanings or [])
        ):
            return None
        return {"en": glosses[:6], "source": KAIKKI_SOURCE, "pos": bilingual_pos}
    if multi_reading and is_rare_sum20 and matches:
        # Kaikki attested this exact rare/dated stress homograph only with rare/dated senses;
        # do not fall back to dmklinger (derived from Wiktionary) and re-introduce the same gloss.
        return None
    try:
        rows = conn.execute(
            "SELECT id, translations FROM dmklinger_uk_en WHERE word=? AND pos=?",
            (head, bilingual_pos),
        ).fetchall()
    except sqlite3.Error:
        rows = []
    if len(rows) == 1:
        parsed = _stage_a_clean_english_glosses(_parse_translations(rows[0][1]))[:6]
        if parsed:
            if multi_reading and len(parsed) > 1:
                # Guard against dmklinger collapsing multiple stress homographs into one row.
                try:
                    distinct_dmk = conn.execute(
                        "SELECT COUNT(DISTINCT word) FROM dmklinger_uk_en "
                        "WHERE replace(lower(word), char(769), '')=? AND pos=?",
                        (lemma.lower(), bilingual_pos),
                    ).fetchone()[0]
                except sqlite3.Error:
                    distinct_dmk = 1
                if distinct_dmk <= 1:
                    own_len = own_s20["len"] if own_s20 else 0
                    for sib_head in (sibling_heads or []):
                        sib_l = sib_head.lower()
                        if sib_l == head_l:
                            continue
                        sib_s20 = s20.get(sib_l)
                        sib_has_kaikki = bool(_stage_a_kaikki_matches(kaikki_index, lemma, pos, sib_head))
                        if sib_s20 and sib_s20["len"] > own_len and not sib_has_kaikki:
                            return None
            return {"en": parsed, "source": _TRANSLATION_SOURCE, "pos": bilingual_pos}
    return None


def _stage_a_reading_etymology(
    lemma: str, pos: str, head: str,
    kaikki_index: dict[tuple[str, str], list[dict[str, Any]]], *, allow_dual_stress: bool = False,
) -> dict[str, Any] | None:
    """Return decolonized, stressed-headword-bound Kaikki etymology when unique."""
    matches = _stage_a_kaikki_matches(kaikki_index, lemma, pos, head, allow_dual_stress=allow_dual_stress)
    if len(matches) == 1 and matches[0]["etymology"]:
        return {"text": matches[0]["etymology"], "source": KAIKKI_SOURCE}
    return None


def _stage_a_parse_ulif_idiom_html(raw_html: str) -> tuple[str, str]:
    """Extract the full bold idiom heading (across inline italic qualifiers) and remainder."""
    stripped = re.sub(r"</?a\b[^>]*>", "", raw_html)
    stripped = re.sub(r"^<p\b[^>]*>|</p>$", "", stripped.strip()).strip()
    bold = False
    ital = False
    segs: list[tuple[bool, bool, str]] = []
    for part in re.split(r"(<[^>]+>)", stripped):
        if not part:
            continue
        low = part.lower()
        if low == "<b>":
            bold = True
        elif low == "</b>":
            bold = False
        elif low == "<i>":
            ital = True
        elif low == "</i>":
            ital = False
        elif part.startswith("<"):
            continue
        else:
            segs.append((bold, ital, part))

    limit = len(segs)
    paren_depth = 0
    for idx, (is_bold, is_ital, txt) in enumerate(segs):
        if is_bold and not is_ital and re.fullmatch(r"\s*\d+\.\s*", txt):
            limit = idx
            break
        if not is_bold and not is_ital and re.search(r"[А-Яа-яІіЇїЄєҐґ]", txt):
            limit = idx
            break
        if is_ital and not is_bold and paren_depth <= 0 and idx > 0:
            norm_it = txt.replace("\xa0", " ").strip()
            if not _STAGE_A_ULIF_ITALIC_CONNECTOR_RE.match(norm_it):
                limit = idx
                break
        paren_depth += txt.count("(") + txt.count("[") - txt.count(")") - txt.count("]")

    last_bold = -1
    for idx in range(limit):
        is_bold, is_ital, txt = segs[idx]
        if is_bold and not is_ital and not re.fullmatch(r"\s*\d+\.\s*", txt):
            last_bold = idx
    if last_bold < 0:
        return "", ""
    head = "".join(t for _, _, t in segs[:last_bold + 1])
    rest = "".join(t for _, _, t in segs[last_bold + 1:])
    head = _stage_a_clean_ulif_text(head)
    rest = _stage_a_clean_ulif_text(rest)
    # Move an inline trailing sense marker like ". 1." from the bold phrase into the definition.
    sense_tail = re.search(r"\.\s*(\d+\.?)\s*$", head)
    if sense_tail:
        marker = sense_tail.group(1).rstrip(".") + "."
        head = head[:sense_tail.start()].strip()
        rest = f"{marker} {rest}".strip() if rest else marker
    head = head.rstrip(".,;:").strip()
    return head, rest


def _stage_a_ulif_idioms(conn: SQLiteConnection, reading: dict[str, Any]) -> dict[str, Any] | None:
    """Extract ULIF phraseology bound to this exact ULIF entry_id."""
    from scripts.lexicon.source_heteronyms import ULIF_LABEL, ULIF_URL

    try:
        rows = conn.execute(
            "SELECT source_order, payload_json FROM ulif_dictua_sections "
            "WHERE entry_id=? AND kind='phraseology' ORDER BY source_order",
            (reading["entry_id"],),
        ).fetchall()
    except sqlite3.Error:
        return None
    if not rows:
        return None
    try:
        entry_forms = {
            str(r[0]).lower().replace("’", "'").replace("ʼ", "'")
            for r in conn.execute("SELECT form_unstressed FROM ulif_forms WHERE entry_id=?", (reading["entry_id"],))
            if r[0]
        }
    except sqlite3.Error:
        entry_forms = set()
    entry_forms.add(reading["head"].replace("\u0301", "").lower().replace("’", "'").replace("ʼ", "'"))

    items: list[dict[str, Any]] = []
    for _, raw_payload in rows:
        try:
            payload = json.loads(raw_payload)
        except (ValueError, TypeError):
            continue
        if not isinstance(payload, dict):
            continue
        full_text = _stage_a_clean_ulif_text(str(payload.get("text") or ""))
        if not full_text:
            continue
        if _STAGE_A_IDEOLOGY.search(full_text.lower()) or cites_soviet_dictionary_outside_context(full_text):
            continue
        # Continuation sense (e.g. "2. що. ...") belongs to the previous idiom.
        if re.match(r"^[2-9]\.\s", full_text) and items:
            items[-1]["definition"] = f"{items[-1]['definition']} {full_text}".strip()
            continue
        raw_html = str(payload.get("raw_html") or "")
        phrase, remainder = _stage_a_parse_ulif_idiom_html(raw_html) if raw_html else ("", "")
        if not phrase:
            terms = payload.get("terms") or []
            phrase_raw = str(terms[0].get("text") or "") if terms and isinstance(terms[0], dict) else ""
            phrase = _stage_a_clean_ulif_text(phrase_raw).rstrip(".,;:").strip()
            if full_text.startswith(phrase):
                remainder = full_text[len(phrase):].lstrip(" .")
            elif "." in full_text:
                remainder = full_text.split(".", 1)[1].strip()
        if not phrase:
            continue
        phrase_tokens = [
            tok.replace("\u0301", "").lower().replace("’", "'").replace("ʼ", "'")
            for tok in _STAGE_A_TOKEN_RE.findall(phrase)
        ]
        if not any(tok in entry_forms for tok in phrase_tokens):
            continue
        if not remainder:
            continue
        items.append({
            "text": phrase,
            "phrase": phrase,
            "definition": remainder,
            "source": ULIF_LABEL,
            "source_url": ULIF_URL,
        })
    if not items:
        return None
    return {"source": ULIF_LABEL, "source_url": ULIF_URL, "items": items}


def _stage_a_clean_course_usage(source: dict[str, Any]) -> list[dict[str, Any]]:
    """Return spelling-level lesson references excluding the retired folk track."""
    return [
        row for row in (source.get("course_usage") or [])
        if isinstance(row, dict) and row.get("slug") and row.get("track") and row.get("track") != "folk"
    ]


def _stage_a_literary_matches_reading(
    conn: SQLiteConnection, reading: dict[str, Any], lemma: str, text: str,
) -> bool:
    """Keep a literary example only when it is Ukrainian and unambiguously inflects this lemma."""
    from scripts.verification.vesum import verify_words

    if not text or _STAGE_A_RUSSIAN_LETTERS_RE.search(text):
        return False
    if _STAGE_A_IDEOLOGY.search(text.lower()) or cites_soviet_dictionary_outside_context(text):
        return False
    try:
        own_forms = {
            str(r[0]).lower().replace("’", "'").replace("ʼ", "'")
            for r in conn.execute("SELECT form_unstressed FROM ulif_forms WHERE entry_id=?", (reading["entry_id"],))
            if r[0]
        }
    except sqlite3.Error:
        return False
    if not own_forms:
        return False
    tokens = [
        tok.replace("\u0301", "").lower().replace("’", "'").replace("ʼ", "'")
        for tok in _STAGE_A_TOKEN_RE.findall(text)
    ]
    matched = sorted({tok for tok in tokens if tok in own_forms})
    if not matched:
        return False
    lemma_norm = lemma.lower().replace("’", "'").replace("ʼ", "'")
    vesum_res = verify_words(matched)
    for tok in matched:
        analyses = vesum_res.get(tok) or []
        if not analyses or not all(
            str(row.get("lemma") or "").lower().replace("’", "'").replace("ʼ", "'") == lemma_norm
            for row in analyses
        ):
            continue
        variants = tuple({tok, tok.replace("'", "’"), tok.replace("'", "ʼ")})
        placeholders = ",".join("?" for _ in variants)
        other_eids = conn.execute(
            f"SELECT 1 FROM ulif_forms WHERE form_unstressed IN ({placeholders}) AND entry_id!=? LIMIT 1",
            (*variants, reading["entry_id"]),
        ).fetchone()
        if not other_eids:
            return True
    return False


def _stage_a_vts_first_headword(conn: SQLiteConnection, lemma: str) -> str | None:
    """Return the stressed headword listed under Roman numeral I in VTS when present."""
    try:
        row = conn.execute(
            "SELECT text FROM slovnyk_me_entries WHERE normalized_word=? AND dictionary_slug='vts' LIMIT 1",
            (lemma.lower(),),
        ).fetchone()
    except sqlite3.Error:
        return None
    if not row or not row[0]:
        return None
    m = re.search(r"\bI\s+([а-яіїєґА-ЯІЇЄҐ'`’\-]+)", str(row[0]))
    if not m:
        return None
    tok = m.group(1).lower()
    if "`" not in tok:
        return None
    tok = re.sub(r"`([аеєиіїоуюя])", lambda match: match.group(1) + "\u0301", tok)
    return tok.split("-")[0]


def _stage_a_order_sides(
    conn: SQLiteConnection,
    lemma: str,
    sides: list[dict[str, Any]],
    readings: list[dict[str, Any]],
    kaikki_index: dict[tuple[str, str], list[dict[str, Any]]],
    source: dict[str, Any] | None = None,
    sum20_stats: dict[str, dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Order stress readings so the common modern Ukrainian reading opens first."""
    if len(sides) <= 1:
        return sides
    s20 = sum20_stats if sum20_stats is not None else _stage_a_sum20_reading_stats(conn, lemma)
    try:
        puls_rows = conn.execute(
            "SELECT pos FROM puls_cefr WHERE lower(word)=?",
            (lemma.lower(),),
        ).fetchall()
    except sqlite3.Error:
        puls_rows = []
    vts_first = _stage_a_vts_first_headword(conn, lemma) if not s20 else None
    source_stress = str(((source or {}).get("enrichment") or {}).get("stress", {}).get("form") or "").lower()
    max_s20_len = max((s20.get(side["headword"].lower(), {}).get("len", 0) for side in sides), default=0)

    raw_rows: list[tuple[int, dict[str, Any], dict[str, Any], int, int, int, int, int, int, int, int, int]] = []
    for idx, (side, reading) in enumerate(zip(sides, readings, strict=True)):
        head = side["headword"]
        head_l = head.lower()
        pos = side["pos"]
        bilingual_pos = {"adj": "adjective", "adv": "adverb"}.get(pos, pos)
        label = str(reading.get("label") or "").lower()
        meaning_str = str(reading.get("meaning") or "").lower()

        # Imperfective partner verbs ("до <pfv>") precede inchoative perfectives ("почати ...").
        non_inchoative = 0 if ("доконаного" in label and "недоконаного" not in label and "(почати " in meaning_str) else 1

        st = s20.get(head_l)
        unmarked_s20 = 0 if (st and st["marked"]) else 1
        s20_len = st["len"] if st else 0
        s20_dom = 1 if (max_s20_len > 0 and s20_len >= max_s20_len * 0.85) else 0
        mirror_first = 1 if (st and st.get("mirror_first")) else 0

        puls_match = 0
        for (ppos,) in puls_rows:
            ppos_s = str(ppos or "")
            if pos == "verb" and (
                ("недок." in ppos_s and "недоконаного" in label)
                or ("док." in ppos_s and " доконаного" in label and "недоконаного" not in label)
            ):
                # Do not override a >2x richer unmarked СУМ-20 article on a single PULS aspect tag.
                if not (max_s20_len > 0 and s20_len > 0 and max_s20_len >= s20_len * 2):
                    puls_match = 1
                break

        kmatches = _stage_a_kaikki_matches(kaikki_index, lemma, pos, head)
        k_non_rare = sum(rec["non_rare_senses"] for rec in kmatches)
        k_all_rare = bool(kmatches) and all(rec["all_rare"] for rec in kmatches)
        try:
            dmk_rows = conn.execute(
                "SELECT translations FROM dmklinger_uk_en WHERE word=? AND pos=?",
                (head, bilingual_pos),
            ).fetchall()
            dmk_count = len(_parse_translations(dmk_rows[0][0])) if len(dmk_rows) == 1 else 0
        except sqlite3.Error:
            dmk_count = 0
        attested_common = 1 if (not k_all_rare and (k_non_rare > 0 or dmk_count > 0)) else 0
        primary_stress = 1 if (not k_all_rare and source_stress and head_l == source_stress) else 0
        raw_rows.append((
            idx, side, reading, non_inchoative, unmarked_s20, puls_match,
            s20_dom, mirror_first, s20_len, attested_common, dmk_count + k_non_rare, primary_stress,
        ))
    any_attested = any(row[9] > 0 for row in raw_rows)
    scored: list[tuple[tuple[int, int, int, int, int, int, int, int, int, int, int], dict[str, Any]]] = []
    for (
        idx, side, _, non_inchoative, unmarked_s20, puls_match,
        s20_dom, mirror_first, s20_len, attested_common, sense_count, primary_stress,
    ) in raw_rows:
        # Use VTS order only as a last-resort tie-breaker when neither СУМ-20 nor Kaikki/dmklinger applies.
        vts_bonus = 1 if (not s20 and not any_attested and vts_first and side["headword"].lower() == vts_first) else 0
        key = (
            non_inchoative,
            unmarked_s20,
            puls_match,
            s20_dom,
            mirror_first,
            s20_len,
            attested_common,
            sense_count,
            primary_stress,
            vts_bonus,
            -idx,
        )
        scored.append((key, side))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [side for _, side in scored]


def _stage_a_sides(
    conn: SQLiteConnection, lemma: str, sides: list[dict[str, Any]], previous: list[dict[str, Any]],
    *, kaikki_index: dict[tuple[str, str], list[dict[str, Any]]] | None = None,
    source: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    from scripts.lexicon.source_heteronyms import ULIF_LABEL, ULIF_URL, LookupUnavailable, printed_morphology

    kindex = kaikki_index or {}
    sum20_stats = _stage_a_sum20_reading_stats(conn, lemma) if len(sides) > 1 else {}
    resolved: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None, str]] = []
    audit: list[dict[str, Any]] = []
    for side, prior in zip(sides, previous, strict=True):
        head, pos = side["headword"], side["pos"]
        reading, card, reason = stage_a_reading(conn, lemma, pos, head)
        if prior["head"] != head or prior["card"] != card or prior["reason"] != reason:
            raise LookupUnavailable("changed Stage A stress source")
        if not reading:
            audit.append({"head": head, "reason": reason, "card": None})
            continue
        # #14044 reviewed the stressed meanings, including usage-only
        # refusals. Reuse an exact, single decision only. The prior census
        # above also pins the homonym, source response, POS and register.
        if card and card["id"] == "ulif-short":
            reviewed = side.get("definition_cards") or []
            if (len(reviewed) != 1 or reviewed[0].get("id") != "ulif-1"
                    or reviewed[0].get("source_url") != ULIF_URL
                    or reviewed[0].get("definitions") != [re.sub(r"^\((.*)\)$", r"\1", reading["meaning"]).strip()]):
                raise LookupUnavailable("unbound reviewed stress meaning")
        resolved.append((side, reading, card, reason))

    multi_reading = len(resolved) > 1
    all_heads = [side["headword"] for side, _, _, _ in resolved]
    result, kept_readings = [], []
    for idx, (side, reading, card, reason) in enumerate(resolved):
        head, pos = side["headword"], side["pos"]
        sibling_meanings = [
            str(other_r.get("meaning") or "")
            for oidx, (_, other_r, _, _) in enumerate(resolved)
            if oidx != idx
        ]
        clean: dict[str, Any] = {
            "headword": head, "pos": pos, "gloss": None, "stress": {"form": head, "source": ULIF_LABEL},
            "definition_cards": [card] if card else [],
        }
        if card:
            clean["short_label"] = card["definitions"][0]
        if morphology := printed_morphology(conn, reading):
            clean["morphology"] = morphology
        reading_enrichment: dict[str, Any] = {}
        if translation := _stage_a_reading_translation(
            conn, lemma, pos, head, kindex,
            multi_reading=multi_reading,
            sum20_stats=sum20_stats,
            own_meaning=str(reading.get("meaning") or ""),
            sibling_meanings=sibling_meanings,
            sibling_heads=all_heads,
        ):
            reading_enrichment["translation"] = translation
        if etymology := _stage_a_reading_etymology(lemma, pos, head, kindex):
            reading_enrichment["etymology"] = etymology
        if reading_enrichment:
            clean["enrichment"] = reading_enrichment
        if idioms := _stage_a_ulif_idioms(conn, reading):
            clean["sections"] = {"idioms": idioms}
        result.append(clean)
        kept_readings.append(reading)
        audit.append({"head": head, "reason": reason, "card": card, "reading": reading})
    ordered = _stage_a_order_sides(
        conn, lemma, result, kept_readings, kindex, source=source, sum20_stats=sum20_stats,
    )
    return ordered, audit


def _stage_a_single_reading_preserve(
    conn: SQLiteConnection,
    source: dict[str, Any],
    target: dict[str, Any],
    reading: dict[str, Any],
    pos: str | None,
    lemma: str,
    kaikki_index: dict[tuple[str, str], list[dict[str, Any]]],
    proper_lemmas: set[str],
) -> None:
    """Keep non-faulty public fields for articles with a single ULIF reading.

    Prefers stressed Kaikki/dmklinger/ULIF where available and only drops
    existing public content for a proven defect (mixed-language Goroh,
    proper/common Kaikki mix, bare abbreviation glosses, split-phrase mirror
    synonyms, dangling/Soviet etymology framing, or non-matching/Russian
    literary quotations).
    """
    enrichment = target.setdefault("enrichment", {})
    block = source.get("enrichment") or {}

    if "translation" in enrichment:
        existing_tr = enrichment["translation"]
        if isinstance(existing_tr, dict):
            cleaned_existing = _stage_a_clean_english_glosses(existing_tr.get("en"))
            if not cleaned_existing:
                enrichment.pop("translation", None)
            elif cleaned_existing != existing_tr.get("en"):
                enrichment["translation"] = {**existing_tr, "en": cleaned_existing}
    if "translation" not in enrichment:
        tr = block.get("translation") or {}
        cleaned_en = _stage_a_clean_english_glosses(tr.get("en"))
        tr_src = str(tr.get("source") or "")
        is_faulty_tr = (
            not cleaned_en
            or tr_src == "Горох (переклад)"
            or " (base form " in tr_src
            or " (diminutive of " in tr_src
            or (tr_src.startswith("kaikki/") and lemma.lower() in proper_lemmas)
        )
        if not is_faulty_tr:
            enrichment["translation"] = {**tr, "en": cleaned_en} if cleaned_en != tr.get("en") else tr
        elif source.get("gloss") and not target.get("gloss"):
            target["gloss"] = source["gloss"]

    if "etymology" not in enrichment:
        et = block.get("etymology") or {}
        et_src = str(et.get("source") or "")
        et_text = _stage_a_clean_etymology_text(str(et.get("text") or ""))
        if (
            et_text
            and "(etymology of base form " not in et_src
            and not (et_src.startswith("kaikki/") and lemma.lower() in proper_lemmas)
        ):
            enrichment["etymology"] = {**et, "text": et_text} if et_text != str(et.get("text") or "").strip() else et

    if "idioms" not in (target.get("sections") or {}):
        idioms = (source.get("sections") or {}).get("idioms") or {}
        if idioms.get("items") and not any(
            _STAGE_A_IDEOLOGY.search(f"{item.get('phrase', '')} {item.get('definition', '')}".lower())
            or cites_soviet_dictionary_outside_context(f"{item.get('phrase', '')} {item.get('definition', '')}")
            for item in idioms["items"]
            if isinstance(item, dict)
        ):
            target.setdefault("sections", {})["idioms"] = idioms

    if "synonyms" not in (target.get("sections") or {}):
        syns = (source.get("sections") or {}).get("synonyms") or {}
        syn_src = str(syns.get("source") or "")
        is_split_mirror = syn_src == "Словник синонімів української мови" and bool(syns.get("mirror_source_urls"))
        if syns.get("items") and not is_split_mirror and not cites_soviet_dictionary_outside_context(syn_src):
            target.setdefault("sections", {})["synonyms"] = syns

    if "literary_attestation" not in enrichment:
        lit = block.get("literary_attestation") or {}
        lit_text = str(lit.get("text") or "").strip()
        if lit_text and _stage_a_literary_matches_reading(conn, reading, lemma, lit_text):
            enrichment["literary_attestation"] = lit



def _lemma_evidence(conn: SQLiteConnection, reading: dict[str, Any]) -> dict[str, Any]:
    """Bound lemma-level material only when all three inventories agree.

    A mirror can rule out a single partition, never supply a definition.
    Keep the evidence private, including negative decisions.
    """
    from scripts.lexicon.source_heteronyms import ACUTE, POS, LookupUnavailable, projection_digest
    from scripts.verification.vesum import InspectionStatus, inspect_lemma, verify_words
    from scripts.wiki.sum20_official import live_article_predicate_for, normalize_sum20_lookup

    head = reading["head"]
    lemma = head.replace(ACUTE, "")
    key = normalize_sum20_lookup(head)
    ulif = [item[0] for item in conn.execute(
        "SELECT id FROM ulif_dictua_entries WHERE normalized_query=? ORDER BY id",
        (lemma.replace("’", "'").replace("ʼ", "'"),),
    )]
    inspection = inspect_lemma(lemma)
    if inspection.status == InspectionStatus.UNAVAILABLE:
        raise LookupUnavailable("Stage A VESUM lemma inspection unavailable")
    ids = sorted({item["entry_id"] for item in inspection.forms})
    forms = verify_words([lemma])[lemma]
    official = [dict(zip(("wordid", "head", "pos", "sha256", "senses"), row, strict=True))
                for row in conn.execute(
                    f"""SELECT wordid, stressed_headword, pos, content_sha256,
                               (SELECT COUNT(*) FROM sum20_senses WHERE article_id=a.id)
                        FROM sum20_articles a WHERE normalized_lookup_key=? AND {live_article_predicate_for(conn)}
                        ORDER BY wordid""", (key,),
                )]
    mirrors: list[tuple[Any, dict[str, Any]]] = []
    for ident, raw in conn.execute(
        "SELECT id, senses_json FROM sum20_mirror_articles WHERE normalized_lookup_key=? ORDER BY id", (key,),
    ):
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError) as exc:
            raise LookupUnavailable("Invalid Stage A mirror row") from exc
        if not isinstance(parsed, dict):
            raise LookupUnavailable("Invalid Stage A mirror row")
        mirrors.append((ident, parsed))
    evidence = {
        "ulif": ulif, "vesum": forms, "vesum_entry_ids": ids,
        "vesum_version": inspection.source_version, "official": official,
        "mirror": [(ident, projection_digest(row)) for ident, row in mirrors],
    }
    # For nouns, gender and animacy discriminate same-spelling VESUM readings.
    noun = {"чоловічого": ("m", "ч."), "жіночого": ("f", "ж."), "середнього": ("n", "с.")}
    label = reading["label"]
    gender, marker = next((v for k, v in noun.items() if label.startswith("іменник " + k)), ("", ""))
    pos = POS[label.split()[0]]
    if pos != "noun":
        marker = {"adv": "присл.", "adj": "прикм.", "verb": "док." if " доконаного" in label else "недок."}[pos]
    animacy = "anim" if "істота" in label else "inanim"
    if ulif != [reading["entry_id"]]:
        reason = "ulif_partition"
    elif not marker or len(ids) != 1 or not forms or any(
        item["lemma"] != lemma or item["pos"] != pos
        or (pos == "noun" and not item["tags"].startswith(f"noun:{animacy}:{gender}:"))
        or (pos == "verb" and ("perf" if marker == "док." else "imperf") not in item["tags"].split(":"))
        for item in forms
    ):
        reason = "vesum_partition"
    elif not official and not mirrors:
        reason = "no_sum20_partition"
    elif len(official) > 1 or any(
        row["head"].lower() != head or row["pos"] != marker or row["senses"] != 1 for row in official
    ):
        reason = "official_partition"
    elif len(mirrors) > 1 or any(
        row.get("headword", "").lower() != head or row.get("entry_type") != "monosemous"
        or len(row.get("senses", [])) != 1 or row.get("cross_reference_target")
        or marker not in row.get("header_grammar", "").split(", ") for _, row in mirrors
    ):
        reason = "mirror_partition"
    else:
        reason = "single_reading"
    return {**evidence, "reason": reason}


def _stage_a_optional(
    conn: SQLiteConnection, source: dict[str, Any], target: dict[str, Any], reading: dict[str, Any], evidence: dict[str, Any],
) -> None:
    """Use only the pinned manifest's attributed, single-lemma fields.

    Definition cards, quotations without an exact occurrence, historical
    judgements and secondary senses need a separate reading-level binding.
    """
    if evidence["reason"] != "single_reading":
        return
    from scripts.lexicon.source_heteronyms import POS

    lemma = source["lemma"]
    pos = POS[reading["label"].split()[0]]
    block = source.get("enrichment") or {}
    enrichment = target["enrichment"]
    translation = block.get("translation") or {}
    # The general bilingual lookup folds accents and concatenates rows.
    # Require the entire displayed list on the one stressed source record.
    if translation.get("source") == _TRANSLATION_SOURCE:
        bilingual_pos = {"adv": "adverb", "adj": "adjective"}.get(pos, pos)
        rows = conn.execute(
            "SELECT id, translations FROM dmklinger_uk_en WHERE word=? AND pos=?",
            (reading["head"], bilingual_pos),
        ).fetchall()
        if (len(rows) == 1 and translation.get("pos") == bilingual_pos
                and translation.get("en") == _parse_translations(rows[0][1])[:6]):
            evidence["translation_id"] = rows[0][0]
            enrichment["translation"] = translation
    elif (translation.get("en") and translation.get("source") and translation.get("pos", pos) in (pos, source["pos"])
            and translation["source"] != "Горох (переклад)"
            and not translation["source"].startswith("kaikki/")
            and " (base form " not in translation["source"] and " (diminutive of " not in translation["source"]):
        enrichment["translation"] = translation
    if source.get("gloss") and any(p.get("source_locator") for p in source.get("source_provenance") or []):
        target["gloss"] = source["gloss"]
    for field in ("etymology", "cefr"):
        if (block.get(field) or {}).get("source"):
            enrichment[field] = block[field]
    wiki = source.get("wiki_reference") or {}
    article = wiki.get("wikipedia") or {}
    if wiki.get("attribution") and (not article or (
        article.get("url") and article.get("title", "").lower() == lemma
        and re.match(re.escape(reading["head"]) + r"(?=[,\s]|$)", article.get("summary", "").lower())
    )):
        # wikisource_url is derived from the same unlemmatized literary match withheld above.
        cleaned_wiki = {k: v for k, v in wiki.items() if k != "wikisource_url"}
        if any(cleaned_wiki.get(k) for k in ("wikipedia", "wiktionary_url")):
            target["wiki_reference"] = cleaned_wiki
    if (source.get("pronunciation") or {}).get("source"):
        target["pronunciation"] = source["pronunciation"]
    if source.get("course_usage") and all(row.get("slug") and row.get("track") for row in source["course_usage"]):
        target["course_usage"] = source["course_usage"]
    # Legacy mirror synonyms/antonyms split multiword phrases and drop ULIF register labels;
    # ULIF synonym explanations belong to Stage B. Keep only attributed form_notes here.
    form_notes = (source.get("sections") or {}).get("form_notes") or {}
    if form_notes.get("source") and form_notes.get("mirror_source_urls") and form_notes.get("items"):
        target.setdefault("sections", {})["form_notes"] = form_notes
    if "VESUM" in (block.get("sources") or []):
        enrichment["sources"] = ["VESUM"]


def _stage_a_descriptions(entries: list[dict[str, Any]], work_dir: Path) -> None:
    """Apply the same English / editorial-note exceptions as both site adapters."""
    import subprocess

    # Compile the site's TypeScript once, without writing a build or starting a server.
    script = r"""
import {readFileSync} from "node:fs";
import {withholdUnsourcedDescription} from "./src/lib/lexicon/unsourced-description.ts";
import {preserveEsumWitness} from "./src/lib/lexicon/heritage-severity.ts";
const rows = JSON.parse(readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(rows.map(([lemma, gloss, status]) => {
  const kept = withholdUnsourcedDescription(gloss);
  if (kept === gloss || preserveEsumWitness(status, lemma, gloss) === status) return [kept];
  // The reader's witness is a Symbol and cannot survive JSON. Keep only the
  // single matching token needed to re-verify the named attestation.
  const token = gloss.split(/[^\p{L}\u0301'’ʼ-]+/u).find(word => preserveEsumWitness(status, lemma, word) !== status);
  if (!token) throw new Error("Missing ESUM referent for " + lemma);
  return [kept, token];
})));
"""
    site = ROOT / "site"
    bundle = subprocess.run(
        [site / "node_modules/.bin/esbuild", "--bundle", "--minify", "--platform=node", "--format=cjs"],
        cwd=site, input=script.encode(), stdout=subprocess.PIPE, check=True, timeout=120,
    )
    rows = [(e["lemma"], e.get("gloss"), e.get("heritage_status")) for e in entries]
    work_dir.mkdir(parents=True, exist_ok=True)
    bundle_path = work_dir / f".stage-a-desc-{os.getpid()}.cjs"
    try:
        bundle_path.write_bytes(bundle.stdout)
        output = subprocess.run(
            ["node", str(bundle_path)], cwd=site, check=True, stdout=subprocess.PIPE, timeout=120,
            input=json.dumps(rows, ensure_ascii=False).encode(),
        )
    finally:
        bundle_path.unlink(missing_ok=True)
    for entry, (gloss, *referent) in zip(entries, json.loads(output.stdout), strict=True):
        if gloss != entry.get("gloss"):
            entry["gloss"] = gloss
        if referent:
            entry["heritage_status"]["esum_referent"] = referent[0]


def project_stage_a(inputs: Path, output: Path) -> None:
    """Reconcile the pinned public archive and author manifest before normal Atlas hydration."""
    from contextlib import closing

    from scripts.atlas.atlas_db import is_public_route_payload
    from scripts.audit.ukrainian_data_overview import (
        ULIF_FINGERPRINT,
        active_atlas,
        cyrillic_majority,
        pinned,
        verify_digest,
    )
    from scripts.lexicon.manifest_io import write_manifest
    from scripts.lexicon.source_heteronyms import (
        KEPT_PATH,
        ULIF_LABEL,
        LookupUnavailable,
        description_digest,
        printed_morphology,
        projection_digest,
        stage_a_inventory,
        validate_named_definitions,
    )
    from scripts.lexicon.sum20_store import Sum20StoreError, open_sources

    def load(name: str, digest: str) -> Any:
        return json.loads(verify_digest((inputs / name).read_bytes(), digest, name))

    join = load("atlas-stage-a-route-reconcile.json", "50724c36bacb0578f62efed95ebbadc539047f56cdd01c6303997400202ee46d")
    decisions = load("atlas-stage-a-per-slug-disposition.json", "34bd48490582d5459486e9adfc92e8096be9f6abb6773baf86c72bff6ddffd3c")
    leads = load("atlas-stage-a-official-leads.json", "7c85851239e3fa0df850e0047d1ddf1fb412ac9089ffa2a255c35a5fed370d39")
    review = load("stage-a-resume-preflight.json", "67ae36654439af6b0da833c6cb52ed579481f20ecb5e5178e4bba44e8e170ad4")
    enrollment = load("stage-a-enrolled-route-proof.json", "68b2a4be0b711ef8fe8eb7758998e08d292689d336112cc5d583097fa1cb152f")
    index = load("roles.json", "d4ca6b930d61b4b6d813f1dd8fab7a56ea181922f2a128cce787e7c787fd5fe9")
    previous = load("old.census.json", enrollment["census_sha256"])
    enrolled = enrollment["enrolled"]
    supplement = load("role-supplement.json", "11ce3f946eb884aa24528ea18ad9e7546c4629f2af9bd615db84967bf7d53820")
    roles = _audited_roles(index, supplement)
    seals: dict[str, str] = {}
    pending_holds = set(review["known_hold_routes"])
    reviewed = {row["slug"]: row for row in decisions["rows"]}
    official = {row["slug"]: row["sources"] for row in leads["rows"]}
    manifest_bytes = (inputs / "manifest.json").read_bytes()
    # Accept the original Stage A baseline manifest or the post-#14118 public
    # manifest (identical entries except retired folk course_usage rows).
    public_manifest_sha256 = "8532e465f10329ccd968d709dd82c22fab32d9cecbd9a7903c372fd3763692bf"
    actual_manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    expected_manifest_sha256 = (
        public_manifest_sha256
        if actual_manifest_sha256 == public_manifest_sha256
        else join["manifest_sha256"]
    )
    manifest = json.loads(verify_digest(manifest_bytes, expected_manifest_sha256, "manifest.json"))
    pinned(inputs, "atlas.zip")
    baseline = {r["slug"]: (r["kind"], cyrillic_majority(r["entry"].get("gloss"))) for r in active_atlas(inputs)}
    entries = [e for e in manifest["entries"] if is_public_route_payload(e)]
    routes = {e["url_slug"]: "form_route" if e.get("form_of") else "article" for e in entries}
    added = {s: routes[s] for s in routes.keys() - baseline.keys()}
    if (len(routes) != len(entries) or len(baseline) != join["live_total"] or len(routes) != join["candidate_total"]
            or added != {row["slug"]: row["kind"] for row in join["candidate_only"]}
            or baseline.keys() - routes.keys() != {row["slug"] for row in join["live_only"]}
            or any(routes[s] != baseline[s][0] for s in routes.keys() & baseline.keys())
            or reviewed.keys() != {s for s, kind in added.items() if kind == "article"}):
        raise ValueError("Stage A population mismatch")
    _stage_a_descriptions(entries, output.parent)
    groups = json.loads(verify_digest(KEPT_PATH.read_bytes(), "b4d45814cc0532b3497ac7de51db974150dd0cfee4c0add1a638f9f814893a1c", KEPT_PATH.name))
    kept = []
    audit: dict[str, Any] = {s: {"reason": "removed"} for s in baseline.keys() - routes.keys()}
    try:
        with closing(open_sources(os.environ.get("SOURCES_DB_PATH"), repository_root=ROOT)) as conn:
            # Check SQLite's connected main database, not the selector before open.
            # Accept the original Dec 2 snapshot or the verified Dec 19 generation
            # (same complete ULIF fingerprint and zero Stage A source drift).
            connected = _db_cache_key(conn)
            allowed_generations = {
                f"{review['inherited_controls']['source_generation']}.db",
                "sources.20261219T173955Z-db66648454b9.db",
            }
            if not connected or Path(connected).name not in allowed_generations:
                raise LookupUnavailable("Stage A source generation mismatch")
            generation = conn.execute("SELECT state, source_fingerprint FROM ulif_forms_build").fetchone()
            if not generation or tuple(generation) != ("complete", ULIF_FINGERPRINT):
                raise LookupUnavailable("Stage A requires the complete reviewed ULIF generation")
            if not verify_word("амперметр") or not conn.execute(
                "SELECT 1 FROM sum20_articles WHERE wordid=1031 AND quarantine_reason=''"
            ).fetchone():
                raise LookupUnavailable("Stage A source control missing")
            enrolled_lemmas = {e["lemma"] for e in entries if e["url_slug"] in enrolled}
            kaikki_index, proper_lemmas = _stage_a_kaikki_index(enrolled_lemmas)
            for entry in entries:
                slug, lemma = entry["url_slug"], entry["lemma"]
                row = audit[slug] = {"kind": routes[slug], "source": entry.get("primary_source")}
                if slug in added:
                    decision = reviewed.get(slug)
                    if not decision:
                        row["reason"] = "held_form_route"
                        continue
                    if slug not in official:
                        row["reason"] = decision["disposition"]
                        row["heldReasons"] = decision.get("heldReasons", [])
                        continue
                source = entry
                cohort = enrolled.get(slug)
                if cohort:
                    row["cohort"] = cohort
                    entry = {"url_slug": slug, "lemma": lemma, "entry_type": "lemma", "gloss": None,
                             "pos": None, "heteronyms": []}
                    if cohort != "known_hold" and (course_usage := _stage_a_clean_course_usage(source)):
                        entry["course_usage"] = course_usage
                if routes[slug] == "form_route":
                    row["reason"] = "form_route"
                elif slug in groups:
                    if cohort != "stress_group":
                        raise ValueError("unapproved Stage A stress group")
                    sides, evidence = _stage_a_sides(
                        conn, lemma, groups[slug], previous[slug]["readings"],
                        kaikki_index=kaikki_index, source=source,
                    )
                    entry["heteronyms"] = sides
                    row.update(reason="stress_group", readings=evidence)
                elif slug in official or baseline[slug][1]:
                    block = source.setdefault("enrichment", {})
                    stress = (block.get("stress") or {}).get("form")
                    pos = source.get("pos")
                    reading, card, reason = stage_a_reading(conn, lemma, pos, stress)
                    if slug in official:
                        leads_by_tool = {item["tool"]: item for item in official[slug]}
                        if (not card or card["id"] != "sum20-official"
                                or card["source_url"] not in leads_by_tool["query_sum20"]["locator"]
                                or leads_by_tool["query_sum20"]["output"].split("\n1. ")[-1] != card["definitions"][0]
                                or f"entry_id={card['binding']['entry_id']} " not in leads_by_tool["query_ulif_records"]["locator"]):
                            raise ValueError(f"unverified Stage A candidate: {slug}")
                    expected = ("known_hold" if slug in pending_holds else "ordinary_fill" if card else
                                "ordinary_hold" if reason == "unresolved_register_scope" else None)
                    if cohort != expected:
                        raise ValueError(f"Stage A enrollment mismatch: {slug}")
                    if cohort:
                        if cohort != "known_hold" and (previous[slug]["card"] != card or previous[slug]["reason"] != reason):
                            raise LookupUnavailable("changed Stage A ordinary source")
                        row.update(checked_reason=reason, reading=reading)
                    if slug in pending_holds:
                        pending_holds.remove(slug)
                        reason, card = "review_hold", None
                    elif card and reading and card["id"] == "ulif-short":
                        role = roles.pop(slug, None)
                        row["role"] = role
                        if refusal := _qualify_short(reading, role):
                            reason, card = refusal, None
                    if reading and cohort in ("ordinary_fill", "ordinary_hold"):
                        entry["pos"] = pos
                        entry["enrichment"] = {
                            "stress": {"form": reading["head"], "source": ULIF_LABEL},
                            "definition_cards": [card] if card else [],
                        }
                        if morphology := printed_morphology(conn, reading):
                            entry["enrichment"]["morphology"] = morphology
                        ulif_count = conn.execute(
                            "SELECT COUNT(*) FROM ulif_dictua_entries WHERE normalized_query=?",
                            (lemma.replace("’", "'").replace("ʼ", "'"),),
                        ).fetchone()[0]
                        single_ulif = ulif_count == 1
                        if card:
                            row["optional"] = _lemma_evidence(conn, reading)
                            _stage_a_optional(conn, source, entry, reading, row["optional"])
                        if pos:
                            if translation := _stage_a_reading_translation(
                                conn, lemma, pos, reading["head"], kaikki_index, allow_dual_stress=single_ulif,
                            ):
                                entry["enrichment"]["translation"] = translation
                            if etymology := _stage_a_reading_etymology(
                                lemma, pos, reading["head"], kaikki_index, allow_dual_stress=single_ulif,
                            ):
                                entry["enrichment"]["etymology"] = etymology
                        if idioms := _stage_a_ulif_idioms(conn, reading):
                            entry.setdefault("sections", {})["idioms"] = idioms
                        if single_ulif:
                            _stage_a_single_reading_preserve(
                                conn, source, entry, reading, pos, lemma, kaikki_index, proper_lemmas,
                            )
                    row.update(reason=reason, card=card)
                else:
                    row["reason"] = "outside_unnamed_inventory"
                # Match migration's public payload even on ordinary misses.
                # Otherwise the manifest reader can still expose a citation
                # that both runtime adapters have already withdrawn.
                entry, _ = withhold_legacy_soviet_citations(entry)
                if cohort:
                    seals[slug] = projection_digest(entry)
                    row["projection_sha256"] = seals[slug]
                elif row != previous[slug]:
                    raise ValueError(f"changed Stage A miss: {slug}")
                validate_named_definitions(entry)
                kept.append(entry)
    except (OSError, sqlite3.Error, json.JSONDecodeError, Sum20StoreError) as exc:
        raise LookupUnavailable("Stage A dictionary unavailable") from exc
    if pending_holds:
        raise ValueError(f"unaccounted Stage A review holds: {sorted(pending_holds)}")
    if roles or seals.keys() != enrolled.keys():
        raise ValueError("unaccounted Stage A role or enrolled route")
    manifest["entries"] = kept
    manifest["stage_a_projection"] = seals
    manifest["stage_a_descriptions"] = {
        e["url_slug"]: description_digest(e["gloss"]) for e in kept if e.get("gloss")
    }
    stage_a_inventory(manifest)
    write_manifest(output, manifest)
    write_manifest(output.with_suffix(".census.json"), audit)


def build_parser() -> argparse.ArgumentParser:
    """CLI parser for enrich_manifest (``#5393`` argv guard)."""
    parser = argparse.ArgumentParser(
        description=(
            "Enrich the Word Atlas lexicon-manifest.json with source-verified dictionary data "
            "(VESUM morphology, СУМ definitions, CEFR, synonyms, etymology, etc.). "
            "Use only when intentionally regenerating the Atlas enrichment layer; "
            "do NOT use for flag probes or tab-completion — bare invocation must never "
            "rewrite the gitignored manifest."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  # Print usage without touching any files\n"
            "  .venv/bin/python scripts/lexicon/enrich_manifest.py --help\n\n"
            "  # Fill all three hub layers offline into a separate candidate\n"
            "  .venv/bin/python scripts/lexicon/enrich_manifest.py --write --hub-cache-only\n\n"
            "  # Run full enrichment (rewrites lexicon-manifest.json)\n"
            "  .venv/bin/python scripts/lexicon/enrich_manifest.py --write\n\n"
            "Outputs (only with --write):\n"
            "  Stage A: --output candidate.json and candidate.census.json (private, no publication)\n"
            "  Cache-only flags: --output candidate only; no hydration or network\n"
            "  site/src/data/lexicon-manifest.json  — rewritten with enrichment blocks\n"
            "  site/src/data/lexicon-manifest.fingerprint.json  — refreshed fingerprint\n"
            "  data/lexicon/side/*.sqlite, data/lexicon/runner_work/  — staging side DBs\n\n"
            "Exit codes:\n"
            "  0  success (--help or successful --write)\n"
            "  2  refused (no --write) or argparse error\n\n"
            "Related:\n"
            "  scripts/lexicon/build_data_manifest.py  — build bare lemma manifest first\n"
            "  scripts/lexicon/verify_manifest.py      — pre-promote verification\n"
            "  issue #5393                            — argv guard / --help must not run enrichment"
        ),
    )

    parser.add_argument(
        "--write",
        action="store_true",
        help=(
            "Actually run enrichment and rewrite site/src/data/lexicon-manifest.json. "
            "Default: refuse with usage and exit non-zero (no files touched)."
        ),
    )
    parser.add_argument(
        "--usage-notes-cache-only",
        action="store_true",
        help="Fill only empty usage notes from local v4 caches, without network access (default: full enrichment).",
    )
    parser.add_argument(
        "--stage-a-inputs", type=Path,
        help="Build a private candidate from atlas.zip, manifest.json, old.census.json, roles.json and sealed Stage A review inputs in DIR. Requires --output.",
    )
    for section in ("proverbs", "synsets", "hub"):
        parser.add_argument(
            f"--{section}-cache-only",
            action="store_true",
            help=(
                f"Fill empty {section} layers from local current caches without network access "
                "(hub applies usage notes, proverbs and synsets; default: full enrichment)."
            ),
        )
    parser.add_argument(
        "--output",
        type=Path,
        help="Candidate JSON path for cache-only modes (default: lexicon-manifest.usage-notes.json for usage notes alone, otherwise lexicon-manifest.hub.json beside the baseline).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse CLI args and run enrichment only when ``--write`` is given.

    Bare invocation and unknown flags must not call :func:`enrich` or touch
    ``lexicon-manifest.json`` (``#5393``).
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    cache_only = (
        args.usage_notes_cache_only or args.proverbs_cache_only or args.synsets_cache_only or args.hub_cache_only
    )
    if args.stage_a_inputs is not None:
        if not args.write or cache_only or not args.output or args.output.exists() or args.output.with_suffix(".census.json").exists():
            parser.error("--stage-a-inputs requires --write and a new --output without cache-only flags")
        project_stage_a(args.stage_a_inputs, args.output)
        return 0
    if args.output and not cache_only:
        parser.error("--output requires a cache-only flag")
    if not args.write:
        parser.error(
            "refusing to run enrichment without --write "
            "(rewrites site/src/data/lexicon-manifest.json; pass --write to proceed)"
        )

    if cache_only:
        usage_only = args.usage_notes_cache_only and not (
            args.proverbs_cache_only or args.synsets_cache_only or args.hub_cache_only
        )
        output = args.output or MANIFEST.with_name(
            "lexicon-manifest.usage-notes.json" if usage_only else "lexicon-manifest.hub.json"
        )
        if output.resolve() == MANIFEST.resolve():
            parser.error("cache-only output must differ from the baseline manifest")
        # Deliberately bypass load_manifest: a missing local input must fail,
        # never hydrate a release or replace a richer candidate.
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        counts = {}
        for selected, name, apply in (
            (args.usage_notes_cache_only, "usage_notes", apply_cached_usage_notes),
            (args.proverbs_cache_only, "proverbs", apply_cached_proverbs),
            (args.synsets_cache_only, "synsets", apply_cached_synsets),
        ):
            if selected or args.hub_cache_only:
                counts[name] = apply(manifest)
        output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for name, added in counts.items():
            print(f"{name}: {added} newly non-empty / {len(manifest['entries'])} entries; candidate: {output}")
        return 0

    enriched, total = enrich()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    etymology_covered, etymology_total = _single_word_etymology_coverage(manifest)
    pronunciation_covered = sum(
        1
        for entry in manifest.get("entries", [])
        if isinstance(entry.get("pronunciation"), dict) and entry["pronunciation"].get("ipa")
    )
    print(f"enriched {enriched}/{total} lexicon entries from VESUM + СУМ + Горох/ЕСУМ/Вікісловник/kaikki + slovnyk.me")
    print(f"pronunciation {pronunciation_covered}/{total}")
    print(f"single-word etymology {etymology_covered}/{etymology_total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
