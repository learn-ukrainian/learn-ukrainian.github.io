#!/usr/bin/env python3
"""Find the first A1+ lesson after which a learner has met every word and every ending of a text.

    .venv/bin/python scripts/readings/a1_line_fit.py --words plans/a1-course/words.tsv \\
        site/src/data/readings/first-lines.json docs/research/ideas-2026-12-22/plans/a1-texts.yaml

Read-only. Prints one Markdown table per group of texts; --forms adds the lesson of every word form.
Exit 0: every text was measured (a text that never fits is a result, not an error). Exit 1: a form is not
in VESUM; a form has several readings that would change the result and the file does not say which one is
meant; or a line of first-lines.json stands before its lesson, differs from its passage in Sources, or is
cut there and does not say so. The script never guesses a reading.

A word counts from the later of three lessons: its letters, its dictionary word, its ending. A phrase that
the course teaches whole («будь ласка») counts from the lesson of the phrase. Endings come from ENDINGS
below, not from the word list, so read ENDINGS again when the outline changes.

The script knows words and endings only. Whether the learner also knows the construction is a person's
judgement, recorded as "construction" and shown in its own column. A text that fits is not yet a good text,
and one that comes too early is moved to a later lesson: never bend natural Ukrainian to make it fit.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path
from typing import Any, NamedTuple

import yaml
from lu_machinery.lib.readonly_sqlite import open_readonly
from lu_machinery.storage.topology import StoreRefusal, resolve_store

NEVER = 999
MOST = 8  # untaught forms named in the table
LETTERS = ("маотук", "ніесцл", "привхд", "бзгйяь", "юєїчшж", "щфґ")  # new letters of lessons 1-6
VOWELS = "аеиіоуєїюяйь"
WORD = re.compile(r"[а-яіїєґ]+(?:['-][а-яіїєґ]+)*", re.I)
START = re.compile(r"(?:^|[.!?…:/\n])[^\w]*$")
STOPS = ".!?…"
CLEAN = str.maketrans({"’": "'", "ʼ": "'", "\u0301": None})

# Lesson of each ending. Units 1-8: source packs unit-01 to unit-08. Units 9-14 have no pack yet, so those
# lessons (marked *) are read off the example sentence of the lesson in lessons.tsv. A form that is not
# here is taught only in ready phrases: most genitives and instrumentals, noun datives, plural oblique
# cases, participles, «читатиму», «ходімо».
ENDINGS = {
    "infinitive": 16, "present -є, -ють": 24, "present -ить, -ять": 48, "present могти, хотіти": 54,
    "present with -ся": 49, "command": 62, "past бути": 65, "past": 66, "past with -ся": 67, "past, finished": 72,
    "future бути": 60, "future, finished": 88,  # *88 Я зможу приїхати
    "plural": 30, "plural, root changes": 38, "calling form": 25, "object": 29, "object, person": 59,
    "place -і, -у": 40, "place, feminine": 41, "place, consonant changes": 80,  # *80 у новій бібліотеці
    "мене, тебе, нас, вас": 59, "мені, тобі, нам, вам": 21,
    "adjective": 22, "adjective plural": 39, "adjective calling form": 25,
    "adjective object, feminine": 90, "adjective place": 80,  # *90 гарну церкву, *80 в новій бібліотеці
    "hour": 52, "from a country": 11, "to a city": 84, "for a person": 98,  # *84 до Львова, *98 для Олени
}  # fmt: skip
EARLY = {("любити", "present -ить, -ять"): 28, ("їсти", "present -ить, -ять"): 29}  # taught before their group
# Ready phrases of the source packs that the word list does not print.
PHRASES = {"у мене": 20, "у тебе": 20, "у нього": 20, "у неї": 20, "йому": 21, "їй": 21,
           "його звати": 10, "її звати": 10, "з молоком": 27, "без молока": 27, "без цукру": 27, "зі мною": 63, "з тобою": 63}  # fmt: skip
ALSO = {"чи": "conj"}  # one row of the word list teaches both words: the question particle and "or"
CLASSES = {"noun": "noun", "verb": "verb", "adjective": "adj", "ordinal": "adj", "numeral": "numr adj adv", "pronoun": "noun adj part",
           "adverb": "adv", "preposition": "prep", "conjunction": "conj", "particle": "part", "interjection": "intj part",
           "predicative": "noninfl adv", "pos": "adj"}  # fmt: skip


class Reading(NamedTuple):
    lesson: int
    lemma: str
    tags: str
    why: str


def clean(text: str) -> str:
    return text.translate(CLEAN)


def tokens(text: str) -> list[str]:
    return WORD.findall(clean(text))


def sentence_starts(text: str) -> list[bool]:
    """For each word: does it open a sentence or a verse line, so that its capital letter means nothing?"""
    text = clean(text)
    return [bool(START.search(text[: word.start()])) for word in WORD.finditer(text)]


def letters_lesson(form: str) -> int:
    return max((n for n, new in enumerate(LETTERS, 1) if set(form.lower()) & set(new)), default=1)


class Course:
    """What the word list teaches: dictionary words, exact forms and whole phrases, each with its lesson."""

    def __init__(self, words_tsv: Path, vesum: Path) -> None:
        self.db = open_readonly(vesum)
        self.lemmas: dict[tuple[str, str], int] = {}
        self.forms: dict[str, int] = {}
        self.phrases = {tuple(p.split()): n for p, n in PHRASES.items()}
        with words_tsv.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
                self._add(row)

    def _add(self, row: dict[str, str]) -> None:
        lesson = int(row["lesson"])
        kinds = f"{CLASSES.get(row['pos'].split()[0], '')} {ALSO.get(row['word'], '')}".split()
        also = [w for w in clean(row["also"]).lower().split(", ") if w]
        shown = [clean(w).lower() for w in (row["word"], row["lemma"].split("#")[0])]
        for word in {*shown, *also}:
            for kind in kinds:
                self._keep(self.lemmas, (word, kind), lesson)
        for form in [shown[0], *also]:
            self._keep(self.forms, form, lesson)
        texts = [row["word"], *re.findall(r"[А-Яа-яІіЇїЄєҐґ’' ]{2,}", row["english"])]
        for text in texts if row["pos"] == "phrase" else texts[1:]:
            if phrase := tuple(w.lower() for w in tokens(text)):
                self._keep(self.phrases, phrase, lesson)

    @staticmethod
    def _keep(table: dict, key: object, lesson: int) -> None:
        table[key] = min(lesson, table.get(key, NEVER))

    def readings(self, form: str, before: str) -> list[Reading]:
        """Every VESUM reading of a form, with the lesson from which the learner knows it."""
        low, out = form.lower(), set()
        for spelling in {form, low}:
            for lemma, tags in self.db.execute("select lemma, tags from forms where word_form = ?", (spelling,)):
                name = "prop" in tags.split(":")
                if (name and spelling == low) or "bad" in tags.split(":"):  # bad: VESUM lists it as an error
                    continue
                word = self.lemmas.get(
                    (clean(lemma).lower(), tags.split(":")[0]), letters_lesson(form) if name else NEVER
                )
                ending = self.ending(low, lemma, tags, before)
                lesson = ENDINGS.get(ending, NEVER) if ending else 1
                lesson = EARLY.get((lemma, ending), lesson)
                if low in self.forms and ending in ("plural", "plural, root changes", "adjective plural", "adjective"):
                    lesson = min(lesson, self.forms[low])  # the list prints this very form (друзі, сині, моя)
                why = "word is not in the list" if word == NEVER else (ending or "word") if lesson >= word else "word"
                out.add(Reading(max(word, lesson, letters_lesson(form)), lemma, tags, why))
        return sorted(out)

    @staticmethod
    def usual(found: list[Reading], starts: bool) -> list[Reading]:
        """The readings left open when the texts file names none. Drops rare ones, and a name («Іда») where the
        capital letter only opens a sentence («Іду»). An untaught particle or a calling form that looks like the
        plain form stays: if it would change the result, the texts file must say which reading is meant."""
        found = [r for r in found if not {"arch", "rare", "vulg", "slang", "short"} & set(r.tags.split(":"))] or found
        common = [r for r in found if "prop" not in r.tags.split(":")]
        return common if starts and common else found

    def ending(self, form: str, lemma: str, tags: str, before: str) -> str:
        """Name of the ending in ENDINGS; '' when the dictionary form itself is meant."""
        t = set(tags.split(":"))
        kind, case = tags.split(":")[0], next((x for x in t if x.startswith("v_")), "")
        if kind == "verb":
            return self._verb(lemma, t)
        if kind == "noun":
            return self._pronoun(lemma, case, t) if "pron" in t else self._noun(form, lemma, case, t, before)
        if kind == "adj" and "nv" not in t:
            return "hour" if "numr" in t and case == "v_mis" and before in ("о", "об") else self._adjective(case, t)
        if kind == "numr" and case not in ("v_naz", "v_zna"):
            return "numeral in another case"
        return "gerund" if kind == "advp" else ""

    def _verb(self, lemma: str, t: set[str]) -> str:
        if "inf" in t:
            return "infinitive"
        if "impr" in t:
            return "command" if "2" in t else "«ходімо», «ходім»"
        if "past" in t:
            return (
                "past бути"
                if lemma == "бути"
                else "past, finished"
                if "perf" in t
                else "past with -ся"
                if "rev" in t
                else "past"
            )
        if "futr" in t:
            return "future бути" if lemma == "бути" else "future, finished" if "perf" in t else "future «читатиму»"
        if "pres" not in t:
            return "form in -но, -то"
        if lemma == "бути":
            return ""
        if "rev" in t:
            return "present with -ся"
        if lemma in ("могти", "хотіти"):
            return "present могти, хотіти"
        third = self.db.execute(
            "select word_form from forms where lemma = ? and tags like '%:pres:s:3%'", (lemma,)
        ).fetchall()
        return "present -ить, -ять" if any(f.endswith("ть") for (f,) in third) else "present -є, -ють"

    @staticmethod
    def _pronoun(lemma: str, case: str, t: set[str]) -> str:
        if case == "v_naz" or (case == "v_zna" and "inanim" in t):
            return ""
        if t & {"1", "2"} and case in ("v_zna", "v_dav"):
            return "мене, тебе, нас, вас" if case == "v_zna" else "мені, тобі, нам, вам"
        return f"pronoun «{lemma}» in another case"

    @staticmethod
    def _noun(form: str, lemma: str, case: str, t: set[str], before: str) -> str:
        stem = lemma.lower().rstrip(VOWELS)
        plural = "" if "ns" in t else "plural" if form.startswith(stem) else "plural, root changes"
        person = "anim" in t
        if "p" in t:
            return plural if case in ("v_naz", "v_kly") or (case == "v_zna" and not person) else f"plural noun, {case}"
        if case == "v_zna":
            return "object, person" if person and "m" in t else "object"
        if case == "v_mis":
            if not form.startswith(stem):
                return "place, consonant changes"
            return "place, feminine" if "f" in t else "place -і, -у"
        if case == "v_rod":
            if "geo" in t and before in ("з", "із", "зі"):
                return "from a country"
            if "geo" in t and before == "до":
                return "to a city"
            if person and before == "для":
                return "for a person"
        return {"v_naz": "", "v_kly": "calling form"}.get(case, f"noun, {case}")

    @staticmethod
    def _adjective(case: str, t: set[str]) -> str:
        own = bool(t & {"pron", "numr"})  # мій, цей, перший: the list has their forms
        if "p" in t:
            return "adjective plural" if case in ("v_naz", "v_kly") or "rinanim" in t else f"plural adjective, {case}"
        if case == "v_naz" or (case == "v_zna" and ("n" in t or "rinanim" in t)):
            return "" if own else "adjective"
        return {"v_kly": "adjective calling form", "v_mis": "adjective place"}.get(
            case, "adjective object, feminine" if case == "v_zna" and "f" in t else f"adjective, {case}"
        )

    def in_phrase(self, words: list[str]) -> list[tuple[int, str]]:
        """For each word, the earliest whole phrase around it that the course teaches: (lesson, phrase)."""
        low, out = [w.lower() for w in words], [(NEVER, "")] * len(words)
        for start in range(len(low)):
            for end in range(start + 1, len(low) + 1):
                if lesson := self.phrases.get(tuple(low[start:end])):
                    for i in range(start, end):
                        out[i] = min(out[i], (lesson, " ".join(low[start:end])))
        return out


class Word(NamedTuple):
    form: str
    options: list[Reading]


def measure(course: Course, text: str, read: dict[str, str], explained: str = "") -> list[Word]:
    """All readings of each word that the texts file leaves open. A word whose other sense is explained beside
    the line («і» = "too") counts from the lesson of the spelling the learner knows."""
    words, starts, out = tokens(text), sentence_starts(text), []
    for i, ((lesson, phrase), form) in enumerate(zip(course.in_phrase(words), words, strict=True)):
        options = course.readings(form, words[i - 1].lower() if i else "")
        lemma, _, tag = read.get(form.lower(), "").partition("|")
        if lemma == "absent" and not options:
            options = [Reading(NEVER, form, "", "not in VESUM")]
        elif lemma:
            options = [r for r in options if clean(r.lemma) == clean(lemma) and tag in r.tags]
        options = course.usual(options, starts[i] and not lemma)
        if options and form.lower() == explained and min(options).lesson == NEVER:
            known = min(course.readings(form, ""))
            options = [Reading(known.lesson, known.lemma, options[0].tags, "word, other sense explained")]
        phrase_lesson = max(lesson, letters_lesson(form))
        if lesson < NEVER and phrase_lesson <= min((r.lesson for r in options), default=NEVER):
            options = [Reading(phrase_lesson, phrase, "phrase", "ready phrase")]
        out.append(Word(form, options))
    return out


def summary(words: list[Word]) -> tuple[int, str, list[str]]:
    """(lesson, what decides it, problems). A problem is an unknown form or an open reading that matters."""
    problems = [f"{w.form}: not in VESUM, or not with the reading named" for w in words if not w.options]
    known = [w for w in words if w.options]
    first: dict[str, Reading] = {}
    for w in known:  # a form can stand twice and be read in two ways: the later lesson counts
        first[w.form.lower()] = max(min(w.options), first.get(w.form.lower(), min(w.options)))
    lesson = max((r.lesson for r in first.values()), default=1)
    for w in known:
        if max(r.lesson for r in w.options) > lesson:
            readings = sorted({f"{r.lemma}|{r.tags} = {r.lesson}" for r in w.options})
            problems.append(f"{w.form.lower()}: say which reading is meant: " + "; ".join(readings))
    problems = list(dict.fromkeys(problems))
    last = [f"{form} ({r.why})" for form, r in first.items() if r.lesson == lesson]
    if lesson == NEVER:
        shown = "; ".join(last[:MOST]) + ("; …" if len(last) > MOST else "")
        return lesson, f"not taught, {len(last)} of {len(first)} forms: {shown}", problems
    return lesson, "; ".join(last), problems


def misplaced(line: dict, words: int) -> list[str]:
    """Problems of a line that has a place in the course: its recorded word lesson is old, or it stands too early."""
    needed = max(words, line["construction"]["lesson"])
    found = [f"wordsFrom is {line['wordsFrom']}, measured {words}"] if line["wordsFrom"] != words else []
    return found + ([f"stands at lesson {line['lesson']}, fits from {needed}"] if line["lesson"] < needed else [])


def cut_in(text: str, before: str) -> str | None:
    """Where the sentence of the passage goes on outside the text: "start", "end", "both" or None. It begins
    fresh after a full stop, a colon, a stage direction in brackets, or a heading without small letters."""
    before = before.rstrip(' \r\n\t«"„“—–-')
    heading = before.rsplit("\n", 1)[-1]
    start = bool(before) and before[-1] not in STOPS + ":)" and heading != heading.upper()
    end = text.rstrip('»"”“')[-1] not in STOPS
    return "both" if start and end else "start" if start else "end" if end else None


def misquoted(line: dict, sources: Any) -> list[str]:
    """Problems of a line beside its passage: it is not there word for word, or a cut is not marked."""

    def passage(chunk: str) -> str:
        row = sources.execute("select text from literary_texts where chunk_id = ?", (chunk,)).fetchone()
        return clean(row[0]) if row else ""

    before, found, _ = passage(line["source"]).partition(clean(line["text"]))
    if not found:
        return [f"not word for word in {line['source']}"]
    if not before.strip():  # the line opens its passage: its sentence may begin in the one before
        work, number = line["source"].rsplit("_c", 1)
        before = passage(f"{work}_c{int(number) - 1:0{len(number)}}") if int(number) else ""
    cut = cut_in(line["text"], before)
    return [f"cut is {line['cut']}, in the passage {cut}"] if cut != line["cut"] else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "texts", type=Path, nargs="+", help="groups of texts (YAML), or the lines of the course (first-lines.json)"
    )
    parser.add_argument(
        "--words", type=Path, default=Path("plans/a1-course/words.tsv"), help="word list of the A1+ course"
    )
    parser.add_argument("--vesum", type=Path, help="VESUM database (default: the project copy)")
    parser.add_argument("--sources", type=Path, help="Sources database with the passages (default: the project copy)")
    parser.add_argument("--forms", action="store_true", help="also list every word form with its lesson")
    args = parser.parse_args(argv)
    for name in ("vesum", "sources"):
        if not getattr(args, name):
            store = resolve_store(name)
            if isinstance(store, StoreRefusal):
                parser.error(f"the store {name} is not available here; name a copy with --{name}")
            setattr(args, name, store.path)
    for path in (*args.texts, args.words, args.vesum, args.sources):
        if not path.is_file():
            parser.error(f"no such file: {path}")
    course, sources, failed = Course(args.words, args.vesum), open_readonly(args.sources), False
    for path in args.texts:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))  # JSON is YAML too
        for group, items in (data.get("groups") or {path.name: data["lines"]}).items():
            print(
                f"\n## {group}\n\n| Text | Words from | What decides it | Construction from |\n| --- | --- | --- | --- |"
            )
            for item in items:
                read = {**data.get("read", {}), **item.get("read", {})}
                words = measure(course, item["text"], read, (item.get("sense") or {}).get("word", ""))
                lesson, why, problems = summary(words)
                if "lines" in data:
                    problems += misplaced(item, lesson) + misquoted(item, sources)
                shown = "unclear" if problems else "never" if lesson == NEVER else lesson
                judged = item.get("construction", {"lesson": "not judged"})["lesson"] or "never"
                print(f"| {item['id']} | {shown} | {why} | {judged} |")
                if args.forms:
                    forms = {w.form.lower(): min(w.options).lesson for w in words if w.options}
                    listed = sorted(forms.items(), key=lambda pair: (pair[1], pair[0]))
                    print(f"| … | | {', '.join(f'{f} {"never" if n == NEVER else n}' for f, n in listed)} | |")
                for problem in problems:
                    failed = True
                    print(f"{item['id']}: {problem}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
