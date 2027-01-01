"""Verbs whose present is wrong in ULIF (``verb_overrides``), accusative-singular noun exceptions, and sentence-level
stress checks (#13883). The trie has the same wrong verb marks, so it stands in for ULIF for verb tests; noun and
sentence tests use the captured read-only ULIF/VESUM snapshot in ``tests/fixtures/stress/sentence-stress.json``."""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.lexicon import teacher_deck_shard
from scripts.verification import stress, ulif_stress
from scripts.wiki import sources_db


def _analysis(row: str) -> dict[str, str]:
    lemma, tags = row.split()
    return {"lemma": lemma, "tags": tags, "pos": tags.split(":")[0]}


def _stressed(monkeypatch: pytest.MonkeyPatch, form: str, *analyses: str, lemma: str | None = None) -> list[str]:
    """All readings of ``form``; an analysis is «lemma tags»."""
    rows = [_analysis(a) for a in analyses]
    monkeypatch.setattr(stress, "_vesum_lookup", lambda word: rows if word == form.lower() else [])
    result = stress.verify_stress(form, lemma=lemma)
    assert result["status"] == "ok", result
    return [match["stressed_form"] for match in result["matches"]]


@pytest.mark.parametrize(
    ("right", "analyses"),
    [
        ("висува́ється", ["висуватися verb:rev:imperf:pres:s:3"]),
        ("Засува́ється", ["засуватися verb:rev:imperf:pres:s:3"]),
        ("зава́литься", ["завалитися verb:rev:perf:inf:short", "завалитися verb:rev:perf:futr:s:3"]),
        ("зачи́няться", ["зачинитися verb:rev:perf:futr:p:3"]),
        ("у́чать", ["учити verb:imperf:pres:p:3"]),
        ("те́рпиться", ["терпітися verb:rev:imperf:pres:s:3"]),
        ("ко́тять", ["котити verb:imperf:pres:p:3"]),
    ],
)
def test_wrong_ulif_present_is_corrected(right: str, analyses: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: the checker repeats a wrong ULIF table («вису́вається», «завали́ться», «котя́ть»)."""
    assert _stressed(monkeypatch, right.replace("\u0301", ""), *analyses) == [right]


@pytest.mark.parametrize(
    ("right", "analysis"),
    [
        ("висува́юся", "висуватися verb:rev:imperf:pres:s:1"),
        ("висува́йся", "висуватися verb:rev:imperf:impr:s:2"),
        ("висува́ючись", "висуваючись advp:rev:imperf"),
        ("псую́ся", "псуватися verb:rev:imperf:pres:s:1"),
        ("псуємо́ся", "псуватися verb:rev:imperf:pres:p:1"),
        ("ви́користалася", "використатися verb:rev:perf:past:f"),
        ("повзува́ймося", "повзуватися verb:rev:perf:impr:p:1"),
        ("вкоро́чуючись", "вкорочуючись advp:rev:imperf"),
        ("збо́втавшись", "збовтавшись advp:rev:perf"),
        ("ВИСУВА́ЮЧИСЬ", "висуваючись advp:rev:imperf"),
    ],
)
def test_correction_reaches_the_other_forms(right: str, analysis: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: only the listed person is corrected, and the forms beside it keep the wrong mark."""
    assert _stressed(monkeypatch, right.replace("\u0301", ""), analysis) == [right]


@pytest.mark.parametrize(
    ("right", "analysis", "lemma"),
    [
        ("завалю́ся", "завалитися verb:rev:perf:futr:s:1", None),
        ("криви́тиметься", "кривитися verb:rev:imperf:futr:s:3", None),
        ("зачиня́ться", "зачинятися verb:rev:imperf:inf:short", "зачинятися"),
    ],
)
def test_correction_stays_within_its_forms(
    right: str, analysis: str, lemma: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect: a correction spreads to a form of the verb, or to another verb, whose stress was right."""
    assert _stressed(monkeypatch, right.replace("\u0301", ""), analysis, lemma=lemma) == [right]


def test_short_infinitive_of_another_verb_keeps_its_reading(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: зачи́няться (зачинитися) also stands for зачиня́ться (зачинятися), and one reading passes as the only."""
    rows = [_analysis("зачинитися verb:rev:perf:futr:p:3"), _analysis("зачинятися verb:rev:imperf:inf:short")]
    monkeypatch.setattr(stress, "_vesum_lookup", lambda word: rows)
    result = stress.verify_stress("зачиняться")
    assert result["status"] == "ambiguous"
    assert {m["stressed_form"] for m in result["matches"]} == {"зачи́няться", "зачиня́ться"}


def test_form_that_ulif_has_right_is_not_called_corrected(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: the checker says that ULIF has another stress where ULIF has the same one (гною́)."""
    monkeypatch.setattr(stress, "_vesum_lookup", lambda word: [_analysis("гноїти verb:imperf:pres:s:1")])
    assert "override" not in {match["source"] for match in stress.verify_stress("гною")["matches"]}


@pytest.mark.parametrize(
    ("form", "analysis", "source"),
    [
        ("висува́ється", "висуватися verb:rev:imperf:pres:s:3", "СУМ-20"),
        ("зава́лишся", "завалитися verb:rev:perf:futr:s:2", "inferred from СУМ-20"),
    ],
)
def test_teacher_deck_names_the_source_of_a_correction(
    form: str, analysis: str, source: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect: the teacher deck names ULIF for a stress that corrects ULIF, or СУМ-20 for one that it does not print."""
    row = _analysis(analysis)
    monkeypatch.setattr(ulif_stress, "ulif_stress_rows", lambda form: [])
    analyzer = SimpleNamespace(analyses=lambda form: [row])
    monkeypatch.setattr(teacher_deck_shard, "_stress_payload", lambda entry, verifier: entry["enrichment"]["stress"])
    payload = teacher_deck_shard._ulif_flashcard_stress(form.replace("\u0301", ""), analyzer, None)
    assert payload == {"form": form, "source": source}


def test_corrected_reading_says_so(monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: a corrected stress passes for a reading of ULIF and is quoted as one."""
    _stressed(monkeypatch, "висувається", "висуватися verb:rev:imperf:pres:s:3")
    result = stress.verify_stress("висувається")
    (match,) = result["matches"]
    assert (match["source"], match["evidence"][0]["corrects"]) == ("override", "ULIF")
    assert "а́єшся" in match["evidence"][0]["source"]
    assert "ULIF has another stress" in stress.stress_call_summary(result)


def test_every_entry_corrects_its_own_form() -> None:
    """Defect: a slip in an entry (the wrong verb, no mark, two marks) makes it correct nothing, without a word."""
    trie = stress._load_trie()
    idle = []
    for lemma, entry in stress._load_override_data()["verb_overrides"].items():
        form, marks = stress._stress_positions_in_marked_string(entry["form"])
        analysis = {"lemma": lemma, "pos": "verb", "tags": "verb:perf:futr:s:2"}
        same_verb = form[:2] == lemma[:2] and form.endswith("ся") == lemma.endswith("ся") and form in trie
        if not (
            same_verb
            and (entry.get("source") or entry.get("inferred"))
            and [stress._corrected_vowel(form, analysis, entry)] == marks
        ):
            idle.append(lemma)
    assert not idle


def test_mapped_table_answers_as_a_copied_one() -> None:
    """Defect: the mapped table reads other stress marks than the file holds."""
    import marisa_trie

    copied = marisa_trie.BytesTrie()
    copied.load(str(stress._trie_path()))
    mapped = stress._load_trie()
    assert len(mapped) == len(copied)
    # Every word in «зам», words with several stresses and with one, and an unknown word.
    words = [*copied.keys("зам"), "мука", "воно", "розбір", "нісенітнийко"]
    assert len(words) > 100
    assert [stress._trie_value(mapped, word) for word in words] == [stress._trie_value(copied, word) for word in words]
    assert stress._trie_value(mapped, "замок") and stress._trie_value(mapped, "нісенітнийко") is None


@pytest.mark.skipif(not Path("/proc/self/maps").exists(), reason="needs the Linux list of mapped files")
def test_table_is_mapped_not_copied() -> None:
    """Defect: every sources server holds its own 12 MB copy of the stress table."""
    stress._load_trie()
    assert str(stress._trie_path()) in Path("/proc/self/maps").read_text(encoding="utf-8")


@pytest.mark.parametrize("damage", ["missing", "empty", "foreign", "cut"])
def test_unusable_table_is_an_error_not_a_miss(damage: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Defect: a missing or damaged table passes for one that knows no word."""
    path = tmp_path / "stress.trie"
    whole = stress._trie_path().read_bytes()
    content = {"empty": b"", "foreign": b"x" * 5000, "cut": whole[:-100]}.get(damage)
    if content is not None:
        path.write_bytes(content)
    monkeypatch.setattr(stress, "_trie_path", lambda: path)
    with pytest.raises(FileNotFoundError if damage == "missing" else RuntimeError):
        stress._load_trie()


@pytest.fixture
def sentence_stress_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Read-only SQLite ULIF/orthography/VESUM snapshot for noun-exception and sentence-stress tests."""
    capture = json.loads((Path(__file__).parent / "fixtures/stress/sentence-stress.json").read_text(encoding="utf-8"))
    path = tmp_path / "sentence-stress.sqlite"
    with sqlite3.connect(path) as conn:
        for table, rows in (
            ("ulif_forms_build", [capture["build"]]),
            ("ulif_dictua_entries", capture["entries"]),
            ("ulif_forms", capture["forms"]),
            ("slovnyk_me_entries", capture["orthography"]),
        ):
            columns = list(rows[0])
            conn.execute(f"CREATE TABLE {table} ({','.join(columns)})")
            conn.executemany(
                f"INSERT INTO {table} VALUES ({','.join('?' for _ in columns)})",
                [[row[column] for column in columns] for row in rows],
            )
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    monkeypatch.setenv("LU_SOURCES_DB", str(path))
    monkeypatch.setattr(
        stress,
        "_vesum_lookup",
        lambda form: [dict(row) for row in capture["vesum"].get(form.lower(), [])],
    )
    try:
        with sources_db.using_connection(conn):
            yield conn
    finally:
        conn.close()


def test_voda_accusative_override_replaces_wrong_ulif_form_without_mutating_db(sentence_stress_db) -> None:
    """Defect: verify_stress repeats ULIF's wrong accusative singular 'воду́' instead of sourced 'во́ду' (#13883)."""
    ok_res = stress.verify_stress("во́ду")
    assert ok_res["status"] == "ok"
    assert ok_res["stress_source"] == "override"
    (match,) = ok_res["matches"]
    assert match["stressed_form"] == "во́ду"
    assert match["input_mismatch"] is False
    assert any(src.get("corrects") == "ULIF" for src in match["evidence"])
    assert stress.spoken_stressed_form(match) == "во́ду"

    wrong_res = stress.verify_stress("воду́")
    assert wrong_res["matches"][0]["input_mismatch"] is True
    assert "ULIF has another stress" in stress.stress_call_summary(wrong_res)

    # Underlying ULIF row stays untouched (not silently edited).
    raw = sentence_stress_db.execute(
        "SELECT form_stressed FROM ulif_forms WHERE entry_key = 'вода#1' AND form_unstressed = 'воду'"
    ).fetchone()
    assert raw["form_stressed"] == "воду́"


def test_scoped_override_respects_bound_homonym_and_fails_closed_when_unmatched(sentence_stress_db) -> None:
    """Defect: scoped_overrides fire for a nonexistent bound ULIF homonym instead of failing closed (#13883 AC-02)."""
    bound = stress.verify_stress("воду", lemma="вода", tags="noun:inanim:f:v_zna", homonym=1)
    assert bound["status"] == "ok"
    assert bound["stress_source"] == "override"
    assert bound["matches"][0]["stressed_form"] == "во́ду"

    unmatched = stress.verify_stress("воду", lemma="вода", tags="noun:inanim:f:v_zna", homonym=99)
    assert unmatched["status"] == "pending"
    assert unmatched["stress_source"] == "pending"
    assert unmatched["matches"] == []


@pytest.mark.parametrize(
    ("bare", "first", "second"),
    [
        ("весну", "ве́сну", "весну́"),
        ("зиму", "зи́му", "зиму́"),
    ],
)
def test_dual_authority_accusative_nouns_accept_both_stresses(
    sentence_stress_db, bare: str, first: str, second: str
) -> None:
    """Defect: accusative singular nouns with two attested Ukrainian stresses reject one valid authority (#13883)."""
    res = stress.verify_stress(bare)
    assert res["status"] == "ok"
    assert res["stress_source"] == "override"
    (match,) = res["matches"]
    assert match["dual_stress"] is True
    assert set(match["variants"]) == {first, second}
    assert stress.spoken_stressed_form(match) is None
    assert stress.verify_stress(first)["matches"][0]["input_mismatch"] is False
    assert stress.verify_stress(second)["matches"][0]["input_mismatch"] is False


def test_tsinu_keeps_single_general_accusative_stress_from_ulif(sentence_stress_db) -> None:
    """Defect: fixed-idiom 'ці́ну' widens general accusative 'ціну́' to dual stress and drops its spoken form (F1)."""
    res = stress.verify_stress("ціну́")
    assert res["status"] == "ok"
    assert res["stress_source"] == "ulif"
    (match,) = res["matches"]
    assert match["stressed_form"] == "ціну́"
    assert match["input_mismatch"] is False
    assert stress.spoken_stressed_form(match) == "ціну́"
    assert stress.verify_stress("ці́ну")["matches"][0]["input_mismatch"] is True


@pytest.mark.parametrize(
    ("sentence", "wrong_word", "expected"),
    [
        ("У мене́ є брат.", "мене́", ["ме́не"]),
        ("Приї́дь до мене́ за́втра.", "мене́", ["ме́не"]),
        ("А у тебе́ є сестра́?", "тебе́", ["те́бе"]),
        ("Він подиви́вся на себе́.", "себе́", ["се́бе"]),
        ("Він пройшо́в повз мене́.", "мене́", ["ме́не"]),
        ("У Тебе́ є кни́га?", "Тебе́", ["Те́бе"]),
        ("У ме́не́ є кіт.", "ме́не́", ["ме́не"]),
    ],
)
def test_sentence_stress_flags_wrong_pronoun_stress_after_preposition(
    sentence: str, wrong_word: str, expected: list[str]
) -> None:
    """Defect: pronoun stress that fails to shift after a preposition (у тебе́, у мене́, до мене́) slips past."""
    findings = stress.check_sentence_stress(sentence)
    assert len(findings) == 1
    assert findings[0]["rule"] == "pronoun_after_preposition"
    assert findings[0]["word"] == wrong_word
    assert findings[0]["expected"] == expected


@pytest.mark.parametrize(
    "sentence",
    [
        "У ме́не є брат.",
        "Приї́дь до ме́не за́втра.",
        "А у те́бе є сестра́?",
        "А в те́бе є кни́га?",
        "Він подиви́вся на се́бе.",
        "Мене́ зва́ти Оле́на.",
        "Я ба́чу тебе́.",
        "У тебе є сестра?",
        "О, тебе́ вже кли́чуть.",
        "Це ко́ло мене́ ціка́вить.",
        "Голова́ ра́ди мене́ запроси́в.",
        "Ця по́за мене́ диву́є.",
    ],
)
def test_sentence_stress_accepts_valid_pronoun_sentences(sentence: str) -> None:
    """Defect: valid pronoun stress with or without a preposition raises a false alarm."""
    assert stress.check_sentence_stress(sentence) == []


@pytest.mark.parametrize(
    ("sentence", "wrong_word", "expected"),
    [
        ("У ме́не два брати́.", "брати́", ["бра́ти"]),
        ("У ме́не три брати́.", "брати́", ["бра́ти"]),
        ("У ме́не чоти́ри брати́.", "брати́", ["бра́ти"]),
        ("У ме́не два ста́рші брати́.", "брати́", ["бра́ти"]),
        ("У ме́не два-три брати́.", "брати́", ["бра́ти"]),
        ("У ме́не дві се́стри.", "се́стри", ["сестри́"]),
        ("У кімна́ті два ві́кна.", "ві́кна", ["вікна́"]),
        ("Скажи́ два слова́.", "слова́", ["сло́ва"]),
        ("У цьо́му сло́ві два склади́.", "склади́", ["скла́ди"]),
    ],
)
def test_sentence_stress_flags_wrong_noun_stress_after_numeral(
    sentence_stress_db, sentence: str, wrong_word: str, expected: list[str]
) -> None:
    """Defect: noun stress that fails to shift after два/дві/три/чотири (два брати́, дві се́стри) slips past."""
    findings = stress.check_sentence_stress(sentence)
    assert len(findings) == 1
    assert findings[0]["rule"] == "noun_after_numeral"
    assert findings[0]["word"] == wrong_word
    assert findings[0]["expected"] == expected


@pytest.mark.parametrize(
    "sentence",
    [
        "У ме́не два бра́ти.",
        "У ме́не три бра́ти.",
        "У ме́не чоти́ри бра́ти.",
        "У ме́не два мої́ бра́ти.",
        "У ме́не дві сестри́.",
        "У кімна́ті два вікна́.",
        "Скажи́ два сло́ва.",
        "У цьо́му сло́ві два скла́ди.",
        "У ме́не два ко́льори.",
        "У ме́не два кольори́.",
        "У ме́не два брати.",
        "Їх було́ два: брати́ пішли́.",
        "У ме́не дві ді́ти.",
        "У не́ї два імена́.",
    ],
)
def test_sentence_stress_accepts_valid_numeral_sentences(sentence_stress_db, sentence: str) -> None:
    """Defect: valid noun stress after два/дві/три/чотири, punctuation boundary, or suppletive plural false-alarms."""
    assert stress.check_sentence_stress(sentence) == []


def test_sentence_stress_without_sources_db_still_checks_pronouns_and_does_not_crash() -> None:
    """Defect: missing Sources DB crashes check_sentence_stress instead of checking pronouns and failing closed."""
    assert stress.check_sentence_stress("У ме́не два брати́.") == []
    findings = stress.check_sentence_stress("У тебе́ два брати́.")
    assert len(findings) == 1
    assert findings[0]["rule"] == "pronoun_after_preposition"
    assert findings[0]["expected"] == ["те́бе"]


def test_verify_stress_batch_uses_mapped_ulif_labels_and_guarded_same_lemma_join(
    sentence_stress_db, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defect: verify_stress and verify_stresses fall back to trie on biaspectual verbs, 'два'-type numerals, and adjective vocatives (#13883 AC-03)."""
    # Build a writable copy with the newly mapped labels and an adjective missing v_kly.
    db_path = Path(sentence_stress_db.execute("PRAGMA database_list").fetchone()[2])
    with sqlite3.connect(db_path) as rw:
        entry_cols = [r[1] for r in rw.execute("PRAGMA table_info(ulif_dictua_entries)")]
        form_cols = [r[1] for r in rw.execute("PRAGMA table_info(ulif_forms)")]
        new_entries = [
            {
                "id": 930001,
                "normalized_query": "абонувати",
                "homonym_index": 1,
                "canonical_headword": "абонува́ти",
                "grammatical_label": "дієслово недоконаного і доконаного виду",
                "sense_gloss": "",
                "homonym_checked": 1,
                "status": "ok",
                "retrieved_at": "2026-12-26",
            },
            {
                "id": 930002,
                "normalized_query": "обидва",
                "homonym_index": 1,
                "canonical_headword": "оби́два",
                "grammatical_label": 'числівник типу "два"',
                "sense_gloss": "",
                "homonym_checked": 1,
                "status": "ok",
                "retrieved_at": "2026-12-26",
            },
            {
                "id": 930003,
                "normalized_query": "новий",
                "homonym_index": 1,
                "canonical_headword": "нови́й",
                "grammatical_label": "прикметник",
                "sense_gloss": "",
                "homonym_checked": 1,
                "status": "ok",
                "retrieved_at": "2026-12-26",
            },
        ]
        for entry in new_entries:
            rw.execute(
                f"INSERT INTO ulif_dictua_entries ({','.join(entry_cols)}) VALUES ({','.join('?' for _ in entry_cols)})",
                [entry.get(c, "") for c in entry_cols],
            )
        new_forms = [
            {
                "id": 930011,
                "entry_id": 930001,
                "entry_key": "абонувати#1",
                "form_unstressed": "абонувати",
                "form_stressed": "абонува́ти",
                "stress_vowel_indices": "[6]",
                "grammatical_tags": '["inf"]',
                "unmapped_labels": "[]",
                "variant_order": 1,
                "preposition": "",
                "marked_asterisk": 0,
                "is_lemma": 0,
                "is_invariable": 0,
                "dual_stress_flag": 0,
                "pedagogical_stressed_form": "абонува́ти",
                "source_page_sha256": "p1",
                "parser_version": "ulif-forms-v4",
                "source_entry_fingerprint": "f1",
            },
            {
                "id": 930012,
                "entry_id": 930002,
                "entry_key": "обидва#1",
                "form_unstressed": "обидва",
                "form_stressed": "оби́два",
                "stress_vowel_indices": "[2]",
                "grammatical_tags": '["v_naz", "m"]',
                "unmapped_labels": "[]",
                "variant_order": 1,
                "preposition": "",
                "marked_asterisk": 0,
                "is_lemma": 0,
                "is_invariable": 0,
                "dual_stress_flag": 0,
                "pedagogical_stressed_form": "оби́два",
                "source_page_sha256": "p2",
                "parser_version": "ulif-forms-v4",
                "source_entry_fingerprint": "f2",
            },
            {
                "id": 930013,
                "entry_id": 930003,
                "entry_key": "новий#1",
                "form_unstressed": "нова",
                "form_stressed": "нова́",
                "stress_vowel_indices": "[3]",
                "grammatical_tags": '["v_naz", "s", "f"]',
                "unmapped_labels": "[]",
                "variant_order": 1,
                "preposition": "",
                "marked_asterisk": 0,
                "is_lemma": 0,
                "is_invariable": 0,
                "dual_stress_flag": 0,
                "pedagogical_stressed_form": "нова́",
                "source_page_sha256": "p3",
                "parser_version": "ulif-forms-v4",
                "source_entry_fingerprint": "f3",
            },
        ]
        for form in new_forms:
            rw.execute(
                f"INSERT INTO ulif_forms ({','.join(form_cols)}) VALUES ({','.join('?' for _ in form_cols)})",
                [form[c] for c in form_cols],
            )
    vesum_map = {
        "абонувати": [
            {"lemma": "абонувати", "pos": "verb", "tags": "verb:imperf:inf"},
            {"lemma": "абонувати", "pos": "verb", "tags": "verb:perf:inf"},
        ],
        "обидва": [
            {"lemma": "обидва", "pos": "numr", "tags": "numr:p:v_naz"},
            {"lemma": "обидва", "pos": "numr", "tags": "numr:p:v_zna"},
        ],
        "нова": [
            {"lemma": "новий", "pos": "adj", "tags": "adj:f:v_naz:compb"},
            {"lemma": "новий", "pos": "adj", "tags": "adj:f:v_kly:compb"},
        ],
    }
    monkeypatch.setattr(stress, "_vesum_lookup", lambda form: [dict(v) for v in vesum_map.get(form.lower(), [])])

    batch = stress.verify_stresses(["абонувати", "обидва", "нова"])
    assert [(w["status"], w["source"], w["readings"][0]["stressed_form"]) for w in batch["words"]] == [
        ("ok", "ulif", "абонува́ти"),
        ("ok", "ulif", "оби́два"),
        ("ok", "ulif", "нова́"),
    ]
    # Caller passing explicit plural numeral tags must also resolve via ULIF.
    obydva_ctx = stress.verify_stress("обидва", lemma="обидва", tags="numr:p:v_naz")
    assert obydva_ctx["status"] == "ok" and obydva_ctx["stress_source"] == "ulif"


def _without_paragraph(entries: list[dict]) -> list[str]:
    """Forms whose reading names the Правопис without a paragraph or without the words printed there."""
    return [
        entry["form"]
        for entry in entries
        for source in entry["sources"]
        if re.search(r"\bправопис\b", source["dictionary"].casefold())
        and not (re.search(r"§ \d+", source["dictionary"]) and entry["stressed_form"] in source.get("evidence", ""))
    ]


def test_override_from_the_orthography_names_its_paragraph() -> None:
    """Fault: a stress is settled by «Правопис 2019» and nobody can look up where it is printed."""
    entries = stress._load_override_data()["scoped_overrides"]
    assert _without_paragraph(entries) == []
    (namy,) = [entry for entry in entries if entry["form"] == "нами"]
    (source,) = namy["sources"]
    unplaced = ("Український правопис (Наукова думка, 2019)", "Український правопис, 2019", "Правопис")
    for broken in (*({"dictionary": name} for name in unplaced), {"evidence": "Ор."}):
        assert _without_paragraph([{**namy, "sources": [{**source, **broken}]}]) == ["нами"]
    assert all(entry["sources"] for entry in entries)


@pytest.mark.parametrize(
    ("form", "analyses", "expected"),
    [
        ("нами", ["ми noun:anim:p:v_oru:pron:pers:1"], "на́ми"),
        ("вами", ["ви noun:anim:p:v_oru:pron:pers:2"], "ва́ми"),
        ("нею", ["вона noun:unanim:f:v_oru:pron:pers:3"], "не́ю"),
        ("ними", ["вони noun:unanim:p:v_oru:pron:pers:3"], "ни́ми"),
        ("ньому", ["він noun:unanim:m:v_mis:pron:pers:3"], "ньо́му"),
        ("ньому", ["воно noun:unanim:n:v_mis:pron:pers:3"], "ньо́му"),
        ("ніким", ["ніхто noun:anim:m:v_oru:pron:neg"], "ніки́м"),
    ],
)
def test_pronoun_forms_that_only_the_orthography_prints(monkeypatch, form, analyses, expected) -> None:
    """Fault: a pronoun whose ULIF article is empty stays without stress, or has it from the trie only."""
    monkeypatch.setattr(stress, "_vesum_lookup", lambda word: [_analysis(a) for a in analyses])
    result = stress.verify_stress(form)
    assert [(m["stressed_form"], m["source"]) for m in result["matches"]] == [(expected, "override")]
