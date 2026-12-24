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
from scripts.story_checks.page import Page

Ask = Callable[[str, dict[str, Any]], str]
FOUND = re.compile(r"^- \*\*(.+?)\*\* — FOUND", re.M)
MARKED_WRONG = re.compile(r"^- \*\*(.+?)\*\* — KNOWN_INVALID", re.M)
FROM_A_PLACE = re.compile(r"[сцз]ьк\w{1,3}\Z")
IN_A_TABLE = "is an inflected form of"  # the answer of query_ulif for «теліг», which stands under «теліга»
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


def ask_dictionaries(page: Page, ask: Ask) -> dict[str, Any]:
    """What VESUM and ULIF say. ``ask`` calls one tool of the Sources server and returns its text."""

    def known(forms: Iterable[str]) -> set[str]:
        """“львів” is known when VESUM has “Львів”."""
        spellings = [spelling for form in forms for spelling in (form, form.capitalize(), form.upper())]
        answers = (ask("verify_words", {"words": batch}) for batch in _batches(spellings, 500))
        return {form.lower() for answer in answers for form in FOUND.findall(answer)}

    def stresses(forms: Iterable[str]) -> dict[str, set[str]]:
        """What ULIF has. Where the server only guesses from another list, its ULIF entries decide."""
        found: dict[str, set[str]] = {}
        guessed = []
        for batch in _batches(forms, 200):
            for row in json.loads(ask("verify_stresses", {"words": batch}))["words"]:
                readings = {r["stressed_form"].lower() for r in row["readings"] if r["source"] == "ulif"}
                found.setdefault(row["input"].lower(), set()).update(readings)
                guessed += [] if readings else [row["input"]]
        for batch in _batches(guessed, 40):
            for record in json.loads(ask("query_ulif_records", {"words": batch, "detail": "compact"}))["records"]:
                for entry in record["entries"]:
                    printed = {entry["canonical_headword"], *(form["form_stressed"] for form in entry["forms"])}
                    same = {form.lower() for form in printed if form.replace(ACUTE, "") == record["word"]}
                    found.setdefault(record["word"].lower(), set()).update(same)
        return found

    small = _small_words(page)
    left = set(small) - known(small)
    compounds = {form: _parts(form) for form in left if "-" in form}
    pieces = known(piece for parts in compounds.values() for choice in parts for piece in choice)
    left -= {form for form, parts in compounds.items() if all(pieces & {*choice} for choice in parts)}
    in_ulif = {form for form, readings in stresses(left).items() if readings}
    in_ulif |= {form for form in left - in_ulif if IN_A_TABLE in ask("query_ulif", {"word": form})}
    wrong = {
        form for batch in _batches(left, 200) for form in MARKED_WRONG.findall(ask("inspect_words", {"words": batch}))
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
            faults.append(Fault(page, place, f"the stress of “{word}” is wrong; ULIF: {' or '.join(sources)}", word))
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
