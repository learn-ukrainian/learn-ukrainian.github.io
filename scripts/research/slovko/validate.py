#!/usr/bin/env python3
"""Validate the Slovko Ukrainian WordNet 2026-12-15 release against local Sources.

Reproducible CLI for learn-ukrainian #14177 (AC-01, AC-04).

All flags produced by this script are automated **suspicions**, not linguistic
verdicts. Per #14177 AC-04, machine flags must be triaged by a qualified
Ukrainian review seat before anything is reported upstream.

СУМ-11 is excluded as a normative source; it is queried strictly to detect
definitions, quotations, or Sovietization-risk content traceable to СУМ-11.

Default download/data path is ``data/corpus_audit/slovko`` (gitignored).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from lu_machinery.lib.readonly_sqlite import SQLiteConnection, open_readonly

# Ensure repo root is importable when invoked as a script path.
_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.lib.request_identity import build_user_agent

USER_AGENT = build_user_agent("learn-ukrainian-slovko-validator")

ZENODO_RECORD_ID = "25255780"
ZENODO_DOI = f"10.5281/zenodo.{ZENODO_RECORD_ID}"
ARCHIVE_FILENAME = "slovko-wordnet-2026-12-15-18575.zip"
ARCHIVE_URL = f"https://zenodo.org/api/records/{ZENODO_RECORD_ID}/files/{ARCHIVE_FILENAME}/content"
ARCHIVE_MD5 = "d04c0abf7d4d8cb9c30623eecf4c2f09"

DEFAULT_DATA_DIR = Path("data/corpus_audit/slovko")
DEFAULT_REPORT_PATH = Path("docs/research/2026-12-slovko-validation.md")


def _dict_row_factory(cursor: Any, row: tuple[Any, ...]) -> dict[str, Any]:
    return {col[0]: row[i] for i, col in enumerate(cursor.description)}


def open_sources_ro(path: Path) -> SQLiteConnection:
    """Open a SQLite store strictly read-only via the shared boundary helper."""
    conn = open_readonly(path)
    conn.row_factory = _dict_row_factory
    return cast(SQLiteConnection, conn)


def _default_sources_db_path() -> Path:
    from scripts.wiki.sources_db import SOURCES_DB_PATH

    return SOURCES_DB_PATH


def _default_vesum_db_path() -> Path:
    from scripts.verification.vesum import _resolve_vesum_db_path

    return _resolve_vesum_db_path()

DC_NS = "https://globalwordnet.github.io/schemas/dc/"
DC_IDENTIFIER = f"{{{DC_NS}}}identifier"
DC_DESCRIPTION = f"{{{DC_NS}}}description"
DC_SOURCE = f"{{{DC_NS}}}source"
DC_SUBJECT = f"{{{DC_NS}}}subject"
DC_TYPE = f"{{{DC_NS}}}type"
DC_CREATOR = f"{{{DC_NS}}}creator"

POS_MAP: dict[str, str] = {
    "n": "noun",
    "v": "verb",
    "a": "adj",
    "r": "adv",
}

PULS_POS_MAP: dict[str, str] = {
    "іменник": "n",
    "прикметник": "a",
    "прислівник": "r",
    "дієслово": "v",
    "дієслово (недок.)": "v",
    "дієслово (док.)": "v",
}

CEFR_LEVELS: tuple[str, ...] = ("A1", "A2", "B1", "B2", "C1")

FLAG_DESCRIPTIONS: dict[str, str] = {
    "vesum_missing": "Single-word lemma not found in local VESUM (suspicion).",
    "vesum_pos_mismatch": "Single-word lemma exists in VESUM, but none of its POS tags match Slovko POS (suspicion).",
    "vesum_multiword_missing_token": "Multi-word lemma not in VESUM as a unit and at least one token is missing from VESUM (suspicion).",
    "stress_mismatch_vs_ulif": "Stressed headword attached to Slovko entry differs from local ULIF stress index(es) (suspicion).",
    "stress_ulif_not_found": "Slovko entry attaches a stressed headword, but local ULIF has no stressed form for that lemma (suspicion).",
    "russian_shadow_suspicion": "In-process check_russian_shadow heuristic flagged the lemma (suspicion, not verdict).",
    "style_guide_suspicion": "Lemma matches a headword/phrase in Антоненко-Давидович style_guide table (suspicion, not verdict).",
    "antonenko_phrase_suspicion": "Definition or example matches a source-bound Антоненко-Давидович phrase pattern (suspicion, not verdict).",
    "sum11_cited_definition": "Sense dc:source explicitly cites sum11 (provenance flag).",
    "sum11_cited_example": "Example dc:source explicitly cites sum11 (provenance flag).",
    "sum11_definition_text_match": "Definition has high normalized text/token overlap with a local СУМ-11 entry for the same lemma (suspicion).",
    "sum11_example_text_match": "Example quote has high normalized overlap with a local СУМ-11 entry text for the same lemma (suspicion).",
    "sum11_sovietization_risk_suspicion": "Matched СУМ-11 entry has sovietization_risk > 0 AND a Sovietization keyword appears in Slovko's own definition/example (suspicion).",
}

_APOSTROPHE_TRANS = str.maketrans({ch: "'" for ch in "’ʼ`‘"})
_STRESS_MARKS_RE = re.compile(r"[\u0301\u0300]")
_HOMONYM_SUFFIX_RE = re.compile(r"\s+\d+$")
_WORD_RE = re.compile(r"[а-яіїєґА-ЯІЇЄҐa-zA-Z0-9']+")
_UK_VOWELS = frozenset("аеєиіїоуюяАЕЄИІЇОУЮЯ")
_STOP_ABBRS = frozenset({
    "розм", "заст", "перен", "діал", "рідко", "книжн", "поет", "іст", "анат",
    "бот", "зоол", "техн", "фіз", "хім", "мат", "мед", "муз", "філос", "юр",
    "спец", "прикм", "дієсл", "присл", "імен", "однокр", "недок", "док",
    "зменш", "пестл", "згруб", "жарт", "ірон", "зневаж", "вульг", "лайл",
    "або", "так", "само", "який", "яка", "яке", "які", "що", "для", "про",
    "при", "під", "над", "між", "без", "від", "через", "після", "перед",
    "теж", "також", "коли", "якщо", "тому", "щоб", "адже", "ін", "напр",
    "пор", "див", "тощо", "інш",
})

_DEFAULT_POS_CHECK_TAGS: dict[str, set[str]] = {
    "n": {"noun", "m", "f", "n", "p", "v_naz"},
    "v": {"verb", "inf"},
    "a": {"adj"},
    "r": {"adv"},
}


def normalize_apostrophes(text: str) -> str:
    """Normalize apostrophe variants to ASCII straight apostrophe."""
    return text.translate(_APOSTROPHE_TRANS)


def strip_stress(text: str) -> str:
    """Remove combining acute/grave stress marks."""
    return _STRESS_MARKS_RE.sub("", text)


def strip_homonym_suffix(headword: str) -> str:
    """Strip trailing numeric homonym index such as ``'переко́наний 1'``."""
    return _HOMONYM_SUFFIX_RE.sub("", headword.strip())


def normalize_lemma(text: str) -> str:
    """Normalize a lemma for cross-dictionary matching."""
    cleaned = unicodedata.normalize("NFC", strip_stress(text))
    cleaned = strip_homonym_suffix(cleaned)
    cleaned = normalize_apostrophes(cleaned).lower()
    return " ".join(cleaned.split())


def stress_vowel_indices(marked: str) -> tuple[str, list[int]]:
    """Return ``(unstressed_nfc, 0-based stressed char indices in unstressed_nfc)``.

    Operates on NFC base characters so Cyrillic letters with diacritics such as
    ``й`` (which NFD-decomposes into ``и`` + ``U+0306``) keep a single index,
    matching ``ulif_forms.stress_vowel_indices``.
    """
    nfc = unicodedata.normalize("NFC", normalize_apostrophes(marked))
    chars: list[str] = []
    indices: list[int] = []
    for ch in nfc:
        if ch in ("\u0301", "\u0300"):
            if chars:
                idx = len(chars) - 1
                if idx not in indices:
                    indices.append(idx)
            continue
        decomp = unicodedata.normalize("NFD", ch)
        if "\u0301" in decomp or "\u0300" in decomp:
            base = unicodedata.normalize("NFC", _STRESS_MARKS_RE.sub("", decomp))
            chars.append(base)
            idx = len(chars) - 1
            if idx not in indices:
                indices.append(idx)
        else:
            chars.append(ch)
    return "".join(chars), sorted(indices)


def count_vowels(text: str) -> int:
    """Count Ukrainian vowels in text."""
    return sum(1 for ch in strip_stress(text) if ch in _UK_VOWELS)


def normalize_text_for_match(text: str) -> str:
    """Normalize definition/quote text for overlap matching."""
    stripped = strip_stress(normalize_apostrophes(text)).lower()
    words = _WORD_RE.findall(stripped)
    return " ".join(words)


def content_tokens(text: str, min_len: int = 3) -> set[str]:
    """Return lowercase Ukrainian/alphanumeric content tokens excluding short abbrs."""
    norm = normalize_text_for_match(text)
    return {
        tok
        for tok in norm.split()
        if len(tok) >= min_len and tok not in _STOP_ABBRS
    }


def longest_common_ngram(words_a: list[str], words_b: list[str], max_check: int = 12) -> int:
    """Return length of the longest contiguous shared word sequence (capped)."""
    if not words_a or not words_b:
        return 0
    len_a, len_b = len(words_a), len(words_b)
    upper = min(len_a, len_b, max_check)
    # Build set of shorter n-grams only at candidate lengths via binary/top-down search.
    for n in range(upper, 2, -1):
        grams_a = {tuple(words_a[i : i + n]) for i in range(len_a - n + 1)}
        for j in range(len_b - n + 1):
            if tuple(words_b[j : j + n]) in grams_a:
                return n
    return 0


def compute_sum11_overlap(
    slovko_text: str,
    sum11_text: str,
    *,
    kind: str = "definition",
) -> dict[str, Any]:
    """Score normalized overlap between a Slovko definition/example and СУМ-11 text.

    Returns a dict with ``matched`` boolean and numeric overlap evidence.
    """
    norm_s = normalize_text_for_match(slovko_text)
    norm_11 = normalize_text_for_match(sum11_text)
    if not norm_s or not norm_11:
        return {"matched": False, "reason": None, "exact_substring": False, "containment": 0.0, "jaccard": 0.0, "longest_ngram": 0}

    words_s = norm_s.split()
    words_11 = norm_11.split()
    exact_sub = len(norm_s) >= 20 and norm_s in norm_11
    tok_s = content_tokens(norm_s)
    tok_11 = content_tokens(norm_11)
    if tok_s:
        inter = len(tok_s & tok_11)
        containment = inter / len(tok_s)
        jaccard = inter / len(tok_s | tok_11)
    else:
        containment = 0.0
        jaccard = 0.0
    ngram = longest_common_ngram(words_s, words_11)

    reason: str | None = None
    if exact_sub:
        reason = "exact_substring"
    elif kind == "example":
        if ngram >= 6:
            reason = f"shared_{ngram}_gram"
        elif len(tok_s) >= 4 and containment >= 0.75:
            reason = "high_token_containment"
    else:
        if ngram >= 5:
            reason = f"shared_{ngram}_gram"
        elif len(tok_s) >= 3 and containment >= 0.75 and jaccard >= 0.40:
            reason = "high_token_overlap"
        elif len(tok_s) == 2 and containment == 1.0 and jaccard >= 0.50:
            reason = "exact_short_tokens"

    return {
        "matched": reason is not None,
        "reason": reason,
        "exact_substring": exact_sub,
        "containment": round(containment, 4),
        "jaccard": round(jaccard, 4),
        "longest_ngram": ngram,
    }


def _file_md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_archive(
    data_dir: Path,
    *,
    url: str = ARCHIVE_URL,
    filename: str = ARCHIVE_FILENAME,
    expected_md5: str = ARCHIVE_MD5,
) -> Path:
    """Download the Slovko ZIP archive to ``data_dir`` and verify its MD5."""
    data_dir.mkdir(parents=True, exist_ok=True)
    dest = data_dir / filename
    if dest.exists() and _file_md5(dest) == expected_md5:
        return dest

    part = data_dir / f".{filename}.part"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp, part.open("wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        actual_md5 = _file_md5(part)
        if actual_md5 != expected_md5:
            part.unlink(missing_ok=True)
            raise ValueError(f"MD5 mismatch for {filename}: expected {expected_md5}, got {actual_md5}")
        part.replace(dest)
    except Exception:
        part.unlink(missing_ok=True)
        raise
    return dest


def verify_zip_sha256sums(
    zip_path: Path,
    members: tuple[str, ...] = ("slovko.xml", "concepts.jsonl"),
) -> dict[str, str]:
    """Verify SHA-256 digests of archive members against internal ``SHA256SUMS``."""
    expected: dict[str, str] = {}
    with zipfile.ZipFile(zip_path) as zf:
        sums_text = zf.read("SHA256SUMS").decode("utf-8")
        for line in sums_text.splitlines():
            line = line.strip()
            if not line:
                continue
            digest, _, name = line.partition("  ")
            if not name:
                digest, _, name = line.partition(" ")
            expected[name.strip()] = digest.strip().lower()

        verified: dict[str, str] = {}
        for member in members:
            if member not in expected:
                raise ValueError(f"{member} missing from SHA256SUMS in {zip_path}")
            h = hashlib.sha256()
            with zf.open(member) as fh:
                for chunk in iter(lambda: fh.read(1024 * 1024), b""):
                    h.update(chunk)
            actual = h.hexdigest()
            if actual != expected[member]:
                raise ValueError(f"SHA-256 mismatch for {member}: expected {expected[member]}, got {actual}")
            verified[member] = actual
    return verified


def parse_slovko_zip(zip_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Parse ``slovko.xml`` (WN-LMF 1.3) and ``concepts.jsonl`` from the Slovko ZIP.

    Returns ``(senses, metadata)``.
    """
    with zipfile.ZipFile(zip_path) as zf:
        release_meta = json.loads(zf.read("release.json").decode("utf-8")) if "release.json" in zf.namelist() else {}

        # Extract stressed headwords per (synset_id, normalized_lemma, source) from concepts.jsonl
        dict_stress_map: dict[tuple[str, str], dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
        concepts_count = 0
        if "concepts.jsonl" in zf.namelist():
            with zf.open("concepts.jsonl") as fh:
                for raw_line in fh:
                    if not raw_line.strip():
                        continue
                    concepts_count += 1
                    row = json.loads(raw_line)
                    sid = str(row.get("id") or "")
                    for de in row.get("dictionary_entries") or []:
                        src = str(de.get("source") or "")
                        if src not in ("ulif", "sum"):
                            continue
                        hw = str(de.get("headword") or "").strip()
                        de_lemma = str(de.get("lemma") or "").strip()
                        if not hw or ("\u0301" not in unicodedata.normalize("NFD", hw) and "\u0300" not in unicodedata.normalize("NFD", hw)):
                            continue
                        norm_lem = normalize_lemma(de_lemma or hw)
                        bucket = dict_stress_map[(sid, norm_lem)][src]
                        if hw not in bucket:
                            bucket.append(hw)

        with zf.open("slovko.xml") as fh:
            root = ET.parse(fh).getroot()

    lexicon = root.find("Lexicon")
    if lexicon is None:
        raise ValueError(f"Missing <Lexicon> element in {zip_path}:slovko.xml")

    synset_defs: dict[str, str] = {}
    synset_pos: dict[str, str] = {}
    synset_members: dict[str, list[str]] = {}
    lemma_less_synsets = 0
    for syn in lexicon.findall("Synset"):
        sid = syn.attrib["id"]
        synset_pos[sid] = syn.attrib.get("partOfSpeech", "")
        def_el = syn.find("Definition")
        synset_defs[sid] = (def_el.text or "").strip() if def_el is not None else ""
        members = syn.attrib.get("members", "").split()
        synset_members[sid] = members
        if not members:
            lemma_less_synsets += 1

    # Map sense_id -> lemma for relation target resolution
    sense_to_lemma: dict[str, str] = {}
    entries = lexicon.findall("LexicalEntry")
    for entry in entries:
        lem_el = entry.find("Lemma")
        if lem_el is None:
            continue
        wf = lem_el.attrib.get("writtenForm", "").strip()
        for sense in entry.findall("Sense"):
            sense_to_lemma[sense.attrib["id"]] = wf

    senses: list[dict[str, Any]] = []
    for entry in entries:
        entry_id = entry.attrib["id"]
        lem_el = entry.find("Lemma")
        if lem_el is None:
            continue
        lemma = lem_el.attrib.get("writtenForm", "").strip()
        pos = lem_el.attrib.get("partOfSpeech", "").strip()
        norm_lem = normalize_lemma(lemma)
        for sense in entry.findall("Sense"):
            sense_id = sense.attrib["id"]
            synset_id = sense.attrib.get("synset", "")
            sense_desc = (sense.attrib.get(DC_DESCRIPTION) or "").strip()
            definition = sense_desc or synset_defs.get(synset_id, "")
            sense_source = (sense.attrib.get(DC_SOURCE) or "").strip()
            examples: list[dict[str, str]] = []
            for ex in sense.findall("Example"):
                ex_text = (ex.text or "").strip()
                if ex_text:
                    examples.append({
                        "text": ex_text,
                        "type": (ex.attrib.get(DC_TYPE) or "").strip(),
                        "creator": (ex.attrib.get(DC_CREATOR) or "").strip(),
                        "source": (ex.attrib.get(DC_SOURCE) or "").strip(),
                    })
            relations: list[dict[str, str]] = []
            for rel in sense.findall("SenseRelation"):
                target_id = rel.attrib.get("target", "")
                relations.append({
                    "rel_type": rel.attrib.get("relType", ""),
                    "dc_type": rel.attrib.get(DC_TYPE, ""),
                    "target_id": target_id,
                    "target_lemma": sense_to_lemma.get(target_id, ""),
                })
            # Also collect sibling lemmas in the same synset (true synonyms)
            syn_siblings = [
                sense_to_lemma[mid]
                for mid in synset_members.get(synset_id, [])
                if mid != sense_id and mid in sense_to_lemma and normalize_lemma(sense_to_lemma[mid]) != norm_lem
            ]
            stress_info = dict(dict_stress_map.get((synset_id, norm_lem), {}))
            senses.append({
                "entry_id": entry_id,
                "sense_id": sense_id,
                "synset_id": synset_id,
                "lemma": lemma,
                "lemma_norm": norm_lem,
                "pos": pos,
                "definition": definition,
                "sense_source": sense_source,
                "examples": examples,
                "relations": relations,
                "synset_synonyms": syn_siblings,
                "dict_stress": stress_info,
                "is_multiword": " " in lemma,
            })

    metadata: dict[str, Any] = {
        "lexicon_id": lexicon.attrib.get("id"),
        "lexicon_version": lexicon.attrib.get("version"),
        "lexicon_license": lexicon.attrib.get("license"),
        "entries_count": len(entries),
        "synsets_count": len(synset_defs),
        "lemma_less_synsets_count": lemma_less_synsets,
        "senses_count": len(senses),
        "concepts_jsonl_count": concepts_count,
        "release_exported_at": release_meta.get("exported_at"),
        "release_data_license": release_meta.get("data_license"),
        "expert_gold": release_meta.get("expert_gold"),
    }
    return senses, metadata


def evaluate_vesum_check(
    lemma: str,
    slovko_pos: str,
    vesum_matches: list[dict[str, Any]],
    *,
    token_matches: dict[str, list[dict[str, Any]]] | None = None,
) -> tuple[list[str], dict[str, Any]]:
    """Evaluate VESUM existence and POS agreement for a single Slovko lemma."""
    expected_pos = POS_MAP.get(slovko_pos)
    is_multiword = " " in lemma
    flags: list[str] = []
    evidence: dict[str, Any] = {
        "is_multiword": is_multiword,
        "expected_vesum_pos": expected_pos,
        "vesum_found": bool(vesum_matches),
        "vesum_pos_set": sorted({str(m.get("pos") or "") for m in vesum_matches if m.get("pos")}),
    }

    if is_multiword:
        if not vesum_matches and token_matches is not None:
            missing_tokens = [tok for tok, hits in token_matches.items() if not hits]
            if missing_tokens:
                flags.append("vesum_multiword_missing_token")
                evidence["missing_tokens"] = missing_tokens
        return flags, evidence

    if not vesum_matches:
        flags.append("vesum_missing")
        return flags, evidence

    if expected_pos and expected_pos not in evidence["vesum_pos_set"]:
        flags.append("vesum_pos_mismatch")
    return flags, evidence


def evaluate_stress_check(
    slovko_pos: str,
    dict_stress: dict[str, list[str]],
    ulif_rows: list[dict[str, Any]],
) -> tuple[list[str], dict[str, Any]]:
    """Compare Slovko-supplied stressed headwords against local ULIF stressed forms."""
    if not dict_stress:
        return [], {"checked": False, "reason": "no_stress_in_release"}

    # Prefer lemma rows matching the Slovko POS; widen to all lemma rows, then all rows.
    lemma_rows = [r for r in ulif_rows if r.get("is_lemma")]
    if lemma_rows:
        pos_tokens = _DEFAULT_POS_CHECK_TAGS.get(slovko_pos, set())
        pos_matched = [
            r for r in lemma_rows
            if pos_tokens and (set(json.loads(r["grammatical_tags"])) & pos_tokens)
        ]
        candidate_rows = pos_matched or lemma_rows
    else:
        candidate_rows = ulif_rows

    ulif_indices_set: set[tuple[int, ...]] = set()
    ulif_forms_sample: list[str] = []
    for row in candidate_rows:
        raw_idx = row.get("stress_vowel_indices")
        if raw_idx:
            idxs = tuple(sorted(json.loads(raw_idx)))
            if idxs:
                ulif_indices_set.add(idxs)
                form_unstressed = str(row.get("form_unstressed") or "")
                # Non-hyphenated ULIF dual-stress rows encode both permitted
                # single-stress variants in one row (matching ulif_stress.py).
                if row.get("dual_stress_flag") and len(idxs) > 1 and "-" not in form_unstressed:
                    for single_idx in idxs:
                        ulif_indices_set.add((single_idx,))
                form_s = str(row.get("form_stressed") or "")
                if form_s and form_s not in ulif_forms_sample:
                    ulif_forms_sample.append(form_s)

    flags: list[str] = []
    comparisons: list[dict[str, Any]] = []
    for src in ("ulif", "sum"):
        for hw in dict_stress.get(src, []):
            clean_hw = strip_homonym_suffix(hw)
            unstressed, idx_list = stress_vowel_indices(clean_hw)
            if not idx_list or count_vowels(unstressed) <= 1:
                continue
            hw_tuple = tuple(idx_list)
            if not ulif_indices_set:
                status = "ulif_not_found"
                if "stress_ulif_not_found" not in flags:
                    flags.append("stress_ulif_not_found")
            elif hw_tuple in ulif_indices_set:
                status = "match"
            else:
                status = "mismatch"
                if "stress_mismatch_vs_ulif" not in flags:
                    flags.append("stress_mismatch_vs_ulif")
            comparisons.append({
                "headword_source": src,
                "headword": hw,
                "slovko_stress_indices": idx_list,
                "ulif_stress_indices": [list(t) for t in sorted(ulif_indices_set)],
                "ulif_forms_sample": ulif_forms_sample[:4],
                "status": status,
            })

    if not comparisons:
        return [], {"checked": False, "reason": "monosyllabic_or_unmarked"}
    return flags, {"checked": True, "comparisons": comparisons}


def load_vesum_batch(words: set[str], vesum_db_path: Path) -> dict[str, list[dict[str, Any]]]:
    """Batch-verify words via ``scripts.verification.vesum.verify_words`` in chunks."""
    from scripts.verification.vesum import verify_words

    result: dict[str, list[dict[str, Any]]] = {}
    ordered = sorted(w for w in words if w)
    chunk_size = 500
    for i in range(0, len(ordered), chunk_size):
        chunk = ordered[i : i + chunk_size]
        result.update(verify_words(chunk, db_path=vesum_db_path))
    return result


def load_ulif_stress_batch(forms: set[str], sources_conn: SQLiteConnection) -> dict[str, list[dict[str, Any]]]:
    """Batch-fetch stressed rows from ``ulif_forms`` for the requested unstressed forms."""
    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    ordered = sorted(f for f in forms if f)
    chunk_size = 500
    for i in range(0, len(ordered), chunk_size):
        chunk = ordered[i : i + chunk_size]
        placeholders = ",".join("?" for _ in chunk)
        rows = sources_conn.execute(
            f"""
            SELECT form_unstressed, form_stressed, stress_vowel_indices,
                   grammatical_tags, is_lemma, dual_stress_flag
            FROM ulif_forms
            WHERE form_unstressed IN ({placeholders})
            """,
            chunk,
        ).fetchall()
        for row in rows:
            result[str(row["form_unstressed"])].append(dict(row))
    return result


def load_sum11_by_words(words: set[str], sources_conn: SQLiteConnection) -> dict[str, list[dict[str, Any]]]:
    """Batch-fetch СУМ-11 entries strictly for provenance/contamination detection."""
    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    ordered = sorted(w for w in words if w)
    chunk_size = 500
    for i in range(0, len(ordered), chunk_size):
        chunk = ordered[i : i + chunk_size]
        placeholders = ",".join("?" for _ in chunk)
        rows = sources_conn.execute(
            f"""
            SELECT word, definition, text, sovietization_risk, sovietization_keywords
            FROM sum11
            WHERE word COLLATE NOCASE IN ({placeholders})
            """,
            chunk,
        ).fetchall()
        for row in rows:
            key = normalize_lemma(str(row["word"]))
            result[key].append(dict(row))
    return result


def load_style_guide_matches(lemmas: set[str], sources_db_path: Path) -> dict[str, list[dict[str, Any]]]:
    """Query ``scripts.wiki.sources_db.search_style_guide`` for exact/headword matches."""
    from scripts.wiki.sources_db import search_style_guide

    conn = open_sources_ro(sources_db_path)
    try:
        rows = conn.execute(
            "SELECT word, section, russianism_pattern FROM style_guide"
        ).fetchall()
    finally:
        conn.close()

    # Build normalized headword/pattern token lookup to avoid noisy substring hits inside unrelated prose.
    headword_candidates: dict[str, list[str]] = defaultdict(list)
    for row in rows:
        hw = str(row["word"] or "").strip()
        if not hw:
            continue
        norm_hw = normalize_lemma(hw)
        if norm_hw:
            headword_candidates[norm_hw].append(hw)
        # Also index individual single-word items from titles like "Співпадати й збігатися"
        for part in re.split(r"[,;/()—–]+", hw):
            norm_part = normalize_lemma(part)
            if norm_part and len(norm_part) >= 4 and " " not in norm_part:
                headword_candidates[norm_part].append(hw)
        pat = str(row["russianism_pattern"] or "").strip()
        if pat:
            norm_pat = normalize_lemma(pat)
            if norm_pat and len(norm_pat) >= 4:
                headword_candidates[norm_pat].append(hw)

    matches: dict[str, list[dict[str, Any]]] = {}
    for lemma in sorted(lemmas):
        if lemma in headword_candidates:
            hits = search_style_guide(lemma, limit=5, db_path=sources_db_path)
            if hits:
                matches[lemma] = [
                    {
                        "word": h.get("word"),
                        "section": h.get("section"),
                        "page": h.get("page"),
                        "source": h.get("source"),
                        "russianism_pattern": h.get("russianism_pattern"),
                    }
                    for h in hits
                ]
    return matches


def sample_ac01_lemmas(
    sources_conn: SQLiteConnection,
    *,
    per_level_per_pos: int = 10,
    seed: int = 20261221,
) -> list[dict[str, Any]]:
    """Select a deterministic stratified sample across A1–C1 and n/v/a/r from ``puls_cefr``."""
    rng = random.Random(seed)
    rows = sources_conn.execute(
        "SELECT word, level, pos FROM puls_cefr ORDER BY level, pos, word"
    ).fetchall()

    buckets: dict[tuple[str, str], list[str]] = defaultdict(list)
    seen_in_bucket: set[tuple[str, str, str]] = set()
    for row in rows:
        level = str(row["level"] or "").strip()
        slovko_pos = PULS_POS_MAP.get(str(row["pos"] or "").strip())
        if level not in CEFR_LEVELS or not slovko_pos:
            continue
        lemma = normalize_lemma(str(row["word"] or ""))
        if not lemma:
            continue
        key = (level, slovko_pos, lemma)
        if key not in seen_in_bucket:
            seen_in_bucket.add(key)
            buckets[(level, slovko_pos)].append(lemma)

    chosen: list[dict[str, Any]] = []
    used_lemmas: set[str] = set()
    for level in CEFR_LEVELS:
        for pos in ("n", "v", "a", "r"):
            pool = list(buckets.get((level, pos), []))
            rng.shuffle(pool)
            picked = 0
            for lemma in pool:
                if lemma in used_lemmas:
                    continue
                used_lemmas.add(lemma)
                chosen.append({"lemma": lemma, "level": level, "pos": pos})
                picked += 1
                if picked >= per_level_per_pos:
                    break
    return chosen


def lookup_ukrajinet_exact(lemma: str, sources_conn: SQLiteConnection) -> list[dict[str, Any]]:
    """Return ``ukrajinet`` synsets containing the exact normalized ``lemma``.

    Scans every substring candidate with no row cap so short lemmas cannot be
    truncated behind more than 100 unrelated substring matches.
    """
    candidates = sources_conn.execute(
        "SELECT synset_id, words, text, source FROM ukrajinet WHERE words LIKE ? COLLATE NOCASE",
        (f"%{lemma}%",),
    ).fetchall()
    hits: list[dict[str, Any]] = []
    for row in candidates:
        try:
            words = json.loads(row["words"])
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(words, list):
            continue
        clean_words = [str(w).strip() for w in words if str(w).strip()]
        norm_words = {normalize_lemma(w) for w in clean_words}
        if lemma in norm_words:
            hits.append({
                "synset_id": row["synset_id"],
                "words": clean_words,
                "source": row["source"],
            })
    return hits


def run_ac01_comparison(
    senses: list[dict[str, Any]],
    sources_conn: SQLiteConnection,
    vesum_db_path: Path,
    *,
    per_level_per_pos: int = 10,
    seed: int = 20261221,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Compare Slovko vs ``ukrajinet`` on a 200-lemma stratified CEFR sample (AC-01).

    ``ukrajinet`` has no POS column in ``sources.db``, so the headline comparison
    matches both Slovko and ``ukrajinet`` by lemma only; POS-matched Slovko
    coverage is reported separately as ``slovko_pos_matched``.
    """
    from scripts.verification.check_ru_morph import check_russian_patterns_batch

    sample = sample_ac01_lemmas(sources_conn, per_level_per_pos=per_level_per_pos, seed=seed)

    # Index Slovko senses both lemma-only (matching ukrajinet) and by (lemma_norm, pos).
    slovko_by_lemma: dict[str, list[dict[str, Any]]] = defaultdict(list)
    slovko_index: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for sense in senses:
        slovko_by_lemma[sense["lemma_norm"]].append(sense)
        slovko_index[(sense["lemma_norm"], sense["pos"])].append(sense)

    raw_rows: list[dict[str, Any]] = []
    all_syn_words: set[str] = set()
    for item in sample:
        lemma = item["lemma"]
        pos = item["pos"]
        level = item["level"]
        sl_senses = slovko_by_lemma.get(lemma, [])
        sl_pos_senses = slovko_index.get((lemma, pos), [])
        sl_syns: list[str] = []
        sl_defs = 0
        sl_examples = 0
        for s in sl_senses:
            if s["definition"]:
                sl_defs += 1
            sl_examples += len(s["examples"])
            for sib in s["synset_synonyms"]:
                ns = normalize_lemma(sib)
                if ns and ns != lemma and ns not in sl_syns:
                    sl_syns.append(ns)
            for rel in s["relations"]:
                if rel["dc_type"] == "near_synonym" or rel["rel_type"] in ("similar",):
                    nt = normalize_lemma(rel["target_lemma"])
                    if nt and nt != lemma and nt not in sl_syns:
                        sl_syns.append(nt)

        uk_synsets = lookup_ukrajinet_exact(lemma, sources_conn)
        uk_syns: list[str] = []
        for syn in uk_synsets:
            for w in syn["words"]:
                nw = normalize_lemma(w)
                if nw and nw != lemma and nw not in uk_syns:
                    uk_syns.append(nw)

        # Also check ULIF DictUA synonym section count for reference
        ulif_row = sources_conn.execute(
            """
            SELECT count(*) AS cnt FROM ulif_dictua_sections s
            JOIN ulif_dictua_entries e ON e.id = s.entry_id
            WHERE e.normalized_query = ? AND s.kind = 'synonyms'
            """,
            (lemma,),
        ).fetchone()
        ulif_syn_cnt = int(ulif_row["cnt"]) if ulif_row is not None else 0

        all_syn_words.add(lemma)
        for w in sl_syns + uk_syns:
            if " " not in w:
                all_syn_words.add(w)

        raw_rows.append({
            "lemma": lemma,
            "level": level,
            "pos": pos,
            "in_slovko": bool(sl_senses),
            "in_slovko_pos_matched": bool(sl_pos_senses),
            "slovko_senses": len(sl_senses),
            "slovko_pos_senses": len(sl_pos_senses),
            "slovko_with_def": sl_defs,
            "slovko_examples": sl_examples,
            "slovko_synonyms": sl_syns[:15],
            "slovko_synonym_count": len(sl_syns),
            "in_ukrajinet": bool(uk_synsets),
            "ukrajinet_synsets": len(uk_synsets),
            "ukrajinet_synonyms": uk_syns[:15],
            "ukrajinet_synonym_count": len(uk_syns),
            "ulif_has_synonyms": ulif_syn_cnt > 0,
            "_all_sl_syns": sl_syns,
            "_all_uk_syns": uk_syns,
        })

    # Verify all single-word synonym candidates in VESUM + check_russian_shadow
    vesum_map = load_vesum_batch(all_syn_words, vesum_db_path)
    vesum_ok = {w for w, hits in vesum_map.items() if hits}
    shadow_map = check_russian_patterns_batch(sorted(all_syn_words), verified_words=vesum_ok)

    sl_syn_total = sl_syn_vesum_ok = sl_syn_shadow = 0
    uk_syn_total = uk_syn_vesum_ok = uk_syn_shadow = 0
    final_rows: list[dict[str, Any]] = []
    by_level: dict[str, dict[str, int]] = {
        lv: {"total": 0, "slovko": 0, "slovko_pos": 0, "ukrajinet": 0, "both": 0}
        for lv in CEFR_LEVELS
    }
    by_pos: dict[str, dict[str, int]] = {
        p: {"total": 0, "slovko": 0, "slovko_pos": 0, "ukrajinet": 0, "both": 0}
        for p in ("n", "v", "a", "r")
    }

    for r in raw_rows:
        sl_all = [w for w in r.pop("_all_sl_syns") if " " not in w]
        uk_all = [w for w in r.pop("_all_uk_syns") if " " not in w]
        sl_miss = [w for w in sl_all if w not in vesum_ok]
        uk_miss = [w for w in uk_all if w not in vesum_ok]
        sl_sh = [w for w in sl_all if shadow_map.get(w, {}).get("matches_russian")]
        uk_sh = [w for w in uk_all if shadow_map.get(w, {}).get("matches_russian")]

        sl_syn_total += len(sl_all)
        sl_syn_vesum_ok += len(sl_all) - len(sl_miss)
        sl_syn_shadow += len(sl_sh)
        uk_syn_total += len(uk_all)
        uk_syn_vesum_ok += len(uk_all) - len(uk_miss)
        uk_syn_shadow += len(uk_sh)

        r["slovko_syn_vesum_missing"] = sl_miss[:10]
        r["slovko_syn_shadow_suspicions"] = sl_sh[:10]
        r["ukrajinet_syn_vesum_missing"] = uk_miss[:10]
        r["ukrajinet_syn_shadow_suspicions"] = uk_sh[:10]
        r["lemma_in_vesum"] = r["lemma"] in vesum_ok
        r["verdict_class"] = "automated_comparison"
        final_rows.append(r)

        lv = by_level[r["level"]]
        lv["total"] += 1
        lv["slovko"] += int(r["in_slovko"])
        lv["slovko_pos"] += int(r["in_slovko_pos_matched"])
        lv["ukrajinet"] += int(r["in_ukrajinet"])
        lv["both"] += int(r["in_slovko"] and r["in_ukrajinet"])
        bp = by_pos[r["pos"]]
        bp["total"] += 1
        bp["slovko"] += int(r["in_slovko"])
        bp["slovko_pos"] += int(r["in_slovko_pos_matched"])
        bp["ukrajinet"] += int(r["in_ukrajinet"])
        bp["both"] += int(r["in_slovko"] and r["in_ukrajinet"])

    summary = {
        "sample_size": len(final_rows),
        "seed": seed,
        "matching_rule": "lemma_only_for_headline_parity",
        "slovko_covered": sum(1 for r in final_rows if r["in_slovko"]),
        "slovko_pos_matched": sum(1 for r in final_rows if r["in_slovko_pos_matched"]),
        "ukrajinet_covered": sum(1 for r in final_rows if r["in_ukrajinet"]),
        "both_covered": sum(1 for r in final_rows if r["in_slovko"] and r["in_ukrajinet"]),
        "slovko_only": sum(1 for r in final_rows if r["in_slovko"] and not r["in_ukrajinet"]),
        "ukrajinet_only": sum(1 for r in final_rows if r["in_ukrajinet"] and not r["in_slovko"]),
        "neither": sum(1 for r in final_rows if not r["in_slovko"] and not r["in_ukrajinet"]),
        "ulif_synonyms_covered": sum(1 for r in final_rows if r["ulif_has_synonyms"]),
        "slovko_syn_single_words": sl_syn_total,
        "slovko_syn_vesum_ok": sl_syn_vesum_ok,
        "slovko_syn_shadow_suspicions": sl_syn_shadow,
        "ukrajinet_syn_single_words": uk_syn_total,
        "ukrajinet_syn_vesum_ok": uk_syn_vesum_ok,
        "ukrajinet_syn_shadow_suspicions": uk_syn_shadow,
        "by_level": by_level,
        "by_pos": by_pos,
    }
    return final_rows, summary


def validate_senses(
    senses: list[dict[str, Any]],
    *,
    sources_db_path: Path,
    vesum_db_path: Path,
    include_clean: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run all automated suspicion checks across every parsed Slovko sense."""
    from scripts.curriculum.resolver.tokenize import tokenize
    from scripts.verification.antonenko_patterns import find_book_calques
    from scripts.verification.check_ru_morph import check_russian_patterns_batch

    # 1. Gather unique lemmas, tokens (multi-word + Antonenko phrase tokens), and stress lookup keys
    single_lemmas: set[str] = set()
    all_lemmas_for_vesum: set[str] = set()
    multiword_tokens: set[str] = set()
    text_tokens_all: set[str] = set()
    sum11_lookup_words: set[str] = set()

    sense_def_tokens: list[list[Any]] = []
    sense_ex_tokens: list[list[tuple[dict[str, str], list[Any]]]] = []

    for s in senses:
        ln = s["lemma_norm"]
        all_lemmas_for_vesum.add(ln)
        if s["is_multiword"]:
            for tok in ln.split():
                multiword_tokens.add(tok)
        else:
            single_lemmas.add(ln)
        if s["definition"] or s["examples"]:
            sum11_lookup_words.add(ln)

        dtoks = tokenize(s["definition"]) if s["definition"] else []
        sense_def_tokens.append(dtoks)
        for t in dtoks:
            if t.kind == "cyrillic":
                text_tokens_all.add(t.lookup.lower())
                text_tokens_all.add(t.lookup)

        et_list: list[tuple[dict[str, str], list[Any]]] = []
        for ex in s["examples"]:
            etoks = tokenize(ex["text"])
            et_list.append((ex, etoks))
            for t in etoks:
                if t.kind == "cyrillic":
                    text_tokens_all.add(t.lookup.lower())
                    text_tokens_all.add(t.lookup)
        sense_ex_tokens.append(et_list)

    # 2. Batched VESUM lookup
    vesum_lookup_set = all_lemmas_for_vesum | multiword_tokens | text_tokens_all
    vesum_map = load_vesum_batch(vesum_lookup_set, vesum_db_path)
    vesum_found_single = {w for w in single_lemmas if vesum_map.get(w)}

    # 3. Batched Russian-shadow heuristic (reuses batched VESUM hits)
    shadow_map = check_russian_patterns_batch(sorted(single_lemmas), verified_words=vesum_found_single)

    # 4. Антоненко-Давидович style_guide lookup (lemmas)
    style_guide_map = load_style_guide_matches(all_lemmas_for_vesum, sources_db_path)

    # 5. Open read-only sources store connection for ULIF stress + СУМ-11 overlap
    sources_conn = open_sources_ro(sources_db_path)
    try:
        stress_keys = {
            s["lemma_norm"]
            for s in senses
            if s["dict_stress"] and not s["is_multiword"]
        }
        ulif_stress_map = load_ulif_stress_batch(stress_keys, sources_conn)
        sum11_map = load_sum11_by_words(sum11_lookup_words, sources_conn)
    finally:
        sources_conn.close()

    # 6. Evaluate every sense
    flag_counts: Counter[str] = Counter()
    flag_counts_by_pos: dict[str, Counter[str]] = defaultdict(Counter)
    pos_counts: Counter[str] = Counter()
    findings: list[dict[str, Any]] = []
    flagged_senses = 0
    stress_checked_senses = 0
    sum11_matched_senses = 0

    for idx, s in enumerate(senses):
        pos = s["pos"]
        ln = s["lemma_norm"]
        pos_counts[pos] += 1
        flags: list[str] = []
        evidence: dict[str, Any] = {}

        # A. VESUM check
        tok_map = None
        if s["is_multiword"]:
            tok_map = {t: vesum_map.get(t, []) for t in ln.split()}
        v_flags, v_ev = evaluate_vesum_check(s["lemma"], pos, vesum_map.get(ln, []), token_matches=tok_map)
        flags.extend(v_flags)
        if v_flags:
            evidence["vesum"] = v_ev

        # B. ULIF stress check (single-word lemmas with release-supplied stress)
        if s["dict_stress"] and not s["is_multiword"]:
            st_flags, st_ev = evaluate_stress_check(pos, s["dict_stress"], ulif_stress_map.get(ln, []))
            if st_ev.get("checked"):
                stress_checked_senses += 1
            flags.extend(st_flags)
            if st_flags:
                evidence["stress"] = st_ev

        # C. check_russian_shadow
        if not s["is_multiword"]:
            sh = shadow_map.get(ln, {})
            if sh.get("matches_russian"):
                flags.append("russian_shadow_suspicion")
                evidence["russian_shadow"] = sh

        # D. Антоненко-Давидович style_guide + source-bound phrase patterns
        if ln in style_guide_map:
            flags.append("style_guide_suspicion")
            evidence["style_guide"] = style_guide_map[ln]

        calques: list[dict[str, Any]] = []
        if s["definition"]:
            for hit in find_book_calques(s["definition"], sense_def_tokens[idx], vesum_map):
                detail = hit.get("detail") or {}
                ev_info = detail.get("evidence") or {}
                calques.append({
                    "location": "definition",
                    "form": hit.get("form"),
                    "pattern_id": detail.get("pattern_id"),
                    "status": detail.get("status"),
                    "ukrainian_alternative": detail.get("ukrainian_alternative"),
                    "chunk_id": ev_info.get("chunk_id"),
                })
        for ex, etoks in sense_ex_tokens[idx]:
            for hit in find_book_calques(ex["text"], etoks, vesum_map):
                detail = hit.get("detail") or {}
                ev_info = detail.get("evidence") or {}
                calques.append({
                    "location": "example",
                    "form": hit.get("form"),
                    "pattern_id": detail.get("pattern_id"),
                    "status": detail.get("status"),
                    "ukrainian_alternative": detail.get("ukrainian_alternative"),
                    "chunk_id": ev_info.get("chunk_id"),
                })
        if calques:
            flags.append("antonenko_phrase_suspicion")
            evidence["antonenko_phrases"] = calques[:5]

        # E. СУМ-11 citations & text overlap
        sum11_entries = sum11_map.get(ln, [])
        if "sum11" in s["sense_source"].lower():
            flags.append("sum11_cited_definition")
            evidence["sum11_cited_definition"] = s["sense_source"]
        cited_ex_srcs = [ex["source"] for ex in s["examples"] if "sum11" in ex["source"].lower()]
        if cited_ex_srcs:
            flags.append("sum11_cited_example")
            evidence["sum11_cited_example"] = cited_ex_srcs[:3]

        best_def_match: dict[str, Any] | None = None
        best_ex_match: dict[str, Any] | None = None
        soviet_hits: list[dict[str, Any]] = []
        if sum11_entries:
            def_lower = s["definition"].lower()
            if s["definition"]:
                for entry in sum11_entries:
                    s_def = str(entry.get("definition") or "")
                    ov = compute_sum11_overlap(s["definition"], s_def, kind="definition")
                    if ov["matched"]:
                        risk = int(entry.get("sovietization_risk") or 0)
                        if best_def_match is None or ov["jaccard"] > best_def_match["jaccard"]:
                            best_def_match = {
                                **ov,
                                "sum11_word": entry.get("word"),
                                "sum11_snippet": s_def[:180],
                                "sum11_article_sovietization_risk": risk,
                            }
                        if risk > 0:
                            raw_kws = [k.strip() for k in str(entry.get("sovietization_keywords") or "").split(",") if k.strip()]
                            matched_kws = [k for k in raw_kws if k.lower() in def_lower]
                            if matched_kws:
                                soviet_hits.append({
                                    "location": "definition",
                                    "sum11_word": entry.get("word"),
                                    "matched_keywords": matched_kws,
                                })
            for ex in s["examples"]:
                ex_lower = ex["text"].lower()
                for entry in sum11_entries:
                    s_txt = str(entry.get("text") or "")
                    ov = compute_sum11_overlap(ex["text"], s_txt, kind="example")
                    if ov["matched"]:
                        risk = int(entry.get("sovietization_risk") or 0)
                        if best_ex_match is None or ov["longest_ngram"] > best_ex_match["longest_ngram"]:
                            best_ex_match = {
                                **ov,
                                "sum11_word": entry.get("word"),
                                "example_source": ex["source"],
                                "sum11_article_sovietization_risk": risk,
                            }
                        if risk > 0:
                            raw_kws = [k.strip() for k in str(entry.get("sovietization_keywords") or "").split(",") if k.strip()]
                            matched_kws = [k for k in raw_kws if k.lower() in ex_lower]
                            if matched_kws:
                                soviet_hits.append({
                                    "location": "example",
                                    "sum11_word": entry.get("word"),
                                    "matched_keywords": matched_kws,
                                })

        if best_def_match:
            flags.append("sum11_definition_text_match")
            evidence["sum11_definition_match"] = best_def_match
        if best_ex_match:
            flags.append("sum11_example_text_match")
            evidence["sum11_example_match"] = best_ex_match
        if soviet_hits:
            flags.append("sum11_sovietization_risk_suspicion")
            evidence["sum11_sovietization"] = soviet_hits[:3]
        if any(f.startswith("sum11_") for f in flags):
            sum11_matched_senses += 1

        if flags:
            flagged_senses += 1
            for f in flags:
                flag_counts[f] += 1
                flag_counts_by_pos[pos][f] += 1

        if flags or include_clean:
            findings.append({
                "sense_id": s["sense_id"],
                "synset_id": s["synset_id"],
                "lemma": s["lemma"],
                "pos": pos,
                "is_multiword": s["is_multiword"],
                "definition": s["definition"][:240],
                "sense_source": s["sense_source"],
                "verdict_class": "suspicion" if flags else "no_automated_flag",
                "flags": flags,
                "evidence": evidence,
            })

    summary = {
        "total_senses_checked": len(senses),
        "single_word_senses": sum(1 for s in senses if not s["is_multiword"]),
        "multiword_senses": sum(1 for s in senses if s["is_multiword"]),
        "flagged_senses": flagged_senses,
        "clean_senses": len(senses) - flagged_senses,
        "stress_checked_senses": stress_checked_senses,
        "sum11_any_flag_senses": sum11_matched_senses,
        "pos_counts": dict(pos_counts),
        "flag_counts": dict(flag_counts.most_common()),
        "flag_counts_by_pos": {p: dict(c.most_common()) for p, c in sorted(flag_counts_by_pos.items())},
    }
    return findings, summary


def select_example_rows(findings: list[dict[str, Any]], limit: int = 30) -> list[dict[str, Any]]:
    """Select up to ``limit`` diverse example rows spanning all populated flag classes."""
    selected: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    by_flag: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in findings:
        for flag in row["flags"]:
            by_flag[flag].append(row)

    # Round-robin across flag classes sorted by rarity first so rare classes appear.
    ordered_flags = sorted(by_flag.keys(), key=lambda f: (len(by_flag[f]), f))
    idx_map = {f: 0 for f in ordered_flags}
    while len(selected) < limit:
        added_any = False
        for flag in ordered_flags:
            if len(selected) >= limit:
                break
            rows = by_flag[flag]
            while idx_map[flag] < len(rows):
                cand = rows[idx_map[flag]]
                idx_map[flag] += 1
                if cand["sense_id"] not in seen_ids:
                    seen_ids.add(cand["sense_id"])
                    selected.append(cand)
                    added_any = True
                    break
        if not added_any:
            break
    return selected


def _md_escape(text: str, max_len: int = 90) -> str:
    clean = " ".join(str(text).replace("|", "\\|").splitlines())
    if len(clean) > max_len:
        clean = clean[: max_len - 1] + "…"
    return clean


def _format_evidence_brief(row: dict[str, Any]) -> str:
    ev = row.get("evidence") or {}
    parts: list[str] = []
    if "vesum" in ev:
        v = ev["vesum"]
        if v.get("missing_tokens"):
            parts.append(f"missing tokens: {', '.join(v['missing_tokens'])}")
        elif v.get("vesum_pos_set"):
            parts.append(f"VESUM POS: {','.join(v['vesum_pos_set'])}")
        else:
            parts.append("not in VESUM")
    if "stress" in ev:
        comps = ev["stress"].get("comparisons") or []
        flagged_comps = [c for c in comps if c.get("status") in ("mismatch", "ulif_not_found")]
        if flagged_comps:
            c = flagged_comps[0]
            parts.append(f"{c['headword_source']}:{c['headword']} vs ULIF:{','.join(c['ulif_forms_sample'][:2]) or 'none'}")
    if "russian_shadow" in ev:
        rs = ev["russian_shadow"]
        parts.append(f"ru={rs.get('russian_lemma')} conf={rs.get('confidence'):.2f}")
    if "style_guide" in ev:
        sg = ev["style_guide"][0]
        parts.append(f"АД: {sg.get('word')}")
    if "antonenko_phrases" in ev:
        ap = ev["antonenko_phrases"][0]
        rec = ap.get("ukrainian_alternative") or ""
        parts.append(f"АД-phrase ({ap.get('location')}): {ap.get('form')}" + (f" → {rec}" if rec else ""))
    if "sum11_cited_definition" in ev:
        parts.append("dc:source=sum11")
    if "sum11_cited_example" in ev:
        parts.append("example=sum11")
    if "sum11_definition_match" in ev:
        dm = ev["sum11_definition_match"]
        parts.append(f"СУМ-11 def {dm['reason']} (J={dm['jaccard']:.2f}, C={dm['containment']:.2f})")
    if "sum11_example_match" in ev:
        em = ev["sum11_example_match"]
        parts.append(f"СУМ-11 ex {em['reason']}")
    if "sum11_sovietization" in ev:
        sv = ev["sum11_sovietization"][0]
        kws = ",".join(sv.get("matched_keywords") or [])
        parts.append(f"soviet_kw({sv.get('location')})={kws}")
    return _md_escape("; ".join(parts), max_len=110)


def render_markdown_report(
    *,
    release_meta: dict[str, Any],
    sha256_verified: dict[str, str],
    validation_summary: dict[str, Any],
    findings: list[dict[str, Any]],
    ac01_rows: list[dict[str, Any]],
    ac01_summary: dict[str, Any],
    command_line: str,
    generated_at: str,
) -> str:
    """Render the concise validation summary report for ``docs/research/``."""
    lines: list[str] = [
        "# Slovko Ukrainian WordNet (2026-12-15) Validation Report",
        "",
        f"> **Issue:** `learn-ukrainian #14177` (AC-01, AC-04) · **Generated:** `{generated_at}`",
        ">",
        "> **Evidential status:** Every automated flag below is a **suspicion**, not a linguistic",
        "> verdict. Per #14177 AC-04, machine flags must be triaged by a Ukrainian review seat with",
        "> `sources` authorities before anything is reported to the Slovko maintainers.",
        "",
        "## Input provenance & reproducibility",
        "",
        f"- **Dataset:** Slovko Ukrainian WordNet (`{release_meta.get('lexicon_id')}:{release_meta.get('lexicon_version')}`)",
        f"- **Zenodo DOI:** `{ZENODO_DOI}` — `{ARCHIVE_FILENAME}` (MD5 `{release_meta.get('archive_md5', ARCHIVE_MD5)}`, matches pinned: `{release_meta.get('archive_md5_matches_pinned', True)}`)",
        f"- **Internal SHA-256 verified:** `slovko.xml` (`{sha256_verified.get('slovko.xml', 'unverified')[:16]}…`), `concepts.jsonl` (`{sha256_verified.get('concepts.jsonl', 'unverified')[:16]}…`)",
        f"- **License declared in `release.json`:** `{(release_meta.get('release_data_license') or {}).get('identifier', 'unknown')}` (`status={(release_meta.get('release_data_license') or {}).get('status', 'unknown')}`, `scope={(release_meta.get('release_data_license') or {}).get('scope', 'unknown')}`)",
        f"- **Release review status:** `expert_gold={release_meta.get('expert_gold')}` (model-reviewed; expert review pending per upstream release notes)",
        f"- **Denominator:** **{validation_summary['total_senses_checked']:,}** senses ({validation_summary['single_word_senses']:,} single-word, {validation_summary['multiword_senses']:,} multi-word) across **{release_meta.get('entries_count', 0):,}** lexical entries and **{release_meta.get('synsets_count', 0):,}** synsets ({release_meta.get('lemma_less_synsets_count', 0):,} lemma-less synsets excluded from sense checks)",
        "- **СУМ-11 handling:** Excluded as a normative source; queried locally strictly to detect definitions, quotations, and Sovietization-risk entries traceable to СУМ-11.",
        "",
        "```bash",
        command_line,
        "```",
        "",
        "## AC-04: Flag counts per class (suspicions, not verdicts)",
        "",
        f"- **Senses with ≥1 suspicion flag:** {validation_summary['flagged_senses']:,} / {validation_summary['total_senses_checked']:,} ({100.0 * validation_summary['flagged_senses'] / max(1, validation_summary['total_senses_checked']):.1f}%)",
        f"- **Senses with no automated flag:** {validation_summary['clean_senses']:,}",
        f"- **Senses with release-supplied headword stress checked vs local ULIF:** {validation_summary['stress_checked_senses']:,}",
        f"- **Senses with ≥1 СУМ-11 provenance/overlap flag:** {validation_summary['sum11_any_flag_senses']:,}",
        "",
        "| Flag class (suspicion) | Count | % of senses | n | v | a | r | Meaning |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]

    total = max(1, validation_summary["total_senses_checked"])
    by_pos = validation_summary["flag_counts_by_pos"]
    for flag, count in validation_summary["flag_counts"].items():
        pct = 100.0 * count / total
        pn = by_pos.get("n", {}).get(flag, 0)
        pv = by_pos.get("v", {}).get(flag, 0)
        pa = by_pos.get("a", {}).get(flag, 0)
        pr = by_pos.get("r", {}).get(flag, 0)
        lines.append(f"| `{flag}` | {count:,} | {pct:.2f}% | {pn:,} | {pv:,} | {pa:,} | {pr:,} | {FLAG_DESCRIPTIONS.get(flag, '')} |")

    examples = select_example_rows(findings, limit=30)
    lines.extend([
        "",
        f"## Sample flagged rows ({len(examples)} examples across flag classes)",
        "",
        "Every row has `verdict_class: suspicion` and requires review-seat triage before external reporting.",
        "",
        "| # | Sense ID | Lemma | POS | Flags | Evidence summary | Definition (truncated) |",
        "| ---: | --- | --- | --- | --- | --- | --- |",
    ])
    for i, row in enumerate(examples, 1):
        flag_str = ", ".join(f"`{f}`" for f in row["flags"])
        lines.append(
            f"| {i} | `{row['sense_id']}` | {_md_escape(row['lemma'], 32)} | `{row['pos']}` | {flag_str} | {_format_evidence_brief(row)} | {_md_escape(row['definition'], 60)} |"
        )

    # AC-01 section
    ac_n = max(1, ac01_summary["sample_size"])
    sl_syn_n = max(1, ac01_summary["slovko_syn_single_words"])
    uk_syn_n = max(1, ac01_summary["ukrajinet_syn_single_words"])
    lines.extend([
        "",
        f"## AC-01: Side-by-side comparison — Slovko vs `ukrajinet` ({ac01_summary['sample_size']} lemmas)",
        "",
        f"Deterministic stratified sample from `puls_cefr` (`seed={ac01_summary['seed']}`, balanced across A1–C1 and `n/v/a/r`). `ukrajinet` has no `pos` column in the local store, so the headline comparison matches **both** Slovko and `ukrajinet` by **lemma only**; POS-matched Slovko coverage is shown separately.",
        "",
        "| Metric | Slovko (lemma) | Slovko (POS-matched) | `ukrajinet` (lemma) | ULIF synonyms (ref) |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| Lemmas covered (/{ac01_summary['sample_size']}) | {ac01_summary['slovko_covered']} ({100.0 * ac01_summary['slovko_covered'] / ac_n:.1f}%) | {ac01_summary.get('slovko_pos_matched', ac01_summary['slovko_covered'])} ({100.0 * ac01_summary.get('slovko_pos_matched', ac01_summary['slovko_covered']) / ac_n:.1f}%) | {ac01_summary['ukrajinet_covered']} ({100.0 * ac01_summary['ukrajinet_covered'] / ac_n:.1f}%) | {ac01_summary['ulif_synonyms_covered']} ({100.0 * ac01_summary['ulif_synonyms_covered'] / ac_n:.1f}%) |",
        f"| Covered exclusively (lemma) | {ac01_summary['slovko_only']} | — | {ac01_summary['ukrajinet_only']} | — |",
        f"| Single-word synonym tokens inspected | {ac01_summary['slovko_syn_single_words']} | — | {ac01_summary['ukrajinet_syn_single_words']} | — |",
        f"| Synonym tokens valid in VESUM | {ac01_summary['slovko_syn_vesum_ok']} ({100.0 * ac01_summary['slovko_syn_vesum_ok'] / sl_syn_n:.1f}%) | — | {ac01_summary['ukrajinet_syn_vesum_ok']} ({100.0 * ac01_summary['ukrajinet_syn_vesum_ok'] / uk_syn_n:.1f}%) | — |",
        f"| Synonym tokens flagged by `check_russian_shadow` (suspicion) | {ac01_summary['slovko_syn_shadow_suspicions']} ({100.0 * ac01_summary['slovko_syn_shadow_suspicions'] / sl_syn_n:.2f}%) | — | {ac01_summary['ukrajinet_syn_shadow_suspicions']} ({100.0 * ac01_summary['ukrajinet_syn_shadow_suspicions'] / uk_syn_n:.2f}%) | — |",
        "",
        f"Both covered (lemma): **{ac01_summary['both_covered']}** · Neither covered: **{ac01_summary['neither']}**.",
        "",
        "### Coverage by CEFR level",
        "",
        "| Level | Sample | Slovko (lemma) | Slovko (POS) | `ukrajinet` (lemma) | Both (lemma) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for lv in CEFR_LEVELS:
        d = ac01_summary["by_level"][lv]
        lines.append(f"| `{lv}` | {d['total']} | {d['slovko']} | {d.get('slovko_pos', d['slovko'])} | {d['ukrajinet']} | {d['both']} |")

    lines.extend([
        "",
        "### Coverage by POS (sampled `puls_cefr` POS)",
        "",
        "| POS | Sample | Slovko (lemma) | Slovko (POS) | `ukrajinet` (lemma) | Both (lemma) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ])
    for p in ("n", "v", "a", "r"):
        d = ac01_summary["by_pos"][p]
        lines.append(f"| `{p}` | {d['total']} | {d['slovko']} | {d.get('slovko_pos', d['slovko'])} | {d['ukrajinet']} | {d['both']} |")

    # Pick 12 illustrative AC-01 examples (4 both, 4 slovko-only, 4 ukrajinet-only)
    both_ex = [r for r in ac01_rows if r["in_slovko"] and r["in_ukrajinet"]][:4]
    sl_ex = [r for r in ac01_rows if r["in_slovko"] and not r["in_ukrajinet"]][:4]
    uk_ex = [r for r in ac01_rows if r["in_ukrajinet"] and not r["in_slovko"]][:4]
    ac_sample = both_ex + sl_ex + uk_ex
    lines.extend([
        "",
        "### Illustrative AC-01 side-by-side rows",
        "",
        "| Level | POS | Lemma | Slovko senses / syns | `ukrajinet` synsets / syns | Missing/shadow suspicions |",
        "| --- | --- | --- | --- | --- | --- |",
    ])
    for r in ac_sample:
        sl_txt = f"{r['slovko_senses']} / {', '.join(r['slovko_synonyms'][:4]) or '—'}" if r["in_slovko"] else "—"
        uk_txt = f"{r['ukrajinet_synsets']} / {', '.join(r['ukrajinet_synonyms'][:4]) or '—'}" if r["in_ukrajinet"] else "—"
        issues: list[str] = []
        if r["slovko_syn_vesum_missing"]:
            issues.append(f"SL-miss:{','.join(r['slovko_syn_vesum_missing'][:2])}")
        if r["ukrajinet_syn_vesum_missing"]:
            issues.append(f"UK-miss:{','.join(r['ukrajinet_syn_vesum_missing'][:2])}")
        if r["slovko_syn_shadow_suspicions"]:
            issues.append(f"SL-sh:{','.join(r['slovko_syn_shadow_suspicions'][:2])}")
        if r["ukrajinet_syn_shadow_suspicions"]:
            issues.append(f"UK-sh:{','.join(r['ukrajinet_syn_shadow_suspicions'][:2])}")
        lines.append(
            f"| `{r['level']}` | `{r['pos']}` | {r['lemma']} | {_md_escape(sl_txt, 40)} | {_md_escape(uk_txt, 40)} | {_md_escape('; '.join(issues) or '—', 40)} |"
        )

    lines.extend([
        "",
        "## Caveats & next step",
        "",
        "- **Suspicions only:** `vesum_missing`, `vesum_pos_mismatch`, `stress_*`, `russian_shadow_suspicion`, `style_guide_suspicion`, `antonenko_phrase_suspicion`, and `sum11_*` flags are automated signals, not linguistic verdicts. Proper nouns, technical terms, new borrowings, and homograph POS tags can trigger false positives.",
        "- **Stress source distinction:** `slovko.xml` carries no stress marks in `<Lemma writtenForm>`; stress checks inspect headwords attached inside `concepts.jsonl` `dictionary_entries` (`source: ulif` and `source: sum`).",
        "- **СУМ-11 overlap:** High lexical overlap with СУМ-11 can also reflect shared definitions inherited by СУМ-20; explicit `dc:source` citations pointing to `sum11.wdbk.org` are separated as `sum11_cited_definition` and `sum11_cited_example`.",
        "- **Upstream handoff:** No issue or comment has been posted to Slovko. Per #14177 AC-04/AC-05, a Ukrainian review seat must triage the findings JSONL first, and the owner reviews before anything is offered upstream.",
        "- **Residual for #14177:** AC-02 (replace/supplement/skip recommendation), AC-03 (optional ingestion into Sources), AC-04 human/review-seat triage, and AC-05 (offering the triaged report upstream) remain open on `#14177`.",
        "",
    ])
    return "\n".join(lines)


def _format_repro_command(args: argparse.Namespace, out_dir: Path) -> str:
    """Format a repo-relative reproduction command without leaking local scratch paths."""
    parts = [
        ".venv/bin/python scripts/research/slovko/validate.py",
        f"--data-dir {args.data_dir}",
    ]
    if args.sources_db is not None and not str(args.sources_db).startswith("/"):
        parts.append(f"--sources-db {args.sources_db}")
    if args.vesum_db is not None and not str(args.vesum_db).startswith("/"):
        parts.append(f"--vesum-db {args.vesum_db}")
    try:
        rel_out = out_dir.resolve().relative_to(_REPO_ROOT.resolve())
        parts.append(f"--out-dir {rel_out}")
    except ValueError:
        parts.append(f"--out-dir {args.data_dir / 'out'}")
    parts.append(f"--report-path {args.report_path}")
    if args.include_clean:
        parts.append("--include-clean")
    if args.ac01_per_cell != 10:
        parts.append(f"--ac01-per-cell {args.ac01_per_cell}")
    if args.seed != 20261221:
        parts.append(f"--seed {args.seed}")
    return " ".join(parts)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Ignored local directory for archive download.")
    parser.add_argument("--zip-path", type=Path, default=None, help="Existing local Slovko ZIP path (skips download).")
    parser.add_argument("--sources-db", type=Path, default=None, help="Path to read-only Sources database (defaults to configured store).")
    parser.add_argument("--vesum-db", type=Path, default=None, help="Path to read-only VESUM database (defaults to configured store).")
    parser.add_argument("--out-dir", type=Path, default=None, help="Directory for findings.jsonl, ac01_comparison.jsonl, summary.json.")
    parser.add_argument("--report-path", type=Path, default=DEFAULT_REPORT_PATH, help="Markdown summary report output path.")
    parser.add_argument("--include-clean", action="store_true", help="Include senses with no flags in findings.jsonl.")
    parser.add_argument("--ac01-per-cell", type=int, default=10, help="Lemmas per (CEFR level, POS) cell for AC-01 (default 10 -> 200 lemmas).")
    parser.add_argument("--seed", type=int, default=20261221, help="Deterministic RNG seed for AC-01 sampling.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    sources_db = (args.sources_db if args.sources_db is not None else _default_sources_db_path()).resolve()
    vesum_db = (args.vesum_db if args.vesum_db is not None else _default_vesum_db_path()).resolve()
    if not sources_db.exists():
        print(f"ERROR: sources DB not found at {sources_db}", file=sys.stderr)
        return 2
    if not vesum_db.exists():
        print(f"ERROR: vesum DB not found at {vesum_db}", file=sys.stderr)
        return 2

    if args.zip_path is not None:
        zip_path = args.zip_path.resolve()
        if not zip_path.exists():
            print(f"ERROR: zip archive not found at {zip_path}", file=sys.stderr)
            return 2
        actual_md5 = _file_md5(zip_path)
        if zip_path.name == ARCHIVE_FILENAME and actual_md5 != ARCHIVE_MD5:
            print(f"ERROR: MD5 mismatch for {zip_path.name}: expected {ARCHIVE_MD5}, got {actual_md5}", file=sys.stderr)
            return 2
    else:
        zip_path = download_archive(args.data_dir)
        actual_md5 = _file_md5(zip_path)

    sha256_verified = verify_zip_sha256sums(zip_path)
    senses, release_meta = parse_slovko_zip(zip_path)
    release_meta["archive_md5"] = actual_md5
    release_meta["archive_md5_matches_pinned"] = actual_md5 == ARCHIVE_MD5

    findings, validation_summary = validate_senses(
        senses,
        sources_db_path=sources_db,
        vesum_db_path=vesum_db,
        include_clean=args.include_clean,
    )

    sources_conn = open_sources_ro(sources_db)
    try:
        ac01_rows, ac01_summary = run_ac01_comparison(
            senses,
            sources_conn,
            vesum_db,
            per_level_per_pos=args.ac01_per_cell,
            seed=args.seed,
        )
    finally:
        sources_conn.close()

    out_dir = args.out_dir if args.out_dir is not None else args.data_dir / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    findings_path = out_dir / "findings.jsonl"
    ac01_path = out_dir / "ac01_comparison.jsonl"
    summary_path = out_dir / "summary.json"

    with findings_path.open("w", encoding="utf-8") as fh:
        for row in findings:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    with ac01_path.open("w", encoding="utf-8") as fh:
        for row in ac01_rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    generated_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    full_summary = {
        "generated_at": generated_at,
        "zenodo_doi": ZENODO_DOI,
        "archive_filename": ARCHIVE_FILENAME,
        "archive_md5": actual_md5,
        "archive_md5_matches_pinned": actual_md5 == ARCHIVE_MD5,
        "sha256_verified": sha256_verified,
        "release_meta": release_meta,
        "validation": validation_summary,
        "ac01": ac01_summary,
    }
    summary_path.write_text(json.dumps(full_summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    cmd_display = _format_repro_command(args, out_dir)
    report_md = render_markdown_report(
        release_meta=release_meta,
        sha256_verified=sha256_verified,
        validation_summary=validation_summary,
        findings=findings,
        ac01_rows=ac01_rows,
        ac01_summary=ac01_summary,
        command_line=cmd_display,
        generated_at=generated_at,
    )
    args.report_path.parent.mkdir(parents=True, exist_ok=True)
    args.report_path.write_text(report_md, encoding="utf-8")

    print(
        json.dumps(
            {
                "senses_checked": validation_summary["total_senses_checked"],
                "flagged_senses": validation_summary["flagged_senses"],
                "flag_counts": validation_summary["flag_counts"],
                "ac01_sample_size": ac01_summary["sample_size"],
                "findings_path": str(findings_path),
                "ac01_path": str(ac01_path),
                "summary_path": str(summary_path),
                "report_path": str(args.report_path),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
