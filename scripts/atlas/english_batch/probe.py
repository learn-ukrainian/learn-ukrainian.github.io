"""Measure which batch size gives the best English meanings from Gemini Neon and GPT Sol (#14568).

Use it to write the order files of the trial and to turn the finished answers into one table. It starts no task
and calls no model: the lead starts each order. README.md has the plan and the reasons for it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sqlite3
import unicodedata
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from lu_machinery.lib.readonly_sqlite import SQLiteConnection, open_readonly

HERE = Path(__file__).resolve().parent
TESTSET = HERE / "testset.jsonl"
TESTSET_SHA = HERE / "testset.sha256"
PICKS = HERE / "picks.tsv"
CONTROLS = HERE / "controls.jsonl"
INSTRUCTION = HERE / "instruction.md"
SAMPLES = HERE / "samples"

CARD = "learn-ukrainian/learn-ukrainian.github.io#14568"
SHUFFLE_SEED = "english-batch-v1"
SIZES = (200, 100, 50, 25, 10)
TRIAL_SIZES = SIZES[:-1]  # 10 is a follow-up, ordered only when 25 beats 50
SHARED_ROWS = 100  # every size answers these rows; only the one request of 200 goes past them
OVERHEAD_TOKENS = 30000  # assumed fixed tokens per request: rules, agent prompt, tool calls
SOURCES = ("ULIF", "СУМ-20", "ВТС", "Фразеологічний словник")
VERDICTS = ("ok", "wrong", "thin")

MODELS = {"neon": "gemini-4-neon-high", "sol": "gpt-6.2-sol"}

LINE = re.compile(r"^\W*(w\d{3})\W*\|(.*)$")


# ---------------------------------------------------------------- test set


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_testset(path: Path = TESTSET, sha_path: Path | None = TESTSET_SHA) -> list[dict]:
    """Read the frozen rows; refuse a file whose SHA-256 differs from the frozen one."""
    if sha_path is not None:
        frozen = sha_path.read_text(encoding="utf-8").split()[0]
        if file_sha256(path) != frozen:
            raise SystemExit(f"{path.name} does not match {sha_path.name}: re-freeze or restore it")
    return read_jsonl(path, ("id", "category", "word", "class", "meaning", "source", "ref"))


def read_jsonl(path: Path, required: tuple[str, ...]) -> list[dict]:
    """Read JSON-lines objects that each carry ``required`` string fields; refuse anything else by line."""
    rows = []
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise SystemExit(f"{path.name}:{number}: not JSON ({exc})") from exc
        if not isinstance(row, dict) or any(not isinstance(row.get(key), str) for key in required):
            raise SystemExit(f"{path.name}:{number}: needs string fields {', '.join(required)}")
        rows.append(row)
    return rows


def read_json_object(path: Path) -> dict:
    """A stored JSON object, or ``{}`` when the file is missing, unreadable JSON or not an object."""
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


def normalize_word(text: str) -> str:
    """Compare echoed words: no stress marks, one apostrophe, lower case, single spaces."""
    text = unicodedata.normalize("NFD", text).replace("\u0301", "")
    text = re.sub(r"[’ʼ`′]", "'", unicodedata.normalize("NFC", text))
    return " ".join(text.lower().split())


def _stress(text: str) -> str:
    """Convert the phraseological dictionary's [']а[/'] markup into a combining acute."""
    return re.sub(r"\['\](.)\[/'\]", "\\1\u0301", text)


def _segments(gloss: str) -> list[str]:
    gloss = gloss.strip()
    if gloss.startswith("(") and gloss.endswith(")"):
        gloss = gloss[1:-1]
    return [part.strip() for part in gloss.split(";") if part.strip()]


def _ulif(db: SQLiteConnection, lemma: str, homonym: int | None) -> list[sqlite3.Row]:
    rows = db.execute(
        "SELECT id, homonym_index, canonical_headword, grammatical_label, sense_gloss FROM ulif_dictua_entries "
        "WHERE normalized_query = ? AND status = 'ok' ORDER BY homonym_index", (lemma,)).fetchall()
    return [r for r in rows if homonym is None or r["homonym_index"] == homonym]


def _sum20(db: SQLiteConnection, lemma: str) -> tuple[str, list[str]] | None:
    row = db.execute("SELECT source_url, senses_json FROM sum20_mirror_articles WHERE lemma = ? OR headword = ? "
                     "ORDER BY id LIMIT 1", (lemma, lemma)).fetchone()
    if row is None:
        return None
    article = json.loads(row["senses_json"])
    raw = article.get("senses") if isinstance(article, dict) else None
    senses = [s["definition"].strip().lstrip(". ").rstrip(";, ") for s in raw or []
              if isinstance(s, dict) and isinstance(s.get("definition"), str)]
    return row["source_url"], [s for s in senses if s]


def _vts(db: SQLiteConnection, lemma: str) -> tuple[str, str] | None:
    row = db.execute("SELECT source_url, text FROM slovnyk_me_entries WHERE dictionary_slug = 'vts' "
                     "AND normalized_word = ? ORDER BY id LIMIT 1", (lemma,)).fetchone()
    return None if row is None else (row["source_url"], row["text"].strip())


def _vts_sense(article: str, sense: int) -> str:
    """First sentence of numbered sense ``sense`` in a ВТС article, from its first capital letter."""
    parts = re.split(r"\d+》", article)
    if len(parts) <= sense:
        return ""
    body = parts[sense].split("||")[0].split("Джерело:")[0]
    start = re.search(r"[А-ЯІЇЄҐ]", body)
    if start is None:
        return ""
    sentence = re.split(r"(?<=\.)\s+(?=[А-ЯІЇЄҐ])", body[start.start():].strip())[0]
    return sentence.strip()


def resolve_pick(db: SQLiteConnection, pick: dict) -> dict:
    """Turn one ``picks.tsv`` line into a test row with ONE Ukrainian meaning from a named source."""
    lemma, opts = pick["lemma"], pick["opts"]
    if pick["category"] == "idiom":
        row = db.execute("SELECT id, definition FROM frazeolohichnyi WHERE id = ?", (int(opts["id"]),)).fetchone()
        definition = _stress(row["definition"]) if row else ""
        if not row or opts["m"] not in definition:
            raise SystemExit(f"idiom {lemma!r}: meaning not found verbatim in frazeolohichnyi id {opts.get('id')}")
        return {"word": opts.get("w", lemma), "class": "фразеологізм", "meaning": opts["m"],
                "source": "Фразеологічний словник", "ref": f"frazeolohichnyi:{row['id']}"}
    homonym = int(opts["h"]) if "h" in opts else None
    lookup = opts.get("q", lemma)  # meaning lookup lemma when the dictionary files the word elsewhere (ж → же)
    sense = int(opts.get("s", "1"))
    entries = _ulif(db, lemma, homonym)
    entries = [e for e in entries if not e["canonical_headword"][:1].isupper()] or entries
    if not entries:
        raise SystemExit(f"{lemma!r}: no ULIF entry (h={homonym})")
    entry = entries[0]
    word, klass = entry["canonical_headword"], entry["grammatical_label"]
    glosses = _segments(entry["sense_gloss"])
    if opts.get("src", "auto") == "auto" and glosses:
        meaning, source, ref = glosses[sense - 1], "ULIF", f"ulif:{entry['id']}"
    elif opts.get("src", "auto") in ("auto", "sum20") and (found := _sum20(db, lookup)) and found[1]:
        meaning, source, ref = found[1][sense - 1], "СУМ-20", found[0]
    elif (vts := _vts(db, lookup)) is not None:
        meaning = opts.get("m") or _vts_sense(vts[1], sense)
        if not meaning or meaning not in vts[1]:
            raise SystemExit(f"{lemma!r}: ВТС article needs m=<verbatim meaning>; article: {vts[1][:300]}")
        source, ref = "ВТС", vts[0]
    else:
        raise SystemExit(f"{lemma!r}: no meaning in ULIF, СУМ-20 or ВТС")
    return {"word": word, "class": klass, "meaning": meaning, "source": source, "ref": ref}


def read_picks(path: Path = PICKS) -> list[dict]:
    picks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        category, lemma, *rest = line.split("\t")
        opts = dict(part.split("=", 1) for part in rest if "=" in part)
        picks.append({"category": category, "lemma": lemma, "opts": opts})
    return picks


def freeze(db_path: Path, picks_path: Path = PICKS, out: Path = TESTSET, sha_out: Path = TESTSET_SHA) -> str:
    db = cast(SQLiteConnection, open_readonly(db_path))
    db.row_factory = sqlite3.Row
    rows, errors = [], []
    for pick in read_picks(picks_path):
        try:
            rows.append({"category": pick["category"], **resolve_pick(db, pick)})
        except SystemExit as exc:
            errors.append(str(exc))
    if errors:
        raise SystemExit("\n".join(errors))
    random.Random(SHUFFLE_SEED).shuffle(rows)
    lines = [json.dumps({"id": f"w{n:03d}", **row}, ensure_ascii=False) for n, row in enumerate(rows, 1)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    digest = file_sha256(out)
    sha_out.write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    return digest


# ---------------------------------------------------------------- requests


@dataclass(frozen=True)
class Request:
    model: str
    size: int
    index: int  # 1-based within the run
    rows: tuple[dict, ...]

    @property
    def name(self) -> str:
        return f"{self.model}-s{self.size:03d}-r{self.index:02d}"


def plan_requests(rows: list[dict], sizes: Iterable[int] = SIZES) -> list[Request]:
    requests = []
    for model in MODELS:
        for size in sizes:
            pool = rows[:max(size, SHARED_ROWS)]
            for index, start in enumerate(range(0, len(pool), size), 1):
                requests.append(Request(model, size, index, tuple(pool[start:start + size])))
    return requests


def order_id(label: str, request: Request) -> str:
    """The order's file name and the task ID to start it with; the run label keeps two runs apart."""
    return f"{label}-{request.name}"


def render_prompt(request: Request) -> str:
    instruction = INSTRUCTION.read_text(encoding="utf-8")
    body = "\n".join(f"{r['id']} | {r['word']} | {r['class']} | {r['meaning']} ({r['source']})" for r in request.rows)
    return (f"Card: {CARD}\nDelivery: reply\n\n# English meanings, {len(request.rows)} rows\n\n"
            f"This task is read-only. The answer lines in the reply are the whole result.\n\n"
            f"{instruction.strip()}\n\n## Rows\n\n{body}\n")


def estimate_tokens(request: Request) -> int:
    """Rough: about 3 characters per token for mixed Cyrillic text, 20 output tokens per row, plus overhead."""
    return OVERHEAD_TOKENS + len(render_prompt(request)) // 3 + 20 * len(request.rows)


def write_orders(requests: list[Request], label: str, out: Path) -> str:
    """Write one complete brief per request; return the list of orders and the cost per model."""
    out.mkdir(parents=True, exist_ok=True)
    lines = []
    for request in requests:
        path = out / f"{order_id(label, request)}.md"
        path.write_text(render_prompt(request), encoding="utf-8")
        lines.append(f"{path.name}\t{MODELS[request.model]}")
    for model in MODELS:
        mine = [r for r in requests if r.model == model]
        lines.append(f"{model}: {len(mine)} requests, {sum(len(r.rows) for r in mine)} meanings, "
                     f"~{sum(map(estimate_tokens, mine)):,} tokens")
    return "\n".join(lines)


# ---------------------------------------------------------------- scoring


@dataclass
class Answer:
    id: str
    echo: str
    english: str
    alt: str
    sure: bool


def parse_reply(text: str) -> list[Answer]:
    answers = []
    for line in text.splitlines():
        match = LINE.match(line.strip().strip("`"))
        if not match:
            continue
        fields = [f.strip() for f in match.group(2).rstrip().rstrip("|").split("|")]
        echo = fields[0]
        english = fields[1] if len(fields) > 1 else ""
        alt = fields[2] if len(fields) > 3 else ""
        flag = fields[-1].lower() if len(fields) > 2 else ""
        answers.append(Answer(match.group(1), echo, english, alt, flag == "sure"))
    return answers


def score_request(request: Request, text: str) -> dict:
    """Automatic checks for one reply: missing, doubled, swapped, foreign ids and empty answers."""
    expected = {r["id"]: normalize_word(r["word"]) for r in request.rows}
    by_word = {word: rid for rid, word in expected.items()}
    answers = parse_reply(text)
    counts = Counter(a.id for a in answers)
    first: dict[str, Answer] = {}
    for a in answers:
        first.setdefault(a.id, a)
    swapped = sorted(rid for rid, a in first.items() if rid in expected and normalize_word(a.echo) != expected[rid]
                     and by_word.get(normalize_word(a.echo), rid) != rid)
    usable = {rid: a for rid, a in first.items() if rid in expected and rid not in swapped and a.english}
    return {
        "missing": sorted(set(expected) - set(counts)),
        "doubled": sorted(rid for rid, n in counts.items() if n > 1),
        "foreign": sorted(set(counts) - set(expected)),
        "swapped": swapped,
        "empty": sorted(rid for rid, a in first.items() if rid in expected and not a.english),
        "not_sure": sorted(rid for rid, a in usable.items() if not a.sure),
        "answers": {rid: {"english": a.english, "alt": a.alt} for rid, a in usable.items()},
    }


def gloss_key(english: str, alt: str = "") -> frozenset[str]:
    out = set()
    for part in (english, alt):
        text = re.sub(r"[^\w\s'-]", " ", part.lower())
        text = re.sub(r"^(to|a|an|the)\s+", "", " ".join(text.split()))
        if text:
            out.add(text)
    return frozenset(out)


def agree(a: dict, b: dict) -> bool:
    return bool(gloss_key(a["english"], a["alt"]) & gloss_key(b["english"], b["alt"]))


def answer_id(meaning_id: str, english: str, alt: str) -> str:
    return hashlib.sha256(f"{meaning_id}\n{english.strip().lower()}\n{alt.strip().lower()}".encode()).hexdigest()[:10]


# ---------------------------------------------------------------- finished answers


def read_answers(folder: Path, label: str, requests: list[Request]) -> tuple[dict[str, dict], list[str]]:
    """Score the finished answers in ``folder``; also name the files that belong to no order of this run.

    The dispatcher keeps a task record ``X.json`` beside its reply ``X.result``. The record's ``task_id`` names the
    order (a second try adds ``-2``) and its ``model`` must be the one the order is for.
    """
    if not folder.is_dir():
        raise SystemExit(f"{folder}: no such folder of answers")
    orders = {order_id(label, r): r for r in requests}
    results: dict[str, dict] = {}
    strays = []
    for stem in sorted({p.stem for p in folder.iterdir() if p.suffix in (".json", ".result")}):
        record = read_json_object(folder / f"{stem}.json")
        request = orders.get(re.sub(r"(-r\d\d)-\d+$", r"\1", str(record.get("task_id"))))
        if request is None or record.get("model") != MODELS[request.model]:
            strays.append(stem)
            continue
        reply = folder / f"{stem}.result"
        if record.get("status") != "done" or not reply.is_file():
            continue  # a failed try: its request stays unanswered unless another try finished
        if request.name in results:
            raise SystemExit(f"{stem}: second finished answer to {request.name}; keep one of them in {folder}")
        results[request.name] = {**score_request(request, reply.read_text(encoding="utf-8")),
                                 "tokens": usage_tokens(record.get("usage")), "seconds": record.get("duration_s")}
    return results, strays


def usage_tokens(usage: object) -> int | None:
    """Total tokens from a task record's ``usage``; ``None`` when the record does not say."""
    counts = {k: v for k, v in usage.items() if isinstance(v, int)} if isinstance(usage, dict) else {}
    parts: list[int] = [counts[key] for key in ("input_tokens", "output_tokens") if key in counts]
    total: int | None = counts.get("total_tokens", sum(parts) if parts else None)
    return total


# ---------------------------------------------------------------- blind sheet and table


def write_sheet(rows: list[dict], requests: list[Request], results: dict[str, dict], controls: list[dict],
                sheet: Path, key: Path) -> int:
    """Join all answers per meaning without model or size; plant the control answers among them."""
    by_meaning: dict[str, dict[str, dict]] = {r["id"]: {} for r in rows}
    for request in requests:
        for rid, ans in results.get(request.name, {}).get("answers", {}).items():
            aid = answer_id(rid, ans["english"], ans["alt"])
            slot = by_meaning[rid].setdefault(aid, {**ans, "from": [], "control": None})
            slot["from"].append(request.name)
    for control in controls:
        aid = answer_id(control["id"], control["english"], control.get("alt", ""))
        slot = by_meaning[control["id"]].setdefault(
            aid, {"english": control["english"], "alt": control.get("alt", ""), "from": [], "control": None})
        slot["control"] = control["verdict"]
    lines = ["meaning_id\tword\tclass\tmeaning_uk\tanswer_id\tenglish\talt\tverdict\tnote"]
    key_rows = {}
    for row in rows:
        for aid in sorted(by_meaning[row["id"]]):
            slot = by_meaning[row["id"]][aid]
            lines.append("\t".join([row["id"], row["word"], row["class"], row["meaning"], aid,
                                    slot["english"], slot["alt"], "", ""]))
            key_rows[aid] = {"meaning_id": row["id"], "from": slot["from"], "control": slot["control"]}
    sheet.write_text("\n".join(lines) + "\n", encoding="utf-8")
    key.write_text(json.dumps(key_rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(lines) - 1


def read_verdicts(sheet: Path) -> dict[str, str]:
    verdicts = {}
    lines = sheet.read_text(encoding="utf-8").splitlines()
    header = lines[0].split("\t")
    for line in lines[1:]:
        cells = dict(zip(header, line.split("\t"), strict=False))
        verdict = cells.get("verdict", "").strip().lower()
        if verdict in VERDICTS:
            verdicts[cells["answer_id"]] = verdict
    return verdicts


def build_table(requests: list[Request], results: dict[str, dict], strays: Iterable[str] = (),
                verdicts: dict[str, str] | None = None, key: dict | None = None) -> str:
    """One line per model and size over the shared rows; the rest of the 200 gets its own line."""
    lines = ["| model | size | rows | requests | answered | missing | doubled | swapped | empty | wrong | thin | faults "
             "| foreign | not sure | agree | tokens / 1000 | minutes / 1000 |", "|" + "---|" * 17]
    pooled: dict[tuple[str, int], dict[str, dict]] = {(m, size): {} for m in MODELS for size in SIZES}
    for request in requests:
        pooled[request.model, request.size].update(results.get(request.name, {}).get("answers", {}))
    for model, other in (tuple(MODELS), tuple(MODELS)[::-1]):
        for size in SIZES:
            group = [r for r in requests if r.model == model and r.size == size]
            ids = [row["id"] for r in group for row in r.rows]
            for part in filter(None, (ids[:SHARED_ROWS], ids[SHARED_ROWS:])):
                span = f"{part[0]}–{part[-1]}"
                if not any(r.name in results for r in group):
                    lines.append(f"| {model} | {size} | {span} | 0/{len(group)} |" + " |" * 13)
                    continue
                counts = _count_part(set(part), group, results, pooled[model, size], pooled[other, size], verdicts)
                lines.append(f"| {model} | {size} | {span} | {counts}")
    if strays:
        lines.append(f"\nNot counted, from another run or without a task record: {', '.join(strays)}")
    if verdicts is not None and key is not None:
        controls = [(aid, k["control"]) for aid, k in key.items() if k.get("control")]
        hits = sum(verdicts.get(aid) == expected for aid, expected in controls)
        lines.append(f"\nReader control: {hits}/{len(controls)} planted answers judged as settled beforehand; "
                     f"{len(set(key) - set(verdicts))} of {len(key)} answers have no verdict.")
    return "\n".join(lines)


def _count_part(part: set[str], group: list[Request], results: dict[str, dict], mine: dict[str, dict],
                theirs: dict[str, dict], verdicts: dict[str, str] | None) -> str:
    """The table cells from ``requests`` on, for the rows in ``part``; ``theirs`` are the other model's answers."""
    done = [results[r.name] for r in group if r.name in results]
    n = {field: sum(rid in part for d in done for rid in d[field])
         for field in ("missing", "doubled", "swapped", "empty", "not_sure")}
    n["missing"] += sum(row["id"] in part for r in group if r.name not in results for row in r.rows)
    answers = {rid: a for rid, a in mine.items() if rid in part}
    judged = Counter((verdicts or {}).get(answer_id(rid, a["english"], a["alt"])) for rid, a in answers.items())
    wrong, thin = (judged["wrong"], judged["thin"]) if verdicts is not None else ("?", "?")
    faults = n["missing"] + n["swapped"] + n["empty"] + judged["wrong"] + judged["thin"]
    both = answers.keys() & theirs.keys()
    agreed = f"{sum(agree(answers[rid], theirs[rid]) for rid in both)}/{len(both)}" if both else "—"
    rows = sum(len(r.rows) for r in group if r.name in results)
    tokens = [d["tokens"] for d in done if d["tokens"] is not None]
    seconds = [d["seconds"] for d in done if isinstance(d["seconds"], (int, float))]
    per_k_tokens = f"{sum(tokens) * 1000 // rows:,}" if len(tokens) == len(done) else "?"
    per_k_min = f"{sum(seconds) / 60 * 1000 / rows:.0f}" if len(seconds) == len(done) else "?"
    return (f"{len(done)}/{len(group)} | {len(answers)} | {n['missing']} | {n['doubled']} | {n['swapped']} "
            f"| {n['empty']} | {wrong} | {thin} | {faults} | {sum(len(d['foreign']) for d in done)} "
            f"| {n['not_sure']} | {agreed} | {per_k_tokens} | {per_k_min} |")


# ---------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="probe", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  .venv/bin/python -m scripts.atlas.english_batch.probe orders --run 0101a --out <dir>/orders
  .venv/bin/python -m scripts.atlas.english_batch.probe table --run 0101a --answers <dir>/answers
  .venv/bin/python -m scripts.atlas.english_batch.probe table --run sample --answers scripts/atlas/english_batch/samples
Outputs: orders writes <run>-<model>-s<size>-r<n>.md files; sheet writes blind_sheet.tsv and sheet_key.json;
  freeze rewrites testset.jsonl and testset.sha256; table only prints.
Exit codes: 0 done, 1 refused input (named in the message), 2 wrong arguments.
Related: scripts/atlas/english_batch/README.md, #14568.""")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("freeze", help="rebuild testset.jsonl from picks.tsv and a read-only sources.db")
    p.add_argument("--sources-db", type=Path, required=True, help="path to sources.db (opened read-only)")
    for name, text in (("orders", "write one order file per request; starts nothing"),
                       ("sheet", "write the blind sheet for the reader and its key"),
                       ("table", "print the result table from the finished answers")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--run", type=run_label, required=True,
                       help="run label, the start of every task ID: letters, digits and hyphens, e.g. 0101a")
        if name != "orders":
            p.add_argument("--answers", type=Path, required=True,
                           help="folder with the task record <task-id>.json and reply <task-id>.result of each order")
        if name != "table":
            p.add_argument("--out", type=Path, required=True, help="folder to write to, outside the repository")
        if name == "orders":
            p.add_argument("--sizes", type=int, nargs="+", choices=SIZES, default=TRIAL_SIZES,
                           help="batch sizes to order (default: 200 100 50 25; 10 only if 25 beats 50)")
        if name == "table":
            p.add_argument("--verdicts", type=Path, help="the reader's filled blind_sheet.tsv (default: none, shown as ?)")
            p.add_argument("--key", type=Path, help="sheet_key.json, for the reader control (default: not reported)")
    args = parser.parse_args(argv)

    if args.command == "freeze":
        print(freeze(args.sources_db))
        return 0
    rows = load_testset()
    if args.command == "orders":
        print(write_orders(plan_requests(rows, args.sizes), args.run, args.out))
        return 0
    requests = plan_requests(rows)
    results, strays = read_answers(args.answers, args.run, requests)
    if args.command == "sheet":
        controls = read_jsonl(CONTROLS, ("id", "english", "verdict"))
        args.out.mkdir(parents=True, exist_ok=True)
        sheet, key_path = args.out / "blind_sheet.tsv", args.out / "sheet_key.json"
        print(f"{write_sheet(rows, requests, results, controls, sheet, key_path)} answers to judge in {sheet}; key in {key_path}")
        return 0
    verdicts = read_verdicts(args.verdicts) if args.verdicts else None
    key = read_json_object(args.key) if args.key else None
    if key == {}:
        raise SystemExit(f"{args.key}: missing or not a sheet key")
    print(build_table(requests, results, strays, verdicts, key))
    return 0


def run_label(text: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,39}", text):
        raise argparse.ArgumentTypeError("use 1 to 40 letters, digits and hyphens")
    return text


if __name__ == "__main__":
    raise SystemExit(main())
