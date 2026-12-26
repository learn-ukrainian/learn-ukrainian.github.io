"""Build data.js for the cloud dictionary prototype from terms.json and real sources.

Reads (never writes): the VESUM and ULIF copies in this project's data/ directory, the
Ukrainian pages of KubeDojo and the Ukrainian pages of kubernetes/website.

  python build.py --data <learn-ukrainian>/data --kubedojo <kube-dojo> --k8s <kubernetes-website>

It fails if an example is not on its page, a ULIF form is missing from VESUM, or a word we
wrote is unknown to VESUM and not listed in KNOWN_GAPS.
"""

import argparse
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = ["називний", "родовий", "давальний", "знахідний", "орудний", "місцевий"]
VESUM_CASE = dict(zip(CASES, ["v_naz", "v_rod", "v_dav", "v_zna", "v_oru", "v_mis"], strict=True))
SITES = {"kd": "src/content/docs/uk", "k8s": "content/uk/docs"}
URLS = {"kd": "https://kube-dojo.github.io/uk/", "k8s": "https://kubernetes.io/uk/docs/"}
# Words the page names as missing from the dictionaries, one wrong form it warns about, and «інформ.».
KNOWN_GAPS = {"под", "ноди", "рантайму", "трейсингу", "деплоймент", "файрвола", "фаєрвола", "інформ"}
STRESS = "\u0301"


def plain(text):
    """Lowercase, one apostrophe, no stress marks: the shape both dictionaries store."""
    return re.sub("[’ʼ`]", "'", text.replace(STRESS, "")).lower()


def page_text(path):
    text = path.read_text(encoding="utf8")
    text = re.sub(r"<!--.*?-->|```.*?```", "", text, flags=re.S)
    text = re.sub(r'\{\{<\s*glossary_tooltip[^>]*?text="([^"]+)"[^>]*>\}\}', r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    return re.sub(r"\*\*|(?<!\w)_|_(?!\w)", "", text)


class Dictionaries:
    def __init__(self, data):
        self.vesum = sqlite3.connect(f"file:{data / 'vesum.db'}?mode=ro", uri=True)
        self.ulif = sqlite3.connect(f"file:{data / 'sources.db'}?mode=ro", uri=True)

    def in_vesum(self, word):
        sql = "select 1 from forms where word_form in (?, ?) limit 1"
        return bool(self.vesum.execute(sql, (plain(word), plain(word).capitalize())).fetchone())

    def in_ulif(self, word):
        sql = "select 1 from ulif_forms where form_unstressed in (?, ?) limit 1"
        return bool(self.ulif.execute(sql, (plain(word), plain(word).capitalize())).fetchone())

    def stressed_in_ulif(self, form):
        sql = "select 1 from ulif_forms where form_stressed = ? limit 1"
        return STRESS not in form or bool(self.ulif.execute(sql, (form,)).fetchone())

    def ulif_rows(self, lemma, gloss=""):
        sql = """select s.payload_json from ulif_dictua_entries e join ulif_dictua_sections s on s.entry_id = e.id
                 where e.normalized_query = ? and e.status = 'ok' and s.kind = 'paradigm'
                 and instr(e.sense_gloss, ?) order by e.id"""
        rows = [json.loads(r[0])["rows"] for r in self.ulif.execute(sql, (lemma, gloss))]
        return {row[0]: row[1:] for row in rows[0]} if rows else {}

    def vesum_forms(self, lemma, number, case):
        """Unstressed forms, skipping those VESUM marks as rare, archaic or 2019-variant."""
        found = []
        for form, tags in self.vesum.execute("select word_form, tags from forms where lemma = ?", (lemma,)):
            tag = tags.split(":")
            plural = "p" in tag
            marked = {"rare", "arch", "up19", "subst"} & set(tag)
            wanted = tag[0] == "noun" and VESUM_CASE[case] in tag and plural == (number == 1)
            if wanted and not marked and form not in found:
                found.append(form)
        return found

    def noun(self, part, number, case):
        cell = (self.ulif_rows(part["noun"], part.get("gloss", "")).get(case) or ["", ""])[number]
        cell = re.sub(r"^на/[ву] ", "", cell).replace("*", "")
        attested = self.vesum_forms(part["noun"], number, case)
        if not cell:
            # No plural in ULIF means no plural here, unless terms.json says the sites use it.
            known = bool(self.ulif_rows(part["noun"], part.get("gloss", "")))
            hidden = part.get("plural") == "none" or (known and part.get("plural") != "vesum")
            return [] if number and hidden else attested
        forms = cell.split(", ")
        for form in forms:
            if plain(form) not in {plain(a) for a in attested} and not self.in_vesum(form):
                raise SystemExit(f"ULIF form {form} is not in VESUM")
        return forms

    def gender(self, lemma):
        tags = self.vesum.execute("select tags from forms where lemma = ? and word_form = ?", (lemma, lemma))
        return next(g for (t,) in tags for g in "mfn" if g in t.split(":"))


def paradigm(dictionaries, phrase):
    """Six cases, singular and plural. Stress marks come only from ULIF."""
    head = next(p for p in phrase if "noun" in p)
    gender = dictionaries.gender(head["noun"])
    skip = {c for p in phrase for c in p.get("skip", [])}
    table = []
    for case in CASES:
        cells = []
        for number in (0, 1):
            pieces = []
            for part in phrase:
                if "fixed" in part:
                    pieces.append([part["fixed"][min(number, len(part["fixed"]) - 1)]])
                elif "adj" in part:
                    column = 3 if number else "mfn".index(gender)
                    cell = dictionaries.ulif_rows(part["adj"])[case][column]
                    pieces.append([re.sub(r"^на/[ву] ", "", cell).split(", ")[0]])
                else:
                    pieces.append(dictionaries.noun(part, number, case))
            if case in skip or not all(pieces):
                cells.append([])
                continue
            # Only one part of a phrase ever has several forms in our terms; show each of them.
            width = max(len(p) for p in pieces)
            cells.append([" ".join(p[min(i, len(p) - 1)] for p in pieces) for i in range(width)])
        if case == "місцевий":
            vowel = "аеєиіїоуюя"
            cells = [[("на/в " if plain(c)[0] in vowel else "на/у ") + c for c in cell] for cell in cells]
        table.append({"case": case, "one": cells[0], "many": cells[1]})
    return table


def status(term, counts):
    if term.get("open"):
        return "open"
    leaders, shares = [], []
    for site in SITES:
        total = sum(c[site] for c in counts)
        best = max(counts, key=lambda c: c[site])
        if total:
            leaders.append(best["label"])
            shares.append(best[site] / total)
    if len(set(leaders)) > 1:
        return "differ"
    return "agree" if min(shares) >= 0.9 else "mixed"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, required=True, help="directory with vesum.db and sources.db")
    parser.add_argument("--kubedojo", type=Path, required=True, help="checkout of kube-dojo/kube-dojo.github.io")
    parser.add_argument("--k8s", type=Path, required=True, help="checkout of kubernetes/website (content/uk)")
    parser.add_argument("--date", required=True, help="date of the two checkouts, YYYY-MM-DD")
    args = parser.parse_args()
    d = Dictionaries(args.data)
    roots = {"kd": args.kubedojo / SITES["kd"], "k8s": args.k8s / SITES["k8s"]}
    pages = {}
    for site, root in roots.items():
        # Count the whole Ukrainian tree of each site; examples come from its docs.
        base = root if site == "kd" else root.parent
        pages[site] = [plain(page_text(p)) for p in sorted(base.rglob("*.md*"))]

    def count(pattern, site):
        return sum(len(re.findall(pattern, text)) for text in pages[site])

    terms, problems = [], []
    for term in json.loads((HERE / "terms.json").read_text(encoding="utf8")):
        counts = []
        for variant in term["variants"]:
            seen = Counter(m for s in SITES for t in pages[s] for m in re.findall(variant["re"], t))
            counts.append({
                "label": variant["label"],
                **{site: count(variant["re"], site) for site in SITES},
                "vesum": all(d.in_vesum(w) for w in re.findall(r"[а-яіїєґ'’]+", variant["label"])),
                "ulif": all(d.in_ulif(w) for w in re.findall(r"[а-яіїєґ'’]+", variant["label"])),
                "latin": variant["label"].isascii(),
                "seen": [w for w, _ in seen.most_common(14)],
            })
        why = re.sub(r"\{count:([^}]+)\}", lambda m: str(sum(count(rf"\b{m[1]}\b", s) for s in SITES)), term["why"])
        for example in term["examples"]:
            path = roots[example["site"]] / example["path"]
            if re.sub(r"\s+", " ", example["text"]) not in re.sub(r"\s+", " ", page_text(path)):
                problems.append(f"{term['id']}: example is not on {example['path']}")
            hit = re.search("|".join(v["re"] for v in term["variants"]), plain(example["text"]))
            if not hit:
                problems.append(f"{term['id']}: example does not contain the term")
            else:
                example["mark"] = hit.span()
            slug = re.sub(r"(/_?index)?\.mdx?$", "", example.pop("path"))
            example["url"] = URLS[example["site"]] + slug + "/"
        table = paradigm(d, term["phrase"]) if term["phrase"] else None
        for part in term["phrase"] or []:
            problems += [f"{term['id']}: stress {f} is not in ULIF" for f in part.get("fixed", []) if not d.stressed_in_ulif(f)]
        terms.append({k: term.get(k) for k in ("id", "en", "cncf", "aliases", "def", "examples")}
                     | {"why": why, "status": status(term, counts), "variants": counts, "forms": table})

    ours = " ".join(t["def"] + " " + t["why"] for t in terms)
    html = (HERE / "index.html").read_text(encoding="utf8")
    ours += " " + re.sub(r"<style>.*?</style>|/[^/\n]*\[ву\][^/\n]*/", " ", html, flags=re.S)
    ours += " " + " ".join(f for t in terms for r in t["forms"] or [] for c in (r["one"], r["many"]) for f in c)
    words = {plain(w) for w in re.findall(r"[А-ЯІЇЄҐа-яіїєґ’'\u0301]*[а-яіїєґ][а-яіїєґ’\u0301]*", ours)}
    words = {w.strip("'") for w in words}
    missing = {w for w in words if not d.in_vesum(w)}
    problems += [f"not in VESUM: {w}" for w in sorted(missing - KNOWN_GAPS)]
    no_ulif = sorted(w for w in words - missing if not d.in_ulif(w))
    if problems:
        raise SystemExit("\n".join(problems))

    data = {"date": args.date, "pages": {s: len(p) for s, p in pages.items()}, "terms": terms}
    out = "// Generated by build.py from terms.json. Do not edit.\nwindow.DICTIONARY = "
    (HERE / "data.js").write_text(out + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf8")
    print(f"{len(terms)} terms, {len(words)} distinct words checked")
    print("missing from VESUM, shown as gaps:", ", ".join(sorted(missing)))
    print("in VESUM but not in ULIF:", ", ".join(no_ulif))
    for t in terms:
        print(f"{t['status']:7}", t["id"], [(v["label"], v["kd"], v["k8s"], v["vesum"], v["ulif"]) for v in t["variants"]])


if __name__ == "__main__":
    main()
