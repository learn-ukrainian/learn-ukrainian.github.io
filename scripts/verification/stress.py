"""ULIF-first per-form stress oracle (#8398 / #8400).

Exact-form overrides remain authoritative. Only homonym-checked ULIF rows
from a complete forms build are evidence. All agreeing readings collapse
with their row/entry ids; distinct stress choices remain ambiguous unless
caller lemma or morphology resolves them. Dual stress retains both variants
and a teaching choice only when a pronunciation dictionary attests it. The packed ukrainian-word-stress trie
is a labelled fallback. No dictionary reading means pending, never a guess.

The legacy source envelope is preserved; its digest now covers both source
identities. Per-reading ``source`` and per-result ``stress_source`` name the
selected authority. Vowel indices remain 0-based NFC codepoint offsets.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STRESS_OVERRIDES_PATH = PROJECT_ROOT / "scripts" / "data" / "stress_overrides.yaml"

_STRESS_MARK_RE = re.compile("[\u0300\u0301]")  # combining grave + acute accent
_UKRAINIAN_WORD_RE = re.compile(r"^[А-Яа-яЄєІіЇїҐґ'’ʼ-]+$")
_UKRAINIAN_VOWELS = frozenset("аеєиіїоуюяАЕЄИІЇОУЮЯ")

# UD upos (as decompressed from the trie's packed tag bytes) -> VESUM `pos`
# column value. Best-effort, used only to narrow the VESUM join for readings
# that carry an upos tag; an unmapped/absent upos just skips the filter.
_UPOS_TO_VESUM_POS = {
    "NOUN": "noun",
    "PROPN": "noun",
    "VERB": "verb",
    "ADJ": "adj",
    "ADV": "adv",
    "NUM": "numr",
    "ADP": "prep",
    "CCONJ": "conj",
    "PART": "part",
    "INTJ": "intj",
}


def _strip_stress(text: str) -> str:
    """U+0301/U+0300-stripped, NFC-normalized form (the #5375/#6832 convention)."""
    normalized = unicodedata.normalize("NFKD", text)
    normalized = _STRESS_MARK_RE.sub("", normalized)
    return unicodedata.normalize("NFC", normalized)


def _has_whitespace(text: str) -> bool:
    return any(ch.isspace() for ch in text)


def _count_vowels(text: str) -> int:
    return sum(1 for ch in text if ch in _UKRAINIAN_VOWELS)


def _stress_positions_in_marked_string(marked: str) -> tuple[str, list[int]]:
    """Return (unstressed NFC form, [0-based codepoint vowel indices]).

    Generalizes ``generate_practice_deck.py::_stress_position`` (which
    handles exactly one mark) to any number of combining stress marks, for
    hyphenated-compound and override-yaml inputs.
    """
    nfd = unicodedata.normalize("NFD", marked)
    indices: list[int] = []
    working: list[str] = []
    for ch in nfd:
        if ch in ("\u0301", "\u0300"):
            prefix_nfc = unicodedata.normalize("NFC", "".join(working))
            indices.append(len(prefix_nfc) - 1)
        else:
            working.append(ch)
    unstressed_nfc = unicodedata.normalize("NFC", "".join(working))
    return unstressed_nfc, indices


_OverridesSignature = tuple[Path, int, int, int, int] | tuple[Path, None]
_OverridesSnapshot = tuple[_OverridesSignature | None, dict[str, Any], dict[str, str]]
_overrides_cache_lock = threading.Lock()
_overrides_cache: tuple[_OverridesSignature, dict[str, Any], dict[str, str]] | None = None


def _overrides_signature() -> _OverridesSignature:
    path = STRESS_OVERRIDES_PATH
    try:
        stat = path.stat()
    except OSError:
        return (path, None)
    return (path, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)


def _snapshot_overrides_from_disk() -> tuple[_OverridesSignature, dict[str, Any], dict[str, str]]:
    global _overrides_cache
    signature = _overrides_signature()
    with _overrides_cache_lock:
        cached = _overrides_cache
        if cached is not None and cached[0] == signature:
            return cached
    if signature[1] is None:
        snapshot: tuple[_OverridesSignature, dict[str, Any], dict[str, str]] = (signature, {}, {})
    else:
        try:
            with open(signature[0], encoding="utf-8") as fh:
                fstat = os.fstat(fh.fileno())
                actual_sig: _OverridesSignature = (
                    signature[0],
                    fstat.st_ino,
                    fstat.st_size,
                    fstat.st_mtime_ns,
                    fstat.st_ctime_ns,
                )
                raw = yaml.safe_load(fh)
        except FileNotFoundError:
            snapshot = ((signature[0], None), {}, {})
        else:
            data = raw if isinstance(raw, dict) else {}
            exact = {key: value for key, value in data.items() if isinstance(value, str)}
            snapshot = (actual_sig, data, exact)
    with _overrides_cache_lock:
        _overrides_cache = snapshot
    return snapshot


def _load_override_data() -> dict[str, Any]:
    return _snapshot_overrides_from_disk()[1]


_DEFAULT_LOAD_OVERRIDE_DATA = _load_override_data


def _load_overrides() -> dict[str, str]:
    if _load_override_data is _DEFAULT_LOAD_OVERRIDE_DATA:
        return _snapshot_overrides_from_disk()[2]
    return {key: value for key, value in _load_override_data().items() if isinstance(value, str)}


_DEFAULT_LOAD_OVERRIDES = _load_overrides


def _snapshot_overrides() -> _OverridesSnapshot:
    if _load_override_data is _DEFAULT_LOAD_OVERRIDE_DATA:
        return _snapshot_overrides_from_disk()
    data = _load_override_data()
    exact = {key: value for key, value in data.items() if isinstance(value, str)}
    return (None, data, exact)


def _has_scoped_override(form: str, *, override_data: dict[str, Any] | None = None) -> bool:
    """True if any scoped_overrides entry governs this surface spelling."""
    data = override_data if override_data is not None else _load_override_data()
    normalized = form.casefold().translate(str.maketrans("’ʼ", "''"))
    return any(entry.get("form") == normalized for entry in data.get("scoped_overrides", []))


def _scoped_override_readings(
    form: str, analyses: list[dict], *, override_data: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Override only positively attested lemma/POS/case analyses, retaining other readings."""
    from scripts.verification.ulif_stress import analysis_features

    data = override_data if override_data is not None else _load_override_data()
    normalized = form.casefold().translate(str.maketrans("’ʼ", "''"))
    grouped: dict[tuple[int, ...], dict[str, Any]] = {}
    for entry in data.get("scoped_overrides", []):
        if entry["form"] != normalized:
            continue
        required = set(entry["required_tags"])
        witnesses = [v for v in analyses if v.get("lemma") == entry["lemma"] and required <= analysis_features(v)]
        if not witnesses:
            continue
        _, indices = _stress_positions_in_marked_string(entry["stressed_form"])
        key = tuple(indices)
        if key not in grouped:
            match = _build_match(form, [i + 1 for i in indices], [], override_applied=True)
            match.update(source="override", evidence=[], vesum_analyses=[])
            grouped[key] = match
        match = grouped[key]
        match["required_tags"] = sorted(set(match["required_tags"]) | required)
        for source in entry["sources"]:
            if source not in match["evidence"]:
                match["evidence"].append(source)
        match["vesum_analyses"] += [v for v in witnesses if v not in match["vesum_analyses"]]
        _attach_vesum(match, match["vesum_analyses"])
    return list(grouped.values())


_VERB_PERSON_RE = re.compile(r":(?:pres|perf:futr):([sp]:[123])")


def _corrected_vowel(form: str, analysis: dict, entry: dict[str, Any]) -> int | None:
    """Where ``entry`` puts the stress in this form of its verb; None when the entry says nothing about the form."""
    model, (vowel,) = _stress_positions_in_marked_string(entry["form"])
    tags = analysis.get("tags", "")
    found = _VERB_PERSON_RE.search(tags)
    person = found[1] if found else ""
    ending = model.removesuffix("ся")[vowel + 1 :]
    if entry.get("every_form"):
        covered = True
    elif ending.startswith(("є", "ю")):  # висува́єшся, висува́ються: also висува́юся, висува́йся, висува́ючись
        covered = bool(person) or ":impr:" in tags or bool(re.search(r"ючи(сь)?$", form.casefold()))
    elif _count_vowels(ending):  # зава́лишся, but завалю́ся
        covered = person not in ("", "s:1")
    else:  # псує́шся, псуємо́ся: the last vowel in every person; ULIF has верчу́ right beside its wrong ве́ртить
        plain = form[:-2] if model.endswith("ся") else form
        covered = bool(person) and (person != "s:1" or model[vowel] in "єю")
        return max(i for i, ch in enumerate(plain) if ch in _UKRAINIAN_VOWELS) if covered else None
    return vowel if covered and form[: vowel + 1].casefold() == model[: vowel + 1] else None


def _verb_override_readings(form: str, analyses: list[dict], *, override_data: dict[str, Any]) -> list[dict[str, Any]]:
    """The right stress of the verb forms whose ULIF table is wrong (``verb_overrides``)."""
    from scripts.verification.ulif_stress import analysis_features

    verbs = override_data.get("verb_overrides", {})
    straight = form.translate(str.maketrans("’ʼ", "''"))
    grouped: dict[int, dict[str, Any]] = {}
    for analysis in analyses:
        lemma = analysis.get("lemma", "")
        entry = verbs.get(lemma)
        if analysis.get("pos") == "advp":  # VESUM gives an adverbial participle as its own lemma
            infinitive = re.sub(r"уючи(?=(сь)?$)", "увати", lemma)  # вкорочуючись
            infinitive = re.sub(r"(ючи|вши)(?=(сь)?$)", "ти", infinitive)  # висуваючись, збовтавшись
            entry = verbs.get(re.sub(r"сь$", "ся", infinitive))
        vowel = _corrected_vowel(straight, analysis, entry) if entry else None
        if vowel is None:
            continue
        features = analysis_features(analysis)
        match = grouped.get(vowel)
        if match is None:
            match = grouped[vowel] = _build_match(form, [vowel + 1], sorted(features), override_applied=True)
            match.update(source="override", evidence=[], vesum_analyses=[])
        match["required_tags"] = sorted(features & set(match["required_tags"]))
        kind = "source" if "source" in entry else "inferred"
        match["evidence"].append({"dictionary": "СУМ-20", "corrects": "ULIF", kind: entry[kind]})
        match["vesum_analyses"].append(analysis)
    if len(grouped) == 1:
        # «завалиться» is also a short infinitive of the same verb. It takes the reading of the person, as it does for
        # the verbs that ULIF has right (хва́литься). The short infinitive of another verb keeps its own reading.
        match = next(iter(grouped.values()))
        own = {a["lemma"] for a in match["vesum_analyses"]}
        short = [a for a in analyses if ":inf:short" in a.get("tags", "") and a["lemma"] in own]
        match["vesum_analyses"] += [a for a in short if a not in match["vesum_analyses"]]
    for match in grouped.values():
        _attach_vesum(match, match["vesum_analyses"])
    return list(grouped.values())


def _pending_stress_reason_from(word: str, override_data: dict[str, Any]) -> str | None:
    pending = override_data.get("stress_pending", {})
    return pending.get(word.translate(str.maketrans("’ʼ", "''"))) if isinstance(pending, dict) else None


def pending_stress_reason(word: str) -> str | None:
    """Why an exact surface form must not use an unconfirmed trie reading."""
    return _pending_stress_reason_from(word, _load_override_data())


_DEFAULT_PENDING_STRESS_REASON = pending_stress_reason


@lru_cache(maxsize=1)
def _trie_path() -> Path:
    import ukrainian_word_stress

    return Path(ukrainian_word_stress.__file__).resolve().parent / "data" / "stress.trie"


def _trie_signature() -> tuple[Path, int, int, int]:
    path = _trie_path()
    stat = path.stat()
    return path, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


@lru_cache(maxsize=1)
def _load_trie_at(signature: tuple[Path, int, int, int]):
    import marisa_trie

    trie = marisa_trie.BytesTrie()
    trie.load(str(signature[0]))
    return trie


def _load_trie():
    """Reload the fallback if its on-disk snapshot changes in a long-lived MCP."""
    return _load_trie_at(_trie_signature())


_DEFAULT_LOAD_TRIE = _load_trie


@lru_cache(maxsize=1)
def _trie_digest_at(signature: tuple[Path, int, int, int]) -> str:
    digest = hashlib.sha256()
    with open(signature[0], "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _trie_digest() -> str:
    return _trie_digest_at(_trie_signature())


_DEFAULT_TRIE_DIGEST = _trie_digest


@lru_cache(maxsize=1)
def _package_version() -> str:
    import importlib.metadata

    return importlib.metadata.version("ukrainian-word-stress")


def _copy_source_info(info: dict[str, Any]) -> dict[str, Any]:
    return {
        **info,
        "teaching": dict(info["teaching"]),
        "ulif": {**info["ulif"], "build": dict(info["ulif"]["build"])},
    }


def _compute_source_info(
    *,
    build: dict[str, Any],
    teaching: dict[str, Any],
    trie_digest: str,
    overrides_data: dict[str, Any],
    trie_entries: int | None = None,
) -> dict[str, Any]:
    ulif_digest = hashlib.sha256(json.dumps(build, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    overrides_digest = hashlib.sha256(
        json.dumps(overrides_data, ensure_ascii=False, sort_keys=True).encode()
    ).hexdigest()
    digest = hashlib.sha256(f"{ulif_digest}:{trie_digest}:{teaching['digest']}:{overrides_digest}".encode()).hexdigest()
    return {
        "dictionary": "ukrainian-word-stress (ULIF-derived)",
        "package_version": _package_version(),
        "trie_entries": len(_load_trie()) if trie_entries is None else trie_entries,
        "trie_digest": trie_digest,
        "teaching": teaching,
        "overrides_digest": overrides_digest,
        "ulif": {"dictionary": "ULIF ulif_forms (homonym_checked=1)", "build": build, "digest": ulif_digest},
        "digest": digest,
    }


def _source_info_with_overrides(
    *,
    overrides_signature: _OverridesSignature | None = None,
    overrides_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    from scripts.verification import teaching_stress
    from scripts.wiki import sources_db

    if overrides_data is None:
        overrides_signature, overrides_data, _ = _snapshot_overrides()

    use_default_sources = (
        _trie_digest is _DEFAULT_TRIE_DIGEST
        and _load_trie is _DEFAULT_LOAD_TRIE
        and teaching_stress.using_default_source()
        and sources_db.using_default_ulif_stress_build()
    )
    if use_default_sources:
        try:
            conn = sources_db._get_conn()
        except FileNotFoundError:
            trie_sig = _trie_signature()
            return _compute_source_info(
                build={"state": "unavailable"},
                teaching=teaching_stress._compute_source_info(None),
                trie_digest=_trie_digest_at(trie_sig),
                overrides_data=overrides_data,
                trie_entries=len(_load_trie_at(trie_sig)),
            )
        except (sqlite3.Error, OSError):
            conn = None

        if conn is not None:
            version = sources_db.reader_cache_version(conn)
            trie_sig = _trie_signature()
            cache_key = (
                (version, overrides_signature, trie_sig)
                if (version is not None and overrides_signature is not None)
                else None
            )
            if cache_key is not None:
                cached = sources_db.reader_cache_get(conn, "stress_source_info", cache_key)
                if cached is not None:
                    return _copy_source_info(cached)
            build = sources_db._ulif_stress_build_on(conn)
            teaching = teaching_stress._source_info_on(conn)
            info = _compute_source_info(
                build=build,
                teaching=teaching,
                trie_digest=_trie_digest_at(trie_sig),
                overrides_data=overrides_data,
                trie_entries=len(_load_trie_at(trie_sig)),
            )
            if (
                cache_key is not None
                and teaching.get("available")
                and sources_db.reader_cache_version(conn) == version
            ):
                sources_db.reader_cache_set(conn, "stress_source_info", cache_key, _copy_source_info(info))
            return info

    return _compute_source_info(
        build=sources_db.ulif_stress_build(),
        teaching=teaching_stress.source_info(),
        trie_digest=_trie_digest(),
        overrides_data=overrides_data,
    )


def source_info() -> dict[str, Any]:
    """Both authority digests; the combined digest invalidates all stress caches."""
    return _source_info_with_overrides()


_DEFAULT_SOURCE_INFO = source_info


def _trie_value(trie, word: str) -> bytes | None:
    """Exact + case/apostrophe-variant lookup.

    Mirrors ``ukrainian_word_stress.stressify_._trie_value``'s fallback
    order. Reimplemented (rather than imported) so the hot lookup path
    doesn't depend on a leading-underscore package-private symbol; only the
    genuinely undocumented part — the packed-value byte layout, parsed by
    ``_parse_dictionary_value`` below — is sanctioned private-API use.
    """
    if word in trie:
        return trie[word][0]
    candidates = [word.lower(), word.title(), word.capitalize()]
    normalized = word.translate(str.maketrans("’ʼ`", "'''"))
    if normalized != word:
        candidates += [normalized, normalized.lower(), normalized.title(), normalized.capitalize()]
    for candidate in candidates:
        if candidate != word and candidate in trie:
            return trie[candidate][0]
    return None


def _parse_dictionary_value(value: bytes) -> list[tuple[list[str], list[int]]]:
    """Enumerate every (required_tags, accent_positions) reading packed into
    one trie value. See the module docstring for why this needs the
    package-private byte layout.
    """
    from ukrainian_word_stress.tags import TAGS, decompress_tags

    pos_sep = TAGS["POS-separator"]
    rec_sep = TAGS["Record-separator"]

    if rec_sep not in value:
        return [([], [int(b) for b in value])]

    readings: list[tuple[list[str], list[int]]] = []
    for item in value.split(rec_sep):
        if not item:
            continue
        accents, _, tags = item.partition(pos_sep)
        readings.append((decompress_tags(tags), [int(b) for b in accents]))
    return readings


def _apply_accents(base: str, positions: list[int]) -> str:
    for position in sorted(positions, reverse=True):
        base = base[:position] + "\u0301" + base[position:]
    return base


def _classify_invalid(clean: str) -> str | None:
    """Return an error message if `clean` can't be stress-checked, else None.

    Mirrors ``scripts/lexicon/enrich_manifest.py::_stress_word``'s guard
    order (empty -> multi-word -> non-Cyrillic -> too-short-to-have-stress),
    surfaced as a distinct ``invalid_input`` status per round-2 §3(d) rather
    than being folded into ``not_found``.
    """
    if not clean:
        return "empty or whitespace-only input"
    if _has_whitespace(clean):
        return "multi-word input (verify_stress takes a single word)"
    if not _UKRAINIAN_WORD_RE.fullmatch(clean):
        return "not a single Ukrainian word (non-Cyrillic or disallowed characters)"
    if _count_vowels(clean) < 2:
        return "single-syllable word (no stress position to mark)"
    return None


def _normalize_supplied_tags(pos: str | None, tags: str | list[str] | None) -> set[str]:
    supplied: set[str] = set()
    if pos:
        pos_clean = pos.strip()
        if pos_clean:
            supplied.add(pos_clean if pos_clean.startswith("upos=") else f"upos={pos_clean.upper()}")
    if isinstance(tags, str):
        tags = re.split(r"[:|,\s]+", tags.strip())
    if tags:
        from scripts.curriculum.evidence.tags import TagMapper

        atoms = [tag for tag in tags if "=" not in tag]
        supplied.update(TagMapper()(":".join(atoms)) if atoms else [])
        if "noun" in atoms and "numr" in atoms:
            supplied.discard("upos=NUM")
        supplied.update(tag.strip() for tag in tags if tag and "=" in tag and tag.strip())
    return supplied


def _vesum_lookup(word_form: str) -> list[dict]:
    """Read VESUM analyses, allowing offline stress lookups without a store."""
    from scripts.verification.vesum import VesumStoreMissing, verify_word

    try:
        return verify_word(word_form.translate(str.maketrans("’ʼ", "''")))
    except VesumStoreMissing:
        return []


def _attach_vesum(match: dict[str, Any], vesum_matches: list[dict]) -> None:
    candidates = vesum_matches
    upos = next((tag.split("=", 1)[1] for tag in match["required_tags"] if tag.startswith("upos=")), None)
    vesum_pos = _UPOS_TO_VESUM_POS.get(upos) if upos else None
    if vesum_pos:
        filtered = [m for m in candidates if m.get("pos") == vesum_pos]
        candidates = filtered
    match["vesum"] = candidates[0] if len(candidates) == 1 else None


def _apply_input_mismatch(matches: list[dict[str, Any]], word: str) -> None:
    if not _STRESS_MARK_RE.search(unicodedata.normalize("NFD", word)):
        return  # no stress mark in the caller's input: key stays omitted
    _, caller_positions = _stress_positions_in_marked_string(word)
    caller_set = set(caller_positions)
    for match in matches:
        allowed = set(match["vowel_indices"])
        match["input_mismatch"] = not (
            caller_set == allowed or (match.get("dual_stress") and len(caller_set) == 1 and caller_set <= allowed)
        )


def _build_match(
    unstressed_form: str, positions: list[int], required_tags: list[str], *, override_applied: bool
) -> dict[str, Any]:
    vowel_indices = sorted(p - 1 for p in positions)
    return {
        "stressed_form": _apply_accents(unstressed_form, positions),
        "unstressed_form": unstressed_form,
        "vowel_index": vowel_indices[0],
        "vowel_indices": vowel_indices,
        "vesum": None,
        "required_tags": required_tags,
        "override_applied": override_applied,
    }


def transfer_stress_marks(marked_src: str, dest_unstressed: str) -> str:
    """Copy combining-acute positions from *marked_src* onto *dest_unstressed*.

    Used to keep the caller's capitalization while applying a dictionary or
    override form. If the unstressed lengths differ, *dest_unstressed* is
    returned unchanged.
    """
    _, indices = _stress_positions_in_marked_string(marked_src)
    if not indices:
        return dest_unstressed
    if len(_strip_stress(marked_src)) != len(dest_unstressed):
        return dest_unstressed
    out = dest_unstressed
    for index in sorted(indices, reverse=True):
        if index < 0 or index >= len(out):
            return dest_unstressed
        out = out[: index + 1] + "\u0301" + out[index + 1 :]
    return out


def pedagogical_stressed_form(match: dict[str, Any]) -> str:
    """Preserve source accents; a single dual-stress choice needs source evidence."""
    if match.get("pedagogical_source") and not match.get("pedagogical_conflict"):
        choice = spoken_stressed_form(match)
        if choice:
            return choice
    return match["stressed_form"]


def spoken_stressed_form(match: dict[str, Any]) -> str | None:
    """One attested audio choice; unresolved dual accents are never spoken together."""
    if match.get("pedagogical_conflict"):
        return None
    form = match["stressed_form"]
    bare = match.get("unstressed_form", _strip_stress(form))
    packed = len(match.get("vowel_indices") or []) > 1 or form.count("\u0301") > 1
    if packed and "-" not in bare and not match.get("override_applied"):
        if not match.get("pedagogical_source") or not match.get("pedagogical_stressed_form"):
            return None
        choice_bare, indices = _stress_positions_in_marked_string(match["pedagogical_stressed_form"])
        _, allowed = _stress_positions_in_marked_string(form)
        if choice_bare.casefold() != bare.casefold() or len(indices) != 1 or indices[0] not in allowed:
            return None
        form = transfer_stress_marks(match["pedagogical_stressed_form"], bare)
    return form


def _readings_unresolvable_by_tags(candidates: list[dict[str, Any]]) -> bool:
    """True if >=2 candidates share byte-identical required_tags with
    different stress positions — a true meaning-dependent homograph the
    dictionary's tag vocabulary can never disambiguate (round-2 §3b)."""
    seen: dict[tuple[str, ...], set[tuple[int, ...]]] = {}
    for match in candidates:
        key = tuple(match["required_tags"])
        seen.setdefault(key, set()).add(tuple(match["vowel_indices"]))
    return any(len(positions) > 1 for positions in seen.values())


def verify_stress(
    word: str, pos: str | None = None, tags: str | list[str] | None = None, lemma: str | None = None
) -> dict[str, Any]:
    """Return source-attested stress; optional lemma, POS and UD/VESUM tags narrow readings.

    A stressed lemma can distinguish same-spelling lexical homographs. Bare
    lemmas, POS and tags never choose between indistinguishable meanings.
    The source envelope is retained for existing receipts; selected authority
    is in ``stress_source`` and each match's ``source``.
    """
    from scripts.verification.ulif_stress import analysis_features, compatible, select_analyses
    from scripts.verification.ulif_stress import readings as ulif_readings
    from scripts.wiki.sources_db import one_generation

    with one_generation():
        override_snapshot = _snapshot_overrides()
        return _verify_stress_pinned(
            word,
            pos=pos,
            tags=tags,
            lemma=lemma,
            analysis_features=analysis_features,
            compatible=compatible,
            select_analyses=select_analyses,
            ulif_readings=ulif_readings,
            override_snapshot=override_snapshot,
        )


_DEFAULT_VERIFY_STRESS = verify_stress


def _verify_stress_pinned(
    word: str,
    *,
    pos: str | None,
    tags: str | list[str] | None,
    lemma: str | None,
    analysis_features: Any,
    compatible: Any,
    select_analyses: Any,
    ulif_readings: Any,
    override_snapshot: _OverridesSnapshot,
    precomputed_source: dict[str, Any] | None = None,
) -> dict[str, Any]:
    snapshot_sig, snapshot_data, snapshot_exact = override_snapshot
    lookup_key = _strip_stress(word).strip()
    if precomputed_source is not None:
        source = precomputed_source
    elif source_info is _DEFAULT_SOURCE_INFO:
        source = _source_info_with_overrides(overrides_signature=snapshot_sig, overrides_data=snapshot_data)
    else:
        source = source_info()
    result = {
        "input": word,
        "lookup_key": lookup_key,
        "status": "pending",
        "matches": [],
        "unresolvable_by_tags": False,
        "source": source,
        "stress_source": "pending",
    }
    invalid = _classify_invalid(lookup_key)
    if invalid is not None:
        result.update(status="invalid_input", error=invalid, stress_source=None)
        return result
    exact_overrides = snapshot_exact if _load_overrides is _DEFAULT_LOAD_OVERRIDES else _load_overrides()
    override = exact_overrides.get(lookup_key.translate(str.maketrans("’ʼ", "''")))
    if override:
        base, indices = _stress_positions_in_marked_string(override)
        if "’" in lookup_key or "ʼ" in lookup_key:
            base = lookup_key
        matches = [_build_match(base, [i + 1 for i in indices], [], override_applied=True)]
        matches[0]["source"] = "override"
        result.update(stress_source="override", status="ok")
    elif reason := (
        _pending_stress_reason_from(lookup_key, snapshot_data)
        if pending_stress_reason is _DEFAULT_PENDING_STRESS_REASON
        else pending_stress_reason(lookup_key)
    ):
        result["reason"] = reason
        return result
    else:
        supplied = _normalize_supplied_tags(pos, tags)
        vesum = _vesum_lookup(lookup_key)
        if lemma or lookup_key != lookup_key.lower():
            # Sentence-initial capitals also need their lowercase analyses.
            for spelling in (lookup_key.lower(), lookup_key.title()):
                for analysis in _vesum_lookup(spelling):
                    if analysis not in vesum:
                        vesum.append(analysis)
        selected = select_analyses(vesum, supplied, lemma)
        if vesum and not selected:
            result["reason"] = "no VESUM analysis matches supplied context"
            return result
        if not vesum and _has_scoped_override(lookup_key, override_data=snapshot_data):
            result["reason"] = "VESUM morphology unavailable to verify scoped stress override"
            return result
        matches = _scoped_override_readings(lookup_key, selected, override_data=snapshot_data)
        matches += _verb_override_readings(lookup_key, selected, override_data=snapshot_data)
        remaining = [v for v in selected if not any(v in m["vesum_analyses"] for m in matches)]
        for match in ulif_readings(lookup_key, supplied=supplied, lemma=lemma, vesum=remaining):
            agreeing = next((m for m in matches if m["vowel_indices"] == match["vowel_indices"]), None)
            if agreeing is not None:
                # One stress choice can cover separate dictionary and scoped
                # override identities. Keep the original witnesses separate.
                match["supporting_readings"] = [agreeing, dict(match)]
                match["vesum_analyses"] = list(agreeing["vesum_analyses"])
                match["vesum_analyses"] += [
                    v for v in match["supporting_readings"][1]["vesum_analyses"] if v not in match["vesum_analyses"]
                ]
                match["required_tags"] = sorted(set(agreeing["required_tags"]) | set(match["required_tags"]))
                _attach_vesum(match, match["vesum_analyses"])
                matches.remove(agreeing)
            matches.append(match)
        uncovered = [v for v in selected if not any(v in m["vesum_analyses"] for m in matches)]
        if uncovered or not selected:
            value = _trie_value(_load_trie(), lookup_key)
            for required, positions in _parse_dictionary_value(value) if value is not None else []:
                if not positions or not compatible(set(required), supplied):
                    continue
                witnesses = [v for v in uncovered if compatible(set(required), analysis_features(v))]
                if selected and not witnesses:
                    continue
                match = _build_match(lookup_key, positions, required, override_applied=False)
                match.update(source="trie", vesum_analyses=witnesses)
                # Agreement is one choice even when ULIF covers only one lemma.
                # Trie remains the label because its fallback evidence is needed.
                agreeing = next((m for m in matches if m["vowel_indices"] == match["vowel_indices"]), None)
                if agreeing is not None:
                    match["supporting_readings"] = [agreeing, dict(match)]
                    match["vesum_analyses"] = list(agreeing["vesum_analyses"])
                    match["vesum_analyses"] += [v for v in witnesses if v not in match["vesum_analyses"]]
                    # A teaching choice for a covered lemma cannot settle an
                    # uncovered lemma's unlabelled packed trie positions.
                    if len(match["vowel_indices"]) > 1 and "-" not in lookup_key:
                        match["pedagogical_conflict"] = True
                    matches.remove(agreeing)
                _attach_vesum(match, witnesses)
                matches.append(match)
            # A covered reading cannot stand in for an analysis lacking both sources.
            missing = [v for v in uncovered if not any(v in m["vesum_analyses"] for m in matches)]
            if missing:
                result["reason"] = "uncovered VESUM analysis has no compatible trie reading"
                result["uncovered_vesum_analyses"] = missing
        if not matches:
            result["reason"] = "no trusted dictionary reading matches supplied context"
            return result
        sources = {m["source"] for m in matches}
        result["stress_source"] = next(iter(sources)) if len(sources) == 1 else "mixed"
        choices = {tuple(m["vowel_indices"]) for m in matches}
        result["status"] = "ok" if len(choices) == 1 and not result.get("uncovered_vesum_analyses") else "ambiguous"
    _apply_input_mismatch(matches, word)
    if override:
        for match in matches:
            _attach_vesum(match, _vesum_lookup(match["unstressed_form"]))
    result.update(
        matches=matches,
        unresolvable_by_tags=result["status"] == "ambiguous" and _readings_unresolvable_by_tags(matches),
    )
    return result


def stress_call_summary(payload: dict[str, Any] | None, *, word: str | None = None) -> str:
    """One-line human summary of a ``verify_stress`` payload.

    The MCP text channel used to pretty-print the whole payload, which
    duplicated ``result`` and ``hits``. Callers that need the readings
    still read those structured fields.
    """
    if not isinstance(payload, dict) or not payload:
        if isinstance(word, str) and word.strip():
            return f"{word.strip()} — no result"
        return "invalid_input: word is required"

    label = str(payload.get("input") or (word.strip() if isinstance(word, str) else "") or "word")
    status = str(payload.get("status") or "unknown")
    if status == "invalid_input":
        reason = payload.get("error") or "word is required"
        line = f"{label} — invalid_input: {reason}"
    else:
        matches = payload.get("matches") if isinstance(payload.get("matches"), list) else []
        forms = [
            str(match.get("stressed_form"))
            for match in matches
            if isinstance(match, dict) and match.get("stressed_form")
        ]
        if forms:
            shown = ", ".join(forms[:3])
            if len(forms) > 3:
                shown += f" (+{len(forms) - 3} more)"
            evidence = [e for m in matches or [] if isinstance(m, dict) for e in m.get("evidence") or []]
            if any("corrects" in e for e in evidence):
                shown += " (corrected after СУМ-20; ULIF has another stress)"
            line = f"{label} — {status}: {shown}"
        else:
            line = f"{label} — {status}"
    return " ".join(line.split())


STRESS_BATCH_CAP = 500


def _compact_stress_reading(match: dict[str, Any]) -> dict[str, Any]:
    reading: dict[str, Any] = {
        "stressed_form": match.get("stressed_form"),
        "vowel_indices": list(match.get("vowel_indices") or []),
        "required_tags": list(match.get("required_tags") or []),
        "override_applied": bool(match.get("override_applied")),
    }
    for key in (
        "source",
        "evidence",
        "grammatical_tags",
        "vesum_analyses",
        "dual_stress",
        "variants",
        "pedagogical_stressed_form",
        "pedagogical_source",
        "pedagogical_conflict",
        "supporting_readings",
    ):
        if key in match:
            reading[key] = match[key]
    vesum = match.get("vesum")
    if vesum is not None:
        reading["vesum"] = vesum
    return reading


def verify_stresses(
    words: list[str], pos: str | None = None, tags: str | list[str] | None = None, lemma: str | None = None
) -> dict[str, Any]:
    """Batch stress lookup. One compact record per word; source envelope once.

    Processes at most ``STRESS_BATCH_CAP`` words. A longer list is truncated
    and the response carries the same style of note as ``vet_vocabulary``.
    ``pos``, when set, is applied to every word in the batch.
    """
    if not isinstance(words, list) or not all(isinstance(word, str) for word in words):
        raise TypeError("words must be a list of strings")

    from scripts.verification.ulif_stress import analysis_features, compatible, select_analyses
    from scripts.verification.ulif_stress import readings as ulif_readings
    from scripts.wiki.sources_db import one_generation

    submitted = len(words)
    batch = words[:STRESS_BATCH_CAP]
    records: list[dict[str, Any]] = []
    source: dict[str, Any] | None = None
    with one_generation():
        override_snapshot = _snapshot_overrides()
        use_default_verify = verify_stress is _DEFAULT_VERIFY_STRESS
        if use_default_verify:
            source = (
                _source_info_with_overrides(
                    overrides_signature=override_snapshot[0],
                    overrides_data=override_snapshot[1],
                )
                if source_info is _DEFAULT_SOURCE_INFO
                else source_info()
            )
        for word in batch:
            if use_default_verify:
                result = _verify_stress_pinned(
                    word,
                    pos=pos,
                    tags=tags,
                    lemma=lemma,
                    analysis_features=analysis_features,
                    compatible=compatible,
                    select_analyses=select_analyses,
                    ulif_readings=ulif_readings,
                    override_snapshot=override_snapshot,
                    precomputed_source=source,
                )
            else:
                result = verify_stress(word, pos=pos, tags=tags, lemma=lemma)
                if source is None:
                    source = result.get("source")
            matches = result.get("matches") if isinstance(result.get("matches"), list) else []
            records.append(
                {
                    "input": result.get("input", word),
                    "status": result.get("status"),
                    "source": result.get("stress_source"),
                    "readings": [_compact_stress_reading(match) for match in matches if isinstance(match, dict)],
                }
            )
        if source is None:
            source = source_info()
    payload: dict[str, Any] = {"words": records, "source": source}
    if submitted > STRESS_BATCH_CAP:
        payload["note"] = f"Note: received {submitted} words; processed the first {STRESS_BATCH_CAP} (hard cap)."
    return payload
