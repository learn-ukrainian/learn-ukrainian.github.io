"""Tests for fresh build engine Part E2 preflight verification and gap reports (#8431 §4, §7 row 0)."""

import json
import stat
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

from scripts.build.fresh.preflight import preflight_lesson
from scripts.curriculum.evidence import lock, publication

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def clean_word_store():
    return {
        "words": [
            {
                "id": "W-001",
                "lemma": "слово",
                "pos": "noun",
                "forms": [
                    {
                        "form": "слово",
                        "tags": "noun:inanim:n:v_naz",
                        "stressed": "сло́во",
                        "stress_source": "vesum",
                        "learner": True,
                    },
                    {
                        "form": "слова",
                        "tags": "noun:inanim:n:v_rod",
                        "stressed": "сло́ва",
                        "stress_source": "vesum",
                        "learner": True,
                    },
                ],
            }
        ]
    }


@pytest.fixture
def clean_pack():
    return {
        "evidence_schema": 1,
        "module": "a1/clean-mod",
        "built_with": {
            "mcp_commit": "0" * 40,
            "sources_db": "0" * 64,
            "vesum": "0" * 64,
            "trie": "0" * 64,
            "ulif_forms": "0" * 64,
            "standard_sha256": "0" * 64,
        },
        "texts": [
            {
                "id": "T-001",
                "source": {
                    "kind": "textbook",
                    "file": "f.txt",
                    "grade": 1,
                    "author": "Author",
                    "section_id": 1,
                    "page": 1,
                    "chunk_id": "c1",
                },
                "quote": "attested culture text",
                "sha256": "0" * 64,
                "supports": "Culture point",
            },
            {
                "id": "T-002",
                "source": {
                    "kind": "textbook",
                    "file": "f.txt",
                    "grade": 1,
                    "author": "Author",
                    "section_id": 1,
                    "page": 1,
                    "chunk_id": "c2",
                },
                "quote": "attested quote text",
                "sha256": "0" * 64,
                "supports": "Quote point",
            },
        ],
        "examples": [
            {
                "id": "EX-001",
                "source": {
                    "kind": "textbook",
                    "file": "f.txt",
                    "grade": 1,
                    "author": "Author",
                    "section_id": 1,
                    "page": 1,
                    "chunk_id": "c3",
                },
                "text": "attested example",
                "sha256": "0" * 64,
                "sentence_ref": {"words": ["W-001"]},
            }
        ],
        "errors": [
            {
                "id": "E-001",
                "source": {
                    "table": "ua_gec_errors",
                    "id": 1,
                },
                "incorrect": "bad",
                "correct": "good",
                "error_type": "grammar",
                "pattern": "pattern",
            }
        ],
        "videos": [
            {
                "id": "V-001",
                "url": "https://example.com/v1",
                "channel": "Channel",
                "use": "intro",
                "checked": None,
            }
        ],
    }


def test_preflight_example_need(clean_word_store, clean_pack):
    """Example need passes when EX- is cited and present; fails when missing."""
    plan_entry = {
        "steps": [{"id": "s1", "needs": ["example"], "ref": "EX-001"}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res = preflight_lesson(plan_entry, pack=clean_pack, word_store=clean_word_store)
    assert res.passed is True
    assert res.gaps == []

    # Missing EX-
    plan_entry_bad = {
        "steps": [{"id": "s1", "needs": ["example"], "ref": "EX-999"}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res_bad = preflight_lesson(plan_entry_bad, pack=clean_pack, word_store=clean_word_store)
    assert res_bad.passed is False
    assert any(g.need == "example" and g.step == "s1" for g in res_bad.gaps)


def test_preflight_quote_need_publication_right_gap(clean_word_store, clean_pack):
    """An unregistered source remains a publication_right gap."""
    plan_entry = {
        "steps": [{"id": "s1", "needs": ["quote"], "explains": ["T-002"]}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res = preflight_lesson(plan_entry, pack=clean_pack, word_store=clean_word_store)
    assert res.passed is False
    assert len(res.gaps) == 1
    assert res.gaps[0].step == "s1"
    assert res.gaps[0].need == "publication_right"


def test_preflight_quote_with_publish_allowed_true_still_produces_gap(clean_word_store):
    """Pack-provided publication rights cannot grant permission."""
    pack_with_allowed = {
        "texts": [
            {
                "id": "T-002",
                "source": {
                    "table": "textbooks",
                    "chunk_id": "c2",
                    "publish": {"allowed": True, "limit_chars": 500, "attribution": "Source"},
                },
                "text": "attested quote text",
            },
        ],
    }
    plan_entry = {
        "steps": [{"id": "s1", "needs": ["quote"], "explains": ["T-002"]}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res = preflight_lesson(plan_entry, pack=pack_with_allowed, word_store=clean_word_store)
    assert res.passed is False
    assert any(g.need == "publication_right" for g in res.gaps)


@pytest.mark.parametrize(
    "file,quote,page,code",
    [
        ("1-klas-bukvar-zaharijchuk-2025-1", "x" * 800, 39, None),
        ("1-klas-bukvar-zaharijchuk-2025-1", "x" * 801, 39, "publication_limit"),
        ("ulp-1-00-lesson-notes", "Synthetic excerpt", 39, "owned_quote_refused"),
        ("not-registered", "Synthetic excerpt", 39, "publication_right"),
        ("1-klas-bukvar-zaharijchuk-2025-1", "Synthetic excerpt", None, "publication_attribution"),
        ("1-klas-bukvar-zaharijchuk-2025-1", "Synthetic excerpt", 0, "publication_attribution"),
    ],
)
def test_preflight_registry_quote_policy(clean_word_store, clean_pack, file, quote, page, code):
    rec = clean_pack["texts"][1]
    rec["source"].update(file=file, page=page)
    rec["quote"] = quote
    lesson = {"steps": [{"id": "s1", "needs": ["quote"], "ref": "T-002"}]}
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store)
    assert result.passed is (code is None)
    if code:
        assert result.gaps[0].need == "publication_right"
        assert result.gaps[0].detail.startswith(code + ":")


def test_preflight_explicit_empty_registry_refuses(clean_word_store, clean_pack):
    clean_pack["texts"][1]["source"]["file"] = "1-klas-bukvar-zaharijchuk-2025-1"
    lesson = {"steps": [{"id": "s1", "needs": ["quote"], "ref": "T-002"}]}
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store, source_registry={})
    assert not result.passed
    assert result.gaps[0].detail.startswith("publication_right:")


def test_preflight_preserves_registry_unreadable_reason(clean_word_store, clean_pack, tmp_path, monkeypatch):
    monkeypatch.setattr(publication, "REGISTRY_PATH", tmp_path / "missing.yaml")
    lesson = {"steps": [{"id": "s1", "needs": ["quote"], "ref": "T-002"}]}
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store)
    assert not result.passed
    assert result.gaps[0].detail.startswith("publication_registry_unreadable:")


def test_preflight_record_kind_mismatch_fails(clean_word_store, clean_pack):
    """Finding 3 / MAJOR A: A record found in a list that does not match the need fails as a kind gap."""
    # First verify clean_pack is valid against evidence-pack-v1 schema
    schema = json.loads((REPO_ROOT / "schemas/evidence-pack-v1.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    assert validator.is_valid(clean_pack), "clean_pack fixture must validate against evidence-pack-v1 schema"

    # 1. Step needs 'example' (expected list: 'examples'), but cites T-001 (found in 'texts')
    plan_entry_example_mismatch = {
        "steps": [{"id": "s1", "needs": ["example"], "evidence": ["T-001"]}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res1 = preflight_lesson(plan_entry_example_mismatch, pack=clean_pack, word_store=clean_word_store)
    assert res1.passed is False
    assert any(
        g.need == "example" and "found in list 'texts'" in g.detail and "expected 'examples'" in g.detail
        for g in res1.gaps
    )

    # 2. Step needs 'culture' (expected list: 'texts'), but cites EX-001 (found in 'examples')
    plan_entry_culture_mismatch = {
        "steps": [{"id": "s1", "needs": ["culture"], "explains": ["EX-001"]}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res2 = preflight_lesson(plan_entry_culture_mismatch, pack=clean_pack, word_store=clean_word_store)
    assert res2.passed is False
    assert any(
        g.need == "culture" and "found in list 'examples'" in g.detail and "expected 'texts'" in g.detail
        for g in res2.gaps
    )


def test_preflight_missing_pack_or_words_fails_closed(clean_word_store, clean_pack):
    """Finding 3: a missing pack or word store fails closed."""
    plan_entry = {"steps": [{"id": "s1"}], "inventory": {"vocabulary": {"core": []}}}
    res_no_pack = preflight_lesson(plan_entry, pack=None, word_store=clean_word_store)
    assert res_no_pack.passed is False
    assert any(g.need == "pack_missing" for g in res_no_pack.gaps)

    res_no_words = preflight_lesson(plan_entry, pack=clean_pack, word_store=None)
    assert res_no_words.passed is False
    assert any(g.need == "words_missing" for g in res_no_words.gaps)


def test_preflight_lock_verification(tmp_path, clean_word_store, clean_pack):
    """Finding 3: pack and word store lock verification via lock.check."""
    pack_file = tmp_path / "mod.yaml"
    pack_file.write_text(yaml.safe_dump(clean_pack), encoding="utf-8")
    words_file = tmp_path / "_words.yaml"
    words_file.write_text(yaml.safe_dump(clean_word_store), encoding="utf-8")

    # Missing lock sidecars
    plan_entry = {"steps": [{"id": "s1"}], "inventory": {"vocabulary": {"core": []}}}
    res = preflight_lesson(
        plan_entry,
        pack=clean_pack,
        word_store=clean_word_store,
        pack_path=pack_file,
        words_path=words_file,
    )
    assert res.passed is False
    assert any(g.need in ("pack_lock", "words_lock") for g in res.gaps)

    # Now create valid lock sidecars
    lock.write(pack_file)
    lock.write(words_file)
    res_locked = preflight_lesson(
        plan_entry,
        pack=clean_pack,
        word_store=clean_word_store,
        pack_path=pack_file,
        words_path=words_file,
    )
    assert res_locked.passed is True


def test_preflight_error_need(clean_word_store, clean_pack):
    """Error need passes when E- is present in pack; fails when missing."""
    plan_entry = {
        "steps": [{"id": "s1", "needs": ["error"], "practice": ["a1"]}],
        "activities": [{"id": "a1", "type": "error-correction", "error_refs": ["E-001"]}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res = preflight_lesson(plan_entry, pack=clean_pack, word_store=clean_word_store)
    assert res.passed is True

    plan_entry_bad = {
        "steps": [{"id": "s1", "needs": ["error"], "practice": ["a1"]}],
        "activities": [{"id": "a1", "type": "error-correction", "error_refs": ["E-999"]}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res_bad = preflight_lesson(plan_entry_bad, pack=clean_pack, word_store=clean_word_store)
    assert res_bad.passed is False
    assert any(g.need == "error" for g in res_bad.gaps)


def test_preflight_paradigm_need(clean_word_store, clean_pack):
    """Paradigm need passes when word and forms exist; fails when missing or pending stress."""
    plan_entry = {
        "steps": [
            {
                "id": "s1",
                "needs": ["paradigm"],
                "paradigm": {"id": "P-01", "word": "W-001", "forms": ["noun:inanim:n:v_naz"]},
            }
        ],
        "inventory": {"vocabulary": {"core": []}},
    }
    res = preflight_lesson(plan_entry, pack=clean_pack, word_store=clean_word_store)
    assert res.passed is True

    # Word store with pending stress form
    pending_store = {
        "words": [
            {
                "id": "W-001",
                "lemma": "слово",
                "forms": [
                    {
                        "form": "слово",
                        "tags": "noun:inanim:n:v_naz",
                        "stressed": None,
                        "stress_source": "pending",
                        "learner": True,
                    },
                ],
            }
        ]
    }
    res_pending = preflight_lesson(plan_entry, pack=clean_pack, word_store=pending_store)
    assert res_pending.passed is False
    assert any(
        g.need == "cited_form_stress_pending"
        and "word_store:" in g.detail
        and "'слово' (noun:inanim:n:v_naz)" in g.detail
        for g in res_pending.gaps
    )


def test_preflight_cited_forms_pending_stress(clean_pack):
    """R-23: A cited form with stress_source == 'pending' fails preflight."""
    store_pending = {
        "words": [
            {
                "id": "W-010",
                "lemma": "тест",
                "forms": [
                    {
                        "form": "тест",
                        "tags": "noun:inanim:m:v_naz",
                        "stress_source": "pending",
                        "learner": True,
                    },
                    {
                        "form": "теста",
                        "tags": "noun:inanim:m:v_rod",
                        "stress_source": "pending",
                        "learner": True,
                    },
                ],
            }
        ]
    }
    plan_entry = {
        "steps": [{"id": "s1"}],
        "inventory": {
            "vocabulary": {
                "core": [
                    {"evidence": "W-010", "lemma": "тест", "forms": ["noun:inanim:m:v_naz", "noun:inanim:m:v_rod"]}
                ]
            }
        },
    }
    res = preflight_lesson(plan_entry, pack=clean_pack, word_store=store_pending)
    assert res.passed is False
    assert [g.need for g in res.gaps] == ["cited_form_stress_pending"] * 2
    assert all(g.detail.startswith("word_store: cited form") for g in res.gaps)
    assert "'тест' (noun:inanim:m:v_naz)" in res.gaps[0].detail
    assert "'теста' (noun:inanim:m:v_rod)" in res.gaps[1].detail


@pytest.mark.parametrize(
    ("use", "pending", "expected_gaps"),
    [
        ("activity_target", True, ["cited_form_stress_pending"]),
        ("recycled", True, ["cited_form_stress_pending"]),
        ("activity_target", False, []),
    ],
)
def test_preflight_printed_form_outside_core_cannot_escape_stress_check(
    clean_word_store, clean_pack, use, pending, expected_gaps
):
    word = clean_word_store["words"][0]
    lemma_form, other_form = word["forms"]
    # This inflection is absent from the plan in all three cases.
    other_form.update(stress_source="pending", stressed=None)
    if pending:
        lemma_form.update(stress_source="pending", stressed=None)
    else:
        word["forms"].append(
            {
                **lemma_form,
                "tags": f"{other_form['tags']}:subst",
                "learner": False,
                "markers": ["subst"],
                "stress_source": "pending",
                "stressed": None,
            }
        )
    plan_entry = {
        "steps": [{"id": "s1", "practice": ["a1"]}],
        "inventory": {"vocabulary": {"core": []}},
        "activities": [{"id": "a1", "type": "group-sort", "placement": "workbook"}],
    }
    if use == "activity_target":
        plan_entry["activities"][0]["targets"] = [word["id"]]
    else:
        plan_entry["inventory"]["vocabulary"]["recycled"] = [word["id"]]

    result = preflight_lesson(plan_entry, pack=clean_pack, word_store=clean_word_store)

    assert result.passed is (not pending)
    assert [gap.need for gap in result.gaps] == expected_gaps
    for gap in result.gaps:
        assert word["id"] in gap.detail
        assert lemma_form["tags"] in gap.detail


def test_homograph_list_restricted_to_lesson_words(clean_pack):
    """Finding 12: Homograph list is computed over the lesson's allowed words rather than entire _words.yaml."""
    store = {
        "words": [
            {
                "id": "W-001",
                "lemma": "замок",
                "forms": [
                    {
                        "form": "замок",
                        "tags": "noun:inanim:m:v_naz",
                        "stressed": "за́мок",
                        "stress_source": "vesum",
                        "learner": True,
                    }
                ],
            },
            {
                "id": "W-002",
                "lemma": "замок",
                "forms": [
                    {
                        "form": "замок",
                        "tags": "noun:inanim:m:v_naz",
                        "stressed": "замо́к",
                        "stress_source": "vesum",
                        "learner": True,
                    }
                ],
            },
            {
                "id": "W-003",
                "lemma": "стіл",
                "forms": [
                    {
                        "form": "стіл",
                        "tags": "noun:inanim:m:v_naz",
                        "stressed": "сті́л",
                        "stress_source": "vesum",
                        "learner": True,
                    }
                ],
            },
        ]
    }
    # Lesson inventory cites only W-003 ('стіл'), not W-001/W-002 ('замок')
    plan_entry = {
        "steps": [{"id": "s1"}],
        "inventory": {"vocabulary": {"core": [{"evidence": "W-003", "lemma": "стіл"}]}},
    }
    res = preflight_lesson(plan_entry, pack=clean_pack, word_store=store)
    # Even though store has ambiguous "замок", the lesson only allows "стіл", so homographs is empty
    assert res.homographs == []
    assert res.homograph_count == 0

    # If lesson cites W-001 and W-002, "замок" appears in homographs
    plan_entry_with_homograph = {
        "steps": [{"id": "s1"}],
        "inventory": {
            "vocabulary": {
                "core": [
                    {"evidence": "W-001", "lemma": "замок"},
                    {"evidence": "W-002", "lemma": "замок"},
                ]
            }
        },
    }
    res2 = preflight_lesson(plan_entry_with_homograph, pack=clean_pack, word_store=store)
    assert "замок" in res2.homographs
    assert res2.homograph_count == 1


def test_failed_preflight_writes_gap_report_atomically(tmp_path, clean_word_store, clean_pack):
    """Failed preflight writes gap report atomically with mode 0o644 (#8431 §4, Findings 4 & 11)."""
    gap_file = tmp_path / "gap_report.yaml"
    plan_entry = {
        "steps": [{"id": "s2", "needs": ["example"], "ref": "EX-missing"}],
        "inventory": {"vocabulary": {"core": []}},
    }
    res = preflight_lesson(plan_entry, pack=clean_pack, word_store=clean_word_store, gap_report_path=gap_file)
    assert res.passed is False
    assert res.status == "evidence_gap"
    assert gap_file.is_file()

    # Check file permissions are 0o644
    mode = stat.S_IMODE(gap_file.stat().st_mode)
    assert mode == 0o644

    content = yaml.safe_load(gap_file.read_text(encoding="utf-8"))
    assert content["status"] == "evidence_gap"
    assert len(content["gaps"]) == 1
    assert content["gaps"][0]["step"] == "s2"
    assert content["gaps"][0]["need"] == "example"


def _publishable_quote(pack: dict, quote: str) -> dict:
    """A quote need on T-002 whose source the registry permits, carrying quote bytes (#9487 C12)."""
    record = pack["texts"][1]
    record["source"].update(file="1-klas-bukvar-zaharijchuk-2025-1", page=39)
    record["quote"] = quote
    return {"steps": [{"id": "s1", "needs": ["quote"], "ref": "T-002"}]}


@pytest.mark.parametrize(
    "quote,detail",
    [
        ("слово  слова", "private_use: quote T-002 U+F0FC"),
        ("слово [сло¾во]", "transcription_symbol: quote T-002 '[сло¾во]' holds"),
        ("слово Pidruchnyk.com.ua", "watermark: quote T-002 'Pidruchnyk.com.ua'"),
        ("слово еркало", "not_in_vesum: quote T-002 prints 'еркало'"),
    ],
)
def test_preflight_rejects_damaged_quote_bytes(clean_word_store, clean_pack, quote, detail):
    lesson = _publishable_quote(clean_pack, quote)
    result = preflight_lesson(
        lesson, pack=clean_pack, word_store=clean_word_store, quote_word_lookup=lambda words: set()
    )
    assert not result.passed
    assert [gap.need for gap in result.gaps] == ["quote_bytes"]
    assert result.gaps[0].detail.startswith(detail), result.gaps[0].detail


def test_preflight_accepts_clean_quote_bytes_without_a_lookup_for_store_words(clean_word_store, clean_pack):
    def lookup(words: list[str]) -> set[str]:
        raise AssertionError(f"store words and syllables need no lookup: {words}")

    lesson = _publishable_quote(clean_pack, "Сло-во, слова [ = • – ] [сло′во] сло-\nво ма")
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store, quote_word_lookup=lookup)
    assert result.passed, result.gaps


def test_preflight_unreadable_vesum_is_a_gap_not_a_pass(clean_word_store, clean_pack):
    from scripts.curriculum.validate import quote_bytes

    def unavailable(words: list[str]) -> set[str]:
        raise quote_bytes.VesumUnavailable("no database")

    lesson = _publishable_quote(clean_pack, "слово мамою")
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store, quote_word_lookup=unavailable)
    assert not result.passed
    assert result.gaps[0].need == "quote_bytes"
    assert result.gaps[0].detail.startswith("vesum_unavailable: no database")


def _activity_hosted_quote(pack: dict, quote: str) -> dict:
    """T-002 is printed only as an activity's quote host: no step needs a quote (#9487 C12, review round 8)."""
    pack["texts"][1]["quote"] = quote
    return {
        "steps": [{"id": "s1", "practice": []}, {"id": "s2", "practice": ["a1"]}],
        "activities": [{"id": "a1", "focus": "kind: comprehension; host: {kind: quote, ref: T-002}."}],
    }


def test_preflight_unreadable_vesum_for_an_activity_hosted_quote_is_a_gap(clean_word_store, clean_pack):
    from scripts.curriculum.validate import quote_bytes

    def unavailable(words: list[str]) -> set[str]:
        raise quote_bytes.VesumUnavailable("no database")

    lesson = _activity_hosted_quote(clean_pack, "слово мамою")
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store, quote_word_lookup=unavailable)
    assert not result.passed
    assert [(gap.step, gap.need) for gap in result.gaps] == [("s2", "quote_bytes")]
    assert result.gaps[0].detail.startswith("vesum_unavailable: no database")


def test_preflight_checks_the_bytes_of_an_activity_hosted_quote(clean_word_store, clean_pack):
    lesson = _activity_hosted_quote(clean_pack, "слово ")
    result = preflight_lesson(
        lesson, pack=clean_pack, word_store=clean_word_store, quote_word_lookup=lambda words: set()
    )
    assert [(gap.step, gap.detail) for gap in result.gaps] == [("s2", "private_use: quote T-002 U+F0FC")]


@pytest.mark.parametrize(
    "case,code",
    [
        ("within_budget", None),
        ("repeated_over_lesson_budget", "excerpt_lesson_budget"),
        ("over_course_cap_through_site_data", "excerpt_course_budget"),
        ("private_transcript", "owned_quote_refused"),
    ],
)
def test_preflight_owned_excerpt_budget_and_private_refusal(
    clean_word_store, clean_pack, tmp_path, monkeypatch, case, code
):
    """#10106: preflight refuses over-budget and private-kind owned excerpts before any writer call."""
    import hashlib

    file = "owned-oho-a1-transcripts" if case == "private_transcript" else "ulp-1-00-lesson-notes"
    rec = clean_pack["texts"][1]
    rec["quote"] = "Synthetic gloss line"
    rec["source"].update(file=file, chunk_id=f"{file}_l0001_w001")
    registry = publication.load_registry()
    if case != "private_transcript":
        registry[file]["publish"]["admitted_excerpts"] = [
            {
                "chunk_id": rec["source"]["chunk_id"],
                "sha256": hashlib.sha256(rec["quote"].encode("utf-8")).hexdigest(),
                "kind": "gloss",
                "unit": 1,
                "unit_chars": 3000,
            }
        ]
    site = tmp_path / "site/src/data"
    site.mkdir(parents=True)
    rows = [{"sentence": "s" * 1990, "provenance": {"locator": f"{file}_l0002_w001"}}]
    (site / "lexicon-sentence-inventory.json").write_text(
        json.dumps({"rows": rows if case == "over_course_cap_through_site_data" else []})
    )
    (site / "lexicon-daily-pool.json").write_text("[]")
    monkeypatch.setattr(publication, "REPO_ROOT", tmp_path)
    steps = [{"id": f"s{n}", "needs": ["quote"], "ref": "T-002"} for n in (1, 2, 3)]
    lesson = {"n": 1, "steps": steps if case == "repeated_over_lesson_budget" else steps[:1]}
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store, source_registry=registry)
    assert result.passed is (code is None), result.gaps
    if code:
        assert any(g.need == "publication_right" and g.detail.startswith(code + ":") for g in result.gaps)


def test_preflight_recap_only_print_with_unreadable_registry_is_a_gap(
    clean_word_store, clean_pack, tmp_path, monkeypatch
):
    """#10106: a recap print has no quote need, so the registry check must not fall through to a pass."""
    monkeypatch.setattr(publication, "REGISTRY_PATH", tmp_path / "missing.yaml")
    lesson = {"n": 1, "steps": [{"id": "s1", "evidence": ["T-002"], "task": {"learner_reads": ["T-002"]}}]}
    result = preflight_lesson(lesson, pack=clean_pack, word_store=clean_word_store)
    assert not result.passed
    assert any(gap.detail.startswith("publication_registry_unreadable:") for gap in result.gaps)


def test_preflight_multi_form_tag_checks_selected_form_stress(clean_pack):
    """Defect class (#13994): preflight fails on unselected post-preposition pronoun form or misses pending stress on the chosen form of several."""

    def _pronoun_store(plain_pending: bool, post_prep_pending: bool) -> dict:
        plain = {
            "form": "його",
            "tags": "noun:unanim:m:v_zna:pron:pers:3",
            "stress_source": "pending" if plain_pending else "trie",
            "learner": True,
            "markers": [],
        }
        if not plain_pending:
            plain["stressed"] = "його́"
        post_prep = {
            "form": "нього",
            "tags": "noun:unanim:m:v_zna:pron:pers:3",
            "stress_source": "pending" if post_prep_pending else "trie",
            "learner": True,
            "markers": [],
        }
        if not post_prep_pending:
            post_prep["stressed"] = "ньо́го"
        return {
            "words": [
                {
                    "id": "W-003",
                    "lemma": "він",
                    "forms": [
                        {
                            "form": "він",
                            "tags": "noun:unanim:m:v_naz:pron:pers:3",
                            "stressed": "він",
                            "stress_source": "none",
                            "learner": True,
                            "markers": [],
                        },
                        plain,
                        post_prep,
                    ],
                },
                {
                    "id": "W-202",
                    "lemma": "дитина",
                    "forms": [
                        {
                            "form": "дитина",
                            "tags": "noun:anim:f:v_naz",
                            "stressed": "дити́на",
                            "stress_source": "trie",
                            "learner": True,
                            "markers": [],
                        },
                        {
                            "form": "дитини",
                            "tags": "noun:anim:p:v_naz",
                            "stressed": "дити́ни",
                            "stress_source": "trie",
                            "learner": True,
                            "markers": [],
                        },
                        {
                            "form": "діти",
                            "tags": "noun:anim:p:v_naz",
                            "stress_source": "pending",
                            "learner": True,
                            "markers": [],
                        },
                    ],
                },
            ]
        }

    plan_core_and_paradigm = {
        "steps": [
            {
                "id": "s1",
                "needs": ["paradigm"],
                "paradigm": {"id": "P-1", "word": "W-003", "forms": ["noun:unanim:m:v_zna:pron:pers:3"]},
            }
        ],
        "inventory": {
            "vocabulary": {"core": [{"evidence": "W-003", "lemma": "він", "forms": ["noun:unanim:m:v_zna:pron:pers:3"]}]}
        },
    }

    # Plain 'його' settled, post-preposition 'нього' pending -> passes both core and paradigm checks.
    ok_res = preflight_lesson(
        plan_core_and_paradigm, pack=clean_pack, word_store=_pronoun_store(plain_pending=False, post_prep_pending=True)
    )
    assert ok_res.passed is True, ok_res.gaps

    # Plain 'його' pending, post-preposition 'нього' settled -> still fails for 'його' in both core and paradigm.
    pending_plain = preflight_lesson(
        plan_core_and_paradigm, pack=clean_pack, word_store=_pronoun_store(plain_pending=True, post_prep_pending=False)
    )
    assert pending_plain.passed is False
    assert [g.need for g in pending_plain.gaps] == ["cited_form_stress_pending", "cited_form_stress_pending"]
    assert all("'його'" in g.detail for g in pending_plain.gaps)

    # Chosen form of several non-pronoun forms ('діти') has pending stress -> still fails.
    plan_multi_pending = {
        "steps": [{"id": "s1"}],
        "inventory": {
            "vocabulary": {"core": [{"evidence": "W-202", "lemma": "дитина", "forms": ["noun:anim:p:v_naz"]}]}
        },
    }
    multi_res = preflight_lesson(
        plan_multi_pending, pack=clean_pack, word_store=_pronoun_store(plain_pending=False, post_prep_pending=True)
    )
    assert multi_res.passed is False
    assert [g.need for g in multi_res.gaps] == ["cited_form_stress_pending"]
    assert "'діти'" in multi_res.gaps[0].detail


def test_one_available_picture_never_hides_a_missing_or_changed_cue(tmp_path, clean_word_store):
    from tests.build.test_fresh_assemble import seed_publication_registry
    from tests.curriculum.evidence.test_pack import picture_pair

    seed_publication_registry(tmp_path)
    images = picture_pair(tmp_path)
    step = {"id": "s1", "needs": ["image"], "evidence": ["I-1", "I-2"]}

    def preflight():
        return preflight_lesson({"steps": [step]}, pack={"images": images}, word_store=clean_word_store, repo_root=tmp_path)

    assert preflight().passed
    images[1]["depicts"] = ["W-999"]
    assert any(g.need == "image" and "W-999" in g.detail for g in preflight().gaps)
    images[1]["depicts"] = ["W-001"]
    step["evidence"].append("I-3")
    assert any(g.need == "image" and "I-3" in g.detail for g in preflight().gaps)
    step["evidence"] = []
    assert any(g.need == "image" for g in preflight().gaps)
    step.update(evidence=["I-1", "I-2"], needs=[])
    (tmp_path / images[1]["file"]).write_bytes(b"changed")
    assert any(g.need == "image" and "lock_mismatch" in g.detail for g in preflight().gaps)


@pytest.mark.parametrize("plan_text", [None, "", "[]", "lessons: [1]", "lessons: [{steps: [null]}]", "lessons: ["])
def test_unreadable_picture_plan_reports_a_gap_instead_of_crashing(tmp_path, clean_word_store, plan_text):
    from tests.build.test_fresh_assemble import seed_publication_registry
    from tests.curriculum.evidence.test_pack import picture_pair

    seed_publication_registry(tmp_path)
    if plan_text is not None:
        (tmp_path / "sample.yaml").write_text(plan_text)
    gap_report = tmp_path / "gaps.yaml"
    result = preflight_lesson(
        {"steps": [{"id": "s1", "needs": ["image"], "evidence": ["I-1"]}]},
        level="a1", slug="sample", plans_dir=tmp_path, repo_root=tmp_path, gap_report_path=gap_report,
        pack={"images": picture_pair(tmp_path, 1)}, word_store=clean_word_store,
    )
    assert not result.passed
    assert any(gap["need"] == "image" for gap in yaml.safe_load(gap_report.read_text())["gaps"])
