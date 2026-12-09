"""Ambiguity by record, not by form.

One record whose matching forms share one stressed spelling is `resolved`,
with every matching form's tags: syncretic forms of an allowed lemma are not
a question (operator decision, 2026-09-21). Several records sharing one
stressed spelling are `stress_certain_identity_open`. Different stressed
spellings are `stress_open`, including one record whose syncretic forms
differ in stress, because the printed stress would otherwise be a guess.

The stressed spelling is copied from the word record (`stressed`,
`stress_source`), except directly after a preposition, where the record's
pinned ULIF paradigm decides (`PrepositionStress`). A `pending` candidate makes
the token `pending_stress` when no answer could avoid it (one record, or every
reading pending); when it competes with known stresses the token is
`stress_open` (blocking), and an answer that selects the pending reading fails
`pending_stress` in receipts.py. `verify_stress` only cross-checks
trie-sourced records; it never selects.
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from scripts.curriculum.evidence import registry
from scripts.curriculum.evidence.sources import row_digest
from scripts.lexicon.runner.ulif_dictua_parse import lookup_ulif_label

from . import codes
from .inputs import ResolverError
from .narrow import Candidate
from .tokenize import ACCENTS, lookup_form

AFTER_PREPOSITION = "ulif_after_preposition"


@dataclass(frozen=True)
class Reading:
    record_id: str
    stressed: str | None
    stress_source: str
    forms: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "record": self.record_id,
            "stressed": self.stressed,
            "stress_source": self.stress_source,
            "forms": list(self.forms),
        }


@dataclass(frozen=True)
class Decision:
    klass: str
    readings: tuple[Reading, ...]
    selected: dict[str, Any] | None
    message: str | None = None
    reports: tuple[dict[str, Any], ...] = field(default_factory=tuple)

    @property
    def record_ids(self) -> list[str]:
        return list(dict.fromkeys(reading.record_id for reading in self.readings))


def readings(candidates: list[Candidate]) -> tuple[Reading, ...]:
    """Group by (record, stressed spelling); record id order, then store form order."""
    grouped: dict[tuple[str, str | None], list[Candidate]] = {}
    for candidate in sorted(candidates, key=lambda c: registry.number(c.record_id)):
        stressed = None if candidate.form["stress_source"] == "pending" else candidate.form["stressed"]
        grouped.setdefault((candidate.record_id, stressed), []).append(candidate)
    out = []
    for (record_id, stressed), members in grouped.items():
        sources = sorted({m.form["stress_source"] for m in members})
        forms = tuple(dict.fromkeys(m.form["tags"] for m in members))
        out.append(Reading(record_id, stressed, "+".join(sources), forms))
    return tuple(out)


def decide(candidates: list[Candidate], *, label: str, spelling: str) -> Decision:
    grouped = readings(candidates)
    records = list(dict.fromkeys(r.record_id for r in grouped))
    if len(records) > codes.MAX_RECORDS or len(grouped) > codes.MAX_RECORDS:
        return Decision(
            codes.TOO_MANY_CANDIDATES,
            grouped,
            None,
            f"{len(records)} records ({len(grouped)} readings) compete for {spelling!r}; the allowlist of "
            f"{label} is too permissive for that spelling",
        )
    pending = [r for r in grouped if r.stressed is None]
    if pending:
        detail = (
            f"stress is pending for {', '.join(r.record_id for r in pending)} ({spelling!r}): the word store has "
            "none, or ULIF stresses the preposition before it"
        )
        # No answer can make a pending stress printable: fail now, before any paid question.
        if len(records) == 1 or len(pending) == len(grouped):
            return Decision(codes.PENDING_STRESS, grouped, None, detail)
        # An unknown stress competes with known ones: blocking; selecting a pending reading fails later.
        return Decision(codes.STRESS_OPEN, grouped, None, detail)
    stressed = {r.stressed for r in grouped}
    if len(grouped) == 1:
        only = grouped[0]
        return Decision(
            codes.RESOLVED,
            grouped,
            {"record": only.record_id, "forms": list(only.forms), "stressed": only.stressed},
        )
    if len(stressed) == 1:
        return Decision(codes.STRESS_CERTAIN_IDENTITY_OPEN, grouped, None)
    return Decision(codes.STRESS_OPEN, grouped, None)


class StressCrossCheck:
    """Compare trie-sourced record stress with the oracle today; report differences."""

    def __init__(self, sources: Any):
        self.sources = sources
        self._cache: dict[tuple[str, str], dict[str, Any]] = {}

    def __call__(self, candidates: list[Candidate]) -> list[dict[str, Any]]:
        reports = []
        for candidate in candidates:
            form = candidate.form
            if form["stress_source"] != "trie":
                continue
            key = (form["form"], form["tags"])
            if key not in self._cache:
                self._cache[key] = self.sources.stress_for_form(*key).raw
            raw = self._cache[key]
            matches = raw.get("matches") or []
            today = [m.get("stressed_form") for m in matches]
            if raw.get("status") == "ok" and today == [form["stressed"]]:
                continue
            reports.append(
                {
                    "code": codes.SOURCE_CHANGED,
                    "record": candidate.record_id,
                    "form": form["form"],
                    "tags": form["tags"],
                    "stored": form["stressed"],
                    "oracle_status": raw.get("status"),
                    "oracle": today,
                }
            )
        return reports


def _bare(text: str) -> str:
    return lookup_form("".join(ch for ch in unicodedata.normalize("NFD", text) if ch not in ACCENTS))


class PrepositionStress:
    """The stress a form takes directly after a preposition, from its record's pinned ULIF paradigm.

    ULIF prints the variant beside the bare form in one case row (`родовий: мене́, до ме́не`;
    `знахідний: себе́, на се́бе`). A variant stressed on the form holds in that case after any preposition
    (СУМ-20: `тебе́ (з прийм. від те́бе, до те́бе і т. ін.)`; Oho! A1 p. 41: `у ме́не`). A variant printed in one
    case row only, and no other row of that spelling, holds for every case of the spelling: the dictionary
    prints it once where the cases do not differ (Oho! A1 p. 119 prints `мене́` vs `про ме́не` in the
    accusative). A variant stressed on the preposition (`до́ себе`) holds after that preposition only, and
    there the form's stress is pending: a preposition's stress is never printed, and the record's stress would
    contradict the dictionary. A record without a pinned ULIF entry keeps its stress. A pinned entry that no
    longer reads back with its pinned digest stops the run.
    """

    def __init__(self, sources: Any):
        self.sources = sources
        self._cache: dict[str, dict[str, dict[str, tuple[str, str | None]]]] = {}

    def variants(self, record: dict[str, Any]) -> dict[str, dict[str, tuple[str, str | None]]]:
        """Bare spelling -> {VESUM case tag: (ULIF's preposition, the form's stressed spelling or None)}."""
        pin = record.get("ulif")
        if not isinstance(pin, dict) or pin.get("source") != "ulif":
            return {}
        if record["id"] not in self._cache:
            group: list[dict[str, Any]] = next(iter(self.sources.ulif_entries([record["lemma"]]).raw.values()), [])
            entry = next(
                (
                    e
                    for e in group
                    if [e.get("canonical_headword") or record["lemma"], e["homonym_index"]] == pin["key"]
                ),
                None,
            )
            if entry is None or row_digest(entry) != pin["row_sha256"]:
                raise ResolverError(
                    codes.SOURCE_UNAVAILABLE,
                    f"the ULIF entry {pin['key']} pinned by {record['id']} no longer reads back with its pinned "
                    "row_sha256; rebuild the word store before printing stress after a preposition",
                )
            found: dict[str, dict[str, tuple[str, str | None]]] = {}
            for section in entry.get("sections") or []:
                if section.get("kind") != "paradigm":
                    continue
                for row in json.loads(section["payload_json"]).get("rows") or []:
                    label = lookup_ulif_label(row[0]) if row else None
                    if label is None or label.role != "case":
                        continue
                    for cell in row[1:]:
                        items = [item.strip() for item in cell.split(",")]
                        bare = {_bare(item) for item in items if len(item.split()) == 1}
                        for item in items:
                            words = item.split()
                            # `на/у мені́` names the locative's prepositions; it is not a variant of a bare form.
                            if len(words) != 2 or "/" in words[0] or _bare(words[1]) not in bare:
                                continue
                            stressed = lookup_form(words[1]) if any(ch in ACCENTS for ch in words[1]) else None
                            for tag in label.tags:
                                found.setdefault(_bare(words[1]), {})[tag] = (_bare(words[0]).lower(), stressed)
            self._cache[record["id"]] = found
        return self._cache[record["id"]]

    def __call__(self, candidates: list[Candidate], preposition: str) -> list[Candidate]:
        out = []
        for candidate in candidates:
            by_case = self.variants(candidate.record).get(_bare(candidate.form["form"]), {})
            cases = [tag for tag in candidate.form["tags"].split(":") if tag in by_case]
            variant = by_case[cases[0]] if cases else next(iter(by_case.values())) if len(by_case) == 1 else None
            if variant is None or (variant[1] is None and variant[0] != _bare(preposition).lower()):
                out.append(candidate)
                continue
            form = {key: value for key, value in candidate.form.items() if key != "stressed"}
            if variant[1] is None:
                form["stress_source"] = "pending"
            else:
                form.update(stressed=variant[1], stress_source=AFTER_PREPOSITION)
            out.append(Candidate(candidate.record_id, candidate.record, form))
        return out
