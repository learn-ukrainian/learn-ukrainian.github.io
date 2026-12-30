"""Which check of a recording may order a new one, proven on recordings with known answers.

``hearing/clips.tsv`` holds the test set and ``hearing/answers.tsv`` what each way of checking said about each clip. The
table and the rule are computed from these two files, so nobody can trust a way that its own numbers do not carry.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from collections.abc import Iterable, Sequence
from itertools import combinations
from pathlib import Path
from typing import Any

from scripts.a1_course.vowels import ACUTE, VOWELS, letters

DATA = Path(__file__).with_name("hearing")
LESSONS = Path(__file__).parents[2] / "plans/a1-course/lessons"
RIGHT, WRONG, UNSURE = "right", "wrong", "not sure"
MOST_FALSE, LEAST_FOUND = 0.02, 0.95  # false alarms among right words, wrong words found (ticket #15075)
LEAST_CLIPS = 20  # of each side; fewer say nothing about a way
REPEATS = {"listener": 4, "measure": 1, "model": 1}  # the listening model may answer differently each time; the others cannot
NAMES = {"listener": "listening model", "measure": "length, loudness and pitch", "model": "stress or letter model of today"}
KINDS = {"stress": "stress", "o": "«о» heard as «а»"}
OWNER = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/(?:issues|pull)/\d+#(?:issuecomment-|discussion_r)\d+")

Way = tuple[str, ...]
Answers = dict[str, dict[str, list[str]]]


# ---------- The rule ----------


def verdict(way: str, answers: Sequence[str]) -> str:
    """One way about one recording. Repeats that contradict each other, or are missing, leave it open."""
    whole = way in REPEATS and len(answers) == REPEATS[way] and len(set(answers)) == 1
    return answers[0] if whole and answers[0] in (RIGHT, WRONG) else UNSURE


def together(heard: dict[str, list[str]], way: Way) -> str:
    """Several ways decide only what all of them say."""
    said = {verdict(one, heard.get(one, ())) for one in way}
    return said.pop() if len(said) == 1 else UNSURE


def interval(hits: int, of: int) -> tuple[float, float]:
    """The 95 percent interval of a share, after Wilson."""
    if not of:
        return 0.0, 1.0
    z, share = 1.959964, hits / of
    middle, room = share + z * z / (2 * of), z * math.sqrt(share * (1 - share) / of + z * z / (4 * of * of))
    return max(0.0, (middle - room) / (1 + z * z / of)), min(1.0, (middle + room) / (1 + z * z / of))


def confirmed(clip: dict[str, str], heard: dict[str, list[str]], way: Way) -> bool:
    """Whether the known answer of a clip may be counted for ``way``. What a person said is known. A computer voice does
    not always say what was ordered, so every other way, never the one under test, must hear the same."""
    if clip["voice"] == "person":
        return True
    truth = WRONG if clip["wrong"] == "yes" else RIGHT
    return {verdict(one, said) for one, said in heard.items() if one not in way} == {truth}


def count(clips: Iterable[dict[str, str]], answers: Answers, way: Way) -> dict[str, int]:
    """Right and wrong clips, false alarms, faults found, and how often the way was not sure."""
    found = Counter({name: 0 for name in ("right", "false", "right_open", "wrong", "found", "wrong_open")})
    for clip in clips:
        heard = answers.get(clip["id"], {})
        if not confirmed(clip, heard, way):
            continue
        said, side = together(heard, way), "wrong" if clip["wrong"] == "yes" else "right"
        found[side] += 1
        found[side + "_open"] += said == UNSURE
        found["found" if side == "wrong" else "false"] += said == WRONG
    return dict(found)


def good_enough(numbers: dict[str, int]) -> bool:
    if min(numbers["right"], numbers["wrong"]) < LEAST_CLIPS:
        return False
    return numbers["false"] <= MOST_FALSE * numbers["right"] and numbers["found"] >= LEAST_FOUND * numbers["wrong"]


def all_ways(clips: Iterable[dict[str, str]], answers: Answers) -> list[Way]:
    """Each way that answered about these clips alone, and the listening model together with each other one."""
    used = {way for clip in clips for way in answers.get(clip["id"], {})}
    names = [name for name in NAMES if name in used]
    return [(one,) for one in names] + [pair for pair in combinations(names, 2) if "listener" in pair]


def trusted(clips: list[dict[str, str]], answers: Answers, kind: str) -> list[Way]:
    """The ways that may say “wrong” about this kind of fault, the best first. Empty: only the owner's ear decides."""
    own = [clip for clip in clips if clip["kind"] == kind]
    good = [(way, numbers) for way in all_ways(own, answers) if good_enough(numbers := count(own, answers, way))]
    return [way for way, numbers in sorted(good, key=lambda g: (g[1]["false"] / g[1]["right"], -g[1]["found"] / g[1]["wrong"]))]


def decide(heard: dict[str, list[str]], ways: list[Way]) -> str:
    """What happens with a recording: “wrong” may order a new one, “right” keeps it, “not sure” goes to the owner's ear and
    orders nothing. Without a trusted way a complaint is never more than “not sure”."""
    if ways:
        return together(heard, ways[0])
    return RIGHT if heard and all(verdict(way, said) == RIGHT for way, said in heard.items()) else UNSURE


# ---------- Asking about new recordings ----------

# The numbers of the listening model hold for this model and these very words. Another one is another way and needs its own trial.
LISTENER = "gemini-3.8-flash"
ASK = {
    "stress": "Listen to this short Ukrainian recording. One of its words can be stressed in two ways. Which of the two do you "
    "hear? The stressed vowel carries the accent mark; it is longer, louder or higher than the others.",
    "o": "Listen to this short Ukrainian recording. The word «{}» stands in it. What is the last vowel of that word, as spoken?",
}


def question(name: str, file: Path, word: str, kind: str) -> dict[str, Any]:
    """One closed question. The first choice is the right one; the program that asks turns the two round in every other repeat."""
    bare, marks = word.replace(ACUTE, ""), word.count(ACUTE)
    if kind == "o":
        if not letters(word).endswith("о"):
            raise ValueError(f"“{word}” does not end in «о»")
        choices = ["a rounded [o]", "an open [a]"]
    else:
        own = word.find(ACUTE) - 1
        others = [i for i, letter in enumerate(bare) if letter.lower() in VOWELS and i != own]
        if marks != 1 or not others:
            raise ValueError(f"“{word}” needs one stress mark and two vowels")
        choices = [word, " or ".join(bare[: i + 1] + ACUTE + bare[i + 1 :] for i in others)]
    return {"id": name, "file": str(file), "ask": ASK[kind].format(bare), "options": choices, "kind": kind}


def replies(asked: list[dict[str, Any]], said: Iterable[dict[str, Any]]) -> dict[str, list[str]]:
    """The answers to each question in the words of the rule. An answer that is not one of the two choices is not sure, and
    one of another model does not count."""
    choices = {ask["id"]: ask["options"] for ask in asked}
    found: dict[str, dict[int, str]] = {name: {} for name in choices}
    for row in said:
        if row.get("id") in choices and row.get("model") == LISTENER and row.get("answer"):
            right, wrong = choices[row["id"]]
            found[row["id"]][row["repeat"]] = {right: RIGHT, wrong: WRONG}.get(row["answer"], UNSURE)
    return {name: [by_repeat[n] for n in sorted(by_repeat)] for name, by_repeat in found.items()}


# ---------- The test set and its table ----------


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as lines:
        return list(csv.DictReader(lines, delimiter="\t", quoting=csv.QUOTE_NONE))


def known(folder: Path = DATA) -> tuple[list[dict[str, str]], Answers]:
    """The clips, and for each clip and way the answers to all repeats."""
    answers: Answers = {}
    for row in rows(folder / "answers.tsv"):
        answers.setdefault(row["id"], {}).setdefault(row["way"], []).append(row["answer"])
    return rows(folder / "clips.tsv"), answers


def share(hits: int, of: int) -> str:
    if not of:
        return "–"
    low, high = interval(hits, of)
    return f"{hits} of {of} = {100 * hits / of:.1f}% ({100 * low:.0f}–{100 * high:.0f})"


def way_name(way: Way) -> str:
    return " + ".join(NAMES[one] for one in way)


CASES = (
    ("people", "voice", "person"),
    ("computer voices", "voice", "computer"),
    ("the word alone", "place", "alone"),
    ("beginning of a sentence", "place", "start"),
    ("middle of a sentence", "place", "middle"),
    ("end of a sentence", "place", "end"),
    ("women", "sex", "woman"),
    ("men", "sex", "man"),
)


def table(clips: list[dict[str, str]], answers: Answers) -> str:
    """Missed faults and false alarms for each way, then for each kind of case. In brackets the 95 percent interval."""
    lines = []
    for kind, title in KINDS.items():
        own, good = [clip for clip in clips if clip["kind"] == kind], trusted(clips, answers, kind)
        if not own:
            continue
        ways = all_ways(own, answers)
        lines += [f"### {title[0].upper()}{title[1:]}", ""]
        lines += ["| Way | False alarms among right words | Missed faults among wrong words | Not sure: right, wrong | Counts |", "| --- | --- | --- | --- | --- |"]
        for way in ways:
            n = count(own, answers, way)
            unsure = f"{n['right_open']} of {n['right']}, {n['wrong_open']} of {n['wrong']}"
            missed = share(n["wrong"] - n["found"], n["wrong"])
            lines.append(f"| {way_name(way)} | {share(n['false'], n['right'])} | {missed} | {unsure} | {'yes' if way in good else 'no'} |")
        for side, what in (("false", "False alarms"), ("missed", "Missed faults")):
            lines += ["", f"{what} by case:", "", "| Case | " + " | ".join(map(way_name, ways)) + " |", "| --- |" + " --- |" * len(ways)]
            for name, column, value in CASES:
                part = [clip for clip in own if clip[column] == value]
                cells = []
                for way in ways:
                    n = count(part, answers, way)
                    cells.append(share(n["false"], n["right"]) if side == "false" else share(n["wrong"] - n["found"], n["wrong"]))
                if set(cells) != {"–"}:
                    lines.append(f"| {name} | " + " | ".join(cells) + " |")
        lines.append("")
        lines += [f"May order a recording: {'; '.join(map(way_name, good)) or 'none. The owner’s ear decides.'}", ""]
    return "\n".join(lines)


# ---------- A list of new recordings ----------

HEARD = re.compile(r"stress|sounds like|pronounc|vowel|«?[оа]»? (?:for|as|instead)|may be|perhaps|unclear|doubt", re.IGNORECASE)
CHECKS = ("scripts.a1_course.takes", "scripts.a1_course.sound")  # they find what needs no ear: a missing line, a cut, silence
NEW, CHANGED = "\0new", "\0changed"  # no reason can have these names
FILE = re.compile(r"audio/a1/lesson-\d{2,3}/[\w-]+\.mp3")


def proof_fault(fault: Any, clips: list[dict[str, str]], answers: Answers) -> str | None:
    """Why a named fault is not proven; None when it is. Proofs: the owner's comment, a trusted way of ``decide`` about this
    very file, or a check that counts and measures."""
    if not isinstance(fault, dict) or not FILE.fullmatch(str(fault.get("file", ""))):
        return "names no recording of the course"
    if not str(fault.get("wrong") or "").strip():
        return "does not say what is wrong"
    proof = fault.get("proof")
    if not isinstance(proof, dict):
        return "has no proof"
    if OWNER.fullmatch(str(proof.get("owner", ""))):
        return None
    if proof.get("check") in CHECKS:
        says = str(proof.get("says") or "").strip()
        if not says:
            return "does not quote the check"
        return "a doubt about a sound is no proof; let a person hear it" if HEARD.search(f"{says} {fault['wrong']}") else None
    heard, kind = proof.get("answers"), proof.get("kind")
    if not isinstance(heard, dict) or kind not in KINDS or not re.fullmatch("[0-9a-f]{64}", str(proof.get("sha256", ""))):
        return "has no proof that counts"
    ways = trusted(clips, answers, kind)
    if not ways:
        return f"no way of checking is proven for {KINDS[kind]}; it goes to the owner's ear"
    said = decide(heard, ways)
    return None if said == WRONG else f"the check says “{said}”; “not sure” goes to the owner's ear"


def on_file(lesson: str) -> set[str]:
    """The names of the recordings a lesson already has."""
    path = LESSONS / f"lesson-{lesson}" / "recordings.tsv"
    return {Path(row["file"]).stem for row in rows(path)} if re.fullmatch(r"\d{2,3}", lesson) and path.is_file() else set()


def order_faults(jobs: Any, clips: list[dict[str, str]], answers: Answers) -> tuple[list[str], dict[str, Counter[str]]]:
    """What stops a request list, and for each lesson how many lines are recorded again, with the reason, or are new."""
    faults: list[str] = []
    lessons: dict[str, Counter[str]] = {}
    if not isinstance(jobs, list) or not jobs:
        return ["the list holds no request"], lessons
    for job in jobs:
        name = job.get("name", "?") if isinstance(job, dict) else "?"
        lines = job.get("lines") if isinstance(job, dict) else None
        if not isinstance(lines, list) or not lines:
            faults.append(f"{name}: holds no line")
            continue
        for line in lines:
            where = f"{name}, {line.get('file', '?') if isinstance(line, dict) else '?'}"
            fault, new = (line.get("fault"), line.get("never_recorded")) if isinstance(line, dict) else (None, None)
            tally = lessons.setdefault(str(job.get("lesson", "?")), Counter())
            if fault is None and isinstance(new, str) and new.strip():
                tally[NEW if str(line.get("file")) not in on_file(str(job.get("lesson", ""))) else CHANGED] += 1
            elif fault is None:
                faults.append(f"{where}: names no proven fault, and not that it was never recorded")
            elif new:
                faults.append(f"{where}: is either new or recorded again, not both")
            elif why := proof_fault(fault, clips, answers):
                faults.append(f"{where}: {why}")
            else:
                tally[str(fault["wrong"]).strip()] += 1
    return faults, lessons


def _ask(words: Path, out: Path) -> int:
    try:
        with words.open(encoding="utf-8", newline="") as lines:
            table_ = [row for row in csv.reader(lines, delimiter="\t", quoting=csv.QUOTE_NONE) if row]
        found = [question(f"{out.stem}-{n:03d}", words.parent / file, word, kind) for n, (file, word, kind) in enumerate(table_, 1)]
        if missing := [ask["file"] for ask in found if not Path(ask["file"]).is_file()]:
            raise ValueError(f"no file {missing[0]}")
    except (OSError, ValueError, KeyError) as error:
        print(f"hearing: {words}: {error}", file=sys.stderr)
        return 2
    out.write_text(json.dumps(found, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(found)} questions, {REPEATS['listener']} repeats each")
    return 0


def _judge(questions: Path, said: Path, clips: list[dict[str, str]], answers: Answers) -> int:
    try:
        asked = json.loads(questions.read_text(encoding="utf-8"))
        with said.open(encoding="utf-8") as lines:
            heard = replies(asked, map(json.loads, lines))
        shas = {ask["id"]: hashlib.sha256(Path(ask["file"]).read_bytes()).hexdigest() for ask in asked}
    except (OSError, ValueError, KeyError) as error:
        print(f"hearing: {type(error).__name__}: {error}", file=sys.stderr)
        return 2
    results: Counter[str] = Counter()
    for ask in asked:
        by_way = {"listener": heard[ask["id"]]}
        result = decide(by_way, trusted(clips, answers, ask["kind"]))
        results[result] += 1
        where = f"{ask['options'][0]}\t{ask['file']}"
        if result == WRONG:
            proof = {"kind": ask["kind"], "sha256": shas[ask["id"]], "answers": by_way}
            print(f"wrong\t{where}\t{json.dumps({'proof': proof}, ensure_ascii=False)}")
        else:
            print(f"{'no doubt' if result == RIGHT else 'for the owner’s ear'}\t{where}")
    print(f"{results[RIGHT]} without a doubt, {results[WRONG]} wrong, {results[UNSURE]} for the owner’s ear")
    return 1 if results[WRONG] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Show how often each check of a recording is right, and refuse new recordings without a proven fault.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Examples:\n"
        "  .venv/bin/python -m scripts.a1_course.hearing table\n"
        "  .venv/bin/python -m scripts.a1_course.hearing ask words.tsv questions.json\n"
        "  .venv/bin/python -m scripts.a1_course.hearing judge questions.json answers.jsonl\n"
        "  .venv/bin/python -m scripts.a1_course.hearing order retake-61.json retake-62.json\n"
        "A request list is the JSON for the recording program. Each line of it also holds either\n"
        '  "never_recorded": "why there is no recording yet", or\n'
        '  "fault": {"file": "audio/a1/lesson-02/guest.mp3", "wrong": "says «Окса́ни»", "proof": PROOF}, with PROOF one of\n'
        '    {"owner": "address of the comment in which the owner says so"}\n'
        '    {"check": "scripts.a1_course.takes", "says": "line 2 lacks «це»"}   (never for a doubt about a sound)\n'
        '    {"kind": "stress", "sha256": "of the file", "answers": {"listener": ["wrong", "wrong", "wrong", "wrong"]}}\n'
        "Outputs: table prints Markdown; ask writes the questions; judge prints a line for each recording; order prints each refused line, then the count for each lesson.\n"
        "Exit codes: 0 done, 1 a recording is wrong or a list is refused, 2 wrong use.\n"
        "Related: plans/a1-course/README.md, “Which check may order a recording”",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("table", help="missed faults and false alarms of each way, from the stored answers")
    order = commands.add_parser("order", help="refuse a request list with an unproven line and count what is recorded again")
    order.add_argument("lists", type=Path, nargs="+", help="the request lists, JSON")
    ask = commands.add_parser("ask", help="write the closed questions about new recordings for the listening model")
    ask.add_argument("list", type=Path, help="file, word with its stress mark, and stress or o, with tabs; files lie beside the list")
    ask.add_argument("questions", type=Path, help="the question file to write, JSON")
    judge = commands.add_parser("judge", help="say for each recording: no doubt, wrong with its proof, or for the owner's ear")
    judge.add_argument("questions", type=Path, help="the question file")
    judge.add_argument("answers", type=Path, help="the answers of the listening model, one JSON object on a line")
    args = parser.parse_args(argv)
    clips, answers = known()
    if args.command == "table":
        print(table(clips, answers))
        return 0
    if args.command == "ask":
        return _ask(args.list, args.questions)
    if args.command == "judge":
        return _judge(args.questions, args.answers, clips, answers)
    faults: list[str] = []
    total: dict[str, Counter[str]] = {}
    for path in args.lists:
        try:
            jobs = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            print(f"hearing: cannot read {path}: {type(error).__name__}", file=sys.stderr)
            return 2
        found, lessons = order_faults(jobs, clips, answers)
        faults += [f"{path.name}: {fault}" for fault in found]
        for lesson, tally in lessons.items():
            total.setdefault(lesson, Counter()).update(tally)
    for fault in faults:
        print(f"refused: {fault}")
    for lesson, tally in sorted(total.items()):
        again = {why: n for why, n in tally.items() if why not in (NEW, CHANGED)}
        reasons = "; ".join(f"{n} × {why}" for why, n in sorted(again.items()))
        print(f"lesson {lesson}: {sum(again.values())} recorded again{f' ({reasons})' if reasons else ''}, {tally[NEW]} new, "
              f"{tally[CHANGED]} called new although a recording has that name")
    return 1 if faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
