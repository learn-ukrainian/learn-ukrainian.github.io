"""Tests for module evidence pack builder and verifier (Brief A2)."""

import hashlib
import sqlite3
import wave
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml

from scripts.curriculum.evidence import codes, lock, pack, publication, sources, verify


@pytest.fixture(autouse=True)
def resolved_plan(tmp_path, monkeypatch):
    """Pack verification always has a real plan, even for grounding-only fixtures."""
    monkeypatch.setattr(verify, "REPO_ROOT", tmp_path)
    plan_dir = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    plan_dir.mkdir(parents=True)
    (plan_dir / "test-mod.yaml").write_text("steps: []\n")


@pytest.fixture
def synthetic_word_store(tmp_path):
    """Minimal level word store required when building example records."""
    ev_dir = tmp_path / "evidence" / "a1"
    ev_dir.mkdir(parents=True, exist_ok=True)
    store_file = ev_dir / "_words.yaml"
    store_data = {
        "evidence_schema": 1,
        "level": "a1",
        "built_with": {
            "mcp_commit": "a" * 40,
            "sources_db": "b" * 64,
            "vesum": "c" * 64,
            "trie": "d" * 64,
            "ulif_forms": "pending",
        },
        "words": [
            {
                "id": "W-001",
                "lemma": "synthetic",
                "pos": "noun",
                "entry": {"source": "vesum", "entry_id": 10},
                "forms": [
                    {
                        "form": "synthetic",
                        "tags": "noun:inanim:f:v_naz",
                        "stress_source": "none",
                        "stressed": "synthetic",
                    }
                ],
            }
        ],
    }
    lock.write(store_file, lock.yaml_bytes(store_data))
    return ev_dir


def test_span_matches(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    """A span that matches -> quote, sha256, page from the section."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-001",
                        "source": {"table": "textbooks", "chunk_id": "chunk-1"},
                        "span": {"first_words": "synthetic-first", "last_words": "synthetic-last"},
                        "supports": "Grounds the first point.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )
    assert res["status"] == "ok"
    pack_data = res["pack"]
    text_rec = pack_data["texts"][0]
    assert text_rec["quote"] == "synthetic-first middle text synthetic-last"
    assert text_rec["sha256"] == hashlib.sha256(text_rec["quote"].encode("utf-8")).hexdigest()
    assert text_rec["source"]["page"] == 42
    assert text_rec["source"]["section_id"] == 10
    assert text_rec["source"]["file"] == "synthetic-file-1"


def test_chunk_without_section_page_null(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    """A chunk without a section -> page: null."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-002",
                        "source": {"table": "textbooks", "chunk_id": "chunk-3"},
                        "span": {"first_words": "synthetic-start", "last_words": "synthetic-end"},
                        "supports": "Grounds no section chunk.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )
    assert res["status"] == "ok"
    text_rec = res["pack"]["texts"][0]
    assert text_rec["source"]["page"] is None
    assert text_rec["source"]["section_id"] is None


def test_span_does_not_match_fails_naming_id_and_chunk(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """A span that does not match -> build fails naming id and chunk."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-003",
                        "source": {"table": "textbooks", "chunk_id": "chunk-1"},
                        "span": {"first_words": "nonexistent-start", "last_words": "synthetic-last"},
                        "supports": "Fails.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    with pytest.raises(ValueError) as excinfo:
        pack.build_pack(
            "a1",
            "test-mod",
            req_file,
            evidence_dir=synthetic_word_store,
            sources_instance=src,
            offline=True,
        )
    err = str(excinfo.value)
    assert codes.SPAN_MISMATCH in err
    assert "T-003" in err
    assert "chunk-1" in err


def _text_request(tmp_path, chunk_id="chunk-1", first="synthetic-first", last="synthetic-last") -> Path:
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-001",
                        "source": {"table": "textbooks", "chunk_id": chunk_id},
                        "span": {"first_words": first, "last_words": last},
                        "supports": "Cited-row identity.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return req_file


def _build(synthetic_sources, synthetic_standard, evidence_dir, req_file):
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        return pack.build_pack(
            "a1", "test-mod", req_file, evidence_dir=evidence_dir, sources_instance=src, offline=True
        )


def _verify(synthetic_sources, synthetic_standard, evidence_dir, *, strict):
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        return verify.verify_pack(
            "a1", "test-mod", evidence_dir=evidence_dir, sources_instance=src, offline=not strict, strict=strict
        )


@pytest.mark.parametrize(
    "file,quote_need,over_limit,code",
    [
        ("1-klas-bukvar-zaharijchuk-2025-1", True, False, None),
        ("1-klas-bukvar-zaharijchuk-2025-1", True, True, "publication_limit"),
        ("ulp-1-00-lesson-notes", True, False, "owned_quote_refused"),
        ("unregistered", True, False, "publication_right"),
        ("ulp-1-00-lesson-notes", False, False, None),
    ],
)
def test_pack_verify_publication_policy(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, file, quote_need, over_limit, code
):
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET source_file=? WHERE chunk_id='chunk-1'", (file,))
        if over_limit:
            conn.execute(
                "UPDATE textbooks SET text=? WHERE chunk_id='chunk-1'",
                ("synthetic-first " + "x" * 800 + " synthetic-last",),
            )
    _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))
    plan_dir = tmp_path / "plans"
    plan_dir.mkdir()
    plan = {
        "lessons": [{"steps": [{"id": "s1", "needs": ["quote"] if quote_need else ["culture"], "explains": ["T-001"]}]}]
    }
    (plan_dir / "test-mod.yaml").write_text(yaml.safe_dump(plan))
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        result = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, plans_dir=plan_dir, sources_instance=src, offline=True
        )
    assert result["status"] == ("failed" if code else "ok"), result
    if code:
        assert any(error.startswith(code + ":") for error in result["errors"])


def test_pack_verify_publication_cannot_borrow_allowed_source_identity(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET source_file='ulp-1-00-lesson-notes' WHERE chunk_id='chunk-1'")
    result = _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))
    document = result["pack"]
    document["texts"][0]["source"]["file"] = "1-klas-bukvar-zaharijchuk-2025-1"
    lock.write(synthetic_word_store / "test-mod.yaml", lock.yaml_bytes(document))
    plan_dir = tmp_path / "plans"
    plan_dir.mkdir()
    (plan_dir / "test-mod.yaml").write_text(yaml.safe_dump({"steps": [{"needs": ["quote"], "ref": "T-001"}]}))
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        result = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, plans_dir=plan_dir, sources_instance=src, offline=True
        )
    assert result["status"] == "failed"
    assert any(
        error.startswith("publication_right:") and "differs from its cited row" in error for error in result["errors"]
    )


@pytest.mark.parametrize(
    "mutation,code",
    [
        ("page", "publication_attribution"),
        ("missing_ref", "publication_right"),
        ("malformed_plan", "publication_plan_unresolved"),
        ("missing_plan", "publication_plan_unresolved"),
        ("empty_plan", "publication_plan_unresolved"),
    ],
)
def test_pack_verify_publication_refuses_incomplete_proof(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, mutation, code
):
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET source_file='1-klas-bukvar-zaharijchuk-2025-1' WHERE chunk_id='chunk-1'")
    built = _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))
    if mutation == "page":
        built["pack"]["texts"][0]["source"]["page"] = 43
        lock.write(synthetic_word_store / "test-mod.yaml", lock.yaml_bytes(built["pack"]))
    plan_dir = tmp_path / "plans"
    plan_dir.mkdir()
    plan_path = plan_dir / "test-mod.yaml"
    plan = {"steps": [{"needs": ["quote"], "ref": "T-999" if mutation == "missing_ref" else "T-001"}]}
    if mutation != "missing_plan":
        plan_path.write_text(
            "steps: [" if mutation == "malformed_plan" else "" if mutation == "empty_plan" else yaml.safe_dump(plan)
        )
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        result = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, plans_dir=plan_dir, sources_instance=src, offline=True
        )
    assert result["status"] == "failed"
    assert any(error.startswith(code + ":") for error in result["errors"])


@pytest.mark.parametrize(
    "plan,code",
    [
        (None, None),
        ({"steps": [{"needs": ["quote"], "ref": "T-999"}]}, "publication_right"),
        ("steps: [", "publication_plan_unresolved"),
    ],
)
def test_provisional_pack_verify_needs_no_plan_but_checks_an_existing_one(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, plan, code
):
    """The provisional lock precedes the plan (§5 step 2a); plan review keeps planned quote use fail-closed."""
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET source_file='1-klas-bukvar-zaharijchuk-2025-1' WHERE chunk_id='chunk-1'")
    _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))
    plan_dir = tmp_path / "plans"
    plan_dir.mkdir()
    if plan is not None:
        (plan_dir / "test-mod.yaml").write_text(plan if isinstance(plan, str) else yaml.safe_dump(plan))
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        provisional, review = [
            verify.verify_pack(
                "a1",
                "test-mod",
                evidence_dir=synthetic_word_store,
                plans_dir=plan_dir,
                sources_instance=src,
                offline=True,
                **kwargs,
            )
            for kwargs in ({"require_plan": False}, {})
        ]
    if code is None:
        assert provisional["status"] == "ok", provisional
        assert "planned_quote_use" in provisional["not_checked"]
        assert review["status"] == "failed"
        assert any(error.startswith("publication_plan_unresolved:") for error in review["errors"])
    else:
        for result in (provisional, review):
            assert result["status"] == "failed"
            assert any(error.startswith(code + ":") for error in result["errors"])


def test_moved_chunk_id_with_same_text_is_drift_and_still_reports_chunk_id_moved(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """The cited row is gone from its locator: SOURCE_CHANGED on its own (warning; strict fails),
    and chunk_id_moved stays as the additional report because the quote survives in the file.
    """
    _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))

    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET chunk_id = 'chunk-renamed' WHERE chunk_id = 'chunk-1'")

    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert res["status"] == "warning"
    assert res["errors"] == []
    assert "T-001" in res["chunk_id_moved"]
    assert res["cited_rows_drifted"] == ["T-001"]
    assert any(codes.SOURCE_CHANGED in w and "missing at its locator" in w for w in res["warnings"])
    assert any(codes.CHUNK_ID_MOVED in r for r in res["reports"])

    res_strict = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert res_strict["status"] == "failed"
    assert any(codes.SOURCE_CHANGED in e for e in res_strict["errors"])


def test_lock_fails_only_when_cited_content_changes(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    res = _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))
    built_with = res["pack"]["built_with"]
    assert built_with["sources_db_scheme"] == "rows-v2"
    source = res["pack"]["texts"][0]["source"]
    assert len(source["row_sha256"]) == 64
    assert built_with["sources_db"] == sources.aggregate_digest([("textbooks:chunk-1", source["row_sha256"])])

    # An uncited chunk changes: strict ok, no warnings, nothing drifted.
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET text = 'rewritten uncited chunk' WHERE chunk_id = 'chunk-2'")
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert (res["status"], res["warnings"], res["cited_rows_drifted"]) == ("ok", [], [])

    # The cited chunk's page moves (quote untouched): metadata-only drift is never silent.
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbook_sections SET page_start = 43 WHERE section_id = 10")
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert res["status"] == "warning"
    assert any(codes.SOURCE_CHANGED in w and "cited row changed" in w for w in res["warnings"])
    assert not any(codes.QUOTE_MISMATCH in e for e in res["errors"])
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert res["status"] == "failed"
    assert any(codes.SOURCE_CHANGED in e for e in res["errors"])

    # The cited chunk's text is edited: value corruption is an error in every mode.
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET text = 'synthetic-first replaced synthetic-last' WHERE chunk_id = 'chunk-1'")
    for strict in (False, True):
        res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=strict)
        assert res["status"] == "failed"
        assert any(codes.QUOTE_MISMATCH in e for e in res["errors"])


@pytest.mark.parametrize(
    ("section", "request_key", "record", "table", "drift_sql"),
    [
        (
            "errors",
            {
                "id": "E-001",
                "source": {"table": "ua_gec_errors", "error": "synthetic-bad", "correct": "synthetic-good"},
                "pattern": "p",
            },
            "E-001",
            "ua_gec_errors",
            "UPDATE ua_gec_errors SET error_type = 'Relabelled' WHERE id = 1",
        ),
        (
            "notes",
            {"id": "N-001", "source": {"table": "style_guide", "id": 1}},
            "N-001",
            "style_guide",
            "UPDATE style_guide SET section = 'renamed section' WHERE id = 1",
        ),
    ],
)
def test_metadata_only_drift_on_errors_and_notes(
    synthetic_sources,
    synthetic_standard,
    synthetic_word_store,
    tmp_path,
    section,
    request_key,
    record,
    table,
    drift_sql,
):
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump({"request_schema": 1, "module": "a1/test-mod", section: [request_key]}), encoding="utf-8"
    )
    res = _build(synthetic_sources, synthetic_standard, synthetic_word_store, req_file)
    source = res["pack"][section][0]["source"]
    assert source["table"] == table and len(source["row_sha256"]) == 64
    assert res["pack"]["built_with"]["sources_db"] == sources.aggregate_digest([(f"{table}:1", source["row_sha256"])])

    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert (res["status"], res["warnings"]) == ("ok", [])

    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute(drift_sql)
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert res["status"] == "warning"
    assert res["errors"] == []  # the copied values still match; only the row's identity moved
    assert any(codes.SOURCE_CHANGED in w and record in w for w in res["warnings"])
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert res["status"] == "failed"
    assert res["cited_rows_drifted"] == [record]


def test_legacy_pack_and_tampered_identities(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))
    pack_path = synthetic_word_store / "test-mod.yaml"
    built = yaml.safe_load(pack_path.read_text(encoding="utf-8"))

    # file-v1: a 64-hex file digest and no scheme validates, but is a legacy identity.
    legacy = yaml.safe_load(pack_path.read_text(encoding="utf-8"))
    legacy["built_with"].pop("sources_db_scheme")
    legacy["built_with"]["sources_db"] = "b" * 64
    legacy["texts"][0]["source"].pop("row_sha256")
    lock.write(pack_path, lock.yaml_bytes(legacy))
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert res["status"] == "warning"
    assert res["sources_db_scheme"] == "file-v1"
    assert any(codes.LEGACY_IDENTITY in w for w in res["warnings"])
    assert res["errors"] == []
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert res["status"] == "failed"
    assert any(codes.LEGACY_IDENTITY in e for e in res["errors"])

    # rows-v2 with a cited record lacking row_sha256: absence is tampering.
    missing = yaml.safe_load(lock.yaml_bytes(built))
    missing["texts"][0]["source"].pop("row_sha256")
    lock.write(pack_path, lock.yaml_bytes(missing))
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert res["status"] == "failed"
    assert any(codes.FORM_MISMATCH in e and "no row_sha256" in e for e in res["errors"])

    # A hand-edited row_sha256 no longer aggregates to built_with.sources_db.
    edited = yaml.safe_load(lock.yaml_bytes(built))
    edited["texts"][0]["source"]["row_sha256"] = "0" * 64
    lock.write(pack_path, lock.yaml_bytes(edited))
    res = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert res["status"] == "failed"
    assert any(codes.LOCK_MISMATCH in e and "aggregate" in e for e in res["errors"])


def test_changed_text_fails_with_both_values(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    """Changed text -> fails with both values."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "errors": [
                    {
                        "id": "E-001",
                        "source": {
                            "table": "ua_gec_errors",
                            "error": "synthetic-bad",
                            "correct": "synthetic-good",
                        },
                        "pattern": "Learner error pattern",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )

    src.close()

    # Simulate error row change in source DB
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE ua_gec_errors SET error = 'mutated-bad' WHERE id = 1")

    src2 = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = verify.verify_pack(
        "a1",
        "test-mod",
        evidence_dir=synthetic_word_store,
        sources_instance=src2,
        offline=True,
    )
    src2.close()
    assert res["status"] == "failed"
    err_str = " ".join(res["errors"])
    assert codes.ERROR_MISMATCH in err_str
    # Both expected and got values must appear
    assert "synthetic-bad" in err_str
    assert "mutated-bad" in err_str


def test_error_from_gec_found_by_pair(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    """An error from GEC found by its pair -> fields copied, nothing else."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "errors": [
                    {
                        "id": "E-001",
                        "source": {
                            "table": "ua_gec_errors",
                            "error": "synthetic-bad",
                            "correct": "synthetic-good",
                        },
                        "pattern": "Explanation pattern",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )
    assert res["status"] == "ok"
    err_rec = res["pack"]["errors"][0]
    assert err_rec["id"] == "E-001"
    assert err_rec["source"]["table"] == "ua_gec_errors"
    assert err_rec["source"]["id"] == 1
    assert len(err_rec["source"]["row_sha256"]) == 64
    assert set(err_rec["source"]) == {"table", "id", "row_sha256"}
    assert err_rec["incorrect"] == "synthetic-bad"
    assert err_rec["correct"] == "synthetic-good"
    assert err_rec["error_type"] == "Grammar"
    assert err_rec["pattern"] == "Explanation pattern"


def test_error_pair_matching_zero_or_two_rows_fails(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """A pair matching zero or two rows -> build fails."""
    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)

    # 1. Zero rows
    req_zero = tmp_path / "req_zero.yaml"
    req_zero.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "errors": [
                    {
                        "id": "E-001",
                        "source": {
                            "table": "ua_gec_errors",
                            "error": "nonexistent",
                            "correct": "nonexistent",
                        },
                        "pattern": "None",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as exc_zero:
        pack.build_pack("a1", "test-mod", req_zero, evidence_dir=synthetic_word_store, sources_instance=src)
    assert codes.INVALID_REQUEST in str(exc_zero.value)

    # 2. Two rows
    req_two = tmp_path / "req_two.yaml"
    req_two.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "errors": [
                    {
                        "id": "E-002",
                        "source": {
                            "table": "ua_gec_errors",
                            "error": "synthetic-dup-err",
                            "correct": "synthetic-dup-corr",
                        },
                        "pattern": "Two rows match",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as exc_two:
        pack.build_pack("a1", "test-mod", req_two, evidence_dir=synthetic_word_store, sources_instance=src)
    assert codes.INVALID_REQUEST in str(exc_two.value)


def test_style_guide_copied_as_note_never_as_error(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """A style-guide note -> copied as a note, never as an error."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "notes": [{"id": "N-001", "source": {"table": "style_guide", "id": 1}}],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )
    assert res["status"] == "ok"
    assert "notes" in res["pack"]
    assert "errors" not in res["pack"]
    note_rec = res["pack"]["notes"][0]
    assert note_rec["id"] == "N-001"
    assert note_rec["word"] == "synthetic-note-word"
    assert note_rec["text"] == "synthetic note explanation text"
    assert note_rec["source"]["table"] == "style_guide"
    assert note_rec["source"]["id"] == 1
    assert set(note_rec["source"]) == {"table", "id", "row_sha256"}


def test_unsupported_id_dropped_from_previous_build(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """A U- id present in the previous build and absent now -> unsupported_dropped."""
    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)

    # First build with U-001 and U-002
    req1 = tmp_path / "req1.yaml"
    req1.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "unsupported": [
                    {"id": "U-001", "claim": "claim 1", "searches": [{"tool": "search", "query": "q1"}]},
                    {"id": "U-002", "claim": "claim 2", "searches": [{"tool": "search", "query": "q2"}]},
                ],
            }
        ),
        encoding="utf-8",
    )
    pack.build_pack("a1", "test-mod", req1, evidence_dir=synthetic_word_store, sources_instance=src, offline=True)

    # Second build drops U-002
    req2 = tmp_path / "req2.yaml"
    req2.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "unsupported": [{"id": "U-001", "claim": "claim 1", "searches": [{"tool": "search", "query": "q1"}]}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError) as exc:
        pack.build_pack("a1", "test-mod", req2, evidence_dir=synthetic_word_store, sources_instance=src, offline=True)
    assert codes.UNSUPPORTED_DROPPED in str(exc.value)
    assert "U-002" in str(exc.value)


def test_video_with_offline_checked_null_verify_not_checked(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, monkeypatch,
):
    """Offline records retain checked: null, and strict verification checks local audio from bytes."""
    audio = tmp_path / "site/public/audio/model.wav"
    audio.parent.mkdir(parents=True)
    with wave.open(str(audio), "wb") as clip:
        clip.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        clip.writeframes(b"\0\0" * 80)
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "videos": [
                    {
                        "id": "V-001",
                        "url": "https://example.com/video",
                        "channel": "corpus-channel",
                        "use": "Video usage description",
                    },
                    {
                        "id": "V-002",
                        "url": "/audio/model.wav",
                        "channel": "audio-publisher",
                        "use": "Listen to a model",
                        "audio_source": {"author": "Speaker", "url": "https://example.com/audio"},
                    },
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )
    assert res["status"] == "ok"
    assert [record["checked"] for record in res["pack"]["videos"]] == [None, None]

    # Verify offline reports not_checked without failing
    v_res = verify.verify_pack(
        "a1",
        "test-mod",
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
        strict=False,
    )
    assert v_res["status"] == "ok"
    assert set(v_res["not_checked"]) == {"V-001", "V-002"}

    remote = {
        "http_status": 200, "final_url": "https://example.com/video",
        "content_type": "text/html", "date": "2026-09-22",
    }
    (tmp_path / "schemas").symlink_to(pack.REPO_ROOT / "schemas", target_is_directory=True)
    monkeypatch.setattr(pack, "REPO_ROOT", tmp_path)
    with patch.object(src, "check_url", return_value=remote) as check_url:
        online = pack.build_pack(
            "a1", "test-mod", req_file, evidence_dir=synthetic_word_store, plans_dir=tmp_path / "plans",
            sources_instance=src,
        )
    check_url.assert_called_once_with("https://example.com/video", timeout=10.0)
    assert online["status"] == "ok"
    assert [record["checked"] for record in online["pack"]["videos"]] == [remote, None]

    with patch.object(src, "check_url", return_value=remote) as check_url:
        checked = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, sources_instance=src, strict=True,
        )
    check_url.assert_called_once_with("https://example.com/video", timeout=10.0)
    assert checked["status"] == "ok", checked["errors"]
    assert [(row["id"], row["outcome"]) for row in checked["url_checks"]] == [("V-001", "ok"), ("V-002", "ok")]
    assert checked["url_checks"][1]["content_type"].startswith("audio/")

    audio.write_bytes(b"not an audio file")
    with patch.object(src, "check_url", return_value=remote):
        bad = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, sources_instance=src, strict=True,
        )
    assert bad["status"] == "failed"
    assert any("local asset does not have an audio MIME type" in error for error in bad["errors"])

    outside = tmp_path / "outside.wav"
    audio.rename(outside)
    audio.symlink_to(outside)
    with patch.object(src, "check_url", return_value=remote):
        escaped = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, sources_instance=src, strict=True,
        )
    assert escaped["status"] == "failed"
    assert any("local audio file is outside site/public" in error for error in escaped["errors"])


def test_open_unsupported_summary_count_non_zero_under_strict_only(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """An open unsupported -> summary count, non-zero under --strict only."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "unsupported": [
                    {"id": "U-001", "claim": "unsupported claim", "searches": [{"tool": "s", "query": "q"}]}
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )

    # 1. Non-strict: status ok, open count in summary
    res_normal = verify.verify_pack(
        "a1",
        "test-mod",
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
        strict=False,
    )
    assert res_normal["status"] == "ok"
    assert res_normal["unsupported_open_count"] == 1

    # 2. Strict (online mocked): fails non-zero
    with patch(
        "scripts.curriculum.evidence.sources.check_url",
        return_value={"http_status": 200, "final_url": "url", "content_type": "text/html", "date": "2026-09-22"},
    ):
        res_strict = verify.verify_pack(
            "a1",
            "test-mod",
            evidence_dir=synthetic_word_store,
            sources_instance=src,
            offline=False,
            strict=True,
        )
    assert res_strict["status"] == "failed"
    assert any(codes.OPEN_UNSUPPORTED in err for err in res_strict["errors"])


def test_pack_with_words_fails(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    """A pack with words: -> fails."""
    pack_path = synthetic_word_store / "test-mod.yaml"
    bad_doc = {
        "evidence_schema": 1,
        "module": "a1/test-mod",
        "built_with": {
            "mcp_commit": "a" * 40,
            "sources_db": "b" * 64,
            "vesum": "c" * 64,
            "trie": "d" * 64,
            "ulif_forms": "pending",
            "standard_sha256": "e" * 64,
        },
        "words": [{"id": "W-001", "lemma": "forbidden"}],
    }
    lock.write(pack_path, lock.yaml_bytes(bad_doc))

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = verify.verify_pack("a1", "test-mod", evidence_dir=synthetic_word_store, sources_instance=src, offline=True)
    assert res["status"] == "failed"
    assert any(codes.WORDS_FIELD_FORBIDDEN in err for err in res["errors"])


def test_determinism_two_builds_byte_identical(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    """Determinism: two builds from same request are byte-identical."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-001",
                        "source": {"table": "textbooks", "chunk_id": "chunk-1"},
                        "span": {"first_words": "synthetic-first", "last_words": "synthetic-last"},
                        "supports": "Deterministic check.",
                    }
                ],
                "standard": [{"id": "S-001", "lines": "1-3"}],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    dir1 = tmp_path / "ev1"
    dir2 = tmp_path / "ev2"

    pack.build_pack("a1", "test-mod", req_file, evidence_dir=dir1, sources_instance=src, offline=True)
    pack.build_pack("a1", "test-mod", req_file, evidence_dir=dir2, sources_instance=src, offline=True)

    bytes1 = (dir1 / "test-mod.yaml").read_bytes()
    bytes2 = (dir2 / "test-mod.yaml").read_bytes()
    assert bytes1 == bytes2
    assert (dir1 / "test-mod.yaml.lock").read_bytes() == (dir2 / "test-mod.yaml.lock").read_bytes()


def test_db_opened_readonly(synthetic_sources):
    """Database opened read-only."""
    conn = sources.open_readonly(synthetic_sources)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("INSERT INTO style_guide (id, word, text) VALUES (99, 'fail', 'fail')")
    conn.close()


def test_file_modes(synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path):
    """Atomic write sets file modes to 0o644."""
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-001",
                        "source": {"table": "textbooks", "chunk_id": "chunk-1"},
                        "span": {"first_words": "synthetic-first", "last_words": "synthetic-last"},
                        "supports": "Mode test.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    src = sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard)
    res = pack.build_pack(
        "a1",
        "test-mod",
        req_file,
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )
    p = Path(res["pack_path"])
    mode = oct(p.stat().st_mode & 0o777)
    assert mode == "0o644"


def _texts_only_request(tmp_path) -> Path:
    req_file = tmp_path / "req.yaml"
    req_file.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-001",
                        "source": {"table": "textbooks", "chunk_id": "chunk-1"},
                        "span": {"first_words": "synthetic-first", "last_words": "synthetic-last"},
                        "supports": "VESUM identity check.",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return req_file


@pytest.mark.parametrize("location", ["core", "incidental", "recycled", "uses"])
@pytest.mark.parametrize("proper_name", [False, True])
def test_pack_verify_gloss_gate_names_record_and_exempts_proper_names(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, location, proper_name
):
    plan_path = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1" / "test-mod.yaml"
    plan_path.write_text(yaml.safe_dump({location: ["W-001"]}))
    if proper_name:
        store_path = synthetic_word_store / "_words.yaml"
        doc = yaml.safe_load(store_path.read_text())
        doc["words"][0]["forms"][0]["tags"] += ":prop"
        lock.write(store_path, lock.yaml_bytes(doc))
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as api:
        pack.build_pack(
            "a1",
            "test-mod",
            _texts_only_request(tmp_path),
            evidence_dir=synthetic_word_store,
            sources_instance=api,
            offline=True,
        )
        result = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, sources_instance=api, offline=True
        )
    if proper_name:
        assert result["errors"] == []
        assert result["status"] == "ok"
    else:
        assert result["status"] == "failed"
        assert any(f"{codes.GLOSS_MISSING}: a1/test-mod W-001 (synthetic)" in error for error in result["errors"])


def test_texts_only_build_without_vesum_records_null(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """A pack build never opens a missing VESUM file and does not invent its hash."""
    missing_vesum = tmp_path / "absent-vesum.db"
    src = sources.Sources(sources_db=synthetic_sources, vesum_db=missing_vesum, standard_path=synthetic_standard)
    pack.build_pack(
        "a1",
        "test-mod",
        _texts_only_request(tmp_path),
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )

    built_with = yaml.safe_load((synthetic_word_store / "test-mod.yaml").read_text(encoding="utf-8"))["built_with"]
    assert built_with["vesum"] is None
    assert "russian_patterns" not in built_with
    assert not missing_vesum.exists()


def test_build_with_vesum_records_its_content_hash(
    synthetic_sources, synthetic_vesum, synthetic_standard, synthetic_word_store, tmp_path
):
    """When the VESUM file exists the pack keeps its real identity hash."""
    src = sources.Sources(sources_db=synthetic_sources, vesum_db=synthetic_vesum, standard_path=synthetic_standard)
    pack.build_pack(
        "a1",
        "test-mod",
        _texts_only_request(tmp_path),
        evidence_dir=synthetic_word_store,
        sources_instance=src,
        offline=True,
    )

    built_with = yaml.safe_load((synthetic_word_store / "test-mod.yaml").read_text(encoding="utf-8"))["built_with"]
    expected = sources.Sources(vesum_db=synthetic_vesum)._vesum_identity()[0]
    assert built_with["vesum"] == expected
    assert len(built_with["russian_patterns"]) == 64


@pytest.mark.parametrize("content", [None, "sources: [", "sources: []"])
def test_pack_verify_reports_registry_unreadable(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, monkeypatch, content
):
    _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path))
    registry_path = tmp_path / "registry.yaml"
    if content is not None:
        registry_path.write_text(content)
    monkeypatch.setattr(publication, "REGISTRY_PATH", registry_path)
    result = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert result["status"] == "failed"
    assert any(error.startswith("publication_registry_unreadable:") for error in result["errors"])


@pytest.mark.parametrize("segment", [None, "00:05–00:12"])
def test_video_models_round_trip_from_request_and_verify(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, segment
):
    models = {"letters": ["А", "ґ", "ї", "дж", "дз"], "words": ["W-001"], "segment": segment}
    req = {
        "request_schema": 1,
        "module": "a1/test-mod",
        "videos": [
            {
                "id": "V-001",
                "url": "https://example.com/video",
                "channel": "corpus-channel",
                "use": "Free text does not attest a model.",
                "models": models,
            }
        ],
    }
    req_path = tmp_path / "req.yaml"
    req_path.write_text(yaml.safe_dump(req, allow_unicode=True))
    built = _build(synthetic_sources, synthetic_standard, synthetic_word_store, req_path)
    assert built["pack"]["videos"][0]["models"] == models
    assert _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)["status"] == "ok"


@pytest.mark.parametrize(
    "mutation",
    ["unknown_word", "missing_store", "latin", "russian", "phrase", "apostrophe", "malformed", "bad_segment"],
)
def test_verify_video_models_rejects_unknown_words_and_invalid_letters(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, mutation
):
    req = {
        "request_schema": 1,
        "module": "a1/test-mod",
        "videos": [
            {
                "id": "V-001",
                "url": "https://example.com/video",
                "channel": "corpus-channel",
                "use": "Free text",
                "models": {"letters": ["А"], "words": ["W-001"], "segment": None},
            }
        ],
    }
    req_path = tmp_path / "req.yaml"
    req_path.write_text(yaml.safe_dump(req, allow_unicode=True))
    built = _build(synthetic_sources, synthetic_standard, synthetic_word_store, req_path)
    doc = built["pack"]
    models = doc["videos"][0]["models"]
    if mutation == "unknown_word":
        models["words"] = ["W-999"]
    elif mutation == "missing_store":
        # A missing store is simulated without deleting the fixture file.
        (synthetic_word_store / "_words.yaml").write_text("null")
    elif mutation == "malformed":
        models["letters"] = [None]
    elif mutation == "bad_segment":
        models["segment"] = "00:05-00:12"
    else:
        models["letters"] = [{"latin": "A", "russian": "ы", "phrase": "А а", "apostrophe": "’"}[mutation]]
    lock.write(synthetic_word_store / "test-mod.yaml", lock.yaml_bytes(doc))
    result = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert result["status"] == "failed", result
    if mutation == "unknown_word":
        assert any("W-999" in error and "word store" in error for error in result["errors"])
    elif mutation == "missing_store":
        assert any(codes.SOURCE_UNAVAILABLE in error and "video models" in error for error in result["errors"])
    else:
        assert any("schema error" in error for error in result["errors"])


def test_publication_quote_and_listening_models_verify_and_assemble_together(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path
):
    """A single built pack retains listening models and renders an admitted quote."""
    from scripts.build.fresh.assemble import _render_urok_markdown, assemble_expanded_document
    from scripts.build.fresh.listening import model_target

    book = "1-klas-bukvar-zaharijchuk-2025-1"
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET source_file=? WHERE chunk_id='chunk-1'", (book,))
    request_path = _text_request(tmp_path)
    request = yaml.safe_load(request_path.read_text())
    models = {"letters": ["А"], "words": ["W-001"], "segment": "00:05–00:12"}
    request["videos"] = [
        {
            "id": "V-001",
            "url": "https://example.com/video",
            "channel": "corpus-channel",
            "use": "Listen before choosing.",
            "models": models,
        }
    ]
    request_path.write_text(yaml.safe_dump(request, allow_unicode=True))
    built = _build(synthetic_sources, synthetic_standard, synthetic_word_store, request_path)
    pack_doc = built["pack"]
    words = yaml.safe_load((synthetic_word_store / "_words.yaml").read_text())
    plan = {
        "arc_ref": {"level": "a1", "position": 1},
        "lessons": [
            {
                "n": 1,
                "steps": [{"id": "s1", "needs": ["quote"], "evidence": ["T-001", "V-001"]}],
                "videos": [{"evidence": "V-001", "use": "Listen before choosing."}],
            }
        ],
    }
    plan_path = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1" / "test-mod.yaml"
    plan_path.write_text(yaml.safe_dump(plan))
    verified = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=False)
    assert verified["status"] == "ok", verified
    assert pack_doc["videos"][0]["models"] == models
    assert model_target("А", "V-001", pack_doc, words) == ("А", None)
    draft = {
        "status": "ok",
        "steps": [{"id": "s1", "blocks": [{"kind": "quote", "ref": "T-001"}, {"kind": "video", "ref": "V-001"}]}],
    }
    expanded, provenance = assemble_expanded_document(draft, plan, pack_doc, words, "a1", "test-mod", 1)
    markdown, _units = _render_urok_markdown(draft, expanded, pack_doc, words)
    quote = pack_doc["texts"][0]
    assert f"> {quote['quote']}" in markdown
    assert publication.quote_attribution(quote) in markdown
    assert pack_doc["videos"][0]["url"] in markdown
    assert {"T-001", "V-001"} <= {span["ref"] for span in provenance["spans"]}


@pytest.mark.parametrize(
    "statuses,outcome,expected",
    [
        ([200], "ok", "ok"),
        ([403], "bot_blocked", "failed"),
        ([401], "bot_blocked", "failed"),
        ([429, 200], "ok", "ok"),
        ([503], "unverifiable", "failed"),
        ([429], "unverifiable", "failed"),
        ([404], "dead_link", "failed"),
        ([410], "dead_link", "failed"),
        ([204], "unverifiable", "failed"),
    ],
)
def test_strict_url_checks_report_distinct_outcome(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, monkeypatch, statuses, outcome, expected
):
    from tests.curriculum.evidence.test_linkcheck import link_server

    monkeypatch.setattr(sources.time, "sleep", lambda delay: None)
    with link_server(statuses, reject_old_agent=True) as (url, _):
        req = {
            "request_schema": 1,
            "module": "a1/test-mod",
            "videos": [{"id": "V-001", "url": url, "channel": "test", "use": "Local test"}],
        }
        request = tmp_path / "request.yaml"
        request.write_text(yaml.safe_dump(req))
        assert _build(synthetic_sources, synthetic_standard, synthetic_word_store, request)["status"] == "ok"
        result = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert result["status"] == expected, result
    assert result["url_checks"][0]["outcome"] == outcome
    if expected == "failed":
        assert any(error.startswith(outcome + ":") for error in result["errors"]), result


def test_strict_timeout_is_unverifiable(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, monkeypatch
):
    req = {
        "request_schema": 1,
        "module": "a1/test-mod",
        "videos": [{"id": "V-001", "url": "https://example.com/video", "channel": "test", "use": "Test"}],
    }
    request = tmp_path / "request.yaml"
    request.write_text(yaml.safe_dump(req))
    _build(synthetic_sources, synthetic_standard, synthetic_word_store, request)

    def timeout(*args, **kwargs):
        raise ConnectionError("synthetic timeout after retries")

    monkeypatch.setattr(sources, "check_url", timeout)
    result = _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)
    assert result["status"] == "failed"
    assert result["url_checks"] == [{"id": "V-001", "outcome": "unverifiable"}]
    assert any(error.startswith("unverifiable:") for error in result["errors"])


@pytest.mark.parametrize("bad_store", ["null", "words: [", "unavailable"])
def test_gloss_gate_word_store_load_failure_is_one_infrastructure_error(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, bad_store, monkeypatch
):
    plan_path = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1" / "test-mod.yaml"
    plan_path.write_text(yaml.safe_dump({"core": ["W-001", "W-002"]}))
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as api:
        pack.build_pack(
            "a1",
            "test-mod",
            _texts_only_request(tmp_path),
            evidence_dir=synthetic_word_store,
            sources_instance=api,
            offline=True,
        )
        store_path = synthetic_word_store / "_words.yaml"
        if bad_store == "unavailable":
            original_read = Path.read_text

            def unreadable(path, *args, **kwargs):
                if path == store_path:
                    raise OSError("synthetic unreadable store")
                return original_read(path, *args, **kwargs)

            monkeypatch.setattr(Path, "read_text", unreadable)
        else:
            store_path.write_text(bad_store)
        result = verify.verify_pack(
            "a1",
            "test-mod",
            evidence_dir=synthetic_word_store,
            plans_dir=plan_path.parent,
            sources_instance=api,
            offline=True,
        )
    assert result["status"] == "failed"
    assert len(result["errors"]) == 1
    assert result["errors"][0].startswith(codes.SOURCE_UNAVAILABLE + ":")
    assert "word-store gloss gate" in result["errors"][0]
    assert not any(codes.GLOSS_MISSING in error for error in result["errors"])


@pytest.mark.parametrize(
    "case,code",
    [
        ("within_budget", None),
        ("repeated_over_lesson_budget", "excerpt_lesson_budget"),
        ("private_transcript", "owned_quote_refused"),
        ("inflated_denominator", "excerpt_denominator_drift"),
    ],
)
def test_pack_verify_owned_excerpt_budget_and_private_refusal(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path, monkeypatch, case, code
):
    """#10106: an admitted synthetic gloss prints within budget; overage, private kinds and drift refuse."""
    file = "owned-oho-a1-transcripts" if case == "private_transcript" else "ulp-1-00-lesson-notes"
    chunk_id = f"{file}_l0001_w001"
    section = "synthetic lead synthetic-first middle text synthetic-last synthetic tail " + "f" * 5000
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET source_file=?, chunk_id=? WHERE chunk_id='chunk-1'", (file, chunk_id))
        conn.execute("UPDATE textbook_sections SET source_file=?, full_text=? WHERE section_id=10", (file, section))
    built = _build(synthetic_sources, synthetic_standard, synthetic_word_store, _text_request(tmp_path, chunk_id))
    quote = built["pack"]["texts"][0]["quote"]
    registry = publication.load_registry()
    right = registry[file]["publish"]
    right["canonical_chars"] = len(section) + (1 if case == "inflated_denominator" else 0)
    if case != "private_transcript":
        right["admitted_excerpts"] = [
            {
                "chunk_id": chunk_id,
                "sha256": hashlib.sha256(quote.encode("utf-8")).hexdigest(),
                "kind": "gloss",
                "unit": 10,
                "unit_chars": len(section),
            }
        ]
    registry_path = tmp_path / "registry.yaml"
    registry_path.write_text(yaml.safe_dump({"sources": registry}, allow_unicode=True), encoding="utf-8")
    monkeypatch.setattr(publication, "REGISTRY_PATH", registry_path)
    course = tmp_path / "course"
    (course / "site/src/data").mkdir(parents=True)
    (course / "site/src/data/lexicon-sentence-inventory.json").write_text('{"rows": []}')
    (course / "site/src/data/lexicon-daily-pool.json").write_text("[]")
    monkeypatch.setattr(publication, "REPO_ROOT", course)
    steps = [{"id": f"s{n}", "needs": ["quote"], "evidence": ["T-001"]} for n in (1, 2, 3)]
    plan_dir = tmp_path / "plans"
    plan_dir.mkdir()
    plan = {"lessons": [{"n": 1, "steps": steps if case == "repeated_over_lesson_budget" else steps[:1]}]}
    (plan_dir / "test-mod.yaml").write_text(yaml.safe_dump(plan))
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        result = verify.verify_pack(
            "a1", "test-mod", evidence_dir=synthetic_word_store, plans_dir=plan_dir, sources_instance=src, offline=True
        )
    if code is None:
        assert result["status"] == "ok", result["errors"]
    else:
        assert result["status"] == "failed"
        assert any(error.startswith(code + ":") for error in result["errors"]), result["errors"]


def picture_pair(root, count=2):
    """Distinct fixture assets, each pinned to its own bytes."""
    from PIL import Image

    images = []
    colors = ("orange", "green", "red", "blue", "purple", "gray", "pink", "yellow")
    for i, color in enumerate(colors[:count], 1):
        path = root / f"site/public/card-{i}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (20, 20), color).save(path)
        images.append({
            "id": f"I-{i}", "file": path.relative_to(root).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "depicts": ["W-001"], "alt_en": f"Solid {color} square", "label_en": f"Card {i}", "text_inside": "",
        })
    images[0].update(
        origin="sourced", author="Fixture artist", owner="Fixture archive", source_url="https://example.org/art",
        license="CC-BY-4.0", license_url="https://creativecommons.org/licenses/by/4.0/", adapted=False,
    )
    for i, image in enumerate(images[1:], 2):
        image.update(
            origin="drawn", maker="Learn Ukrainian", tool="Pillow", style="Flat colour",
            blind_check={"receipt_id": f"fixture-check-{i}", "reviewer": "Independent fixture reviewer",
                         "image_sha256": image["sha256"], "verdict": "pass", "observed_en": image["alt_en"],
                         "text_inside": ""},
        )
    return images


def test_picture_pack_binds_plan_credit_and_bytes_at_build_and_strict_verify(
    synthetic_sources, synthetic_standard, synthetic_word_store, tmp_path,
):
    """A changed local file or a re-locked record for another cue must invalidate the pack."""
    from scripts.curriculum.evidence import lesson_lock

    images = picture_pair(tmp_path)
    plans = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    plan = {"lessons": [{"n": 1, "inventory": {}, "steps": [{"id": "s1", "evidence": ["I-2", "I-1"]}]}]}
    (plans / "test-mod.yaml").write_text(yaml.safe_dump(plan))
    request = tmp_path / "request.yaml"

    def build(rows):
        request.write_text(yaml.safe_dump({"request_schema": 1, "module": "a1/test-mod", "images": rows}))
        return pack.build_pack("a1", "test-mod", request, sources_instance=src, plans_dir=plans,
                               evidence_dir=synthetic_word_store, repo_root=tmp_path)

    def verify_images():
        return _verify(synthetic_sources, synthetic_standard, synthetic_word_store, strict=True)

    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        result = build(images)
        assert result["pack"]["images"] == images
        assert verify_images()["status"] == "ok"
        lesson = lesson_lock.compute_lesson_lock(
            "a1", "test-mod", plan_dict=plan, evidence_dir=synthetic_word_store, plans_dir=tmp_path / "plans",
        )["lessons"][0]
        assert lesson["records"] == [{"id": row["id"], "sha256": pack.record_hash(row, row["id"])} for row in images]
        for rows, reason in [
            (images[:1], "I-2"), ([images[0], images[0]], "duplicate"),
            ([images[0], dict(images[1], id="I-3")], "I-3"),
            ([dict(images[0], depicts=["W-999"]), images[1]], "W-999"),
            ([dict(images[0], author=" "), images[1]], "invalid_request"),
            ([dict(images[0], owner="unknown"), images[1]], "invalid_request"),
            ([images[0], dict(images[1], tool="unspecified")], "invalid_request"),
            ([dict(images[0], license="unknown"), images[1]], "invalid_request"),
            ([dict(images[0], license_url="https://example.org/unrelated"), images[1]], "license"),
            ([dict(images[0], file="site/public/../other.png"), images[1]], "invalid_request"),
            ([dict(images[0], text_inside="answer"), images[1]], "invalid_request"),
            ([dict(images[0], alt_en=chr(0x410)), images[1]], "invalid_request"),
            ([images[0], dict(images[1], author="invented")], "invalid_request"),
            ([images[0], dict(images[1], blind_check={})], "invalid_request"),
            ([images[0], dict(images[1], tool="Independent fixture reviewer")], "blind"),
        ]:
            with pytest.raises(ValueError, match=reason):
                build(rows)
        pack_path = synthetic_word_store / "test-mod.yaml"
        changed = dict(images[1], style="Changed style")
        assert pack.record_hash(changed, "I-2") != lesson["records"][1]["sha256"]
        lock.write(pack_path, lock.yaml_bytes(dict(result["pack"], images=[images[0], dict(images[1], id="I-3")])))
        assert any("I-3" in err for err in verify_images()["errors"])
        build(images)
        path = tmp_path / images[1]["file"]
        path.write_bytes((tmp_path / images[0]["file"]).read_bytes())
        assert any(codes.LOCK_MISMATCH in err for err in verify_images()["errors"])
        with pytest.raises(ValueError, match=codes.LOCK_MISMATCH):
            build(images)
        with pytest.raises(ValueError, match="blind"):
            build([images[0], dict(images[1], sha256=images[0]["sha256"])])
        outside = tmp_path / "other.png"
        path.rename(outside)
        with pytest.raises(ValueError, match=codes.SOURCE_UNAVAILABLE):
            build(images)
        path.symlink_to(outside)
        assert any(codes.SOURCE_UNAVAILABLE in err for err in verify_images()["errors"])


@pytest.mark.parametrize("plan_text", ["", "false", "lessons: [42]", "lessons: [{steps: [{evidence: [null]}]}]", "["])
def test_bad_plan_shape_fails_pack_build_with_an_input_error(tmp_path, plan_text):
    plans = tmp_path / "curriculum/l2-uk-en/lesson-plans" / "a1"
    (plans / "test-mod.yaml").write_text(plan_text)
    request = tmp_path / "request.yaml"
    request.write_text(yaml.safe_dump({"request_schema": 1, "module": "a1/test-mod", "images": picture_pair(tmp_path)}))
    with pytest.raises(ValueError, match="invalid_request: malformed picture plan"):
        pack.build_pack("a1", "test-mod", request, repo_root=tmp_path)
