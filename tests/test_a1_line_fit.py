"""Tests of scripts/readings/a1_line_fit.py on a small word list and a small copy of VESUM."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from scripts.readings.a1_line_fit import NEVER, Course, main, measure, summary

WORDS = """lesson word lemma also pos english
1 так так _ particle yes
2 а а _ conjunction and
5 школа школа _ noun_f school
8 твій твій твоя pronoun your
18 брат брат _ noun_m brother
24 читати читати _ verb_impf to_read
27 кава кава _ noun_f coffee
2 будь_ласка будь_ласка _ phrase please
51 перший перший _ ordinal first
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


def lesson(paths: tuple[Path, Path], text: str, read: dict[str, str] | None = None, grammar: dict | None = None) -> int:
    return summary(measure(Course(*paths), text, read or {}), grammar)[0]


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
    _, _, problems = summary(measure(Course(*paths), "брати", {}))
    assert len(problems) == 1 and "say which reading is meant" in problems[0]
    assert lesson(paths, "брати", {"брати": "брат|noun"}) == 30
    assert lesson(paths, "брати", {"брати": "брати|verb"}) == NEVER


def test_grammar_note_can_only_delay_a_text(paths):
    """Defect: a hand-written note that makes a text look easier than its words are."""
    assert lesson(paths, "школу", grammar={"lesson": 10, "why": "early"}) == 29
    assert lesson(paths, "школу", grammar={"lesson": 60, "why": "late"}) == 60
    assert lesson(paths, "школу", grammar={"lesson": None, "why": "never"}) == NEVER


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
    assert "| one | never | not taught, 1 of 2 forms: шкла (not in VESUM) |" in capsys.readouterr().out
