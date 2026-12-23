"""Tests of scripts/readings/a1_line_fit.py on a small word list and a small copy of VESUM."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pytest

from scripts.readings.a1_line_fit import NEVER, Course, main, measure, misplaced, summary

LINES = json.loads((Path(__file__).parents[1] / "site/src/data/readings/first-lines.json").read_text("utf-8"))["lines"]

WORDS = """lesson word lemma also pos english
1 так так _ particle yes
2 а а _ conjunction and
2 село село _ noun_n village
4 і і _ conjunction and
5 школа школа _ noun_f school
8 твій твій твоя pronoun your
18 брат брат _ noun_m brother
24 читати читати _ verb_impf to_read
27 кава кава _ noun_f coffee
2 будь_ласка будь_ласка _ phrase please
51 перший перший _ ordinal first
61 іти іти _ verb_impf to_go
62 море море _ noun_n sea
62 щока щока _ noun_f cheek
"""
FORMS = """так так part
так так conj:subord
а а conj:coord
школа школа noun:inanim:f:v_naz
школу школа noun:inanim:f:v_zna
школі школа noun:inanim:f:v_dav
школі школа noun:inanim:f:v_mis
школи школа noun:inanim:f:v_rod
школи школа noun:inanim:p:v_naz
щока щока noun:inanim:f:v_naz
щоці щока noun:inanim:f:v_mis
брат брат noun:anim:m:v_naz
брата брат noun:anim:m:v_zna
брати брат noun:anim:p:v_naz
брати брати verb:imperf:inf
читаю читати verb:imperf:pres:s:1
читає читати verb:imperf:pres:s:3
читав читати verb:imperf:past:m
кава кава noun:inanim:f:v_naz
каву кава noun:inanim:f:v_zna
кавою кава noun:inanim:f:v_oru
будь бути verb:imperf:impr:s:2
ласка ласка noun:inanim:f:v_naz
першій перший adj:f:v_mis:numr
небо небо noun:inanim:n:v_naz
Іду Іда noun:anim:f:v_zna:prop
іду іти verb:imperf:pres:s:1
іде іти verb:imperf:pres:s:3
і і conj:coord
і і part
село село noun:inanim:n:v_naz
село село noun:inanim:n:v_kly
міроприємство міроприємство noun:inanim:n:v_naz:bad
"""


@pytest.fixture
def paths(tmp_path: Path) -> tuple[Path, Path]:
    words, vesum = tmp_path / "words.tsv", tmp_path / "vesum.db"
    rows = [[c.replace("_", " ").strip() for c in line.split(" ")] for line in WORDS.splitlines()]
    words.write_text("\n".join("\t".join(row) for row in rows) + "\n", encoding="utf-8")
    with sqlite3.connect(vesum) as db:
        db.execute("create table forms (word_form text, lemma text, tags text, pos text)")
        for form, lemma, tags in (line.split() for line in FORMS.splitlines()):
            db.execute("insert into forms values (?, ?, ?, ?)", (form, lemma, tags, tags.split(":")[0]))
    db.close()
    return words, vesum


def lesson(paths: tuple[Path, Path], text: str, read: dict[str, str] | None = None, explained: str = "") -> int:
    return summary(measure(Course(*paths), text, read or {}, explained))[0]


def problems(paths: tuple[Path, Path], text: str) -> list[str]:
    return summary(measure(Course(*paths), text, {}))[2]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("кава", 27),  # the word decides
        ("школу", 29),  # the word is known from lesson 5, its object ending from lesson 29
        ("читає", 24),
        ("читав", 66),
        ("брата", 59),  # a person as object comes after a thing as object
        ("щоці", 80),  # к changes to ц
        ("кавою", NEVER),  # the course never teaches this case
        ("небо", NEVER),  # not in the word list
        ("будь ласка", 4),  # taught whole; its letters come in lesson 4, its own grammar never
    ],
)
def test_ending_decides_when_it_is_taught_after_the_word(paths, text, expected):
    """Defect: counting dictionary words only, so a line is shown before its endings are taught."""
    assert lesson(paths, text) == expected


def test_hour_uses_its_own_lesson_only_after_the_preposition(paths):
    """Defect: «о першій» judged by the rule for adjectives of place, 28 lessons too late."""
    course = Course(*paths)
    assert [min(course.readings("першій", before)).lesson for before in ("о", "в")] == [52, 80]


def test_open_reading_is_reported_and_a_named_one_is_used(paths):
    """Defect: guessing between «брати» (brothers) and «брати» (to take)."""
    assert len(found := problems(paths, "брати")) == 1 and "say which reading is meant" in found[0]
    assert lesson(paths, "брати", {"брати": "брат|noun"}) == 30
    assert lesson(paths, "брати", {"брати": "брати|verb"}) == NEVER


@pytest.mark.parametrize("text", ["Іду", "Кава. Іду", "Кава, / Іду", "— Іду"])
def test_capital_that_opens_a_sentence_is_not_a_name(paths, text):
    """Defect: «Іду» (I am going) read as the name «Іда», 32 lessons too early."""
    assert lesson(paths, text) == 61


def test_capital_inside_a_sentence_may_be_a_name(paths):
    """Defect: dropping the name everywhere, so that a real name is judged as another word."""
    assert lesson(paths, "Кава, Іду") == 29


@pytest.mark.parametrize(("form", "reading"), [("і", "і|part"), ("село", "село|v_kly")])
def test_untaught_particle_and_calling_form_are_not_dropped(paths, form, reading):
    """Defect: «і» ("too") passes as «і» ("and"), and a village that is called passes as a village that is named."""
    assert "say which reading is meant" in problems(paths, form)[0]
    assert lesson(paths, form, {form: reading}) == {"і": NEVER, "село": 25}[form]


def test_other_sense_counts_as_known_only_when_it_is_explained(paths):
    """Defect: a sense the course never teaches is hidden, or a line that explains it can never be used."""
    assert lesson(paths, "і", {"і": "і|part"}, explained="і") == 4


def test_form_that_vesum_marks_as_an_error_is_unknown(paths):
    """Defect: a Russianism passes because VESUM lists it, marked as bad."""
    assert "not in VESUM" in problems(paths, "міроприємство")[0]


def test_line_before_its_words_or_its_construction_is_reported():
    """Defect: a line moved to an earlier lesson, or left in place after the word list changed."""
    line = {"lesson": 40, "wordsFrom": 29, "construction": {"lesson": 35, "needs": "x"}}
    assert misplaced(line, 29) == []
    assert misplaced({**line, "lesson": 34}, 29) == ["stands at lesson 34, fits from 35"]
    assert misplaced(line, 41) == ["wordsFrom is 29, measured 41", "stands at lesson 40, fits from 41"]


def test_every_line_of_the_course_is_complete():
    """Defect: a line without its author, situation or source, or two lines after one lesson."""
    for line in LINES:
        for field in ("id", "text", "author", "work", "scene", "source"):
            assert line[field], (line["id"], field)
        assert line["year"] or line["yearBasis"] is None, line["id"]
        assert line["cut"] in (None, "start", "end") and line["construction"]["needs"], line["id"]
        assert re.fullmatch(r"[^.!?]{10,90}\.", line["scene"]), f"{line['id']}: one short sentence"
    lessons = [line["lesson"] for line in LINES]
    assert lessons == sorted(set(lessons)) and len({line["id"] for line in LINES}) == len(LINES)


@pytest.mark.parametrize("line", LINES, ids=lambda line: line["id"])
def test_line_stands_after_its_lesson_and_its_stress_marks_are_whole(line):
    """Defect: a line shown too early, a text that differs from its marked copy, a word or homograph without its mark."""
    assert misplaced(line, line["wordsFrom"]) == []
    assert line["stressed"].replace("\u0301", "") == line["text"]
    marked = re.findall(r"[а-яіїєґ'\u0301]+", line["stressed"], re.I)
    bare = [w for w in marked if len(re.findall("[аеиіоуєїюя]", w, re.I)) > 1 and "\u0301" not in w]
    assert bare == []
    assert set(line["homographs"]) <= {w.replace("\u0301", "").lower() for w in marked if "\u0301" in w}


def test_command_fails_on_a_form_vesum_does_not_have(paths, tmp_path, capsys):
    """Defect: a misspelt word passes unseen. «absent» in the texts file is the only way to allow one."""
    texts = tmp_path / "texts.yaml"
    args = [str(texts), "--words", str(paths[0]), "--vesum", str(paths[1]), "--forms"]
    texts.write_text("groups:\n  A:\n    - {id: one, text: Кава шкла}\n", encoding="utf-8")
    assert main(args) == 1
    shown = capsys.readouterr()
    assert "шкла: not in VESUM" in shown.err and "| one | unclear |" in shown.out  # no lesson that looks final
    texts.write_text("read: {шкла: absent}\ngroups:\n  A:\n    - {id: one, text: Кава шкла}\n", encoding="utf-8")
    assert main(args) == 0
    assert "| one | never | not taught, 1 of 2 forms: шкла (not in VESUM) | not judged |" in capsys.readouterr().out


def test_command_fails_on_a_line_whose_recorded_lesson_is_old(paths, tmp_path):
    """Defect: the word list changes and the lines of the course keep their old lessons unseen."""
    lines, args = tmp_path / "lines.json", ["--words", str(paths[0]), "--vesum", str(paths[1])]
    line = {"id": "one", "text": "Кава", "lesson": 30, "wordsFrom": 27, "construction": {"lesson": 1, "needs": "x"}}
    lines.write_text(json.dumps({"lines": [line]}), encoding="utf-8")
    assert main([str(lines), *args]) == 0
    lines.write_text(json.dumps({"lines": [{**line, "wordsFrom": 26}]}), encoding="utf-8")
    assert main([str(lines), *args]) == 1
