"""Measure which batch size gives the best English meanings from Gemini Neon and GPT Sol (#14568).

One frozen test set of 200 Ukrainian meanings (``testset.jsonl``, SHA-256 in ``testset.sha256``) is sent to both
models at 200, 100, 50, 25 and 10 meanings per request; 25 and 10 use only the first 100 rows. The rows were
shuffled once at freeze time, so every size reads them in the same order and no size gets the easy words.

Commands (``.venv/bin/python -m scripts.atlas.english_batch.probe <command> --help``):

- ``freeze``: rebuild ``testset.jsonl`` from ``picks.tsv`` and a read-only ``sources.db`` (ULIF short meaning, else
  СУМ-20, else ВТС; idioms from the «Фразеологічний словник» table ``frazeolohichnyi``).
- ``plan``: list the requests with a rough token estimate; nothing is started.
- ``run``: start one model-size run as read-only ``lu_machinery.dispatch`` tasks (one per request), wait for each,
  store the replies and print the table. ``--dry-run`` passes ``--dry-run`` to the dispatcher and scores the
  stored sample answers instead.
- ``sheet``: write the blind sheet (answers of all runs joined per meaning, without model or size, plus the 40
  planted control answers) and its private key.
- ``table``: print the result table from the stored replies and, when given, the reader's filled sheet.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sqlite3
import subprocess
import sys
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable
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
SMALL_SIZES_ROWS = 100  # sizes 25 and 10 use only the first 100 rows
SOURCES = ("ULIF", "СУМ-20", "ВТС", "Фразеологічний словник")
VERDICTS = ("ok", "wrong", "thin")

MODELS = {
    "neon": ("--agent", "agy", "--model", "gemini-4-neon-high", "--agy-account", "b"),
    "sol": ("--agent", "codex", "--model", "gpt-6.2-sol", "--codex-account", "b-sub", "--effort", "high"),
}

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


def plan_requests(rows: list[dict], models: Iterable[str] = MODELS, sizes: Iterable[int] = SIZES) -> list[Request]:
    requests = []
    for model in models:
        for size in sizes:
            pool = rows if size >= 50 else rows[:SMALL_SIZES_ROWS]
            for index, start in enumerate(range(0, len(pool), size), 1):
                requests.append(Request(model, size, index, tuple(pool[start:start + size])))
    return requests


def render_prompt(request: Request, instruction: str | None = None) -> str:
    instruction = INSTRUCTION.read_text(encoding="utf-8") if instruction is None else instruction
    body = "\n".join(f"{r['id']} | {r['word']} | {r['class']} | {r['meaning']} ({r['source']})" for r in request.rows)
    return (f"Card: {CARD}\n\n# English meanings, {len(request.rows)} rows\n\n{instruction.strip()}\n\n"
            f"## Rows\n\n{body}\n")


def estimate_tokens(request: Request, overhead: int) -> int:
    """Rough: about 3 characters per token for mixed Cyrillic text, 20 output tokens per row, plus overhead."""
    return overhead + len(render_prompt(request)) // 3 + 20 * len(request.rows)


def dispatch_argv(request: Request, prompt_file: Path, task_id: str, python: str, dry_run: bool) -> list[str]:
    argv = [python, "-I", "-m", "lu_machinery.dispatch", "dispatch", *MODELS[request.model],
            "--account-reason", f"english batch probe {CARD}", "--mode", "read-only", "--task-id", task_id,
            "--prompt-file", str(prompt_file), "--hard-timeout", "5400"]
    return argv + (["--dry-run"] if dry_run else [])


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


# ---------------------------------------------------------------- run store


def load_results(out: Path, requests: list[Request]) -> dict[str, dict]:
    """Score every stored reply under ``out/replies``; records under ``out/records`` give tokens and minutes."""
    results = {}
    for request in requests:
        reply = out / "replies" / f"{request.name}.txt"
        if not reply.is_file():
            continue
        scored = score_request(request, reply.read_text(encoding="utf-8"))
        record_path = out / "records" / f"{request.name}.json"
        record = read_json_object(record_path)
        scored["tokens"] = usage_tokens(record.get("usage"))
        scored["seconds"] = record.get("duration_s")
        results[request.name] = scored
    return results


def usage_tokens(usage: object) -> int | None:
    """Total tokens from a task record's ``usage``; ``None`` when the record does not say."""
    found: dict[str, int] = {}

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, int) and key in ("total_tokens", "input_tokens", "output_tokens"):
                    found[key] = found.get(key, 0) + value
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(usage)
    if "total_tokens" in found:
        return found["total_tokens"]
    if "input_tokens" in found or "output_tokens" in found:
        return found.get("input_tokens", 0) + found.get("output_tokens", 0)
    return None


def run(requests: list[Request], out: Path, *, python: str, label: str, dry_run: bool,
        runner: Callable[[list[str]], subprocess.CompletedProcess] | None = None) -> None:
    """Start every request as its own read-only dispatch task, then wait for each and store reply and record."""
    runner = runner or _run_bounded
    for sub in ("requests", "replies", "records"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    started_ok: list[tuple[Request, str, str | None]] = []
    for request in requests:
        prompt = out / "requests" / f"{request.name}.md"
        prompt.write_text(render_prompt(request), encoding="utf-8")
        task_id = f"eb-{label}-{request.name}"
        started = runner(dispatch_argv(request, prompt, task_id, python, dry_run))
        nonce = started_nonce(started.stdout, task_id)
        entry = {"request": request.name, "task_id": task_id, "returncode": started.returncode,
                 "run_nonce": nonce, "prompt_sha256": file_sha256(prompt), "dry_run": dry_run}
        with (out / "ledger.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")
        print(f"{request.name}: dispatch exit {started.returncode} task {task_id}", file=sys.stderr)
        if started.returncode != 0:
            print(started.stderr[-2000:], file=sys.stderr)
        elif dry_run:
            for suffix, folder, ext in ((".txt", "replies", ".txt"), (".record.json", "records", ".json")):
                sample = SAMPLES / f"{request.name}{suffix}"
                if sample.is_file():
                    (out / folder / f"{request.name}{ext}").write_text(sample.read_text(encoding="utf-8"),
                                                                        encoding="utf-8")
        else:
            started_ok.append((request, task_id, nonce))
    for request, task_id, nonce in started_ok:
        wait = [python, "-I", "-m", "lu_machinery.dispatch", "wait", task_id, "--reply", "--keepalive-interval", "0"]
        waited = runner(wait + (["--run-nonce", nonce] if nonce else []))
        record = _json_object(waited.stdout)
        text = record.pop("result", None)
        if text is None and record.get("status") == "done" and isinstance(record.get("result_file"), str):
            try:
                text = Path(record["result_file"]).read_text(encoding="utf-8")
            except OSError:
                text = None
        (out / "records" / f"{request.name}.json").write_text(json.dumps(record, ensure_ascii=False, indent=1),
                                                              encoding="utf-8")
        if text is None:
            print(f"{request.name}: status {record.get('status')} no reply "
                  f"({record.get('result_unavailable', 'unknown')})", file=sys.stderr)
            continue
        (out / "replies" / f"{request.name}.txt").write_text(text, encoding="utf-8")


def started_nonce(stdout: str, task_id: str) -> str | None:
    """The run nonce that ``lu_machinery.dispatch dispatch`` prints on the line after the task id."""
    lines = [line.strip() for line in stdout.split("\n")]
    for index, line in enumerate(lines[:-1]):
        if line == task_id and re.fullmatch(r"[0-9a-f]{32}", lines[index + 1]):
            return lines[index + 1]
    return None


def _run_bounded(argv: list[str]) -> subprocess.CompletedProcess:
    """Run one dispatcher call; an expired timeout is a failed call (exit 124), never a hang or a crash."""
    try:
        return subprocess.run(argv, capture_output=True, text=True, check=False, timeout=9000)
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(argv, 124, stdout="", stderr="timed out after 9000 s")


def _json_object(text: str) -> dict:
    start = text.find("{")
    if start < 0:
        return {}
    try:
        value, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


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


def build_table(requests: list[Request], results: dict[str, dict], verdicts: dict[str, str] | None = None,
                key: dict | None = None) -> str:
    verdicts = verdicts or {}
    header = ("| model | size | requests | asked | answered | missing | doubled | swapped | empty | wrong | thin "
              "| not sure | agree | tokens / 1000 | minutes / 1000 |")
    lines = [header, "|" + "---|" * 15]
    agreement = {}
    for size in SIZES:
        joined: dict[str, list[dict]] = {}
        for request in requests:
            if request.size == size and request.name in results:
                for rid, ans in results[request.name]["answers"].items():
                    joined.setdefault(rid, []).append(ans)
        pairs = [v for v in joined.values() if len(v) == 2]
        agreement[size] = f"{sum(agree(*p) for p in pairs)}/{len(pairs)}" if pairs else "—"
    for model in MODELS:
        for size in SIZES:
            group = [r for r in requests if r.model == model and r.size == size]
            if not group:
                continue
            done = [results[r.name] for r in group if r.name in results]
            asked = sum(len(r.rows) for r in group)
            if not done:
                lines.append(f"| {model} | {size} | {len(group)} | {asked} | not run |" + " |" * 10)
                continue
            total: Counter[str] = Counter()
            for request in group:
                res = results.get(request.name)
                if res is None:
                    total["missing"] += len(request.rows)
                    continue
                for field in ("missing", "doubled", "swapped", "empty", "not_sure"):
                    total[field] += len(res[field])
                total["answered"] += len(res["answers"])
                for rid, ans in res["answers"].items():
                    verdict = verdicts.get(answer_id(rid, ans["english"], ans["alt"]))
                    if verdict in ("wrong", "thin"):
                        total[verdict] += 1
            judged = "" if verdicts else "?"
            tokens = [d["tokens"] for d in done if d.get("tokens") is not None]
            seconds = [d["seconds"] for d in done if isinstance(d.get("seconds"), (int, float))]
            done_rows = sum(len(r.rows) for r in group if r.name in results)
            per_k_tokens = f"{sum(tokens) * 1000 // done_rows:,}" if len(tokens) == len(done) else "?"
            per_k_min = f"{sum(seconds) / 60 * 1000 / done_rows:.0f}" if len(seconds) == len(done) else "?"
            lines.append(
                f"| {model} | {size} | {len(group)} | {asked} | {total['answered']} | {total['missing']} "
                f"| {total['doubled']} | {total['swapped']} | {total['empty']} | {total['wrong'] if verdicts else judged} "
                f"| {total['thin'] if verdicts else judged} | {total['not_sure']} | {agreement[size]} "
                f"| {per_k_tokens} | {per_k_min} |")
    if key is not None and verdicts:
        controls = [(aid, k["control"]) for aid, k in key.items() if k.get("control")]
        hits = sum(verdicts.get(aid) == expected for aid, expected in controls)
        lines.append(f"\nReader control: {hits}/{len(controls)} planted answers judged as settled beforehand.")
    return "\n".join(lines)


# ---------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="probe", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("freeze", help="rebuild testset.jsonl from picks.tsv and a read-only sources.db")
    p.add_argument("--sources-db", type=Path, required=True, help="path to sources.db (opened read-only)")
    p = sub.add_parser("plan", help="list requests and a rough token estimate; starts nothing")
    p.add_argument("--overhead-tokens", type=int, default=30000,
                   help="assumed fixed tokens per request: rules, agent prompt, tool calls (default: 30000)")
    for name, text in (("run", "start one model-size run, wait, store replies, print the table"),
                       ("sheet", "write the blind sheet and its key"), ("table", "print the result table")):
        p = sub.add_parser(name, help=text)
        p.add_argument("--out", type=Path, required=True, help="run directory outside the repository")
        if name == "run":
            p.add_argument("--model", choices=sorted(MODELS), required=True)
            p.add_argument("--size", type=int, choices=SIZES, required=True)
            p.add_argument("--label", required=True, help="unique run label for task ids, e.g. 1226a")
            p.add_argument("--python", default=sys.executable,
                           help="interpreter for lu_machinery.dispatch (default: the one running this script)")
            p.add_argument("--dry-run", action="store_true",
                           help="dispatcher dry run; score the stored sample answers instead of live replies")
        if name == "table":
            p.add_argument("--verdicts", type=Path, help="the reader's filled sheet (TSV)")
    args = parser.parse_args(argv)

    if args.command == "freeze":
        print(freeze(args.sources_db))
        return 0
    rows = load_testset()
    requests = plan_requests(rows)
    if args.command == "plan":
        for model in MODELS:
            mine = [r for r in requests if r.model == model]
            tokens = sum(estimate_tokens(r, args.overhead_tokens) for r in mine)
            print(f"{model}: {len(mine)} requests, {sum(len(r.rows) for r in mine)} meanings, ~{tokens:,} tokens")
        print(f"total: {len(requests)} requests; testset sha256 {file_sha256(TESTSET)}")
        return 0
    if args.command == "run":
        chosen = [r for r in requests if r.model == args.model and r.size == args.size]
        run(chosen, args.out, python=args.python, label=args.label, dry_run=args.dry_run)
    results = load_results(args.out, requests)
    if args.command == "sheet":
        controls = read_jsonl(CONTROLS, ("id", "english", "verdict"))
        count = write_sheet(rows, requests, results, controls, args.out / "blind_sheet.tsv", args.out / "sheet_key.json")
        print(f"{count} answers to judge in {args.out / 'blind_sheet.tsv'}; key in {args.out / 'sheet_key.json'}")
        return 0
    verdicts = read_verdicts(args.verdicts) if getattr(args, "verdicts", None) else None
    key_path = args.out / "sheet_key.json"
    key = read_json_object(key_path) or None
    print(build_table(requests, results, verdicts, key))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
