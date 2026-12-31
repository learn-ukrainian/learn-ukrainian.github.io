"""Check the word list of the A1+ course, or write its readable page.

Read-only: it reads words.tsv, lessons.tsv, standard-exceptions.tsv, standard-points.tsv, the State
Standard and the local VESUM and Sources databases. Exit 0 means every check passed, 1 means at least one error.

    python check_words.py               check AC-01 to AC-05 and the points of the Standard, print the counts
    python check_words.py --self-test   plant one error of each kind; each must be caught
    python check_words.py --page        write words-by-lesson.md from the tables
"""

from __future__ import annotations

import argparse
import collections
import copy
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STANDARD = HERE.parents[1] / "docs/l2-uk-en/UKRAINIAN-STATE-STANDARD-2024.txt"
CATALOGUES = (453, 556)  # catalogue A (intentions) and catalogue B (topics)
LETTERS = ["маотук", "ніесцл", "привхд", "бзгйяь", "юєїчшж", "щфґ'"]  # new letters of lessons 1-6
A1_PART = ("І. Початковий рівень першого ступеня (А1)", "ІІ. Початковий рівень другого ступеня (А2)")
POINTS = 231  # points in that part of the Standard
# first and last unit: (new words a lesson, of them to use)
BUDGET = {(1, 2): (10, 8), (3, 3): (12, 9), (4, 6): (15, 10), (7, 14): (16.5, 11)}
# Lesson 1 alone has 6 words, because letter-by-letter teaching starts in lesson 2.
OWN_BUDGET = {1: (6, 6)}
# Standard forms that VESUM also reads as another, taught word (час, стіл); here only this reading counts.
READINGS = {"часові": "часовий", "столові": "столовий"}
ACUTE, WORD = "\u0301", re.compile(r"[А-Яа-яЄєІіЇїҐґ’'-]+")


def table(name: str) -> list[dict]:
    head, *lines = (HERE / name).read_text(encoding="utf-8").splitlines()
    keys = head.split("\t")
    rows = [dict(zip(keys, line.split("\t"), strict=True)) for line in lines]
    for row in rows:
        for key in {"lesson", "unit", "line"} & row.keys():
            row[key] = int(row[key])
    return rows


def forms(row: dict) -> list[str]:
    return [row["word"], *(a for a in row["also"].split(", ") if a)]


class Sources:
    def __init__(self, data: Path) -> None:
        self.vesum, self.db = (
            sqlite3.connect(f"file:{data / name}?mode=ro", uri=True) for name in ("vesum.db", "sources.db")
        )
        self.levels = collections.defaultdict(set)
        for word, level in self.db.execute("SELECT word, level FROM puls_cefr"):
            for part in word.replace("&#39;", "'").split(","):
                self.levels[part.strip(" _!.?").replace("_", " ").lower()].add(level)

    def lemmas(self, form: str) -> dict[str, bool]:
        """VESUM lemmas of a form; the value is False when VESUM marks every such form as bad."""
        out: dict[str, bool] = {}
        for text in {form, form.lower()}:
            for lemma, tags in self.vesum.execute("SELECT lemma, tags FROM forms_all WHERE word_form = ?", (text,)):
                out[lemma] = out.get(lemma, False) or ":bad" not in tags
        return out

    def puls(self, row: dict) -> str:
        return min((min(self.levels[f.lower()]) for f in forms(row) if f.lower() in self.levels), default="-")

    def dictionary(self, slug: str, word: str) -> str:
        """Text of a dictionary article on slovnyk.me: orthoepy (pronunciation) or newsum (СУМ-20)."""
        sql = "SELECT text FROM slovnyk_me_entries WHERE dictionary_slug = ? AND normalized_word = ?"
        return " ".join(text for (text,) in self.db.execute(sql, (slug, word.lower()))).lower()

    def ulif(self, key: str) -> tuple[str, str, set[str]] | None:
        """Meaning, stressed headword (with both marks when ULIF allows two stresses) and all its forms."""
        query, _, index = key.rpartition("#")
        entry = self.db.execute(
            "SELECT id, canonical_headword, sense_gloss FROM ulif_dictua_entries"
            " WHERE normalized_query = ? AND homonym_index = ? AND status = 'ok'",
            (query, index),
        ).fetchone()
        if not entry:
            return None
        sql = "SELECT form_stressed FROM ulif_forms WHERE entry_id = ?"
        return entry[2].strip("()"), entry[1].lower(), {form.lower() for (form,) in self.db.execute(sql, entry[:1])}

    def stress_error(self, row: dict, entry: tuple[str, str, set[str]] | None) -> str:
        """Why the stress of a one-word row does not follow from its source; empty when it does."""
        stressed, source = row["stressed"].lower(), row["stress_source"]
        _, headword, forms = entry or ("", "", set())
        own = headword.replace(ACUTE, "") == row["word"].lower()
        if source == "ULIF" and (stressed != headword if own else stressed not in forms):
            return f"ULIF gives {headword or 'nothing'}, not {stressed}"
        slug = {"orthoepic dictionary": "orthoepy", "SUM-20": "newsum"}.get(source)
        if slug:
            marked = [x for x in re.findall(rf"[а-яєіїґ'{ACUTE}-]+", self.dictionary(slug, stressed.replace(ACUTE, "")))
                      if ACUTE in x and x.replace(ACUTE, "") == row["word"].lower()]  # fmt: skip
            if stressed not in marked[:1]:
                return f"the {source} does not give {stressed} first"
        return ""


def check(words: list[dict], lessons: list[dict], exceptions: list[dict], src: Sources) -> list[str]:
    errors: list[str] = []
    course = {row["lesson"]: row for row in lessons}
    by_lesson = collections.defaultdict(list)
    for row in words:
        by_lesson[row["lesson"]].append(row)
    for (word, pos), count in collections.Counter((row["word"], row["pos"]) for row in words).items():
        if count > 1:
            errors.append(f"LIST {word} ({pos}): listed {count} times")
    if [row["lesson"] for row in lessons] != list(range(1, 115)):
        errors.append("LIST lessons.tsv must have lessons 1 to 114 in order")

    # AC-01: words a lesson
    for (first, last), (total, use) in BUDGET.items():
        block = [n for n, row in course.items() if first <= row["unit"] <= last and row["kind"] == "lesson"]
        sizes = [(len(by_lesson[n]), sum(r["status"] == "use" for r in by_lesson[n])) for n in block]
        for n, (size, used) in zip(block, sizes, strict=True):
            most, active = OWN_BUDGET.get(n, (total, use))
            if abs(size - most) > 2 or abs(used - active) > (size if course[n]["closed_set"] else 2):
                errors.append(f"AC-01 lesson {n}: {size} words, {used} to use; the budget is {most} and {active}")
        for name, i, aim in (("words", 0, total), ("words to use", 1, use)):
            mean = sum(s[i] for s in sizes) / len(sizes)
            if abs(mean - aim) > 1:
                errors.append(f"AC-01 units {first}-{last}: {mean:.1f} {name} a lesson; the budget is {aim}")
    errors += [f"AC-01 lesson {n}: a review has new words" for n in by_lesson if course[n]["kind"] == "review"]

    # AC-02: every word of the topic and intention lists
    known = {f.lower() for row in words for f in [*forms(row), row["lemma"]]}
    known |= {lemma.lower() for form in known for part in form.split() for lemma in src.lemmas(part)}
    excused, needed = {row["word"].lower() for row in exceptions}, set()
    lines = STANDARD.read_text(encoding="utf-8").split("\n")
    for number in range(CATALOGUES[0], CATALOGUES[1] + 1):
        for token in WORD.findall(lines[number - 1]):
            form = token.replace("’", "'").strip("-'")
            reading = READINGS.get(form.lower())
            if not form or ({reading} if reading else {x.lower() for x in src.lemmas(form)} | {form.lower()}) & known:
                continue
            needed.add(form.lower())
            if form.lower() not in excused:
                errors.append(f"AC-02 line {number}: {form} is neither in the list nor explained")
    errors += [f"AC-02 {word}: explained as missing, but it is not missing" for word in excused - needed]

    taught = [set("".join(LETTERS[: n + 1])) for n in range(len(LETTERS))]
    for row in words:
        name, n = f"{row['word']} (lesson {row['lesson']})", row["lesson"]
        # AC-03: returns
        *numbers, last = row["returns"].split() or [""]
        to_a2 = last == "A2"
        later = [int(x) for x in ([*numbers] if to_a2 else [*numbers, last]) if x]
        if any(x <= n or x not in course for x in later) or later != sorted(set(later)):
            errors.append(f"AC-03 {name}: returns must be later lessons in order, not {row['returns']}")
        if to_a2 != (course[n]["unit"] == 14):
            errors.append(f"AC-03 {name}: A2 marks exactly the words of the last unit")
        if len(later) < (1 if to_a2 or row["status"] == "understand" else 3):
            errors.append(f"AC-03 {name}: only {len(later)} later lessons")
        # AC-04: letters
        missing = set("".join(forms(row)).lower()) - taught[min(n, len(LETTERS)) - 1] - {" ", ",", "-"}
        if n <= len(LETTERS) and row["first_met"] == "read" and missing:
            errors.append(f"AC-04 {name}: untaught letters {' '.join(sorted(missing))}; mark it 'ear'")
        if row["first_met"] == "ear" and not missing:
            errors.append(f"AC-04 {name}: all its letters are taught; mark it 'read'")
        # AC-05: sources
        doubt = row["note"].startswith("VERIFY")
        parts = row["word"].split()
        lemmas = src.lemmas(row["word"])
        if len(parts) == 1 and row["lemma"] not in lemmas:
            errors.append(f"AC-05 {name}: VESUM has no lemma {row['lemma']}")
        elif len(parts) == 1 and not lemmas[row["lemma"]] and not doubt:
            errors.append(f"AC-05 {name}: VESUM marks it as bad; add VERIFY")
        errors += [f"AC-05 {name}: VESUM has no form {f}" for f in [*parts, *forms(row)[1:]] if not src.lemmas(f)]
        errors += [
            f"AC-05 {name}: VESUM marks {f} as bad; add a note"
            for f in forms(row)[1:]
            if not row["note"] and not any(src.lemmas(f).values())
        ]
        if row["puls"] != src.puls(row):
            errors.append(f"AC-05 {name}: PULS says {src.puls(row)}, the list says {row['puls']}")
        if row["stressed"].replace(ACUTE, "") != row["word"]:
            errors.append(f"AC-05 {name}: the stressed form is another word: {row['stressed']}")
        entry = src.ulif(row["ulif_entry"]) if row["ulif_entry"] else None
        by_ulif = row["meaning_source"] == "ULIF"  # otherwise the entry is cited for the stress only
        if (row["ulif_entry"] and not entry) or row["ulif_gloss"] != (entry[0] if entry and by_ulif else ""):
            errors.append(f"AC-05 {name}: ULIF entry {row['ulif_entry']} does not match the meaning")
        if by_ulif and len(parts) == 1 and not row["ulif_gloss"]:
            errors.append(f"AC-05 {name}: ULIF gives no meaning; name the dictionary that does")
        if len(parts) == 1 and (problem := src.stress_error(row, entry)):
            errors.append(f"AC-05 {name}: {problem}")
        if not doubt and "none" in (row["stress_source"], row["meaning_source"]):
            errors.append(f"AC-05 {name}: no source for stress or meaning; add VERIFY")
        if not row["english"] or re.search("[ыэъё]", "".join(forms(row)).lower()):
            errors.append(f"AC-05 {name}: no meaning, or a letter that is not Ukrainian")
    return errors


def check_points(points: list[dict], lessons: list[dict]) -> list[str]:
    """The points of the Standard for A1: all there, in its order and word for word, each in a lesson or excused."""
    ids = collections.Counter(row["point"] for row in points)
    errors = [f"POINT {point}: listed {count} times" for point, count in ids.items() if count > 1]
    if len(points) != POINTS:
        errors.append(f"POINT the table has {len(points)} points; the Standard has {POINTS} for A1")
    course = {str(row["lesson"]) for row in lessons}
    # White space and line breaks do not count.
    text, first, end = ("".join(x.split()) for x in (STANDARD.read_text(encoding="utf-8"), *A1_PART))
    text, at = text[text.rindex(first) : text.rindex(end)], 0
    for row in points:
        name, words = row["point"], "".join(row["words"].split())
        start = text.find(words, at)
        if not words or start < 0:
            errors.append(f"POINT {name}: the Standard does not have these words at this place: {row['words']}")
        else:
            at = start + len(words)
        numbers = [x.strip() for x in row["lessons"].split(",") if x.strip()]
        errors += [f"POINT {name}: lessons.tsv has no lesson {x}" for x in numbers if x not in course]
        if not numbers and not row["to_add"].startswith("виняток"):
            errors.append(f"POINT {name}: no lesson, and to_add gives no reason that begins with виняток")
    return errors


def counts(words: list[dict], lessons: list[dict]) -> str:
    use = [row for row in words if row["status"] == "use"]
    load = collections.Counter(x for row in words for x in row["returns"].split() if x != "A2")
    kind = {str(row["lesson"]): row["kind"] for row in lessons}
    out = [f"words: {len(words)}; to use: {len(use)}; to understand: {len(words) - len(use)}"]
    for (first, last), aim in BUDGET.items():
        block = {row["lesson"] for row in lessons if first <= row["unit"] <= last and row["kind"] == "lesson"}
        size, used = (sum(row["lesson"] in block for row in rows) for rows in (words, use))
        out.append(
            f"units {first}-{last}: {len(block)} lessons, {size / len(block):.1f} words a lesson, "
            f"{used / len(block):.1f} to use (budget {aim[0]} and {aim[1]})"
        )
    for name, rows in (("to use", use), ("all", words)):
        out.append(f"PULS level, {name}: {dict(sorted(collections.Counter(r['puls'] for r in rows).items()))}")
    for key in ("first_met", "meaning_source", "stress_source"):
        out.append(f"{key}: {dict(collections.Counter(r[key] for r in words).most_common())}")
    for name in ("lesson", "review"):
        out.append(f"most planned returns in one {name}: {max(c for x, c in load.items() if kind[x] == name)}")
    returns = collections.Counter(sum(x != "A2" for x in r["returns"].split()) for r in use if "A2" not in r["returns"])
    out.append(f"later lessons of a word to use: {dict(sorted(returns.items()))}")
    out.append(f"marked for the start of A2: {sum('A2' in r['returns'] for r in words)}")
    out.append(f"VERIFY: {', '.join(r['word'] for r in words if r['note'].startswith('VERIFY')) or 'none'}")
    return "\n".join(out)


def self_test(tables: tuple, src: Sources) -> int:
    """Each planted error must add an error of its own kind."""
    plants = {
        "AC-01": [(8, {"lesson": 9}), (8, {"lesson": 40}), (8, {"status": "understand"})],  # all words of lesson 8
        "AC-02": [("аптека", None), ("вокзал", None), ("столові прилади", None)],
        "AC-03": [("кава", {"returns": "28 29"}), ("кава", {"returns": "3 28 29"}), ("народ", {"returns": "113 114"})],
        "AC-04": [("привіт", {"first_met": "read"}), ("мама", {"first_met": "ear"})],
        "AC-05": [
            ("кава", {"word": "кававка", "lemma": "кававка", "stressed": "кававка"}),
            ("кава", {"stressed": "кава́"}),
            ("кава", {"puls": "C1"}),
            ("кава", {"ulif_entry": "кава#2"}),
            ("відбутися", {"meaning_source": "ULIF"}),
            ("дівчина", {"stressed": "дівчи́на"}),
            ("дівчина", {"stressed": "дівчи́на", "stress_source": "ULIF"}),
            ("застосунок", {"stressed": "засто́сунок"}),
            ("поліціянт", {"note": ""}),
            ("вай-фай", {"note": ""}),
        ],
        "LIST": [("кава", {"word": "чай", "pos": "noun m"}), ("мати", {"pos": "noun f"})],
    }
    base, missed = collections.Counter(check(*tables, src)), 0
    for kind, cases in plants.items():
        for target, change in cases:
            words = copy.deepcopy(tables[0])
            chosen = [row for row in words if target in (row["word"], row["lesson"])]
            for row in chosen:
                if change is None:
                    words.remove(row)
                else:
                    row.update(change)
            new = [e for e in collections.Counter(check(words, *tables[1:], src)) - base if e.startswith(kind)]
            missed += not (chosen and new)
            print(f"{'caught' if new else 'MISSED'}  {kind}  {target} {change or 'removed'}: {new[0] if new else '-'}")
    return missed


def self_test_points(points: list[dict], lessons: list[dict]) -> int:
    """Each planted error must be caught for its own reason."""
    plants = [
        ("A1-3.9-02", None, "has 230 points"),
        ("A1-3.9-02", {"lessons": "29, 115"}, "no lesson 115"),
        ("A1-3.9-02", {"words": "страва;"}, "does not have these words"),
        ("A1-3.9-02", {"point": "A1-3.9-03"}, "listed 2 times"),
        ("A1-3.9-02", {"lessons": ""}, "no reason"),
    ]
    base, missed = collections.Counter(check_points(points, lessons)), 0
    for target, change, reason in plants:
        rows = [{**row, **(change or {})} if row["point"] == target else row
                for row in points if change or row["point"] != target]  # fmt: skip
        new = [e for e in collections.Counter(check_points(rows, lessons)) - base if reason in e]
        missed += not new
        print(f"{'caught' if new else 'MISSED'}  POINT  {target} {change or 'removed'}: {new[0] if new else '-'}")
    return missed


def page(words: list[dict], lessons: list[dict]) -> str:
    out = [
        "# The words of the A1+ course, lesson by lesson",
        "",
        f"{len(words)} words: {sum(r['status'] == 'use' for r in words)} to use, "
        f"{sum(r['status'] != 'use' for r in words)} to understand. The numbers after a word are the later "
        "lessons where it returns. 👂 means that the word is first met by ear, before its letters are taught.",
        "",
        "This page is written by `check_words.py --page` from `words.tsv`. Change the table, not the page.",
    ]
    unit = 0
    for lesson in lessons:
        if lesson["unit"] != unit:
            unit = lesson["unit"]
            out += ["", f"## Unit {unit}. {lesson['unit_title']}"]
        out += ["", f"### {lesson['lesson']}. {lesson['title']}", ""]
        if lesson["kind"] == "review":
            out.append("No new words.")
            continue
        out += [f"*{lesson['example']}*", ""]
        for status, label in (("use", "To use"), ("understand", "To understand")):
            if not any(row["lesson"] == lesson["lesson"] and row["status"] == status for row in words):
                continue
            out += [f"**{label}**", ""]
            for row in words:
                if row["lesson"] == lesson["lesson"] and row["status"] == status:
                    also = f" ({row['also']})" if row["also"] else ""
                    ear = " 👂" if row["first_met"] == "ear" else ""
                    doubt = " <!-- VERIFY -->" if row["note"].startswith("VERIFY") else ""
                    text = f"- **{row['stressed']}**{also}{ear} — {row['english']} · {row['pos']} · {row['returns']}"
                    out.append(text + doubt)
            out.append("")
        out.pop()
    return "\n".join(out) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, help="folder with vesum.db and sources.db (default: the main checkout)")
    parser.add_argument("--self-test", action="store_true", help="plant one error of each kind")
    parser.add_argument("--page", action="store_true", help="write words-by-lesson.md")
    args = parser.parse_args()
    tables = table("words.tsv"), table("lessons.tsv"), table("standard-exceptions.tsv")
    points = table("standard-points.tsv")
    readable = HERE / "words-by-lesson.md"
    if args.page:
        readable.write_text(page(*tables[:2]), encoding="utf-8")
        return 0
    if not args.data:
        git = ["git", "-C", str(HERE), "rev-parse", "--path-format=absolute", "--git-common-dir"]
        args.data = Path(subprocess.check_output(git, text=True).strip()).parent / "data"
    src = Sources(args.data)
    if args.self_test:
        return 1 if self_test(tables, src) + self_test_points(points, tables[1]) else 0
    errors = check(*tables, src) + check_points(points, tables[1])
    if not readable.exists() or readable.read_text(encoding="utf-8") != page(*tables[:2]):
        errors.append("PAGE words-by-lesson.md is out of date; run --page")
    print(counts(*tables[:2]))
    to_add = sum(bool(row["lessons"]) and row["to_add"] != "-" for row in points)
    print(f"points of the Standard: {len(points)}; still to add: {to_add}")
    print("\n".join(errors) or "All checks passed: AC-01 to AC-05 and the points of the Standard.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
