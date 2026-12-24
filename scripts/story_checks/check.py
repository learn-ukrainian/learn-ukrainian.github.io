"""The rules for the Ukrainian of a life or a history lesson, and the questions to the dictionaries.

CI has no dictionaries. The author asks them once for each text; the answer is kept as a receipt that is void when the
text changes (as for A1, scripts/a1_course/ukrainian.py). The receipt holds only what the dictionaries did not simply
confirm, so it stays small enough to read in a review.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from scripts.a1_course.page import ACUTE, plain
from scripts.a1_course.ukrainian import either, words
from scripts.lexicon.source_heteronyms import LookupUnavailable
from scripts.story_checks.page import Page

Ask = Callable[[str, dict[str, Any]], str]
ROW = re.compile(r"^- \*\*(.+?)\*\* — (\w+)", re.M)
FROM_A_PLACE = re.compile(r"[сцз]ьк\w{1,3}\Z")
LOOKED = ("ok", "ambiguous", "not_found", "site_has_no_table")  # every other answer of ULIF: it could not look
ACCEPT = "If a word or a stress is right, add it with its source to site/src/data/language-checks/accepted.json"


@dataclass(frozen=True)
class Fault:
    page: Page
    place: str
    reason: str
    word: str = ""

    def __str__(self) -> str:
        line = self.page.line_of(self.word) if self.word else 0
        return f"{self.page.path}{f':{line}' if line else ''}: {self.place}: {self.reason}"


def _small_words(page: Page) -> dict[str, str]:
    """Each word that starts with a small letter, with its first place. A word with a capital may be a name."""
    found: dict[str, str] = {}
    for line in page.lines:
        for word in words(line.text):
            if word[0].islower():
                found.setdefault(plain(word), line.place)
    return found


def _card_words(page: Page) -> dict[str, str]:
    """Each word with a stress mark on a card, as printed, with its place."""
    return {word: card.place for card in reversed(page.cards) for word in words(card.text) if ACUTE in word}


def _parts(form: str) -> list[list[str]]:
    """What must be known for each part of a compound: «литовсько-польський» is «литовський» and «польський»."""
    *first, last = form.split("-")
    return [[part, part[:-1] + "ий", part[:-1] + "ій"] if part.endswith("о") else [part] for part in first] + [[last]]


def _batches(items: Iterable[str], size: int) -> list[list[str]]:
    listed = sorted(set(items))
    return [listed[start : start + size] for start in range(0, len(listed), size)]


def _from_a_place(form: str, fact: dict[str, bool]) -> bool:
    """«добжинський», «тарнівський»: adjectives from places that no dictionary lists. Each one so far was right."""
    return bool(FROM_A_PLACE.search(form)) and not fact["ULIF"] and not fact["marked wrong"]


def _answered(answer: str, asked: list[str], sign: str) -> set[str]:
    """The words whose row has the sign. VESUM answers each word; without a row it could not look."""
    rows = dict(ROW.findall(answer))
    if missing := set(asked) - {word for word, status in rows.items() if status != "UNAVAILABLE"}:
        raise LookupUnavailable(f"no answer for “{min(missing)}”: {answer[:200]}")
    return {word for word, status in rows.items() if status == sign}


def _ulif_forms(reading: dict[str, Any]) -> set[str]:
    """A reading that several lists share names only one of them; the others stand below it. An override is our sourced
    correction of ULIF (scripts/data/stress_overrides.yaml), so it stands in its place."""
    own = {reading["stressed_form"].lower()} if reading["source"] in ("ulif", "override") else set()
    return own.union(*map(_ulif_forms, reading.get("supporting_readings", ())))


def _corrected_verbs(reading: dict[str, Any]) -> set[str]:
    """The verbs whose table in ULIF is wrong and corrected by this reading."""
    corrects = any("corrects" in evidence for evidence in reading.get("evidence", ()))
    own = {analysis["lemma"] for analysis in reading["vesum_analyses"]} if corrects else set()
    return own.union(*map(_corrected_verbs, reading.get("supporting_readings", ())))


def _printed(entry: dict[str, Any]) -> set[str]:
    """The headword of an entry and the forms in its table. The server also lists the forms, but not for each entry."""
    if entry["sections_state"] != "complete":
        raise LookupUnavailable(f"ULIF could not read “{entry['canonical_headword']}”: {entry['sections_state']}")
    rows = [row for table in entry["sections"].get("paradigm", ()) for row in table["rows"]]
    return {entry["canonical_headword"], *(word for row in rows for cell in row for word in words(cell))}


def ask_dictionaries(page: Page, ask: Ask) -> dict[str, Any]:
    """What VESUM and ULIF say. ``ask`` calls one tool of the Sources server and returns its text."""

    def known(forms: Iterable[str]) -> set[str]:
        """“львів” is known when VESUM has “Львів”."""
        spellings = [spelling for form in forms for spelling in (form, form.capitalize(), form.upper())]
        batches = _batches(spellings, 500)
        found = [_answered(ask("verify_words", {"words": batch}), batch, "FOUND") for batch in batches]
        return {form.lower() for forms in found for form in forms}

    def entries(asked: Iterable[str]) -> Iterable[tuple[str, dict[str, Any]]]:
        """The entries of ULIF whose headword is spelt like a word, each with that word."""
        for batch in _batches(asked, 40):
            answer = json.loads(ask("query_ulif_records", {"words": batch, "detail": "compact"}))
            for record in answer["records"]:
                if answer["local_copy"]["complete"] is not True or record["status"] not in ("ok", "not_found"):
                    raise LookupUnavailable(f"ULIF could not look up “{record['word']}”: {record['status']}")
                yield from ((record["word"], entry) for entry in record["entries"])

    def stresses(forms: Iterable[str]) -> dict[str, set[str]]:
        """What ULIF has, in its entries and in their tables. The server also answers from other lists; those do not count."""
        forms = set(forms)
        found: dict[str, set[str]] = {form.lower(): set() for form in forms}
        corrected: set[str] = set()
        for batch in _batches(forms, 200):
            answer = json.loads(ask("verify_stresses", {"words": batch}))
            if answer["source"]["ulif"]["build"]["state"] != "complete":
                raise LookupUnavailable("the local copy of ULIF is not complete")
            for row in answer["words"]:
                found[row["input"].lower()].update(*map(_ulif_forms, row["readings"]))
                corrected.update(*map(_corrected_verbs, row["readings"]))
        for word, entry in entries(form for form in forms if form.lower() not in corrected):
            found[word.lower()].update(form.lower() for form in _printed(entry) if form.replace(ACUTE, "") == word)
        for form in sorted(form for form in forms if not found[form.lower()]):
            # «теліг» is no headword; it stands in the table of «теліга».
            answer = json.loads(ask("query_ulif", {"word": form, "sections": ["paradigm"]}))
            if answer["status"] not in LOOKED:
                raise LookupUnavailable(f"ULIF could not look up “{form}”: {answer['status']}")
            if owners := {row["entry_id"]: row["canonical_headword"] for row in answer.get("inflected_form_of", ())}:
                heads = {head.replace(ACUTE, "") for head in owners.values()}
                printed = {word.lower() for _, e in entries(heads) if e["entry_id"] in owners for word in _printed(e)}
                found[form.lower()] = {word for word in printed if plain(word) == form.lower()}
                if not found[form.lower()]:
                    raise LookupUnavailable(f"ULIF has “{form}”, but not in the table of {', '.join(owners.values())}")
        return found

    small = _small_words(page)
    left = set(small) - known(small)
    compounds = {form: _parts(form) for form in left if "-" in form}
    pieces = known(piece for parts in compounds.values() for choice in parts for piece in choice)
    left -= {form for form, parts in compounds.items() if all(pieces & {*choice} for choice in parts)}
    in_ulif = {form for form, readings in stresses(left).items() if readings}
    wrong = {
        form
        for batch in _batches(left, 200)
        for form in _answered(ask("inspect_words", {"words": batch}), batch, "KNOWN_INVALID")
    }
    cards = {word.replace(ACUTE, "") for word in _card_words(page)}
    # A name is asked as a name: “франка” is a coin, “Франка” is a poet.
    on_cards = stresses(cards | {plain(word) for word in cards})
    return {
        "sha256": page.digest(),
        "not in VESUM": {form: {"ULIF": form in in_ulif, "marked wrong": form in wrong} for form in sorted(left)},
        "stress": {
            form: sorted(printed for printed in on_cards.get(form, ()) if ACUTE in printed)
            for form in sorted({plain(word) for word in cards})
        },
    }


def page_faults(page: Page, receipt: dict[str, Any] | None, accepted: dict[str, dict[str, str]]) -> list[Fault]:
    if not receipt or receipt["sha256"] != page.digest():
        state = "is old: the text changed after it" if receipt else "is missing or cannot be read"
        command = f".venv/bin/python -m scripts.story_checks {page.name} --receipts"
        return [Fault(page, "receipt", f"the dictionary receipt {state}; run {command}")]
    faults, places = [], _small_words(page)
    for form, fact in receipt["not in VESUM"].items():
        if fact["ULIF"] or form in accepted["words"] or _from_a_place(form, fact):
            continue
        says = "VESUM marks “{}” as wrong" if fact["marked wrong"] else "no dictionary has “{}”"
        reason = f"{says.format(form)}; correct it, or put it in «…» if it is quoted"
        faults.append(Fault(page, places[form], reason, form))
    for word, place in _card_words(page).items():
        sources = receipt["stress"][plain(word)]
        if (
            sources
            and word.lower() not in {form for source in sources for form in either(source)}
            and word.lower() not in accepted["stress"]
        ):
            faults.append(Fault(page, place, f"the stress of “{word}” is wrong; ULIF, with our corrections: {' or '.join(sources)}", word))
    return faults


def doubts(page: Page, receipt: dict[str, Any], accepted: dict[str, dict[str, str]], ask: Ask) -> list[Fault]:
    """What a person should look at. On the first 35 pages most of these were right, so none of them is a fault."""
    places = _small_words(page)
    found = [
        Fault(page, places[form], f"VESUM marks “{form}” as wrong, ULIF has it")
        for form, fact in receipt["not in VESUM"].items()
        if fact["marked wrong"] and fact["ULIF"] and form not in accepted["words"]
    ]
    found += [
        Fault(page, places[form], f"no dictionary has “{form}”; is it an adjective from a place?")
        for form, fact in receipt["not in VESUM"].items()
        if form not in accepted["words"] and _from_a_place(form, fact)
    ]
    found += [
        Fault(page, place, f"no dictionary gives the stress of “{word}”")
        for word, place in _card_words(page).items()
        if not receipt["stress"][plain(word)] and word.lower() not in accepted["stress"]
    ]
    for start in range(0, len(page.lines), 200):
        part = page.lines[start : start + 200]
        items = [{"id": number, "text": line.text.replace(ACUTE, "")} for number, line in enumerate(part)]
        answer = json.loads(ask("check_text", {"items": items, "checks": ["russian_shadow", "ua_gec"]}))
        if "problems" not in answer:
            raise ValueError(answer.get("error", "check_text gave no answer"))
        for problem in answer["problems"]:
            better = problem["detail"].get("ukrainian_alternative") if isinstance(problem["detail"], dict) else None
            advice = f"; perhaps “{better}”" if better else ""
            place = part[problem["locations"][0][0]].place
            found.append(Fault(page, place, f"“{problem['form']}” may be a Russianism{advice}"))
    return found
