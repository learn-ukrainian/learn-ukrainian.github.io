"""Unit tests for scripts/research/slovko/validate.py (#14177 AC-01, AC-04)."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest

from scripts.research.slovko import validate as mod


def _make_sample_zip(path: Path, *, corrupt_sha: bool = False) -> Path:
    xml_text = """<?xml version="1.0" encoding="UTF-8"?>
<LexicalResource xmlns:dc="https://globalwordnet.github.io/schemas/dc/">
  <Lexicon id="slovko" label="Slovko Test" language="uk" version="2026-12-15" license="urn:slovko:license:unassigned">
    <LexicalEntry id="e1">
      <Lemma writtenForm="новий" partOfSpeech="a" />
      <Sense id="s1" synset="syn1" dc:identifier="i1" dc:description="Який недавно виник." dc:source="https://sum11.wdbk.org/1">
        <SenseRelation target="s2" relType="other" dc:type="near_synonym" />
        <Example language="uk" dc:type="attested" dc:source="https://sum11.wdbk.org/1">Це новий будинок у селі.</Example>
      </Sense>
    </LexicalEntry>
    <LexicalEntry id="e2">
      <Lemma writtenForm="свіжий" partOfSpeech="a" />
      <Sense id="s2" synset="syn1" dc:identifier="i2" dc:description="Нещодавно виготовлений." dc:source="https://sum20ua.com/2" />
    </LexicalEntry>
    <LexicalEntry id="e3">
      <Lemma writtenForm="високий" partOfSpeech="a" />
      <Sense id="s3" synset="syn2" dc:identifier="i3" />
    </LexicalEntry>
    <Synset id="syn1" partOfSpeech="a" members="s1 s2">
      <Definition language="uk">Синсет нове.</Definition>
    </Synset>
    <Synset id="syn2" partOfSpeech="a" members="s3">
      <Definition language="uk">Визначення з синсету.</Definition>
    </Synset>
    <Synset id="syn_empty" partOfSpeech="n">
      <Definition language="uk">Поняття без леми.</Definition>
    </Synset>
  </Lexicon>
</LexicalResource>
""".encode()

    concept_lines = [
        json.dumps(
            {
                "id": "syn1",
                "dictionary_entries": [
                    {"source": "ulif", "lemma": "новий", "headword": "нови\u0301й 1"},
                    {"source": "sum", "lemma": "новий", "headword": "НО\u0301ВИЙ"},
                    {"source": "vesum", "lemma": "новий", "headword": "новий"},
                ],
            },
            ensure_ascii=False,
        ),
        json.dumps({"id": "syn2", "dictionary_entries": []}, ensure_ascii=False),
    ]
    concepts_bytes = ("\n".join(concept_lines) + "\n").encode("utf-8")
    release_bytes = json.dumps(
        {
            "exported_at": "2026-12-15T20:46:07Z",
            "expert_gold": False,
            "data_license": {"identifier": "CC-BY-4.0", "status": "proposed", "scope": "slovko_original_contributions"},
        }
    ).encode("utf-8")

    xml_sha = hashlib.sha256(xml_text).hexdigest()
    concepts_sha = hashlib.sha256(concepts_bytes).hexdigest()
    if corrupt_sha:
        xml_sha = "0" * 64
    sums_text = f"{xml_sha}  slovko.xml\n{concepts_sha}  concepts.jsonl\n".encode()

    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("slovko.xml", xml_text)
        zf.writestr("concepts.jsonl", concepts_bytes)
        zf.writestr("release.json", release_bytes)
        zf.writestr("SHA256SUMS", sums_text)
    return path


def test_parse_slovko_zip_extracts_senses_stress_and_empty_synsets(tmp_path: Path) -> None:
    """Defect class: dropped senses, lost dict_stress headwords, or miscounted lemma-less synsets."""
    zp = _make_sample_zip(tmp_path / "slovko.zip")
    verified = mod.verify_zip_sha256sums(zp)
    assert set(verified) == {"slovko.xml", "concepts.jsonl"}

    senses, meta = mod.parse_slovko_zip(zp)
    assert meta["entries_count"] == 3
    assert meta["synsets_count"] == 3
    assert meta["lemma_less_synsets_count"] == 1
    assert meta["senses_count"] == 3
    assert meta["expert_gold"] is False

    s1 = next(s for s in senses if s["sense_id"] == "s1")
    assert s1["lemma"] == "новий"
    assert s1["pos"] == "a"
    assert s1["sense_source"] == "https://sum11.wdbk.org/1"
    assert s1["synset_synonyms"] == ["свіжий"]
    assert s1["relations"][0]["target_lemma"] == "свіжий"
    assert s1["dict_stress"] == {"ulif": ["нови\u0301й 1"], "sum": ["НО\u0301ВИЙ"]}
    assert len(s1["examples"]) == 1

    # Fallback to Synset <Definition> when sense has no dc:description
    s3 = next(s for s in senses if s["sense_id"] == "s3")
    assert s3["definition"] == "Визначення з синсету."


def test_verify_zip_sha256sums_rejects_corrupt_member(tmp_path: Path) -> None:
    """Defect class: silently accepting a tampered or truncated archive."""
    zp = _make_sample_zip(tmp_path / "bad.zip", corrupt_sha=True)
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        mod.verify_zip_sha256sums(zp)


def test_evaluate_vesum_check_flags_missing_pos_and_multiword() -> None:
    """Defect class: false negatives on missing/wrong-POS lemmas or broken multi-word handling."""
    flags, ev = mod.evaluate_vesum_check("абвгґ", "n", [])
    assert flags == ["vesum_missing"]
    assert ev["vesum_found"] is False

    flags, ev = mod.evaluate_vesum_check("бігти", "n", [{"lemma": "бігти", "pos": "verb", "tags": "verb:imperf:inf"}])
    assert flags == ["vesum_pos_mismatch"]
    assert ev["vesum_pos_set"] == ["verb"]

    flags, _ = mod.evaluate_vesum_check("бігти", "v", [{"lemma": "бігти", "pos": "verb", "tags": "verb:imperf:inf"}])
    assert flags == []

    flags, ev = mod.evaluate_vesum_check(
        "нова невідомафраза",
        "n",
        [],
        token_matches={"нова": [{"lemma": "новий", "pos": "adj"}], "невідомафраза": []},
    )
    assert flags == ["vesum_multiword_missing_token"]
    assert ev["missing_tokens"] == ["невідомафраза"]

    flags, _ = mod.evaluate_vesum_check(
        "молекулярна генетика",
        "n",
        [],
        token_matches={
            "молекулярна": [{"lemma": "молекулярний", "pos": "adj"}],
            "генетика": [{"lemma": "генетика", "pos": "noun"}],
        },
    )
    assert flags == []


def test_evaluate_stress_check_distinguishes_match_mismatch_missing_and_monosyllable() -> None:
    """Defect class: homonym suffix breaking comparison or flagging monosyllables."""
    # Homonym suffix " 1" stripped; stress index 3 ('и' in 'новий') matches ULIF.
    ulif_ok = [
        {
            "form_unstressed": "новий",
            "form_stressed": "нови\u0301й",
            "stress_vowel_indices": "[3]",
            "grammatical_tags": '["adj"]',
            "is_lemma": 1,
        }
    ]
    flags, ev = mod.evaluate_stress_check("a", {"ulif": ["нови\u0301й 1"]}, ulif_ok)
    assert flags == []
    assert ev["checked"] is True
    assert ev["comparisons"][0]["status"] == "match"

    # Mismatch from sum headword
    flags, ev = mod.evaluate_stress_check("a", {"sum": ["НО\u0301ВИЙ"]}, ulif_ok)
    assert flags == ["stress_mismatch_vs_ulif"]
    assert ev["comparisons"][0]["headword_source"] == "sum"

    # ULIF missing
    flags, _ = mod.evaluate_stress_check("a", {"sum": ["НО\u0301ВИЙ"]}, [])
    assert flags == ["stress_ulif_not_found"]

    # Monosyllabic word skipped
    flags, ev = mod.evaluate_stress_check("n", {"sum": ["ді\u0301м"]}, [])
    assert flags == []
    assert ev["checked"] is False


def test_stress_vowel_indices_handles_cyrillic_y_short_in_nfc() -> None:
    """Defect class: NFD decomposition of 'й' into 'и'+U+0306 shifting stress indices by +1."""
    unstressed, idxs = mod.stress_vowel_indices("найкра\u0301щий")
    assert unstressed == "найкращий"
    assert idxs == [5]

    unstressed2, idxs2 = mod.stress_vowel_indices("військо\u0301ви\u0301й")
    assert unstressed2 == "військовий"
    assert idxs2 == [6, 8]


def test_compute_sum11_overlap_detects_copies_and_rejects_unrelated_text() -> None:
    """Defect class: missing copied СУМ-11 text or over-flagging unrelated definitions."""
    ov_exact = mod.compute_sum11_overlap(
        "Який недавно виник або який недавно створили.",
        "НОВИ́Й, а, е. 1. Який недавно виник або який недавно створили. Новий дім.",
        kind="definition",
    )
    assert ov_exact["matched"] is True
    assert ov_exact["exact_substring"] is True

    ov_ex = mod.compute_sum11_overlap(
        "Над селами, над нивами, Лугами та долинами Велика хмара йшла",
        "ВЕЛИ́КИЙ ... Над селами, над нивами, лугами та долинами велика хмара йшла (Глібов).",
        kind="example",
    )
    assert ov_ex["matched"] is True

    ov_diff = mod.compute_sum11_overlap(
        "Ссавець родини зайцевих із довгими вухами.",
        "Короткий проміжок часу між двома подіями в історії.",
        kind="definition",
    )
    assert ov_diff["matched"] is False


def test_lookup_ukrajinet_exact_rejects_substring_false_positives() -> None:
    """Defect class: LIKE substring matching falsely counting 'кітка' as coverage for 'кіт'."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE ukrajinet (synset_id TEXT, words TEXT, text TEXT, source TEXT)")
    conn.executemany(
        "INSERT INTO ukrajinet VALUES (?, ?, ?, ?)",
        [
            ("s1", json.dumps(["кітка", "киця"], ensure_ascii=False), "", "Ukrajinet"),
            ("s2", json.dumps(["кіт", "котик"], ensure_ascii=False), "", "Ukrajinet"),
        ],
    )
    hits = mod.lookup_ukrajinet_exact("кіт", conn)
    assert [h["synset_id"] for h in hits] == ["s2"]


def test_sample_ac01_lemmas_stratifies_deterministically() -> None:
    """Defect class: unbalanced CEFR/POS sample or duplicate lemmas in AC-01."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE puls_cefr (word TEXT, level TEXT, pos TEXT)")
    rows = []
    pos_labels = [("n", "іменник"), ("v", "дієслово (недок.)"), ("a", "прикметник"), ("r", "прислівник")]
    for lv in mod.CEFR_LEVELS:
        for code, label in pos_labels:
            for i in range(4):
                rows.append((f"слово{lv}{code}{i}", lv, label))
    conn.executemany("INSERT INTO puls_cefr VALUES (?, ?, ?)", rows)

    s1 = mod.sample_ac01_lemmas(conn, per_level_per_pos=2, seed=42)
    s2 = mod.sample_ac01_lemmas(conn, per_level_per_pos=2, seed=42)
    assert s1 == s2
    assert len(s1) == 40
    assert len({r["lemma"] for r in s1}) == 40
    for lv in mod.CEFR_LEVELS:
        assert sum(1 for r in s1 if r["level"] == lv) == 8


def test_select_example_rows_covers_rare_flag_classes_and_deduplicates() -> None:
    """Defect class: common flag class crowding out rare classes in the 30-row report sample."""
    findings = [
        {"sense_id": f"common-{i}", "flags": ["sum11_definition_text_match"]} for i in range(40)
    ] + [
        {"sense_id": "rare-1", "flags": ["stress_mismatch_vs_ulif"]},
        {"sense_id": "rare-2", "flags": ["vesum_pos_mismatch", "sum11_definition_text_match"]},
    ]
    sample = mod.select_example_rows(findings, limit=10)
    assert len(sample) == 10
    ids = {r["sense_id"] for r in sample}
    assert "rare-1" in ids
    assert "rare-2" in ids
    assert len(ids) == len(sample)


def test_render_markdown_report_labels_flags_as_suspicions() -> None:
    """Defect class: presenting automated suspicions as confirmed linguistic verdicts."""
    report = mod.render_markdown_report(
        release_meta={"lexicon_id": "slovko", "lexicon_version": "2026-12-15", "entries_count": 3, "synsets_count": 3, "lemma_less_synsets_count": 1, "expert_gold": False, "release_data_license": {"identifier": "CC-BY-4.0", "status": "proposed", "scope": "slovko_original_contributions"}},
        sha256_verified={"slovko.xml": "a" * 64, "concepts.jsonl": "b" * 64},
        validation_summary={
            "total_senses_checked": 3,
            "single_word_senses": 3,
            "multiword_senses": 0,
            "flagged_senses": 1,
            "clean_senses": 2,
            "stress_checked_senses": 1,
            "sum11_any_flag_senses": 1,
            "pos_counts": {"a": 3},
            "flag_counts": {"sum11_cited_definition": 1},
            "flag_counts_by_pos": {"a": {"sum11_cited_definition": 1}},
        },
        findings=[
            {
                "sense_id": "s1",
                "synset_id": "syn1",
                "lemma": "новий",
                "pos": "a",
                "is_multiword": False,
                "definition": "Який недавно виник.",
                "sense_source": "https://sum11.wdbk.org/1",
                "verdict_class": "suspicion",
                "flags": ["sum11_cited_definition"],
                "evidence": {"sum11_cited_definition": "https://sum11.wdbk.org/1"},
            }
        ],
        ac01_rows=[
            {
                "lemma": "новий",
                "level": "A1",
                "pos": "a",
                "in_slovko": True,
                "slovko_senses": 1,
                "slovko_synonyms": ["свіжий"],
                "in_ukrajinet": False,
                "ukrajinet_synsets": 0,
                "ukrajinet_synonyms": [],
                "slovko_syn_vesum_missing": [],
                "slovko_syn_shadow_suspicions": [],
                "ukrajinet_syn_vesum_missing": [],
                "ukrajinet_syn_shadow_suspicions": [],
            }
        ],
        ac01_summary={
            "sample_size": 1,
            "seed": 42,
            "slovko_covered": 1,
            "ukrajinet_covered": 0,
            "both_covered": 0,
            "slovko_only": 1,
            "ukrajinet_only": 0,
            "neither": 0,
            "ulif_synonyms_covered": 0,
            "slovko_syn_single_words": 1,
            "slovko_syn_vesum_ok": 1,
            "slovko_syn_shadow_suspicions": 0,
            "ukrajinet_syn_single_words": 0,
            "ukrajinet_syn_vesum_ok": 0,
            "ukrajinet_syn_shadow_suspicions": 0,
            "by_level": {lv: {"total": 1 if lv == "A1" else 0, "slovko": 1 if lv == "A1" else 0, "ukrajinet": 0, "both": 0} for lv in mod.CEFR_LEVELS},
            "by_pos": {p: {"total": 1 if p == "a" else 0, "slovko": 1 if p == "a" else 0, "ukrajinet": 0, "both": 0} for p in ("n", "v", "a", "r")},
        },
        command_line=".venv/bin/python scripts/research/slovko/validate.py",
        generated_at="2026-12-21T09:30:00Z",
    )
    assert "suspicion" in report.lower()
    assert "not a linguistic" in report.lower()
    assert "sum11_cited_definition" in report
    assert "AC-01" in report


def test_main_returns_nonzero_when_db_missing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Defect class: silently continuing or crashing with traceback when local DBs are absent."""
    rc = mod.main(["--sources-db", str(tmp_path / "missing_sources.db"), "--vesum-db", str(tmp_path / "missing_vesum.db")])
    assert rc == 2
    assert "sources.db not found" in capsys.readouterr().err
