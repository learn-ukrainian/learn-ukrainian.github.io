"""Rules for slots where the bound ULIF table and the bound VESUM entry differ, each with its opposite."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.atlas.a1_v9 import compiler, paradigm
from scripts.lexicon.runner.ulif_dictua_parse import parse_ulif_paradigm

HOVORYTY = Path(__file__).parents[1] / "fixtures" / "ulif_dictua" / "hovoryty-paradigm.html"

TENSES = ("Наказовий спосіб", "impr"), ("МАЙБУТНІЙ ЧАС", "futr"), ("ТЕПЕРІШНІЙ ЧАС", "pres")


class _Readers:
    """One ULIF entry: its form rows and the stored page; no other source knows a stress."""

    def __init__(self, rows, page):
        self.rows, self.page = rows, page

    def ulif_forms(self, entry_id):
        return self.rows

    def ulif_paradigm_page(self, entry_id):
        return self.page, None

    def ulif_entries(self, lemma):
        return []


def _rows(printed):
    return [
        {"id": i, "form": compiler.plain(form), "stressed": form, "tags": tags.split(":"), "variant": 1}
        for i, (tags, form) in enumerate(printed, start=1)
    ]


def _binding(label):
    return {"state": "bound", "decided_by": "test", "ulif_entry_id": 1, "ulif_entry_ids": [1], "label": label}


def _verb(vesum, printed, *, lost=None):
    """The present, imperative and future cells of an imperfective verb."""
    table = dict(printed)
    page = [["", "однина", "множина"]]
    for title, tense in TENSES:
        page.append([title])
        for n in "123":
            if lost != f"{tense}:{n}":
                page.append([f"{n} особа", table.get(f"{tense}:s:{n}", ""), table.get(f"{tense}:p:{n}", "")])
    page += [["МИНУЛИЙ ЧАС"], ["чол. р.", "звуча́в", "звуча́ли"]]
    readers = _Readers(_rows(printed), {"rows": page})
    stress = paradigm.StressContext(readers, "звучати", _binding("дієслово недоконаного виду"))
    forms = [
        {"id": i, "entry_id": 9, "form": form, "lemma": "звучати", "pos": "verb", "tags": f"verb:imperf:{tags}"}
        for i, (tags, form) in enumerate(vesum, start=1)
    ]
    aux = type("Aux", (), {"stress": stress, "form": lambda self, key: {"form": "буду", "tags": "verb:imperf:futr"}})()
    column = paradigm.verb_column(forms, "imperf", stress, aux, readers.rows, {})
    return {cell["slot"]: cell for section in column["sections"].values() for cell in section}


VESUM_VERB = [
    ("inf", "звучати"),
    ("pres:s:1", "звучу"),
    ("pres:s:2", "звучиш"),
    ("pres:s:3", "звучить"),
    ("pres:p:3", "звучать"),
    ("impr:s:2", "звучи"),
]
ULIF_VERB = [("inf", "звуча́ти"), ("pres:advp", "звучачи́"), ("pres:s:3", "звучи́ть"), ("pres:p:3", "звуча́ть")]


def test_person_that_ulif_prints_empty_never_blocks_and_is_not_dropped():
    """Fault: «звучати» is refused because VESUM has «звучу» and ULIF prints no first person."""
    cells = _verb(VESUM_VERB, ULIF_VERB)
    for slot, form in (("pres:s:1", "звучу"), ("pres:s:2", "звучиш"), ("impr_synthetic:s:2", "звучи")):
        assert paradigm.blockers(cells[slot]) == [] and cells[slot]["obligation"] == "optional"
        assert [f["plain"] for f in cells[slot]["forms"]] == [form]
        assert cells[slot]["forms"][0]["stress"] == {"state": "unresolved:ulif_slot_omitted", "readings": []}
    # In neither source: an empty cell, and no «я буду …» built for a person the verb does not have.
    assert paradigm.blockers(cells["impr_synthetic:p:1"]) == [] == paradigm.blockers(cells["pres:p:1"])
    assert cells["futr_analytic:p:1"]["forms"] == [] and cells["futr_analytic:s:1"]["forms"]


@pytest.mark.parametrize(
    ("printed", "damage"),
    [
        (ULIF_VERB, {"lost": "pres:1"}),
        (ULIF_VERB[:1], {}),  # a present tense without any third person
    ],
)
def test_cut_ulif_verb_table_proves_nothing(printed, damage):
    """Fault: a person that only our copy of ULIF lost is taken for a person the verb does not have."""
    assert paradigm.blockers(_verb(VESUM_VERB, printed, **damage)["pres:s:1"]) == ["required_stress_unresolved"]


@pytest.mark.parametrize("cut", ["гово́рять", "гово́рить", "говорю́"])
def test_page_cut_off_inside_a_cell_leaves_no_empty_person(cut):
    """Fault: the importer closes the tags of a cut page, and the lost «гово́рять» passes for a person ULIF lacks."""
    html = HOVORYTY.read_text(encoding="utf-8")
    page = parse_ulif_paradigm(html[: html.index(f">{cut}<") + 1])
    stress = paradigm.StressContext(_Readers([], page), "говорити", _binding("дієслово недоконаного виду"))
    assert paradigm.ulif_empty_persons(stress) == {("impr", "s:1")}


def test_other_third_person_or_imperative_in_ulif():
    """Fault: VESUM «боліє» passes under the ULIF entry that prints «боли́ть», or a second person blocks the card."""
    cells = _verb([("pres:s:3", "звучає"), ("impr:s:2", "звучай")], [("impr:s:2", "звучи́"), *ULIF_VERB])
    omitted = compiler.omit_unverified_variants({"cells": list(cells.values())}, True)
    assert paradigm.blockers(cells["pres:s:3"]) == ["required_stress_unresolved"]
    assert [f["plain"] for f in cells["impr_synthetic:s:2"]["forms"]] == ["звучи"]
    assert [o["plain"] for o in omitted] == ["звучай"] and paradigm.blockers(cells["impr_synthetic:s:2"]) == []


CASE_TAGS = [case for case, _ in paradigm.CASES]
SINGULAR = dict(zip(CASE_TAGS, ("та́то", "та́та", "та́ту", "та́та", "та́том", "та́ті", "та́ту"), strict=True))
PLURAL = dict(zip(CASE_TAGS, ("та́ти", "тат", "та́там", "тат", "та́тами", "та́тах", "та́ти"), strict=True))


def _noun(
    vesum_changes=(),
    *,
    vesum_plural=True,
    printed_plural=PLURAL,
    label="іменник чоловічого роду, істота",
    bad=(),
    page_end=None,
    printed_end=None,
    second=(),
):
    vesum = {("m", c): compiler.plain(f) for c, f in SINGULAR.items()}
    vesum |= {("p", c): compiler.plain(f) for c, f in PLURAL.items()} if vesum_plural else {}
    vesum |= dict(vesum_changes)
    forms = [
        {"id": i, "entry_id": 9, "form": form, "lemma": "тато", "pos": "noun", "tags": f"noun:anim:{g}:{case}"}
        for i, ((g, case), form) in enumerate(vesum.items(), start=1)
    ]
    forms += [{**forms[0], "id": 90 + i, "form": f, "tags": f"noun:anim:p:{c}:bad"} for i, (c, f) in enumerate(bad)]
    printed = [
        (f"{c}:{n}", col[c]) for c in CASE_TAGS for n, col in (("s", SINGULAR), ("p", printed_plural)) if c in col
    ][:printed_end]
    labels = dict(paradigm.CASES)
    page = [["відмінок", "однина", "множина"]]
    page += [[labels[c], SINGULAR[c], printed_plural.get(c, "")] for c in CASE_TAGS]
    readers = _Readers(_rows([*second, *printed]), {"rows": page[:page_end]})
    binding = _binding(label)
    stress = paradigm.StressContext(readers, "тато", binding)
    table = paradigm.nominal_table(forms, "noun", "noun", stress, ulif_page=readers.page)
    number, _ = compiler.noun_number(table, forms, binding, {}, readers, "тато")
    omitted = compiler.omit_unverified_variants({"table": table}, True, stress)
    cells = {cell["slot"]: cell for column in table["cells"].values() for cell in column}
    return number, cells, omitted, table["withheld"]


def test_ulif_form_wins_in_a_free_slot_but_not_in_the_genitive_singular():
    """Fault: «тато» is refused for VESUM «татів», or a VESUM entry with another genitive passes («папера»)."""
    _, cells, omitted, _ = _noun({("p", "v_zna"): "татів"})
    assert [(f["plain"], f["origin"]) for f in cells["p:v_zna"]["forms"]] == [("тат", "ulif")]
    assert [o["plain"] for o in omitted] == ["татів"]
    assert not any(paradigm.blockers(cell) for cell in cells.values())
    # The animal and the thing differ only here: under the label of a thing the card still waits.
    _, cells, _, _ = _noun({("p", "v_zna"): "татів"}, label="іменник чоловічого роду")
    assert paradigm.blockers(cells["p:v_zna"]) == ["required_stress_unresolved"]
    _, cells, _, _ = _noun({("m", "v_rod"): "татона"})
    assert paradigm.blockers(cells["s:v_rod"]) == ["required_stress_unresolved"]


def test_word_cut_in_half_at_the_end_of_our_copy_is_not_shown():
    """Fault: a copy cut inside «та́тах» leaves «та́та», which replaces the VESUM form with a printed stress."""
    _, cells, omitted, _ = _noun(printed_plural={**PLURAL, "v_mis": "та́та"}, page_end=7, printed_end=12)
    assert [f["plain"] for f in cells["p:v_mis"]["forms"]] == ["татах"] and omitted == []
    assert paradigm.blockers(cells["p:v_mis"]) == ["required_stress_unresolved"]


def test_empty_plural_column_of_a_cut_copy_is_no_row_of_gaps():
    """Fault: ULIF has no plural, our copy lost its last row, and the VESUM plural passes as six empty cells."""
    for column in ({}, {"v_kly": "</"}):  # the second copy is cut inside a tag of its last cell
        _, cells, _, _ = _noun(printed_plural=column, page_end=None if column else 7, printed_end=7)
        assert paradigm.blockers(cells["p:v_naz"]) == ["required_stress_unresolved"]


def test_noun_case_that_ulif_prints_empty_keeps_the_vesum_form_and_never_a_bad_one():
    """Fault: an empty ULIF case blocks the card, or a form that VESUM marks bad reaches the table."""
    printed = {case: form for case, form in PLURAL.items() if case != "v_dav"}
    _, cells, _, withheld = _noun(printed_plural=printed, bad=[("v_dav", "татям")])
    assert [f["plain"] for f in cells["p:v_dav"]["forms"]] == ["татам"]
    assert cells["p:v_dav"]["obligation"] == "optional" and paradigm.blockers(cells["p:v_dav"]) == []
    assert [(w["plain"], w["reason"]) for w in withheld] == [("татям", "vesum_bad")]
    # The same empty cell as the last one of our copy: the page may be cut off there.
    _, cells, _, _ = _noun(printed_plural=printed, page_end=4)
    assert paradigm.blockers(cells["p:v_dav"]) == ["required_stress_unresolved"]


def test_form_that_vesum_marks_bad_does_not_come_back_through_ulif():
    """Fault: a spelling withheld as `bad` stands in the same slot of the table because ULIF prints it too."""
    _, cells, _, _ = _noun({("p", "v_zna"): "татів"}, bad=[("v_zna", "тат")])
    assert [f["plain"] for f in cells["p:v_zna"]["forms"]] == ["татів"]
    assert paradigm.blockers(cells["p:v_zna"]) == ["required_stress_unresolved"]


def test_second_form_of_ulif_stays_in_the_record_with_both_sources():
    """Fault: «та́тові» or a marked «татам» beside our form joins the table, or vanishes from the record."""
    _, cells, _, _ = _noun(
        second=[("v_dav:s", "та́тові"), ("v_zna:p", "та́тів")], bad=[("v_zna", "татів"), ("v_rod", "татів")]
    )
    assert [[f["plain"] for f in cells[slot]["forms"]] for slot in ("s:v_dav", "p:v_zna")] == [["тату"], ["тат"]]
    (only,), (marked,) = (cells[slot]["unshown_ulif_forms"] for slot in ("s:v_dav", "p:v_zna"))
    assert (only["plain"], only["ulif_form_id"], only["vesum_form_id"]) == ("татові", 1, None)
    assert only["note"] == "vesum_entry_lacks_form" and only["stress"]["readings"][0]["reading"] == "та́тові"
    assert (marked["plain"], marked["ulif_form_id"], marked["vesum_form_id"]) == ("татів", 2, 90)
    assert marked["note"] == "vesum_bad"
    assert [slot for slot, cell in cells.items() if "unshown_ulif_forms" in cell] == ["s:v_dav", "p:v_zna"]


@pytest.mark.parametrize(
    ("second", "label"),
    [(("v_dav", "та́тові"), "іменник чоловічого роду, істота"), (("v_dav:s", "та́тові"), "іменник чоловічого роду")],
)
def test_form_of_another_cell_or_entry_is_no_second_form(second, label):
    """Fault: the record takes a form of another ULIF cell, or of the thing with the name of the animal, for ours."""
    _, cells, _, _ = _noun(second=[second], label=label)
    assert not any("unshown_ulif_forms" in cell for cell in cells.values())


def test_second_person_form_of_a_verb_is_recorded_within_its_own_tense():
    """Fault: «звучи́м» reaches the table, or the future of a two-aspect verb gets its present as a second form."""
    vesum = [*VESUM_VERB, ("pres:p:1", "звучимо"), ("pres:p:1:subst", "звучим"), ("futr:p:1", "звучатимемо")]
    printed = [("pres:p:1", "звучимо́"), ("pres:p:1", "звучи́м"), ("p:1", "звучимо́"), ("futr:p:1", "звуча́тимемо")]
    cells = _verb(vesum, [*printed, *ULIF_VERB])
    assert [f["plain"] for f in cells["pres:p:1"]["forms"]] == ["звучимо"]
    [second] = cells["pres:p:1"]["unshown_ulif_forms"]
    assert (second["plain"], second["ulif_form_id"], second["note"]) == ("звучим", 2, "vesum_subst")
    assert "unshown_ulif_forms" not in cells["futr_synthetic:p:1"]


def test_plural_that_only_ulif_prints_is_shown_with_its_source():
    """Fault: «лютий» (the month) is refused because its VESUM entry has no plural."""
    number, cells, _, _ = _noun(vesum_plural=False)
    assert number == "both" and not any(paradigm.blockers(cell) for cell in cells.values())
    form = cells["p:v_naz"]["forms"][0]
    assert (form["origin"], form["vesum_form_id"], form["note"]) == ("ulif", None, "vesum_entry_lacks_form")
    assert form["stress"]["readings"] == [{"reading": "та́ти", "evidence": [f"ulif_forms:{form['ulif_form_id']}"]}]


@pytest.mark.parametrize(
    "change",
    [
        {"printed_plural": {case: form for case, form in PLURAL.items() if case != "v_oru"}},  # cut column
        {"printed_plural": {**PLURAL, "v_kly": "та́"}},  # cut inside the last word
        {"bad": [("v_zna", "тат")]},  # VESUM marks one of the forms
        {"label": "прикметник"},  # «кохана»: the plural belongs to the adjective «коханий»
        {"label": "іменник жіночого роду, істота"},
    ],
)
def test_cut_marked_or_foreign_plural_is_not_taken(change):
    """Fault: a plural that is cut off, marked by VESUM or that of an adjective is shown for the noun."""
    number, cells, _, _ = _noun(vesum_plural=False, **change)
    assert number == "plural_unverified"
    assert paradigm.blockers(cells["noun_plural:v_naz"]) == ["noun_number_restriction_unreviewed"]


@pytest.mark.parametrize(
    ("case", "teaching", "sourced", "blocked"),
    [
        ("v_mis", "pron", {"нікому": "ніко́му"}, []),
        ("v_mis", "pron", {}, ["required_stress_unresolved"]),  # no form of the case has a source
        ("v_rod", "pron", {"нікому": "ніко́му"}, ["required_stress_unresolved"]),  # the genitive is never relaxed
        ("v_mis", "noun", {"нікому": "ніко́му"}, ["required_stress_unresolved"]),  # an unread article, not an empty one
    ],
)
def test_unstressed_variant_of_a_pronoun_with_an_empty_ulif_article(case, teaching, sourced, blocked):
    """Fault: «нікім» stops the card beside a sourced «ніко́му», or a case without any sourced stress passes."""
    unparsed = {"state": "unresolved:ulif_entry_unparsed"}
    stress = paradigm.StressContext(None, "ніхто", unparsed)
    stress.helper = lambda form, tags, lemma=None: (
        {"state": "marked", "readings": [{"reading": sourced[form], "evidence": ["test"]}]}
        if form in sourced
        else {**unparsed, "readings": []}
    )
    forms = [
        {"id": i, "form": form, "lemma": "ніхто", "pos": "noun", "tags": f"noun:anim:m:{c}:pron:neg"}
        for i, (c, form) in enumerate([("v_naz", "ніхто"), (case, "нікім"), (case, "нікому")], start=1)
    ]
    rows = paradigm.nominal_table(forms, "noun", teaching, stress)["cells"]["x"]
    cell = next(cell for cell in rows if cell["slot"] == f"x:{case}")
    assert paradigm.blockers(cell) == blocked
    assert [(f["plain"], f["origin"]) for f in cell["forms"]] == [("нікім", "vesum"), ("нікому", "vesum")]
    if not blocked:
        assert cell["forms"][0]["stress"] == {"state": "unresolved:ulif_slot_omitted", "readings": []}
