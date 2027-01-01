"""Defect classes of word-card design v9, on synthetic store rows (no store access)."""

from __future__ import annotations

from html.parser import HTMLParser

import pytest

from scripts.atlas.a1_v9 import build, compiler, examples, paradigm, preview, site_export


class _Stress:
    """Stress context stand-in: one fixed helper per written form."""

    def __init__(self, readings: dict[str, str | None]) -> None:
        self.readings = readings

    def helper(self, form, tags, lemma=None):
        if paradigm.syllables(form) <= 1:
            return {"state": "none", "readings": []}
        reading = self.readings.get(form)
        if reading is None:
            return {"state": "unresolved:ulif_slot_omitted", "readings": []}
        return {"state": "marked", "readings": [{"reading": reading, "evidence": ["ulif_forms:1"]}]}


class _Aux:
    def __init__(self) -> None:
        self.stress = _Stress(
            {
                "буду": "бу́ду",
                "будеш": "бу́деш",
                "буде": "бу́де",
                "будемо": "бу́демо",
                "будете": "бу́дете",
                "будуть": "бу́дуть",
                "була": "була́",
                "було": "було́",
                "були": "були́",
            }
        )
        self.forms = {
            ("futr", "s:1"): "буду",
            ("futr", "s:2"): "будеш",
            ("futr", "s:3"): "буде",
            ("futr", "p:1"): "будемо",
            ("futr", "p:2"): "будете",
            ("futr", "p:3"): "будуть",
            ("past", "m"): "був",
            ("past", "f"): "була",
            ("past", "n"): "було",
            ("past", "p"): "були",
        }

    def form(self, key):
        return {"form": self.forms[key], "tags": "verb:imperf"} if key in self.forms else None


def _verb_rows(lemma: str, stems: dict[str, str]) -> list[dict]:
    rows = [{"id": 1, "entry_id": 9, "form": lemma, "lemma": lemma, "pos": "verb", "tags": "verb:imperf:inf"}]
    for index, (tags, form) in enumerate(stems.items(), start=2):
        rows.append(
            {"id": index, "entry_id": 9, "form": form, "lemma": lemma, "pos": "verb", "tags": f"verb:imperf:{tags}"}
        )
    return rows


def test_required_synthesized_cell_never_published_with_guessed_stress():
    """Defect class: a required analytic future shown with a guessed stress when its infinitive has none."""
    rows = _verb_rows(
        "ремонтувати",
        {
            "pres:s:1": "ремонтую",
            "pres:s:2": "ремонтуєш",
            "pres:s:3": "ремонтує",
            "pres:p:1": "ремонтуємо",
            "pres:p:2": "ремонтуєте",
            "pres:p:3": "ремонтують",
            "past:m": "ремонтував",
            "past:f": "ремонтувала",
            "past:n": "ремонтувало",
            "past:p": "ремонтували",
            "impr:s:2": "ремонтуй",
            "impr:p:1": "ремонтуймо",
            "impr:p:2": "ремонтуйте",
        },
    )
    marked = {row["form"]: row["form"].replace("ту", "ту́", 1) for row in rows if row["form"] != "ремонтувати"}
    column = paradigm.verb_column(rows, "imperf", _Stress(marked), _Aux(), [], {})
    analytic = column["sections"]["futr_analytic"]
    assert all(cell["form_state"] == "synthesized" for cell in analytic)
    assert all(cell["stress_state"] == "unresolved:component_stress_unresolved" for cell in analytic)
    assert all(
        form["vesum_form_id"] is None and form["stress"]["readings"] == []
        for cell in analytic
        for form in cell["forms"]
    )
    assert all(paradigm.blockers(cell) == ["required_stress_unresolved"] for cell in analytic)


def test_card_wide_plural_dash_requires_every_included_sense():
    """Defect class: a sense-1 «тільки одн.» suppressing the plural of a card that also shows sense 2."""
    block = {
        "header": {"singular_only": []},
        "senses": [
            {"sense_id": "s1", "singular_only": ["sum20_mirror_articles:6819 [20:34]"]},
            {"sense_id": "s2", "singular_only": []},
        ],
    }
    forms = [
        {"id": n, "form": f, "tags": f"noun:inanim:m:{case}"}
        for n, (f, case) in enumerate((("безум", "v_naz"), ("безуму", "v_rod")), start=1)
    ]
    table = {
        "columns": [{"key": "s", "label": "однина"}],
        "cells": {
            "s": [
                paradigm.make_cell("s:v_naz", "називний", "required", []),
                paradigm.make_cell("s:v_rod", "родовий", "required", []),
            ]
        },
    }
    number, restrictions = compiler.noun_number(table, forms, {}, block)
    assert number == "plural_unverified"
    assert restrictions == [
        {"kind": "singularia_tantum", "sense_id": "s1", "evidence": ["sum20_mirror_articles:6819 [20:34]"]}
    ]
    plural = table["cells"]["p"]
    assert all(cell["form_state"] == "unresolved:plural_unattested_unverified" for cell in plural)
    assert all(paradigm.blockers(cell) == ["noun_number_restriction_unreviewed"] for cell in plural)
    block["senses"][1]["singular_only"] = ["sum20_mirror_articles:6819 [600:614]"]
    table["columns"], table["cells"] = table["columns"][:1], {"s": table["cells"]["s"]}
    number, _ = compiler.noun_number(table, forms, {}, block)
    assert number == "singularia_tantum"
    assert all(cell["form_state"] == "structurally_absent:singularia_tantum" for cell in table["cells"]["p"])


class _Ulif:
    def __init__(self, entries):
        self.entries = entries

    def ulif_entries(self, lemma):
        return self.entries.get(lemma, [])


def test_distinct_unresolved_store_states_keep_distinct_reason_codes():
    """Defect class: a ULIF-only imperative or a ULIF aspect-label conflict collapsed into a generic miss."""
    rows = _verb_rows("могти", {"pres:s:1": "можу", "pres:p:3": "можуть", "past:m": "міг"})
    ulif_impr = [{"id": 5, "form": "можи", "stressed": "можи́", "tags": ["impr", "s", "2"], "variant": 1}]
    with_ulif = paradigm.verb_column(rows, "imperf", _Stress({}), _Aux(), ulif_impr, {})
    without = paradigm.verb_column(rows, "imperf", _Stress({}), _Aux(), [], {})
    assert {c["form_state"] for c in with_ulif["sections"]["impr_synthetic"]} == {"unresolved:impr_ulif_only"}
    assert {c["form_state"] for c in without["sections"]["impr_synthetic"]} == {"unresolved:vesum_impr_absent"}
    assert all(paradigm.blockers(c) == ["impr_absence_unreviewed"] for c in with_ulif["sections"]["impr_synthetic"])
    readers = _Ulif(
        {
            "покупати": [
                {
                    "id": 174520,
                    "headword": "покупа́ти",
                    "label": "дієслово недоконаного виду",
                    "status": "ok",
                    "sha256": "x",
                }
            ]
        }
    )
    assert compiler.ulif_binding(readers, "покупати", "verb", "perf")["state"] == "unresolved:aspect_label_conflict"
    assert compiler.ulif_binding(readers, "поремонтувати", "verb", "perf")["state"] == "unresolved:ulif_entry_missing"


class _Chunks:
    """Synthetic textbook rows and VESUM/PULS readings for example admission."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.sources = self

    def execute(self, sql, params):
        self.row = (params[0], "book_c1", "1-klas-test", "1", "t", "a", "a", self.text)
        return self

    def fetchone(self):
        return self.row

    def analyses(self, word):
        tags = {"я": "noun:anim:s:v_naz:pron:pers:1", "мелю": "verb:imperf:pres:s:1"}.get(word)
        return [{"lemma": word, "tags": tags}] if tags else []

    def puls_level(self, lemma):
        return "A1"


def test_example_from_error_correction_chunk_is_never_admitted():
    """Defect class: an example drawn from an error-correction exercise (deliberate mistakes) reaches the card.

    The sentence is the design §6.A.2 fixture textbooks:54195 «Я мелю каву.», under «Виправте помилки в
    реченнях:». The same sentence in a clean chunk is admitted, so only the exercise scope refuses it.
    """
    sentence = "Я мелю каву."
    sense = {"sense_id": "s3", "definition": "Тонізуючий напій, який отримують із зерен кави."}
    link = "1" * 64

    def pick(chunk: str) -> dict:
        start = chunk.index(sentence)
        passage = {
            "table": "textbooks",
            "id": 54195,
            "chunk_id": "book_c1",
            "source_file": "1-klas-test",
            "chunk_sha256": examples.text_sha256(chunk),
            "span": [start, start + len(sentence)],
        }
        value = examples.review_value("wc_py0epqn7swtw", sentence, passage, sense, link)
        return {
            "text": sentence,
            "passage": passage,
            "sense_id": "s3",
            "contributor": {"model": "claude-opus-5-5", "family": "anthropic"},
            "review": {
                "id": "review-task",
                "reviewer_model": "gpt-6.2-sol",
                "verdict": "APPROVE",
                "value_sha256": value,
                "pinned_head": "0" * 40,
                "recorded_at": "2026-12-06T00:00:00Z",
            },
        }

    clean = "Ранок.\n\nЯ мелю каву.\n"
    admitted = examples.admit(_Chunks(clean), pick(clean), "wc_py0epqn7swtw", [sense], {"каву"}, link)
    assert admitted["state"] == "admitted"
    exercise = "Виправте помилки в реченнях:\n\nЯ мелю каву.\n"
    refused = examples.admit(_Chunks(exercise), pick(exercise), "wc_py0epqn7swtw", [sense], {"каву"}, link)
    assert refused["state"] == "pending_admission"
    assert "error_correction" in refused["excluded_scope"]


class _UlifPageReaders:
    """Synthetic ULIF readers with stored paradigm pages for noun-plural rule tests (no live stores)."""

    def __init__(
        self,
        *,
        entries: dict[str, list[dict]],
        forms: dict[int, list[dict]],
        pages: dict[int, dict | None],
        failures: dict[int, str] | None = None,
    ) -> None:
        self._entries = entries
        self._forms = forms
        self._pages = pages
        self._failures = failures or {}

    def ulif_entries(self, lemma: str) -> list[dict]:
        return self._entries.get(lemma, [])

    def ulif_forms(self, entry_id: int) -> list[dict]:
        return self._forms.get(entry_id, [])

    def ulif_paradigm_page(self, entry_id: int) -> tuple[dict | None, str | None]:
        return self._pages.get(entry_id), self._failures.get(entry_id)


def _sg_forms(lemma: str, forms_by_case: dict[str, str], *, extra_pl: dict[str, str] | None = None) -> list[dict]:
    rows = []
    fid = 1
    for case, form in forms_by_case.items():
        rows.append({"id": fid, "form": form, "tags": f"noun:inanim:n:{case}"})
        fid += 1
    for case, form in (extra_pl or {}).items():
        rows.append({"id": fid, "form": form, "tags": f"noun:inanim:p:{case}"})
        fid += 1
    return rows


def _sg_table(forms_by_case: dict[str, str], *, extra_pl: dict[str, str] | None = None) -> dict:
    s_cells = [
        paradigm.make_cell(
            f"s:{case}",
            label,
            "optional" if case == "v_kly" else "required",
            [
                {
                    "plain": forms_by_case[case],
                    "origin": "vesum",
                    "vesum_form_id": idx,
                    "tags": f"noun:inanim:n:{case}",
                    "condition": None,
                    "stress": {
                        "state": "marked",
                        "readings": [{"reading": forms_by_case[case] + "́", "evidence": ["ulif_forms:1"]}],
                    },
                }
            ],
        )
        for idx, (case, label) in enumerate(paradigm.CASES, start=1)
    ]
    columns = [{"key": "s", "label": "однина"}]
    cells: dict[str, list[dict]] = {"s": s_cells}
    if extra_pl:
        columns.append({"key": "p", "label": "множина"})
        cells["p"] = [
            paradigm.make_cell(
                f"p:{case}",
                label,
                "optional" if case == "v_kly" else "required",
                [
                    {
                        "plain": extra_pl[case],
                        "origin": "vesum",
                        "vesum_form_id": 100 + idx,
                        "tags": f"noun:inanim:p:{case}",
                        "condition": None,
                        "stress": {"state": "unresolved:ulif_slot_omitted", "readings": []},
                    }
                ],
            )
            for idx, (case, label) in enumerate(paradigm.CASES, start=1)
        ]
    return {"columns": columns, "cells": cells}


_MOLOKO_CASES = {
    "v_naz": "молоко",
    "v_rod": "молока",
    "v_dav": "молоку",
    "v_zna": "молоко",
    "v_oru": "молоком",
    "v_mis": "молоці",
    "v_kly": "молоко",
}
_MOLOKO_ULIF_ROWS = [
    ["відмінок", "однина", "множина"],
    ["називний", "молоко́", ""],
    ["родовий", "молока́", ""],
    ["давальний", "молоку́", ""],
    ["знахідний", "молоко́", ""],
    ["орудний", "молоко́м", ""],
    ["місцевий", "на/у молоці́", ""],
    ["кличний", "молоко́*", ""],
]


def test_ulif_no_plural_rule_blocks_partial_cut_plural_only_and_sibling_plural():
    """Defect class: partial plural, unreadable/malformed ULIF JSON, plural-only word, or plural-bearing sibling triggers no-plural rule."""
    block = {"header": {"singular_only": []}, "senses": [{"sense_id": "s1", "singular_only": []}]}
    binding = {"state": "bound", "ulif_entry_id": 1, "headword": "молоко́", "label": "іменник середнього роду"}

    # 1. Partial plural printed in page table (even with empty ulif_forms) still blocks.
    partial_rows = [list(r) for r in _MOLOKO_ULIF_ROWS]
    partial_rows[1][2] = "молока́"
    # 2. Truncated rows, missing singular case, cut HTML, missing page, parser failure, or non-list/non-str JSON rows all block without TypeError.
    missing_case_rows = [list(r) for r in _MOLOKO_ULIF_ROWS]
    missing_case_rows[7][0] = "інший"
    non_str_header = [["відмінок", None, "множина"], *_MOLOKO_ULIF_ROWS[1:]]
    non_str_cell = [list(r) for r in _MOLOKO_ULIF_ROWS]
    non_str_cell[1][1] = None
    for page, fail in (
        ({"rows": partial_rows, "raw_html": "<table><tr><td>відмінок</td></tr></table>"}, None),
        ({"rows": _MOLOKO_ULIF_ROWS[:5], "raw_html": "<table></table>"}, None),
        ({"rows": missing_case_rows, "raw_html": "<table></table>"}, None),
        ({"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table><tr><td>cut"}, None),
        (None, None),
        ({"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table></table>"}, "extraction_defect: unrecognized_article"),
        ({"rows": [None, *_MOLOKO_ULIF_ROWS[1:]], "raw_html": "<table></table>"}, None),
        ({"rows": non_str_header, "raw_html": "<table></table>"}, None),
        ({"rows": non_str_cell, "raw_html": "<table></table>"}, None),
    ):
        readers = _UlifPageReaders(
            entries={"молоко": [{"id": 1, "headword": "молоко́", "label": "іменник середнього роду", "status": "ok"}]},
            forms={1: []},
            pages={1: page},
            failures={1: fail} if fail else {},
        )
        table = _sg_table(_MOLOKO_CASES)
        number, _ = compiler.noun_number(table, _sg_forms("молоко", _MOLOKO_CASES), binding, block, readers, "молоко")
        assert number == "plural_unverified"
        assert all(paradigm.blockers(c) == ["noun_number_restriction_unreviewed"] for c in table["cells"]["p"])

    # Malformed stored JSON in ulif_forms (`tags` not a list of strings) also fails closed without TypeError.
    for bad_forms in (
        [{"id": 1, "form": "молоко", "stressed": "молоко́", "tags": None, "variant": 1}],
        [{"id": 1, "form": "молоко", "stressed": "молоко́", "tags": [1, "s"], "variant": 1}],
    ):
        bad_form_readers = _UlifPageReaders(
            entries={"молоко": [{"id": 1, "headword": "молоко́", "label": "іменник середнього роду", "status": "ok"}]},
            forms={1: bad_forms},
            pages={1: {"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table></table>"}},
        )
        assert not compiler.ulif_page_has_no_plural(bad_form_readers, binding, "молоко")
        dup_readers = _DictReaders(
            ulif_entries={
                "молоко": [
                    {"id": 1, "headword": "молоко́", "label": "іменник середнього роду", "status": "ok", "sha256": "a"},
                    {"id": 2, "headword": "молоко́", "label": "іменник середнього роду", "status": "ok", "sha256": "b"},
                ]
            },
            ulif_forms={1: bad_forms, 2: bad_forms},
        )
        bad_ctx = paradigm.StressContext(dup_readers, "молоко", binding)
        assert bad_ctx.helper("молоко", "noun:inanim:n:v_naz")["state"] == "unresolved:ulif_slot_omitted"
        assert compiler.ulif_binding(dup_readers, "молоко", "noun", None)["state"] == "unresolved:same_label_homonyms"

    # 2b. A sense marked plural-only elsewhere in the article («жито», ВТС 3159 sense 3) does not hold the singular
    # that ULIF prints for this entry; case 1 above keeps the hold when the ULIF table is cut or partial.
    zhyto_block = {
        "header": {"singular_only": []},
        "senses": [
            {"sense_id": "s1", "singular_only": [], "plural_only": []},
            {"sense_id": "s2", "singular_only": [], "plural_only": []},
            {"sense_id": "s3", "singular_only": [], "plural_only": ["slovnyk_me_entries:3159 [116:126]"]},
        ],
    }
    zhyto_readers = _UlifPageReaders(
        entries={"жито": [{"id": 70921, "headword": "жи́то", "label": "іменник середнього роду", "status": "ok"}]},
        forms={70921: [{"id": 1, "form": "жито", "stressed": "жи́то", "tags": ["v_naz", "s"], "variant": 1}]},
        pages={70921: {"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table></table>"}},
    )
    zhyto_binding = {"state": "bound", "ulif_entry_id": 70921, "headword": "жи́то", "label": "іменник середнього роду"}
    zhyto_table = _sg_table(_MOLOKO_CASES)
    number, _ = compiler.noun_number(
        zhyto_table, _sg_forms("жито", _MOLOKO_CASES), zhyto_binding, zhyto_block, zhyto_readers, "жито"
    )
    assert number == "ulif_no_plural"
    assert "p" not in zhyto_table["cells"] and zhyto_table["plural_note"]

    # 3. Plural-only noun («двері») never triggers the singular-only rule, even if page looks singular-complete;
    # an unconfirmed plural-only noun still blocks on singular cells.
    dveri_readers = _UlifPageReaders(
        entries={"двері": [{"id": 57642, "headword": "две́рі", "label": "множинний іменник", "status": "ok"}]},
        forms={57642: []},
        pages={57642: {"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table></table>"}},
    )
    dveri_binding = {"state": "bound", "ulif_entry_id": 57642, "headword": "две́рі", "label": "множинний іменник"}
    assert not compiler.ulif_page_has_no_plural(dveri_readers, dveri_binding, "двері")
    dveri_table = {
        "columns": [{"key": "p", "label": "множина"}],
        "cells": {"p": [paradigm.make_cell("p:v_naz", "називний", "required", [])]},
    }
    number, _ = compiler.noun_number(
        dveri_table,
        [{"id": 1, "form": "двері", "tags": "noun:inanim:p:v_naz:ns"}],
        {"state": "unresolved:ulif_entry_missing"},
        {},
        dveri_readers,
        "двері",
    )
    assert number == "pluralia_tantum"
    assert paradigm.blockers(dveri_table["cells"]["s"][0]) == ["required_form_unresolved"]

    # 4. Homonym whose co-bound or undecided same-label sibling prints a plural stays blocked.
    with_pl_rows = [list(r) for r in _MOLOKO_ULIF_ROWS]
    with_pl_rows[1][2] = "зв'язки́"
    hom_readers = _UlifPageReaders(
        entries={
            "зв'язок": [
                {"id": 83553, "headword": "зв'язо́к", "label": "іменник чоловічого роду", "status": "ok"},
                {"id": 83554, "headword": "зв'язо́к", "label": "іменник чоловічого роду", "status": "ok"},
            ]
        },
        forms={83553: [], 83554: []},
        pages={
            83553: {"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table></table>"},
            83554: {"rows": with_pl_rows, "raw_html": "<table></table>"},
        },
    )
    for bad_binding in (
        {"state": "unresolved:same_label_homonyms"},
        {
            "state": "bound",
            "ulif_entry_id": 83553,
            "ulif_entry_ids": [83553, 83554],
            "headword": "зв'язо́к",
            "label": "іменник чоловічого роду",
            "decided_by": "test",
        },
        {"state": "bound", "ulif_entry_id": 83553, "headword": "зв'язо́к", "label": "іменник чоловічого роду"},
    ):
        assert not compiler.ulif_page_has_no_plural(hom_readers, bad_binding, "зв'язок")


def test_ulif_no_plural_rule_accepts_moloko_and_keeps_vesum_plural_for_kava():
    """Defect class: noun with complete 7-case ULIF singular and empty ULIF plural column still blocks or prints dash."""
    readers = _UlifPageReaders(
        entries={"молоко": [{"id": 121107, "headword": "молоко́", "label": "іменник середнього роду", "status": "ok"}]},
        forms={121107: [{"id": 1, "form": "молоко", "stressed": "молоко́", "tags": ["v_naz", "s"], "variant": 1}]},
        pages={121107: {"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table><tr><td>молоко́</td></tr></table>"}},
    )
    table = _sg_table(_MOLOKO_CASES)
    binding = {"state": "bound", "ulif_entry_id": 121107, "headword": "молоко́", "label": "іменник середнього роду"}
    block = {"header": {"singular_only": []}, "senses": [{"sense_id": "s1", "singular_only": []}]}
    number, restrictions = compiler.noun_number(
        table, _sg_forms("молоко", _MOLOKO_CASES), binding, block, readers, "молоко"
    )
    assert number == "ulif_no_plural"
    assert restrictions == []
    assert [c["key"] for c in table["columns"]] == ["s"]
    assert "p" not in table["cells"]
    assert isinstance(table["plural_note"], str) and table["plural_note"]
    assert "unshown_plural" not in table

    # When VESUM has plural forms (кава: 91699 inanimate has no plural; 91700 animate sibling has plural),
    # the bound inanimate entry shows only singular + note and preserves VESUM plural in the record with its source.
    kava_sg = {
        "v_naz": "кава",
        "v_rod": "кави",
        "v_dav": "каві",
        "v_zna": "каву",
        "v_oru": "кавою",
        "v_mis": "каві",
        "v_kly": "каво",
    }
    kava_pl = {
        "v_naz": "кави",
        "v_rod": "кав",
        "v_dav": "кавам",
        "v_zna": "кави",
        "v_oru": "кавами",
        "v_mis": "кавах",
        "v_kly": "кави",
    }
    kava_no_pl = [
        ["відмінок", "однина", "множина"],
        ["називний", "ка́ва", ""],
        ["родовий", "ка́ви", ""],
        ["давальний", "ка́ві", ""],
        ["знахідний", "ка́ву", ""],
        ["орудний", "ка́вою", ""],
        ["місцевий", "на/у ка́ві", ""],
        ["кличний", "ка́во*", ""],
    ]
    kava_anim_pl = [
        ["відмінок", "однина", "множина"],
        ["називний", "ка́ва", "ка́ви"],
        ["родовий", "ка́ви", "кав"],
        ["давальний", "ка́ві", "ка́вам"],
        ["знахідний", "ка́ву", "ка́ви, кав"],
        ["орудний", "ка́вою", "ка́вами"],
        ["місцевий", "на/у ка́ві", "на/у ка́вах"],
        ["кличний", "ка́во", "ка́ви"],
    ]
    kava_readers = _UlifPageReaders(
        entries={
            "кава": [
                {"id": 91699, "headword": "ка́ва", "label": "іменник жіночого роду", "status": "ok"},
                {"id": 91700, "headword": "ка́ва", "label": "іменник жіночого роду, істота", "status": "ok"},
            ]
        },
        forms={
            91699: [{"id": 1, "form": "кава", "stressed": "ка́ва", "tags": ["v_naz", "s"], "variant": 1}],
            91700: [{"id": 2, "form": "кави", "stressed": "ка́ви", "tags": ["v_naz", "p"], "variant": 1}],
        },
        pages={
            91699: {"rows": kava_no_pl, "raw_html": "<table></table>"},
            91700: {"rows": kava_anim_pl, "raw_html": "<table></table>"},
        },
    )
    kava_table = _sg_table(kava_sg, extra_pl=kava_pl)
    kava_binding = {
        "state": "bound",
        "ulif_entry_id": 91699,
        "ulif_entry_ids": [91699],
        "headword": "ка́ва",
        "label": "іменник жіночого роду",
        "decided_by": "ulif_dictua_entries:91699 sense_gloss (напій)",
    }
    kava_forms = _sg_forms("кава", kava_sg, extra_pl=kava_pl)
    number, _ = compiler.noun_number(kava_table, kava_forms, kava_binding, block, kava_readers, "кава")
    assert number == "ulif_no_plural"
    assert [c["key"] for c in kava_table["columns"]] == ["s"]
    assert "p" not in kava_table["cells"]
    assert kava_table["plural_note"] == table["plural_note"]
    assert len(kava_table["unshown_plural"]) == 7
    assert all(item["source"] == "vesum" and item["vesum_form_id"] for item in kava_table["unshown_plural"])
    assert {item["plain"] for item in kava_table["unshown_plural"]} == set(kava_pl.values())

    # Compiled records store plural_note and unshown_plural only under paradigm when present,
    # and preview HTML renders the escaped plural_note inside <section class="wc-paradigm"> after </table>.
    class _ParadigmParser(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.in_paradigm = False
            self.saw_table_close = False
            self.in_note = False
            self.notes: list[tuple[bool, str]] = []
            self.unexpected_tags: list[str] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            cls = dict(attrs).get("class") or ""
            if tag == "section" and "wc-paradigm" in cls.split():
                self.in_paradigm = True
                self.saw_table_close = False
            elif self.in_paradigm and tag == "p" and "wc-note" in cls.split():
                self.in_note = True
                self.notes.append((self.saw_table_close, ""))
            elif self.in_note:
                self.unexpected_tags.append(tag)

        def handle_endtag(self, tag: str) -> None:
            if self.in_paradigm and tag == "table":
                self.saw_table_close = True
            elif self.in_note and tag == "p":
                self.in_note = False
            elif self.in_paradigm and tag == "section":
                self.in_paradigm = False

        def handle_data(self, data: str) -> None:
            if self.in_note:
                after_table, prev = self.notes[-1]
                self.notes[-1] = (after_table, prev + data)

    class _FullPageReaders(_FullReaders):
        def __init__(self, *, pages: dict[int, dict | None], **kwargs) -> None:
            super().__init__(**kwargs)
            self._pages = pages

        def ulif_paradigm_page(self, entry_id: int) -> tuple[dict | None, str | None]:
            return self._pages.get(entry_id), None

    moloko_entries = {
        1: [
            {
                "id": idx,
                "entry_id": 1,
                "form": form,
                "lemma": "молоко",
                "pos": "noun",
                "tags": f"noun:inanim:n:{case}",
            }
            for idx, (case, form) in enumerate(_MOLOKO_CASES.items(), start=1)
        ]
    }
    moloko_ulif_forms = [
        {"id": idx, "form": form, "stressed": form + "́", "tags": [case, "s"], "variant": 1}
        for idx, (case, form) in enumerate(_MOLOKO_CASES.items(), start=1)
    ]
    full_readers = _FullPageReaders(
        entry_forms_map=moloko_entries,
        ulif_entries={
            "молоко": [
                {
                    "id": 121107,
                    "headword": "молоко́",
                    "label": "іменник середнього роду",
                    "status": "ok",
                    "sha256": "m",
                    "gloss": "",
                }
            ]
        },
        ulif_forms={121107: moloko_ulif_forms},
        mirror={"молоко": [_mirror(55091, "молоко", "молоко МОЛОКО́, а́, с. 1. Біла рідина. Джерело: СУМ-20")]},
        pages={121107: {"rows": _MOLOKO_ULIF_ROWS, "raw_html": "<table></table>"}},
    )
    moloko_card = compiler.compile_card(
        {"word_id": "W-1", "card_id": "wc_moloko000001", "text": "молоко", "entry": {"entry_id": 1}},
        full_readers,
        _Aux(),
        {},
    )
    assert "plural_note" not in moloko_card
    assert "unshown_plural" not in moloko_card["paradigm"]
    note_text = moloko_card["paradigm"]["plural_note"]
    assert isinstance(note_text, str) and note_text

    receipt = {
        "count": 1,
        "status": {"ready": 1, "held": 0, "blocked": 0},
        "pins": {"sources_generation": "test-gen"},
    }
    for rendered in (preview.render_card(moloko_card), preview.render_page([moloko_card], receipt)):
        parser = _ParadigmParser()
        parser.feed(rendered)
        assert parser.notes == [(True, note_text)]
        assert parser.unexpected_tags == []

    # Escaping check: HTML metacharacters in plural_note stay literal text and never create tags.
    escaped_card = {**moloko_card, "paradigm": {**moloko_card["paradigm"], "plural_note": "Примітка <script>&\"'"}}
    esc_parser = _ParadigmParser()
    esc_parser.feed(preview.render_card(escaped_card))
    assert esc_parser.notes == [(True, "Примітка <script>&\"'")]
    assert esc_parser.unexpected_tags == []

    # When plural_note is absent, no wc-note paragraph appears inside the paradigm section.
    plain_paradigm = {k: v for k, v in moloko_card["paradigm"].items() if k != "plural_note"}
    plain_parser = _ParadigmParser()
    plain_parser.feed(preview.render_card({**moloko_card, "paradigm": plain_paradigm}))
    assert plain_parser.notes == []


class _DictReaders:
    """Synthetic allowlisted dictionary readers (no live stores)."""

    def __init__(
        self,
        *,
        official: dict[str, list[dict]] | None = None,
        mirror: dict[str, list[dict]] | None = None,
        vts: dict[str, list[dict]] | None = None,
        ulif_entries: dict[str, list[dict]] | None = None,
        ulif_forms: dict[int, list[dict]] | None = None,
    ) -> None:
        self._official = official or {}
        self._mirror = mirror or {}
        self._vts = vts or {}
        self._ulif_entries = ulif_entries or {}
        self._ulif_forms = ulif_forms or {}

    def sum20_official(self, key: str) -> list[dict]:
        return self._official.get(key, [])

    def sum20_mirror(self, key: str) -> list[dict]:
        return self._mirror.get(key, [])

    def vts(self, key: str) -> list[dict]:
        return self._vts.get(key, [])

    def ulif_entries(self, lemma: str) -> list[dict]:
        return self._ulif_entries.get(lemma, [])

    def ulif_forms(self, entry_id: int) -> list[dict]:
        return self._ulif_forms.get(entry_id, [])

    def stress(self, form: str, tags: str | None, lemma: str | None) -> dict:
        return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}


def _sum20(aid: int, headword: str, text: str) -> dict:
    return {"table": "sum20_articles", "id": aid, "headword": headword, "article_text": text, "sha256": "0" * 64}


def _mirror(aid: int, headword: str, text: str) -> dict:
    return {"table": "sum20_mirror_articles", "id": aid, "headword": headword, "article_text": text, "sha256": "0" * 64}


def _vts(aid: int, text: str) -> dict:
    return {
        "table": "slovnyk_me_entries",
        "id": aid,
        "headword": text.split()[0],
        "article_text": text,
        "sha256": "0" * 64,
    }


def test_choose_partition_checks_all_official_rows_aspect_redirect_stress_and_dual_stress():
    """Defect class: choose_partition returns first official row, drops redirect stress, or rejects dual-stress heads."""
    prok_50 = _sum20(50, "ПРОКИДАТИСЯ", "ПРОКИ́ДАТИСЯ , аюся, аєшся, док., рідко. 1 . Кидатися якийсь час .")
    prok_51 = _sum20(
        51,
        "ПРОКИДАТИСЯ",
        "ПРОКИДА́ТИСЯ , а́юся, а́єшся, недок., ПРОКИ́НУТИСЯ, нуся, нешся, док. 1 . Переставати спати, дрімати .",
    )
    prok_redir = _mirror(104855, "прокинутися", "прокинутися ПРОКИ́НУТИСЯ див. прокида́тися. Джерело: СУМ-20")
    atlas_1918 = _sum20(1918, "АТЛАС", "А́ТЛАС , у, ч. 1 . Збірник географічних карт .")
    atlas_1919 = _sum20(1919, "АТЛАС", "АТЛА́С , у, ч., текст. Шовкова тканина .")
    apostrof = _sum20(
        1564, "АПОСТРОФ", "АПО́СТРО́Ф , а, ч. Знак у вигляді коми, який ставиться вгорі після приголосного ."
    )
    takozh = _mirror(137258, "також", "також ТА́КО́Ж. 1. присл. Так само. 3. спол. Для приєднання. Джерело: СУМ-20")
    vyshyvanka = _mirror(18471, "вишиванка", "вишиванка ВИШИ́ВА́НКА, и, ж. Вишита сорочка. Джерело: СУМ-20")
    noutbuk = _mirror(69103, "ноутбук", "ноутбук НО́УТБУК, а, ч. Портативний комп'ютер. Джерело: СУМ-20")
    imennyk_mir = _mirror(
        163619,
        "іменник",
        "іменник ІМЕННИ́К¹, а́, ч. Спеціальний знак. ІМЕННИ́К², а́, ч. Сукупність особових імен. Джерело: СУМ-20",
    )
    imennyk_vts = _vts(
        13030,
        "іменник іме́нник I -а, ч. Відмінювана частина мови. II -а, ч. Спеціальний знак. Джерело: ВТС",
    )
    pover_redir = _mirror(87414, "повернутися", "повернутися ПОВЕРНУ́ТИСЯ див. поверта́тися¹. Джерело: СУМ-20")
    pover_target = _mirror(
        87420,
        "повертатися",
        "повертатися ПОВЕРТА́ТИСЯ¹, а́юся, недок. 1. Обертаючись, змінювати положення. "
        "ПОВЕРТА́ТИСЯ², а́юся, недок. 1. Знову приходити. Джерело: СУМ-20",
    )
    readers = _DictReaders(
        official={"прокидатися": [prok_50, prok_51], "атлас": [atlas_1918, atlas_1919], "апостроф": [apostrof]},
        mirror={
            "прокинутися": [prok_redir],
            "також": [takozh],
            "вишиванка": [vyshyvanka],
            "ноутбук": [noutbuk],
            "іменник": [imennyk_mir],
            "повернутися": [pover_redir],
            "повертатися": [pover_target],
        },
        vts={"іменник": [imennyk_vts]},
    )

    # прокинутися passes target stress ['прокида́тися'] and binds sum20_articles:51 (not 50).
    prok_perf = compiler.dictionary_block(readers, "прокинутися", "verb", ["проки́нутися"], aspect="perf")
    assert prok_perf["state"] == "bound" and prok_perf["source"] == "sum20_articles" and prok_perf["id"] == 51
    # прокидатися (imperf) stays on 51.
    prok_imp = compiler.dictionary_block(readers, "прокидатися", "verb", ["прокида́тися"], aspect="imperf")
    assert prok_imp["state"] == "bound" and prok_imp["id"] == 51
    # атлас with both 1918 and 1919 and no disambiguating stress is held as dictionary_homonym_unbound.
    atlas_blk = compiler.dictionary_block(readers, "атлас", "noun", [])
    assert atlas_blk["state"] == "unresolved:dictionary_homonym_unbound"
    # Dual-stress headwords (mirror and official) match single-stress ULIF readings and reject mismatches.
    assert compiler.dictionary_block(readers, "також", "adv", ["тако́ж"])["state"] == "bound"
    assert compiler.dictionary_block(readers, "вишиванка", "noun", ["вишива́нка"])["state"] == "bound"
    assert compiler.dictionary_block(readers, "апостроф", "noun", ["апостро́ф"])["state"] == "bound"
    assert (
        compiler.dictionary_block(readers, "апостроф", "noun", ["а́построф"])["state"]
        == "unresolved:dictionary_head_stress_mismatch"
    )
    # Stress disagreement is reported honestly (not as POS mismatch), and іменник checks VTS.
    assert compiler.dictionary_block(readers, "ноутбук", "noun", ["ноутбу́к"])["state"] == (
        "unresolved:dictionary_head_stress_mismatch"
    )
    assert compiler.dictionary_block(readers, "іменник", "noun", ["іме́нник"])["state"] == (
        "unresolved:dictionary_homonym_unbound"
    )
    # Homonym-numbered verb redirect binds the named homonym.
    pover_blk = compiler.dictionary_block(readers, "повернутися", "verb", ["поверну́тися"], aspect="perf")
    assert pover_blk["state"] == "bound" and pover_blk["partition"] == "ПОВЕРТА́ТИСЯ¹"


def test_pronominal_adverb_recovers_first_meaning_while_case_form_pointer_stays_excluded():
    """Defect class: pronominal quantifier («скільки») loses s1 because s1 is labeled «займ.» while s3 is «у знач. присл.»."""
    skilky = _mirror(
        128438,
        "скільки",
        "скільки СКІ́ЛЬКИ. 1. ко́х, займ. пит. Уживається при запитанні про кількість кого-, чого-небудь. "
        "2. ко́х, займ. означ. Уживається на позначення великої кількості. "
        "3. у знач. присл. Наскільки, як, у якій мірі. // Дуже багато. "
        "4. ко́х, числ. неознач.-кільк., розм. Те саме, що кі́лька². "
        "5. займ., присл. Уживається в значенні сполучного слова. Джерело: СУМ-20",
    )
    chomu = _mirror(
        157376,
        "чому",
        "чому ЧОМУ́. 1. займ., дав. відм. від що 1. "
        "2. у знач. присл. Уживається на початку речення, в якому міститься запитання про причину. Джерело: СУМ-20",
    )
    readers = _DictReaders(mirror={"скільки": [skilky], "чому": [chomu]})

    sk_blk = compiler.dictionary_block(readers, "скільки", "adv", ["скі́льки"], allow_pron=True)
    assert sk_blk["state"] == "bound"
    assert [s["sense_id"] for s in sk_blk["senses"]] == ["s1", "s2", "s3", "s3.1", "s5"]
    assert sk_blk["senses"][0]["definition"] == "Уживається при запитанні про кількість кого-, чого-небудь."

    ch_blk = compiler.dictionary_block(readers, "чому", "adv", ["чому́"], allow_pron=True)
    assert ch_blk["state"] == "bound"
    assert [s["sense_id"] for s in ch_blk["senses"]] == ["s2"]


def test_singular_noun_redirect_to_plural_headword_article_requires_stressed_singular():
    """Defect class: plural-article redirect either rejects stressed «одн.» or accepts unstressed/missing «одн.»."""
    ukr_m = _mirror(145033, "українець", "українець УКРАЇ́НЕЦЬ див. украї́нці. Джерело: СУМ-20")
    ukr_f = _mirror(145034, "українка", "українка УКРАЇ́НКА див. украї́нці. Джерело: СУМ-20")
    ukr_pl = _mirror(
        145068,
        "українці",
        "українці УКРАЇ́НЦІ (ВКРАЇ́НЦІ), ів, мн. (одн. украї́нець, нця, ч.; украї́нка, и, ж.). "
        "Східнослов'янський народ, що нині становить основне населення України. Джерело: СУМ-20",
    )
    chobit = _mirror(157270, "чобіт", "чобіт ЧО́БІТ див. чо́боти. Джерело: СУМ-20")
    choboty_unstressed = _vts(100, "чоботи чо́боти -біт, мн. (одн. чобіт, -бота, ч.). Взуття. Джерело: ВТС")
    vchytel = _mirror(22543, "вчитель", "вчитель ВЧИ́ТЕЛЬ див. учи́тель. Джерело: СУМ-20")
    uchytel = _mirror(148300, "учитель", "учитель УЧИ́ТЕЛЬ, я, ч. Особа, яка навчає. Джерело: СУМ-20")
    readers = _DictReaders(
        mirror={
            "українець": [ukr_m],
            "українка": [ukr_f],
            "українці": [ukr_pl],
            "чобіт": [chobit],
            "вчитель": [vchytel],
            "учитель": [uchytel],
        },
        vts={"чоботи": [choboty_unstressed]},
    )

    # Stressed singular in plural header binds with a plural-article source note.
    m_blk = compiler.dictionary_block(readers, "українець", "noun", ["украї́нець"])
    f_blk = compiler.dictionary_block(readers, "українка", "noun", ["украї́нка"])
    assert m_blk["state"] == "bound" and isinstance(m_blk.get("source_note"), str) and m_blk["source_note"]
    assert m_blk["header"]["source_note"] == m_blk["source_note"]
    assert f_blk["state"] == "bound" and f_blk.get("source_note") == m_blk["source_note"]
    # Conflicting stress or unstressed singular in plural header stays held.
    assert (
        compiler.dictionary_block(readers, "українець", "noun", ["україне́ць"])["state"]
        == "unresolved:redirect_plural_headword_definition"
    )
    ch_blk = compiler.dictionary_block(readers, "чобіт", "noun", ["чо́біт"])
    assert ch_blk["state"] == "unresolved:redirect_plural_headword_definition" and ch_blk["senses"] == []
    # Singular-to-singular redirect still binds cleanly without plural note.
    t_blk = compiler.dictionary_block(readers, "вчитель", "noun", ["вчи́тель"])
    assert t_blk["state"] == "bound" and "source_note" not in t_blk
    assert t_blk["senses"][0]["definition"] == "Особа, яка навчає."


def test_partition_redirects_and_substantivized_adjectives_resolve_or_hold_honestly():
    """Defect class: partition-level redirects («у», «це», «лиш», «щоби», «й») or «у знач. ім.» nouns falsely POS-mismatched."""
    u_mir = _mirror(
        143528,
        "у",
        "у У¹, невідм., с. Літера. У² (В), рідко УВ, УВІ́ див. в². У³, виг. Виражає почуття. Джерело: СУМ-20",
    )
    v_mir = _mirror(
        10936,
        "в",
        "в В¹, невідм., с. Літера. В² (У), прийм. 1. Уживається на позначення місця. Джерело: СУМ-20",
    )
    tse_mir = _mirror(154340, "це", "це ЦЕ¹, част. 1. Уживається для підкреслення. ЦЕ² див. цей. Джерело: СУМ-20")
    tsei_vts = _vts(12476, "цей займ. вказ. 1》 Указує на особу, предмет. Джерело: ВТС")
    lysh_mir = _mirror(49760, "лиш", "лиш ЛИШ¹ див. лише́1. ЛИШ² див. лише́2. Джерело: СУМ-20")
    lyshe_mir = _mirror(
        49767,
        "лише",
        "лише ЛИШЕ́¹, част. Уживається для виділення. ЛИШЕ́², спол. Щойно. Джерело: СУМ-20",
    )
    y_vts = _vts(4744, "й I невідм., с. Літера. II див. і II. III див. і III. Джерело: ВТС")
    i_mir = _mirror(163231, "і", "і І² (Й), спол. 1. Поєднує однорідні члени речення. Джерело: СУМ-20")
    zh_vts = _vts(181455, "ж I невідм., с. Літера. II див. же II. Джерело: ВТС")
    zhe_vts = _vts(3096, "же I част. Підсилювальна. II спол. Протиставний. Джерело: ВТС")
    holosnyi = _mirror(
        29991,
        "голосний",
        "голосний ГОЛОСНИ́Й, а́, е́. 1. Який сильно звучить. "
        "// у знач. ім. голосни́й, но́го, ч. Звук, при вимові якого повітря вільно проходить. Джерело: СУМ-20",
    )
    narechenyi = _mirror(
        61760,
        "наречений",
        "наречений НАРЕ́ЧЕ́НИЙ, а, е, заст. Дієпр. пас. до наректи́. "
        "НАРЕЧЕ́НИЙ, а, е. 1. Те саме, що на́званий. "
        "2. у знач. ім. нарече́ний, ного, ч.; нарече́на, ної, ж. Чоловік (жінка) стосовно до того, з ким має одружитися. Джерело: СУМ-20",
    )
    harna = _vts(1322, "гарна га́рна -и, ж. Парнокопитий ссавець. Джерело: ВТС")
    readers = _DictReaders(
        mirror={
            "у": [u_mir],
            "в": [v_mir],
            "це": [tse_mir],
            "лиш": [lysh_mir],
            "лише": [lyshe_mir],
            "і": [i_mir],
            "голосний": [holosnyi],
            "наречений": [narechenyi],
        },
        vts={"цей": [tsei_vts], "й": [y_vts], "ж": [zh_vts], "же": [zhe_vts], "гарна": [harna]},
    )

    u_blk = compiler.dictionary_block(readers, "у", "prep", [])
    assert u_blk["state"] == "bound" and u_blk["partition"] == "В²"
    tse_blk = compiler.dictionary_block(readers, "це", "pron", [])
    assert tse_blk["state"] == "bound" and tse_blk["id"] == 12476
    # The printed headword and its homonyms are counted among the target's articles, not the redirecting word's.
    assert [(c["head"], c["homonym"]) for c in tse_blk["printed"]["candidates"]] == [("цей", None)]
    lysh_blk = compiler.dictionary_block(readers, "лиш", "part", [])
    assert lysh_blk["state"] == "bound" and lysh_blk["partition"] == "ЛИШЕ́¹"
    assert [(c["head"], c["homonym"]) for c in lysh_blk["printed"]["candidates"]] == [("лише́", 1), ("лише́", 2)]
    y_blk = compiler.dictionary_block(readers, "й", "conj", [])
    assert y_blk["state"] == "bound" and y_blk["id"] == 163231
    # VTS typo «ж II див. же II» points to a conj, so «ж» (part) stays held as POS mismatch.
    assert compiler.dictionary_block(readers, "ж", "part", [])["state"] == "unresolved:dictionary_pos_mismatch"
    # Substantivized adjectives extract only the «у знач. ім.» sense(s).
    h_blk = compiler.dictionary_block(readers, "голосний", "noun", [])
    assert h_blk["state"] == "bound" and h_blk.get("substantivized_noun") is True
    assert [s["definition"] for s in h_blk["senses"]] == ["Звук, при вимові якого повітря вільно проходить."]
    n_blk = compiler.dictionary_block(readers, "наречений", "noun", ["нарече́ний"])
    assert n_blk["state"] == "bound"
    assert [s["definition"] for s in n_blk["senses"]] == ["Чоловік (жінка) стосовно до того, з ким має одружитися."]
    # Genuine POS mismatch (inflected adj «гарна» vs noun «га́рна») remains held.
    assert compiler.dictionary_block(readers, "гарна", "adj", [])["state"] == "unresolved:dictionary_pos_mismatch"


def test_participle_adjectives_and_bound_monosyllable_variant_omission():
    """Defect class: VESUM `:adjp:` adjectives miss ULIF «дієприкметник», or bound monosyllables fail to omit unlisted variants."""
    readers = _DictReaders(
        ulif_entries={
            "наголошений": [
                {"id": 124309, "headword": "наголо́шений", "label": "дієприкметник", "status": "ok", "sha256": "a"}
            ],
            "смажений": [
                {"id": 219704, "headword": "сма́жений", "label": "дієприкметник", "status": "ok", "sha256": "b"},
                {"id": 219705, "headword": "сма́жений", "label": "прикметник", "status": "ok", "sha256": "c"},
            ],
        },
        ulif_forms={
            13600: [
                {"id": 95051, "form": "дні", "stressed": "дні", "tags": ["v_mis", "s"], "variant": 1},
                {"id": 95052, "form": "дню", "stressed": "дню", "tags": ["v_mis", "s"], "variant": 2},
            ]
        },
    )
    # `:adjp:` adjective with only ULIF «дієприкметник» binds cleanly.
    b_nah = compiler.ulif_binding(readers, "наголошений", "adj", None, None, "adj:m:v_naz:adjp:pasv:perf")
    assert b_nah["state"] == "bound" and b_nah["ulif_entry_id"] == 124309
    # Non-participle adjective does not bind «дієприкметник».
    b_non = compiler.ulif_binding(readers, "наголошений", "adj", None, None, "adj:m:v_naz")
    assert b_non["state"] == "unresolved:pos_label_conflict"
    # Adjective with both «прикметник» and «дієприкметник» stays uniquely bound to «прикметник».
    b_smazh = compiler.ulif_binding(readers, "смажений", "adj", None, None, "adj:m:v_naz:adjp:pasv:perf")
    assert b_smazh["state"] == "bound" and b_smazh["ulif_entry_id"] == 219705

    # Bound non-homonym noun with monosyllabic ULIF locative («дні», «дню») omits unlisted VESUM «дневі».
    ctx = paradigm.StressContext(readers, "день", {"state": "bound", "ulif_entry_id": 13600})
    cell = paradigm.make_cell(
        "s:v_mis",
        "місцевий",
        "required",
        [
            {
                "plain": "дневі",
                "origin": "vesum",
                "vesum_form_id": 1,
                "tags": "noun:inanim:m:v_mis",
                "condition": None,
                "stress": {"state": "unresolved:trie_only", "readings": []},
            },
            {
                "plain": "дні",
                "origin": "vesum",
                "vesum_form_id": 2,
                "tags": "noun:inanim:m:v_mis",
                "condition": None,
                "stress": {"state": "none", "readings": []},
            },
        ],
    )
    par = {"profile": "nominal", "table": {"columns": [{"key": "s", "label": "однина"}], "cells": {"s": [cell]}}}
    omitted = compiler.omit_unverified_variants(par, True, ctx)
    assert [f["plain"] for f in cell["forms"]] == ["дні"]
    assert cell["stress_state"] == "none"
    assert [o["plain"] for o in omitted] == ["дневі"]


class _FullReaders(_DictReaders):
    """Minimal synthetic readers supporting compile_card without touching live stores."""

    def __init__(self, *, entry_forms_map: dict[int, list[dict]], **kwargs) -> None:
        super().__init__(**kwargs)
        self._entry_forms = entry_forms_map

    def entry_forms(self, entry_id: int) -> list[dict]:
        return self._entry_forms.get(entry_id, [])

    def lemma_entries(self, lemma: str, pos: str) -> list[int]:
        return sorted(
            eid
            for eid, rows in self._entry_forms.items()
            if any(r["lemma"] == lemma and r["form"] == lemma and r["pos"] == pos for r in rows)
        )

    def anna_pairs(self) -> dict:
        return {}


def test_noninfl_predic_and_invariable_words_compile_without_keyerror():
    """Defect class: VESUM `noninfl` / `noninfl:predic` («можна», «треба», «мінус», «плюс») throws KeyError: 'noninfl'."""
    readers = _FullReaders(
        entry_forms_map={
            1: [
                {"id": 1, "entry_id": 1, "form": "можна", "lemma": "можна", "pos": "noninfl", "tags": "noninfl:predic"}
            ],
            2: [
                {"id": 2, "entry_id": 2, "form": "треба", "lemma": "треба", "pos": "noninfl", "tags": "noninfl:predic"}
            ],
            3: [{"id": 3, "entry_id": 3, "form": "мінус", "lemma": "мінус", "pos": "noninfl", "tags": "noninfl"}],
            4: [{"id": 4, "entry_id": 4, "form": "плюс", "lemma": "плюс", "pos": "noninfl", "tags": "noninfl"}],
        },
        ulif_entries={
            "можна": [
                {
                    "id": 120790,
                    "headword": "мо́жна",
                    "label": "присудкове слово",
                    "status": "ok",
                    "sha256": "a",
                    "gloss": "",
                }
            ],
            "треба": [
                {
                    "id": 237350,
                    "headword": "тре́ба",
                    "label": "присудкове слово",
                    "status": "ok",
                    "sha256": "b",
                    "gloss": "",
                },
                {
                    "id": 237351,
                    "headword": "тре́ба",
                    "label": "іменник жіночого роду",
                    "status": "ok",
                    "sha256": "c",
                    "gloss": "",
                },
            ],
            "мінус": [
                {
                    "id": 119917,
                    "headword": "мі́нус",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "d",
                    "gloss": "",
                }
            ],
            "плюс": [
                {
                    "id": 168293,
                    "headword": "плюс",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "e",
                    "gloss": "",
                }
            ],
        },
        ulif_forms={
            120790: [{"id": 1, "form": "можна", "stressed": "мо́жна", "tags": [], "variant": 1}],
            237350: [{"id": 2, "form": "треба", "stressed": "тре́ба", "tags": [], "variant": 1}],
        },
        mirror={
            "можна": [_mirror(54900, "можна", "можна МО́ЖНА, пред. 1. Є умови, можливості. Джерело: СУМ-20")],
            "треба": [
                _mirror(
                    141328,
                    "треба",
                    "треба ТРЕ́БА¹, пред. Потрібно, необхідно. ТРЕ́БА², и, ж. Релігійний обряд. Джерело: СУМ-20",
                )
            ],
            "мінус": [
                _mirror(
                    56984,
                    "мінус",
                    "мінус МІ́НУС, ч. 1. род. а. Математичний знак. 2. невідм. Уживається між двома числами. Джерело: СУМ-20",
                )
            ],
            "плюс": [
                _mirror(
                    86775,
                    "плюс",
                    "плюс ПЛЮС¹, ч. 1. род. а. Знак додавання. 2. невідм. Між двома числами. ПЛЮС², а, ч. Тканина. Джерело: СУМ-20",
                )
            ],
        },
    )
    cards = {}
    for word, eid in (("можна", 1), ("треба", 2), ("мінус", 3), ("плюс", 4)):
        sel = {"word_id": f"W-{eid}", "card_id": f"wc_noninfl0000{eid}", "text": word, "entry": {"entry_id": eid}}
        card = compiler.compile_card(sel, readers, _Aux(), {})
        assert card["publication"]["status"] == "ready", (word, card["publication"])
        assert card["grammar"]["pos"] == "noninfl"
        assert isinstance(card["grammar"]["pos_label"], str) and card["grammar"]["pos_label"]
        assert card["paradigm"]["profile"] == "invariable"
        cards[word] = card
    assert cards["можна"]["grammar"]["pos_label"] == cards["треба"]["grammar"]["pos_label"]
    assert cards["мінус"]["grammar"]["pos_label"] == cards["плюс"]["grammar"]["pos_label"]
    assert cards["можна"]["grammar"]["pos_label"] != cards["мінус"]["grammar"]["pos_label"]


def test_identical_ulif_homonyms_bind_together_while_differing_ones_wait():
    """Defect class: identical same-POS ULIF homonyms («повертатися») stay unseparated, or differing ones («атлас», «транспорт») merge."""
    same_forms = [
        {"id": 1, "form": "повертатися", "stressed": "поверта́тися", "tags": ["inf"], "variant": 1},
        {"id": 2, "form": "повертаюся", "stressed": "поверта́юся", "tags": ["pres", "s", "1"], "variant": 1},
    ]
    readers = _DictReaders(
        ulif_entries={
            "повертатися": [
                {
                    "id": 169297,
                    "headword": "поверта́тися",
                    "label": "дієслово недоконаного виду",
                    "status": "ok",
                    "sha256": "a",
                },
                {
                    "id": 169298,
                    "headword": "поверта́тися",
                    "label": "дієслово недоконаного виду",
                    "status": "ok",
                    "sha256": "b",
                },
            ],
            "атлас": [
                {"id": 19817, "headword": "а́тлас", "label": "іменник чоловічого роду", "status": "ok", "sha256": "c"},
                {"id": 19818, "headword": "атла́с", "label": "іменник чоловічого роду", "status": "ok", "sha256": "d"},
            ],
            "транспорт": [
                {
                    "id": 237109,
                    "headword": "тра́нспорт",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "e",
                },
                {
                    "id": 237110,
                    "headword": "тра́нспорт",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "f",
                },
            ],
        },
        ulif_forms={
            169297: same_forms,
            169298: [{**r, "id": r["id"] + 100} for r in same_forms],
            19817: [{"id": 10, "form": "атласу", "stressed": "а́тласу", "tags": ["v_rod", "s"], "variant": 1}],
            19818: [{"id": 11, "form": "атласу", "stressed": "атла́су", "tags": ["v_rod", "s"], "variant": 1}],
            237109: [
                {"id": 20, "form": "транспорт", "stressed": "тра́нспорт", "tags": ["v_naz", "s"], "variant": 1},
                {"id": 21, "form": "транспорти", "stressed": "тра́нспорти", "tags": ["v_naz", "p"], "variant": 1},
            ],
            237110: [{"id": 22, "form": "транспорт", "stressed": "тра́нспорт", "tags": ["v_naz", "s"], "variant": 1}],
        },
    )
    bound = compiler.ulif_binding(readers, "повертатися", "verb", "imperf")
    assert bound["state"] == "bound"
    assert bound["ulif_entry_ids"] == [169297, 169298]
    assert all(str(eid) in (bound["decided_by"] or "") for eid in (169297, 169298))

    # Differing headword stress («атлас») or differing paradigm forms («транспорт») must stay unresolved.
    assert compiler.ulif_binding(readers, "атлас", "noun", None)["state"] == "unresolved:same_label_homonyms"
    assert compiler.ulif_binding(readers, "транспорт", "noun", None)["state"] == "unresolved:same_label_homonyms"


def test_empty_stub_skipped_to_vts_and_redirect_homonym_decisions_bind():
    """Defect class: empty mirror stub blocks VTS fallback («спекотно») or emits sense_unparsed («синьо-жовтий»); redirect homonym decisions fail."""
    spek_stub = _mirror(130702, "спекотно", "спекотно СПЕКО́ТНО. Джерело: СУМ-20")
    spek_vts = _vts(11011, "спекотно спеко́тно Присл. до спекотний. Джерело: ВТС")
    syno_stub = _mirror(126653, "синьо-жовтий", "синьо-жовтий СИ́НЬО-ЖО́ВТИЙ, а , е. Джерело: СУМ-20")
    amer_mir = _mirror(
        2005, "американка", "американка АМЕРИКА́НКА¹ див. америка́нці. АМЕРИКА́НКА², и, ж. Майстерня. Джерело: СУМ-20"
    )
    amer_s20 = _sum20(
        1110,
        "АМЕРИКАНЦІ",
        "АМЕРИКА́НЦІ , ів, мн. (одн. америка́нець, нця, ч.; америка́нка, и, ж.). Населення Сполучених Штатів Америки .",
    )
    readers = _FullReaders(
        entry_forms_map={
            10: [
                {
                    "id": 1,
                    "entry_id": 10,
                    "form": "американка",
                    "lemma": "американка",
                    "pos": "noun",
                    "tags": "noun:anim:f:v_naz",
                }
            ]
        },
        official={"американці": [amer_s20]},
        mirror={"спекотно": [spek_stub], "синьо-жовтий": [syno_stub], "американка": [amer_mir]},
        vts={"спекотно": [spek_vts]},
    )

    spek_blk = compiler.dictionary_block(readers, "спекотно", "adv", ["спеко́тно"])
    assert spek_blk["state"] == "bound" and spek_blk["source"] == "slovnyk_me_entries"
    assert spek_blk["senses"][0]["definition"] == "Присл. до спекотний."

    syno_blk = compiler.dictionary_block(readers, "синьо-жовтий", "adj", [])
    assert syno_blk["state"] == "unresolved:dictionary_entry_missing"

    amer_blk, conflict = compiler.decided_dictionary_block(
        readers,
        "американка",
        {
            "table": "sum20_mirror_articles",
            "id": 2005,
            "sha256": "0" * 64,
            "partition": "АМЕРИКА́НКА¹",
            "vesum_entry_id": 10,
        },
        {"state": "bound", "headword": "америка́нка"},
        teaching="noun",
        head_readings=["америка́нка"],
    )
    assert conflict is None
    assert amer_blk["state"] == "bound" and isinstance(amer_blk.get("source_note"), str) and amer_blk["source_note"]
    assert amer_blk["senses"][0]["definition"] == "Населення Сполучених Штатів Америки ."


def test_capitalized_holiday_ulif_and_feminine_substantivized_noun_binding():
    """Defect class: single capitalized holiday ULIF («великдень») rejected, proper names leaked, or feminine «у знач. ім.» («наречена») missed."""
    readers = _DictReaders(
        ulif_entries={
            "великдень": [
                {
                    "id": 32643,
                    "headword": "Вели́кдень",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "a",
                }
            ],
            "копійки": [
                {"id": 101609, "headword": "Копі́йки", "label": "множинний іменник", "status": "ok", "sha256": "b"}
            ],
            "зима": [
                {"id": 1, "headword": "Зима́", "label": "іменник жіночого роду", "status": "ok", "sha256": "c"},
                {"id": 2, "headword": "зима́", "label": "іменник жіночого роду", "status": "ok", "sha256": "d"},
            ],
        },
        mirror={
            "наречений": [
                _mirror(
                    61760,
                    "наречений",
                    "наречений НАРЕЧЕ́НИЙ, а, е. 1. Названий. "
                    "2. у знач. ім. нарече́ний, ного, ч.; нарече́на, ної, ж. Чоловік (жінка) стосовно до того, з ким має одружитися. Джерело: СУМ-20",
                )
            ]
        },
    )
    assert (
        compiler.ulif_binding(readers, "великдень", "noun", None, None, "noun:inanim:m:v_naz")["ulif_entry_id"] == 32643
    )
    # Capitalized village pluralia tantum must NOT bind a singular feminine noun or plural-only noun.
    assert (
        compiler.ulif_binding(readers, "копійки", "noun", None, None, "noun:inanim:f:v_naz")["state"]
        == "unresolved:ulif_entry_missing"
    )
    assert (
        compiler.ulif_binding(readers, "копійки", "noun", None, None, "noun:inanim:p:v_naz:ns")["state"]
        == "unresolved:ulif_entry_missing"
    )
    # Lowercase entry always wins over capitalized proper name homonym.
    assert compiler.ulif_binding(readers, "зима", "noun", None, None, "noun:inanim:f:v_naz")["ulif_entry_id"] == 2

    # Feminine substantivized noun («наречена») resolves inside «наречений»'s «у знач. ім.» sense.
    nar_blk = compiler.dictionary_block(readers, "наречена", "noun", ["нарече́на"], is_feminine=True)
    assert nar_blk["state"] == "bound" and nar_blk.get("substantivized_from") == "наречений"
    assert nar_blk["senses"][0]["definition"] == "Чоловік (жінка) стосовно до того, з ким має одружитися."


def test_damaged_mirror_definitions_fall_back_trim_tail_read_list_or_wait():
    """Defect class: mirror-corrupted definitions (repeated word, bare VTS tail, adjacent infinitives, contentless list, «; Іпрот.») emitted instead of falling back, trimming, reading point 1, or waiting."""

    class _DamageReaders(_DictReaders):
        def __init__(self, *, vesum_analyses: dict[str, list[dict]] | None = None, **kwargs) -> None:
            super().__init__(**kwargs)
            self._analyses = vesum_analyses or {}

        def analyses(self, word: str) -> list[dict]:
            return self._analyses.get(word, [])

    readers = _DamageReaders(
        mirror={
            "пожежа": [
                _mirror(
                    89419,
                    "пожежа",
                    "пожежа ПОЖЕ́ЖА, і, ж. 1. Неконтрольований процесс горіння зі знищенням матеріальних цінностей цінностей. Джерело: СУМ-20",
                )
            ],
            "хобі": [
                _mirror(
                    152813,
                    "хобі",
                    "хобі ХО́БІ невідм., с. Яке-небудь захоплення, улюблене заняття на дозвіллі уподоба. Джерело: СУМ-20",
                )
            ],
            "снідати": [
                _mirror(
                    129553,
                    "снідати",
                    "снідати СНІ́ДАТИ, аю, аєш, недок. Їсти з'їдати сніданок. Джерело: СУМ-20",
                )
            ],
            "перед": [
                _mirror(
                    81714,
                    "перед",
                    "перед ПЕ́РЕД, прийм. 1. з оруд. в. Уживається при позначенні. 2. із знах. в. Уживається при позначенні. Джерело: СУМ-20",
                )
            ],
            "переді": [_mirror(82089, "переді", "переді ПЕ́РЕДІ див. пе́ред. Джерело: СУМ-20")],
            "чистий": [
                _mirror(
                    157036,
                    "чистий",
                    "чистий ЧИ́СТИЙ, а, е. 1. Випраний, свіжий, ще не ношений. // у знач. ім. чи́сте, того, с. Випраний, свіжий, ще не ношений одяг. Джерело: СУМ-20",
                )
            ],
            "бачити": [
                _mirror(
                    5703,
                    "бачити",
                    "бачити БА́ЧИТИ, чу, чиш, недок. 1. Зазнати, пережити що-небудь. Джерело: СУМ-20",
                )
            ],
            "піти": [
                _mirror(
                    112449,
                    "піти",
                    "піти ПІТИ́, піду́, пі́деш, док. 1. Почати пересуватися, рухатися. Джерело: СУМ-20",
                )
            ],
            "квітувати": [
                _mirror(
                    40911,
                    "квітувати",
                    "квітувати КВІТУВА́ТИ, у́ю, у́єш, недок. 1. Викидати квіти; цвісти. Джерело: СУМ-20",
                )
            ],
            "список": [
                _mirror(
                    90001,
                    "список",
                    "список СПИ́СОК, прийм. 1. Уживається при позначенні. – а) розташування поблизу; б) напрямку руху. Джерело: СУМ-20",
                )
            ],
            "самотній": [
                _mirror(
                    90002,
                    "самотній",
                    "самотній САМО́ТНІЙ, а, е. 1. Який має слово слово без заміни. Джерело: СУМ-20",
                )
            ],
        },
        vts={
            "пожежа": [_vts(8824, "пожежа поже́жа -і, ж. Полум'я, яке охоплює і знищує все. Джерело: ВТС")],
            "хобі": [
                _vts(12361, "хобі хо́бі невідм., с. Яке-небудь захоплення, улюблене заняття на дозвіллі. Джерело: ВТС")
            ],
            "снідати": [_vts(10916, "снідати сні́дати -аю, -аєш, недок. Їсти вранці, з'їдати сніданок. Джерело: ВТС")],
            "іти": [
                _vts(
                    13152,
                    "іти іти́ (йти), недок. 1》 Ступаючи ногами, пересуватися (про людину); Іпрот. стояти, бігти. "
                    "2》 Рухатися вперед; Iпрот. стояти. Джерело: ВТС",
                )
            ],
            "йти": [_vts(4766, "йти див. іти. Джерело: ВТС")],
            "перед": [
                _vts(
                    8355,
                    "перед II п`еред прийм. 1》 з оруд. в. Уживається для позначення: а) розташування поблизу; б) напрямку руху. Джерело: ВТС",
                )
            ],
            "чистий": [
                _vts(
                    12646,
                    "чистий чи́стий -а, -е. 1》 Випраний, свіжий, ще не ношений. || у знач. ім. чисте, -того, с. Випраний, свіжий, ще не ношений одяг. Джерело: ВТС",
                )
            ],
            "бачити": [_vts(345, "бачити ба́чити -чу, -чиш, недок. 1》 Зазнати, пережити. Джерело: ВТС")],
        },
        vesum_analyses={
            "їсти": [
                {"id": 1, "entry_id": 1, "form": "їсти", "lemma": "їсти", "pos": "verb", "tags": "verb:imperf:inf"}
            ],
            "з'їдати": [
                {
                    "id": 2,
                    "entry_id": 2,
                    "form": "з'їдати",
                    "lemma": "з'їдати",
                    "pos": "verb",
                    "tags": "verb:imperf:inf",
                }
            ],
            "почати": [
                {"id": 3, "entry_id": 3, "form": "почати", "lemma": "почати", "pos": "verb", "tags": "verb:perf:inf"}
            ],
            "пересуватися": [
                {
                    "id": 4,
                    "entry_id": 4,
                    "form": "пересуватися",
                    "lemma": "пересуватися",
                    "pos": "verb",
                    "tags": "verb:imperf:inf:rev",
                }
            ],
            "викидати": [
                {
                    "id": 5,
                    "entry_id": 5,
                    "form": "викидати",
                    "lemma": "викидати",
                    "pos": "verb",
                    "tags": "verb:imperf:inf",
                }
            ],
            "квіти": [
                {
                    "id": 6,
                    "entry_id": 6,
                    "form": "квіти",
                    "lemma": "квіти",
                    "pos": "noun",
                    "tags": "noun:inanim:p:v_naz",
                }
            ],
        },
    )

    # 1. Repeated word, VTS-prefix + bare word, adjacent infinitives, and contentless mirror fall back to clean ВТС.
    for lemma, pos, expected_id in (
        ("пожежа", "noun", 8824),
        ("хобі", "noun", 12361),
        ("снідати", "verb", 10916),
        ("перед", "prep", 8355),
        ("переді", "prep", 8355),
    ):
        blk = compiler.dictionary_block(readers, lemma, pos, [])
        assert blk["state"] == "bound" and blk["source"] == "slovnyk_me_entries" and blk["id"] == expected_id, lemma

    # 2. «; Іпрот.» and Latin «; Iпрот.» tails are cut with exact source offsets on both direct and redirect lookups.
    for lemma in ("іти", "йти"):
        blk = compiler.dictionary_block(readers, lemma, "verb", [])
        assert blk["state"] == "bound" and blk["id"] == 13152
        assert [s["definition"] for s in blk["senses"]] == [
            "Ступаючи ногами, пересуватися (про людину)",
            "Рухатися вперед",
        ]
        src_text = readers.vts("іти")[0]["article_text"]
        for sense in blk["senses"]:
            a, b = [int(n) for n in sense["definition_locator"].split("[")[1].rstrip("]").split(":")]
            assert src_text[a:b] == sense["definition"]

    # 3. Contentless opening followed by a list reads to the end of the first point with exact offsets.
    list_blk = compiler.dictionary_block(readers, "список", "prep", [])
    assert list_blk["state"] == "bound" and list_blk["source"] == "sum20_mirror_articles"
    s1 = list_blk["senses"][0]
    assert s1["definition"] == "Уживається при позначенні. – а) розташування поблизу"
    a, b = [int(n) for n in s1["definition_locator"].split("[")[1].rstrip("]").split(":")]
    assert readers.sum20_mirror("список")[0]["article_text"][a:b] == s1["definition"]

    # 4. Damaged article with no clean fallback dictionary waits with its own typed reason.
    assert (
        compiler.dictionary_block(readers, "самотній", "adj", [])["state"] == "unresolved:dictionary_definition_damaged"
    )

    # 5. Negative controls: exact VTS match, hyphenated pronoun, phase verb + inf, and verb + plural noun stay on mirror.
    for lemma, pos in (("чистий", "adj"), ("бачити", "verb"), ("піти", "verb"), ("квітувати", "verb")):
        blk = compiler.dictionary_block(readers, lemma, pos, [])
        assert blk["state"] == "bound" and blk["source"] == "sum20_mirror_articles", lemma


def test_decided_ulif_binding_empty_gloss_requires_exact_stressed_headword():
    """Defect class: empty-gloss ULIF pick accepted without exact stressed headword or with mismatched headword."""
    readers = _DictReaders(
        ulif_entries={
            "мова": [
                {
                    "id": 10,
                    "headword": "мо́ва",
                    "label": "іменник жіночого роду",
                    "status": "ok",
                    "sha256": "aaa",
                    "gloss": "",
                }
            ]
        }
    )
    bound = compiler.decided_ulif_binding(
        readers, "мова", "noun", [{"ulif_entry_id": 10, "sense_gloss": "", "headword": "мо́ва"}], "review"
    )
    assert bound["state"] == "bound" and bound["ulif_entry_id"] == 10
    assert "мо́ва" in bound["decided_by"]
    for bad_pick in (
        {"ulif_entry_id": 10, "sense_gloss": ""},
        {"ulif_entry_id": 10, "sense_gloss": "", "headword": "мова́"},
    ):
        try:
            compiler.decided_ulif_binding(readers, "мова", "noun", [bad_pick], "review")
        except compiler.Refusal as exc:
            assert "homonym_decision_gloss_mismatch" in str(exc)
        else:
            raise AssertionError(f"expected refusal for {bad_pick}")

    # gloss_homonym accepts empty store gloss only with exact stressed headword, and rejects empty
    # pick gloss when the store prints a non-empty gloss.
    gloss_entries = [
        {
            "id": 244000,
            "headword": "хоті́ти",
            "label": "дієслово недоконаного виду",
            "status": "ok",
            "sha256": "a" * 64,
            "gloss": "",
        },
        {
            "id": 999999,
            "headword": "коса́",
            "label": "іменник жіночого роду",
            "status": "ok",
            "sha256": "b" * 64,
            "gloss": "(волосся)",
        },
    ]
    chosen, ev = compiler.gloss_homonym(
        gloss_entries,
        {
            "ulif_entry_id": 244000,
            "sense_gloss": "",
            "headword": "хоті́ти",
            "decided_by": "gemini-4-neon-high t1, gpt-6.2-sol t2",
        },
    )
    assert chosen is not None and chosen["id"] == 244000
    assert ev is not None and "хоті́ти" in ev
    for bad_gloss_pick in (
        {"ulif_entry_id": 244000, "sense_gloss": "", "decided_by": "g t1, s t2"},
        {"ulif_entry_id": 244000, "sense_gloss": "", "headword": "хо́тіти", "decided_by": "g t1, s t2"},
        {"ulif_entry_id": 999999, "sense_gloss": "", "headword": "коса́", "decided_by": "g t1, s t2"},
    ):
        try:
            compiler.gloss_homonym(gloss_entries, bad_gloss_pick)
        except compiler.Refusal as exc:
            assert f"homonym_decision_gloss_mismatch:{bad_gloss_pick['ulif_entry_id']}" in str(exc)
        else:
            raise AssertionError(f"expected refusal for {bad_gloss_pick}")


def test_qualifier_only_empty_sense_omitted_with_locator_and_held_only_when_none_left():
    """Defect class: qualifier-only numbered point without definition («до» s12, «думати» s3, «ласка» s2) holds a card that still has defined senses, or fails to hold when none remain."""
    do_vts = _vts(
        2199,
        "до I прийм., з род. в. 1》 Уживається на означення місця. "
        "2》 у сполуч. з прийм. від (див. від 13)). "
        "3》 Уживається на означення мети. Джерело: ВТС",
    )
    dumaty_vts = _vts(
        2652,
        "думати ду́мати -аю, -аєш, недок. 1》 Розмірковувати. "
        "2》 зі спол. що. || на кого, розм. Вважати винним. Джерело: ВТС",
    )
    laska_mir = _mirror(
        48615,
        "ласка",
        "ласка ЛА́СКА, и, ж. 1. Доброзичливе ставлення. 2. у знач. присл. ла́скою. 3. Милування. Джерело: СУМ-20",
    )
    empty_only = _vts(2200, "при прийм., з місц. в. 1》 у сполуч. з прийм. від (див. від 13)). Джерело: ВТС")
    readers = _FullReaders(
        entry_forms_map={
            1: [{"id": 1, "entry_id": 1, "form": "до", "lemma": "до", "pos": "prep", "tags": "prep:rv_rod"}],
            2: _verb_rows(
                "думати",
                {
                    "pres:s:1": "думаю",
                    "pres:s:2": "думаєш",
                    "pres:s:3": "думає",
                    "pres:p:1": "думаємо",
                    "pres:p:2": "думаєте",
                    "pres:p:3": "думають",
                    "past:m": "думав",
                    "past:f": "думала",
                    "past:n": "думало",
                    "past:p": "думали",
                    "impr:s:2": "думай",
                    "impr:p:1": "думаймо",
                    "impr:p:2": "думайте",
                },
            ),
            3: [
                {
                    "id": 30,
                    "entry_id": 3,
                    "form": "ласка",
                    "lemma": "ласка",
                    "pos": "noun",
                    "tags": "noun:inanim:f:v_naz:nv",
                }
            ],
            4: [{"id": 40, "entry_id": 4, "form": "при", "lemma": "при", "pos": "prep", "tags": "prep:rv_mis"}],
        },
        ulif_entries={
            "до": [{"id": 10, "headword": "до", "label": "прийменник", "status": "ok", "sha256": "a", "gloss": ""}],
            "думати": [
                {
                    "id": 20,
                    "headword": "ду́мати",
                    "label": "дієслово недоконаного виду",
                    "status": "ok",
                    "sha256": "b",
                    "gloss": "",
                }
            ],
            "ласка": [
                {
                    "id": 30,
                    "headword": "ла́ска",
                    "label": "іменник жіночого роду",
                    "status": "ok",
                    "sha256": "c",
                    "gloss": "",
                }
            ],
            "при": [{"id": 40, "headword": "при", "label": "прийменник", "status": "ok", "sha256": "d", "gloss": ""}],
        },
        ulif_forms={
            20: [
                {
                    "id": idx,
                    "form": r["form"],
                    "stressed": r["form"].replace("у", "у́", 1),
                    "tags": r["tags"].split(":")[2:],
                    "variant": 1,
                }
                for idx, r in enumerate(
                    _verb_rows(
                        "думати",
                        {
                            "pres:s:1": "думаю",
                            "pres:s:2": "думаєш",
                            "pres:s:3": "думає",
                            "pres:p:1": "думаємо",
                            "pres:p:2": "думаєте",
                            "pres:p:3": "думають",
                            "past:m": "думав",
                            "past:f": "думала",
                            "past:n": "думало",
                            "past:p": "думали",
                            "impr:s:2": "думай",
                            "impr:p:1": "думаймо",
                            "impr:p:2": "думайте",
                        },
                    ),
                    start=1,
                )
            ],
            30: [{"id": 1, "form": "ласка", "stressed": "ла́ска", "tags": ["v_naz", "s"], "variant": 1}],
        },
        vts={"до": [do_vts], "думати": [dumaty_vts], "при": [empty_only]},
        mirror={"ласка": [laska_mir]},
    )

    for word, eid, src, expected_senses, omitted_id in (
        ("до", 1, do_vts, ["s1", "s3"], "s2"),
        ("думати", 2, dumaty_vts, ["s1", "s2.1"], "s2"),
        ("ласка", 3, laska_mir, ["s1", "s3"], "s2"),
    ):
        card = compiler.compile_card(
            {"word_id": f"W-{eid}", "card_id": f"wc_qual0000000{eid}", "text": word, "entry": {"entry_id": eid}},
            readers,
            _Aux(),
            {},
        )
        assert card["publication"]["status"] == "ready", (word, card["publication"])
        assert [s["sense_id"] for s in card["senses"]] == expected_senses
        assert all(s["definition"] for s in card["senses"])
        omitted = card.get("omitted_senses") or []
        assert len(omitted) == 1 and omitted[0]["sense_id"] == omitted_id
        a, b = [int(n) for n in omitted[0]["locator"].split("[")[1].rstrip("]").split(":")]
        assert src["article_text"][a:b] == omitted[0]["qualifier"]

    # When no sense with a definition remains, the card is held with dictionary_sense_unparsed.
    held_card = compiler.compile_card(
        {"word_id": "W-4", "card_id": "wc_qual00000004", "text": "при", "entry": {"entry_id": 4}},
        readers,
        _Aux(),
        {},
    )
    assert held_card["senses"] == []
    assert held_card["publication"]["status"] == "held"
    assert "held:dictionary_sense_unparsed" in held_card["publication"]["holds"]
    assert len(held_card["omitted_senses"]) == 1 and held_card["omitted_senses"][0]["sense_id"] == "s1"


def test_other_verb_imperative_sense_omitted_while_own_and_unknown_stay():
    """Defect class: shared verb article leaks another verb's «наказ. сп.» sense onto the wrong card, or drops unknown forms."""
    shared_vts = _vts(
        1796,
        "давати дава́ти даю, даєш; недок., дати, дам, даси; док. "
        "1》 перех. Передавати від однієї особи до іншої. "
        "2》 неперех., наказ. сп. дава́й, дава́йте з інфін., недок., розм. Виражає заклик до спільної дії. "
        "3》 неперех., наказ. сп. дай з дієсл., розм. Виражає власну готовність. "
        "4》 наказ. сп. вигадка, часто. Уживається як спонукання. Джерело: ВТС",
    )

    def _rows(eid: int, lemma: str, aspect: str, stems: dict[str, str]) -> list[dict]:
        out = [
            {
                "id": eid * 100,
                "entry_id": eid,
                "form": lemma,
                "lemma": lemma,
                "pos": "verb",
                "tags": f"verb:{aspect}:inf",
            }
        ]
        for idx, (tags, form) in enumerate(stems.items(), start=1):
            out.append(
                {
                    "id": eid * 100 + idx,
                    "entry_id": eid,
                    "form": form,
                    "lemma": lemma,
                    "pos": "verb",
                    "tags": f"verb:{aspect}:{tags}",
                }
            )
        return out

    davaty_rows = _rows(
        10,
        "давати",
        "imperf",
        {
            "pres:s:1": "даю",
            "pres:s:2": "даєш",
            "pres:s:3": "дає",
            "pres:p:1": "даємо",
            "pres:p:2": "даєте",
            "pres:p:3": "дають",
            "past:m": "давав",
            "past:f": "давала",
            "past:n": "давало",
            "past:p": "давали",
            "impr:s:2": "давай",
            "impr:p:1": "даваймо",
            "impr:p:2": "давайте",
        },
    )
    daty_rows = _rows(
        20,
        "дати",
        "perf",
        {
            "futr:s:1": "дам",
            "futr:s:2": "даси",
            "futr:s:3": "дасть",
            "futr:p:1": "дамо",
            "futr:p:2": "дасте",
            "futr:p:3": "дадуть",
            "past:m": "дав",
            "past:f": "дала",
            "past:n": "дало",
            "past:p": "дали",
            "impr:s:2": "дай",
            "impr:p:1": "даймо",
            "impr:p:2": "дайте",
        },
    )

    class _VerbReaders(_FullReaders):
        def __init__(self, *, vesum_analyses: dict[str, list[dict]], **kwargs) -> None:
            super().__init__(**kwargs)
            self._analyses = vesum_analyses

        def analyses(self, word: str) -> list[dict]:
            return self._analyses.get(word, [])

    def _ulif(rows: list[dict]) -> list[dict]:
        stressed = {
            "давати": "дава́ти",
            "даю": "даю́",
            "даєш": "дає́ш",
            "дає": "дає́",
            "даємо": "даємо́",
            "даєте": "даєте́",
            "дають": "даю́ть",
            "давав": "дава́в",
            "давала": "дава́ла",
            "давало": "дава́ло",
            "давали": "дава́ли",
            "давай": "дава́й",
            "даваймо": "дава́ймо",
            "давайте": "дава́йте",
            "дати": "да́ти",
            "дам": "дам",
            "даси": "даси́",
            "дасть": "дасть",
            "дамо": "дамо́",
            "дасте": "дасте́",
            "дадуть": "даду́ть",
            "дав": "дав",
            "дала": "дала́",
            "дало": "дало́",
            "дали": "дали́",
            "дай": "дай",
            "даймо": "да́ймо",
            "дайте": "да́йте",
        }
        return [
            {
                "id": r["id"],
                "form": r["form"],
                "stressed": stressed[r["form"]],
                "tags": r["tags"].split(":")[2:],
                "variant": 1,
            }
            for r in rows
        ]

    readers = _VerbReaders(
        entry_forms_map={10: davaty_rows, 20: daty_rows},
        vesum_analyses={
            "давай": [r for r in davaty_rows if r["form"] == "давай"],
            "давайте": [r for r in davaty_rows if r["form"] == "давайте"],
            "дай": [r for r in daty_rows if r["form"] == "дай"],
            "часто": [
                {"id": 999, "entry_id": 99, "form": "часто", "lemma": "часто", "pos": "adv", "tags": "adv:compb"}
            ],
        },
        ulif_entries={
            "давати": [
                {
                    "id": 100,
                    "headword": "дава́ти",
                    "label": "дієслово недоконаного виду",
                    "status": "ok",
                    "sha256": "a",
                    "gloss": "",
                }
            ],
            "дати": [
                {
                    "id": 200,
                    "headword": "да́ти",
                    "label": "дієслово доконаного виду",
                    "status": "ok",
                    "sha256": "b",
                    "gloss": "",
                }
            ],
        },
        ulif_forms={100: _ulif(davaty_rows), 200: _ulif(daty_rows)},
        vts={"давати": [shared_vts], "дати": [_vts(1843, "дати да́ти див. давати. Джерело: ВТС")]},
    )

    for lemma, eid, expected_kept, expected_omitted, expected_status in (
        ("давати", 10, ["s1", "s2", "s4"], "s3", "ready"),
        ("дати", 20, ["s1", "s3", "s4"], "s2", "ready"),
    ):
        card = compiler.compile_card(
            {"word_id": f"W-{eid}", "card_id": f"wc_verb000000{eid}", "text": lemma, "entry": {"entry_id": eid}},
            readers,
            _Aux(),
            {},
        )
        assert card["publication"]["status"] == expected_status, (lemma, card["publication"])
        if lemma == "дати":
            assert card["senses"][0].get("aspect_scope") == "shared_pair"
            assert card["dictionary_header"]["shared_aspect_pair"]["imperf"] == "давати"
            assert card["dictionary_header"]["shared_aspect_pair"]["perf"] == "дати"
        assert [s["sense_id"] for s in card["senses"]] == expected_kept
        omitted = card.get("omitted_senses") or []
        assert len(omitted) == 1 and omitted[0]["sense_id"] == expected_omitted
        assert isinstance(omitted[0].get("reason"), str) and omitted[0]["reason"]
        a, b = [int(n) for n in omitted[0]["locator"].split("[")[1].rstrip("]").split(":")]
        assert shared_vts["article_text"][a:b] == omitted[0]["qualifier"]


def test_meaning_form_link_unreviewed_cleared_only_by_two_family_binding():
    """Defect class: `compile_card` raises `held:meaning_form_link_unreviewed` despite a verified
    two-family binding on a multi-entry VESUM lemma, or clears that hold for a same-family decision."""

    class _MultiEntryReaders:
        def entry_forms(self, entry_id):
            if entry_id == 1001:
                return [
                    {
                        "id": 1,
                        "entry_id": 1001,
                        "form": "диван",
                        "lemma": "диван",
                        "pos": "noun",
                        "tags": "noun:inanim:m:v_naz:xp1",
                    }
                ]
            if entry_id == 1002:
                return [
                    {
                        "id": 2,
                        "entry_id": 1002,
                        "form": "диван",
                        "lemma": "диван",
                        "pos": "noun",
                        "tags": "noun:inanim:m:v_naz:xp2",
                    }
                ]
            return []

        def lemma_entries(self, lemma, pos):
            return [1001, 1002] if (lemma, pos) == ("диван", "noun") else []

        def ulif_entries(self, lemma):
            return [
                {
                    "id": 500,
                    "headword": "дива́н",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "d" * 64,
                    "gloss": "",
                }
            ]

        def ulif_forms(self, entry_id):
            return [{"id": 10, "form": "диван", "stressed": "дива́н", "tags": ["s", "v_naz"], "variant": 1}]

        def sum20_official(self, lemma):
            return []

        def sum20_mirror(self, lemma):
            return []

        def vts(self, lemma):
            return []

        def stress(self, form, tags, lemma):
            return {
                "state": "marked",
                "reason": None,
                "readings": [{"reading": "дива́н", "evidence": ["ulif_forms:10"]}],
            }

    readers = _MultiEntryReaders()

    # Without binding -> held:meaning_form_link_unreviewed.
    rec_unreviewed = compiler.compile_card(
        {
            "word_id": "W-1",
            "card_id": "wc_000000000001",
            "text": "диван",
            "pos": "noun",
            "entry": {"entry_id": 1001, "source": "vesum"},
        },
        readers,
        None,
        {},
    )
    assert "held:meaning_form_link_unreviewed" in rec_unreviewed["publication"]["holds"]

    # Same-family deciders -> STILL held:meaning_form_link_unreviewed.
    rec_same = compiler.compile_card(
        {
            "word_id": "W-1",
            "card_id": "wc_000000000001",
            "text": "диван",
            "pos": "noun",
            "entry": {"entry_id": 1001, "source": "vesum", "decided_by": ["gpt-6.2-sol t1", "gpt-6.3-astra t2"]},
        },
        readers,
        None,
        {},
    )
    assert "held:meaning_form_link_unreviewed" in rec_same["publication"]["holds"]

    # Verified two-family deciders -> hold cleared.
    rec_two_fam = compiler.compile_card(
        {
            "word_id": "W-1",
            "card_id": "wc_000000000001",
            "text": "диван",
            "pos": "noun",
            "entry": {"entry_id": 1001, "source": "vesum", "decided_by": ["gemini-4-neon-high t1", "gpt-6.2-sol t2"]},
        },
        readers,
        None,
        {},
    )
    assert "held:meaning_form_link_unreviewed" not in rec_two_fam["publication"]["holds"]


def test_bound_ulif_dual_readings_not_erased_by_stress_override_and_compounds_stay_single():
    """Defect class: teacher stress override erases bound ULIF dual readings; compound stress splits into two readings."""
    from scripts.atlas.a1_v9 import paradigm, sources

    class _OverrideReaders:
        def ulif_forms(self, entry_id: int) -> list[dict]:
            if entry_id == 230984:
                return [{"id": 4060136, "form": "також", "stressed": "та́ко́ж", "tags": ["adv"], "variant": 1}]
            return []

        def stress(self, form: str, tags: str | None, lemma: str | None) -> dict:
            if form == "також":
                return {
                    "state": "marked",
                    "reason": None,
                    "readings": [{"reading": "та́кож", "evidence": ["stress_overrides"]}],
                }
            if form == "її":
                return {
                    "state": "marked",
                    "reason": None,
                    "readings": [{"reading": "її́", "evidence": ["stress_overrides"]}],
                }
            return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}

    readers = _OverrideReaders()
    bound_ctx = paradigm.StressContext(
        readers,
        "також",
        {"state": "bound", "ulif_entry_id": 230984, "headword": "та́ко́ж", "label": "прислівник"},
    )
    res_bound = bound_ctx.helper("також", "adv")
    assert res_bound["state"] == "marked"
    assert [r["reading"] for r in res_bound["readings"]] == ["та́кож", "тако́ж"]
    assert all(r["evidence"] == ["ulif_forms:4060136"] for r in res_bound["readings"])

    unbound_ctx = paradigm.StressContext(readers, "її", {"state": "unresolved:ulif_entry_missing", "candidates": []})
    res_unbound = unbound_ctx.helper("її", "pron")
    assert res_unbound["state"] == "marked"
    assert [r["reading"] for r in res_unbound["readings"]] == ["її́"]
    assert res_unbound["readings"][0]["evidence"] == ["stress_overrides"]

    assert sources.split_stress_readings("сві́тло-си́ній") == ["сві́тло-си́ній"]
    assert sources.split_stress_readings("та́ко́ж") == ["та́кож", "тако́ж"]


def test_damaged_mirror_conjunction_falls_back_to_vts_or_holds_when_vts_absent():
    """Defect class: damaged mirror conjunction binds malformed text instead of VTS fallback or typed hold, or breaks adv."""
    mirror_text = (
        "проте ПРОТЕ́. 1. спол. протиставний. Виражає протиставний зв'язок між сурядними частинами "
        "складного реченнями або однорідними членами речення; але, та, однак. "
        "2. присл., у знач. вставн. сл. Незважаючи на це, все ж, все-таки. "
        "Джерело: Словник української мови (СУМ-20) на Slovnyk.me"
    )
    vts_text = (
        "проте проте́ 1》 спол., також у сполуч. зі спол. а, та. Виражає протиставний зв'язок між "
        "сурядними реченнями або однорідними членами речення; але, та, однак. "
        "2》 присл., у знач. вставн. сл. Незважаючи на це, все ж, все-таки. "
        "Джерело: Великий тлумачний словник сучасної української мови на Slovnyk.me"
    )
    mirror_row = {
        "table": "sum20_mirror_articles",
        "id": 106735,
        "headword": "проте",
        "article_text": mirror_text,
        "sha256": "1" * 64,
    }
    vts_row = {
        "table": "slovnyk_me_entries",
        "id": 9669,
        "article_text": vts_text,
        "sha256": "2" * 64,
    }

    class _ProteReaders(_DictReaders):
        def analyses(self, form: str) -> list[dict]:
            return {
                "складного": [{"pos": "adj", "tags": "adj:n:v_rod"}],
                "реченнями": [{"pos": "noun", "tags": "noun:inanim:p:v_oru"}],
                "сурядними": [{"pos": "adj", "tags": "adj:p:v_oru"}],
            }.get(form, [])

    readers_with_vts = _ProteReaders(mirror={"проте": [mirror_row]}, vts={"проте": [vts_row]})
    conj_block = compiler.dictionary_block(readers_with_vts, "проте", "conj", ["проте́"])
    assert conj_block["state"] == "bound"
    assert conj_block["source"] == "slovnyk_me_entries"
    assert conj_block["id"] == 9669
    assert conj_block["partition"] == "s1"
    assert [s["sense_id"] for s in conj_block["senses"]] == ["s1"]

    adv_block = compiler.dictionary_block(readers_with_vts, "проте", "adv", ["проте́"])
    assert adv_block["state"] == "bound"
    assert adv_block["source"] == "sum20_mirror_articles"
    assert adv_block["id"] == 106735
    assert adv_block["partition"] == "s2"
    assert [s["sense_id"] for s in adv_block["senses"]] == ["s2"]

    readers_no_vts = _ProteReaders(mirror={"проте": [mirror_row]}, vts={})
    held_block = compiler.dictionary_block(readers_no_vts, "проте", "conj", ["проте́"])
    assert held_block["state"] == "unresolved:dictionary_definition_damaged"


def test_defect1_perfective_compiler_shared_pair_priority_and_imperf_only_exclusions():
    """Defect class (Point 1 / F1): perfective verb drops shared paired lead, fails to prioritize genuine perfective fallback over shared sense, keeps «тільки недок.» sense, or admits imperfective-only «Док. до» article."""
    kupuvaty_mirror = _mirror(
        47182,
        "купувати",
        "купувати КУПУВА́ТИ, у́ю, у́єш, недок., КУПИ́ТИ, куплю́, ку́пиш; мн. ку́плять; док., перех. "
        "1. Придбавати за гроші. 2. тільки недок. Закуповувати щодня. Джерело: СУМ-20",
    )
    kupyty_redir = _mirror(47169, "купити", "купити КУПИ́ТИ див. купува́ти. Джерело: СУМ-20")
    kupuvaty_vts = _vts(
        5964,
        "купувати купува́ти -ую, -уєш, недок., купити, куплю, купиш; мн. куплять; док., перех. "
        "1》 Придбати за гроші. Джерело: ВТС",
    )
    kupyty_vts_redir = _vts(5954, "купити купи́ти див. купувати. Джерело: ВТС")
    napysaty_mirror = _mirror(
        60956,
        "написати",
        "написати НАПИСА́ТИ, ишу́, и́шеш, кого, що. Док. до писа́ти. Джерело: СУМ-20",
    )
    posnidaty_mirror = _mirror(
        96411,
        "поснідати",
        "поснідати ПОСНІ́ДАТИ, аю, аєш, док. 1. Поїсти вранці, з'їсти сніданок. Джерело: СУМ-20",
    )

    def _perf_rows(eid: int, lemma: str, stems: dict[str, str]) -> list[dict]:
        rows = [
            {"id": eid * 100, "entry_id": eid, "form": lemma, "lemma": lemma, "pos": "verb", "tags": "verb:perf:inf"}
        ]
        for idx, (tags, form) in enumerate(stems.items(), start=1):
            rows.append(
                {
                    "id": eid * 100 + idx,
                    "entry_id": eid,
                    "form": form,
                    "lemma": lemma,
                    "pos": "verb",
                    "tags": f"verb:perf:{tags}",
                }
            )
        return rows

    kupyty_rows = _perf_rows(
        11,
        "купити",
        {
            "futr:s:1": "куплю",
            "futr:s:2": "купиш",
            "futr:s:3": "купить",
            "futr:p:1": "купимо",
            "futr:p:2": "купите",
            "futr:p:3": "куплять",
            "past:m": "купив",
            "past:f": "купила",
            "past:n": "купило",
            "past:p": "купили",
            "impr:s:2": "купи",
            "impr:p:1": "купімо",
            "impr:p:2": "купіть",
        },
    )
    posnidaty_rows = _perf_rows(
        12,
        "поснідати",
        {
            "futr:s:1": "поснідаю",
            "futr:s:2": "поснідаєш",
            "futr:s:3": "поснідає",
            "futr:p:1": "поснідаємо",
            "futr:p:2": "поснідаєте",
            "futr:p:3": "поснідають",
            "past:m": "поснідав",
            "past:f": "поснідала",
            "past:n": "поснідало",
            "past:p": "поснідали",
            "impr:s:2": "поснідай",
            "impr:p:1": "поснідаймо",
            "impr:p:2": "поснідайте",
        },
    )
    napysaty_rows = _perf_rows(
        13,
        "написати",
        {
            "futr:s:1": "напишу",
            "futr:s:2": "напишеш",
            "futr:s:3": "напише",
            "futr:p:1": "напишемо",
            "futr:p:2": "напишете",
            "futr:p:3": "напишуть",
            "past:m": "написав",
            "past:f": "написала",
            "past:n": "написало",
            "past:p": "написали",
            "impr:s:2": "напиши",
            "impr:p:1": "напишімо",
            "impr:p:2": "напишіть",
        },
    )

    def _ulif_map(rows: list[dict], stressed: dict[str, str]) -> list[dict]:
        return [
            {
                "id": r["id"],
                "form": r["form"],
                "stressed": stressed[r["form"]],
                "tags": r["tags"].split(":")[2:],
                "variant": 1,
            }
            for r in rows
        ]

    class _PerfReaders(_FullReaders):
        def analyses(self, word: str) -> list[dict]:
            return {
                "придбавати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
                "придбати": [{"pos": "verb", "tags": "verb:perf:inf"}],
                "закуповувати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
                "поїсти": [{"pos": "verb", "tags": "verb:perf:inf"}],
                "писати": [{"pos": "verb", "tags": "verb:imperf:inf"}],
            }.get(word, [])

    base_ulif_entries = {
        "купити": [
            {
                "id": 110,
                "headword": "купи́ти",
                "label": "дієслово доконаного виду",
                "status": "ok",
                "sha256": "a",
                "gloss": "",
            }
        ],
        "поснідати": [
            {
                "id": 120,
                "headword": "посні́дати",
                "label": "дієслово доконаного виду",
                "status": "ok",
                "sha256": "b",
                "gloss": "",
            }
        ],
        "написати": [
            {
                "id": 130,
                "headword": "написа́ти",
                "label": "дієслово доконаного виду",
                "status": "ok",
                "sha256": "c",
                "gloss": "",
            }
        ],
    }
    base_ulif_forms = {
        110: _ulif_map(
            kupyty_rows,
            {
                "купити": "купи́ти",
                "куплю": "куплю́",
                "купиш": "ку́пиш",
                "купить": "ку́пить",
                "купимо": "ку́пимо",
                "купите": "ку́пите",
                "куплять": "ку́плять",
                "купив": "купи́в",
                "купила": "купи́ла",
                "купило": "купи́ло",
                "купили": "купи́ли",
                "купи": "купи́",
                "купімо": "купі́мо",
                "купіть": "купі́ть",
            },
        ),
        120: _ulif_map(
            posnidaty_rows,
            {
                "поснідати": "посні́дати",
                "поснідаю": "посні́даю",
                "поснідаєш": "посні́даєш",
                "поснідає": "посні́дає",
                "поснідаємо": "посні́даємо",
                "поснідаєте": "посні́даєте",
                "поснідають": "посні́дають",
                "поснідав": "посні́дав",
                "поснідала": "посні́дала",
                "поснідало": "посні́дало",
                "поснідали": "посні́дали",
                "поснідай": "посні́дай",
                "поснідаймо": "посні́даймо",
                "поснідайте": "посні́дайте",
            },
        ),
        130: _ulif_map(
            napysaty_rows,
            {
                "написати": "написа́ти",
                "напишу": "напишу́",
                "напишеш": "напи́шеш",
                "напише": "напи́ше",
                "напишемо": "напи́шемо",
                "напишете": "напи́шете",
                "напишуть": "напи́шуть",
                "написав": "написа́в",
                "написала": "написа́ла",
                "написало": "написа́ло",
                "написали": "написа́ли",
                "напиши": "напиши́",
                "напишімо": "напиші́мо",
                "напишіть": "напиші́ть",
            },
        ),
    }

    # 1. Paired article naming both partners with only a shared sense: ready, s1 marked shared_pair, «тільки недок.» s2 omitted.
    readers_shared = _PerfReaders(
        entry_forms_map={11: kupyty_rows, 12: posnidaty_rows, 13: napysaty_rows},
        ulif_entries=base_ulif_entries,
        ulif_forms=base_ulif_forms,
        mirror={
            "купити": [kupyty_redir],
            "купувати": [kupuvaty_mirror],
            "поснідати": [posnidaty_mirror],
            "написати": [napysaty_mirror],
        },
    )
    k_shared = compiler.compile_card(
        {"word_id": "W-11", "card_id": "wc_kupyty000011", "text": "купити", "entry": {"entry_id": 11}},
        readers_shared,
        _Aux(),
        {},
    )
    assert k_shared["publication"]["status"] == "ready"
    assert k_shared["publication"]["holds"] == []
    assert [s["sense_id"] for s in k_shared["senses"]] == ["s1"]
    assert k_shared["senses"][0].get("aspect_scope") == "shared_pair"
    assert k_shared["dictionary_header"]["shared_aspect_pair"]["imperf"] == "купувати"
    assert any(
        o.get("reason") == "imperfective_only_sense" and o["sense_id"] == "s2"
        for o in k_shared.get("omitted_senses") or []
    )

    # 2. Genuine perfective definition in VTS («Придбати за гроші.») takes priority over mirror shared sense («Придбавати за гроші.»).
    readers_prio = _PerfReaders(
        entry_forms_map={11: kupyty_rows, 12: posnidaty_rows, 13: napysaty_rows},
        ulif_entries=base_ulif_entries,
        ulif_forms=base_ulif_forms,
        mirror={"купити": [kupyty_redir], "купувати": [kupuvaty_mirror]},
        vts={"купити": [kupyty_vts_redir], "купувати": [kupuvaty_vts]},
    )
    k_prio = compiler.compile_card(
        {"word_id": "W-11", "card_id": "wc_kupyty000011", "text": "купити", "entry": {"entry_id": 11}},
        readers_prio,
        _Aux(),
        {},
    )
    assert k_prio["publication"]["status"] == "ready"
    assert k_prio["identity"]["dictionary"]["source"] == "slovnyk_me_entries"
    assert k_prio["senses"][0]["definition"] == "Придбати за гроші."
    assert k_prio["senses"][0].get("aspect_scope") is None
    assert "shared_aspect_pair" not in k_prio["dictionary_header"]

    # 3. «Док. до писа́ти.» whose target is absent from all allowlisted dictionaries holds explicitly with
    # held:redirect_dictionary_entry_missing (not perfective_sense_missing), while an article with no own
    # perfective sense, no paired header, and no «Док. до X» holds with held:perfective_sense_missing.
    n_card = compiler.compile_card(
        {"word_id": "W-13", "card_id": "wc_napysa000013", "text": "написати", "entry": {"entry_id": 13}},
        readers_shared,
        _Aux(),
        {},
    )
    assert n_card["publication"]["status"] == "held"
    assert n_card["publication"]["holds"] == ["held:redirect_dictionary_entry_missing"]

    readers_no_perf = _PerfReaders(
        entry_forms_map={13: napysaty_rows},
        ulif_entries=base_ulif_entries,
        ulif_forms=base_ulif_forms,
        mirror={
            "написати": [
                _mirror(
                    60956,
                    "написати",
                    "написати НАПИСА́ТИ, ишу́, и́шеш, док. 1. Писати якийсь час. Джерело: СУМ-20",
                )
            ]
        },
    )
    n_missing = compiler.compile_card(
        {"word_id": "W-13", "card_id": "wc_napysa000013", "text": "написати", "entry": {"entry_id": 13}},
        readers_no_perf,
        _Aux(),
        {},
    )
    assert n_missing["publication"]["status"] == "held"
    assert n_missing["publication"]["holds"] == ["held:perfective_sense_missing"]

    # 4. поснідати leads with sourced perfective «Поїсти вранці...»: compiles as ready with no shared notice.
    p_card = compiler.compile_card(
        {"word_id": "W-12", "card_id": "wc_posnid000012", "text": "поснідати", "entry": {"entry_id": 12}},
        readers_shared,
        _Aux(),
        {},
    )
    assert p_card["publication"]["status"] == "ready"
    assert [s["sense_id"] for s in p_card["senses"]] == ["s1"]
    assert p_card["senses"][0].get("aspect_scope") is None


def test_dok_do_expansion_preserves_article_order_excludes_imperf_only_and_holds_bad_targets():
    """Defect class: «Док. до X» perfective senses left unexpanded or reordered out of article order, wrong dictionary picked over same-dictionary partner, imperf-only target senses admitted, or redirect/homonym targets bound instead of held."""
    podzv_forms = [
        {"id": 1, "entry_id": 101, "form": "подзвонити", "lemma": "подзвонити", "pos": "verb", "tags": "verb:perf:inf"},
        {
            "id": 2,
            "entry_id": 101,
            "form": "подзвоню",
            "lemma": "подзвонити",
            "pos": "verb",
            "tags": "verb:perf:futr:s:1",
        },
        {
            "id": 3,
            "entry_id": 101,
            "form": "подзвонив",
            "lemma": "подзвонити",
            "pos": "verb",
            "tags": "verb:perf:past:m",
        },
    ]
    napys_forms = [
        {"id": 4, "entry_id": 102, "form": "написати", "lemma": "написати", "pos": "verb", "tags": "verb:perf:inf"},
        {"id": 5, "entry_id": 102, "form": "напишу", "lemma": "написати", "pos": "verb", "tags": "verb:perf:futr:s:1"},
        {"id": 6, "entry_id": 102, "form": "написав", "lemma": "написати", "pos": "verb", "tags": "verb:perf:past:m"},
    ]
    redir_forms = [
        {"id": 7, "entry_id": 103, "form": "побігти", "lemma": "побігти", "pos": "verb", "tags": "verb:perf:inf"},
        {"id": 8, "entry_id": 103, "form": "побіжу", "lemma": "побігти", "pos": "verb", "tags": "verb:perf:futr:s:1"},
        {"id": 9, "entry_id": 103, "form": "побіг", "lemma": "побігти", "pos": "verb", "tags": "verb:perf:past:m"},
    ]
    hom_forms = [
        {"id": 10, "entry_id": 104, "form": "побити", "lemma": "побити", "pos": "verb", "tags": "verb:perf:inf"},
        {"id": 11, "entry_id": 104, "form": "поб'ю", "lemma": "побити", "pos": "verb", "tags": "verb:perf:futr:s:1"},
        {"id": 12, "entry_id": 104, "form": "побив", "lemma": "побити", "pos": "verb", "tags": "verb:perf:past:m"},
    ]
    podzv_text = (
        "подзвонити ПОДЗВОНИ́ТИ, дзвоню́, дзво́ниш, док. "
        "1. без прям. дод. Док. до дзвони́ти. "
        "2. кого. Ви́кликати дзвінком. "
        "3. Дзвонити якийсь час. Джерело: СУМ-20"
    )
    dzvon_vts = (
        "дзвонити дзвони́ти дзвоню, дзвониш, недок. "
        "1》 Викликати звуки дзвінком. "
        "2》 Викликати до телефону дзвінком телефонного апарата; говорити по телефону. "
        "3》 тільки недок. Довго тривати про звук. Джерело: ВТС"
    )
    napys_text = "написати НАПИСА́ТИ, ишу́, и́шеш, кого, що. Док. до писа́ти. Джерело: СУМ-20"
    pys_mirror = "писати ПИСА́ТИ, пишу́, пи́шеш, недок. 1. Зображувати рукою графічні знаки. Джерело: СУМ-20"
    pys_vts = "писати писа́ти пишу, пишеш, недок. 1》 Інший текст із ВТС. Джерело: ВТС"

    class _DokDoReaders(_FullReaders):
        def analyses(self, word: str) -> list[dict]:
            return {
                "дзвонити": [{"lemma": "дзвонити", "pos": "verb", "tags": "verb:imperf:inf"}],
                "викликати": [
                    {"lemma": "викликати", "pos": "verb", "tags": "verb:perf:inf"},
                    {"lemma": "викликати", "pos": "verb", "tags": "verb:imperf:inf"},
                ],
                "зображувати": [{"lemma": "зображувати", "pos": "verb", "tags": "verb:imperf:inf"}],
                "тривати": [{"lemma": "тривати", "pos": "verb", "tags": "verb:imperf:inf"}],
            }.get(word, [])

    readers = _DokDoReaders(
        entry_forms_map={101: podzv_forms, 102: napys_forms, 103: redir_forms, 104: hom_forms},
        ulif_entries={
            "подзвонити": [
                {
                    "id": 701,
                    "headword": "подзвони́ти",
                    "label": "дієслово доконаного виду",
                    "status": "ok",
                    "sha256": "a" * 64,
                }
            ],
            "написати": [
                {
                    "id": 702,
                    "headword": "написа́ти",
                    "label": "дієслово доконаного виду",
                    "status": "ok",
                    "sha256": "b" * 64,
                }
            ],
            "побігти": [
                {
                    "id": 703,
                    "headword": "побі́гти",
                    "label": "дієслово доконаного виду",
                    "status": "ok",
                    "sha256": "c" * 64,
                }
            ],
            "побити": [
                {
                    "id": 704,
                    "headword": "поби́ти",
                    "label": "дієслово доконаного виду",
                    "status": "ok",
                    "sha256": "d" * 64,
                }
            ],
            "викликати": [
                {
                    "id": 705,
                    "headword": "ви́кликати",
                    "label": "дієслово доконаного виду",
                    "status": "ok",
                    "sha256": "e" * 64,
                },
                {
                    "id": 706,
                    "headword": "виклика́ти",
                    "label": "дієслово недоконаного виду",
                    "status": "ok",
                    "sha256": "f" * 64,
                },
            ],
        },
        ulif_forms={
            701: [
                {
                    "id": 1,
                    "form": "подзвонити",
                    "stressed": "подзвони́ти",
                    "tags": ["verb", "perf", "inf"],
                    "variant": 1,
                },
                {
                    "id": 2,
                    "form": "подзвоню",
                    "stressed": "подзвоню́",
                    "tags": ["verb", "perf", "futr", "s", "1"],
                    "variant": 1,
                },
                {
                    "id": 3,
                    "form": "подзвонив",
                    "stressed": "подзвони́в",
                    "tags": ["verb", "perf", "past", "m"],
                    "variant": 1,
                },
            ],
            702: [
                {"id": 4, "form": "написати", "stressed": "написа́ти", "tags": ["verb", "perf", "inf"], "variant": 1},
                {
                    "id": 5,
                    "form": "напишу",
                    "stressed": "напишу́",
                    "tags": ["verb", "perf", "futr", "s", "1"],
                    "variant": 1,
                },
                {
                    "id": 6,
                    "form": "написав",
                    "stressed": "написа́в",
                    "tags": ["verb", "perf", "past", "m"],
                    "variant": 1,
                },
            ],
            703: [
                {"id": 7, "form": "побігти", "stressed": "побі́гти", "tags": ["verb", "perf", "inf"], "variant": 1},
                {
                    "id": 8,
                    "form": "побіжу",
                    "stressed": "побіжу́",
                    "tags": ["verb", "perf", "futr", "s", "1"],
                    "variant": 1,
                },
                {"id": 9, "form": "побіг", "stressed": "побі́г", "tags": ["verb", "perf", "past", "m"], "variant": 1},
            ],
            704: [
                {"id": 10, "form": "побити", "stressed": "поби́ти", "tags": ["verb", "perf", "inf"], "variant": 1},
                {
                    "id": 11,
                    "form": "поб'ю",
                    "stressed": "поб'ю́",
                    "tags": ["verb", "perf", "futr", "s", "1"],
                    "variant": 1,
                },
                {"id": 12, "form": "побив", "stressed": "поби́в", "tags": ["verb", "perf", "past", "m"], "variant": 1},
            ],
        },
        mirror={
            "подзвонити": [_mirror(88890, "подзвонити", podzv_text)],
            "написати": [_mirror(60956, "написати", napys_text)],
            "писати": [_mirror(85858, "писати", pys_mirror)],
            "побігти": [_mirror(91001, "побігти", "побігти ПОБІ́ГТИ, іжу́, іжи́ш, док. Док. до бі́гти. Джерело: СУМ-20")],
            "бігти": [_mirror(91002, "бігти", "бігти БІ́ГТИ див. бі́гати. Джерело: СУМ-20")],
            "побити": [_mirror(91003, "побити", "побити ПОБИ́ТИ, б'ю, б'єш, док. Док. до би́ти. Джерело: СУМ-20")],
            "бити": [
                _mirror(
                    91004,
                    "бити",
                    "бити БИ́ТИ¹, б'ю, б'єш, недок. 1. Ударяти когось. "
                    "БИ́ТИ², б'ю, б'єш, недок. 1. Вириватися струменем. Джерело: СУМ-20",
                )
            ],
        },
        vts={
            "дзвонити": [_vts(2050, dzvon_vts)],
            "писати": [_vts(8524, pys_vts)],
        },
    )

    class _Aux:
        def form(self, _key: tuple[str, str]) -> dict | None:
            return None

        def forms_for(self, _entry_id: int) -> list[dict]:
            return []

    # 1. подзвонити expands s1 («Док. до дзвони́ти.») from VTS fallback in exact article order ahead of own s2/s3,
    # excludes «тільки недок.» sense s3 from дзвонити, and preserves both source locators.
    podzv = compiler.compile_card(
        {"word_id": "W-101", "card_id": "wc_podzvo000101", "text": "подзвонити", "entry": {"entry_id": 101}},
        readers,
        _Aux(),
        {},
    )
    assert podzv["publication"]["holds"] == []
    assert [s["sense_id"] for s in podzv["senses"]] == ["s1:s1", "s1:s2", "s2", "s3"]
    assert podzv["senses"][0]["aspect_scope"] == "shared_pair"
    assert podzv["senses"][0].get("candidate_only") is True
    assert podzv["senses"][1].get("candidate_only") is True
    assert podzv["senses"][1]["definition"].startswith("Викликати до телефону")
    assert podzv["senses"][1]["partner_ref"]["from_locator"].startswith("sum20_mirror_articles:88890 [")
    assert podzv["senses"][1]["partner_ref"]["target_locator"].startswith("slovnyk_me_entries:2050 [")
    assert podzv["senses"][2]["qualifier"] == "кого."
    assert podzv["senses"][2]["definition"] == "Ви́кликати дзвінком."
    assert podzv["senses"][2].get("aspect_scope") is None
    assert podzv["senses"][2].get("candidate_only") is None
    assert any(
        o.get("reason") == "imperfective_only_sense" and o["sense_id"] == "s1:s3"
        for o in podzv.get("omitted_senses") or []
    )
    assert podzv["dictionary_header"]["shared_aspect_pair"]["imperf"] == "дзвонити"

    # 2. написати prefers the same dictionary (sum20_mirror_articles:85858) over VTS for писати,
    # and when the perfective article itself is in slovnyk_me_entries while писати exists in both
    # dictionaries, same-dictionary preference must select slovnyk_me_entries over sum20_mirror_articles.
    napys = compiler.compile_card(
        {"word_id": "W-102", "card_id": "wc_napysa000102", "text": "написати", "entry": {"entry_id": 102}},
        readers,
        _Aux(),
        {},
    )
    assert napys["publication"]["holds"] == []
    assert [s["sense_id"] for s in napys["senses"]] == ["s1"]
    assert napys["senses"][0]["partner_ref"]["target_source"] == "sum20_mirror_articles"
    assert napys["senses"][0]["partner_ref"]["target_id"] == 85858

    napys_vts_text = "написати написа́ти напишу, напишеш, док. Док. до писа́ти. Джерело: ВТС"
    vts_pref_readers = _DokDoReaders(
        entry_forms_map={102: napys_forms},
        ulif_entries={"написати": readers._ulif_entries["написати"]},
        ulif_forms={702: readers._ulif_forms[702]},
        mirror={"писати": [_mirror(85858, "писати", pys_mirror)]},
        vts={
            "написати": [_vts(8525, napys_vts_text)],
            "писати": [_vts(8524, pys_vts)],
        },
    )
    napys_vts = compiler.compile_card(
        {"word_id": "W-102", "card_id": "wc_napysa000102", "text": "написати", "entry": {"entry_id": 102}},
        vts_pref_readers,
        _Aux(),
        {},
    )
    assert napys_vts["publication"]["holds"] == []
    assert napys_vts["identity"]["dictionary"]["source"] == "slovnyk_me_entries"
    assert [s["sense_id"] for s in napys_vts["senses"]] == ["s1"]
    assert napys_vts["senses"][0]["partner_ref"]["target_source"] == "slovnyk_me_entries"
    assert napys_vts["senses"][0]["partner_ref"]["target_id"] == 8524
    assert napys_vts["senses"][0]["definition"] == "Інший текст із ВТС."

    # 3. Redirect target («Док. до бі́гти.» -> redirect) and ambiguous homonym target («Док. до би́ти.» -> БИ́ТИ¹/²) wait explicitly.
    redir_card = compiler.compile_card(
        {"word_id": "W-103", "card_id": "wc_pobiht000103", "text": "побігти", "entry": {"entry_id": 103}},
        readers,
        _Aux(),
        {},
    )
    assert redir_card["publication"]["holds"] == ["held:redirect_chain"]
    hom_card = compiler.compile_card(
        {"word_id": "W-104", "card_id": "wc_pobyty000104", "text": "побити", "entry": {"entry_id": 104}},
        readers,
        _Aux(),
        {},
    )
    assert hom_card["publication"]["holds"] == ["held:redirect_dictionary_homonym_unbound"]


def test_defect3_nominal_table_omits_fake_vocatives_keeps_noun_vocative_and_filters_generic_reflexives():
    """Defect class (Point 3): fake vocative rows emitted on adj/ordinal/pronoun, noun vocative dropped, or passive reflexive shown."""
    # 1. Adjective, ordinal numeral, and possessive pronoun must never get `v_kly` slots; noun keeps `v_kly`.
    adj_forms = [
        {"id": 1, "form": "новий", "lemma": "новий", "tags": "adj:m:v_naz:compb"},
        {"id": 2, "form": "нового", "lemma": "новий", "tags": "adj:m:v_rod:compb"},
        {"id": 3, "form": "новий", "lemma": "новий", "tags": "adj:m:v_kly:compb"},
    ]
    adj_table = paradigm.nominal_table(adj_forms, "adj", "adj", _Stress({"новий": "нови́й", "нового": "ново́го"}))
    assert not any(c["slot"].endswith(":v_kly") for rows in adj_table["cells"].values() for c in rows)

    ord_forms = [
        {"id": 10, "form": "перший", "lemma": "перший", "tags": "adj:m:v_naz:numr"},
        {"id": 11, "form": "перший", "lemma": "перший", "tags": "adj:m:v_kly:numr"},
    ]
    ord_table = paradigm.nominal_table(ord_forms, "adj", "numr", _Stress({"перший": "пе́рший"}))
    assert not any(c["slot"].endswith(":v_kly") for rows in ord_table["cells"].values() for c in rows)

    pron_forms = [
        {"id": 20, "form": "мій", "lemma": "мій", "tags": "adj:m:v_naz:pron:pos"},
        {"id": 21, "form": "мій", "lemma": "мій", "tags": "adj:m:v_kly:pron:pos"},
    ]
    pron_table = paradigm.nominal_table(pron_forms, "adj", "pron", _Stress({}))
    assert not any(c["slot"].endswith(":v_kly") for rows in pron_table["cells"].values() for c in rows)

    noun_forms = [
        {"id": 30, "form": "друг", "lemma": "друг", "tags": "noun:anim:m:v_naz"},
        {"id": 31, "form": "друже", "lemma": "друг", "tags": "noun:anim:m:v_kly"},
    ]
    noun_table = paradigm.nominal_table(noun_forms, "noun", "noun", _Stress({"друже": "дру́же"}))
    kly_cells = [c for rows in noun_table["cells"].values() for c in rows if c["slot"] == "s:v_kly"]
    assert len(kly_cells) == 1 and [f["plain"] for f in kly_cells[0]["forms"]] == ["друже"]

    # 2. Meaningful reflexive link kept with source; passive-only reflexive («Пас. до писати») dropped.
    class _ReflReaders(_FullReaders):
        def lemma_entries(self, lemma: str, pos: str) -> list[int]:
            return {"писатися": [501], "любитися": [502], "вчитися": [503]}.get(lemma, [])

    r_readers = _ReflReaders(
        entry_forms_map={
            501: [
                {
                    "id": 1,
                    "entry_id": 501,
                    "form": "писатися",
                    "lemma": "писатися",
                    "pos": "verb",
                    "tags": "verb:rev:imperf:inf",
                }
            ],
            502: [
                {
                    "id": 2,
                    "entry_id": 502,
                    "form": "любитися",
                    "lemma": "любитися",
                    "pos": "verb",
                    "tags": "verb:rev:imperf:inf",
                }
            ],
            503: [
                {
                    "id": 3,
                    "entry_id": 503,
                    "form": "вчитися",
                    "lemma": "вчитися",
                    "pos": "verb",
                    "tags": "verb:rev:imperf:inf",
                }
            ],
        },
        mirror={
            "писатися": [
                _mirror(1, "писатися", "писатися ПИСА́ТИСЯ, пи́шеться, недок. 1. Пас. до писа́ти. Джерело: СУМ-20")
            ],
            "любитися": [
                _mirror(
                    2,
                    "любитися",
                    "любитися ЛЮБИ́ТИСЯ, люблю́ся, лю́бишся, недок. 1. Почувати прихильність одне до одного. Джерело: СУМ-20",
                )
            ],
            "вчитися": [
                _mirror(3, "вчитися", "вчитися ВЧИ́ТИСЯ, вчу́ся, вчи́шся, недок. 1. Засвоювати знання. Джерело: СУМ-20")
            ],
        },
    )
    assert compiler._meaningful_reflexive(r_readers, "писати", "imperf", {}) is None
    liub = compiler._meaningful_reflexive(r_readers, "любити", "imperf", {})
    assert liub is not None and liub["lemma"] == "любитися" and liub["evidence"].startswith("sum20_mirror_articles:2")
    vch = compiler._meaningful_reflexive(r_readers, "вчити", "imperf", {"вчитися": "wc_37ghxz5bdn9y"})
    assert (
        vch is not None
        and vch["card_id"] == "wc_37ghxz5bdn9y"
        and vch["evidence"].startswith("sum20_mirror_articles:3")
    )


def test_defect4_and_5_conditional_forms_source_norms_initialism_and_greeting_stress():
    """Defect class (Points 4 & 5): ULIF conditions dropped, себе/цей norms misapplied, США marked monosyllabic, or greeting adjective unresolved."""
    # 1. Львів locative conditions «на/у Льво́ві, по Льво́ву» preserved from ULIF paradigm page.
    lviv_page = {
        "rows": [
            ["відмінок", "однина", "множина"],
            ["називний", "Львів", ""],
            ["місцевий", "на/у Льво́ві, по Льво́ву", ""],
        ]
    }
    lviv_forms = [
        {"id": 1, "form": "Львів", "lemma": "Львів", "tags": "noun:inanim:m:v_naz:prop:geo"},
        {"id": 2, "form": "Львові", "lemma": "Львів", "tags": "noun:inanim:m:v_mis:prop:geo"},
        {"id": 3, "form": "Львову", "lemma": "Львів", "tags": "noun:inanim:m:v_mis:prop:geo"},
    ]
    lviv_table = paradigm.nominal_table(
        lviv_forms, "noun", "noun", _Stress({"Львові": "Льво́ві", "Львову": "Льво́ву"}), ulif_page=lviv_page
    )
    mis_lviv = next(c for c in lviv_table["cells"]["s"] if c["slot"] == "s:v_mis")
    by_plain = {f["plain"]: f for f in mis_lviv["forms"]}
    assert by_plain["Львові"]["condition"] == "з прийменниками «у», «на»"
    assert by_plain["Львову"]["condition"] == "з прийменником «по»"

    # 2. себе prepositional context: «до се́бе» (Правопис § 109 with documented УМІФ «до́ себе» disagreement) and «на се́бе» (agreed).
    sebe_forms = [
        {"id": 10, "form": "себе", "lemma": "себе", "tags": "noun:unanim:s:v_rod:pron:refl"},
        {"id": 11, "form": "себе", "lemma": "себе", "tags": "noun:unanim:s:v_zna:pron:refl"},
    ]
    sebe_page = {
        "rows": [
            ["відмінок", "форма"],
            ["родовий", "себе́, до́ себе"],
            ["знахідний", "себе́, на се́бе"],
        ]
    }
    sebe_table = paradigm.nominal_table(sebe_forms, "noun", "pron", _Stress({"себе": "себе́"}), ulif_page=sebe_page)
    sebe_col = next(iter(sebe_table["cells"]))
    rod_forms = {
        f["plain"]: f for f in next(c for c in sebe_table["cells"][sebe_col] if c["slot"].endswith(":v_rod"))["forms"]
    }
    zna_forms = {
        f["plain"]: f for f in next(c for c in sebe_table["cells"][sebe_col] if c["slot"].endswith(":v_zna"))["forms"]
    }
    assert rod_forms["до себе"]["condition"] == "з прийменником"
    assert rod_forms["до себе"]["stress"]["readings"] == [{"reading": "до се́бе", "evidence": ["pravopys_2019_109"]}]
    assert rod_forms["до себе"]["stress"]["source_disagreement"]["ulif_readings"] == ["до́ себе"]
    assert zna_forms["на себе"]["condition"] == "з прийменником"
    assert zna_forms["на себе"]["stress"]["readings"][0]["reading"] == "на се́бе"
    assert "source_disagreement" not in zna_forms["на себе"]["stress"]

    # 3. цей / оцей neuter locative: Правопис § 111 «цьо́му» / «оцьо́му» with УМІФ disagreement recorded; no blanket override on той.
    tsei_forms = [
        {"id": 20, "form": "цей", "lemma": "цей", "pos": "adj", "tags": "adj:m:v_naz:pron:dem"},
        {"id": 21, "form": "ця", "lemma": "цей", "pos": "adj", "tags": "adj:f:v_naz:pron:dem"},
        {"id": 22, "form": "це", "lemma": "цей", "pos": "adj", "tags": "adj:n:v_naz:pron:dem"},
        {"id": 23, "form": "цьому", "lemma": "цей", "pos": "adj", "tags": "adj:n:v_mis:pron:dem"},
        {"id": 24, "form": "ці", "lemma": "цей", "pos": "adj", "tags": "adj:p:v_naz:pron:dem"},
    ]
    tsei_table = paradigm.nominal_table(tsei_forms, "adj", "pron", _Stress({"цьому": "цьому́"}))
    n_mis = next(c for c in tsei_table["cells"]["n"] if c["slot"] == "n:v_mis")["forms"][0]
    assert n_mis["stress"]["readings"] == [{"reading": "цьо́му", "evidence": ["pravopys_2019_111"]}]
    assert n_mis["stress"]["source_disagreement"]["ulif_readings"] == ["цьому́"]

    toi_forms = [
        {"id": 30, "form": "той", "lemma": "той", "pos": "adj", "tags": "adj:m:v_naz:pron:dem"},
        {"id": 31, "form": "та", "lemma": "той", "pos": "adj", "tags": "adj:f:v_naz:pron:dem"},
        {"id": 32, "form": "те", "lemma": "той", "pos": "adj", "tags": "adj:n:v_naz:pron:dem"},
        {"id": 33, "form": "тому", "lemma": "той", "pos": "adj", "tags": "adj:n:v_mis:pron:dem"},
        {"id": 34, "form": "ті", "lemma": "той", "pos": "adj", "tags": "adj:p:v_naz:pron:dem"},
    ]
    toi_table = paradigm.nominal_table(toi_forms, "adj", "pron", _Stress({"тому": "то́му"}))
    toi_mis = next(c for c in toi_table["cells"]["n"] if c["slot"] == "n:v_mis")["forms"][0]
    assert toi_mis["stress"]["readings"][0]["reading"] == "то́му"
    assert "source_disagreement" not in toi_mis["stress"]

    # 4. США initialism never marked monosyllabic (`none`), and greeting phrases disambiguate adjective «до́брий» via exact phrase evidence.
    class _GreetingReaders:
        def analyses(self, word: str) -> list[dict]:
            return {
                "добрий": [{"lemma": "добрий", "pos": "adj", "tags": "adj:m:v_naz:compb"}],
                "вечір": [{"lemma": "вечір", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
                "день": [{"lemma": "день", "pos": "noun", "tags": "noun:inanim:m:v_naz"}],
            }.get(word, [])

        def ulif_entries(self, lemma: str) -> list[dict]:
            return []

        def ulif_forms(self, entry_id: int) -> list[dict]:
            return []

        def ulif_stressed_forms(self, form: str, *, allow_capitalized_head: bool = False) -> list[dict]:
            return {
                "добрий": [
                    {
                        "id": 131,
                        "entry_id": 10,
                        "headword": "до́брий",
                        "label": "прикметник",
                        "form": "добрий",
                        "stressed": "до́брий",
                    },
                    {
                        "id": 990161,
                        "entry_id": 62171,
                        "headword": "добри́ти",
                        "label": "дієслово",
                        "form": "добрий",
                        "stressed": "добри́й",
                    },
                ],
                "вечір": [
                    {
                        "id": 449720,
                        "entry_id": 33722,
                        "headword": "ве́чір",
                        "label": "іменник",
                        "form": "вечір",
                        "stressed": "ве́чір",
                    }
                ],
            }.get(form, [])

        def stress(self, form: str, tags: str | None, lemma: str | None) -> dict:
            return {"state": "unresolved", "reason": "no_dictionary_reading", "readings": []}

        def sum20_official(self, lemma: str) -> list[dict]:
            return []

        def sum20_mirror(self, lemma: str) -> list[dict]:
            if lemma == "вечір":
                return [
                    {
                        "table": "sum20_mirror_articles",
                        "id": 13511,
                        "headword": "вечір",
                        "article_text": "вечір ВЕ́ЧІР, чора, ч. 1. Частина доби. (6) До́брий ве́чір – вітання увечері. Джерело: СУМ-20",
                        "sha256": "a" * 64,
                    }
                ]
            return []

        def vts(self, lemma: str) -> list[dict]:
            if lemma == "день":
                return [
                    {
                        "table": "slovnyk_me_entries",
                        "id": 1958,
                        "article_text": "день дня, ч. 1》 Частина доби. До́брий день — вітання під час зустрічі. Джерело: ВТС",
                        "sha256": "b" * 64,
                    }
                ]
            return []

    gr = _GreetingReaders()
    usa_ctx = paradigm.StressContext(gr, "США", {"state": "unresolved:ulif_entry_missing", "candidates": []})
    assert (
        usa_ctx.helper("США", "noun:inanim:p:v_naz:nv:abbr:prop:geo")["state"]
        == "unresolved:abbreviation_stress_unmarked"
    )
    usa_phrase = paradigm.resolve_phrase_stress(gr, "США")
    assert usa_phrase["state"] == "unresolved:component_stress_unresolved"
    assert usa_phrase["unresolved_components"][0]["reason"] == "abbreviation_stress_unmarked"

    dv = paradigm.resolve_phrase_stress(gr, "добрий вечір")
    assert dv["state"] == "marked" and dv["readings"][0]["reading"] == "до́брий ве́чір"
    dd = paradigm.resolve_phrase_stress(gr, "добрий день")
    assert dd["state"] == "marked" and dd["readings"][0]["reading"] == "до́брий день"


def _name_card(lemma, tags, slots, entries, tables, *, entry=193718, binding=None, word=None):
    """Compile one name; `slots` are (case, stressed form, "p" for plural), `tables` ULIF rows."""
    forms = [
        {
            "id": i,
            "entry_id": 193718,
            "lemma": lemma,
            "form": compiler.plain(word),
            "pos": "noun",
            "tags": (tags.replace(":m:", ":p:") if plural else tags).replace("CASE", case),
        }
        for i, (case, word, *plural) in enumerate(slots, 1)
    ]
    readers = _FullReaders(entry_forms_map={193718: forms}, ulif_entries={lemma.lower(): entries}, ulif_forms=tables)
    row = {"card_id": "wc_any", "word": word or lemma, "kind": "name", "entry": entry, "pos": "noun"}
    resolved = None
    if binding:
        readers_two = [
            {"family": "google", "model": "gemini-4-neon-high", "task": "g"},
            {"family": "openai", "model": "gpt-6.2-sol", "task": "s"},
        ]
        binding = {**binding, "decided_by": readers_two}
        resolved, reason = build._resolve_verified_binding(binding, "wc_any", "wc_any", lemma, entry, readers)
        assert reason is None
    card = build.compile_word_card(readers, row, resolved, {}, {})
    assert card is not None
    return card


def _ulif_name(uid, headword, label, gloss=""):
    return {
        "id": uid,
        "status": "ok",
        "homonym_checked": True,
        "headword": headword,
        "label": label,
        "gloss": gloss,
        "sha256": "a" * 64,
    }


def _ulif_rows(slots):
    return [
        {"id": i, "form": compiler.plain(word), "stressed": word, "tags": [case, *(plural or ["s"])]}
        for i, (case, word, *plural) in enumerate(slots, 1)
    ]


MAN, MAN_LABEL = "noun:anim:m:CASE:prop:fname", "іменник чоловічого роду, істота"
MAKSYM = [
    ("v_naz", "Макси́ми", "p"),
    ("v_rod", "Макси́мів", "p"),
    ("v_dav", "Макси́мам", "p"),
    ("v_zna", "Макси́мів", "p"),
    ("v_oru", "Макси́мами", "p"),
    ("v_mis", "Макси́мах", "p"),
    ("v_kly", "Макси́ми", "p"),
    ("v_naz", "Макси́м"),
    ("v_rod", "Макси́ма"),
    ("v_dav", "Макси́му"),
    ("v_zna", "Макси́ма"),
    ("v_oru", "Макси́мом"),
    ("v_mis", "Макси́мові"),
    ("v_mis", "Макси́мі"),
    ("v_kly", "Макси́ме"),
    ("v_mis", "Макси́му"),
    ("v_kly:arch", "Макси́мо"),
]


def test_a_name_card_takes_forms_stress_and_kind_from_its_own_entries():
    """Defect class: a common noun, a surname, a place or a name of another gender supplies the forms or the stress of a name."""
    common = _ulif_name(114301, "макси́м", MAN_LABEL, "(кулемет)")
    surname = _ulif_name(114302, "Макси́м", "прізвище")
    name = _ulif_name(114300, "Макси́м", MAN_LABEL, "(ім'я)")
    # ULIF does not print Максиму in the locative. A row without a case belongs to a word without forms.
    rows = _ulif_rows([*MAKSYM[:-2], ("v_kly", "Макси́мо")])
    tables = {114300: [*rows, {"id": 99, "form": "Максиму", "stressed": "Макси́му", "tags": []}]}

    def compile_one(tags=MAN, entries=(common, surname, name), **changes):
        return _name_card("Максим", tags, MAKSYM, list(entries), tables, **changes)

    card = compile_one()
    assert card["publication"]["status"] == "ready" and card["card_kind"] == "name"
    assert card["identity"]["ulif"]["ulif_entry_id"] == 114300
    assert card["name_kind"] == {
        "label": "ім’я",
        "source": "vesum:8 noun:anim:m:v_naz:prop:fname",
        "note": "(ім'я)",
        "note_source": "ulif_dictua_entries:114300 sense_gloss",
    }
    assert card["senses"] == [] and card["examples"] == []
    assert build.evaluate_card(card, {}) == (True, [])
    cells = card["paradigm"]["table"]["cells"]["s"]
    assert {f["plain"] for f in cells[5]["forms"]} == {"Максимові", "Максимі"}
    left_out = {f["slot"]: (f["plain"], f["reason"]) for f in card["omitted_variants"]}
    assert left_out == {"s:v_mis": ("Максиму", "omitted_unverified_variant")}
    assert [(f["plain"], f["reason"]) for f in card["withheld"]] == [("Максимо", "vesum_arch")]
    assert [f["stress"]["readings"][0]["reading"] for f in cells[6]["forms"]] == ["Макси́ме"]
    page = preview.render_card(card, finished=True)
    assert "ім’я (ім&#x27;я)" in page and "vesum:8" in page
    assert "Значення не прив" not in page and "схваленого прикладу" not in page

    site_export.validate_finished_card_sources(card)
    with pytest.raises(compiler.Refusal, match="name_kind_source_missing"):
        site_export.validate_finished_card_sources({**card, "name_kind": {**card["name_kind"], "source": "vesum:9"}})
    for tags, entries, reason in (
        ("noun:anim:m:CASE", (common, name), "proper_name_vesum_mismatch"),  # a common noun with a capital
        (MAN, (common, surname), "proper_name_ulif_unconfirmed"),
        ("noun:anim:m:CASE:prop:lname", (common, name), "proper_name_ulif_unconfirmed"),
        ("noun:inanim:m:CASE:prop:geo", (common, name), "proper_name_ulif_unconfirmed"),  # Ава the city
        ("noun:anim:f:CASE:prop:fname", (common, name), "proper_name_ulif_unconfirmed"),
    ):
        with pytest.raises(compiler.Refusal, match=reason):
            compile_one(tags, entries)
        assert preview.reason_text(f"refusal:{reason}") == preview.REASONS[reason]
    for headword, slots, table in (
        ("Ма́ксим", MAKSYM, rows),  # another stress than its own table
        ("Макси́м", MAKSYM[:7], rows),  # no nominative in VESUM
        ("Макси́м", MAKSYM, rows[:7]),  # none in ULIF
    ):
        with pytest.raises(compiler.Refusal, match="proper_name_citation_missing"):
            _name_card("Максим", MAN, slots, [{**name, "headword": headword}], {114300: table})
    for change in ({"status": "not_found"}, {"sha256": ""}, {"homonym_checked": False}):
        with pytest.raises(compiler.Refusal, match="proper_name_ulif_unconfirmed"):
            compile_one(entries=(common, {**name, **change}))
    tables[114300].append({**rows[8], "id": 98, "stressed": "Ма́ксима"})  # the same form and case, two stresses
    with pytest.raises(compiler.Refusal, match="proper_name_ulif_ambiguous"):
        compile_one()
    tables[114300].pop()
    # The word on the list is not the headword of the entry it points to.
    with pytest.raises(compiler.Refusal, match="proper_name_vesum_mismatch"):
        compile_one(word="Максима")
    name["headword"] = tables[114300][7]["stressed"] = "Максим"
    unmarked = compile_one()
    assert "required_stress_unresolved" in unmarked["publication"]["blockers"]
    assert build.evaluate_card(unmarked, {})[0] is False


def test_two_ulif_entries_of_one_name_need_a_choice_only_when_their_stress_differs():
    """Defect class: the builder picks one of two names with different stress by itself, or ignores the readers' choice."""
    river = [("v_naz", "Дніпро́"), ("v_rod", "Дніпра́"), ("v_kly", "Дні́пре")]
    city = [*river[:2], ("v_kly", "Дніпре́")]
    entries = [
        _ulif_name(1, "Дніпро́", "іменник чоловічого роду", "(річка)"),
        _ulif_name(2, "Дніпро́", "іменник чоловічого роду", "(місто)"),
    ]

    def compile_one(second, **changes):
        tables = {1: _ulif_rows(river), 2: _ulif_rows(second)}
        return _name_card("Дніпро", "noun:inanim:m:CASE:prop:geo", river, entries, tables, **changes)

    same = compile_one(river)
    assert same["identity"]["ulif"]["ulif_entry_ids"] == [1, 2]
    # Two entries, two glosses: the card says only what VESUM says.
    assert same["name_kind"] == {"label": "географічна назва", "source": "vesum:1 noun:inanim:m:v_naz:prop:geo"}
    with pytest.raises(compiler.Refusal, match="proper_name_ulif_ambiguous"):
        compile_one(city)
    # Two readers choose the city. The word list may leave the VESUM entry to them as well (Надія).
    binding = {"entry": 193718, "ulif": [{"ulif_entry_id": 2, "sense_gloss": "(місто)"}]}
    chosen = compile_one(city, entry=None, binding=binding)
    assert chosen["name_kind"]["note"] == "(місто)"
    vocative = chosen["paradigm"]["table"]["cells"]["s"][6]["forms"][0]
    assert vocative["stress"]["readings"][0]["reading"] == "Дніпре́"


def test_a_name_form_takes_no_stress_from_the_wrong_case_or_number():
    """Defect class: a name form borrows ULIF stress from the wrong case or number, although the spelling matches."""
    slots = [("v_naz", "Карпа́ти", "p"), ("v_rod", "Карпа́т", "p"), ("v_dav", "Карпа́там", "p")]
    label = "множинний іменник"
    card = _name_card(
        "Карпати",
        "noun:inanim:p:CASE:ns:prop:geo",
        slots,
        [_ulif_name(1, "Карпа́ти", label)],
        {1: _ulif_rows(slots)},
    )
    assert card["grammar"]["number"].startswith("тільки множина")
    assert card["paradigm"]["table"]["cells"]["p"][1]["forms"][0]["stress"]["readings"][0]["reading"] == "Карпа́т"
    # The same spelling and case in the other number gives neither the form nor its stress.
    for wrong in (("v_rod", "Карпа́т"), ("v_zna", "Карпа́т", "p")):
        rows = _ulif_rows([slots[0], wrong, slots[2]])
        card = _name_card(
            "Карпати", "noun:inanim:p:CASE:ns:prop:geo", slots, [_ulif_name(1, "Карпа́ти", label)], {1: rows}
        )
        assert card["paradigm"]["table"]["cells"]["p"][1]["forms"] == []
        assert "required_form_unresolved" in card["publication"]["blockers"]
    # ULIF prints no stress for the abbreviation, so the card waits instead of guessing.
    usa = _name_card(
        "США",
        "noun:inanim:p:CASE:nv:ns:prop:geo",
        [("v_naz", "США")],
        [_ulif_name(1, "США", "абревіатура")],
        {1: [{"id": 1, "form": "США", "stressed": "США", "tags": []}]},
    )
    assert "required_stress_unresolved" in usa["publication"]["blockers"]


def test_partial_damage_preposition_omits_damaged_sense_while_refusing_truly_damaged():
    """Defect class: one damaged preposition sense throws away a 40-sense clean article (в/у), or a truly damaged article passes."""
    v_mirror = _mirror(
        10936,
        "в",
        "в В¹, невідм., с. Третя літера. В² (У), прийм. Просторові відношення "
        "1. із знах. і місц. в. Уживається на позначення предмета, місця, простору. "
        "2. із знах. і місц. в. Уживається на позначення напряму. "
        "3. із знах. в. Уживається на позначення місця, через яке проходить дія. "
        "4. з род. в. Уживається при вказуванні на кого-небудь. Джерело: СУМ-20",
    )
    v_vts_3s = _vts(
        558,
        "в I невідм., с. Третя літера. II (у), прийм. Просторові відношення: "
        "1》 із знах. і місц. в. Уживається на означення предмета, місця, простору: "
        "а) всередину якого, куди спрямована дія (знах. в.). "
        "2》 із знах. і місц. в. Уживається на означення напряму. "
        "3》 із знах. в. Уживається на означення місця, через яке проходить дія. Джерело: ВТС",
    )
    u_mirror = _mirror(
        143528,
        "у",
        "у У¹, невідм., с. Літера. У² (В) див. в². У³, виг. Виражає почуття. Джерело: СУМ-20",
    )
    readers = _DictReaders(mirror={"в": [v_mirror], "у": [u_mirror]}, vts={"в": [v_vts_3s]})
    v_blk = compiler.dictionary_block(readers, "в", "prep", [])
    assert v_blk["state"] == "bound" and v_blk["source"] == "slovnyk_me_entries" and v_blk["id"] == 558
    assert [s["sense_id"] for s in v_blk["senses"]] == ["s2", "s3"]
    assert [s["sense_id"] for s in v_blk["omitted_damaged_senses"]] == ["s1"]

    u_blk = compiler.dictionary_block(readers, "у", "prep", [])
    assert u_blk["state"] == "bound" and u_blk["source"] == "slovnyk_me_entries" and u_blk["id"] == 558
    assert [s["sense_id"] for s in u_blk["senses"]] == ["s2", "s3"]

    # Truly damaged (majority or all senses damaged) must still refuse.
    v_vts_bad = _vts(
        559,
        "в I невідм., с. Літера. II (у), прийм. "
        "1》 із знах. і місц. в. Уживається на означення предмета: а) куди (знах. в.). "
        "2》 із знах. і місц. в. Уживається на означення дії: а) куди (знах. в.). "
        "3》 із знах. в. Уживається на означення напряму. Джерело: ВТС",
    )
    bad_readers = _DictReaders(vts={"в": [v_vts_bad]})
    assert (
        compiler.dictionary_block(bad_readers, "в", "prep", [])["state"] == "unresolved:dictionary_definition_damaged"
    )


def test_redirect_pos_mismatch_resolves_only_when_target_header_lists_variant():
    """Defect class: particle redirect pointing to another POS homonym (ж -> див. же II) fails when target's own particle partition prints the variant, or binds when it does not."""
    zh_vts = _vts(181455, 'ж I невідм., с. Літера "ж". II див. же II. Джерело: ВТС')
    zhe_vts = _vts(
        3096,
        "же I (після голосних) ж, част. Уживається для підсилення значення слова. "
        "II (після голосних) ж, спол. 1》 Для протиставлення. Джерело: ВТС",
    )
    readers = _DictReaders(vts={"ж": [zh_vts], "же": [zhe_vts]})
    part_blk = compiler.dictionary_block(readers, "ж", "part", [])
    assert part_blk["state"] == "bound" and part_blk["partition"] == "I"
    assert part_blk["senses"][0]["definition"] == "Уживається для підсилення значення слова."

    # Opposite case: target's particle partition does NOT list the source spelling as a variant -> refuse.
    other_vts = _vts(3097, "же I част. Уживається для підсилення. II спол. 1》 Для протиставлення. Джерело: ВТС")
    bad_readers = _DictReaders(vts={"ж": [zh_vts], "же": [other_vts]})
    assert compiler.dictionary_block(bad_readers, "ж", "part", [])["state"] == "unresolved:dictionary_pos_mismatch"

    # Multi-redirect article (лиш: ЛИШ¹ -> лише́¹, ЛИШ² -> лише́²): exact match wins without duplicating via fallback.
    lysh = _mirror(49760, "лиш", "лиш ЛИШ¹ див. лише́1. ЛИШ² див. лише́2. Джерело: СУМ-20")
    lyshe = _mirror(
        49767,
        "лише",
        "лише ЛИШЕ́¹, ЛИШ, част. 1. Обмеження. ЛИШЕ́², ЛИШ, спол. 1. Протиставлення. Джерело: СУМ-20",
    )
    lysh_blk = compiler.dictionary_block(_DictReaders(mirror={"лиш": [lysh], "лише": [lyshe]}), "лиш", "part", [])
    assert lysh_blk["state"] == "bound" and lysh_blk["partition"] == "ЛИШЕ́¹"


def _vocatives(*extra):
    rows = [("кислий", "adj:m:v_naz"), ("кислого", "adj:m:v_rod"), *extra]
    return [{"id": i, "form": form, "tags": tags} for i, (form, tags) in enumerate(rows, 1)]


def _shown(*forms):
    cells = [{"forms": [{"plain": f["form"], "tags": f["tags"]}]} for f in forms]
    return {"profile": "nominal", "table": {"cells": {"m": cells}}}


def test_every_vesum_form_that_the_card_leaves_out_has_a_reason():
    """Defect class: a form of the VESUM entry is missing from the table and the card does not say so."""
    forms = _vocatives(("кислий", "adj:m:v_kly"), ("кислому", "adj:m:v_mis:rare"))
    withheld, omitted = [], []
    compiler.note_left_out_forms(forms, "adj", _shown(*forms[:2]), withheld, omitted)
    assert [(f["vesum_form_id"], f["slot"], f["reason"]) for f in omitted] == [
        (3, "m:v_kly", "omitted_vocative_outside_nouns")
    ]
    assert [(f["vesum_form_id"], f["reason"]) for f in withheld] == [(4, "vesum_rare")]
    # A second pass finds nothing new: what has a reason is not recorded twice.
    compiler.note_left_out_forms(forms, "adj", _shown(*forms[:2]), withheld, omitted)
    assert (len(omitted), len(withheld)) == (1, 1)

    # One form stands for all cases of an indeclinable noun.
    photo = [{"id": i, "form": "фото", "tags": f"noun:inanim:n:{c}:nv"} for i, c in enumerate(("v_naz", "v_rod"), 1)]
    cell = {"forms": [{"plain": "фото", "tags": photo[0]["tags"]}]}
    compiler.note_left_out_forms(photo, "noun", {"profile": "indeclinable", "cells": [cell]}, [], rest := [])
    assert rest == []


@pytest.mark.parametrize(
    ("form", "tags", "stored"),
    [("кислому", "adj:m:v_mis", "adj"), ("мамо", "noun:anim:f:v_kly", "noun"), ("кисло", "adv", "adj")],
)
def test_a_form_left_out_for_no_known_reason_refuses_the_card(form, tags, stored):
    """Defect class: a form that the table lost by a fault of the program gets a general excuse instead of a stop."""
    with pytest.raises(compiler.Refusal, match=f"vesum_form_left_out:{form}"):
        compiler.note_left_out_forms(_vocatives((form, tags)), stored, _shown(*_vocatives()), [], [])


def test_unresolved_mirror_falls_back_to_vts_and_per_sense_genitives_are_checked():
    """Defect class: unpartitionable mirror stops VTS fallback (косяк); a header without genitive (О́РГАН, ч.) lends the forms of органа to the senses with род. у., or those senses take the whole card away from the sense with род. а."""
    kosyak_mirror = _mirror(
        45123,
        "косяк",
        "косяк КОСЯ́К¹, а́, ч. Одвірок. КОСЯ́К², а́, ч. Зграя. КОСЯ́К⁴, а́, ч. Помилка. Джерело: СУМ-20",
    )
    kosyak_vts = _vts(200745, "косяк кося́к -а, ч. 1》 Те саме, що одвірок. Джерело: ВТС")
    readers = _DictReaders(mirror={"косяк": [kosyak_mirror]}, vts={"косяк": [kosyak_vts]})
    blk = compiler.dictionary_block(readers, "косяк", "noun", ["кося́к"])
    assert blk["state"] == "bound" and blk["source"] == "slovnyk_me_entries" and blk["id"] == 200745

    # Without VTS fallback, unpartitionable mirror still returns dictionary_partition_unresolved.
    mirror_only = _DictReaders(mirror={"косяк": [kosyak_mirror]})
    assert (
        compiler.dictionary_block(mirror_only, "косяк", "noun", ["кося́к"])["state"]
        == "unresolved:dictionary_partition_unresolved"
    )

    # О́РГАН, ч. has no header genitive: sense 1 prints род. а (VESUM 255511, органа), sense 2 род. у.
    organ = _mirror(
        76146,
        "орган",
        "орган О́РГАН, ч. 1. род. а. Складова частина організму, яка має певну будову. "
        "2. род. у. Установа, що виконує певні функції. // Установи державної безпеки. "
        "ОРГА́Н, а, ч. Музичний інструмент. Джерело: СУМ-20",
    )
    part = compiler.dic.explicit_partition(organ, "орган", "О́РГАН")
    assert part is not None
    forms_a = [{"form": "органа", "tags": "noun:inanim:m:v_rod:xp1"}]
    forms_u = [{"form": "органу", "tags": "noun:inanim:m:v_rod:xp2"}]
    for forms, kept, left in ((forms_a, ["s1"], ["s2", "s2.1"]), (forms_u, ["s2", "s2.1"], ["s1"])):
        assert compiler.printed_genitive_conflict(organ, part, forms) is None
        senses, omitted = compiler.senses_of_other_genitive(
            organ, part, forms, compiler.dic.senses(organ, part)["senses"]
        )
        assert [s["sense_id"] for s in senses] == kept
        assert [s["sense_id"] for s in omitted] == left
        assert {s["reason"] for s in omitted} == {"printed_genitive_not_in_vesum_entry"}
    # No sense agrees: the whole homonym is in conflict.
    forms_i = [{"form": "органі", "tags": "noun:inanim:m:v_rod"}]
    conflict = compiler.printed_genitive_conflict(organ, part, forms_i)
    assert conflict is not None and conflict["printed"] == "а"

    # A headerless noun whose senses print no genitive (or only matching genitives) has no conflict.
    headerless_ok = _mirror(
        76147,
        "орган",
        "орган О́РГАН, ч. 1. Складова частина організму, яка має певну будову. "
        "ОРГА́Н, а, ч. Музичний інструмент. Джерело: СУМ-20",
    )
    part_ok = compiler.dic.explicit_partition(headerless_ok, "орган", "О́РГАН")
    assert part_ok is not None
    assert compiler.printed_genitive_conflict(headerless_ok, part_ok, forms_a) is None


def test_ulif_accusative_matches_vesum_distinguishes_mislabelled_animacy():
    """Defect class: ULIF label misprints «істота» on an inanimate noun whose accusative agrees with VESUM (маркер 115606), while a truly animate homonym (115608) must still conflict."""
    vesum_forms = [
        {"form": "маркер", "tags": "noun:inanim:m:v_zna"},
        {"form": "маркери", "tags": "noun:inanim:p:v_zna"},
    ]

    class _UlifFormsReaders:
        def ulif_forms(self, eid: int) -> list[dict]:
            if eid == 115606:
                return [
                    {"form": "маркер", "tags": ["v_zna", "s"]},
                    {"form": "маркери", "tags": ["v_zna", "p"]},
                ]
            return [
                {"form": "маркера", "tags": ["v_zna", "s"]},
                {"form": "маркерів", "tags": ["v_zna", "p"]},
            ]

    readers = _UlifFormsReaders()
    assert compiler._ulif_accusative_matches_vesum(readers, {"ulif_entry_id": 115606}, vesum_forms) is True
    assert compiler._ulif_accusative_matches_vesum(readers, {"ulif_entry_id": 115608}, vesum_forms) is False
