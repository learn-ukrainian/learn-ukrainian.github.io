"""Defect classes of word-card design v9, on synthetic store rows (no store access)."""

from __future__ import annotations

from scripts.atlas.a1_v9 import compiler, examples, paradigm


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


def test_ulif_empty_gloss_accepted_only_with_matching_stressed_headword():
    """Defect class: `gloss_homonym` or `decided_ulif_binding` rejects an empty ULIF `sense_gloss` when
    entry ID and stressed headword match, or accepts an empty gloss with missing/wrong headword stress."""
    import pytest

    entries = [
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

    # 1. gloss_homonym accepts empty ULIF gloss when entry id and exact stressed headword match.
    chosen, ev = compiler.gloss_homonym(
        entries,
        {
            "ulif_entry_id": 244000,
            "sense_gloss": "",
            "headword": "хоті́ти",
            "decided_by": "gemini-4-neon-high t1, gpt-6.2-sol t2",
        },
    )
    assert chosen is not None and chosen["id"] == 244000
    assert ev is not None and "headword хоті́ти" in ev

    # Missing headword or wrong stress on empty gloss is refused.
    with pytest.raises(compiler.Refusal, match="homonym_decision_gloss_mismatch:244000"):
        compiler.gloss_homonym(
            entries,
            {"ulif_entry_id": 244000, "sense_gloss": "", "decided_by": "g t1, s t2"},
        )
    with pytest.raises(compiler.Refusal, match="homonym_decision_gloss_mismatch:244000"):
        compiler.gloss_homonym(
            entries,
            {"ulif_entry_id": 244000, "sense_gloss": "", "headword": "хо́тіти", "decided_by": "g t1, s t2"},
        )

    # Non-empty store gloss still requires exact gloss match (empty pick gloss refused).
    with pytest.raises(compiler.Refusal, match="homonym_decision_gloss_mismatch:999999"):
        compiler.gloss_homonym(
            entries,
            {"ulif_entry_id": 999999, "sense_gloss": "", "headword": "коса́", "decided_by": "g t1, s t2"},
        )

    # 2. decided_ulif_binding behaves identically for empty ULIF gloss + matching headword.
    readers = _Ulif(
        {
            "замок": [
                {
                    "id": 76792,
                    "headword": "за́мок",
                    "label": "іменник чоловічого роду",
                    "status": "ok",
                    "sha256": "c" * 64,
                    "gloss": "",
                }
            ]
        }
    )
    bound = compiler.decided_ulif_binding(
        readers,
        "замок",
        "noun",
        [{"ulif_entry_id": 76792, "sense_gloss": "", "headword": "за́мок"}],
        "claude-opus-5-5 t1, gpt-6.2-sol t2",
    )
    assert bound["state"] == "bound"
    assert bound["ulif_entry_id"] == 76792
    assert "headword за́мок" in bound["decided_by"]

    with pytest.raises(compiler.Refusal, match="homonym_decision_gloss_mismatch:76792"):
        compiler.decided_ulif_binding(
            readers,
            "замок",
            "noun",
            [{"ulif_entry_id": 76792, "sense_gloss": "", "headword": "замо́к"}],
            "claude-opus-5-5 t1, gpt-6.2-sol t2",
        )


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
