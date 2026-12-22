#!/usr/bin/env python3
"""Rebuild the name index of the /sophia-names/ page from the public Saint Sophia inscriptions portal.

The portal's data stays with the portal. The index keeps only record numbers, dates and wall
positions from its public API, beside our own list of names. Readings, translations, drawings and
photographs are never written to the repository; the page asks the portal for them.

`names.json` lists each name with the exact word forms that count as a match. Every match was read
against the translation, so a form that is not listed never matches. A rebuild prints each match
that the committed index does not have. Read those before committing, because a new record can name a saint.

    .venv/bin/python -I scripts/sophia_names/build_index.py --snapshot /tmp/sophia.json

downloads the records when the snapshot is missing (about two minutes) and writes the index.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import time
import unicodedata
import urllib.request
from pathlib import Path

API = "https://saintsophia.dh.gu.se/api/inscriptions/inscription/?depth=2&limit=250&offset="
NAMES = Path(__file__).with_name("names.json")
OUT = Path(__file__).parents[2] / "site/src/data/sophia-names/index.json"

# The portal files a caption to a painted saint under these genres.
CAPTION = {"Signature", "Theonym"}
VISITOR_SIGNATURE = {1174}  # Stanisław Wyhowski, 1650-1700: the editor identifies the visitor.
# Prayers to a saint, a quotation, a feast, or a saint's name the portal does not mark as a caption.
NOT_A_PERSON = {58, 224, 247, 268, 501, 653, 912, 1059, 1213, 1257, 1263, 1535, 1724, 2700, 3208, 3274, 3466, 4187}
# (record, name): the record names a person, but this word in it is a saint, the cathedral or a feast.
NOT_THIS_NAME = {
    (88, "Іполит"),
    (88, "Софія"),
    (244, "Дем'ян"),
    (244, "Кузьма"),
    (924, "Павло"),
    (924, "Уляна"),
    (1895, "Матвій"),
    (3427, "Софія"),
    (4181, "Микола"),
}
# Old East Slavic records whose translation keeps the spelling «Міхал»; the form is Polish elsewhere.
MYKHAILO = {306, 617, 3600}
SAINT = re.compile(
    r"(свят\w*|преподобн\w*|апостол\w*|мучени\w*|архангел\w*|пророк\w*|пам.ять|день)\W+(?:\w+\W+)?$", re.I
)
WORD = re.compile(r"[А-ЯІЇЄҐ][а-яіїєґ'ъ]+")
# "Lord, help your servant NAME": the word after "servant his", on the wall and in the translation.
SERVANT = re.compile(r"раб\w*\s+(?:с?во[єеѥ]\w*|тво[єеѥ]\w*),?\s+([^\s.,]+)", re.I)
OVY = re.compile(r"(ов|ев|єв|ѥв|ьв|вв|ѣв|ъв)[иіѣ]е?$", re.I)


def clean(value: str | None) -> str:
    text = unicodedata.normalize("NFC", html.unescape(re.sub(r"<[^>]+>", "", value or "")))
    return re.sub(r"\s+", " ", text).replace("’", "'").replace("ʼ", "'").strip()


def fetch() -> list[dict]:
    rows: list[dict] = []
    while True:
        request = urllib.request.Request(API + str(len(rows)), headers={"User-Agent": "research-reader/1"})
        with urllib.request.urlopen(request, timeout=120) as response:
            page = json.load(response)
        rows += page["results"]
        if not page["results"] or len(rows) >= page["count"]:
            return rows
        time.sleep(0.5)


def wall_word(row: dict) -> tuple[str, bool]:
    """The word after "servant his" in the scholarly reading, and whether its ending is on the wall.

    Editors print letters they restored in [square brackets]; a restored ending is no evidence.
    """
    letters, restored, inside = [], [], False
    for char in clean(row["interpretative_edition"] or row["transcription"]):
        if char in "[]":
            inside = char == "["
        elif char not in "(){}<>?|/":
            letters.append(char)
            restored.append(inside)
    found = SERVANT.search("".join(letters))
    if not found:
        return "", False
    word = found.group(1).rstrip("'")
    end = found.start(1) + len(word)
    return word.strip("'"), not any(restored[end - 3 : end])


def build(rows: list[dict], names: list[dict]) -> dict:
    form_to_name = {form: entry["name"] for entry in names for form in entry["forms"]}
    dative = {entry["name"]: entry["dative"] for entry in names if "dative" in entry}
    found: dict[str, set[int]] = {entry["name"]: set() for entry in names}
    ending: dict[str, list[int]] = {}
    records, panels = {}, {}
    for row in sorted(rows, key=lambda row: row["id"]):
        number, panel = row["id"], row["panel"]
        shape = panel["geometry"]
        lines = shape["coordinates"] if shape["type"] == "MultiLineString" else [shape["coordinates"]]
        panels[panel["title"]] = [[[round(p[0], 6), round(p[1], 6)] for p in line] for line in lines]
        genres = {genre["text"] for genre in row["genre"] or []}
        if number in NOT_A_PERSON or (genres & CAPTION and number not in VISITOR_SIGNATURE):
            continue
        text = clean(row["translation_ukr"])
        servant, (wall, visible) = SERVANT.search(text), wall_word(row)
        for match in WORD.finditer(text):
            name = form_to_name.get(match.group(0))
            if name == "Міхал" and number in MYKHAILO:
                name = "Михайло"
            if not name or (number, name) in NOT_THIS_NAME or SAINT.search(text[: match.start()]):
                continue
            found[name].add(number)
            low, high = row["min_year"], row["max_year"]
            # One record says 13015; a year after the photographs were taken is a typing error.
            records[number] = [low, high if high and high < 2027 else None, panel["title"]]
            if name in dative and visible and OVY.search(wall) and servant and servant.start(1) == match.start():
                ending.setdefault(name, []).append(number)
    return {
        "names": {
            entry["name"]: {
                "ids": sorted(found[entry["name"]]),
                "aliases": entry["aliases"],
                **({"woman": True} if entry.get("woman") else {}),
                **({"dative": entry["dative"], "ending": ending[entry["name"]]} if ending.get(entry["name"]) else {}),
            }
            for entry in names
            if found[entry["name"]]
        },
        "records": records,
        "panels": panels,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild the /sophia-names/ name index.")
    parser.add_argument("--snapshot", type=Path, required=True, help="downloaded records; fetched when missing")
    parser.add_argument("--check", action="store_true", help="compare with the committed index and write nothing")
    args = parser.parse_args()
    if not args.snapshot.exists():
        args.snapshot.write_text(json.dumps(fetch(), ensure_ascii=False), encoding="utf-8")
    rows = json.loads(args.snapshot.read_text(encoding="utf-8"))
    data = json.loads(json.dumps(build(rows, json.loads(NAMES.read_text(encoding="utf-8")))))
    before = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"names": {}}
    texts = {row["id"]: clean(row["translation_ukr"]) for row in rows}
    pairs = {(name, i) for name, entry in data["names"].items() for i in entry["ids"]}
    known = {(name, i) for name, entry in before["names"].items() for i in entry["ids"]}
    for name, i in sorted(pairs - known):
        print(f"new   {name} {i}: {texts[i]}")
    for name, i in sorted(known - pairs):
        print(f"gone  {name} {i}: {texts.get(i, 'the record is gone')}")
    women = {i for entry in data["names"].values() if entry.get("woman") for i in entry["ids"]}
    print(
        f"{len(rows)} records; {len(pairs)} matches of {len(data['names'])} names in {len(data['records'])} records;"
        f" {len(women)} records name a woman"
    )
    if args.check:
        raise SystemExit(data != before)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
