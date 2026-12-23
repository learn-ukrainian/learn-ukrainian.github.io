"""Ukrainian of an A1 lesson: every form in VESUM, every stress where ULIF puts it, no proven Russianism, and only
words the word table has given the learner.

The dictionaries are not in CI. They are read once for each text, and what they say is kept as a receipt beside the
lesson. The receipt holds facts, not a verdict: the rules run on it in CI, and it is void when the Ukrainian changes.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from typing import Any

from scripts.a1_course.page import ACUTE, CYRILLIC, Fault, Page, plain

WORD = re.compile("[А-Яа-яЄєІіЇїҐґ\u0301’'-]+")
VOWEL = re.compile("[аеєиіїоуюя]", re.I)
GAP = re.compile(r"\S*_\S*")  # a word with a gap is not a word yet
NOT_UKRAINIAN = re.compile("[A-Za-zÀ-žЁёЪъЫыЭэ“”]+")
NAME = re.compile(r":prop\b")


def phrases(page: Page) -> list[tuple[str, str]]:
    """Each piece of Ukrainian on the page with its place, without English around it and without gaps."""
    found: dict[str, str] = {}
    for line in page.lines:
        for piece in NOT_UKRAINIAN.split(GAP.sub(" ", line.text)):
            if CYRILLIC.search(piece):
                found.setdefault(piece.strip(), line.place)
    return list(found.items())


def words(text: str) -> list[str]:
    """The words of a text; single letters are left out, they are shown as letters."""
    found = (word.strip("'’-") for word in WORD.findall(text))
    return [word for word in found if len(plain(word)) > 1]


def page_words(page: Page) -> dict[str, str]:
    """Each word as it is printed, with its first place. “ТА” of the sign “ТАКСІ” is a piece of a word, not a word."""
    places: dict[str, str] = {}
    for text, place in phrases(page):
        for word in words(text):
            places.setdefault(word, place)
    signs = [word for word in places if word.isupper()]
    return {w: p for w, p in places.items() if not any(sign != w and sign.startswith(w) for sign in signs)}


def digest(page: Page) -> str:
    return hashlib.sha256("\n".join(sorted(text for text, _ in phrases(page))).encode()).hexdigest()


def ask_dictionaries(page: Page) -> dict[str, Any]:
    """What VESUM, ULIF and the calque lists say about the lesson. Needs the local dictionaries."""
    from scripts.verification.check_text import check_text
    from scripts.verification.stress import verify_stresses
    from scripts.verification.vesum import verify_words

    texts, places = zip(*phrases(page), strict=True)
    forms = sorted({plain(word) for text in texts for word in words(text)})
    vesum = verify_words([spelling for form in forms for spelling in (form, form.capitalize(), form.upper())])
    stresses: dict[str, list[str]] = {}
    for start in range(0, len(forms), 500):
        for row in verify_stresses(forms[start : start + 500])["words"]:
            stresses[row["input"]] = sorted({reading["stressed_form"].lower() for reading in row["readings"]})
    facts: dict[str, Any] = {"sha256": digest(page), "words": {}, "russianisms": []}
    for form in forms:
        analyses = [row for spelling in (form, form.capitalize(), form.upper()) for row in vesum.get(spelling) or []]
        fact: dict[str, Any] = {"lemmas": sorted({row["lemma"] for row in analyses}), "stress": stresses.get(form, [])}
        if any(NAME.search(row["tags"]) for row in analyses):
            fact["name"] = True
        facts["words"][form] = fact
    for start in range(0, len(texts), 200):
        items = [{"id": n, "text": text.replace(ACUTE, "")} for n, text in enumerate(texts[start : start + 200])]
        answer = check_text(items=items, checks=["russian_shadow", "ua_gec"])
        if answer.get("status") == "error":
            raise ValueError(answer["error"])
        for problem in answer["problems"]:
            place = places[start + problem["locations"][0][0]]
            facts["russianisms"].append({"form": problem["form"], "place": place})
    return facts


Found = Iterable[tuple[str, str]]


def _either(stressed: str) -> set[str]:
    """ULIF writes “алфа́ві́т” when both stresses are right, so each one alone is right too."""
    marks = [place for place, letter in enumerate(stressed) if letter == ACUTE]
    return {stressed} | {plain(stressed[:place]) + ACUTE + plain(stressed[place:]) for place in marks}


def _stress_faults(places: dict[str, str], facts: dict[str, Any], table: list[dict]) -> Found:
    """The word table counts as a dictionary here: each of its stresses has a source."""
    marked = {plain(word) for word in places if ACUTE in word}
    in_table = {plain(entry["stressed"]): entry["stressed"].lower() for entry in table if ACUTE in entry["stressed"]}
    for word, place in places.items():
        sources = [*facts["words"][plain(word)]["stress"], *filter(None, [in_table.get(plain(word))])]
        allowed = {form for stressed in sources for form in _either(stressed)}
        if word.count(ACUTE) > 1 and word.lower() not in allowed:
            yield place, f"“{word}” has two stress marks"
        elif len(VOWEL.findall(word)) > 1 and plain(word) not in marked and allowed:
            yield place, f"“{word}” never has a stress mark in the lesson"
        elif ACUTE in word and not allowed:
            yield place, f"no dictionary gives the stress of “{word}”"
        elif ACUTE in word and word.lower() not in allowed:
            yield place, f"the stress of “{word}” is wrong: {' or '.join(sources)}"


def _table_faults(page: Page, places: dict[str, str], facts: dict[str, Any], row: dict, table: list[dict]) -> Found:
    def lemmas(text: str) -> set[str]:
        return {
            plain(x) for word in words(text) for x in [word, *facts["words"].get(plain(word), {}).get("lemmas", [])]
        }

    taught: dict[str, int] = {}
    for entry in sorted(table, key=lambda entry: -entry["lesson"]):
        forms = " ".join([entry["word"], entry["also"].replace(",", ""), entry["lemma"]])
        taught |= dict.fromkeys(plain(forms).split(), entry["lesson"])
    cards = [card for part in page.components if part.name == "LetterGrid" for card in part.props["letters"]]
    shown = [*page.meanings, *(card["key_word"] for card in cards if card.get("note"))]
    presented = {lemma for text in shown for lemma in lemmas(text)} if row["kind"] == "lesson" else set()
    small = {plain(word) for word in places if word[0].islower()}
    for word, place in places.items():
        fact, known = facts["words"][plain(word)], lemmas(word)
        is_name = fact.get("name") and plain(word) not in small  # “Роман” is a man, “роман” is a novel
        lesson = min((taught[lemma] for lemma in known if lemma in taught), default=None)
        if not fact["lemmas"] or is_name or known & presented:
            continue
        if lesson is None or lesson > page.lesson:
            when = f"comes in lesson {lesson}" if lesson else "is not in the word table"
            yield place, f"“{plain(word)}” {when}, and the lesson does not present it as new"
    met = {lemma for word in places for lemma in lemmas(word)}
    printed = {word.lower() for word in places if ACUTE in word}
    in_table = {entry["stressed"].lower() for entry in table}
    for entry in table:
        if (
            entry["lesson"] == page.lesson
            and len(entry["word"]) > 1
            and not ({*plain(entry["word"]).split()} <= met or plain(entry["lemma"]) in met)
        ):
            yield "word table", f"“{entry['word']}” is new in this lesson by the table, but it is not on the page"
        stressed = entry["stressed"].lower()
        other = [word for word in printed if plain(word) == plain(stressed) and word not in in_table]
        if entry["lesson"] <= page.lesson and other and stressed.count(ACUTE) == 1:
            yield "word table", f"“{other[0]}” is “{stressed}” in the table"


def doubts(page: Page, facts: dict[str, Any], table: list[dict]) -> list[str]:
    """Words whose stress no dictionary has, or depends on the meaning and is not settled by the word table: a person
    looks at these."""
    settled = {entry["stressed"].lower() for entry in table}
    printed = {word.lower() for word in page_words(page) if ACUTE in word}
    unknown = [word for word in page_words(page)
               if ACUTE not in word and len(VOWEL.findall(word)) > 1 and not facts["words"][plain(word)]["stress"]]  # fmt: skip
    return [f"no dictionary has the stress of “{word}”" for word in unknown] + [f"“{word}” can also be “{other}”" for word in sorted(printed - settled)
            for other in facts["words"][plain(word)]["stress"] if word not in _either(other)]  # fmt: skip


def ukrainian_faults(page: Page, facts: dict[str, Any] | None, row: dict, table: list[dict]) -> list[Fault]:
    """``row`` is the lesson in lessons.tsv, ``table`` the rows of words.tsv."""
    if not facts or facts["sha256"] != digest(page):
        state = "is old: the Ukrainian changed after it" if facts else "is missing"
        return [Fault(page.lesson, "receipt", f"the dictionary receipt {state}; run the check with --receipts")]
    places = page_words(page)
    found = [
        (place, f"VESUM has no form “{w}”") for w, place in places.items() if not facts["words"][plain(w)]["lemmas"]
    ]
    found += [(bad["place"], f"Russianism “{bad['form']}”") for bad in facts["russianisms"]]
    found += [*_stress_faults(places, facts, table), *_table_faults(page, places, facts, row, table)]
    return [Fault(page.lesson, place, reason) for place, reason in dict.fromkeys(found)]
