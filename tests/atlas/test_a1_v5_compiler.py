"""Defect cases for the A1 v5 word-card compiler and certifier (#13651).

Each test fails against a naive compiler that copies today's v4 picks (no stress on
polysyllabic forms, the inventory's `noun` bucket for pronouns, examples trusted by their
sentence-level label) and passes on the v5 compiler. The fakes below own all their data.
"""

from __future__ import annotations

import hashlib
from typing import Any

import pytest

from scripts.atlas.a1_v5 import certify
from scripts.atlas.a1_v5 import compiler as c

A = c.ACUTE


class FakeReaders:
    """In-memory stand-in for the read-only Sources and VESUM readers."""

    def __init__(self, *, stress: dict[str, str] | None = None, analyses: dict[str, list[dict[str, Any]]] | None = None,
                 forms: list[dict[str, Any]] | None = None, chunk: dict[str, Any] | None = None) -> None:
        self._stress = stress or {}
        self._analyses = analyses or {}
        self._forms = forms or []
        self._chunk = chunk

    def stress(self, form: str, tags: str | None, lemma: str | None) -> dict[str, Any]:
        reading = self._stress.get(form)
        if reading is None:
            return {"state": "pending", "reason": "no trusted dictionary reading matches supplied context",
                    "readings": []}
        return {"state": "marked", "reason": None,
                "readings": [{"reading": reading, "evidence": [[1, "ulif_forms:1", "0" * 64, "[]"]]}]}

    def analyses(self, form: str) -> list[dict[str, Any]]:
        return self._analyses.get(form, [])

    def entry_forms(self, entry_id: int) -> list[dict[str, Any]]:
        return [form for form in self._forms if form["entry_id"] == entry_id]

    def chunk(self, table: str, row_id: int) -> dict[str, Any]:
        assert self._chunk is not None
        return self._chunk


def vesum(rows: list[tuple[str, str]], lemma: str, entry_id: int = 7) -> list[dict[str, Any]]:
    pos = rows[0][1].split(":")[0]
    return [{"id": index, "entry_id": entry_id, "form": form, "lemma": lemma, "pos": pos, "tags": tags}
            for index, (form, tags) in enumerate(rows, start=1)]


# Pilot paradigms (VESUM tags as stored) with ULIF readings for some forms and none for others.
PARADIGMS = {
    "W-161 птах": (
        "птах",
        [("птах", "noun:anim:m:v_naz"), ("птаха", "noun:anim:m:v_rod"), ("птахові", "noun:anim:m:v_dav"),
         ("птаху", "noun:anim:m:v_dav"), ("птаха", "noun:anim:m:v_zna"), ("птахом", "noun:anim:m:v_oru"),
         ("птахові", "noun:anim:m:v_mis"), ("пташе", "noun:anim:m:v_kly"), ("птахи", "noun:anim:p:v_naz"),
         ("птахів", "noun:anim:p:v_rod"), ("птахам", "noun:anim:p:v_dav"), ("птахами", "noun:anim:p:v_oru"),
         ("птахах", "noun:anim:p:v_mis")],
        {"птаха": f"пта{A}ха", "птахові": f"пта{A}хові", "птаху": f"пта{A}ху", "птахом": f"пта{A}хом",
         "птахи": f"птахи{A}", "птахів": f"птахі{A}в", "птахам": f"птаха{A}м", "птахами": f"птаха{A}ми",
         "птахах": f"птаха{A}х"},
    ),
    "W-003 він": (
        "він",
        [("він", "noun:unanim:m:v_naz:pron:pers:3"), ("його", "noun:unanim:m:v_rod:pron:pers:3"),
         ("нього", "noun:unanim:m:v_rod:pron:pers:3"), ("йому", "noun:unanim:m:v_dav:pron:pers:3"),
         ("ним", "noun:unanim:m:v_oru:pron:pers:3"), ("нім", "noun:unanim:m:v_mis:pron:pers:3"),
         ("ньому", "noun:unanim:m:v_mis:pron:pers:3")],
        {"його": f"його{A}", "нього": f"ньо{A}го"},
    ),
    "W-113 прилетіти": (
        "прилетіти",
        [("прилетіти", "verb:perf:inf"), ("прилечу", "verb:perf:futr:s:1"), ("прилетиш", "verb:perf:futr:s:2"),
         ("прилетить", "verb:perf:futr:s:3"), ("прилетимо", "verb:perf:futr:p:1"),
         ("прилетите", "verb:perf:futr:p:2"), ("прилетять", "verb:perf:futr:p:3")],
        {"прилечу": f"прилечу{A}", "прилетиш": f"прилети{A}ш", "прилетить": f"прилети{A}ть"},
    ),
}


@pytest.mark.parametrize("item", sorted(PARADIGMS))
def test_compiler_marks_stress_on_every_polysyllabic_form_missing_stress_defect(item: str) -> None:
    """Defect class: a polysyllabic form published with no stress helper (116 of 279 v4 cards)."""
    lemma, rows, readings = PARADIGMS[item]
    forms = vesum(rows, lemma)
    pos = c.grammar(forms, lemma)["pos"]
    table = c.build_forms(forms, pos, FakeReaders(stress=readings))
    shown = [item for row in table["rows"] for cell in row["cells"] for item in cell["forms"]]
    assert {entry["plain"] for entry in shown} == {form for form, _ in rows if form != lemma or pos != "verb"}
    for entry in shown:
        helper = entry["stress"]
        assert A not in entry["plain"]
        if c.syllables(entry["plain"]) <= 1:
            assert helper["state"] == "none" and helper["readings"] == []
        elif entry["plain"] in readings:
            assert helper["state"] == "marked"
            assert [r["reading"] for r in helper["readings"]] == [readings[entry["plain"]]]
        else:
            assert helper["state"] == "pending" and helper["reason"]
    certify.check_forms(table)


# The v4 selection registry files these pronouns under `noun` (or `adj`); VESUM tags carry `pron`.
PRONOUNS = [
    ("W-002", "ти", "noun:anim:s:v_naz:pron:pers:2", "pron"),
    ("W-003", "він", "noun:unanim:m:v_naz:pron:pers:3", "pron"),
    ("W-009", "себе", "noun:unanim:s:v_rod:pron:refl", "pron"),
    ("W-010", "мій", "adj:m:v_naz:pron:pos", "pron"),
    ("W-164", "що", "noun:inanim:n:v_naz:pron:int:rel", "pron"),
    ("W-286", "це", "noun:inanim:n:v_naz:pron:dem", "pron"),
    ("W-279", "як", "adv:pron:int:rel", "adv"),
]


@pytest.mark.parametrize(("item", "lemma", "tags", "expected"), PRONOUNS)
def test_compiler_takes_pronoun_pos_from_vesum_not_noun_mislabel_defect(item: str, lemma: str, tags: str,
                                                                          expected: str) -> None:
    """Defect class: personal and other pronouns labelled as nouns from the coarse inventory bucket."""
    forms = vesum([(lemma, tags)], lemma)
    gram = c.grammar(forms, lemma)
    assert gram["pos"] == expected
    assert gram["label"] == c.POS_LABELS[expected]
    record = {"identity": {"vesum": c.vesum_ref(forms[0])}, "headword": {"plain": lemma},
              "grammar": {"pos": gram["pos"]}}
    certify.check_pos(record, FakeReaders(forms=forms))
    with pytest.raises(c.Refusal, match="teaching_pos_mismatch"):
        certify.check_pos({**record, "grammar": {"pos": "noun"}}, FakeReaders(forms=forms))


def address(lemma: str, tags: str) -> list[dict[str, Any]]:
    return [{"id": 1, "entry_id": 9, "form": lemma, "lemma": lemma, "pos": tags.split(":")[0], "tags": tags}]


# Textbook chunks where the span sits in an exercise, a pupil prompt, a heading or a rule table.
EXCLUDED = {
    "numbered task": ("1. Прочитайте речення.\nЦе моя сестра!\n", "Це моя сестра!", "task", {}),
    "task label": ("Завдання. Знайдіть займенник.\nЦе моя сестра!", "Це моя сестра!", "task", {}),
    "flattened margin question": (
        "Купіть мою хустку... Климко пом’явся, переступаючи\nПро що, на вашу думку, свідчить букетик?"
        " Чи про те й те одразу? з ноги на ногу, і сказав:",
        "Климко пом’явся, переступаючи\nПро що, на вашу думку, свідчить букетик? Чи про те й те одразу? з ноги",
        "pupil_prompt", {"вашу": address("ваш", "adj:f:v_zna:pron:pos"),
                         "Купіть": address("купити", "verb:perf:impr:p:2")}),
    "question to the pupil": ("Климко стояв мовчки. Як ти думаєш, чому Климко заступився?",
                              "Як ти думаєш, чому Климко заступився?", "pupil_prompt",
                              {"ти": address("ти", "noun:anim:s:v_naz:pron:pers:2")}),
    "heading": ("ЦЕ МОЯ СЕСТРА\nКлимко йшов додому.", "ЦЕ МОЯ СЕСТРА", "heading", {}),
    "rule table": ("Займенник | Приклад\nмій | Це моя сестра!", "Це моя сестра!", "rule_table", {}),
}


@pytest.mark.parametrize("case", sorted(EXCLUDED))
def test_certifier_refuses_example_from_exercise_or_prompt_passage_defect(case: str) -> None:
    """Defect class: an example span taken from a task, pupil prompt, heading or rule table."""
    text, span, kind, analyses = EXCLUDED[case]
    start = text.index(span)
    chunk = {"table": "textbooks", "row_id": 1, "chunk_id": "book_s0001", "source_file": "book", "text": text,
             "parent_section_id": 1, "author_uk": "Укладач", "title": "Сторінка 1"}
    # The record carries the label a sentence-level v4 filter would give; the certifier must re-derive it.
    example = {
        "plain": span, "passage_type": "textbook_reading", "scope": "textbook_atlas_only",
        "source": {"table": "textbooks", "row_id": 1, "chunk_id": "book_s0001",
                   "chunk_sha256": hashlib.sha256(text.encode()).hexdigest(),
                   "offsets": [start, start + len(span)]},
        "passage": {"attribution": {"author": "Григір Тютюнник", "work": "«Климко»"}},
        "work": {"effective_genre": None},
        "tokens": [{"text": m.group(), "stress": {"state": "none", "readings": []}} for m in c.WORD.finditer(span)],
    }
    with pytest.raises(c.Refusal, match="example_in_excluded_scope:" + kind):
        certify.check_example(example, FakeReaders(analyses=analyses, chunk=chunk))
