"""Ukrainian of an A1 lesson: every form in VESUM, every stress where ULIF puts it, no proven Russianism, and only
words the word table has given the learner.

The dictionaries are not in CI. They are read once for each text, and what they say is kept as a receipt beside the
lesson. The receipt holds facts, not a verdict: the rules run on it in CI, and it is void when the Ukrainian changes.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable, Set
from typing import Any

from scripts.a1_course.course import teaching
from scripts.a1_course.exercises import completed
from scripts.a1_course.page import ACUTE, CYRILLIC, Fault, Page, plain

APOSTROPHE = re.compile("[’ʼ]")  # the word table and VESUM write '
WORD = re.compile("[А-Яа-яЄєІіЇїҐґЁё\u0301'-]+")
WHOLE_WORD = re.compile("[А-Яа-яЄєІіЇїҐґЁё\u0301]+(?:['’ʼ-][А-Яа-яЄєІіЇїҐґЁё\u0301]+)*")  # no trailing quotation mark
VOWEL = re.compile("[аеєиіїоуюя]", re.I)
GAP = re.compile(r"\S*(?:_|\[blank\])\S*")  # a word with a gap is not a word yet
DIVIDED = re.compile(rf"{WHOLE_WORD.pattern}(?:\s*·\s*{WHOLE_WORD.pattern})+")
FOREIGN = re.compile("[A-Za-zÀ-ž“”]+")  # Russian letters stay: a word with them is a fault
COUNTED = re.compile(r"(?<![а-яіїєґ])(?<![а-яіїєґ]')(?:два|дві|три|чотири)[\s-]+[а-яіїєґ]")  # a numeral can move the stress of its noun


def _join_syllables(match: re.Match[str]) -> str:
    """A middle dot also separates job titles. Join only a chain of single syllables."""
    parts = [part.strip() for part in match[0].split("·")]
    return "".join(parts) if all(len(VOWEL.findall(part)) == 1 for part in parts) else match[0]


def phrases(page: Page) -> list[tuple[str, str]]:
    """Each piece of Ukrainian on the page with its place, without English around it and without gaps. A word shown in
    syllables is the whole word, so it needs a dictionary form, a stress and a recording like any other."""
    found: dict[str, str] = {}
    for line in page.lines:
        # A heading lists independent examples separated by spaced dots. Within a word the dot still joins syllables.
        text = line.text.replace(" · ", " | ") if page.native and line.kind == "heading" else line.text
        for piece in FOREIGN.split(GAP.sub(" ", DIVIDED.sub(_join_syllables, text))):
            if CYRILLIC.search(piece):
                found.setdefault(piece.strip(), line.place)
    return list(found.items())


def words(text: str) -> list[str]:
    """The words of a text; single letters are left out, they are shown as letters."""
    found = (word.strip("'-") for word in WORD.findall(APOSTROPHE.sub("'", text)))
    return [word for word in found if len(plain(word)) > 1]


def page_words(page: Page) -> dict[str, str]:
    """Each word as it is printed, with its first place. “ТА” of the sign “ТАКСІ” is a piece of a word, not a word."""
    places: dict[str, str] = {}
    for text, place in phrases(page):
        for word in words(text):
            places.setdefault(word, place)
    signs = [word for word in places if word.isupper()]
    return {w: p for w, p in places.items() if not any(sign != w and sign.startswith(w) for sign in signs)}


def _shown(text: str) -> str:
    """A text as the learner reads it: the exercises show **bold** without its marks. Each apostrophe is written '."""
    return APOSTROPHE.sub("'", text.replace("**", ""))


def digest(page: Page) -> str:
    # The options hold the same words for each key, but another key makes another sentence.
    texts = {text for text, _ in [*phrases(page), *(done for done in completed(page) if len(done[0].split()) > 1)]}
    return hashlib.sha256("\n".join(sorted(texts)).encode()).hexdigest()


def phrase_stress(page: Page) -> dict[str, list]:
    """Stress that the phrase decides, not the word: “у ме́не” beside “мене́”, “два бра́ти” beside “брати́”.

    ``phrases`` holds each fault, a place and a reason. ``right`` holds the words whose stress is right because of
    their phrase, if they stand in no other phrase. A noun after a numeral needs the dictionaries; without them only the
    pronouns are checked."""
    from scripts.verification.stress import check_sentence_stress

    # A gap breaks the phrase, so the words on its two sides are not read together.
    texts = [(GAP.sub(" | ", line.text), line.place) for line in page.lines] + completed(page)
    pieces = {piece: place for text, place in reversed(texts) for piece in FOREIGN.split(_shown(text))}
    printed = {word.lower() for piece in pieces for word in words(piece) if ACUTE in word}
    faults, right, free = [], set(), set()
    for piece, place in reversed(pieces.items()):
        # The check passes over a right stress and a word without a mark. With a mark on every vowel, it reports each
        # word whose stress the phrase decides.
        marked = WORD.sub(lambda w: VOWEL.sub(lambda v: v[0] + ACUTE, w[0].replace(ACUTE, "")), piece)
        decided = {plain(marked[: fault["span"][0]]): fault for fault in check_sentence_stress(marked)}
        found = list(WHOLE_WORD.finditer(piece))
        for match in found:
            word, fault = match[0], decided.get(plain(piece[: match.start()]))
            if fault is None:
                if len(found) > 1:  # a word on a card or a button has no phrase
                    free.add(word.lower())
                continue
            forms, phrase = [form.lower() for form in fault["expected"]], plain(fault["phrase"])
            if word.lower() in forms:
                right.add(word.lower())
            elif ACUTE in word:
                reason = f"in “{phrase}” the stress of “{word}” is wrong: {' or '.join(forms)}"
                faults.append([place, reason])
            elif printed.isdisjoint(forms):  # as with single words, one mark in the lesson is enough
                reason = f"“{phrase}” needs a stress mark, and the lesson never prints {' or '.join(forms)}"
                faults.append([place, reason])
    return {"phrases": faults, "right": sorted(right - free)}


def ask_dictionaries(page: Page) -> dict[str, Any]:
    """What VESUM, ULIF and the calque lists say about the lesson. Needs the local dictionaries."""
    from scripts.verification.check_text import check_text
    from scripts.verification.stress import check_sentence_stress, verify_stresses
    from scripts.verification.vesum import verify_words

    if not check_sentence_stress(f"два брати{ACUTE}"):  # it says nothing at all when a dictionary is missing
        raise ValueError("the check of stress in a sentence misses a known fault: VESUM or ULIF is not complete here")
    texts, places = zip(*phrases(page), strict=True)
    forms = sorted({plain(word) for text in texts for word in words(text)})
    vesum = verify_words([spelling for form in forms for spelling in (form, form.capitalize(), form.upper())])
    stresses: dict[str, set[str]] = {form: set() for form in forms}
    # A name is asked as a name: “франка” is a coin with one stress, “Франка” a poet with two.
    capital = {plain(word) for text in texts for word in words(text) if word[0].isupper()}
    asked = []
    for form in forms:
        spellings = [form, form.capitalize()] if form in capital else [form]
        asked += [spelling for spelling in spellings if vesum.get(spelling)] or [form]
    for start in range(0, len(asked), 500):
        for row in verify_stresses(asked[start : start + 500])["words"]:
            stresses[row["input"].lower()] |= {reading["stressed_form"].lower() for reading in row["readings"]}
    facts: dict[str, Any] = {"sha256": digest(page), "words": {}, "russianisms": [], **phrase_stress(page)}
    for form in forms:
        analyses = [row for spelling in (form, form.capitalize(), form.upper()) for row in vesum.get(spelling) or []]
        fact: dict[str, Any] = {"lemmas": sorted({row["lemma"] for row in analyses}), "stress": sorted(stresses[form])}
        if any(":prop" in row["tags"] for row in analyses):
            # “Зима” is also a surname, but in a lesson it is the winter
            first_name = any(":prop:fname" in row["tags"] for row in analyses)
            fact["name"] = "always" if first_name or not vesum.get(form) else "perhaps"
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


def either(stressed: str) -> set[str]:
    """ULIF writes “алфа́ві́т” when both stresses are right, so each one alone is right too."""
    marks = [place for place, letter in enumerate(stressed) if letter == ACUTE]
    return {stressed} | {plain(stressed[:place]) + ACUTE + plain(stressed[place:]) for place in marks}


def _stress_faults(places: dict[str, str], facts: dict[str, Any], table: list[dict], right: set[str]) -> Found:
    """The word table counts as a dictionary here: each of its stresses has a source. ``right`` has its stress from
    the phrase: ULIF gives “мене́” for the word alone, and “у ме́не” is right too."""
    marked = {plain(word) for word in places if ACUTE in word}
    in_table = {plain(entry["stressed"]): entry["stressed"].lower() for entry in table if ACUTE in entry["stressed"]}
    for word, place in places.items():
        sources = [*facts["words"][plain(word)]["stress"], *filter(None, [in_table.get(plain(word))])]
        allowed = {form for stressed in sources for form in either(stressed)} | ({word.lower()} & right)
        if word.count(ACUTE) > 1 and word.lower() not in allowed:
            yield place, f"“{word}” has two stress marks"
        elif len(VOWEL.findall(word)) > 1 and plain(word) not in marked and allowed:
            yield place, f"“{word}” never has a stress mark in the lesson"
        elif ACUTE in word and not allowed:
            yield place, f"no dictionary gives the stress of “{word}”"
        elif ACUTE in word and word.lower() not in allowed:
            yield place, f"the stress of “{word}” is wrong: {' or '.join(sources)}"


def _table_faults(
    page: Page, places: dict[str, str], facts: dict[str, Any], row: dict, table: list[dict], right: set[str],
    met: Set[str],
) -> Found:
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
    topics = teaching(row)
    # Alphabet examples are introduced with a meaning before the vocabulary lesson.
    presented = {lemma for text in shown for lemma in lemmas(text)} if "letters" in topics else set()
    known_forms = {plain(word) for word in words(topics.get("known phrases", ""))}
    small = {plain(word) for word in places if word[0].islower()}
    for word, place in places.items():
        fact, known = facts["words"][plain(word)], lemmas(word)
        lesson = min((taught[lemma] for lemma in known if lemma in taught), default=None)
        # “Роман” is a man, “роман” is a novel
        is_name = plain(word) not in small and (fact.get("name") == "always" or (lesson is None and "name" in fact))
        if not fact["lemmas"] or is_name or known & presented or plain(word) in known_forms | met:
            continue
        if "review" in topics and lesson == page.lesson:
            yield place, f"“{plain(word)}” is new in a review"
        elif lesson is None or lesson > page.lesson:
            when = f"comes in lesson {lesson}" if lesson else "is not in the word table"
            detail = ", and the lesson does not present it as new" if "letters" in topics else ""
            yield place, f"“{plain(word)}” {when}{detail}"
    if members := topics.get("closed set"):
        heard, written = set(), set()
        for exercise in page.exercises:
            for part in exercise.parts:
                for item in part.props.get("items") or []:
                    if not isinstance(item, dict):
                        continue
                    sound = item.get("sound")
                    if isinstance(sound, dict) and sound.get("url"):
                        heard.update(lemmas(sound.get("text", "")))
                    if part.name == "TypeWords":
                        for answer in item.get("answers", []):
                            written.update(lemmas(answer))
                if part.name == "Handwriting":
                    for line in part.props.get("lines", []):
                        written.update(lemmas(line))
        for member in members.split(", "):
            for mode, practice in (("by ear", heard), ("in writing", written)):
                if plain(member) not in practice:
                    yield "closed set", f"“{member}” needs practice {mode}"
    met = {lemma for word in places for lemma in lemmas(word)}
    printed = {word.lower() for word in places if ACUTE in word} - right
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
            for other in facts["words"][plain(word)]["stress"] if word not in either(other)]  # fmt: skip


def ukrainian_faults(
    page: Page, facts: dict[str, Any] | None, row: dict, table: list[dict], met: Set[str] = frozenset()
) -> list[Fault]:
    """``row`` is the lesson in lessons.tsv, ``table`` the rows of words.tsv. ``met`` has the words that an earlier
    lesson with new letters gave with their meaning, before their lesson in the table. Only that very form counts:
    “до́брий” does not teach “до́бре”."""
    if not facts or facts["sha256"] != digest(page):
        state = "is old: the Ukrainian changed after it" if facts else "is missing"
        return [Fault(page.lesson, "receipt", f"the dictionary receipt {state}; run the check with --receipts")]
    texts = [text for text, _ in [*phrases(page), *completed(page)]]
    if "phrases" not in facts and any(COUNTED.search(plain(_shown(text))) for text in texts):
        reason = "the dictionary receipt is older than the check of stress after a numeral; run the check with --receipts"
        return [Fault(page.lesson, "receipt", reason)]
    places, now = page_words(page), phrase_stress(page)
    right = {*facts.get("right", []), *now["right"]}
    found = [
        (place, f"VESUM has no form “{w}”") for w, place in places.items() if not facts["words"][plain(w)]["lemmas"]
    ]
    found += [(bad["place"], f"Russianism “{bad['form']}”") for bad in facts["russianisms"]]
    found += [*_stress_faults(places, facts, table, right), *_table_faults(page, places, facts, row, table, right, met)]
    found += [(place, reason) for place, reason in [*facts.get("phrases", []), *now["phrases"]]]
    return [Fault(page.lesson, place, reason) for place, reason in dict.fromkeys(found)]
