"""Generate compact Word Atlas search and browse indexes.

The database-backed command is deliberately executable as a file with the
project interpreter used by the frontend CI jobs. Keep that path to the
standard library and the installed lu_machinery release.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict
from collections.abc import Mapping
from pathlib import Path
from typing import Any

try:
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection
    from lu_machinery.lib.readonly_sqlite import open_readonly as _open_readonly
except ModuleNotFoundError as exc:
    # Script execution puts the script directory on sys.path, so the
    # top-level package is absent (exc.name == "scripts"). Any other
    # import failure must propagate.
    if exc.name != "scripts":
        raise
    # lib.readonly_sqlite lives in scripts/, which file execution does not put on sys.path.
    _scripts_dir = next(
        parent for parent in Path(__file__).resolve().parents if parent.name == "scripts"
    )
    if str(_scripts_dir) not in sys.path:
        sys.path.insert(0, str(_scripts_dir))
    from lu_machinery.lib.readonly_sqlite import SQLiteConnection  # type: ignore[no-redef]
    from lu_machinery.lib.readonly_sqlite import open_readonly as _open_readonly  # type: ignore[no-redef]

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_MANIFEST = Path("site/src/data/lexicon-manifest.json")
DEFAULT_SEARCH_OUT = Path("site/src/data/lexicon-search-index.json")
DEFAULT_SEARCH_ALIASES_OUT = Path("site/src/data/lexicon-search-aliases.json")
DEFAULT_SEARCH_SHARDS_OUT = Path("site/src/data/lexicon-search-shards.json")
DEFAULT_SEARCH_SHARD_DIR: Path | None = None
DEFAULT_BROWSE_META_OUT = Path("site/src/data/lexicon-browse-meta.json")
DEFAULT_BROWSE_FLAGGED_OUT = Path("site/src/data/lexicon-browse-flagged.json")
DEFAULT_BROWSE_DIR = Path("site/public/lexicon/browse")
# A pinned runtime tree is the Pages deployment projection, not the committed
# DB-derived snapshot above. It writes to this ignored build directory so a
# release build never rewrites tracked files (#12527). The site reads it through
# site/src/lib/lexicon/atlas-artifact-selection.mjs, whose PINNED_ARTIFACT_DIRNAME
# must name the same directory.
PINNED_ARTIFACT_ROOT = Path("site/.atlas-pinned")
PINNED_DATA_DIR = PINNED_ARTIFACT_ROOT / "data"
PINNED_BROWSE_DIR = PINNED_ARTIFACT_ROOT / "public/lexicon/browse"
# Written last, beside the pinned search index: the identity of the runtime tree the set
# came from, so the site refuses a complete set left by another or interrupted generation.
PINNED_SOURCE_MARKER = "pinned-source.json"

CEFR_LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}
UKRAINIAN_ALPHABET = tuple("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ")
UKRAINIAN_LETTER_SET = set(UKRAINIAN_ALPHABET)
CLASSIFICATION_CODES = ("avoid", "rus", "calq", "arch", "dial", "hist", "borr")
ENTRY_TYPES = (
    "lemma",
    "expression",
    "phraseologism",
    "proverb",
    "multiword_term",
    "proper_name",
)
_UK_SORT_ORDER = {letter: index for index, letter in enumerate(UKRAINIAN_ALPHABET)}
_TOKEN_RE = re.compile(r"[\w\u0400-\u04ff]+", re.UNICODE)
_LEADING_SENSE_RE = re.compile(r"^\s*\d+[.)]\s*")
_NEXT_SENSE_RE = re.compile(r"\s+\d+[.)]\s+")
_TYPEAHEAD_GLOSS_SOFT_CAP = 160
_TYPEAHEAD_GLOSS_HARD_CAP = 180
# Protect mid-definition abbreviations so sentence splits do not fire on them.
# Deliberately omit ``ст.`` / ``р.`` — those often end a sense before examples.
_TYPEAHEAD_ABBREV_PROTECT = (
    "і т. ін.",
    "і т. д.",
    "т. ін.",
    "т. д.",
    "н. е.",
    "заст.",
    "діал.",
    "розм.",
    "перен.",
    "спец.",
    "поет.",
    "рідко.",
    "одн.",
    "мн.",
    "див.",
    "пор.",
)

# A gerund's spelling does not identify its infinitive (for example, ``йдучи``
# does not derive from ``*йдти``).  Only preserve an explicit parent attested
# in a sourced Ukrainian definition or an existing VESUM-backed morphology
# hint.  ``Дієпр.`` is deliberately excluded: it abbreviates
# ``дієприкметник``, not ``дієприслівник``.
_UKRAINIAN_WORD_CHARS = "А-Яа-яЄєІіЇїҐґ\u0300\u0301"
_UKRAINIAN_WORD_RE = rf"[{_UKRAINIAN_WORD_CHARS}]+(?:['’ʼ-][{_UKRAINIAN_WORD_CHARS}]+)*"
_GERUND_PARENT_RE = re.compile(
    rf"(?<![{_UKRAINIAN_WORD_CHARS}])дієприсл\.(?![{_UKRAINIAN_WORD_CHARS}])"
    rf"[\s\S]*?(?<![{_UKRAINIAN_WORD_CHARS}])до\s+({_UKRAINIAN_WORD_RE})",
    re.IGNORECASE,
)
_GERUND_PARENT_WORD_RE = re.compile(rf"^{_UKRAINIAN_WORD_RE}$")
_PARENT_APOSTROPHE_TRANSLATION = str.maketrans({"’": "'", "ʼ": "'"})


def _load_helper_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load helper module {name} from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_TRANSLITERATE = _load_helper_module(
    "_atlas_transliterate",
    PROJECT_ROOT / "scripts" / "etymology" / "transliterate.py",
)
transliterate = _TRANSLITERATE.transliterate

_LEXEME_FILTER = _load_helper_module(
    "_atlas_lexeme_filter",
    PROJECT_ROOT / "scripts" / "audit" / "lexeme_filter.py",
)
is_lexeme_entry = _LEXEME_FILTER.is_lexeme_entry
_SURZHYK_SOURCE = _LEXEME_FILTER.SURZHYK_SOURCE

# One source-scope contract for producer and projection (#9603); the module is
# stdlib-only at import time, so the frontend CI interpreter can load it.
_HERITAGE_CLASSIFIER = _load_helper_module(
    "_atlas_heritage_classifier",
    PROJECT_ROOT / "scripts" / "lexicon" / "heritage_classifier.py",
)
resolve_usage_label = _HERITAGE_CLASSIFIER.resolve_usage_label
# Curated inputs of the ``usageSources`` projection in browse meta.
USAGE_SOURCE_INPUTS = ("registry/lexicon/heritage_pairs.yaml", "scripts/lexicon/calque_corrections.py")
DISCOVERY_EXCLUSIONS_INPUT = "registry/lexicon/atlas-discovery-exclusions.json"
_USAGE_SOURCES: dict[str, dict[str, Any]] | None = None


def usage_sources() -> dict[str, dict[str, Any]]:
    """Current curated source proof by headword (``usage_source_records``), cached."""
    global _USAGE_SOURCES
    if _USAGE_SOURCES is None:
        _USAGE_SOURCES = _HERITAGE_CLASSIFIER.usage_source_records()
    return _USAGE_SOURCES


def usage_sources_payload() -> dict[str, Any]:
    """The ``usageSources`` projection: proof records plus the digests of their inputs."""
    return {
        "schema": "atlas-usage-sources.v1",
        "inputs": {path: _sha256((PROJECT_ROOT / path).read_bytes()) for path in USAGE_SOURCE_INPUTS},
        "records": usage_sources(),
    }


def discovery_exclusions_payload() -> dict[str, Any]:
    """The ``discoveryExclusions`` projection: reviewed excluded slugs plus the policy digest."""
    policy_path = PROJECT_ROOT / DISCOVERY_EXCLUSIONS_INPUT
    raw = policy_path.read_bytes()
    policy = json.loads(raw)
    if (
        not isinstance(policy, Mapping)
        or policy.get("schema") != "atlas-discovery-exclusions"
        or policy.get("schemaVersion") != 1
        or not isinstance(policy.get("exclusions"), list)
    ):
        raise ValueError(f"invalid Atlas discovery exclusions schema at {policy_path}")
    slugs: set[str] = set()
    for record in policy["exclusions"]:
        slug = record.get("slug") if isinstance(record, Mapping) else None
        if not isinstance(slug, str) or not slug.strip():
            raise ValueError(f"incomplete Atlas discovery exclusion entry at {policy_path}")
        slugs.add(slug.strip())
    return {
        "schema": "atlas-discovery-exclusions.v1",
        "inputs": {DISCOVERY_EXCLUSIONS_INPUT: _sha256(raw)},
        "slugs": sorted(slugs),
    }


def kind_for_source(source: Any) -> str:
    if isinstance(source, str) and source.startswith("built_vocabulary"):
        return "vyv"
    if source == "plan_required":
        return "obov"
    if source == "plan_recommended":
        return "rek"
    if source == _SURZHYK_SOURCE:
        return "avoid"
    return "other"


def _clean_text(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None


def _definition_strings(value: object) -> list[str]:
    """Return source-definition prose without treating arbitrary metadata as text."""
    if not isinstance(value, list):
        return []
    strings: list[str] = []
    for item in value:
        if isinstance(item, str):
            strings.append(item)
        elif isinstance(item, Mapping):
            for key in ("text", "definition", "value"):
                text = item.get(key)
                if isinstance(text, str):
                    strings.append(text)
    return strings


def _is_anna_copy_source(value: object) -> bool:
    source = _clean_text(value)
    if not source:
        return False
    normalized = source.casefold()
    return any(marker in normalized for marker in ("anna", "ohoiko", "learner_english_gloss"))


def _sourced_gerund_definition_hints(entry: Mapping[str, Any]) -> list[str]:
    """Collect only dictionary/enrichment definitions with declared sources.

    ``articles.gloss`` is the learner-facing typeahead gloss and is not a
    dictionary provenance field.  Do not turn its wording into a grammatical
    relationship.  The same is true of form notes: an entry may be labelled a
    gerund there without naming the generating infinitive.  Anna/Ohoiko
    learner copy is likewise outside this dictionary-evidence boundary.
    """
    enrichment = entry.get("enrichment")
    if not isinstance(enrichment, Mapping):
        return []

    hints: list[str] = []
    meaning = enrichment.get("meaning")
    if (
        isinstance(meaning, Mapping)
        and _clean_text(meaning.get("source"))
        and not _is_anna_copy_source(meaning.get("source"))
    ):
        hints.extend(_definition_strings(meaning.get("definitions")))

    cards = enrichment.get("definition_cards")
    if not isinstance(cards, list):
        return hints
    for card in cards:
        if (
            not isinstance(card, Mapping)
            or not _clean_text(card.get("source"))
            or _is_anna_copy_source(card.get("source"))
        ):
            continue
        hints.extend(_definition_strings(card.get("definitions")))
    return hints


def _clean_gerund_parent(value: object) -> str | None:
    parent = _clean_text(value)
    if not parent or not _GERUND_PARENT_WORD_RE.fullmatch(parent):
        return None
    return parent


def _normalized_parent_hint(value: str) -> str:
    """Compare explicit parent hints without deriving or changing a lemma."""
    return (
        unicodedata.normalize("NFC", value)
        .replace("\u0301", "")
        .replace("\u0300", "")
        .translate(_PARENT_APOSTROPHE_TRANSLATION)
        .casefold()
    )


def _gerund_parent(entry: Mapping[str, Any]) -> str | None:
    """Return one provenance-safe gerund parent, otherwise fail closed.

    A dictionary definition may explicitly state ``Дієприсл. … до <verb>``.
    Separately, VESUM ``pos=advp`` establishes that a stored morphology parent
    belongs to a gerund; VESUM alone never supplies or implies that parent.
    Conflicting source hints are intentionally omitted from the public catalog.
    """
    candidates: dict[str, str] = {}
    for hint in _sourced_gerund_definition_hints(entry):
        for match in _GERUND_PARENT_RE.finditer(hint):
            parent = _clean_gerund_parent(match.group(1))
            if parent:
                candidates.setdefault(_normalized_parent_hint(parent), parent)

    enrichment = entry.get("enrichment")
    morphology = enrichment.get("morphology") if isinstance(enrichment, Mapping) else None
    if isinstance(morphology, Mapping):
        paradigm = morphology.get("paradigm")
        if (
            morphology.get("source") == "VESUM"
            and morphology.get("pos") == "advp"
            and isinstance(paradigm, Mapping)
        ):
            parent = _clean_gerund_parent(paradigm.get("verb"))
            if parent:
                candidates.setdefault(_normalized_parent_hint(parent), parent)

    return next(iter(candidates.values())) if len(candidates) == 1 else None


def _json_bytes(payload: object) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalized_search_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return unicodedata.normalize("NFC", value).replace("\u0301", "").lower()


def _shard_key_for_char(char: str) -> str:
    if len(char) != 1:
        raise ValueError(f"search shard char must be exactly one character, got {char!r}")
    if "a" <= char <= "z":
        return f"latin-{char}"
    if "0" <= char <= "9":
        return f"digit-{char}"
    return f"u{ord(char):04x}"


def _first_token_chars(value: object) -> set[str]:
    normalized = _normalized_search_text(value)
    chars: set[str] = set()
    for token in _TOKEN_RE.findall(normalized):
        if token:
            chars.add(token[0])
    return chars


def _search_shard_chars(row: Mapping[str, Any]) -> set[str]:
    chars = set()
    chars.update(_first_token_chars(row.get("l")))
    chars.update(_first_token_chars(row.get("r")))
    chars.update(_first_token_chars(row.get("g")))
    return chars


def _heritage_status(entry: Mapping[str, Any]) -> Mapping[str, Any]:
    enrichment = entry.get("enrichment")
    if isinstance(enrichment, Mapping):
        heritage = enrichment.get("heritage")
        if isinstance(heritage, Mapping):
            return heritage
    heritage_status = entry.get("heritage_status")
    if isinstance(heritage_status, Mapping):
        return heritage_status
    return {}


def _cefr_level(entry: Mapping[str, Any]) -> str | None:
    enrichment = entry.get("enrichment")
    if isinstance(enrichment, Mapping):
        cefr = enrichment.get("cefr")
        if isinstance(cefr, Mapping):
            level = _clean_text(cefr.get("level"))
            if level and level.strip().upper() in CEFR_LEVELS:
                return level.strip().upper()
    root_cefr = entry.get("cefr")
    if isinstance(root_cefr, Mapping):
        level = _clean_text(root_cefr.get("level"))
        if level and level.strip().upper() in CEFR_LEVELS:
            return level.strip().upper()
    else:
        level = _clean_text(root_cefr)
        if level and level.strip().upper() in CEFR_LEVELS:
            return level.strip().upper()
    return None


def _initial_letter(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    for char in value.strip().upper():
        if char in UKRAINIAN_LETTER_SET:
            return char
        if char.isalpha():
            return None
    return None


def _uk_sort_key(value: object) -> tuple[tuple[int, str], ...]:
    text = str(value or "").strip().upper()
    key: list[tuple[int, str]] = []
    for char in text:
        key.append((_UK_SORT_ORDER.get(char, len(_UK_SORT_ORDER) + ord(char)), char))
    return tuple(key)


def _definition_cards(entry: Mapping[str, Any]) -> object:
    enrichment = entry.get("enrichment")
    if isinstance(enrichment, Mapping):
        return enrichment.get("definition_cards")
    return None


def classification_code(entry: Mapping[str, Any]) -> str | None:
    """Return compact Atlas browse classification code, if any.

    Stored ``warning_severity``/``classification`` fields are never trusted on
    their own: a code is emitted only for a lemma-scoped label bound to the
    headword by source evidence (``resolve_usage_label``). Russianism and
    calque proof comes from the current curated records (``usage_sources``),
    never from citations stored with the entry. Sense, phrase, reverse-calque
    and unresolved records stay unlabelled in browse. The ``surzhyk_to_avoid``
    list is provenance, not authority: it upgrades a bound Russianism/calque
    to ``avoid`` and never labels a word alone (#9603).
    """

    headword = _clean_text(entry.get("lemma"))
    label = resolve_usage_label(
        dict(_heritage_status(entry)),
        headword=headword,
        definition_cards=_definition_cards(entry),
        gloss=_clean_text(entry.get("gloss")),
        source_proof=usage_sources().get(_HERITAGE_CLASSIFIER._normalize_word(headword or "")) or {},
    )
    if label["scope"] != "lemma" or label["code"] not in CLASSIFICATION_CODES:
        return None
    if label["code"] in {"rus", "calq"} and kind_for_source(entry.get("primary_source")) == "avoid":
        return "avoid"
    return str(label["code"])


_EDITORIAL_GLOSS_RE = re.compile(r"^\s*(avoid|rus|calque)\s*:\s*(\S.*?)\s*$", re.IGNORECASE | re.DOTALL)
_EDITORIAL_GLOSS_LEADS = {"avoid": "радять", "rus": "русизм —", "calque": "калька —"}
_EMBEDDED_NORM_RE = re.compile(r"\(([^()]*\b(?:calque|russianism|surzhyk|standard Ukrainian)\b[^()]*)\)", re.IGNORECASE)


def display_gloss(gloss: object, code: str | None) -> object:
    """Browse/search gloss for ``gloss`` under browse ``code`` (#9603).

    An editorial ``avoid:``/``rus:``/``calque:`` gloss or embedded ``(… calque …)``
    clause reads as a word-wide instruction, so it stays verbatim only for a
    lemma-bound Russianism or calque; otherwise it is a qualified Atlas note beside
    the meaning (``displayGloss`` in heritage-severity.ts). The stored gloss is unchanged.
    """
    if not isinstance(gloss, str) or code in {"avoid", "rus", "calq"}:
        return gloss
    match = _EDITORIAL_GLOSS_RE.match(gloss)
    if match is None:
        return _EMBEDDED_NORM_RE.sub(r"(примітка Атласу: «\1»; обсяг застереження не встановлено)", gloss)
    lead = _EDITORIAL_GLOSS_LEADS[match[1].lower()]
    return f"примітка Атласу: {lead} «{match[2]}»; обсяг застереження не встановлено"


def _translation_gloss(entry: Mapping[str, Any]) -> str | None:
    enrichment = entry.get("enrichment")
    if not isinstance(enrichment, Mapping):
        return None
    translation = enrichment.get("translation")
    if not isinstance(translation, Mapping):
        return None
    terms = translation.get("en")
    if not isinstance(terms, list):
        return None
    cleaned = [_clean_text(term) for term in terms]
    visible = [term for term in cleaned if term]
    return "; ".join(visible[:3]) if visible else None


def _protect_typeahead_abbreviations(text: str) -> tuple[str, dict[str, str]]:
    placeholders: dict[str, str] = {}
    protected = text
    for index, abbr in enumerate(_TYPEAHEAD_ABBREV_PROTECT):
        token = f"\0ABB{index}\0"
        if abbr in protected:
            protected = protected.replace(abbr, token)
            placeholders[token] = abbr
    return protected, placeholders


def _restore_typeahead_abbreviations(text: str, placeholders: Mapping[str, str]) -> str:
    restored = text
    for token, abbr in placeholders.items():
        restored = restored.replace(token, abbr)
    return restored


def _typeahead_sentences(text: str) -> list[str]:
    protected, placeholders = _protect_typeahead_abbreviations(text)
    parts = re.split(r"(?<=[.!?])\s+(?=[«\"„“А-ЯA-ZҐІЇЄ])", protected)
    return [
        _restore_typeahead_abbreviations(part.strip(), placeholders)
        for part in parts
        if part.strip()
    ]


def _cap_typeahead_gloss(text: str, limit: int) -> str:
    """Hard-cap without appending ``...`` (hanging ellipsis hides poem mash)."""
    if len(text) <= limit:
        return text
    window = text[:limit]
    for sep in ("; ", ", ", " — ", " – ", " - ", " "):
        pos = window.rfind(sep)
        if pos > limit // 2:
            return window[:pos].rstrip(" ;,")
    return window.rstrip(" ;,")


def _sanitize_typeahead_gloss(value: object) -> str | None:
    """Keep typeahead ``g`` as sense-1 definition prose only.

    Catalog glosses sometimes concatenate sense 1 with a later literary quote and
    a mid-line ``...`` mash (e.g. воєвода). Typeahead should show one short
    definition, never a chopped poem fragment.
    """

    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None

    text = _LEADING_SENSE_RE.sub("", text, count=1).strip()
    if not text:
        return None

    next_sense = _NEXT_SENSE_RE.search(text)
    if next_sense is not None:
        text = text[: next_sense.start()].rstrip()

    # Prefer the earliest marker in the string — not the first marker type in
    # the tuple. Mixed glosses (e.g. ба) put Unicode ``…`` before a later ASCII
    # ``...``; scanning ``("...", "…")`` and breaking on the first hit otherwise
    # keeps the literary dialogue between them.
    had_ellipsis = False
    ellipsis_hits = [idx for marker in ("...", "…") if (idx := text.find(marker)) != -1]
    if ellipsis_hits:
        text = text[: min(ellipsis_hits)].rstrip(" ;,")
        had_ellipsis = True

    if not text:
        return None

    # Short, clean glosses (вода) stay untouched after sense-number peel.
    if not had_ellipsis and len(text) <= _TYPEAHEAD_GLOSS_SOFT_CAP:
        return text

    sentences = _typeahead_sentences(text)
    if not sentences:
        capped = _cap_typeahead_gloss(text, _TYPEAHEAD_GLOSS_HARD_CAP)
        return capped or None

    max_sentences = 1 if had_ellipsis else 2
    chosen: list[str] = []
    for sentence in sentences[:max_sentences]:
        trial = " ".join([*chosen, sentence]) if chosen else sentence
        if chosen and len(trial) > _TYPEAHEAD_GLOSS_HARD_CAP:
            break
        chosen.append(sentence)
        if len(" ".join(chosen)) >= _TYPEAHEAD_GLOSS_SOFT_CAP:
            break

    result = _cap_typeahead_gloss(" ".join(chosen).strip(), _TYPEAHEAD_GLOSS_HARD_CAP)
    return result or None


def _search_gloss(entry: Mapping[str, Any]) -> str | None:
    return _sanitize_typeahead_gloss(entry.get("gloss")) or _translation_gloss(entry)


def _search_row(entry: dict[str, Any]) -> dict[str, Any] | None:
    if not is_lexeme_entry(entry):
        return None

    lemma = entry.get("lemma")
    slug = entry.get("url_slug")
    gloss = _search_gloss(entry)
    row = {
        "l": lemma,
        "s": slug,
        "g": gloss,
        "r": transliterate(lemma),
        "k": kind_for_source(entry.get("primary_source")),
    }
    level = _cefr_level(entry)
    if level:
        row["c"] = level
    cls = classification_code(entry)
    row["g"] = display_gloss(gloss, cls)
    if cls:
        row["cls"] = cls
    gerund_parent = _gerund_parent(entry)
    if gerund_parent:
        # ``p`` is a compact, source-backed gerund → infinitive hint for the
        # Atlas link catalog.  It is never inferred from the gerund spelling.
        row["p"] = gerund_parent
    return row


def _browse_row(row: Mapping[str, Any]) -> dict[str, Any]:
    browse_row = {
        "l": row["l"],
        "s": row["s"],
        "g": row.get("g"),
        "c": row.get("c"),
        "hay": " ".join(
            str(value)
            for value in (row.get("l"), row.get("g"), row.get("r"))
            if isinstance(value, str) and value
        ).lower(),
    }
    cls = row.get("cls")
    if cls:
        browse_row["cls"] = cls
    return browse_row


def _flagged_browse_row(row: Mapping[str, Any], letter: str) -> dict[str, Any]:
    return {
        "l": row["l"],
        "s": row["s"],
        "g": row.get("g"),
        "c": row.get("c"),
        "cls": row.get("cls"),
        "letter": letter,
    }


def build_index(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = [_search_row(entry) for entry in entries]
    visible = [row for row in rows if row is not None]
    return sorted(visible, key=lambda row: _uk_sort_key(row["l"]))


def _site_build_entry_model_gates(conn: SQLiteConnection) -> None:
    """Fail the site artifact build on the entry-model's count/target gates.

    ``atlas_db`` runs the same checks while materializing the database. Repeating
    them here makes both gates part of the site build, so a stale or hand-edited
    database cannot reach a public search artifact without an explicit failure.
    """

    reviewed_entries = conn.execute(
        "SELECT COUNT(*) FROM articles WHERE review_state = 'approved' AND visibility = 'public'"
    ).fetchone()[0]
    public_routes = conn.execute(
        "SELECT COUNT(*) FROM article_payloads WHERE is_public_route = 1"
    ).fetchone()[0]
    form_alias_routes = conn.execute(
        """SELECT COUNT(*)
           FROM article_payloads AS payload
           LEFT JOIN articles AS article ON article.slug = payload.slug
           WHERE payload.is_public_route = 1 AND article.slug IS NULL"""
    ).fetchone()[0]
    routed_reviewed = conn.execute(
        """SELECT COUNT(*)
           FROM article_payloads AS payload
           JOIN articles AS article ON article.slug = payload.slug
           WHERE payload.is_public_route = 1
             AND article.review_state = 'approved'
             AND article.visibility = 'public'"""
    ).fetchone()[0]
    if reviewed_entries != public_routes - form_alias_routes or reviewed_entries != routed_reviewed:
        raise ValueError(
            "article_vs_alias_count failure: form_of and alias records must not increment "
            "reviewed entry totals — "
            f"reviewed entries={reviewed_entries}, public routes={public_routes}, "
            f"form_of routes={form_alias_routes}, routed approved-public articles={routed_reviewed}"
        )

    invalid_aliases = conn.execute(
        """SELECT alias.alias, alias.kind, alias.target_slug
           FROM aliases AS alias
           LEFT JOIN articles AS article ON article.slug = alias.target_slug
           WHERE alias.visibility = 'public'
             AND (
                 article.slug IS NULL
                 OR article.review_state != 'approved'
                 OR article.visibility != 'public'
             )
           ORDER BY alias.target_slug, alias.kind, alias.alias"""
    ).fetchall()
    if invalid_aliases:
        details = "; ".join(
            f"alias={alias!r} kind={kind!r} target_slug={target!r}"
            for alias, kind, target in invalid_aliases[:5]
        )
        raise ValueError(
            "alias_target_integrity failure: public aliases must resolve to approved public "
            f"articles ({len(invalid_aliases)} invalid): {details}"
        )


def _primary_source_for_slug(conn: SQLiteConnection, slug: str) -> str | None:
    families = [
        row[0]
        for row in conn.execute(
            "SELECT source_family FROM article_provenance WHERE slug = ? ORDER BY rowid",
            (slug,),
        )
        if row[0]
    ]
    if _SURZHYK_SOURCE in families:
        return _SURZHYK_SOURCE
    return families[0] if families else None


def _heritage_status_for_slug(
    conn: SQLiteConnection,
    slug: str,
    *,
    heritage_classification: str | None,
) -> Mapping[str, Any]:
    row = conn.execute(
        "SELECT payload_json FROM enrichment WHERE slug = ? AND section = 'heritage_status'",
        (slug,),
    ).fetchone()
    if row is not None:
        payload = json.loads(row[0])
        if isinstance(payload, dict):
            if heritage_classification and not payload.get("classification"):
                return {**payload, "classification": heritage_classification}
            return payload
    if heritage_classification:
        return {"classification": heritage_classification}
    return {}


def _definition_cards_for_slug(conn: SQLiteConnection, slug: str) -> object:
    row = conn.execute(
        "SELECT payload_json FROM enrichment WHERE slug = ? AND section = 'definition_cards'",
        (slug,),
    ).fetchone()
    if row is None:
        return None
    try:
        return json.loads(row[0])
    except (TypeError, json.JSONDecodeError):
        return None


def browse_rows_from_db_articles(
    articles: list[dict[str, Any]],
    db_path: Path,
) -> list[dict[str, Any]]:
    """Attach browse ``cls`` codes to DB article rows using stored heritage/provenance."""

    conn = _open_readonly(db_path)
    try:
        article_meta = {
            slug: (heritage_classification, lemma, gloss)
            for slug, heritage_classification, lemma, gloss in conn.execute(
                "SELECT slug, heritage_classification, lemma, gloss FROM articles"
            )
        }
        browse_rows: list[dict[str, Any]] = []
        for row in articles:
            slug = str(row["s"])
            heritage_classification, lemma, gloss = article_meta.get(slug, (None, None, None))
            pseudo_entry = {
                "lemma": lemma or row.get("l"),
                "gloss": gloss or row.get("g"),
                "primary_source": _primary_source_for_slug(conn, slug),
                "heritage_status": _heritage_status_for_slug(
                    conn,
                    slug,
                    heritage_classification=_clean_text(heritage_classification),
                ),
                "enrichment": {"definition_cards": _definition_cards_for_slug(conn, slug)},
            }
            cls = classification_code(pseudo_entry)
            browse_row = {**row, "g": display_gloss(row.get("g"), cls)}
            if cls:
                browse_row["cls"] = cls
            browse_rows.append(browse_row)
        return browse_rows
    finally:
        conn.close()


def guard_browse_staleness(
    browse_meta_out: Path,
    reviewed_article_count: int,
    *,
    will_refresh_browse: bool,
) -> None:
    """Fail loudly when search would advance but browse artifacts would stay pinned."""

    if will_refresh_browse or not browse_meta_out.is_file():
        return
    try:
        existing = json.loads(browse_meta_out.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    existing_total = existing.get("total")
    if isinstance(existing_total, int) and existing_total < reviewed_article_count:
        raise SystemExit(
            "browse-meta stale: "
            f"{existing_total} browse records pinned while DB has "
            f"{reviewed_article_count} reviewed articles; refusing to refresh search "
            "index without also refreshing browse artifacts"
        )


def verify_browse_artifacts_written(
    meta_out: Path,
    browse_dir: Path,
    expected_total: int,
) -> None:
    """Fail loudly when browse outputs were not written or do not match the build."""

    if not meta_out.is_file():
        raise SystemExit(f"browse-meta not written: {meta_out}")
    meta = json.loads(meta_out.read_text(encoding="utf-8"))
    actual_total = meta.get("total")
    if actual_total != expected_total:
        raise SystemExit(
            "browse-meta total mismatch after write: "
            f"expected {expected_total}, got {actual_total!r}"
        )
    letter_counts = meta.get("letterCounts")
    if not isinstance(letter_counts, dict):
        raise SystemExit("browse-meta missing letterCounts after write")
    shard_total = sum(int(letter_counts.get(letter, 0)) for letter in UKRAINIAN_ALPHABET)
    if shard_total != expected_total:
        raise SystemExit(
            "browse-meta letterCounts sum mismatch after write: "
            f"expected {expected_total}, got {shard_total}"
        )
    for letter in UKRAINIAN_ALPHABET:
        count = int(letter_counts.get(letter, 0))
        shard_path = browse_dir / f"{letter}.json"
        if count == 0:
            if shard_path.exists():
                raise SystemExit(
                    f"browse shard {shard_path} must not exist when letterCounts[{letter!r}] is 0"
                )
            continue
        if not shard_path.is_file():
            raise SystemExit(f"browse shard missing for letter {letter!r}: {shard_path}")
        shard_rows = json.loads(shard_path.read_text(encoding="utf-8"))
        if len(shard_rows) != count:
            raise SystemExit(
                f"browse shard {letter!r} count mismatch: meta={count}, file={len(shard_rows)}"
            )


def build_atlas_db_search_artifacts(
    db_path: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    """Build public article and alias search artifacts from ``atlas.db`` only.

    Article records are the only rows counted as Atlas entries. Alias records
    retain their own artifact and resolve to an article slug at query time; they
    are deliberately never copied into the article index.
    """

    conn = _open_readonly(db_path)
    try:
        _site_build_entry_model_gates(conn)
        article_rows = conn.execute(
            """SELECT slug, display_head, gloss, entry_type, cefr
               FROM articles
               WHERE review_state = 'approved' AND visibility = 'public'
               ORDER BY display_head COLLATE NOCASE, slug"""
        ).fetchall()
        enrichment_by_slug: dict[str, dict[str, Any]] = defaultdict(dict)
        for slug, section, payload_json in conn.execute(
            """SELECT slug, section, payload_json
               FROM enrichment
               WHERE section IN ('meaning', 'definition_cards', 'morphology')"""
        ):
            try:
                payload = json.loads(payload_json)
            except (TypeError, json.JSONDecodeError):
                # A malformed enrichment payload cannot establish a public
                # grammatical relationship; skip it rather than guessing.
                continue
            # ``definition_cards`` is a JSON list; the other inspected
            # sections are mappings.  Keep only those container shapes and
            # let the provenance extractor validate their nested fields.
            if isinstance(payload, (Mapping, list)):
                enrichment_by_slug[str(slug)][str(section)] = payload
        articles: list[dict[str, Any]] = []
        for slug, display_head, gloss, entry_type, cefr in article_rows:
            row: dict[str, Any] = {
                "l": display_head,
                "s": slug,
                "g": _sanitize_typeahead_gloss(gloss),
                "r": transliterate(display_head),
                "t": entry_type,
            }
            level = _clean_text(cefr)
            if level:
                row["c"] = level
            gerund_parent = _gerund_parent({"enrichment": enrichment_by_slug.get(str(slug), {})})
            if gerund_parent:
                # Preserve the producer-verified parent in the exact search
                # rows consumed by both the prerendered and client Atlas.
                row["p"] = gerund_parent
            articles.append(row)
        articles.sort(key=lambda row: _uk_sort_key(row["l"]))

        # The schema permits the same approved alias for a target through
        # different kinds. Public search needs one resolver row per normalized
        # alias+target pair, with deterministic kind selection.
        alias_rows = conn.execute(
            """SELECT alias.alias, alias.kind, alias.target_slug, article.display_head
               FROM aliases AS alias
               JOIN articles AS article ON article.slug = alias.target_slug
               WHERE alias.visibility = 'public'
                 AND article.review_state = 'approved'
                 AND article.visibility = 'public'
               ORDER BY alias.alias COLLATE NOCASE, alias.target_slug, alias.kind"""
        ).fetchall()
        aliases: list[dict[str, Any]] = []
        seen_alias_targets: set[tuple[str, str]] = set()
        for alias, kind, target_slug, target_head in alias_rows:
            key = (_normalized_search_text(alias), target_slug)
            if not key[0] or key in seen_alias_targets:
                continue
            seen_alias_targets.add(key)
            aliases.append(
                {
                    "a": alias,
                    "k": kind,
                    "s": target_slug,
                    "h": target_head,
                }
            )
        aliases.sort(key=lambda row: (_uk_sort_key(row["a"]), row["s"], row["k"]))

        by_type = {entry_type: 0 for entry_type in ENTRY_TYPES}
        by_type.update(
            {
                entry_type: count
                for entry_type, count in conn.execute(
                    """SELECT entry_type, COUNT(*)
                       FROM articles
                       WHERE review_state = 'approved' AND visibility = 'public'
                       GROUP BY entry_type"""
                )
            }
        )
        public_alias_records = conn.execute(
            "SELECT COUNT(*) FROM aliases WHERE visibility = 'public'"
        ).fetchone()[0]
        return articles, aliases, {
            "reviewed_entries": len(articles),
            "public_alias_records": public_alias_records,
            "emitted_aliases": len(aliases),
            "deduplicated_aliases": public_alias_records - len(aliases),
            **{f"entry_type_{entry_type}": count for entry_type, count in by_type.items()},
        }
    finally:
        conn.close()


def build_search_shards(rows: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    shard_rows: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    prefix_map: dict[str, str] = {}
    for row in rows:
        for char in _search_shard_chars(row):
            key = _shard_key_for_char(char)
            prefix_map[char] = key
            shard_rows[key][str(row["s"])] = row

    shards = {
        key: sorted(slug_rows.values(), key=lambda row: _uk_sort_key(row["l"]))
        for key, slug_rows in sorted(shard_rows.items())
    }
    shard_meta: dict[str, dict[str, Any]] = {}
    for key, shard in shards.items():
        data = _json_bytes(shard)
        shard_meta[key] = {
            "path": f"/lexicon/search/{key}.json",
            "count": len(shard),
            "bytes": len(data),
            "sha256": _sha256(data),
        }

    full_index = _json_bytes(rows)
    return {
        "schema": "atlas-search-shards",
        "schemaVersion": 1,
        "strategy": "first-normalized-token-character",
        "total": len(rows),
        "fullIndex": {
            "path": "/lexicon/search-index.json",
            "count": len(rows),
            "bytes": len(full_index),
            "sha256": _sha256(full_index),
        },
        "shardCount": len(shards),
        "prefixMap": dict(sorted(prefix_map.items(), key=lambda item: item[0])),
        "shards": shard_meta,
    }, shards


def build_browse_outputs(
    rows: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    letter_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    chip_counts: defaultdict[str, int] = defaultdict(int)
    letter_chip: dict[str, defaultdict[str, int]] = defaultdict(lambda: defaultdict(int))
    flagged_rows: list[dict[str, Any]] = []

    for row in rows:
        letter = _initial_letter(row.get("l"))
        if not letter:
            continue
        browse_row = _browse_row(row)
        letter_rows[letter].append(browse_row)
        cls = browse_row.get("cls")
        if isinstance(cls, str):
            chip_counts[cls] += 1
            letter_chip[letter][cls] += 1
            flagged_rows.append(_flagged_browse_row(row, letter))

    shards = {
        letter: sorted(items, key=lambda item: _uk_sort_key(item["l"]))
        for letter, items in sorted(letter_rows.items(), key=lambda item: _uk_sort_key(item[0]))
    }
    browse_shards: dict[str, dict[str, Any]] = {}
    for letter, items in shards.items():
        data = _json_bytes(items)
        browse_shards[letter] = {
            "path": f"/lexicon/browse/{letter}.json",
            "count": len(items),
            "bytes": len(data),
            "sha256": _sha256(data),
        }

    meta = {
        "schema": "atlas-browse-meta",
        "schemaVersion": 1,
        "total": sum(len(items) for items in shards.values()),
        "letterCounts": {
            letter: len(shards.get(letter, [])) for letter in UKRAINIAN_ALPHABET
        },
        "chipCounts": {
            code: chip_counts[code]
            for code in CLASSIFICATION_CODES
            if chip_counts.get(code, 0) > 0
        },
        "letterChip": {
            letter: {
                code: letter_chip[letter].get(code, 0)
                for code in CLASSIFICATION_CODES
            }
            for letter in UKRAINIAN_ALPHABET
        },
        "browseShardCount": len(browse_shards),
        "browseShards": browse_shards,
        "usageSources": usage_sources_payload(),
        "discoveryExclusions": discovery_exclusions_payload(),
    }
    flagged_rows = sorted(flagged_rows, key=lambda item: _uk_sort_key(item["l"]))
    return meta, shards, flagged_rows


def _write_digest(path: Path, data: bytes) -> str:
    """Write `data` and return the SHA-256 of exactly those bytes (never re-read from disk)."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def write_index(rows: list[dict[str, Any]], out_path: Path) -> str:
    return _write_digest(out_path, _json_bytes(rows))


def write_aliases(rows: list[dict[str, Any]], out_path: Path) -> str:
    return _write_digest(out_path, _json_bytes(rows))


def write_search_shards(
    payload: Mapping[str, Any],
    shards: Mapping[str, list[dict[str, Any]]],
    out_path: Path,
    shard_dir: Path | None,
) -> str:
    digest = _write_digest(out_path, _json_bytes(payload))
    if shard_dir is None:
        return digest

    shard_dir.mkdir(parents=True, exist_ok=True)
    for old_shard in shard_dir.glob("*.json"):
        old_shard.unlink()
    for key, rows in shards.items():
        (shard_dir / f"{key}.json").write_bytes(_json_bytes(rows))
    return digest


def write_browse_outputs(
    meta: Mapping[str, Any],
    shards: Mapping[str, list[dict[str, Any]]],
    flagged_rows: list[dict[str, Any]],
    meta_out: Path,
    flagged_out: Path,
    browse_dir: Path,
) -> dict[str, Any]:
    """Write the browse outputs; return the SHA-256 of the exact bytes written for each."""

    meta_digest = _write_digest(meta_out, _json_bytes(meta))
    flagged_digest = _write_digest(flagged_out, _json_bytes(flagged_rows))

    browse_dir.mkdir(parents=True, exist_ok=True)
    for old_shard in browse_dir.glob("*.json"):
        old_shard.unlink()
    shard_digests = {
        f"{letter}.json": _write_digest(browse_dir / f"{letter}.json", _json_bytes(rows))
        for letter, rows in shards.items()
    }
    return {"meta": meta_digest, "flagged": flagged_digest, "shards": shard_digests}


def pinned_set_digests(data_dir: Path, browse_dir: Path) -> dict[str, dict[str, str]]:
    """SHA-256 of the five canonical JSON artifacts and of every browse shard, as written on disk."""

    names = (
        DEFAULT_SEARCH_OUT.name,
        DEFAULT_SEARCH_ALIASES_OUT.name,
        DEFAULT_SEARCH_SHARDS_OUT.name,
        DEFAULT_BROWSE_META_OUT.name,
        DEFAULT_BROWSE_FLAGGED_OUT.name,
    )
    return {
        "files": {name: hashlib.sha256((data_dir / name).read_bytes()).hexdigest() for name in sorted(names)},
        "browse": {
            shard.name: hashlib.sha256(shard.read_bytes()).hexdigest() for shard in sorted(browse_dir.glob("*.json"))
        },
    }


def resolve_output_path(explicit: Path | None, committed_default: Path, *, pinned: bool) -> Path:
    """Pick one output path: explicit flag, else the pinned build dir or the committed snapshot."""

    if explicit is not None:
        return explicit
    if not pinned:
        return committed_default
    if committed_default == DEFAULT_BROWSE_DIR:
        return PINNED_BROWSE_DIR
    return PINNED_DATA_DIR / committed_default.name


def report_runtime_source(rows: list[dict[str, Any]], parity: dict[str, Any] | None, manifest: Path) -> None:
    """The added report call; existing artifact and marker checks stay in main."""
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    from scripts.deploy.runtime_source_report import emit_report, report_source_freshness

    emit_report(report_source_freshness(rows, parity, manifest_path=manifest))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate compact Word Atlas search and browse indexes.\n"
            "Use the prepared immutable runtime tree for site builds, a verified extracted "
            "runtime for local preparation, or atlas.db for unpinned local builds."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python scripts/audit/generate_search_index.py --db data/atlas.db
  .venv/bin/python scripts/audit/generate_search_index.py --runtime-tree ./runtime-tree

Outputs: search index, alias index, search shard metadata, browse metadata and letter shards.
ATLAS_SEARCH_RUNTIME_TREE selects the verified tree prepared by site/scripts/prepare-atlas-search.py.
A pinned run writes to site/.atlas-pinned/ (ignored) and leaves the committed snapshot under
site/src/data and site/public/lexicon/browse untouched; an explicit output flag overrides this.
This generator neither downloads a runtime nor changes a release or pointer.
Exit codes: 0 on success; nonzero on invalid input or runtime integrity failure.
Related: scripts/deploy/vendor_atlas_tree.py; docs/runbooks/word-atlas-static-api.md; #10453.
""",
    )
    parser.add_argument(
        "--manifest", type=Path, default=DEFAULT_MANIFEST,
        help=f"Legacy input and independent freshness-report source in DB/runtime modes (default: {DEFAULT_MANIFEST})."
    )
    parser.add_argument(
        "--db",
        type=Path,
        help="Unpinned local input DB, e.g. data/atlas.db (default: legacy manifest).",
    )
    parser.add_argument(
        "--runtime-tree",
        type=Path,
        default=(os.environ.get("ATLAS_SEARCH_RUNTIME_TREE") or "").strip() or None,
        help="Verified extracted tree containing atlas/current.json; overrides DB (default: $ATLAS_SEARCH_RUNTIME_TREE or none).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help=f"Article search index output (default: {DEFAULT_SEARCH_OUT}; pinned runs: site/.atlas-pinned/).",
    )
    parser.add_argument(
        "--aliases-out",
        type=Path,
        default=None,
        help=f"Runtime/DB alias index output (default: {DEFAULT_SEARCH_ALIASES_OUT}; pinned runs: site/.atlas-pinned/).",
    )
    parser.add_argument(
        "--search-shards-out",
        type=Path,
        default=None,
        help=f"Search shard metadata output (default: {DEFAULT_SEARCH_SHARDS_OUT}; pinned runs: site/.atlas-pinned/).",
    )
    parser.add_argument(
        "--search-shard-dir",
        type=Path,
        default=DEFAULT_SEARCH_SHARD_DIR,
        help="Optional directory for search shard JSON, e.g. site/public/lexicon/search (default: none).",
    )
    parser.add_argument(
        "--browse-meta-out",
        type=Path,
        default=None,
        help=f"Browse metadata output (default: {DEFAULT_BROWSE_META_OUT}; pinned runs: site/.atlas-pinned/).",
    )
    parser.add_argument(
        "--browse-flagged-out",
        type=Path,
        default=None,
        help=f"Flagged browse rows output (default: {DEFAULT_BROWSE_FLAGGED_OUT}; pinned runs: site/.atlas-pinned/).",
    )
    parser.add_argument(
        "--browse-dir",
        type=Path,
        default=None,
        help=f"Browse letter shard directory (default: {DEFAULT_BROWSE_DIR}; pinned runs: site/.atlas-pinned/).",
    )
    args = parser.parse_args(argv)
    # Bind before any mode runs and outside every report-only handler. Not at module level: the frontend
    # build path-loads this file's helpers without the checkout on sys.path (tests/test_lexicon_path_loaders.py).
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    import scripts  # noqa: F401  (binds the product roots for the installed release)
    pinned = args.runtime_tree is not None
    args.out = resolve_output_path(args.out, DEFAULT_SEARCH_OUT, pinned=pinned)
    args.aliases_out = resolve_output_path(args.aliases_out, DEFAULT_SEARCH_ALIASES_OUT, pinned=pinned)
    args.search_shards_out = resolve_output_path(args.search_shards_out, DEFAULT_SEARCH_SHARDS_OUT, pinned=pinned)
    args.browse_meta_out = resolve_output_path(args.browse_meta_out, DEFAULT_BROWSE_META_OUT, pinned=pinned)
    args.browse_flagged_out = resolve_output_path(args.browse_flagged_out, DEFAULT_BROWSE_FLAGGED_OUT, pinned=pinned)
    args.browse_dir = resolve_output_path(args.browse_dir, DEFAULT_BROWSE_DIR, pinned=pinned)

    # The pinned-source marker binds the canonical pinned set by content digest, so whatever else
    # rewrites a canonical file later (another run, an override, an interrupted write) makes the
    # site refuse the set. It is published only by a pinned run that wrote every canonical output.
    canonical_paths = [
        resolve_output_path(None, default, pinned=True).resolve()
        for default in (
            DEFAULT_SEARCH_OUT,
            DEFAULT_SEARCH_ALIASES_OUT,
            DEFAULT_SEARCH_SHARDS_OUT,
            DEFAULT_BROWSE_META_OUT,
            DEFAULT_BROWSE_FLAGGED_OUT,
            DEFAULT_BROWSE_DIR,
        )
    ]
    written_paths = [
        path.resolve()
        for path in (
            args.out,
            args.aliases_out,
            args.search_shards_out,
            args.browse_meta_out,
            args.browse_flagged_out,
            args.browse_dir,
        )
    ]

    if args.runtime_tree is not None:
        # The vendor reader owns runtime membership and the public display
        # projection. Import lazily so unpinned DB/manifest execution stays small.
        if str(PROJECT_ROOT) not in sys.path:
            sys.path.insert(0, str(PROJECT_ROOT))
        from scripts.deploy.vendor_atlas_tree import build_pinned_search

        rows, aliases, parity = build_pinned_search(args.runtime_tree)
        meta, browse_shards, flagged_rows = build_browse_outputs(rows)
        search_shards, search_shard_rows = build_search_shards(rows)
        index_digest = write_index(rows, args.out)
        aliases_digest = write_aliases(aliases, args.aliases_out)
        shards_digest = write_search_shards(search_shards, search_shard_rows, args.search_shards_out, args.search_shard_dir)
        browse_digests = write_browse_outputs(
            meta, browse_shards, flagged_rows, args.browse_meta_out, args.browse_flagged_out, args.browse_dir
        )
        verify_browse_artifacts_written(args.browse_meta_out, args.browse_dir, meta["total"])
        if written_paths == canonical_paths:
            # Certify the bytes this run produced, not whatever the files hold now, and refuse to
            # certify when another writer replaced any of them in between.
            produced = {
                "files": {
                    DEFAULT_SEARCH_OUT.name: index_digest,
                    DEFAULT_SEARCH_ALIASES_OUT.name: aliases_digest,
                    DEFAULT_SEARCH_SHARDS_OUT.name: shards_digest,
                    DEFAULT_BROWSE_META_OUT.name: browse_digests["meta"],
                    DEFAULT_BROWSE_FLAGGED_OUT.name: browse_digests["flagged"],
                },
                "browse": browse_digests["shards"],
            }
            if pinned_set_digests(PINNED_DATA_DIR, PINNED_BROWSE_DIR) != produced:
                raise SystemExit(
                    "pinned set changed on disk while it was being written; "
                    f"not writing {PINNED_SOURCE_MARKER}, regenerate it"
                )
            (PINNED_DATA_DIR / PINNED_SOURCE_MARKER).write_bytes(
                _json_bytes(
                    {
                        "schema": "atlas-pinned-source",
                        "schemaVersion": 2,
                        "dataVersion": parity["dataVersion"],
                        "runtimeManifestSha256": parity["runtimeManifestSha256"],
                        **produced,
                    }
                )
            )
        print(
            "atlas pinned search/browse artifacts: "
            f"articles={len(rows)} aliases={len(aliases)} browse_records={meta['total']} "
            f"data_version={parity['dataVersion']}"
        )
        # Exception boundary: the added report call alone. All preexisting
        # runtime, browse and marker failures above remain fatal.
        try:
            report_runtime_source(rows, parity, args.manifest)
        except Exception:
            print('{"reasons":["report_error"],"status":"unknown"}')
            print("::warning title=Atlas runtime source::unknown report_error")
        return 0

    if args.db is not None:
        rows, aliases, counts = build_atlas_db_search_artifacts(args.db)
        reviewed_count = counts["reviewed_entries"]
        guard_browse_staleness(
            args.browse_meta_out,
            reviewed_count,
            will_refresh_browse=True,
        )
        browse_rows = browse_rows_from_db_articles(rows, args.db)
        # Search rows show the same scoped gloss as browse (#9603).
        rows = [{**row, "g": browse_row["g"]} for row, browse_row in zip(rows, browse_rows, strict=True)]
        meta, browse_shards, flagged_rows = build_browse_outputs(browse_rows)
        search_shards, search_shard_rows = build_search_shards(rows)
        write_index(rows, args.out)
        write_aliases(aliases, args.aliases_out)
        write_search_shards(
            search_shards,
            search_shard_rows,
            args.search_shards_out,
            args.search_shard_dir,
        )
        write_browse_outputs(
            meta,
            browse_shards,
            flagged_rows,
            args.browse_meta_out,
            args.browse_flagged_out,
            args.browse_dir,
        )
        verify_browse_artifacts_written(args.browse_meta_out, args.browse_dir, meta["total"])
        print(
            "atlas search artifacts: "
            f"reviewed_articles={counts['reviewed_entries']} "
            f"public_alias_records={counts['public_alias_records']} "
            f"emitted_aliases={counts['emitted_aliases']} "
            f"alias_deduplication={counts['deduplicated_aliases']} "
            f"browse_records={meta['total']}"
        )
        # Exception boundary: the added report call alone, after fatal DB and
        # browse checks. Reporting never changes generated bytes or exit codes.
        try:
            report_runtime_source(rows, None, args.manifest)
        except Exception:
            print('{"reasons":["report_error"],"status":"unknown"}')
            print("::warning title=Atlas runtime source::unknown report_error")
        return 0

    # Guard: the default --out target is the DB-derived reviewed-articles index
    # (rows carry "t"). A plain (legacy manifest-lemma) invocation must never
    # silently overwrite it — that shipped article-format loss in #5080 (caught
    # by test_committed_browse_records_remain_distinct_from_article_search_entries
    # only on the NEXT PR that ran pytest). Pass --db data/atlas.db to refresh
    # the articles index; the legacy mode needs a non-default --out.
    if args.out == DEFAULT_SEARCH_OUT and args.out.exists():
        try:
            existing = json.loads(args.out.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            existing = None
        if isinstance(existing, list) and existing and all("t" in row for row in existing):
            raise SystemExit(
                f"refusing legacy manifest-lemma run: {args.out} currently holds the "
                "DB-derived reviewed-articles index (rows carry 't'). Use "
                "--db data/atlas.db to refresh it, or pass an explicit non-default --out."
            )

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    entries = manifest.get("entries", [])
    if not isinstance(entries, list):
        raise ValueError("manifest entries must be list")

    rows = build_index(entries)
    search_shards, search_shard_rows = build_search_shards(rows)
    meta, shards, flagged_rows = build_browse_outputs(rows)
    write_index(rows, args.out)
    write_search_shards(search_shards, search_shard_rows, args.search_shards_out, args.search_shard_dir)
    write_browse_outputs(
        meta,
        shards,
        flagged_rows,
        args.browse_meta_out,
        args.browse_flagged_out,
        args.browse_dir,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
