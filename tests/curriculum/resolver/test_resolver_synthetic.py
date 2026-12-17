"""Resolver behavior on fixture records, including the pinned ULIF exclusions."""

from __future__ import annotations

import pytest
import yaml
from resolver_helpers import allowlist, document, form, record, stressed, unit

from scripts.curriculum.evidence import lock
from scripts.curriculum.resolver import codes
from scripts.curriculum.resolver.inputs import ResolverError
from scripts.curriculum.resolver.questions import build_questions, load_questions, validate_questions, write_questions
from scripts.curriculum.resolver.receipts import apply_answers, build_receipts, check_receipts, write_receipts
from scripts.curriculum.resolver.stream import resolve
from scripts.curriculum.resolver.tokenize import tokenize

BZYUK = record(
    1,
    "бзюк",
    "noun",
    [
        form("бзюк", "noun:inanim:m:v_naz", "бзюк"),
        form("бзюк", "noun:inanim:m:v_zna", "бзюк"),
        form("бзюка", "noun:inanim:m:v_rod", stressed("бзюка", 3)),
    ],
    gloss="synthetic-one",
)


@pytest.mark.parametrize("model", ["И, и", "Ии", "[и]"])
def test_source_letter_models_are_not_words(model, sources):
    doc = document(unit("бзюк " + model, "record_print"))
    stream = resolve(doc, allowlist([BZYUK], letters={"И"}), sources)
    assert not stream.failures
    assert stream.tokens[0]["class"] == codes.RESOLVED
    assert all(t["class"] == codes.LETTER_OR_SYLLABLE and not t["candidates"] for t in stream.tokens[1:])


def test_source_letter_model_outside_state_fails(sources):
    stream = resolve(document(unit("Н, н", "record_print")), allowlist([BZYUK], letters={"И"}), sources)
    assert {f["code"] for f in stream.failures} == {codes.LETTER_OUTSIDE_STATE}


def test_single_letter_word_in_source_sentence_still_resolves(sources):
    a = record(9, "а", "conj", [form("а", "conj", "а", source="none")])
    stream = resolve(document(unit("бзюк, а бзюк", "record_print")), allowlist([BZYUK, a], letters={"А"}), sources)
    assert not stream.failures
    assert all(t["class"] == codes.RESOLVED for t in stream.tokens)
FRYAMBA_A = record(2, "фрямба", "noun", [form("фрямба", "noun:inanim:f:v_naz", stressed("фрямба", 2))], "synthetic-a")
FRYAMBA_B = record(3, "фрямба", "noun", [form("фрямба", "noun:anim:f:v_naz", stressed("фрямба", 2))], "synthetic-b")
KVETUR_A = record(4, "кветур", "noun", [form("кветур", "noun:inanim:m:v_naz", stressed("кветур", 2))])
KVETUR_B = record(5, "кветур", "noun", [form("кветур", "noun:inanim:m:v_naz", stressed("кветур", 4))])
ZHMURBAN = record(6, "Жмурбан", "noun", [form("Жмурбан", "noun:anim:m:v_naz:prop:fname", stressed("Жмурбан", 5))])
SHPROK = record(7, "шпрок", "noun", [form("шпрок", "noun:inanim:m:v_naz", "шпрок", source="none")])
MARKED = record(8, "вурдик", "noun", [form("вурдик", "noun:inanim:m:v_naz", stressed("вурдик", 1), markers=["bad"])])


def _only(stream, text):
    found = [t for t in stream.tokens if t["token"] == text]
    assert len(found) == 1, found
    return found[0]


# --- tokenizer ------------------------------------------------------------------


def test_hyphenated_and_apostrophes_stay_one_token():
    tokens = tokenize("фрям-бзюк бз'юк бз’юк бзʼюк бз'юк-фрям")
    assert [t.text for t in tokens] == ["фрям-бзюк", "бз'юк", "бз’юк", "бзʼюк", "бз'юк-фрям"]
    assert {t.lookup for t in tokens[1:4]} == {"бз'юк"}
    assert tokens[4].parts == ("бз'юк", "фрям") and tokens[0].hyphenated
    assert [t.start for t in tokens] == [0, 10, 16, 22, 28]


def test_edges_quotes_kinds_and_sentence_starts():
    tokens = tokenize("— Бзюк, 'глорт' і abc 12 Kвет. «Шпрок» -фрям")
    by_text = {t.text: t for t in tokens}
    assert by_text["Бзюк"].sentence_initial and not by_text["глорт"].sentence_initial
    assert by_text["abc"].kind == "latin" and by_text["12"].kind == "digits"
    assert by_text["Kвет"].kind == "mixed"  # Latin K inside a Cyrillic word
    assert by_text["Шпрок"].sentence_initial and by_text["фрям"].text == "фрям"


# --- classes --------------------------------------------------------------------


def test_one_record_syncretic_forms_resolve_without_question(sources):
    stream = resolve(document(unit("глорт бзюк")), allowlist([BZYUK, SHPROK]), sources)
    token = _only(stream, "бзюк")
    assert token["class"] == codes.RESOLVED and token["provenance"] == "deterministic"
    assert token["selected"] == {
        "record": "W-1",
        "forms": ["noun:inanim:m:v_naz", "noun:inanim:m:v_zna"],
        "stressed": "бзюк",
    }
    assert token["features"] == ["Animacy=Inan", "Gender=Masc", "Number=Sing", "upos=NOUN"]
    assert stream.open_tokens() == []


def test_shared_stress_is_identity_open_non_blocking(sources):
    doc = document(unit("фрямба"))
    stream = resolve(doc, allowlist([FRYAMBA_A, FRYAMBA_B]), sources)
    token = _only(stream, "фрямба")
    assert token["class"] == codes.STRESS_CERTAIN_IDENTITY_OPEN and token["selected"] is None
    batch = build_questions(stream, doc, allowlist([FRYAMBA_A, FRYAMBA_B]))
    validate_questions(batch)
    (question,) = batch["questions"]
    assert question["blocking"] is False and question["id"] == "Q-001"
    assert [c["gloss_en"] for c in question["candidates"]] == ["synthetic-a", "synthetic-b"]


def test_different_stress_is_stress_open_blocking(sources):
    doc = document(unit("кветур"))
    allowed = allowlist([KVETUR_A, KVETUR_B])
    stream = resolve(doc, allowed, sources)
    assert _only(stream, "кветур")["class"] == codes.STRESS_OPEN
    assert build_questions(stream, doc, allowed)["questions"][0]["blocking"] is True
    only_one = resolve(doc, allowlist([KVETUR_A]), sources)
    assert _only(only_one, "кветур")["class"] == codes.RESOLVED


def test_one_record_with_two_stresses_is_stress_open(sources):
    two = record(
        9,
        "бзюки",
        "noun",
        [form("бзюки", "noun:p:v_naz", stressed("бзюки", 2)), form("бзюки", "noun:s:v_rod", stressed("бзюки", 4))],
    )
    doc = document(unit("бзюки"))
    stream = resolve(doc, allowlist([two]), sources)
    assert _only(stream, "бзюки")["class"] == codes.STRESS_OPEN
    batch = build_questions(stream, doc, allowlist([two]))
    with pytest.raises(ResolverError) as error:
        apply_answers(batch, {"answers": [{"id": "Q-001", "record": "W-9"}]}, "synthetic-seat")
    assert error.value.code == codes.INVALID_ANSWER
    chosen = batch["questions"][0]["candidates"][1]["stressed"]
    picked = apply_answers(batch, {"answers": [{"id": "Q-001", "record": "W-9", "stressed": chosen}]}, "synthetic-seat")
    assert picked["Q-001"] == {"record": "W-9", "forms": ["noun:s:v_rod"], "stressed": chosen}


def test_pending_stress(sources):
    lone = record(10, "глорт", "noun", [form("глорт", "noun:inanim:m:v_naz", None)])
    known = record(11, "глорт", "noun", [form("глорт", "noun:anim:m:v_naz", stressed("глорт", 2))])
    doc = document(unit("глорт"))
    assert _only(resolve(doc, allowlist([lone]), sources), "глорт")["class"] == codes.PENDING_STRESS
    competing = resolve(doc, allowlist([lone, known]), sources)
    assert _only(competing, "глорт")["class"] == codes.STRESS_OPEN
    batch = build_questions(competing, doc, allowlist([lone, known]))
    with pytest.raises(ResolverError) as error:
        apply_answers(batch, {"answers": [{"id": "Q-001", "record": "W-10"}]}, "synthetic-seat")
    assert error.value.code == codes.PENDING_STRESS
    assert (
        apply_answers(batch, {"answers": [{"id": "Q-001", "record": "W-11"}]}, "synthetic-seat")["Q-001"]["record"]
        == "W-11"
    )


@pytest.mark.parametrize(
    ("lemma", "spelling", "pin_sha", "known_forms", "expected_class"),
    [
        (
            "брат",
            "брати",
            "70754b2155cda0f417c527d10fde1c865af99f482c3c626842ebf38b9f850878",
            [("noun:anim:p:v_naz", "брати́"), ("noun:anim:p:v_kly", "брати́")],
            codes.RESOLVED,
        ),
        (
            "сестра",
            "сестри",
            "c977f5cb6a0eaafc6ae220c4620a1b653858db7f1ee496dec8567dacdf5abe87",
            [("noun:anim:f:v_rod", "сестри́"), ("noun:anim:p:v_naz", "се́стри")],
            codes.STRESS_OPEN,
        ),
    ],
)
def test_unattested_rare_reading_does_not_block_pinned_ulif_forms(
    sources, lemma, spelling, pin_sha, known_forms, expected_class
):
    rare_tag = "noun:anim:p:v_zna:rare"
    rare = form(spelling, rare_tag, None)
    noun = record(10, lemma, "noun", [*(form(spelling, tag, stress) for tag, stress in known_forms), rare])
    noun["ulif"] = {"source": "ulif", "row_sha256": pin_sha}
    doc = document(unit(spelling))
    allowed = allowlist([noun])
    stream = resolve(doc, allowed, sources)
    (token,) = stream.tokens
    assert token["class"] == expected_class
    assert not stream.failures
    assert {(tag, r["stressed"]) for r in token["readings"] for tag in r["forms"]} == set(known_forms)
    if expected_class == codes.STRESS_OPEN:
        (question,) = build_questions(stream, doc, allowed)["questions"]
        assert question["blocking"]
        assert {candidate["stressed"] for candidate in question["candidates"]} == {stress for _, stress in known_forms}

    noun["ulif"]["row_sha256"] = "0" * 64
    assert resolve(doc, allowlist([noun]), sources).tokens[0]["class"] == codes.PENDING_STRESS

    noun["ulif"]["row_sha256"] = pin_sha
    rare.update(stressed=known_forms[0][1], stress_source="ulif")
    (token,) = resolve(doc, allowlist([noun]), sources).tokens
    assert any(rare_tag in reading["forms"] for reading in token["readings"])


def test_six_records_are_too_many(sources):
    six = [
        record(20 + i, "фрямба", "noun", [form("фрямба", "noun:inanim:f:v_naz", stressed("фрямба", 2))])
        for i in range(6)
    ]
    stream = resolve(document(unit("фрямба")), allowlist(six), sources)
    assert _only(stream, "фрямба")["class"] == codes.TOO_MANY_CANDIDATES
    assert "synthetic plan a1/synthetic-module lesson 1" in stream.failures[0]["message"]


def test_marked_only_and_unknown_are_outside_state_with_analyses(sources):
    stream = resolve(document(unit("вурдик глорт")), allowlist([MARKED]), sources)
    marked, unknown = stream.tokens
    assert marked["class"] == unknown["class"] == codes.LEMMA_OUTSIDE_STATE
    assert marked["marked"][0]["record"] == "W-8" and "only marked" in marked["message"]
    assert unknown["analyses"] == {"глорт": [{"lemma": "глорт", "pos": "noun", "tags": "noun:inanim:m:v_naz"}]}
    assert [f["token"] for f in stream.failures] == ["вурдик", "глорт"]
    assert stream.failures[1]["text"] == "вурдик глорт"


def test_unknown_hyphenated_token_is_one_failure_naming_its_parts(sources):
    stream = resolve(document(unit("глорт-трямс")), allowlist([SHPROK]), sources)
    (token,) = stream.tokens
    assert token["class"] == codes.LEMMA_OUTSIDE_STATE
    assert set(token["analyses"]) == {"глорт-трямс", "глорт", "трямс"}
    assert "глорт (noun)" in token["message"] and "трямс (verb)" in token["message"]


def test_case_rules_and_proper_nouns(sources):
    lower = record(12, "жмурбан", "noun", [form("жмурбан", "noun:inanim:m:v_naz", stressed("жмурбан", 1))])
    stream = resolve(
        document(unit("Жмурбан шпрок, Жмурбан жмурбан Шпрок")), allowlist([ZHMURBAN, lower, SHPROK]), sources
    )
    first, _, second, third, fourth = stream.tokens
    assert first["class"] == codes.STRESS_OPEN and first["surface"] == codes.PROPER_NOUN  # both records
    assert second["candidates"] == ["W-6"] and second["surface"] == codes.PROPER_NOUN
    assert third["candidates"] == ["W-12"] and third["surface"] == codes.SENTENCE_TOKEN
    assert fourth["class"] == codes.LEMMA_OUTSIDE_STATE and fourth["surface"] == codes.PROPER_NOUN
    initial_lower = resolve(document(unit("Шпрок.")), allowlist([SHPROK]), sources).tokens[0]
    assert initial_lower["selected"]["record"] == "W-7" and initial_lower["surface"] == codes.SENTENCE_TOKEN
    named = resolve(document(unit("шпрок")), allowlist([SHPROK], name_ids={"W-7"}), sources).tokens[0]
    assert named["surface"] == codes.PROPER_NOUN


@pytest.mark.parametrize("role", sorted(codes.SKIPPED_ROLES))
def test_skipped_roles_are_never_looked_up(sources, role):
    stream = resolve(document(unit("вурдик глорт abc 12 Kвет", role)), allowlist([]), sources)
    assert [t["class"] for t in stream.tokens] == [codes.skipped(role)] * 5 and not stream.failures


def test_latin_digits_and_mixed_scripts(sources):
    stream = resolve(document(unit("abc 12 Kвет")), allowlist([]), sources)
    assert [t["class"] for t in stream.tokens] == ["skipped:latin", "skipped:digits", codes.UNCLASSIFIABLE]


def test_phonetics_letters(sources):
    stream = resolve(document(unit("бз зю ґ", "phonetics")), allowlist([], letters={"Б", "З", "Ю"}), sources)
    assert [t["class"] for t in stream.tokens] == [codes.LETTER_OR_SYLLABLE] * 2 + [codes.LETTER_OUTSIDE_STATE]


def test_gloss_refs(sources):
    allowed = allowlist([BZYUK, SHPROK], gloss_ids={"W-1"})
    stream = resolve(
        document(unit("{{gloss:W-1}}", "gloss_ref"), unit("{{gloss:W-7}}", "gloss_ref"), unit("x", "gloss_ref")),
        allowed,
        sources,
    )
    good, outside, empty = stream.tokens
    assert good["class"] == codes.RESOLVED and good["selected"]["record"] == "W-1"
    assert outside["class"] == codes.GLOSS_OUTSIDE_LESSON and empty["class"] == codes.UNCLASSIFIABLE


def test_accent_and_bad_shapes_fail_closed():
    with pytest.raises(ResolverError) as error:
        document(unit("бзю́к"))
    assert error.value.code == codes.ACCENT_IN_INPUT and "бзю" in error.value.message
    with pytest.raises(ResolverError) as error:
        document(unit("бзюк", "prose"))
    assert error.value.code == codes.INVALID_INPUT


def test_trie_cross_check_reports_source_changed(sources):
    invented = record(
        13, "кветур", "noun", [form("кветур", "noun:inanim:m:v_naz", stressed("кветур", 2), source="trie")]
    )
    stream = resolve(document(unit("кветур")), allowlist([invented]), sources)
    assert stream.tokens[0]["class"] == codes.RESOLVED
    assert [r["code"] for r in stream.reports] == [codes.SOURCE_CHANGED]
    assert stream.reports[0]["oracle_status"] == "pending"


# --- questions, answers, receipts ------------------------------------------------


def _open_lesson(sources):
    doc = document(unit("кветур і фрямба", "dialogue_line", activity="a1", item=0, block="line"), unit("бзюк"))
    allowed = allowlist(
        [
            BZYUK,
            FRYAMBA_A,
            FRYAMBA_B,
            KVETUR_A,
            KVETUR_B,
            record(30, "і", "conj", [form("і", "conj:coord", "і", source="none")]),
        ]
    )
    stream = resolve(doc, allowed, sources)
    return doc, allowed, stream, build_questions(stream, doc, allowed)


def test_answers_validation(sources):
    _, _, _, batch = _open_lesson(sources)
    assert [(q["id"], q["token"], q["blocking"]) for q in batch["questions"]] == [
        ("Q-001", "кветур", True),
        ("Q-002", "фрямба", False),
    ]
    for answers, code in (
        ({"answers": [{"id": "Q-001", "record": "W-1"}]}, codes.INVALID_ANSWER),
        ({"answers": [{"id": "Q-009", "record": "W-4"}]}, codes.INVALID_ANSWER),
        ({"answers": [{"id": "Q-001", "record": "W-4"}, {"id": "Q-001", "record": "W-5"}]}, codes.INVALID_ANSWER),
        ({"answers": [{"id": "Q-002", "record": "W-2"}]}, codes.TOKEN_UNRESOLVED),
        ({"answer": []}, codes.INVALID_INPUT),
    ):
        with pytest.raises(ResolverError) as error:
            apply_answers(batch, answers, "synthetic-seat")
        assert error.value.code == code, answers
    with pytest.raises(ResolverError):
        apply_answers(batch, {"answers": [{"id": "Q-001", "record": "W-4"}]}, "seat:with-colon")


def test_receipts_roundtrip_lock_and_rules(sources, tmp_path):
    _, _, stream, batch = _open_lesson(sources)
    selections = apply_answers(batch, {"answers": [{"id": "Q-001", "record": "W-5"}]}, "agy/synthetic-7")
    doc = build_receipts(stream, batch, selections, "agy/synthetic-7")
    by_token = {t["token"]: t for t in doc["tokens"]}
    assert by_token["кветур"]["provenance"] == "question:agy/synthetic-7:Q-001"
    assert by_token["кветур"]["selected"]["record"] == "W-5"
    assert by_token["фрямба"]["selected"] is None and by_token["фрямба"]["provenance"] is None
    assert by_token["кветур"]["unit"] == {"tab": "urok", "activity": "a1", "item": 0, "block": "line"}

    path = tmp_path / "_state/synthetic-module/lesson-1.resolutions.yaml"
    write_receipts(path, doc)
    assert oct(path.stat().st_mode & 0o777) == "0o644"
    assert oct(path.parent.stat().st_mode & 0o777) == oct(path.parent.parent.stat().st_mode & 0o777) == "0o755"
    assert check_receipts(path) == doc
    path.write_bytes(path.read_bytes().replace(b"W-5", b"W-4"))
    with pytest.raises(ResolverError) as error:
        check_receipts(path)
    assert error.value.code == codes.LOCK_MISMATCH

    forged = yaml.safe_load(yaml.safe_dump(doc))
    forged["tokens"][0]["selected"] = {"record": "W-1", "forms": [], "stressed": "x"}
    with pytest.raises(ResolverError) as error:
        write_receipts(tmp_path / "forged.yaml", forged)
    assert error.value.code == codes.RECEIPT_INVALID

    with pytest.raises(ResolverError) as error:
        build_receipts(stream, batch, {}, None)
    assert error.value.code == codes.TOKEN_UNRESOLVED


def test_receipts_refuse_failures_and_stale_questions(sources):
    doc = document(unit("глорт"))
    stream = resolve(doc, allowlist([]), sources)
    with pytest.raises(ResolverError) as error:
        build_receipts(stream, build_questions(stream, doc, allowlist([])), {}, None)
    assert error.value.code == codes.LEMMA_OUTSIDE_STATE
    _, _, open_stream, batch = _open_lesson(sources)
    batch["inputs"] = {**batch["inputs"], "expanded_sha256": "0" * 64}
    with pytest.raises(ResolverError) as error:
        build_receipts(open_stream, batch, {}, None)
    assert error.value.code == codes.STALE_QUESTIONS


def test_questions_file_lock(sources, tmp_path):
    _, _, _, batch = _open_lesson(sources)
    path = tmp_path / "lesson-1.questions.yaml"
    write_questions(path, batch)
    assert load_questions(path) == batch
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ResolverError) as error:
        load_questions(path)
    assert error.value.code == codes.LOCK_MISMATCH


def test_two_runs_are_byte_identical(sources):
    doc, allowed, stream, batch = _open_lesson(sources)
    again = resolve(doc, allowed, sources)
    assert stream.to_bytes() == again.to_bytes()
    assert lock.yaml_bytes(batch) == lock.yaml_bytes(build_questions(again, doc, allowed))


def test_receipts_carry_unit_step(sources):
    """Receipt tokens include unit.step when the originating unit defines step."""
    doc = document(unit("бзюк", step="step-intro"))
    allowed = allowlist([BZYUK])
    stream = resolve(doc, allowed, sources)
    questions = build_questions(stream, doc, allowed)
    receipts = build_receipts(stream, questions, {}, "test-seat")
    by_token = {t["token"]: t for t in receipts["tokens"]}
    assert by_token["бзюк"]["unit"]["step"] == "step-intro"


def test_formula_records_resolve_through_parts_without_leaking_part_words(sources):
    """Defect class (2): formula records printed in a lesson not indexed by narrow.py (lemma_outside_state)."""
    from scripts.curriculum.resolver.inputs import Allowlist
    from scripts.curriculum.resolver.narrow import FormIndex

    part_a = record(
        101,
        "плути",
        "verb",
        [
            form("плудь", "verb:imperf:impr:s:2", "плудь", source="none"),
            form("плув", "verb:imperf:past:m", "плув", source="none"),
        ],
    )
    part_b = record(
        102,
        "мряска",
        "noun",
        [
            form("мряска", "noun:inanim:f:v_naz", stressed("мряска", 2)),
            form("мряски", "noun:inanim:f:v_rod", stressed("мряски", 2)),
        ],
    )
    part_c = record(103, "шморг", "noun", [form("шморг", "noun:inanim:m:v_naz", "шморг", source="none")])
    part_d = record(104, "вибріч", "verb", [form("вибріч", "verb:perf:impr:p:2", stressed("вибріч", 1))])
    formula_ab = {
        "id": "W-201",
        "kind": "formula",
        "text": "Плудь мряска!",
        "parts": [{"form": "Плудь", "word": "W-101"}, {"form": "мряска", "word": "W-102"}],
        "gloss_en": "synthetic-please",
    }
    formula_ac = {
        "id": "W-202",
        "kind": "formula",
        "text": "Плудь шморг!",
        "parts": [{"form": "Плудь", "word": "W-101"}, {"form": "шморг", "word": "W-103"}],
        "gloss_en": "synthetic-greeting",
    }
    formula_d = {
        "id": "W-203",
        "kind": "formula",
        "text": "Вибріч!",
        "parts": [{"form": "Вибріч", "word": "W-104"}],
        "gloss_en": "synthetic-excuse-me",
    }
    store = {"words": [part_a, part_b, part_c, part_d, formula_ab, formula_ac, formula_d]}

    # Allow only the three formulas + lexical part_c (not part_a, part_b, part_d).
    allowed = Allowlist.from_store(store, {"W-201", "W-202", "W-203", "W-103"}, words_lock="a" * 64)
    assert set(allowed.records) == {"W-103", "W-201", "W-202", "W-203"}
    assert set(allowed.formula_parts) == {"W-101", "W-102", "W-103", "W-104"}
    assert "плудь" not in FormIndex(allowed).usable and "мряска" not in FormIndex(allowed).usable

    # 1. Glossary record_print units and intact prose formulas resolve deterministically with part stress/tags.
    doc = document(
        unit("Плудь мряска!", "record_print", tab="slovnyk", block="core_W-201"),
        unit("Плудь шморг!", "record_print", tab="slovnyk", block="core_W-202"),
        unit("Вибріч!", "record_print", tab="slovnyk", block="core_W-203"),
        unit("шморг", "quoted_term", tab="urok", block=0),
        unit("Плудь мряска!", "quoted_term", tab="urok", block=1),
    )
    stream = resolve(doc, allowed, sources)
    assert stream.failures == []
    assert stream.open_tokens() == []
    assert [(t["token"], t["class"], t["selected"]) for t in stream.tokens] == [
        ("Плудь", codes.RESOLVED, {"record": "W-201", "forms": ["verb:imperf:impr:s:2"], "stressed": "плудь"}),
        ("мряска", codes.RESOLVED, {"record": "W-201", "forms": ["noun:inanim:f:v_naz"], "stressed": stressed("мряска", 2)}),
        ("Плудь", codes.RESOLVED, {"record": "W-202", "forms": ["verb:imperf:impr:s:2"], "stressed": "плудь"}),
        ("шморг", codes.RESOLVED, {"record": "W-202", "forms": ["noun:inanim:m:v_naz"], "stressed": "шморг"}),
        ("Вибріч", codes.RESOLVED, {"record": "W-203", "forms": ["verb:perf:impr:p:2"], "stressed": stressed("вибріч", 1)}),
        ("шморг", codes.RESOLVED, {"record": "W-103", "forms": ["noun:inanim:m:v_naz"], "stressed": "шморг"}),
        ("Плудь", codes.RESOLVED, {"record": "W-201", "forms": ["verb:imperf:impr:s:2"], "stressed": "плудь"}),
        ("мряска", codes.RESOLVED, {"record": "W-201", "forms": ["noun:inanim:f:v_naz"], "stressed": stressed("мряска", 2)}),
    ]
    receipts = build_receipts(stream, build_questions(stream, doc, allowed), {}, None)
    assert len(receipts["tokens"]) == 8

    # 2. Bare parts, other paradigm forms, and punctuation-broken pairs stay outside learner state.
    leaked = resolve(document(unit("плудь, мряска. плув мряски")), allowed, sources)
    assert [f["token"] for f in leaked.failures] == ["плудь", "мряска", "плув", "мряски"]
    assert {f["code"] for f in leaked.failures} == {codes.LEMMA_OUTSIDE_STATE}

    # 3. Single-word formula competing with its lexical record in prose builds a schema-valid question.
    both_allowed = Allowlist.from_store(store, {"W-203", "W-104"}, words_lock="a" * 64)
    prose_doc = document(unit("Вибріч!"))
    open_stream = resolve(prose_doc, both_allowed, sources)
    assert open_stream.tokens[0]["class"] == codes.STRESS_CERTAIN_IDENTITY_OPEN
    batch = build_questions(open_stream, prose_doc, both_allowed)
    validate_questions(batch)
    assert {c["record"]: (c["lemma"], c["pos"]) for c in batch["questions"][0]["candidates"]} == {
        "W-104": ("вибріч", "verb"),
        "W-203": ("Вибріч!", "formula"),
    }

    # 4. Missing formula part word in store fails closed with UNKNOWN_WORD_ID.
    broken_store = {"words": [formula_ab]}
    with pytest.raises(ResolverError) as err:
        Allowlist.from_store(broken_store, {"W-201"}, words_lock="a" * 64)
    assert err.value.code == codes.UNKNOWN_WORD_ID


def test_contextual_stress_after_preposition_ignored_by_resolver(synthetic_vesum, tmp_path):
    """Defect class: a form directly after a preposition printed with its lexical stress when the record's
    pinned ULIF paradigm prints another after a preposition (`мене́, до ме́не`; Oho! A1 p. 41 `у ме́не`).

    Formula parts and prose tokens alike; punctuation breaks the frame; a variant stressed on the preposition
    (`до́ себе`) leaves the form pending after it; a changed pin stops the run."""
    import json
    import sqlite3

    from scripts.curriculum.evidence.sources import Sources, row_digest
    from scripts.curriculum.resolver.inputs import Allowlist

    db = tmp_path / "synthetic-ulif.db"
    rows = [
        ["відмінок", ""],
        ["родовий", f"{stressed('зебе', 3)}, мзо {stressed('зебе', 1)}"],
        ["давальний", f"{stressed('зебі', 3)}, {stressed('мзо', 2)} зебі"],
        ["знахідний", stressed("зебе", 3)],
    ]
    with sqlite3.connect(db) as conn:
        conn.execute(
            "CREATE TABLE ulif_dictua_entries (id INTEGER PRIMARY KEY, normalized_query TEXT, homonym_index INTEGER, "
            "canonical_headword TEXT, homonym_checked INTEGER, status TEXT)"
        )
        conn.execute(
            "CREATE TABLE ulif_dictua_sections (id INTEGER PRIMARY KEY, entry_id INTEGER, kind TEXT, "
            "source_order INTEGER, payload_json TEXT)"
        )
        conn.execute("INSERT INTO ulif_dictua_entries VALUES (1, 'жю', 1, 'жю', 1, 'ok')")
        conn.execute("INSERT INTO ulif_dictua_sections VALUES (1, 1, 'paradigm', 0, ?)", (json.dumps({"rows": rows}),))
    prep = record(105, "мзо", "prep", [form("мзо", "prep", "мзо", source="none")])
    pronoun = record(
        106,
        "жю",
        "noun",
        [
            form("зебе", "noun:anim:s:v_rod:pron:pers:1", stressed("зебе", 3)),
            form("зебе", "noun:anim:s:v_zna:pron:pers:1", stressed("зебе", 3)),
            form("зебі", "noun:anim:s:v_dav:pron:pers:1", stressed("зебі", 3)),
        ],
    )
    frame = {
        "id": "W-204",
        "kind": "formula",
        "text": "Мзо зебе!",
        "parts": [{"form": "Мзо", "word": "W-105"}, {"form": "зебе", "word": "W-106"}],
        "gloss_en": "synthetic-i-have",
    }
    with Sources(sources_db=db, vesum_db=synthetic_vesum) as api:
        entry = api.ulif_entries(["жю"]).raw["жю"][0]
        pronoun["ulif"] = {"source": "ulif", "key": ["жю", 1], "row_sha256": row_digest(entry)}
        store = {"words": [prep, pronoun, frame]}
        cases = [
            (
                {"W-204"},
                [unit("Мзо зебе!", "record_print", tab="slovnyk", block="core_W-204"), unit("мзо зебе", block=1)],
                [
                    ("Мзо", "W-204", "мзо"),
                    ("зебе", "W-204", stressed("зебе", 1)),
                    ("мзо", "W-204", "мзо"),
                    ("зебе", "W-204", stressed("зебе", 1)),
                ],
            ),
            (
                {"W-105", "W-106"},
                [unit("мзо зебе"), unit("зебе", block=1), unit("мзо, зебе", block=2)],
                [
                    ("мзо", "W-105", "мзо"),
                    ("зебе", "W-106", stressed("зебе", 1)),
                    ("зебе", "W-106", stressed("зебе", 3)),
                    ("мзо", "W-105", "мзо"),
                    ("зебе", "W-106", stressed("зебе", 3)),
                ],
            ),
        ]
        for ids, units, expected in cases:
            stream = resolve(document(*units), Allowlist.from_store(store, ids, words_lock="a" * 64), api)
            assert stream.failures == [] and stream.open_tokens() == []
            printed = [(t["token"], t["selected"]["record"], t["selected"]["stressed"]) for t in stream.tokens]
            assert printed == expected

        lexical = Allowlist.from_store(store, {"W-105", "W-106"}, words_lock="a" * 64)
        held = resolve(document(unit("мзо зебі")), lexical, api)
        assert [(f["token"], f["code"]) for f in held.failures] == [("зебі", codes.PENDING_STRESS)]

        pronoun["ulif"] = {**pronoun["ulif"], "row_sha256": "0" * 64}
        stale = Allowlist.from_store(store, {"W-105", "W-106"}, words_lock="a" * 64)
        with pytest.raises(ResolverError) as error:
            resolve(document(unit("мзо зебе")), stale, api)
        assert error.value.code == codes.SOURCE_UNAVAILABLE


def test_about_display_term_attested_and_glossed_prints_without_record(sources):
    """Defect class: an about lesson's VESUM-attested, English-glossed Ukrainian example fails
    lemma_outside_state for want of a word-store record (writer contract §2a)."""
    doc = document(
        unit("The word "),
        unit("Глорт", "quoted_term"),
        unit(" — a thing, and "),
        unit("глорт-трямс", "quoted_term"),
        unit(" — a compound; the ending "),
        unit("-орт", "quoted_term"),
        unit(" closes "),
        unit("глорт", "quoted_term"),
        unit("."),
    )
    stream = resolve(doc, allowlist([BZYUK], display_terms=True), sources)
    shown = [token for token in stream.tokens if token["role"] == "quoted_term"]
    assert [token["class"] for token in shown] == [codes.skipped(codes.ABOUT_DISPLAY)] * 4
    assert stream.failures == []
    assert all(token["selected"] is None and token["candidates"] == [] for token in shown)
    # Lessons of every other kind keep the allowlist rule, digest included.
    plain = resolve(doc, allowlist([BZYUK]), sources)
    assert {failure["code"] for failure in plain.failures} == {codes.LEMMA_OUTSIDE_STATE}
    assert allowlist([BZYUK], display_terms=True).sha256 != allowlist([BZYUK]).sha256


def test_about_display_term_unattested_or_unglossed_fails_closed(sources):
    """Defect class: an about lesson prints Ukrainian that VESUM does not attest (a word, or an affix no
    attested quoted word contains) or that no English in its sentence glosses."""
    doc = document(
        unit("The word "),
        unit("бзяклик", "quoted_term"),
        unit(" — invented; its part "),
        unit("-зяк", "quoted_term"),
        unit(" — invented too."),
        unit("глорт", "quoted_term", block=1),
        unit("!", block=1),
    )
    stream = resolve(doc, allowlist([BZYUK], display_terms=True), sources)
    assert [(failure["token"], failure["code"]) for failure in stream.failures] == [
        ("бзяклик", codes.DISPLAY_UNATTESTED),
        ("зяк", codes.DISPLAY_UNATTESTED),
        ("глорт", codes.DISPLAY_UNGLOSSED),
    ]
    assert "бзяклик: none" in stream.failures[0]["message"]
    # A failing term never wears the skipped surface that the inventory gate and observed index skip unread.
    assert all(token["surface"] != codes.SKIPPED for token in stream.tokens if token["class"] in codes.FAILURE_CLASSES)
