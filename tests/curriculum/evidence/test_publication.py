"""Exact-source permission, attribution, and publication-vs-grounding regressions."""

import json
import re

import pytest
import yaml

from scripts.curriculum.evidence import publication

BOOK = "1-klas-bukvar-zaharijchuk-2025-1"
ULP = [f"ulp-{i}-00-lesson-notes" for i in range(1, 7)]
OWNED_EXCERPT = [
    "owned-fmu-1-premium",
    "owned-oho-a1-transcripts",
    "owned-oho-a1-workbook",
    "owned-ulp-charts",
    "owned-yak-inozemtsi-kozaka-riatuvaly",
]
# Registry-admitted excerpts only (#10106); with no admission every excerpt still refuses.
EXCERPT = sorted([*ULP, *OWNED_EXCERPT])
PRIVATE = [*ULP, "anna-ohoiko-1000-words-2nd-ed", "anna-ohoiko-500-verbs"]


def record(file=BOOK, quote="Synthetic excerpt", page=39):
    return {"id": "T-001", "source": {"kind": "textbook", "file": file, "page": page}, "quote": quote}


def test_policy_denominator_and_private_denials():
    entries = publication.load_registry()
    assert publication.excerpt_sources() == EXCERPT
    excerpt = {key: entries.pop(key) for key in EXCERPT}
    assert all(entry["publish"]["allowed"] is True for entry in excerpt.values())
    allowed = {key: entry for key, entry in entries.items() if entry["publish"]["allowed"]}
    assert len(allowed) == 162
    unconfirmed = {key for key, entry in entries.items() if entry["publish"].get("reason") == "title_unconfirmed"}
    assert unconfirmed == {"9-klas-tekhnolohiyi-bilenko-2026"}
    assert len(allowed) + len(unconfirmed) == 163
    assert {entry["grade"] for entry in allowed.values()} == set(range(1, 12))
    assert {key for key, entry in entries.items() if not entry["publish"]["allowed"] and key not in unconfirmed} == {
        "anna-ohoiko-1000-words-2nd-ed",
        "anna-ohoiko-500-verbs",
    }
    for key, entry in allowed.items():
        assert entry["file"] == key
        assert entry["publish"] == {
            "allowed": True,
            "limit_chars": 800,
            "attribution": "ukrainian-short",
        }


def test_attribution_and_exact_character_boundary():
    attribution = publication.quote_attribution(record(quote="x" * 800))
    assert attribution == "Захарійчук, «Українська мова. Буквар», 1 клас, ч. 1, 2025, с. 37"
    with pytest.raises(ValueError, match=r"^publication_limit:"):
        publication.quote_attribution(record(quote="x" * 801))
    # Unicode characters, not UTF-8 bytes; whitespace is counted, never stripped.
    assert publication.quote_attribution(record(quote="é" * 800)) == attribution
    with pytest.raises(ValueError, match=r"^publication_limit:"):
        publication.quote_attribution(record(quote="é" * 800 + " "))


def test_pdf_page_index_is_not_printed_as_the_book_page():
    rec = record(file="5-klas-ukrmova-zabolotnyi-2023", page=86)

    assert publication.quote_attribution(rec) == "Заболотний, «Українська мова», 5 клас, 2022, с. 83"
    assert rec["source"]["page"] == 86
    spread = record(file="3-klas-informatyka-morze-2025", page=30)
    assert publication.quote_attribution(spread).endswith(", с. 50–51")


def test_registry_file_without_page_mapping_prints_a_guessed_page(tmp_path):
    """Defect class: a registry file added without a page mapping is cited at its PDF index."""
    entries = publication.load_registry()
    path = tmp_path / "registry.yaml"
    del entries[BOOK]["printed_page_offset"]
    for folio, readable in ((None, False), ("present", False), ("absent", True)):
        if folio is not None:
            entries[BOOK]["printed_folio"] = folio
        path.write_text(yaml.safe_dump({"sources": entries}, allow_unicode=True))
        if readable:
            assert publication.quote_attribution(record(), publication.load_registry(path)).endswith(", с. 39")
        else:
            with pytest.raises(ValueError, match=rf"^publication_registry_unreadable: {BOOK} lacks"):
                publication.load_registry(path)
    entries[BOOK]["printed_page_offset"] = 2
    path.write_text(yaml.safe_dump({"sources": entries}, allow_unicode=True))
    with pytest.raises(ValueError, match=r"^publication_registry_unreadable:"):
        publication.load_registry(path)
    no_folio = record(file="4-klas-ukrayinska-mova-kravtsova-2021-1", page=39)
    assert publication.quote_attribution(no_folio).endswith(", с. 39")


@pytest.mark.parametrize(
    "file,year,chunk,citation",
    [
        (
            "5-klas-ukrmova-zabolotnyi-2023",
            2022,
            "s0003",
            "Заболотний, «Українська мова», 5 клас, 2022, с. 9",
        ),
        (
            "7-klas-tekhnolohiyi-bilenko-2024",
            2023,
            "s0001",
            "Біленко, «Технології», 7 клас, 2023, с. 11",
        ),
        (
            "9-klas-zarubizhna-literatura-kovbasenko-2026",
            2025,
            "s0000",
            "Ковбасенко, «Зарубіжна література», 9 клас, 2025, с. 11",
        ),
    ],
)
def test_citation_uses_imprint_year_instead_of_file_or_pack_year(file, year, chunk, citation):
    entries = publication.load_registry()
    entry = entries[file]
    proof = entry["year_provenance"]
    assert entry["year"] == proof["imprint_year"] == year
    assert proof["chunk_id"] == f"{file}_{chunk}"
    assert proof["status"] == "confirmed"
    assert proof["file_id_year"] != year
    rec = record(file=file, page=12)
    rec["source"]["year"] = proof["file_id_year"]
    assert publication.quote_attribution(rec) == publication.source_attribution(rec) == citation


def test_year_checks_cover_candidates_without_inventing_missing_imprints():
    entries = publication.load_registry()
    candidates = {key: entry for key, entry in entries.items() if key not in {*PRIVATE, *EXCERPT}}
    assert len(candidates) == 163
    for key, entry in candidates.items():
        proof = entry["year_provenance"]
        assert proof["source_file"] == key
        if proof["status"] == "confirmed":
            assert proof["imprint_year"] == entry["year"]
            assert proof["chunk_id"].startswith(f"{key}_s")
            assert str(entry["year"]) in proof["year_text"]
            assert proof["basis"] in {"catalogue_entry", "colophon_print_date", "title_page_imprint"}
            assert proof["page"] > 0
        else:
            assert proof["status"] == "unconfirmed"
            assert proof["checked_chunk_ids"]
            assert proof["searches"] == ["УДК", "ISBN", "Навчальне видання"]
            assert "imprint_year" not in proof
    withheld = entries["9-klas-tekhnolohiyi-bilenko-2026"]
    assert withheld["title"] is None
    assert withheld["title_search"]["status"] == "unconfirmed"
    assert "Пелагейченко" in withheld["title_search"]["searches"]
    with pytest.raises(ValueError, match=r"^publication_right:"):
        publication.quote_attribution(record(file=withheld["file"]))


@pytest.mark.parametrize("file", [*PRIVATE, "unregistered", BOOK + ".txt"])
def test_denied_and_unregistered_sources(file):
    rec = record(file)
    rec["source"]["publish"] = {"allowed": True, "limit_chars": 9999, "attribution": "Fake"}
    with pytest.raises(ValueError, match=r"^owned_quote_refused:" if file in PRIVATE else r"^publication_right:"):
        publication.quote_attribution(rec)


@pytest.mark.parametrize("mutation", ["page", "author", "title", "year", "grade", "template"])
def test_attribution_is_required(mutation):
    entries = publication.load_registry()
    rec = record()
    if mutation == "page":
        rec["source"]["page"] = None
    elif mutation == "template":
        entries[BOOK]["publish"]["attribution"] = "Source"
    else:
        entries[BOOK][mutation] = None
    with pytest.raises(ValueError, match=r"^publication_attribution:"):
        publication.quote_attribution(rec, entries)


@pytest.mark.parametrize(
    "right", [{}, {"allowed": "true"}, {"allowed": True, "limit_chars": True}, {"allowed": True, "limit_chars": 0}]
)
def test_malformed_right_fails_closed(right):
    entries = publication.load_registry()
    entries[BOOK]["publish"] = right
    with pytest.raises(ValueError, match=r"^publication_right:"):
        publication.quote_attribution(record(), entries)


def test_source_kind_and_registry_identity_cannot_be_spoofed():
    rec = record()
    rec["source"]["kind"] = "literary"
    with pytest.raises(ValueError, match=r"^publication_right:"):
        publication.quote_attribution(rec)
    entries = publication.load_registry()
    entries[BOOK]["file"] = "another-source"
    with pytest.raises(ValueError, match=r"^publication_right:"):
        publication.quote_attribution(record(), entries)


@pytest.mark.parametrize("content", ["sources: []", "[]", "sources: [", "sources: null", "sources: {book: null}"])
def test_unavailable_or_malformed_registry(tmp_path, content):
    path = tmp_path / "registry.yaml"
    with pytest.raises(ValueError, match=r"^publication_registry_unreadable:"):
        publication.load_registry(path)
    path.write_text(content)
    with pytest.raises(ValueError, match=r"^publication_registry_unreadable:"):
        publication.load_registry(path)


def test_registry_is_reread_after_permission_withdrawal(tmp_path):
    entries = publication.load_registry()
    path = tmp_path / "registry.yaml"
    path.write_text(yaml.safe_dump({"sources": entries}))
    assert publication.quote_attribution(record(), publication.load_registry(path))
    entries[BOOK]["publish"]["allowed"] = False
    path.write_text(yaml.safe_dump({"sources": entries}))
    with pytest.raises(ValueError, match=r"^publication_right:"):
        publication.quote_attribution(record(), publication.load_registry(path))


def test_quoted_records_separates_grounding():
    lesson = {
        "steps": [
            {"id": "s1", "needs": ["quote"], "evidence": ["T-001"], "explains": ["T-002"], "ref": "T-003"},
            {"id": "s2", "needs": ["culture"], "explains": ["T-004"]},
        ]
    }
    expected = {"T-001": "s1", "T-002": "s1", "T-003": "s1"}
    assert publication.quoted_records(lesson) == expected
    assert publication.quoted_records({"lessons": [lesson]}) == expected


@pytest.mark.parametrize("field", ["grade", "page"])
@pytest.mark.parametrize("value", [0, -1, True, "1", 1.5, None])
def test_positive_integer_grade_and_page(field, value):
    entries = publication.load_registry()
    rec = record()
    (entries[BOOK] if field == "grade" else rec["source"])[field] = value
    with pytest.raises(ValueError, match=r"^publication_attribution:"):
        publication.quote_attribution(rec, entries)


def test_every_allowed_source_has_confirmed_human_bibliography():
    for key, entry in publication.load_registry().items():
        if not entry["publish"]["allowed"] or key in EXCERPT:
            continue
        pdf_page = 39
        width = entry.get("printed_pages_per_pdf_page", 1)
        first_page = pdf_page * width - entry.get("printed_page_offset", 0)
        page_label = str(first_page) if width == 1 else f"{first_page}–{first_page + 1}"
        citation = publication.quote_attribution(record(file=key, page=pdf_page))
        assert key not in citation
        assert not re.search(r"[A-Za-z]", citation)
        assert f"«{entry['title']}»" in citation
        assert citation.endswith(f", с. {page_label}")
        assert entry["title_provenance"].get("heading") or entry["title_provenance"].get("title_text")
        if re.search(r"-20\d\d-[12]$", key):
            assert entry["part"] in (1, 2)
            assert entry["title_provenance"]["part_label"]


def test_unconfirmed_title_cannot_publish_even_with_allow_claim():
    entries = publication.load_registry()
    entries[BOOK]["title_provenance"] = None
    with pytest.raises(ValueError, match=r"^publication_attribution:"):
        publication.quote_attribution(record(), entries)
    for key, entry in entries.items():
        if entry["publish"].get("reason") == "title_unconfirmed":
            with pytest.raises(ValueError, match=r"^publication_right:"):
                publication.quote_attribution(record(file=key), entries)


def test_grade_ranges_and_parts_are_recorded_data():
    entries = publication.load_registry()
    key = "10-11-klas-mystectvo-nazarenko-2018"
    assert entries[key]["grade"] == 10
    assert entries[key]["grade_end"] == 11
    assert publication.quote_attribution(record(file=key, page=12)) == "Назаренко, «Мистецтво», 10–11 клас, 2018, с. 11"
    entries[BOOK]["part"] = 7
    assert "ч. 7" in publication.quote_attribution(record(), entries)


@pytest.mark.parametrize(
    "field,value",
    [
        ("grade_end", 0),
        ("grade_end", "11"),
        ("part", 0),
        ("part", True),
        ("title", BOOK),
        ("title", "English"),
        ("author", "Author"),
    ],
)
def test_invalid_bibliography_cannot_reach_learner(field, value):
    entries = publication.load_registry()
    entries[BOOK][field] = value
    with pytest.raises(ValueError, match=r"^publication_attribution:"):
        publication.quote_attribution(record(), entries)


@pytest.mark.parametrize("file", PRIVATE)
def test_private_credits_are_registry_owned_and_never_quote_rights(file):
    entries = publication.load_registry()
    rec = record(file)
    rec["supports"] = rec["quote"] = "PRIVATE TEXT MUST NEVER PRINT"
    rec["source"]["resource_credit"] = {"title": "Spoof", "url": "https://example.com/"}
    citation = publication.resource_citation(rec)
    credit = entries[file]["resource_credit"]
    expected = f"{credit['author']}, «{credit['title']}»" if "author" in credit else credit["title"]
    assert citation["title"] == expected
    assert citation["url"] == credit["url"]
    assert citation["description"] == ""
    assert "PRIVATE" not in str(citation)
    with pytest.raises(ValueError, match="owned_quote_refused"):
        publication.quote_attribution(rec)


@pytest.mark.parametrize("file", ["uni-unregistered", "9-klas-tekhnolohiyi-bilenko-2026"])
def test_grounding_without_citation_metadata_needs_no_right(file):
    assert publication.resource_citation(record(file)) is None


def test_resource_bibliography_survives_quote_right_withdrawal():
    entries = publication.load_registry()
    entries[BOOK]["publish"]["allowed"] = False
    assert publication.resource_citation(record(), entries)["title"] == publication.source_attribution(
        record(), entries
    )


@pytest.mark.parametrize("credit", [{}, {"title": "", "url": "https://example.com/"}, {"title": "Credit", "url": None}])
def test_incomplete_resource_credit_is_omitted(credit):
    entries = publication.load_registry()
    entries[PRIVATE[0]]["resource_credit"] = credit
    assert publication.resource_citation(record(PRIVATE[0]), entries) is None


@pytest.mark.parametrize(
    "url", ["https://example.com/episode1/", "javascript:alert(1)", "https://www.ukrainianlessons.com/a>bad"]
)
def test_invalid_episode_url_does_not_reach_resource_description(url):
    rec = record(PRIVATE[0])
    rec["episode_url"] = url
    assert publication.resource_citation(rec)["description"] == ""


def test_textbook_resource_credit_never_publishes_author_supports():
    rec = record()
    rec["supports"] = "ZZauthor_supportsZZ"
    rec["source"]["author"] = "ZZuntrusted_authorZZ"
    citation = publication.resource_citation(rec)
    assert citation == {"title": publication.source_attribution(rec), "url": "", "description": ""}
    assert "ZZ" not in str(citation)


@pytest.mark.parametrize("slug,policy", list(publication.load_owned_rights().items()))
def test_every_owned_identity_denies_quotes_before_injected_registry(slug, policy):
    rec = record(slug)
    injected = {
        slug: {
            "file": slug,
            "kind": "textbook",
            "publish": {"allowed": True, "limit_chars": 800},
            "resource_credit": {"title": "Injected credit", "url": "https://example.com/"},
        }
    }
    with pytest.raises(ValueError, match=r"^owned_quote_refused:"):
        publication.quote_attribution(rec, injected)
    if policy["rights"] == "private_permission":
        with pytest.raises(ValueError, match=r"^private_citation_refused:"):
            publication.resource_citation(rec, injected)
        with pytest.raises(ValueError, match=r"^private_citation_refused:"):
            publication.source_attribution(rec, injected)
    else:
        assert publication.resource_citation(rec, {})["title"]


@pytest.mark.parametrize(
    "content",
    [
        "[]",
        "schema: 1\nsources: {}",
        "schema: 2\nsources: {x: {rights: owned_cite_only}}",
        "schema: 1\nsources: {x: {rights: unrestricted}}",
        "schema: 1\nsources: [",
        "schema: 1\nsources: {x: {rights: owned_cite_only, publish: true}}",
        "schema: 1\nsources: {x: {rights: private_permission, title: secret}}",
        "schema: 1\nsources: {x: {rights: owned_cite_only, title: null}}",
        "schema: 1\nsources: {x: {rights: owned_cite_only, author: []}}",
        "schema: 1\nsources:\n  x: {rights: private_permission}\n  x: {rights: owned_cite_only}",
    ],
)
def test_malformed_owned_rights_fail_closed_even_for_injected_grants(tmp_path, monkeypatch, content):
    path = tmp_path / "rights.yaml"
    monkeypatch.setattr(publication, "OWNED_RIGHTS_PATH", path)
    for operation in (publication.quote_attribution, publication.resource_citation, publication.source_attribution):
        with pytest.raises(ValueError, match=r"^owned_rights_unreadable:"):
            operation(record(), publication.load_registry())
    path.write_text(content)
    for operation in (publication.quote_attribution, publication.resource_citation, publication.source_attribution):
        with pytest.raises(ValueError, match=r"^owned_rights_unreadable:"):
            operation(record(), publication.load_registry())


def test_owned_rights_withdrawal_is_immediate(tmp_path, monkeypatch):
    path = tmp_path / "rights.yaml"
    monkeypatch.setattr(publication, "OWNED_RIGHTS_PATH", path)
    path.write_text("schema: 1\nsources: {synthetic: {rights: owned_cite_only, title: Synthetic work}}")
    rec = record("synthetic")
    assert publication.resource_citation(rec, {})["title"] == "Synthetic work"
    path.write_text("schema: 1\nsources: {synthetic: {rights: private_permission}}")
    with pytest.raises(ValueError, match="private_citation_refused"):
        publication.resource_citation(rec, {})


def test_protected_denominator_includes_skips_legacy_works_and_ulp_seasons():
    new_ids = {
        "oho-a1-workbook",
        "oho-a1-transcripts",
        "oho-a1-unit-audio",
        "yak-inozemtsi-kozaka-riatuvaly",
        "yak-inozemtsi-kozaka-riatuvaly-audio",
        "ulp-premium-audio-anki",
        "fmu-1-premium",
        "ulp-charts",
        "yabluko-advanced",
        "chytanka-chomuchka",
        "dyvovyzhni-pryhody-zvychainykh",
        "lehendy-pro-kozakiv",
        "unikalni-ukrainski-rechi",
        "vydatni-ukrainky",
        "paska",
        "hto-bachyv-khomiaka",
        "teacher-a-slides",
        "teacher-b-notes",
        "operator-study-files",
    }
    existing = {
        "anna-ohoiko-1000-words-2nd-ed",
        "anna-ohoiko-500-verbs",
        "pohribnyi-ukrainska-literaturna-vymova-1992",
        *(f"ulp-{i}-00-lesson-notes" for i in range(1, 7)),
    }
    entries = publication.load_owned_rights()
    assert set(entries) == {*(f"owned-{ident}" for ident in new_ids), *existing}
    assert "owned-ulp-premium-s1-s6" not in entries
    private = {slug for slug, policy in entries.items() if policy["rights"] == "private_permission"}
    assert private == {"owned-teacher-a-slides", "owned-teacher-b-notes", "owned-operator-study-files"}
    assert all(set(entries[slug]) == {"rights"} for slug in private)


# --- #10106 owned attributed excerpts: synthetic held-out fixture (no source text) ---------------

S1, S2 = "ulp-1-00-lesson-notes", "ulp-2-00-lesson-notes"


def _sha(text):
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def excerpt_record(file, quote, n=1, rid=None):
    return {
        "id": rid or f"T-{n:03d}",
        "source": {"kind": "textbook", "file": file, "chunk_id": f"{file}_l9999_w{n:03d}"},
        "quote": quote,
    }


def admitted(*records, kind="example_sentence", unit=7, unit_chars=3000, canonical=None, entries=None):
    """A registry copy that admits exactly these synthetic records (the reviewed-edit path)."""
    entries = publication.load_registry() if entries is None else entries
    for record in records:
        source = record["source"]
        entry = entries[source["file"]]["publish"]
        item = {"chunk_id": source["chunk_id"], "sha256": _sha(record["quote"]), "kind": kind, "unit": unit}
        if all(
            (old["chunk_id"], old["sha256"]) != (item["chunk_id"], item["sha256"]) for old in entry["admitted_excerpts"]
        ):
            entry["admitted_excerpts"].append({**item, "unit_chars": unit_chars})
    if canonical is not None:
        for file in {record["source"]["file"] for record in records}:
            entries[file]["publish"]["canonical_chars"] = canonical
    return entries


def no_site():
    return {"sources": {}, "unresolved": {"rows": 0, "chars": 0}}


def test_excerpt_boundary_counts_nfc_original_code_points_and_equality_passes():
    exact = excerpt_record(S1, "x" * 200)
    over = excerpt_record(S1, "x" * 201, n=2)
    decomposed = excerpt_record(S1, "é" * 150, n=3)  # 300 code points, 150 after NFC
    entries = admitted(exact, over, decomposed)
    credit = "Anna Ohoiko, «Ukrainian Lessons Podcast, Season 1 lesson notes»"
    assert publication.quote_attribution(exact, entries) == credit
    assert publication.quote_attribution(decomposed, entries) == credit
    with pytest.raises(ValueError, match=r"^publication_limit:"):
        publication.quote_attribution(over, entries)


@pytest.mark.parametrize("file", ["owned-oho-a1-transcripts", "owned-ulp-charts"])
def test_private_material_kinds_refuse_even_a_registry_admission(file):
    record = excerpt_record(file, "Synthetic transcript line")
    with pytest.raises(ValueError, match=r"^owned_quote_refused:"):
        publication.quote_attribution(record)
    with pytest.raises(ValueError, match=r"^publication_right:"):
        publication.quote_attribution(record, admitted(record))


@pytest.mark.parametrize(
    "mutation",
    [
        "unadmitted",
        "pack_kind_claim",
        "inline_publish_claim",
        "changed_bytes",
        "alias_file",
        "alias_chunk",
        "prose_kind",
    ],
)
def test_only_an_exact_registry_admission_prints(mutation):
    record = excerpt_record(S1, "Synthetic example sentence")
    entries = admitted(record) if mutation not in {"unadmitted", "pack_kind_claim", "inline_publish_claim"} else None
    if mutation == "pack_kind_claim":
        record["kind"] = record["source"]["excerpt_kind"] = "example_sentence"
    elif mutation == "inline_publish_claim":
        record["source"]["publish"] = {"allowed": True, "admitted_excerpts": [{"chunk_id": "x", "sha256": "y"}]}
    elif mutation == "changed_bytes":
        record["quote"] += "!"
    elif mutation == "alias_file":
        record["source"]["file"] = S1.upper()
    elif mutation == "alias_chunk":
        record["source"]["chunk_id"] = f"{S1}_l9999_w002"
    if mutation == "prose_kind":
        entries = admitted(record, kind="prose")
        with pytest.raises(ValueError, match=r"^publication_right:"):
            publication.quote_attribution(record, entries)
        return
    code = r"^publication_right:" if mutation == "alias_file" else r"^owned_quote_refused:"
    with pytest.raises(ValueError, match=code):
        publication.quote_attribution(record, entries)


def lesson(*steps, n=1):
    return {
        "lessons": [{"n": n, "steps": [{"id": sid, "needs": ["quote"], "evidence": list(refs)} for sid, refs in steps]}]
    }


def measured(plan, records, entries, module="a1/syn"):
    texts = {record["id"]: record for record in records}
    usages, refused = publication.measure(module, publication.plan_occurrences(plan), texts, entries)
    assert refused == []
    return usages


def test_lesson_budget_equality_repetition_alias_and_group_overage():
    a = excerpt_record(S1, "a" * 150, n=1)
    b = excerpt_record(S1, "b" * 150, n=2)
    alias = excerpt_record(S1, "a" * 150, n=1, rid="T-009")  # same excerpt under another record id
    c = excerpt_record(S2, "c" * 200, n=3)
    d = excerpt_record(S2, "d" * 1, n=4)
    entries = admitted(a, b, c, d)
    # Two prints, 300 characters from one source; three prints, 500 characters overall: equality passes.
    assert (
        publication.lesson_budget_errors(
            measured(lesson(("s1", ["T-001"]), ("s2", ["T-002", "T-003"])), [a, b, c], entries)
        )
        == []
    )
    repeated = lesson(("s1", ["T-001"]), ("s2", ["T-001"]), ("s3", ["T-002"]))
    assert any(
        "excerpt_lesson_budget:" in e and S1 in e
        for e in publication.lesson_budget_errors(measured(repeated, [a, b], entries))
    )
    aliased = lesson(("s1", ["T-001", "T-009"]), ("s2", ["T-002"]))
    assert publication.lesson_budget_errors(measured(aliased, [a, alias, b], entries))
    grouped = lesson(("s1", ["T-001", "T-002"]), ("s2", ["T-003", "T-004"]))
    errors = publication.lesson_budget_errors(measured(grouped, [a, b, c, d], entries))
    assert errors and all("ulp_private sources" in e for e in errors)


def site(file=S1, chunks=None, unresolved=0):
    chunks = chunks or {}
    entry = {"rows": len(chunks), "chars": sum(chunks.values()), "chunks": chunks}
    return {"sources": {file: entry}, "unresolved": {"rows": int(bool(unresolved)), "chars": unresolved}}


def test_course_caps_include_site_data_unresolved_provenance_and_units():
    record = excerpt_record(S1, "z" * 100)
    elsewhere = excerpt_record(S1, "y" * 10, n=2)
    # unit 7 cap min(300, 1000 // 10) = 100; the registry maps the other chunk to unit 8
    entries = admitted(elsewhere, unit=8, entries=admitted(record, unit_chars=1000))
    usages = measured(lesson(("s1", ["T-001"])), [record], entries)
    cap = publication.excerpt_policy(entries[S1], S1).course_cap
    assert cap == 2000
    other_unit = elsewhere["source"]["chunk_id"]  # site rows at a chunk the registry maps to unit 8
    assert publication.course_budget_errors(usages, site(chunks={other_unit: cap - 100})) == []
    assert any(
        e.startswith("excerpt_course_budget:")
        for e in publication.course_budget_errors(usages, site(chunks={other_unit: cap - 100}, unresolved=1))
    )
    assert publication.course_budget_errors(usages, site(chunks={other_unit: cap + 1}))  # already above cap
    same_unit = record["source"]["chunk_id"]
    assert any("unit 7" in e for e in publication.course_budget_errors(usages, site(chunks={same_unit: 1})))
    unmapped = f"{S1}_l0001_w001"  # no admission maps it: counts against every unit of the source
    assert any("unit 7" in e for e in publication.course_budget_errors(usages, site(chunks={unmapped: 1})))
    second = measured(lesson(("s1", ["T-001"]), n=2), [record], entries)
    assert any("unit 7" in e for e in publication.course_budget_errors(usages + second, no_site()))


def sections_db(sections, parent=None, chunk=f"{S1}_l9999_w001"):
    import sqlite3

    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE textbook_sections (section_id INTEGER, source_file TEXT, full_text TEXT)")
    db.execute("CREATE TABLE textbooks (chunk_id TEXT, source_file TEXT, parent_section_id INTEGER)")
    db.executemany("INSERT INTO textbook_sections VALUES (?, ?, ?)", [(sid, S1, text) for sid, text in sections])
    db.execute("INSERT INTO textbooks VALUES (?, ?, ?)", (chunk, S1, parent))
    return db


def test_denominator_inflation_never_comes_from_packs_and_registry_drift_is_detected():
    record = excerpt_record(S1, "q" * 50)
    record["source"]["canonical_chars"] = 10**9
    record["canonical_chars"] = record["unit_chars"] = 10**9
    entries = admitted(record, unit_chars=400, canonical=50_000)  # course cap 500, unit cap 40
    usage = measured(lesson(("s1", ["T-001"])), [record], entries)
    assert usage[0].policy.course_cap == 500 and usage[0].policy.unit_cap(usage[0].unit_chars) == 40
    assert any("unit 7" in e for e in publication.course_budget_errors(usage, no_site()))
    db = sections_db([(7, "w" * 300 + "q" * 50 + "w" * 50), (8, "v" * 49_600)])
    assert publication.denominator_drift(db.execute, entries, [S1]) == []
    assert publication.unit_mapping_errors(db.execute, usage, {"T-001": record}) == []
    inflated = admitted(record, unit_chars=400, canonical=60_000)
    assert any(
        e.startswith("excerpt_denominator_drift:") for e in publication.denominator_drift(db.execute, inflated, [S1])
    )
    moved = admitted(record, unit=8, unit_chars=49_600, canonical=50_000)
    moved_usage = measured(lesson(("s1", ["T-001"])), [record], moved)
    assert publication.unit_mapping_errors(db.execute, moved_usage, {"T-001": record})


@pytest.mark.parametrize(
    "parent,sections,ok",
    [
        (7, [(7, "a" + "q" * 50), (8, "q" * 50)], True),  # stored parent decides, repeats elsewhere ignored
        (8, [(7, "a" + "q" * 50), (8, "q" * 50)], False),  # charged to a unit that is not the chunk's parent
        (None, [(7, "a" + "q" * 50)], True),  # no parent: the only containing section
        (None, [(7, "a" + "q" * 50), (8, "q" * 50)], False),  # no parent and repeated text: ambiguous
    ],
)
def test_unit_charge_follows_the_chunks_canonical_section(parent, sections, ok):
    record = excerpt_record(S1, "q" * 50)
    usage = measured(lesson(("s1", ["T-001"])), [record], admitted(record, unit_chars=51))
    errors = publication.unit_mapping_errors(sections_db(sections, parent).execute, usage, {"T-001": record})
    assert (errors == []) is ok


def _tree(root, modules, site_rows=()):
    plans, evidence = root / "curriculum/l2-uk-en/lesson-plans" / "a1", root / "curriculum/l2-uk-en/evidence/a1"
    plans.mkdir(parents=True)
    evidence.mkdir(parents=True)
    for slug, (plan, records) in modules.items():
        (plans / f"{slug}.yaml").write_text(yaml.safe_dump(plan))
        if records is not None:
            (evidence / f"{slug}.yaml").write_text(yaml.safe_dump({"texts": records}))
    data = root / "site/src/data"
    data.mkdir(parents=True)
    # The build root's own owned-rights overlay names its excerpt sources (#13494 item e).
    rights = root / publication.OWNED_RIGHTS_FILE
    rights.parent.mkdir(parents=True)
    rights.write_text(publication.OWNED_RIGHTS_PATH.read_text(encoding="utf-8"), encoding="utf-8")
    (data / "lexicon-sentence-inventory.json").write_text(json.dumps({"rows": list(site_rows)}))
    (data / "lexicon-daily-pool.json").write_text("[]")


def test_combined_tree_overage_omission_and_zero_use_report(tmp_path):
    record = excerpt_record(S1, "m" * 160)
    entries = admitted(record)
    plan = lesson(("s1", ["T-001"]))
    site = [
        {"sentence": "s" * 1700, "provenance": {"locator": f"{S1}_l0001_w001"}},
        {"sentence": "u" * 10, "provenance": {}},
    ]
    _tree(tmp_path, {"mod-a": (plan, [record]), "mod-b": (plan, [record])}, site)
    # Each module alone stays under the course cap (1700 + 10 + 160 <= 2000); together they do not.
    current = measured(plan, [record], entries, module="a1/mod-a")
    errors = publication.course_errors(current, registry=entries, replaces=("a1/mod-a", None), repo_root=tmp_path)
    assert any(e.startswith("excerpt_course_budget:") and S1 in e for e in errors)
    report = publication.course_report(repo_root=tmp_path, registry=entries)
    rows = {row["source"]: row for row in report["sources"]}
    assert sorted(rows) == EXCERPT  # every named source, including zero-use ones
    assert rows[S1]["lesson_prints"] == 2 and rows[S1]["site_chars"] == 1700
    assert rows[S1]["total_chars"] == 1700 + 10 + 320 and rows[S1]["status"] == "over_cap"
    assert rows[S2]["lesson_prints"] == 0 and rows[S2]["unresolved_site_chars"] == 10
    assert report["unresolved_site_provenance"] == {"rows": 1, "chars": 10}
    assert report["denominators"] == "not_checked" and report["status"] == "failed"
    assert "m" * 20 not in json.dumps(report) and "s" * 20 not in json.dumps(report)  # metadata only


@pytest.mark.parametrize("pack", ["absent", "missing_ref", "mapping_texts", "list_source", "falsey_source"])
def test_course_usage_omission_fails_closed(tmp_path, pack):
    record = excerpt_record(S1, "m" * 10)
    records = {
        "absent": None,
        "missing_ref": [excerpt_record(S1, "m" * 10, n=2)],
        "mapping_texts": {"T-001": record},
        "list_source": [{**record, "source": [S1]}],
        "falsey_source": [{**record, "source": 0}],
    }[pack]
    _tree(tmp_path, {"mod-a": (lesson(("s1", ["T-001"])), records)})
    usages, errors = publication.course_usage(
        tmp_path / "curriculum/l2-uk-en/lesson-plans", tmp_path / "curriculum/l2-uk-en/evidence", admitted(record)
    )
    assert usages == [] and any(e.startswith("excerpt_usage_unresolved:") for e in errors)


def test_draft_prints_owned_excerpts_only_where_planned_and_once():
    texts = {"T-001": excerpt_record(S1, "p" * 20), "T-002": {"id": "T-002", "source": {"file": BOOK}, "quote": "x"}}
    plan = lesson(("s1", ["T-001", "T-002"]))["lessons"][0]

    def draft(*steps):
        return {
            "steps": [{"id": sid, "blocks": [{"kind": "quote", "ref": ref} for ref in refs]} for sid, refs in steps]
        }

    assert publication.printed_excerpt_errors(draft(("s1", ["T-001", "T-002", "T-002"])), plan, texts) == []
    for printed in (draft(("s1", ["T-001", "T-001"])), draft(("s2", ["T-001"]))):
        assert publication.printed_excerpt_errors(printed, plan, texts)[0].startswith("excerpt_lesson_budget:")


def test_recap_learner_reads_are_counted_prints_not_an_omission():
    record = excerpt_record(S1, "r" * 150)
    entries = admitted(record)
    plan = lesson(("s1", ["T-001"]), ("s2", ["T-001"]))
    plan["lessons"][0]["steps"].append({"id": "s3", "task": {"learner_reads": [{"ref": "T-001", "words": ["r"]}]}})
    usages = measured(plan, [record], entries)
    assert [usage.step for usage in usages] == ["s1", "s2", "s3"]
    assert publication.lesson_budget_errors(usages)
    unadmitted = publication.measure("a1/syn", publication.plan_occurrences(plan), {"T-001": record}, {})[1]
    assert [item.step for item, _message in unadmitted] == ["s1", "s2", "s3"]


@pytest.mark.parametrize("selection", ["T-002", {"ref": "T-002", "words": ["b" * 10]}])
def test_activity_learner_reads_are_charged_to_excerpt_caps(tmp_path, selection):
    """Defect class (#13506 item 5): a learner print path plan_occurrences does not walk escapes every cap.

    An activity's learner_reads print owned excerpts on the page. Each declared read is charged once to
    the lesson and course caps, however many steps link the activity; a third print over the per-source
    lesson limit refuses with the existing code.
    """
    a, b = excerpt_record(S1, "a" * 150, n=1), excerpt_record(S1, "b" * 150, n=2)
    entries = admitted(a, b)
    plan = {
        "lessons": [
            {
                "n": 1,
                "steps": [{"id": "s1", "practice": ["a1"]}, {"id": "s2", "practice": ["a1"]}],
                "activities": [{"id": "a1", "learner_reads": ["T-001", selection]}],
            }
        ]
    }
    usages = measured(plan, [a, b], entries)
    assert [(usage.step, usage.ref) for usage in usages] == [("s1", "T-001"), ("s1", "T-002")]
    assert publication.lesson_budget_errors(usages) == []
    plan["lessons"][0]["activities"].append({"id": "a2", "learner_reads": ["T-001"]})
    _tree(tmp_path, {})  # an empty synthetic course: no site data, no other plans
    _usages, found = publication.lesson_print_errors(
        "a1/syn", plan, {"T-001": a, "T-002": b}, {}, entries,
        exercises={}, replaces=("a1/syn", None), repo_root=tmp_path
    )
    assert ("s1", "excerpt_lesson_budget") in [(step, message.split(":", 1)[0]) for step, message in found]


@pytest.mark.parametrize(
    "plan", [{"lessons": "x"}, {"lessons": ["x"]}, {"lessons": [{"steps": "x"}]}, {"steps": ["x"]}]
)
def test_malformed_plan_shape_refuses_instead_of_undercounting(plan):
    with pytest.raises(ValueError, match=r"^publication_plan_unresolved:"):
        publication.plan_occurrences(plan)


def test_owned_source_examples_and_unregistered_recap_prints_refuse():
    example = {
        "id": "EX-001",
        "source": {
            "kind": "textbook",
            "file": "owned-oho-a1-transcripts",
            "chunk_id": "owned-oho-a1-transcripts_s0001",
        },
        "text": "Synthetic transcript line",
    }
    alias = excerpt_record(S1.upper(), "Synthetic gloss", n=2)
    plan = {
        "lessons": [
            {
                "n": 1,
                "steps": [
                    {"id": "s1", "needs": ["example"], "evidence": ["EX-001"]},
                    {"id": "s2", "task": {"learner_reads": ["EX-001", "T-002"]}},
                ],
            }
        ]
    }
    usages, found = publication.lesson_print_errors(
        "a1/syn", plan, {"T-002": alias}, {"EX-001": example}, publication.load_registry(),
        exercises={}, replaces=("a1/syn", None)
    )
    assert usages == []
    assert [(step, message.split(":", 1)[0]) for step, message in found] == [
        ("s2", "publication_right"),
        ("s1", "owned_quote_refused"),
        ("s2", "owned_quote_refused"),
    ]
    draft = {"steps": [{"id": "s1", "blocks": [{"kind": "example", "ref": "EX-001"}]}]}
    errors = publication.printed_excerpt_errors(draft, plan["lessons"][0], {}, {"EX-001": example})
    assert errors and errors[0].startswith("excerpt_lesson_budget:")


def test_owned_exercise_learner_reads_refuse_at_all_publication_gates(tmp_path):
    """Defect class (#13506 item 6): uncharged owned exercise print."""
    from scripts.build.fresh.assemble import check_5_assembly
    from scripts.build.fresh.preflight import preflight_lesson
    from scripts.curriculum.evidence.verify import _excerpt_budget_errors

    owned = excerpt_record(S1, "Synthetic print", rid="X-001")
    public = excerpt_record(BOOK, "Synthetic print", rid="X-002")
    pack = {"exercises": [owned, public]}
    lesson_entry = {
        "n": 1,
        "steps": [
            {"id": "s1", "task": {"learner_reads": ["X-001", "X-002"]}},
            {"id": "s2", "practice": ["a1"]},
            {"id": "s3", "practice": ["a1"]},
        ],
        "activities": [{"id": "a1", "learner_reads": [{"ref": "X-001", "words": ["Synthetic"]}, "X-002"]}],
    }
    plan = {"lessons": [lesson_entry]}
    entries = admitted(owned)
    _tree(tmp_path, {})
    (tmp_path / publication.REGISTRY_FILE).parent.mkdir(parents=True)
    (tmp_path / publication.REGISTRY_FILE).write_text(yaml.safe_dump({"sources": entries}))

    preflight = preflight_lesson(lesson_entry, pack=pack, word_store={"words": []}, repo_root=tmp_path)
    gaps = [(gap.step, gap.detail) for gap in preflight.gaps if gap.need == "publication_right"]
    check_5 = check_5_assembly({"status": "ok", "steps": []}, plan, pack, {}, "a1", "syn", 1, repo_root=tmp_path)
    pack_errors = _excerpt_budget_errors("a1/syn", plan, pack, entries, None, tmp_path)
    refusal = (
        "owned_quote_refused: X-001 owned-source exercise records never print; "
        "quote a registry-admitted text record instead"
    )
    assert (gaps, check_5.reason, pack_errors) == (
        [("s1", refusal), ("s2", refusal)],
        refusal,
        [refusal],
    )


def test_owned_activity_reads_print_registry_credit_beside_component(tmp_path, monkeypatch):
    """Defect class (#13506 item 7): missing attribution next to an owned activity read."""
    from types import SimpleNamespace

    from scripts.build.fresh import assemble

    owned = excerpt_record(S1, "Synthetic print")
    entries = admitted(owned)
    entries[S1]["resource_credit"] = {
        "author": "Fixture & Author",
        "title": "Synthetic source",
        "url": "https://example.com/source",
    }
    _tree(tmp_path, {})
    (tmp_path / publication.REGISTRY_FILE).parent.mkdir(parents=True)
    (tmp_path / publication.REGISTRY_FILE).write_text(yaml.safe_dump({"sources": entries}))
    pack = {"texts": [owned]}
    words = {"words": []}
    lesson_entry = {
        "n": 1,
        "title": "Synthetic lesson",
        "steps": [{"id": "s1", "practice": ["inline"]}],
        "activities": [
            {"id": "inline", "type": "true-false", "placement": "inline", "learner_reads": ["T-001"]},
            {"id": "workbook", "type": "true-false", "placement": "workbook",
             "learner_reads": [{"ref": "T-001", "words": ["Synthetic"]}]},
            {"id": "uncredited", "type": "true-false", "placement": "workbook"},
        ],
    }
    plan = {"arc_ref": {"position": 1}, "lessons": [lesson_entry]}
    draft = {
        "status": "ok",
        "inputs": {"lesson_lock_entry_sha256": "fixture"},
        "steps": [{"id": "s1", "blocks": [{"kind": "activity", "ref": "inline"}]}],
        "activities": [
            {"id": activity_id, "items": [{"statement": text, "correct": True}]}
            for activity_id, text in (
                ("inline", "Synthetic print"),
                ("workbook", "Synthetic"),
                ("uncredited", "Uncredited"),
            )
        ],
    }
    monkeypatch.setattr(assemble, "planned_state", lambda *args, **kwargs: SimpleNamespace(
        cumulative_core_count=0, waiver=None
    ))
    monkeypatch.setattr(assemble, "compute_lesson_immersion_band", lambda **kwargs: SimpleNamespace(
        band_key="a1-orientation"
    ))
    monkeypatch.setattr(assemble.lesson_lock, "check_lesson_lock", lambda *args, **kwargs: (True, ""))
    monkeypatch.setattr(assemble.lesson_lock, "compute_lesson_lock", lambda *args, **kwargs: {
        "lessons": [{"n": 1, "entry_sha256": "fixture"}]
    })
    expanded, provenance = assemble.assemble_expanded_document(draft, plan, pack, words, "a1", "syn", 1)
    result = assemble.check_9_stress_and_render(
        expanded, draft, plan, pack, words, SimpleNamespace(tokens=[]), "a1", "syn", 1,
        provenance_doc=provenance, repo_root=tmp_path, site_dir=tmp_path / "output",
    )
    assert result.passed, result.reason
    mdx = (tmp_path / "output/1.mdx").read_text()
    components = mdx.split("<TrueFalse ")[1:]
    credit = "\n\n> — *Fixture &amp; Author, «Synthetic source»*"
    assert len(components) == 3
    assert [part.partition("/>")[2].startswith(credit) for part in components] == [True, True, False]


def test_recap_word_selection_is_charged_for_what_it_prints(tmp_path):
    record = excerpt_record(S1, "word gloss")
    entries = admitted(record)
    plan = {
        "lessons": [
            {"n": 1, "steps": [{"id": "s1", "task": {"learner_reads": [{"ref": "T-001", "words": ["word"] * 30}]}}]}
        ]
    }
    usages, refused = publication.measure("a1/syn", publication.plan_occurrences(plan), {"T-001": record}, entries)
    assert usages == [] and refused[0][1].startswith("publication_limit:")  # 30 x 4 + 29 x 3 = 207 > 200
    plan["lessons"][0]["steps"][0]["task"]["learner_reads"][0]["words"] = ["word"] * 20
    usages = measured(plan, [record], entries)
    assert usages[0].chars == 20 * 4 + 19 * 3
    # The same record also quoted in the lesson: the over-limit selection still refuses.
    plan["lessons"][0]["steps"].insert(0, {"id": "s0", "needs": ["quote"], "evidence": ["T-001"]})
    plan["lessons"][0]["steps"][1]["task"]["learner_reads"][0]["words"] = ["word"] * 30
    _tree(tmp_path, {})  # an empty synthetic course: no site data, no other plans
    _usages, found = publication.lesson_print_errors(
        "a1/syn", plan, {"T-001": record}, {}, entries,
        exercises={}, replaces=("a1/syn", None), repo_root=tmp_path
    )
    assert [(step, message.split(":", 1)[0]) for step, message in found] == [("s1", "publication_limit")]


@pytest.mark.parametrize(
    "forgery,refusal",
    [("file", "source file differs from its cited row"), ("chunk", "source identity cannot be established")],
)
def test_unverified_pack_source_never_selects_a_planned_print_policy(
    synthetic_sources, synthetic_standard, tmp_path, forgery, refusal
):
    """Defect class (#13494 F6): an unverified pack source selects a publication policy.

    Both cited rows belong to an owned source, whose examples never print. The locked pack claims
    a quotable school textbook for a planned example and a recap-only text (no quote step), so
    without the source-identity check on every planned print they take the textbook's policy.
    """
    import sqlite3

    from scripts.curriculum.evidence import lock, pack, sources, verify

    owned = "owned-oho-a1-transcripts"
    with sqlite3.connect(synthetic_sources) as conn:
        conn.execute("UPDATE textbooks SET source_file=? WHERE chunk_id IN ('chunk-1', 'chunk-2')", (owned,))
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    lock.write(evidence / "_words.yaml", lock.yaml_bytes({"words": [{"id": "W-001"}]}))
    request = tmp_path / "req.yaml"
    request.write_text(
        yaml.safe_dump(
            {
                "request_schema": 1,
                "module": "a1/test-mod",
                "texts": [
                    {
                        "id": "T-001",
                        "source": {"table": "textbooks", "chunk_id": "chunk-1"},
                        "span": {"first_words": "synthetic-first", "last_words": "synthetic-last"},
                        "supports": "Recap read.",
                    }
                ],
                "examples": [
                    {
                        "id": "EX-001",
                        "source": {"table": "textbooks", "chunk_id": "chunk-2"},
                        "span": {"first_words": "second", "last_words": "testing"},
                        "words": ["W-001"],
                    }
                ],
            }
        )
    )
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        document = pack.build_pack(
            "a1", "test-mod", request, evidence_dir=evidence, sources_instance=src, offline=True
        )["pack"]
    for record in (document["texts"][0], document["examples"][0]):
        assert record["source"]["file"] == owned
        if forgery == "file":
            record["source"]["file"] = BOOK  # a registered, quotable textbook
        else:
            record["source"]["chunk_id"] = "chunk-gone"
    lock.write(evidence / "test-mod.yaml", lock.yaml_bytes(document))
    plans = tmp_path / "plans"
    plans.mkdir()
    plan = {
        "lessons": [
            {
                "n": 1,
                "steps": [
                    {"id": "s1", "needs": ["example"], "evidence": ["EX-001"]},
                    {"id": "s2", "evidence": ["T-001"], "task": {"learner_reads": ["T-001"]}},
                ],
            }
        ]
    }
    (plans / "test-mod.yaml").write_text(yaml.safe_dump(plan))
    with sources.Sources(sources_db=synthetic_sources, standard_path=synthetic_standard) as src:
        result = verify.verify_pack(
            "a1", "test-mod", evidence_dir=evidence, plans_dir=plans, sources_instance=src, offline=True
        )
    assert result["status"] == "failed"
    for ref in ("EX-001", "T-001"):
        assert f"publication_right: {ref} {refusal}" in " | ".join(result["errors"]), result["errors"]
