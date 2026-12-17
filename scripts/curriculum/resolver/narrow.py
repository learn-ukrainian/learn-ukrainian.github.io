"""Deterministic narrowing, and only this.

(1) Candidates are the learner-usable `(record, form)` pairs of the allowlist
whose plain form spells the token, under the case rules below. (2) No
candidate is `lemma_outside_state`; the token's VESUM analyses go into the
stream so the message names the lemma the lesson needs. (3) The features
common to all candidates are recorded through `TagMapper`.

Nothing from neighbouring tokens is used. Tags cannot prove agreement or a
governed case (a preposition's VESUM tag is `prep` only), so this module does
not try.

Case rules: a lower-case token matches lower-case forms. A capitalised
sentence-initial token matches lower-case forms (first letter lowered) and
the forms of capitalised-lemma records. A capitalised token elsewhere matches
capitalised-lemma records only.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Any

from scripts.curriculum.evidence import codes as evidence_codes
from scripts.curriculum.evidence import formulas, tags
from scripts.curriculum.evidence.word_records import is_formula

from .inputs import Allowlist
from .tokenize import Token, lookup_form

# VESUM supplies rare plural accusative rows for these spellings. The checked
# ULIF paradigms (брат #1 and сестра́ #2) give браті́в and се́сте́р in that slot.
# Bind the exclusions to those exact ULIF rows so a changed paradigm is checked anew.
_RARE_ACCUSATIVE_ULIF_PINS = {
    ("брат", "брати"): "70754b2155cda0f417c527d10fde1c865af99f482c3c626842ebf38b9f850878",
    ("сестра", "сестри"): "c977f5cb6a0eaafc6ae220c4620a1b653858db7f1ee496dec8567dacdf5abe87",
}


@dataclass(frozen=True)
class Candidate:
    record_id: str
    record: dict[str, Any]
    form: dict[str, Any]


@dataclass(frozen=True)
class FormulaPart:
    lookup: str
    capitalised_part: bool
    capitalised_lemma: bool
    usable: tuple[Candidate, ...]
    marked: tuple[Candidate, ...]


@dataclass(frozen=True)
class FormulaEntry:
    record_id: str
    parts: tuple[FormulaPart, ...]


def learner_usable(form: dict[str, Any]) -> bool:
    markers = {m["marker"] if isinstance(m, dict) else m for m in form.get("markers") or []}
    return form.get("learner") is True and not markers & evidence_codes.EXCLUDING_MARKERS


def _candidate_usable(record: dict[str, Any], form: dict[str, Any]) -> bool:
    if not learner_usable(form):
        return False
    if form.get("stress_source") != "pending" or form.get("tags") != "noun:anim:p:v_zna:rare":
        return True
    checked_pin = _RARE_ACCUSATIVE_ULIF_PINS.get((str(record.get("lemma", "")), form["form"]))
    pin = record.get("ulif")
    return not (
        checked_pin is not None
        and isinstance(pin, dict)
        and pin.get("source") == "ulif"
        and pin.get("row_sha256") == checked_pin
    )


def capitalised_lemma(record: dict[str, Any]) -> bool:
    return str(record.get("lemma", ""))[:1].isupper()


def lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]


def display_spellings(spelling: str) -> list[str]:
    """The spellings VESUM is asked for an about lesson's display term (writer contract §2a).

    The word, and each part of a hyphenated compound, as spelled and, when capitalised (a sentence start, a title
    such as «Пересопницьке Євангеліє», a name), with its first letter lowered."""
    keys: list[str] = []
    parts = spelling.split("-")
    for part in (spelling, *(parts if len(parts) > 1 else ())):
        if part:
            keys.append(part)
            if part[:1].isupper():
                keys.append(lower_first(part))
    return list(dict.fromkeys(keys))


def display_attested(spelling: str, listed: Collection[str]) -> bool:
    """Whether VESUM attests a display term, given the spellings VESUM lists (`listed`).

    A spelling is attested as written or, when capitalised, with its first letter lowered; a lower-case spelling
    never borrows a capitalised entry (русь is not Русь). A hyphenated compound is attested whole or by every part."""

    def hit(part: str) -> bool:
        return bool(part) and (part in listed or (part[:1].isupper() and lower_first(part) in listed))

    parts = spelling.split("-")
    return hit(spelling) or (len(parts) > 1 and all(hit(part) for part in parts))


class FormIndex:
    """Plain form -> candidates, in record id order then store form order."""

    def __init__(self, allowlist: Allowlist):
        self.usable: dict[str, list[Candidate]] = {}
        self.marked: dict[str, list[Candidate]] = {}
        compiled_formulas: list[FormulaEntry] = []
        for record_id, record in allowlist.records.items():
            if is_formula(record):
                entry = self._compile_formula(record_id, record, allowlist)
                if entry is not None:
                    compiled_formulas.append(entry)
                continue
            for form in record.get("forms") or []:
                target = self.usable if _candidate_usable(record, form) else self.marked
                target.setdefault(lookup_form(form["form"]), []).append(Candidate(record_id, record, form))
        self.formulas: tuple[FormulaEntry, ...] = tuple(compiled_formulas)

    @staticmethod
    def _compile_formula(record_id: str, record: dict[str, Any], allowlist: Allowlist) -> FormulaEntry | None:
        text = record.get("text")
        parts = record.get("parts")
        if not isinstance(text, str) or not isinstance(parts, list) or not parts:
            return None
        try:
            run = formulas.tokens(text)
        except ValueError:
            return None
        if len(run) != len(parts) or any(
            not isinstance(part, dict) or not isinstance(part.get("form"), str) or not isinstance(part.get("word"), str)
            for part in parts
        ):
            return None
        if [tok.text for tok in run] != [part["form"] for part in parts]:
            return None
        compiled_parts: list[FormulaPart] = []
        for tok, part in zip(run, parts, strict=True):
            part_rec = allowlist.formula_parts.get(part["word"]) or allowlist.records.get(part["word"])
            if part_rec is None or is_formula(part_rec):
                return None
            cap_lemma = capitalised_lemma(part_rec)
            expected_lookup = tok.lookup if cap_lemma else (lower_first(tok.lookup) if tok.capitalised else tok.lookup)
            usable_cands: list[Candidate] = []
            marked_cands: list[Candidate] = []
            for form in part_rec.get("forms") or []:
                if lookup_form(form["form"]) == expected_lookup:
                    cand = Candidate(record_id, part_rec, form)
                    (usable_cands if _candidate_usable(part_rec, form) else marked_cands).append(cand)
            compiled_parts.append(
                FormulaPart(
                    lookup=expected_lookup,
                    capitalised_part=tok.capitalised,
                    capitalised_lemma=cap_lemma,
                    usable=tuple(usable_cands),
                    marked=tuple(marked_cands),
                )
            )
        return FormulaEntry(record_id, tuple(compiled_parts))

    @staticmethod
    def _part_matches_token(part: FormulaPart, token: Token, *, is_first: bool) -> bool:
        if not token.capitalised:
            return not part.capitalised_lemma and token.lookup == part.lookup
        if part.capitalised_lemma:
            return token.lookup == part.lookup
        if token.sentence_initial or (is_first and part.capitalised_part):
            return lower_first(token.lookup) == part.lookup
        return False

    def formula_matches(
        self,
        unit_text: str,
        tokens: Sequence[Token | None],
        *,
        record_id: str | None = None,
    ) -> tuple[dict[int, list[Candidate]], dict[int, list[Candidate]], set[int]]:
        """Match intact allowlisted formula spans against a unit's lookup tokens.

        Returns ``(usable_by_pos, marked_by_pos, multiword_positions)`` so multi-word
        formulas resolve intact without leaking bare parts or colliding with lexical records.
        """
        usable_by_pos: dict[int, list[Candidate]] = {}
        marked_by_pos: dict[int, list[Candidate]] = {}
        multiword_positions: set[int] = set()
        if not self.formulas or not tokens:
            return usable_by_pos, marked_by_pos, multiword_positions
        total = len(tokens)
        for formula in self.formulas:
            if record_id is not None and formula.record_id != record_id:
                continue
            length = len(formula.parts)
            if length > total:
                continue
            for start in range(total - length + 1):
                window = [tok for tok in tokens[start : start + length] if tok is not None]
                if len(window) != length:
                    continue
                if any(
                    not (gap := unit_text[window[j].end : window[j + 1].start]) or not all(ch.isspace() for ch in gap)
                    for j in range(length - 1)
                ):
                    continue
                if not all(
                    self._part_matches_token(formula.parts[j], window[j], is_first=(j == 0))
                    for j in range(length)
                ):
                    continue
                for j, part in enumerate(formula.parts):
                    pos = start + j
                    if part.usable:
                        usable_by_pos.setdefault(pos, []).extend(part.usable)
                    if part.marked:
                        marked_by_pos.setdefault(pos, []).extend(part.marked)
                    if length > 1:
                        multiword_positions.add(pos)
        return usable_by_pos, marked_by_pos, multiword_positions

    @staticmethod
    def _select(pool: dict[str, list[Candidate]], token: Token) -> list[Candidate]:
        if not token.capitalised:
            return [c for c in pool.get(token.lookup, []) if not capitalised_lemma(c.record)]
        found = [c for c in pool.get(token.lookup, []) if capitalised_lemma(c.record)]
        if token.sentence_initial:
            lowered = lower_first(token.lookup)
            found = [c for c in pool.get(lowered, []) if not capitalised_lemma(c.record)] + found
        return found

    def candidates(self, token: Token) -> list[Candidate]:
        return self._select(self.usable, token)

    def marked_candidates(self, token: Token) -> list[Candidate]:
        return self._select(self.marked, token)

    def capitalised_match(self, token: Token) -> bool:
        return any(capitalised_lemma(c.record) for c in self.usable.get(token.lookup, []))


def lookup_keys(token: Token) -> list[str]:
    """The spellings a VESUM analysis of this token is looked up under (for failure messages)."""
    keys = [token.lookup]
    if token.capitalised and token.sentence_initial:
        keys.append(lower_first(token.lookup))
    if token.hyphenated:
        keys.extend(part for part in token.parts if part)
        if token.capitalised and token.sentence_initial:
            keys.append(lower_first(token.parts[0]))
    return list(dict.fromkeys(keys))


def common_features(candidates: list[Candidate], mapper: tags.TagMapper) -> list[str]:
    feature_sets = [set(mapper(c.form["tags"])) for c in candidates]
    if not feature_sets:
        return []
    return sorted(set.intersection(*feature_sets))
