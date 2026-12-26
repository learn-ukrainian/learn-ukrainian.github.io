"""Source-faithful ULIF form readings and conservative grammatical joins."""

from __future__ import annotations

import json
from typing import Any

from scripts.curriculum.evidence.tags import TagMapper
from scripts.lexicon.runner.ulif_dictua_parse import lookup_ulif_label
from scripts.wiki.sources_db import normalize_ulif_dictua_query, one_generation, ulif_stress_rows


def _features(row: dict) -> set[str]:
    """Map the existing parser's VESUM atoms and entry label to UD features."""
    atoms = set(json.loads(row["grammatical_tags"]))
    label, *qualifiers = (part.strip() for part in row["grammatical_label"].split(","))
    # "істота" marks an animate noun: an animate homonym (ко́са, common gender) must
    # never join an inanimate VESUM analysis of the same spelling (коса́ 'braid').
    if "істота" in qualifiers:
        atoms.add("anim")
    grammar = lookup_ulif_label(label)
    if grammar:
        atoms.update(grammar.tags)
    # Additional entry POS labels not mapped by the forms parser.
    labels = {
        # Common-gender (суддя, голова 'chair', дбаха) and mixed-gender nouns:
        # omit gender so the entry joins every attested VESUM gender.
        "іменник чоловічого або жіночого роду": ("noun",),
        "іменник жіночого або чоловічого роду": ("noun",),
        "іменник чоловічого або середнього роду": ("noun",),
        "іменник жіночого або середнього роду": ("noun",),
        "сполучник": ("conj",),
        "займенник": ("noun", "pron"),
        "прізвище": ("noun", "prop"),
        "власна назва": ("noun", "prop"),
        "множинний іменник": ("noun", "p"),
        "абревіатура": ("noun",),
        "вигук": ("intj",),
        "прийменник": ("prep",),
        "частка": ("part",),
        "числівник": ("numr",),
        "числівник кількісний": ("numr",),
        # два, оба, обидва: plural in VESUM (numr:p:...), while ULIF headers carry
        # gender columns without an explicit plural header.
        'числівник типу "два"': ("numr", "p"),
        "числівник порядковий": ("adj", "numr"),
        # Biaspectual verbs (абонувати, телефонувати): omit aspect to join both.
        "дієслово недоконаного і доконаного виду": ("verb",),
        "дієприкметник": ("adj", "adjp"),
    }
    atoms.update(labels.get(label, ()))
    features = set(TagMapper()(":".join(sorted(atoms))))
    # ULIF marks proper headwords by case even under a generic noun label.
    if "upos=NOUN" in features and row.get("canonical_headword", "")[:1].isupper():
        features.discard("upos=NOUN")
        features.add("upos=PROPN")
    if label == "присудкове слово":
        features.add("upos=X")
    return features


def analysis_features(analysis: dict) -> set[str]:
    """Preserve pronoun/proper-name POS rather than the coarse VESUM column."""
    features = set(TagMapper()(analysis.get("tags", "")))
    # VESUM's noun:numr is a nominal numeral, with POS noun in its analysis.
    if analysis.get("pos") == "noun" and "upos=NOUN" in features:
        features.discard("upos=NUM")
    if analysis.get("pos") == "noninfl" and "predic" in analysis.get("tags", "").split(":"):
        features.add("upos=X")
    return features


def select_analyses(vesum: list[dict], supplied: set[str], lemma: str | None) -> list[dict]:
    """Caller context selects VESUM analyses before either stress source."""
    from scripts.verification.stress import _strip_stress

    bare = normalize_ulif_dictua_query(_strip_stress(lemma)) if lemma else None
    return [
        v
        for v in vesum
        if (bare is None or normalize_ulif_dictua_query(_strip_stress(v.get("lemma", ""))) == bare)
        and compatible(analysis_features(v), supplied)
    ]


_GUARDED_FEATURE_KEYS = frozenset({"upos", "Animacy", "Aspect", "Gender"})


def _row_lemma(row: dict) -> str:
    from scripts.verification.stress import _strip_stress

    return normalize_ulif_dictua_query(_strip_stress(row["entry_key"].rsplit("#", 1)[0]))


def joined_analyses(row: dict, vesum: list[dict]) -> list[dict]:
    """A row must positively join the entry lemma and a known, matching POS."""
    from scripts.verification.stress import _strip_stress

    lemma = _row_lemma(row)
    features = _features(row)
    pos = {t for t in features if t.startswith("upos=")}
    return [
        v
        for v in vesum
        if lemma == normalize_ulif_dictua_query(_strip_stress(v.get("lemma", "")))
        and len(pos) == 1
        and any(t.startswith("upos=") for t in analysis_features(v))
        and compatible(features, analysis_features(v))
    ]


def _guarded_same_lemma_candidates(
    candidate_rows: list[tuple[dict, set[str], tuple[int, ...]]],
    analysis: dict,
    supplied: set[str],
) -> list[tuple[dict, set[str]]]:
    """Fail-closed same-lemma join when checked ULIF rows for *analysis* agree on one stress.

    Covers a selected VESUM analysis left uncovered by strict morphological
    matching (e.g., an adjective vocative ``v_kly`` absent from ULIF's six-case
    table, or a plural ``nv`` analysis beside singular-only ULIF rows). Enforces
    exact normalized lemma, single known matching POS (keeping NOUN/PROPN
    separate), animate/inanimate, aspect, and gender separation, bound
    homonym/lemma filters already applied to *candidate_rows*, and fails closed
    whenever matching rows carry more than one distinct stress position.
    """
    from scripts.verification.stress import _strip_stress

    v_lemma = normalize_ulif_dictua_query(_strip_stress(analysis.get("lemma", "")))
    v_features = analysis_features(analysis)
    v_pos = {t for t in v_features if t.startswith("upos=")}
    if not v_lemma or not v_pos:
        return []
    v_guarded = {t for t in v_features if t.split("=", 1)[0] in _GUARDED_FEATURE_KEYS}

    matched: list[tuple[dict, set[str], tuple[int, ...]]] = []
    for row, features, indices in candidate_rows:
        if _row_lemma(row) != v_lemma:
            continue
        row_pos = {t for t in features if t.startswith("upos=")}
        if len(row_pos) != 1:
            continue
        row_guarded = {t for t in features if t.split("=", 1)[0] in _GUARDED_FEATURE_KEYS}
        if not compatible(row_guarded, v_guarded):
            continue
        if supplied and not compatible(row_guarded, supplied):
            continue
        matched.append((row, features, indices))

    if not matched:
        return []
    if len({indices for _, _, indices in matched}) != 1:
        return []
    return [(row, {t for t in features if compatible({t}, v_features)}) for row, features, _ in matched]


def compatible(required: set[str], supplied: set[str]) -> bool:
    """No shared feature may conflict; unknown features cannot select a reading."""

    def values(tags: set[str]) -> dict[str, set[str]]:
        grouped: dict[str, set[str]] = {}
        for tag in tags:
            if "=" in tag:
                key, value = tag.split("=", 1)
                grouped.setdefault(key, set()).add(value)
        return grouped

    left, right = values(required), values(supplied)
    return all(left[key] & right[key] for key in left.keys() & right.keys())


def readings(
    form: str,
    *,
    supplied: set[str],
    lemma: str | None,
    vesum: list[dict],
    homonym: int | None = None,
) -> list[dict[str, Any]]:
    """Return each stress choice once, retaining every supporting form row."""
    from scripts.verification.stress import (
        _build_match,
        _load_override_data,
        _stress_positions_in_marked_string,
        _strip_stress,
        _verb_override_readings,
    )

    if homonym is not None and (isinstance(homonym, bool) or not isinstance(homonym, int) or homonym < 1):
        return []

    corrected: list[dict[str, Any]] = []
    if homonym is None:
        # The Atlas builder and its validator read ULIF here, not through verify_stress.
        corrected = _verb_override_readings(
            form, select_analyses(vesum, supplied, lemma), override_data=_load_override_data()
        )
        vesum = [v for v in vesum if not any(v in match["vesum_analyses"] for match in corrected)]

    with one_generation():  # every spelling is read from the same generation
        rows = ulif_stress_rows(form)
        if lemma or form != form.lower():
            for spelling in (form.lower(), form.title()):
                rows += [row for row in ulif_stress_rows(spelling) if row not in rows]
    selected_vesum = select_analyses(vesum, supplied, lemma)
    candidate_rows: list[tuple[dict, set[str], tuple[int, ...]]] = []
    selected: list[tuple[dict, set[str], list[dict]]] = []
    by_row_key: dict[Any, int] = {}
    strict_row_keys: set[Any] = set()
    for row in rows:
        indices = json.loads(row["stress_vowel_indices"])
        if not indices or any(i < 0 or i >= len(form) for i in indices):
            continue
        if homonym is not None and (type(row.get("homonym_index")) is not int or row["homonym_index"] != homonym):
            continue
        if lemma:
            bare = normalize_ulif_dictua_query(_strip_stress(lemma))
            if row["normalized_query"] != bare:
                continue
            if _stress_positions_in_marked_string(lemma)[1] and (
                _stress_positions_in_marked_string(lemma)[1]
                != _stress_positions_in_marked_string(row["canonical_headword"])[1]
            ):
                continue
        features = _features(row)
        candidate_rows.append((row, features, tuple(indices)))
        if supplied and not compatible(features, supplied):
            continue
        witnesses = joined_analyses(row, selected_vesum)
        if not witnesses:
            continue
        row_key = row.get("id", id(row))
        by_row_key[row_key] = len(selected)
        strict_row_keys.add(row_key)
        selected.append((row, features, list(witnesses)))

    if selected_vesum and candidate_rows:
        covered = [v for _, _, witnesses in selected for v in witnesses]
        for analysis in selected_vesum:
            if analysis in covered:
                continue
            fallback_rows = _guarded_same_lemma_candidates(candidate_rows, analysis, supplied)
            if not fallback_rows:
                continue
            covered.append(analysis)
            for row, fallback_features in fallback_rows:
                row_key = row.get("id", id(row))
                existing_idx = by_row_key.get(row_key)
                if existing_idx is not None:
                    existing_row, existing_features, existing_witnesses = selected[existing_idx]
                    if analysis not in existing_witnesses:
                        existing_witnesses.append(analysis)
                    merged_features = (
                        existing_features if row_key in strict_row_keys else existing_features & fallback_features
                    )
                    selected[existing_idx] = (existing_row, merged_features, existing_witnesses)
                else:
                    by_row_key[row_key] = len(selected)
                    selected.append((row, fallback_features, [analysis]))

    if homonym is not None and selected:
        matched_vesum: list[dict] = []
        for _, _, witnesses in selected:
            for witness in witnesses:
                if witness not in matched_vesum:
                    matched_vesum.append(witness)
        corrected = _verb_override_readings(form, matched_vesum, override_data=_load_override_data())
        if corrected:
            selected = [
                (row, features, remaining)
                for row, features, witnesses in selected
                if (remaining := [v for v in witnesses if not any(v in match["vesum_analyses"] for match in corrected)])
            ]

    # If a supplied case/number is represented, omit lemma-only rows, which
    # otherwise could reintroduce a stress rejected by the paradigm filter.
    grammatical = {t.split("=", 1)[0] for t in supplied} & {"Case", "Number", "Tense", "Person", "VerbForm"}
    if grammatical and any(not row["is_lemma"] for row, _, _ in selected):
        selected = [(row, features, witnesses) for row, features, witnesses in selected if not row["is_lemma"]]

    grouped: dict[tuple[int, ...], dict] = {}
    for row, features, witnesses in selected:
        indices = tuple(json.loads(row["stress_vowel_indices"]))
        match = grouped.get(indices)
        if match is None:
            match = _build_match(form, [i + 1 for i in indices], sorted(features), override_applied=False)
            match.update(
                source="ulif", evidence=[], grammatical_tags=[], vesum_analyses=[], dual_stress=False, variants=[]
            )
            grouped[indices] = match
        match["evidence"].append(
            {
                k: row[k]
                for k in (
                    "id",
                    "entry_id",
                    "entry_key",
                    "source_page_sha256",
                    "source_entry_fingerprint",
                    "grammatical_tags",
                )
            }
        )
        match["grammatical_tags"].append(json.loads(row["grammatical_tags"]))
        match["dual_stress"] |= bool(row["dual_stress_flag"])
        for witness in witnesses:
            if witness not in match["vesum_analyses"]:
                match["vesum_analyses"].append(witness)
        if row["dual_stress_flag"] and "-" not in form:
            match["variants"] = [form[: i + 1] + "\u0301" + form[i + 1 :] for i in indices]
        else:
            match["variants"] = [match["stressed_form"]]
    for match in grouped.values():
        if match["dual_stress"] and "-" not in form:
            from scripts.verification.teaching_stress import sourced_teaching_choice

            choice = sourced_teaching_choice(form, match["vowel_indices"])
            if choice:
                match.update(choice)
        witnesses = match["vesum_analyses"]
        match["vesum"] = witnesses[0] if len(witnesses) == 1 else None
    return [*corrected, *grouped.values()]
