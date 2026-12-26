"""Tests for scripts.curriculum.evidence.words building the level word store."""

import json
import sqlite3
from pathlib import Path

import pytest
import yaml

from scripts.curriculum.evidence import codes, lock, registry, sources, words
from scripts.verification import stress

PENDING_FORMS = ("йому", "Йому", "нього", "переді", "піді")


@pytest.mark.parametrize("form", PENDING_FORMS)
def test_unconfirmed_stress_is_pending_and_not_overridden(form):
    assert stress.pending_stress_reason(form)
    assert form not in stress._load_overrides()


def test_ulif_cited_mezhy_override_is_single_accent():
    assert not stress.pending_stress_reason("межи")
    result = stress.verify_stress("межи")
    assert result["status"] == "ok"
    assert result["matches"][0]["override_applied"] is True
    assert result["matches"][0]["stressed_form"] == "межи́"


def test_no_disallowed_dictionary_citations_in_stress_data_or_evidence():
    repo = Path(__file__).resolve().parents[3]
    for tree in (repo / "scripts/data", repo / "scripts/curriculum/evidence"):
        for path in tree.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                content = path.read_bytes()
                assert "СУМ-11".encode() not in content, path
                assert b"search_definitions" not in content, path


@pytest.mark.parametrize("form", PENDING_FORMS)
def test_builder_pending_list_bypasses_trie(form, synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute("INSERT INTO forms_all VALUES (5, 50, ?, ?, 'prep', 'prep', '', '')", (form, form))

    def fail_oracle(*args, **kwargs):
        pytest.fail("pending form was sent to the trie")

    monkeypatch.setattr(sources.stress, "verify_stress", fail_oracle)
    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump({"request_schema": 1, "level": "a1", "words": [{"lemma": form, "pos": "prep", "want": "new"}]}),
        encoding="utf-8",
    )
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        result = words.build_words("a1", req_path, evidence_dir=tmp_path, sources_instance=api, dry_run=True)
    entry = result["store"]["words"][0]["forms"][0]
    assert entry["stress_source"] == "pending"
    assert "stressed" not in entry
    assert result["pending_reasons"][0]["reason"] == stress.pending_stress_reason(form)


@pytest.mark.parametrize("form", PENDING_FORMS)
def test_site_annotator_leaves_pending_forms_unaccented(form, monkeypatch):
    from scripts.pipeline import stress_annotator

    monkeypatch.setattr(stress_annotator, "_get_stressifier", lambda: pytest.fail("pending reached Stressifier"))
    for surface in (form, f"{form[0]}\u0301{form[1:]}"):
        annotated, _ = stress_annotator.annotate_stress(surface)
        assert annotated == form


def test_zero_vowel_ukrainian_words_need_no_stress():
    for form in ("в", "з", "й", "ж"):
        assert words.needs_no_stress(form)


def test_long_tag_excludes_learner_form():
    assert not words.is_learner_form("adj:f:v_naz:pron:dem:long", [])
    assert words.is_learner_form("adj:f:v_naz:pron:dem", [])


def test_packed_stress_requires_pending_with_source_reason():
    match = {"stressed_form": "пе́ре́ді", "vowel_indices": [1, 3], "override_applied": False}
    assert words.packed_stress_reason(match) == "multiple_stressed_vowels"
    assert words.packed_stress_reason({**match, "override_applied": True}) is None


def test_builder_keeps_unresolved_packed_reading_pending(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute("INSERT INTO forms_all VALUES (5, 50, 'розбір', 'розбір', 'prep', 'prep', '', '')")

    def oracle(word, *, tags, **context):
        return {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": "ро́збі́р",
                    "unstressed_form": word,
                    "vowel_index": 1,
                    "vowel_indices": [1, 4],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "a" * 64},
        }

    monkeypatch.setattr(sources.stress, "verify_stress", oracle)
    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [{"lemma": "розбір", "pos": "prep", "want": "new"}],
            }
        ),
        encoding="utf-8",
    )
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        result = words.build_words("a1", req_path, evidence_dir=tmp_path, sources_instance=api, dry_run=True)
    form = result["store"]["words"][0]["forms"][0]
    assert form["stress_source"] == "pending"
    assert "stressed" not in form
    assert form["stress_candidates"][0]["vowel_indices"] == [1, 4]
    assert result["pending_reasons"] == [
        {
            "word_id": "W-001",
            "form": "розбір",
            "tags": "prep",
            "reason": "multiple_stressed_vowels",
        }
    ]


def test_pronominal_adjective_prefers_attributive_gloss(synthetic_vesum, synthetic_sources, tmp_path):
    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute(
            "INSERT INTO forms_all VALUES (5, 50, 'synthetic-pos', 'synthetic-pos', 'adj', "
            "'adj:m:v_naz:pron:pos', '', '')"
        )
    with sqlite3.connect(synthetic_sources) as conn:
        conn.executemany(
            "INSERT INTO dmklinger_uk_en VALUES (?,?,?,?,?,?)",
            [
                (10, "synthetic-pos", "pronoun", '["mine"]', "", "synthetic"),
                (11, "synthetic-pos", "particle", '["my (determiner)"]', "", "synthetic"),
            ],
        )
    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [{"lemma": "synthetic-pos", "pos": "adj", "want": "new"}],
            }
        ),
        encoding="utf-8",
    )
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        result = words.build_words("a1", req_path, evidence_dir=tmp_path, sources_instance=api, dry_run=True)
    word = result["store"]["words"][0]
    assert word["gloss_en"] == "my"
    assert word["gloss_source"] == "dmklinger_uk_en"
    assert word["gloss_ref"]["id"] == 11


def test_reflexive_possessive_uses_broad_sourced_sense(synthetic_vesum, synthetic_sources, tmp_path):
    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute("INSERT INTO forms_all VALUES (5, 50, 'свій', 'свій', 'adj', 'adj:m:v_naz:pron:pos', '', '')")
    with sqlite3.connect(synthetic_sources) as conn:
        conn.executemany(
            "INSERT INTO dmklinger_uk_en VALUES (?,?,?,?,?,?)",
            [
                (10, "свій", "pronoun", '["one’s (all grammatical persons)"]', "", "synthetic"),
                (11, "свій", "particle", '["its (only third-person neuter)"]', "", "synthetic"),
            ],
        )
    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [{"lemma": "свій", "pos": "adj", "want": "new"}],
            }
        ),
        encoding="utf-8",
    )
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        result = words.build_words("a1", req_path, evidence_dir=tmp_path, sources_instance=api, dry_run=True)
    assert result["store"]["words"][0]["gloss_ref"]["id"] == 10


def test_monosyllable_never_calls_oracle(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    calls = []

    def fail_oracle(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError("Oracle should not be called for monosyllable")

    monkeypatch.setattr(sources.stress, "verify_stress", fail_oracle)

    # In synthetic_vesum, let's add a 1-vowel form and a 2-vowel form
    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute("DELETE FROM forms_all")
        conn.execute("INSERT INTO forms_all VALUES (1, 100, 'ма', 'мама', 'noun', 'noun:f:v_kly:short', '', '')")

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [{"lemma": "мама", "pos": "noun", "want": "new"}],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=True,
        )

    assert calls == []
    word = res["store"]["words"][0]
    form_entry = word["forms"][0]
    assert form_entry["form"] == "ма"
    assert form_entry["stress_source"] == "none"
    assert form_entry["stressed"] == "ма"


def test_unchecked_ulif_yields_no_ulif_stress(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    # Oracle returns ambiguous for synthetic-b
    def mock_stress(word, *, tags, **context):
        if word == "synthetic-b":
            return {
                "status": "ambiguous",
                "matches": [
                    {
                        "stressed_form": "syn-1",
                        "unstressed_form": "synthetic-b",
                        "vowel_index": 1,
                        "vowel_indices": [1],
                        "vesum": None,
                        "required_tags": [],
                        "override_applied": False,
                    },
                    {
                        "stressed_form": "syn-2",
                        "unstressed_form": "synthetic-b",
                        "vowel_index": 2,
                        "vowel_indices": [2],
                        "vesum": None,
                        "required_tags": [],
                        "override_applied": False,
                    },
                ],
                "unresolvable_by_tags": True,
                "source": {"digest": "d" * 64},
            }
        return {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": "synthetic-a-stressed",
                    "unstressed_form": "synthetic-a",
                    "vowel_index": 1,
                    "vowel_indices": [1],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "unresolvable_by_tags": False,
            "source": {"digest": "d" * 64},
        }

    monkeypatch.setattr(sources.stress, "verify_stress", mock_stress)

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 10},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=False,
        )

    word = res["store"]["words"][0]
    assert word["ulif"] == "pending"
    for f in word["forms"]:
        assert f["stress_source"] != "ulif"

    # Pending form has no stressed key and has stress_candidates + unresolvable_by_tags
    pending_form = next(f for f in word["forms"] if f["form"] == "synthetic-b")
    assert pending_form["stress_source"] == "pending"
    assert "stressed" not in pending_form
    assert len(pending_form["stress_candidates"]) == 2
    assert pending_form["unresolvable_by_tags"] is True


def test_checked_entry_without_per_form_rows_keeps_stress_pending(synthetic_vesum, synthetic_sources, tmp_path):
    # Setup checked ULIF entry with paradigm section
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE ulif_dictua_entries SET canonical_headword='synthetic-checked' WHERE id=2")
        conn.execute(
            "INSERT INTO ulif_dictua_sections VALUES (10, 2, 'paradigm', 0, '', ?)",
            (json.dumps({"synthetic-a": "synthetic-a-ulif-stressed"}),),
        )

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic-checked",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 10},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute("DELETE FROM forms_all")
        conn.execute(
            "INSERT INTO forms_all VALUES (1, 10, 'synthetic-a', 'synthetic-checked', 'noun', 'noun:f:v_naz', '', '')"
        )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=True,
        )

    word = res["store"]["words"][0]
    assert word["ulif"]["source"] == "ulif"
    assert word["ulif"]["key"] == ["synthetic-checked", 1]
    assert len(word["ulif"]["row_sha256"]) == 64  # the entry row with its ordered sections
    assert len(word["forms"]) == 1
    assert word["forms"][0]["form"] == "synthetic-a"
    assert word["forms"][0]["stress_source"] == "pending"
    assert "stressed" not in word["forms"][0]


def test_homograph_with_ulif_entry_id_resolves_and_records_key(
    synthetic_vesum, synthetic_sources, tmp_path, monkeypatch
):
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "c" * 64},
        },
    )

    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute(
            "INSERT INTO ulif_dictua_entries VALUES (15, 'synthetic', 2, 'synthetic-original', 'noun', '', 0, 'ok', 'synthetic-time')"
        )

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "ulif", "homonym_index": 2},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=False,
        )

    word = res["store"]["words"][0]
    assert word["entry"] == {"source": "ulif", "key": ["synthetic-original", 2]}
    assert len(word["forms"]) == 1
    assert word["forms"][0]["form"] == "synthetic-a"
    reg = registry.load(tmp_path / "_words.registry.yaml")
    assert reg[0]["entry"] == {"source": "ulif", "key": ["synthetic-original", 2]}


def test_missing_ulif_homonym_rejected_multi_entry(synthetic_vesum, synthetic_sources, tmp_path):
    # Fixture has only ULIF homonym 1 for "synthetic"; homonym 2 is not in the source.
    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "ulif", "homonym_index": 2},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        with pytest.raises(ValueError, match=codes.INVALID_REQUEST):
            words.build_words(
                "a1",
                req_path,
                evidence_dir=tmp_path,
                sources_instance=api,
                dry_run=True,
            )


def test_homograph_without_entry_is_unresolved(synthetic_vesum, synthetic_sources, tmp_path):
    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [{"lemma": "synthetic", "pos": "noun", "want": "new"}],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=True,
        )

    word = res["store"]["words"][0]
    assert word["entry"] == "unresolved"
    assert word["forms"] == []
    assert len(word["candidates"]) == 2
    cands = {c["entry_id"] for c in word["candidates"]}
    assert cands == {10, 20}


def test_homograph_with_entry_id_resolves_one_entry(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "c" * 64},
        },
    )

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 20},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=True,
        )

    word = res["store"]["words"][0]
    assert word["entry"] == {"source": "vesum", "entry_id": 20}
    assert len(word["forms"]) == 1
    assert word["forms"][0]["form"] == "synthetic-a"


def test_trie_knows_lemma_not_oblique_form(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    def mock_stress(word, *, tags, **context):
        if "Case=Gen" in str(tags):
            return {"status": "not_found", "matches": [], "source": {"digest": "t" * 64}}
        return {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{word}-stressed",
                    "unstressed_form": word,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        }

    monkeypatch.setattr(sources.stress, "verify_stress", mock_stress)

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 10},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=True,
        )

    word = res["store"]["words"][0]
    form_naz = next(f for f in word["forms"] if f["form"] == "synthetic-a")
    form_rod = next(f for f in word["forms"] if f["form"] == "synthetic-b")
    assert form_naz["stress_source"] == "trie"
    assert form_naz["stressed"] == "synthetic-a-stressed"
    assert form_rod["stress_source"] == "pending"
    assert "stressed" not in form_rod


@pytest.mark.parametrize("marker", sorted(codes.EXCLUDING_MARKERS))
def test_excluding_markers_flag_learner_false(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch, marker):
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        },
    )

    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute("DELETE FROM forms_all")
        conn.execute("DELETE FROM form_markers")
        conn.execute("INSERT INTO forms_all VALUES (1, 10, 'form-m', 'marked', 'noun', 'noun:f:v_naz', '', '')")
        conn.execute("INSERT INTO form_markers VALUES (1, ?, 'test', 'test')", (marker,))

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [{"lemma": "marked", "pos": "noun", "want": "new"}],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=True,
        )

    word = res["store"]["words"][0]
    assert len(word["forms"]) == 1
    assert word["forms"][0]["learner"] is False
    assert any((m["marker"] if isinstance(m, dict) else m) == marker for m in word["forms"][0]["markers"])


def test_gloss_absent_when_no_row_and_present_when_matching(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        },
    )

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "verb",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 30},
                    },
                    {
                        "lemma": "synthetic-no-gloss",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 40},
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute(
            "INSERT INTO forms_all VALUES (5, 40, 'synthetic-ng', 'synthetic-no-gloss', 'noun', 'noun:m:v_naz', '', '')"
        )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words(
            "a1",
            req_path,
            evidence_dir=tmp_path,
            sources_instance=api,
            dry_run=True,
        )

    w_verb = next(w for w in res["store"]["words"] if w["lemma"] == "synthetic")
    w_none = next(w for w in res["store"]["words"] if w["lemma"] == "synthetic-no-gloss")

    # The verb row gives its plain first meaning; the noun Kaikki entry
    # neither corroborates nor blocks it.
    assert (w_verb["gloss_en"], w_verb["gloss_source"], w_verb["gloss_ref"]["id"]) == (
        "to wrong POS",
        "dmklinger_uk_en",
        3,
    )
    assert not any(g["lemma"] == "synthetic" for g in res["unglossed"])

    assert "gloss_en" not in w_none
    assert "gloss_source" not in w_none


def test_determinism_two_builds_byte_identical(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        },
    )

    req_path = tmp_path / "req.yaml"
    req_path.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 10},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    dir1 = tmp_path / "run1"
    dir2 = tmp_path / "run2"

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        words.build_words(
            "a1",
            req_path,
            evidence_dir=dir1,
            sources_instance=api,
            dry_run=False,
            stamp=False,
            mcp_commit="f" * 40,
        )
        words.build_words(
            "a1",
            req_path,
            evidence_dir=dir2,
            sources_instance=api,
            dry_run=False,
            stamp=False,
            mcp_commit="f" * 40,
        )

    f1 = (dir1 / "_words.yaml").read_bytes()
    f2 = (dir2 / "_words.yaml").read_bytes()
    l1 = (dir1 / "_words.yaml.lock").read_bytes()
    l2 = (dir2 / "_words.yaml.lock").read_bytes()

    assert f1 == f2
    assert l1 == l2
    assert lock.check(dir1 / "_words.yaml")
    assert lock.check(dir2 / "_words.yaml")


def test_id_never_reused_after_tombstone(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {
            "status": "ok",
            "matches": [
                {
                    "stressed_form": f"{w}-stressed",
                    "unstressed_form": w,
                    "vowel_index": 0,
                    "vowel_indices": [0],
                    "vesum": None,
                    "required_tags": [],
                    "override_applied": False,
                }
            ],
            "source": {"digest": "t" * 64},
        },
    )

    # Initial build allocating W-001
    req1 = tmp_path / "req1.yaml"
    req1.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "noun",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 10},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        words.build_words("a1", req1, evidence_dir=tmp_path, sources_instance=api)

    reg_records = registry.load(tmp_path / "_words.registry.yaml")
    assert reg_records[0]["id"] == "W-001"

    # Retire W-001
    registry.retire(reg_records, "W-001")
    registry.write(tmp_path / "_words.registry.yaml", reg_records)

    # Now allocate another word
    req2 = tmp_path / "req2.yaml"
    req2.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "level": "a1",
                "words": [
                    {
                        "lemma": "synthetic",
                        "pos": "verb",
                        "want": "new",
                        "entry": {"source": "vesum", "entry_id": 30},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words("a1", req2, evidence_dir=tmp_path, sources_instance=api)

    assert res["store"]["words"][0]["id"] == "W-002"


OK_ORACLE = {
    "status": "ok",
    "matches": [
        {
            "stressed_form": "synthetic-stressed",
            "unstressed_form": "synthetic",
            "vowel_index": 0,
            "vowel_indices": [0],
            "vesum": None,
            "required_tags": [],
            "override_applied": False,
        }
    ],
    "source": {"digest": "t" * 64},
}


def _oracle(monkeypatch):
    monkeypatch.setattr(
        sources.stress,
        "verify_stress",
        lambda w, **kw: {**OK_ORACLE, "matches": [{**OK_ORACLE["matches"][0], "stressed_form": f"{w}-stressed"}]},
    )


def _request(tmp_path, words_list, name="req.yaml"):
    req_path = tmp_path / name
    req_path.write_text(yaml.safe_dump({"request_schema": 1, "level": "a1", "words": words_list}), encoding="utf-8")
    return req_path


SYNTHETIC_NOUN = {"lemma": "synthetic", "pos": "noun", "want": "new", "entry": {"source": "vesum", "entry_id": 10}}


def test_store_records_rows_v2_identities_and_aggregate(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    _oracle(monkeypatch)
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words("a1", _request(tmp_path, [SYNTHETIC_NOUN]), evidence_dir=tmp_path, sources_instance=api)
    store = res["store"]
    word = store["words"][0]
    with sqlite3.connect(synthetic_sources) as conn:
        conn.row_factory = sqlite3.Row
        gloss_row = dict(conn.execute("SELECT * FROM dmklinger_uk_en WHERE id = 1").fetchone())
        cefr_row = dict(conn.execute("SELECT * FROM puls_cefr WHERE id = 1").fetchone())
    assert word["gloss_source"] == "dmklinger_uk_en"
    assert word["gloss_ref"] == {"table": "dmklinger_uk_en", "id": 1, "row_sha256": sources.row_digest(gloss_row)}
    assert word["cefr"] == {"level": "A1", "source": "puls", "row_id": 1, "row_sha256": sources.row_digest(cefr_row)}
    assert store["built_with"]["sources_db_scheme"] == "rows-v2"
    cited = words.cited_rows(word)
    # The morphology check may flag the synthetic lemma as a shadow and add heritage pairs; the
    # gloss and CEFR rows are always cited.
    assert {pair for pair in cited if not pair[0].startswith("heritage:")} == {
        ("dmklinger_uk_en:1", word["gloss_ref"]["row_sha256"]),
        ("puls_cefr:1", word["cefr"]["row_sha256"]),
    }
    assert store["built_with"]["sources_db"] == sources.aggregate_digest(cited)
    assert res["snapshot"]["journal_mode"] == "delete"
    assert lock.check(tmp_path / "_words.yaml")


def test_allocated_at_build_is_the_request_read_set(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    _oracle(monkeypatch)
    req = _request(tmp_path, [SYNTHETIC_NOUN])

    def build(evidence_dir):
        with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
            words.build_words("a1", req, evidence_dir=evidence_dir, sources_instance=api, mcp_commit="f" * 40)
        return registry.load(evidence_dir / "_words.registry.yaml")

    first = build(tmp_path / "one")
    assert build(tmp_path / "two") == first  # deterministic for the same request and sources

    # An uncited candidate in the gloss batch changes (the second row is never copied):
    # the read set is different, so a fresh allocation records a different fingerprint …
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE dmklinger_uk_en SET text = 'uncited candidate edit' WHERE id = 2")
    third = build(tmp_path / "three")
    assert third[0]["allocated_at_build"] != first[0]["allocated_at_build"]

    # … while an existing ledger row is never rewritten by a later build.
    again = _request(tmp_path, [{**SYNTHETIC_NOUN, "want": "W-001"}], name="again.yaml")
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        words.build_words("a1", again, evidence_dir=tmp_path / "one", sources_instance=api, mcp_commit="f" * 40)
    assert registry.load(tmp_path / "one" / "_words.registry.yaml") == first


def test_legacy_store_migrates_only_when_the_request_covers_all_active_ids(
    synthetic_vesum, synthetic_sources, tmp_path, monkeypatch
):
    _oracle(monkeypatch)
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        words.build_words("a1", _request(tmp_path, [SYNTHETIC_NOUN]), evidence_dir=tmp_path, sources_instance=api)
    store_path = tmp_path / "_words.yaml"
    doc = yaml.safe_load(store_path.read_text(encoding="utf-8"))
    doc["built_with"].pop("sources_db_scheme")
    doc["built_with"]["sources_db"] = "b" * 64
    doc["words"][0]["gloss_ref"].pop("row_sha256")
    doc["words"][0]["cefr"] = {"level": "A1", "source": "puls"}
    lock.write(store_path, lock.yaml_bytes(doc))
    assert words.store_scheme(doc) == "file-v1"

    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute(
            "INSERT INTO forms_all VALUES (5, 40, 'synthetic-ng', 'synthetic-other', 'noun', 'noun:m:v_naz', '', '')"
        )
    other = {"lemma": "synthetic-other", "pos": "noun", "want": "new", "entry": {"source": "vesum", "entry_id": 40}}

    partial = _request(tmp_path, [other], name="partial.yaml")
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        with pytest.raises(ValueError, match=codes.INVALID_REQUEST) as excinfo:
            words.build_words("a1", partial, evidence_dir=tmp_path, sources_instance=api)
    assert "legacy store" in str(excinfo.value) and "W-001" in str(excinfo.value)

    full = _request(tmp_path, [{**SYNTHETIC_NOUN, "want": "W-001"}, other], name="full.yaml")
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words("a1", full, evidence_dir=tmp_path, sources_instance=api)
    assert res["store"]["built_with"]["sources_db_scheme"] == "rows-v2"
    assert all("row_sha256" in w["gloss_ref"] for w in res["store"]["words"] if "gloss_ref" in w)


def _shadow_everything(monkeypatch):
    from scripts.verification import check_ru_morph

    monkeypatch.setattr(
        check_ru_morph,
        "check_russian_patterns_batch",
        lambda requested, *, verified_words: {w: {"matches_russian": True, "confidence": 0.9} for w in requested},
    )


def test_heritage_hits_carry_the_identity_of_the_rows_they_were_read_from(
    synthetic_vesum, synthetic_sources, tmp_path, monkeypatch
):
    """Source use-role metadata must survive building and validating the store."""
    from scripts.wiki import slovnyk_me

    _oracle(monkeypatch)
    _shadow_everything(monkeypatch)
    with sqlite3.connect(synthetic_sources) as conn:
        slovnyk_me.ensure_slovnyk_me_schema(conn)
        conn.execute(
            "INSERT INTO slovnyk_me_entries "
            "(word, normalized_word, dictionary_slug, text, use_role) VALUES (?, ?, ?, ?, ?)",
            ("synthetic", "synthetic", "newsum", "synthetic discovery text", "candidate-discovery"),
        )
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res = words.build_words("a1", _request(tmp_path, [SYNTHETIC_NOUN]), evidence_dir=tmp_path, sources_instance=api)
    word = res["store"]["words"][0]
    assert word["shadow"]["russian_shadow"] is True
    hits = word["heritage"]
    style = next(hit for hit in hits if hit["source_family"] == "style_guide")
    assert style["text"] == "synthetic note explanation text"
    discovery = next(hit for hit in hits if hit["source_family"] == "slovnyk_me")
    assert discovery["text"] == "synthetic discovery text"
    assert discovery["use_role"] == "candidate-discovery"
    assert all(sources.heritage_hit_digest(hit) == hit["row_sha256"] for hit in hits)
    assert ("heritage:synthetic:0", hits[0]["row_sha256"]) in words.cited_rows(word)
    assert res["store"]["built_with"]["sources_db"] == sources.aggregate_digest(words.cited_rows(word))
    words.validate_store_data(res["store"])


def test_kaikki_agreement_and_ambiguous_fallback(synthetic_vesum, synthetic_sources, tmp_path, monkeypatch):
    _oracle(monkeypatch)
    side = tmp_path / "kaikki.sqlite"
    with sqlite3.connect(side) as conn:
        conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        conn.execute("CREATE TABLE kaikki (lemma_key TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        conn.executemany(
            "INSERT INTO meta VALUES (?, ?)",
            [
                ("schema_version", "side-db-v1"),
                ("kind", "kaikki"),
                ("content_sha256", "f" * 64),
                ("row_count", "1"),
            ],
        )
        conn.execute(
            "INSERT INTO kaikki VALUES (?, ?)",
            ("synthetic", json.dumps({"pos": ["noun"], "glosses": ["first translation", "second copied sense"]})),
        )
    request = _request(tmp_path, [SYNTHETIC_NOUN])
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum, kaikki_db=side) as api:
        first = words.build_words("a1", request, evidence_dir=tmp_path / "first", sources_instance=api)
    assert first["store"]["words"][0]["gloss_en"] == "first translation"
    assert first["store"]["words"][0]["gloss_source"] == "dmklinger_uk_en"
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("DELETE FROM dmklinger_uk_en WHERE word = 'synthetic'")
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum, kaikki_db=side) as api:
        second = words.build_words("a1", request, evidence_dir=tmp_path / "second", sources_instance=api)
    # Kaikki alone gives its first sense; polysemy is not a reason to withhold.
    assert second["store"]["words"][0]["gloss_en"] == "first translation"
    assert second["store"]["words"][0]["gloss_source"] == "kaikki_wiktionary"
    assert second["unglossed"] == []
    assert "gloss_ref" not in second["store"]["words"][0]
    assert second["store"]["built_with"]["kaikki_content_sha256"] == "f" * 64
    assert second["store"]["built_with"]["kaikki_attribution"] == sources.KAIKKI_ATTRIBUTION

    with sqlite3.connect(side) as conn:
        conn.execute(
            "UPDATE kaikki SET payload = ? WHERE lemma_key = ?",
            (json.dumps({"pos": ["noun"], "glosses": ["first copied sense", "bad)"]}), "synthetic"),
        )
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum, kaikki_db=side) as api:
        third = words.build_words("a1", request, evidence_dir=tmp_path / "third", sources_instance=api)
    word = third["store"]["words"][0]
    assert "gloss_en" not in word
    assert "gloss_source" not in word
    assert third["unglossed"] == [
        {"lemma": "synthetic", "pos": "noun", "reason": "kaikki_malformed", "word_id": "W-001", "candidates": []}
    ]

    with sqlite3.connect(side) as conn:
        conn.execute(
            "UPDATE kaikki SET payload = ? WHERE lemma_key = ?",
            (json.dumps({"pos": ["noun"], "glosses": ["first copied sense"]}), "synthetic"),
        )
    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum, kaikki_db=side) as api:
        fourth = words.build_words("a1", request, evidence_dir=tmp_path / "fourth", sources_instance=api)
    assert fourth["store"]["words"][0]["gloss_en"] == "first copied sense"
    assert fourth["store"]["words"][0]["gloss_source"] == "kaikki_wiktionary"


def test_bound_ulif_homonym_disambiguates_dyakuvaty_in_word_store(
    synthetic_vesum, synthetic_sources, tmp_path, monkeypatch
):
    """Defect: words.py omits the bound ULIF homonym on stress_for_form, leaving дякувати#1 дякую pending/ambiguous (#13883 AC-02)."""
    with sqlite3.connect(synthetic_vesum) as conn:
        conn.execute("DELETE FROM forms_all")
        conn.execute("DELETE FROM form_markers")
        conn.execute(
            "INSERT INTO forms_all VALUES (1, 107353, 'дякую', 'дякувати', 'verb', 'verb:imperf:pres:s:1', '', 'src:1')"
        )

    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("DELETE FROM ulif_dictua_entries")
        conn.execute("DELETE FROM ulif_dictua_sections")
        conn.execute(
            "CREATE TABLE ulif_forms_build (id INTEGER, state TEXT, parser_version TEXT, "
            "total_entries INTEGER, entries_done INTEGER, entries_failed INTEGER, total_forms INTEGER, "
            "started_at TEXT, finished_at TEXT, source_fingerprint TEXT)"
        )
        conn.execute(
            "INSERT INTO ulif_forms_build VALUES (1, 'complete', 'ulif-forms-v4', 2, 2, 0, 2, "
            "'2026-09-30T00:00:00Z', '2026-09-30T00:01:00Z', 'fp-dyak')"
        )
        conn.execute(
            "CREATE TABLE ulif_forms (id INTEGER, entry_id INTEGER, entry_key TEXT, form_unstressed TEXT, "
            "form_stressed TEXT, stress_vowel_indices TEXT, grammatical_tags TEXT, unmapped_labels TEXT, "
            "variant_order INTEGER, preposition TEXT, marked_asterisk INTEGER, is_lemma INTEGER, "
            "is_invariable INTEGER, dual_stress_flag INTEGER, pedagogical_stressed_form TEXT, "
            "source_page_sha256 TEXT, parser_version TEXT, source_entry_fingerprint TEXT)"
        )
        conn.executemany(
            "INSERT INTO ulif_dictua_entries VALUES (?,?,?,?,?,?,?,?,?)",
            [
                (66678, "дякувати", 1, "дя́кувати", "дієслово недоконаного виду", "(складати подяку)", 1, "ok", "2026-09-23"),
                (66679, "дякувати", 2, "дякува́ти", "дієслово недоконаного виду", "(бути за дяка)", 1, "ok", "2026-09-23"),
            ],
        )
        conn.executemany(
            "INSERT INTO ulif_forms VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (900001, 66678, "дякувати#1", "дякую", "дя́кую", "[1]", '["pres", "s", "1"]', "[]", 1, "", 0, 0, 0, 0, "дя́кую", "p1", "ulif-forms-v4", "f1"),
                (900002, 66679, "дякувати#2", "дякую", "дяку́ю", "[3]", '["pres", "s", "1"]', "[]", 1, "", 0, 0, 0, 0, "дяку́ю", "p2", "ulif-forms-v4", "f2"),
            ],
        )

    vesum_rows = [{"lemma": "дякувати", "pos": "verb", "tags": "verb:imperf:pres:s:1"}]
    monkeypatch.setattr(stress, "_vesum_lookup", lambda form: vesum_rows if form.lower() == "дякую" else [])

    req_h1 = _request(
        tmp_path,
        [{"lemma": "дякувати", "pos": "verb", "want": "new", "entry": {"source": "ulif", "homonym_index": 1}}],
        name="req_h1.yaml",
    )
    req_h2 = _request(
        tmp_path,
        [{"lemma": "дякувати", "pos": "verb", "want": "new", "entry": {"source": "ulif", "homonym_index": 2}}],
        name="req_h2.yaml",
    )
    req_unbound = _request(
        tmp_path,
        [{"lemma": "дякувати", "pos": "verb", "want": "new", "entry": {"source": "vesum", "entry_id": 107353}}],
        name="req_unbound.yaml",
    )

    with sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum) as api:
        res_h1 = words.build_words("a1", req_h1, evidence_dir=tmp_path / "h1", sources_instance=api, dry_run=True)
        res_h2 = words.build_words("a1", req_h2, evidence_dir=tmp_path / "h2", sources_instance=api, dry_run=True)
        res_unbound = words.build_words("a1", req_unbound, evidence_dir=tmp_path / "unbound", sources_instance=api, dry_run=True)

    f_h1 = res_h1["store"]["words"][0]["forms"][0]
    assert f_h1["stress_source"] == "ulif"
    assert f_h1["stressed"] == "дя́кую"

    f_h2 = res_h2["store"]["words"][0]["forms"][0]
    assert f_h2["stress_source"] == "ulif"
    assert f_h2["stressed"] == "дяку́ю"

    f_unbound = res_unbound["store"]["words"][0]["forms"][0]
    assert f_unbound["stress_source"] == "pending"
    assert "stressed" not in f_unbound
    assert {c["stressed_form"] for c in f_unbound["stress_candidates"]} == {"дя́кую", "дяку́ю"}
