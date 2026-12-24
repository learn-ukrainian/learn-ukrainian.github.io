#!/usr/bin/env python3
"""Build names.js: which modern Ukrainian name stands in which Saint Sophia inscription.

Reads the public API of the Saint Sophia inscriptions portal and keeps locators only:
record number, date range, room, and wall-panel lines for the plan. The photo, drawing,
reading and translation are never stored here; the page asks the portal for them.

    .venv/bin/python -I build_index.py SNAPSHOT.json    (fetched first if missing)
"""

from __future__ import annotations

import collections
import html
import json
import re
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

import pymorphy3

API = "https://saintsophia.dh.gu.se/api/inscriptions/inscription/?depth=2&limit=250&offset="

# Modern name -> forms in the scholars' translations. "Петра" and similar are genitives the
# morphological parser reads as rare feminine names; every such row was read by hand.
CANON = {
    "Іван": "Іван Йоанн Іоанн Йоан Йоанна Йоанне Йоаннові Йон Іванка",
    "Василь": "Василь Василій",
    "Федір": "Федір Федора Феодор",
    "Петро": "Петро Петра",
    "Павло": "Павло Павла",
    "Михайло": "Михайло Михаїл Мікаел",
    "Андрій": "Андрій Андреас",
    "Степан": "Степан Стефан",
    "Яків": "Яків Яков Якоб",
    "Микола": "Микола Нікола Миколай",
    "Григорій": "Григорій Григір Грицько",
    "Юрій": "Юрій Юрко Георгій",
    "Костянтин": "Костянтин Костнятин Коснятіну",
    "Ілля": "Ілля",
    "Олександр": "Олександр Александр",
    "Мартин": "Мартин Мартін",
    "Семен": "Семен Симеон Семьюн Семьюнові Семьюне",
    "Симон": "Симон",
    "Яким": "Яким Йоаким",
    "Лазар": "Лазар Лазореві Лазорь Лазорцю",
    "Дмитро": "Дмитро Дімка",
    "Тимофій": "Тимофій",
    "Данило": "Данило",
    "Никифор": "Никифор",
    "Анна (Ганна)": "Анна",
    "Йосип": "Йосип Йосиф",
    "Роман": "Роман",
    "Адам": "Адам",
    "Марко": "Марко Марк Маркови",
    "Гаврило": "Гаврило Гарилові",
    "Кузьма": "Кузьма Козма Козмі",
    "Антон": "Антон Антоній",
    "Хома": "Хома Фома",
    "Самійло": "Самуїл",
    "Матвій": "Матвій",
    "Лука": "Лука",
    "Давид": "Давид",
    "Марія": "Марія",
    "Остап": "Остап Євстафій",
    "Омелян": "Омелян",
    "Леонтій": "Леонтій",
    "Мойсей": "Мойсей",
    "Гнат": "Гнат Ігнат Ігнатій Ігнатку",
    "Варнава": "Варнава",
    "Дем'ян": "Дем'ян Даміан Даміян Даміяна",
    "Захар": "Захар Захарій",
    "Климент": "Климент Клим Климентъ",
    "Іларіон": "Іларіон",
    "Онуфрій": "Онуфрій",
    "Аврам": "Аврам",
    "Агафія": "Агафія Огафію",
    "Олекса (Олексій)": "Олекса Олексій Алексій",
    "Феодосій (Тодосій)": "Феодосій Тодосій",
    "Прокіп": "Прокопій",
    "Тарас": "Тарасій",
    "Макар": "Макарій",
    "Єремія": "Єремія",
    "Сава": "Сава",
    "Карпо": "Карпо Карп",
    "Марина": "Марина",
    "Трохим": "Трохим",
    "Уляна": "Уляна",
    "Сидір": "Сидір",
    "Максим": "Максим",
    "Христина": "Христина",
    "Пилип": "Пилип",
    "Ксенія (Оксана)": "Ксенія",
    "Марфа": "Марфа",
    "Кирило": "Кирило Кирил",
    "Володимир": "Володимир",
    "Святослав": "Святослав",
    "Святополк": "Святополк",
    "Варвара": "Варвара",
    "Олег": "Олег",
    "Микита": "Микита Никита",
    "Пантелеймон": "Пантелеймон Пантелей",
    "Богдан": "Богдана",
    "Ірина": "Ірина",
    "Віктор": "Віктор",
    "Катерина": "Катерина",
    "Євдокія": "Євдокія",
    "Борис": "Борис",
    "Олена": "Олена",
    "Нестор": "Нестор",
    "Наум": "Наум",
    "Герасим": "Герасим",
    "Лев": "Лев",
    "Параскева": "Параскева",
    "Софія": "Софія",
    "Панас": "Афанасій Атанасій",
    "Лаврентій": "Лаврентій Лаврин",
    "Денис": "Денис",
    "В'ячеслав": "В'ячеслав",
    "Фрол": "Флорові Фролеві",
    "Никон": "Никон",
    "Адріан": "Адріан Андріян",
    "Ян": "Ян",
    "Станіслав": "Станіслав",
    "Войцех": "Войцех",
    "Кшиштоф": "Кшиштоф",
    "Томаш": "Томаш",
    "Міхал": "Міхал Міхаль Міхалеві",
    "Августин": "Августин",
    "Валентин": "Валентин",
    "Роберт": "Роберт",
    # Names nobody gives today.
    "Жизнобуд": "Жизнобуд",
    "Гостята": "Гостята",
    "Войнята": "Войнята",
    "Путько": "Путькові",
    "Решило": "Решилові",
    "Безуй": "Безуєві Безуй",
    "Радята": "Радяті",
    "Асмунд": "Асмунд",
}
# Records where the name belongs to a saint, a biblical figure or a feast, not to a person on the wall.
NOT_A_PERSON = {58, 224, 247, 912, 1213, 1257, 1263, 1304, 1724, 2700, 3274, 3466}
DROP = {(924, "Уляна"), (924, "Павло"), (1059, "Марія"), (1895, "Матвій"), (88, "Софія")}
SAINT = re.compile(
    r"(свят\w*|преподобн\w*|апостол\w*|мучени\w*|архангел\w*|пророк\w*|пам.ять|день)\W+(?:\w+\W+)?$", re.I
)
WORD = re.compile(r"[А-ЯІЇЄҐЙ][а-яіїєґй'ъ]+")
# "Lord, help your servant NAME": the word that follows "servant his", on the wall and in translation.
SERVANT = re.compile(r"раб\w*\s+(?:с?во[єеѥ]\w*|тво[єеѥ]\w*),?\s+([^\s.,]+)", re.I)
OVY = re.compile(r"(ов|ев|єв|ѥв|ьв|вв|ѣв|ъв)[иіѣ]е?$", re.I)
U = re.compile(r"(оу|у|ю|ꙋ|ѫ|u|уо)$", re.I)
# Not names: "sinful", "have mercy", "sinner".
NOT_A_NAME = re.compile(r"^(гр[ѣе]ш|помил)", re.I)
# Modern datives, each confirmed in VESUM as noun:anim:m:v_dav:prop:fname on 2026-12-22.
DATIVE = {
    "Іван": "Іванові",
    "Борис": "Борисові",
    "Марко": "Маркові",
    "Василь": "Василеві",
    "Петро": "Петрові",
    "Михайло": "Михайлові",
    "Андрій": "Андрієві",
    "Данило": "Данилові",
    "Павло": "Павлові",
    "Федір": "Федорові",
    "Гаврило": "Гаврилові",
    "Дмитро": "Дмитрові",
    "Юрій": "Юрієві",
    "Григорій": "Григорієві",
    "Мартин": "Мартинові",
    "Максим": "Максимові",
    "Лазар": "Лазареві",
    "Захар": "Захарові",
    "Гнат": "Гнатові",
    "Йосип": "Йосипові",
    "Матвій": "Матвієві",
    "Семен": "Семенові",
    "Аврам": "Аврамові",
    "Мойсей": "Мойсеєві",
    "Фрол": "Фролові",
}


def clean(value: str | None) -> str:
    text = unicodedata.normalize("NFC", html.unescape(re.sub(r"<[^>]+>", "", value or "")))
    return re.sub(r"\s+", " ", text).replace("’", "'").replace("ʼ", "'").strip()


def fetch(path: Path) -> list[dict]:
    rows: list[dict] = []
    while True:
        request = urllib.request.Request(API + str(len(rows)), headers={"User-Agent": "research-reader/1"})
        with urllib.request.urlopen(request, timeout=120) as response:
            page = json.load(response)
        rows += page["results"]
        if not page["results"] or len(rows) >= page["count"]:
            break
        time.sleep(0.5)
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return rows


def wall_word(row: dict) -> tuple[str, bool]:
    """The word after "servant his" in the scholarly reading, and whether its ending is really on the wall.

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


def main() -> None:
    snapshot = Path(sys.argv[1])
    rows = json.loads(snapshot.read_text(encoding="utf-8")) if snapshot.exists() else fetch(snapshot)
    morph = pymorphy3.MorphAnalyzer(lang="uk")
    form_to_name = {form: name for name, forms in CANON.items() for form in forms.split()}
    names: dict[str, set[int]] = collections.defaultdict(set)
    ovy: dict[str, list[int]] = collections.defaultdict(list)
    endings = collections.Counter()
    records, panels = {}, {}
    for row in rows:
        panel = row["panel"]
        if panel["title"] not in panels:
            shape = panel["geometry"]
            lines = shape["coordinates"] if shape["type"] == "MultiLineString" else [shape["coordinates"]]
            panels[panel["title"]] = [[[round(p[0], 7), round(p[1], 7)] for p in line] for line in lines]
        if row["id"] in NOT_A_PERSON:
            continue
        text = clean(row["translation_ukr"])
        servant, (wall, visible) = SERVANT.search(text), wall_word(row)
        if (row["max_year"] or 9999) <= 1325 and visible and not NOT_A_NAME.match(wall):
            endings["-ови/-еви" if OVY.search(wall) else "-у/-ю" if U.search(wall) else "other"] += 1
        for match in WORD.finditer(text):
            if SAINT.search(text[: match.start()]):
                continue
            word = match.group(0)
            name = form_to_name.get(word)
            if not name:
                for parse in morph.parse(word):
                    name = form_to_name.get(parse.normal_form.capitalize()) if parse.is_known else None
                    if name:
                        break
            if name and (row["id"], name) not in DROP:
                names[name].add(row["id"])
                low, high = row["min_year"], row["max_year"]
                records[row["id"]] = [
                    low,
                    high if high and high < 2027 else None,
                    panel["title"],
                    int(bool(row["korniienko_image"])),
                ]
                if name in DATIVE and visible and OVY.search(wall) and servant and servant.start(1) == match.start():
                    ovy[name].append(row["id"])
    data = {
        "total": len(rows),
        "names": {name: sorted(ids) for name, ids in sorted(names.items(), key=lambda kv: -len(kv[1]))},
        "records": records,
        "ovy": ovy,
        "dative": DATIVE,
        "panels": panels,
    }
    out = Path(__file__).with_name("names.js")
    out.write_text(
        "window.SOPHIA=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8"
    )
    print(
        f"{len(rows)} records, {len(names)} names, {sum(map(len, names.values()))} name-record pairs, {len(records)} records with a name"
    )
    print("name after 'servant his', ending visible, dated no later than 1325:", dict(endings))


if __name__ == "__main__":
    main()
