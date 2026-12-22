"""Find every line of Ukrainian literature a learner can read at each lesson, A1 to C2.

Example (from the repository root):

    .venv/bin/python docs/research/ideas-2026-12-22/opus-first-true-line-prototype/find_lines.py --data data --work /tmp/first-true-line

Reads (never writes) sources.db, vesum.db, grac_frequency.db and atlas.db in --data, and the lesson plans
from Git. Writes data.js and counts.tsv beside this file, and a full candidate list (lines.pkl) in --work.
Takes about two minutes with six processes. Exit code 0 on success, 1 if a chosen line is not in its source
passage (data.js and counts.tsv are then left as they were).

A lesson is one number from 1 (A1 lesson 1) to 554 (C2 lesson 110). A word form unlocks at the later of two
lessons: the one that teaches the word and the one that teaches its ending. A line unlocks at its latest word.
"""
import argparse
import collections
import io
import json
import pickle
import re
import sqlite3
import subprocess
import sys
import tarfile
from multiprocessing import Pool
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
NEVER = 9999
LEVELS = (("a1", 55), ("a2", 69), ("b1", 94), ("b2", 93), ("c1", 133), ("c2", 110))
BASE, END, _n = {}, {}, 0
for _level, _size in LEVELS:
    BASE[_level], _n = _n, _n + _size
    END[_level] = _n


def P(level, n):
    return BASE[level] + n


def level_of(u):
    return next(level for level in END if u <= END[level])


# ---------------------------------------------------------------- 1. sentences
WORD = re.compile(r"[^\W\d_]+(?:['-][^\W\d_]+)*")
STRESSED = re.compile(r"(?:[^\W\d_]\u0301?)+(?:['-](?:[^\W\d_]\u0301?)+)*")  # the same words, with stress marks kept
SENTENCE_END = re.compile(r'(?<=[.!?…])(["»”)]*)(?:\s+|\Z)')
STOP = re.compile(r'[.!?…]["»”)]*\Z')
NORM = str.maketrans({"’": "'", "ʼ": "'", "`": "'", "‘": "'", "‑": "-", "\u00ad": None, "\u0301": None, "\u0300": None, "\xa0": " ", "\r": None})
FOREIGN = re.compile("[ыэъёѣђѧѫѡѳѵ]", re.I)  # letters Ukrainian does not use


def blocks(text):
    """Join short lines (verse) with ' / '; keep long lines (prose) as they are."""
    verse = []
    for b in (x.strip() for x in re.split(r"\n+", text)):
        if b and len(b) <= 72:
            verse.append(b)
        elif b:
            if verse:
                yield " / ".join(verse), True
                verse = []
            yield b, False
    if verse:
        yield " / ".join(verse), True


def sentences(block):
    i = 0
    for m in SENTENCE_END.finditer(block):
        yield block[i:m.end(1)]
        i = m.end()
    if i < len(block):
        yield block[i:]


def extract(job):
    data, lo, hi = job
    rows, forms = [], set()
    q = "select chunk_id,work,text,author,genre,language_period from literary_texts where id between ? and ?"
    for cid, work, text, author, genre, period in ro(data, "sources.db").execute(q, (lo, hi)):
        if genre == "biography":  # texts ABOUT the author, not by the author
            continue
        text = text.translate(NORM)
        foreign = len(FOREIGN.findall(text))
        for bi, (block, verse) in enumerate(blocks(text)):
            for si, s in enumerate(sentences(block)):
                if bi == si == 0 and not cid.endswith("_c0000"):
                    continue  # the passage edge may have cut this sentence
                s = s.strip(" /")
                body = s.lstrip('—–- «"„“(')
                if not STOP.search(s) or not body[:1].isupper() or body.isupper() or re.search(r"[0-9\[\]<>=*A-Za-z]", body):
                    continue
                words = WORD.findall(body)
                if 3 <= len(words) <= 35:
                    rows.append((cid, work, author, period, verse, s, tuple(words), foreign))
                    forms.update(words)
    return rows, forms


# ---------------------------------------------------------------- 2. which lesson teaches a word, which an ending
def grammar(tags, form):
    """Lesson that teaches this VESUM form (the job of each lesson is in docs/epics/fresh-build-*-arc.md)."""
    t, pos = set(tags.split(":")), tags.split(":")[0]
    pl, pron, adj = "p" in t, "pron" in t, pos == "adj"
    if pos in ("noun", "adj", "numr"):
        g = 1
        if "v_naz" in t:
            g = 13 if pl else 9 if adj and not pron else 1
        elif "v_kly" in t:
            g = 42
        elif "v_zna" in t:
            if "ranim" in t or ("anim" in t and pos == "noun"):
                g = P("a2", 13) if pron and form in ("його", "її", "їх", "себе") else P("a2", 32) if pl and not pron else 40
            else:
                g = 29 if adj else 15
        elif "v_mis" in t:
            g = P("a2", 20) if pron and not pl else P("a2", 34) if pl else 40 if adj else 38
        elif "v_rod" in t:
            if pron and form in ("мене", "тебе", "нас", "вас"):
                g = 40
            elif adj or pron:
                g = P("a2", 33) if pl and not pron else P("a2", 13)
            else:
                g = P("a2", 14) if pl else P("a2", 5)
        elif "v_dav" in t:
            g = P("a2", 34 if pl and not pron else 17 if pron and pos == "noun" else 19 if adj else 18)
        elif "v_oru" in t:
            g = P("a2", 34 if pl and not pron else 29 if adj or pron else 24)
        if pos == "numr" and not {"v_naz", "v_zna"} & t:
            g = max(g, P("a2", 55))
        if {"compc", "comps"} & t:
            g = max(g, P("a2", 54))
        if "short" in t:
            g = max(g, P("b1", 69))
        if "long" in t:
            g = max(g, P("b2", 40))
        if "&adjp" in t:
            g = max(g, P("b1", 65 if "actv" in t else 66))
        return g
    if pos == "verb":
        g = 17 if "rev" in t else 1
        if "inf" in t:
            return max(g, P("b2", 40) if "short" in t else 15)
        if "impr" in t:
            return max(g, 43)
        if "past" in t:
            return max(g, 48)
        if "futr" in t:
            return max(g, 50 if form.startswith("буд") else P("a2", 41))
        if "impers" in t:
            return P("b2", 3)
        return max(g, 16) if "pres" in t and form != "є" else g
    if pos == "advp":
        return P("b1", 71 if "perf" in t else 70)
    return P("b1", 46) if pos == "adv" and {"compc", "comps"} & t else 1


# Small closed-class words: the lesson that first uses them.
CLOSED = {w: n for n, ws in {
    2: "так ні", 3: "я ти він вона воно ми ви вони це хто і й а", 4: "мій твій наш ваш бути", 5: "ось тут там цей той який такий",
    8: "його її їхній", 9: "але дуже теж", 11: "сам один", 13: "весь увесь", 19: "не чи що де коли як куди чому звідки чий скільки котрий тільки ну же ж ще вже",
    29: "в у на", 34: "з зі із від до", 36: "без біля для після", 40: "про через", 44: "та бо або тому",
    P("a2", 5): "немає нема", P("a2", 20): "по о об при", P("a2", 28): "за під над перед між", P("a2", 44): "хай нехай", P("a2", 47): "хоч хоча",
    P("a2", 48): "щоб", P("a2", 51): "якщо", P("a2", 54): "ніж", P("a2", 56): "свій себе", P("a2", 57): "ніхто ніщо ніде ніколи хтось щось десь",
    P("b1", 23): "якби би б"}.items() for w in ws.split()}
PULS_POS = {"іменник": "noun", "дієслово": "verb", "прикметник": "adj", "прислівник": "adv"}


def clean(w):
    return w.replace("’", "'").replace("ʼ", "'").replace("\u0301", "").strip().lower()


def taught_words(root, data):
    """(lemma, part of speech or '') -> first lesson: A1 ledger, then the A2-C2 plans, then PULS at the end of its level."""
    known = {}

    def add(w, pos, n):
        w = clean(w)
        if w and n < known.get((w, pos), NEVER):
            known[w, pos] = n

    raw = subprocess.run(["git", "-C", str(root), "archive", "HEAD", "curriculum/l2-uk-en/plans", "curriculum/l2-uk-en/curriculum.yaml",
                          "docs/epics/a1-oho-vocabulary-ledger.yaml"], capture_output=True, check=True).stdout
    plans = {}
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for m in tar:
            p = m.name.split("/")
            if m.isfile() and (len(p) < 5 or p[3] in END) and m.name.endswith(".yaml"):
                plans["/".join(p[-2:])[:-5]] = yaml.load(tar.extractfile(m), yaml.CSafeLoader)
    for x in plans["epics/a1-oho-vocabulary-ledger"]["ledger"]:
        ws = x["lemma"].split()
        for w in ws:
            add(re.sub(r"[^\w’'-]", "", w), x["pos"] if len(ws) == 1 and x["pos"] in PULS_POS.values() else "", x["owning_position"])
    levels = plans["l2-uk-en/curriculum"]["levels"]
    for level in list(END)[1:]:
        for i, m in enumerate(levels[level]["modules"], 1):
            plan = plans.get(f"{level}/{m if isinstance(m, str) else m['slug']}") or {}
            hints = plan.get("vocabulary_hints") or plan.get("vocabulary") or {}
            for group in hints.values() if isinstance(hints, dict) else [hints]:
                for h in group or []:
                    h = str((h.get("lemma") or h.get("word") or h.get("uk") or next(iter(h))) if isinstance(h, dict) else h)
                    for w in re.split(r"[\s,/]+", re.split(r"\s[(—–-]|\(|:", h)[0]):
                        w = re.sub(r"[^\w’'-]", "", w)
                        if len(w) > 1:
                            add(w, "", P(level, i))
    for w, level, pos in ro(data, "sources.db").execute("select word,level,pos from puls_cefr"):
        for x in re.split(r"[/,]", w):
            if len(x.split()) == 1:
                add(x, PULS_POS.get(pos, ""), END[level.lower()])
    return known


def ro(data, name):
    return sqlite3.connect(f"file:{Path(data).resolve() / name}?mode=ro&immutable=1", uri=True)


def look_init(known, data):
    global K, V
    K, V = known, ro(data, "vesum.db")


def look(forms):
    """form -> [(word lesson, part of speech, case, ending lesson, lemma, tags)] over the standard VESUM analyses."""
    q = "select f.lemma,f.pos,f.tags,(select group_concat(marker) from form_markers m where m.form_id=f.id) from forms_all f where f.word_form=?"
    out = {}
    for form in forms:
        low, found = form.lower(), {}
        for f in {low, form}:
            for lemma, pos, tags, marks in V.execute(q, (f,)):
                marks = set((marks or "").split(","))
                if marks & {"bad", "subst", "obsc", "vulg"}:
                    continue
                g = grammar(tags, low)
                if marks & {"arch", "dialect"}:
                    g = max(g, P("c2", 85))
                elif "slang" in marks:
                    g = max(g, P("c1", 81))
                elif "alt" in marks:
                    g = max(g, P("b2", 40))
                parts, lem = tags.split(":"), clean(lemma)
                if "prop" in parts:
                    if form == low:
                        continue
                    n = 1
                else:
                    n = CLOSED.get(lem) or min(K.get((lem, pos), NEVER), K.get((lem, ""), NEVER))
                key = lemma, pos, next((x for x in parts if x[:2] == "v_"), "")
                if key not in found or g < found[key][3]:
                    found[key] = (n, pos, key[2], g, lemma, tags)
        out[form] = list(found.values())
    return out


# ---------------------------------------------------------------- 3. which lesson unlocks a line
MZ = {"v_mis", "v_zna"}
GOVERN = {"в": MZ, "у": MZ | {"v_rod"}, "на": MZ, "о": MZ, "об": MZ, "по": MZ, "при": {"v_mis"}, "про": {"v_zna"}, "через": {"v_zna"},
          "за": {"v_oru", "v_zna", "v_rod"}, "під": {"v_oru", "v_zna"}, "над": {"v_oru", "v_zna"}, "перед": {"v_oru"}, "між": {"v_oru", "v_rod"},
          **{w: {"v_rod"} for w in ("до", "від", "без", "для", "біля", "після", "коло", "крім", "серед", "проти")},
          **{w: {"v_rod", "v_oru", "v_zna"} for w in ("з", "із", "зі")}}
CLAUSE = re.compile(r", (?:\w+ )?(?:що|де|коли|як|хто|куди|звідки|чому|чи)\b")
WHICH = re.compile(r", (?:\w+ )?(?:як(?:ий|а|е|і|ого|ої|ому|ій|у|им|ою|их|ими)|котр\w+)\b")


def length_lesson(n):
    """Longest sentence a learner is given at each stage (words)."""
    for top, lesson in ((10, 1), (12, 35), (14, 55), (15, P("a2", 8)), (17, P("a2", 21)), (18, P("a2", 51)), (30, P("b1", 1))):
        if n <= top:
            return lesson
    return P("b2", 1)


def word_lesson(readings, governed, before_noun, low, freq):
    """(lesson, is the word new) for one word in its line. When two readings are both likely, the later lesson counts."""
    r = [a for a in readings if "prop" not in a[5].split(":") and a[3] < P("b2", 40)] or readings  # a capital alone does not prove a name
    r = [a for a in r if ":short" not in a[5]] or r
    if low in CLOSED and any(a[4] == low for a in r):
        r = [a for a in r if a[4] == low]
    top = max(freq.get(a[4].lower(), 1) for a in r)
    r = [a for a in r if freq.get(a[4].lower(), 1) * 4 >= top]  # drop rare homographs
    groups, best = collections.defaultdict(list), {}
    for a in r:
        groups[a[4], a[1]].append(a)
    for (lemma, pos), rs in groups.items():
        cs = [a for a in rs if a[2]]
        if cs:
            cs = ([a for a in cs if a[2] in governed] if governed else [a for a in cs if a[2] != "v_mis"]) or cs
            cases = {a[2] for a in cs}
            if cases - {"v_kly"}:
                cs = [a for a in cs if a[2] != "v_kly"]
            if "v_naz" in cases:
                cs = [a for a in cs if a[2] != "v_zna"]
            g = max(a[3] for a in cs)
        else:
            g = min(a[3] for a in rs)
        if lemma in ("його", "її") and pos == "adj" and not before_noun:
            g = max(g, P("a2", 13))
        n = rs[0][0]
        k = (n == NEVER, g if n == NEVER else max(n, g))
        best[lemma] = min(k, best.get(lemma, k))
    new, lesson = max(best.values())
    return lesson, new


def line_lessons(text, words, table, freq):
    """[(lesson, new)] per word, and the lesson set by sentence length and clauses."""
    low, governed, out = [w.lower() for w in words], None, []
    for i, w in enumerate(words):
        nxt = table[words[i + 1]] if i + 1 < len(words) else ()
        noun_next = any(a[1] in ("noun", "adj") and "pron" not in a[5] for a in nxt)
        out.append(word_lesson(table[w], governed, noun_next, low[i], freq))
        if low[i] in GOVERN and i + 1 < len(words):
            governed = GOVERN[low[i]]
        elif governed and not any(a[1] in ("adj", "numr") for a in table[w]):
            governed = None
    flat, rule = text.lower().replace(" /", ""), length_lesson(len(words))
    if CLAUSE.search(flat):
        rule = max(rule, 45)
    if WHICH.search(flat):
        rule = max(rule, P("a2", 49))
    if "коли б" in flat:
        rule = max(rule, P("b1", 23))
    return out, rule


def scan_init(table_path, freq):
    global U, F
    U, F = pickle.loads(Path(table_path).read_bytes()), freq


def scan(rows):
    out = []
    for r in rows:
        if not all(U[w] for w in r[6]):
            out.append(None)
            continue
        ws, rule = line_lessons(r[5], r[6], U, F)
        out.append((max(rule, *(u for u, _ in ws)), len({w.lower() for w, (_, new) in zip(r[6], ws, strict=True) if new})))
    return out


# ---------------------------------------------------------------- 4. the demo data
def demo(lines, table, freq, data):
    """Re-check the 30 chosen lines against the corpus and write their word cards."""
    src, atlas, out, failed = ro(data, "sources.db"), ro(data, "atlas.db"), [], 0
    joined = lambda s: " " + " ".join(re.findall(r"\w+", s.translate(NORM))) + " "  # noqa: E731  (whole words only)
    keep_stress = {k: v for k, v in NORM.items() if k != 0x301}
    for c in json.loads((HERE / "chosen.json").read_text())["lines"]:
        text, url = src.execute("select text,source_url from literary_texts where chunk_id=?", (c["c"],)).fetchone()
        if not joined(c["s"]).strip() or joined(c["s"]) not in joined(text):
            print("NOT IN SOURCE", c["c"], c["s"])
            failed += 1
            continue
        words = WORD.findall(c["s"].translate(NORM))
        fixed = dict(table)
        for form, lemma in c.get("r", {}).items():
            lemma, _, case = lemma.partition("|")
            fixed[form] = [a for a in table[form] if a[4] == lemma and case in ("", a[2])]
            assert fixed[form], (c["c"], form, lemma, case)
        ws, rule = line_lessons(c["s"].translate(NORM), words, fixed, freq)
        stressed = STRESSED.findall(c["s"].translate(keep_stress))
        cards = []
        for w, st, (lesson, new) in zip(words, stressed, ws, strict=True):
            rs = sorted(fixed[w], key=lambda a: ("prop" in a[5].split(":"), a[3] >= P("b2", 40), -freq.get(a[4].lower(), 1)))
            if w.lower() in CLOSED:
                rs = [a for a in rs if a[4] == w.lower()] or rs
            lemma = rs[0][4]
            page = atlas.execute("select slug from articles join article_payloads using (slug) where lemma=? and is_public_route=1 and entry_type in ('lemma','proper_name') order by length(slug)", (lemma,)).fetchone()
            cards.append([st, lemma, min(rs[0][0], lesson), lesson, page[0] if page else "", 2 if "prop" in rs[0][5].split(":") else int(new)])
        out.append({"id": c["c"], "who": c["who"], "work": c["w"], "line": c["s"].replace("\u0301", ""), "lesson": max(rule, *(u for u, _ in ws)),
                    "rule": rule, "words": cards, "url": url, **({"en": c["en"]} if "en" in c else {}), **({"note": c["t"]} if "t" in c else {})})
    if failed:
        return out, {}, failed
    out.sort(key=lambda x: x["lesson"])
    writers = collections.defaultdict(collections.Counter)
    for u, new, r in lines:
        if new == 0:
            writers[r[2]][u] += 1
    chosen_author = {src.execute("select author from literary_texts where chunk_id=?", (o["id"],)).fetchone()[0]: o["who"] for o in out}
    counts = {chosen_author[a]: sorted(c.items()) for a, c in writers.items() if a in chosen_author}
    totals = collections.Counter(u for u, new, _ in lines if new == 0)
    (HERE / "data.js").write_text("window.FTL=" + json.dumps({"levels": LEVELS, "lines": out, "counts": counts, "all": sorted(totals.items())},
                                                                ensure_ascii=False, separators=(",", ":")) + ";\n")
    return out, writers, failed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, type=Path, help="directory with sources.db, vesum.db, grac_frequency.db and atlas.db")
    ap.add_argument("--work", required=True, type=Path, help="directory for the full candidate list and the form table")
    ap.add_argument("--jobs", type=int, default=6, help="processes (default: 6)")
    a = ap.parse_args()
    a.work.mkdir(parents=True, exist_ok=True)
    top = ro(a.data, "sources.db").execute("select max(id) from literary_texts").fetchone()[0]
    rows, forms, step = [], set(), 3000
    with Pool(a.jobs) as pool:
        for r, f in pool.imap(extract, [(a.data, i, i + step - 1) for i in range(1, top + 1, step)]):
            rows += r
            forms |= f
    known = taught_words(Path(__file__).resolve().parents[4], a.data)
    todo, table = sorted(forms), {}
    with Pool(a.jobs, look_init, (known, a.data)) as pool:
        for part in pool.imap_unordered(look, [todo[i:i + 8000] for i in range(0, len(todo), 8000)]):
            table.update(part)
    table_path = a.work / "table.pkl"
    table_path.write_bytes(pickle.dumps(table, 4))
    freq = {}
    for w, n in ro(a.data, "grac_frequency.db").execute("select str,frq from items where attr='lemma'"):
        freq[w.lower()] = max(n, freq.get(w.lower(), 0))
    with Pool(max(1, a.jobs - 1), scan_init, (str(table_path), freq)) as pool:
        found = [x for part in pool.imap(scan, [rows[i:i + 20000] for i in range(0, len(rows), 20000)]) for x in part]
    size, good = collections.Counter(), collections.Counter()
    for r in rows:
        size[r[0]] += len(r[6])
        good[r[0]] += sum(bool(table[w]) for w in r[6])
    lines, seen, dropped = [], set(), collections.Counter()
    for r, x in zip(rows, found, strict=True):
        key = " ".join(r[6]).lower()
        if x is None:
            dropped["a form VESUM does not accept"] += 1
        elif r[7] or good[r[0]] < 0.9 * size[r[0]]:
            dropped["passage fails the language check"] += 1
        elif key in seen:
            dropped["repeated line"] += 1
        else:
            seen.add(key)
            lines.append((*x, r))
    (a.work / "lines.pkl").write_bytes(pickle.dumps(lines, 4))
    chosen, writers, failed = demo(lines, table, freq, a.data)
    if failed:
        print(failed, "chosen line(s) failed; data.js and counts.tsv are unchanged")
        return 1
    print("sentences", len(rows), "| word forms", len(forms), "| dropped", dict(dropped), "| kept", len(lines))
    by_level = collections.Counter((level_of(u), min(new, 3)) for u, new, _ in lines)
    for level in END:
        print(level, "lines with 0, 1, 2, 3+ unknown words:", *(by_level[level, i] for i in range(4)))
    table_rows = ["writer\t" + "\t".join(level.upper() for level in END)]
    for w, c in sorted(writers.items(), key=lambda x: (-sum(x[1].values()), x[0])):
        n = collections.Counter()
        for u, k in c.items():
            n[level_of(u)] += k
        table_rows.append("\t".join([w, *(str(n[level]) for level in END)]))
    (HERE / "counts.tsv").write_text("\n".join(table_rows) + "\n")
    print("\nchosen lines")
    for c in chosen:
        level = level_of(c["lesson"])
        print(level.upper(), c["lesson"] - BASE[level], c["who"], c["line"], "| new:", [w[1] for w in c["words"] if w[5] == 1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
