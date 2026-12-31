"""Tests for the Word Atlas entry-model v1 SQLite store (scripts/atlas/atlas_db.py)."""

from __future__ import annotations

import gzip
import json
import sqlite3

import pytest

from scripts.atlas import atlas_db
from scripts.atlas.export_runtime_shards import export_runtime_shards


def _manifest(tmp_path):
    entries = [
        {"lemma": "прапор", "url_slug": "прапор", "gloss": "flag", "pos": "noun",
         "primary_source": "curriculum", "heritage_status": {"classification": "standard"},
         "enrichment": {"cefr": {"level": "A1"}, "meaning": {"definitions": ["стяг"], "source": "СУМ"}},
         "pronunciation": {"ipa": "[ˈprapor]"}},
        {"lemma": "Іван", "url_slug": "іван", "gloss": "Ivan", "pos": "noun", "primary_source": "curriculum"},
        # form_of -> alias record, must resolve to іван, not become an article
        {"lemma": "Іване", "url_slug": "іване", "form_of": {"lemma": "Іван", "url_slug": "іван"}},
        # form_of with a non-article target -> alias dropped, no orphan
        {"lemma": "Гхост", "url_slug": "гхост", "form_of": {"lemma": "Nope", "url_slug": "nope"}},
        # multiword -> multiword_term
        {"lemma": "сліпа зона", "url_slug": "сліпа-зона", "gloss": "blind spot", "pos": "noun",
         "primary_source": "teacher_lesson"},
    ]
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
    return p


def test_migration_shapes_and_gates(tmp_path):
    db = tmp_path / "atlas.db"
    counts = atlas_db.migrate_manifest(_manifest(tmp_path), db)
    conn = sqlite3.connect(db)
    q = lambda s: conn.execute(s).fetchall()  # noqa: E731

    # 3 articles (прапор, Іван, сліпа зона); Іване + Гхост are form_of aliases
    assert q("SELECT COUNT(*) FROM articles")[0][0] == 3
    assert dict(q("SELECT entry_type, COUNT(*) FROM articles GROUP BY entry_type")) == {
        "lemma": 2,
        "multiword_term": 1,
    }
    # form_of that resolves becomes an alias; the unresolved one is dropped (not an orphan)
    assert counts["form_aliases"] == 1
    assert counts.get("form_aliases_dropped") == 1

    # entry-model gates
    assert q(
        "SELECT COUNT(*) FROM articles WHERE entry_type NOT IN "
        "('lemma','expression','phraseologism','proverb','multiword_term','proper_name')"
    )[0][0] == 0
    assert q("SELECT COUNT(*) FROM aliases WHERE target_slug NOT IN (SELECT slug FROM articles)")[0][0] == 0
    # every article is a public approved article
    assert q("SELECT COUNT(*) FROM articles WHERE review_state!='approved' OR visibility!='public'")[0][0] == 0

    # enrichment carried across; FTS populated and searchable
    assert q("SELECT COUNT(*) FROM enrichment WHERE slug='прапор'")[0][0] >= 3
    assert q("SELECT COUNT(*) FROM articles_fts")[0][0] == 3
    assert q("SELECT slug FROM articles_fts WHERE articles_fts MATCH 'прапор'")[0][0] == "прапор"

    # Compatibility projection keeps the exact current Astro route surface:
    # form_of rows still render until PR-3 redirects them, but grammar terms do not.
    payload_slugs = [row[0] for row in q("SELECT slug FROM article_payloads ORDER BY route_order")]
    assert payload_slugs == ["прапор", "іван", "іване", "гхост", "сліпа-зона"]
    payload = json.loads(q("SELECT payload_json FROM article_payloads WHERE slug='іване'")[0][0])
    assert payload["form_of"] == {"lemma": "Іван", "url_slug": "іван"}

    metadata = dict(q("SELECT key, value_json FROM manifest_metadata"))
    assert metadata == {}

    validation = atlas_db.validate_alias_targets(db)
    assert validation["failures"] == 0
    assert validation["public_aliases"] >= 1
    assert validation["private_aliases"] == 0
    conn.close()


def test_migration_withholds_legacy_soviet_citation(tmp_path):
    manifest = _manifest(tmp_path)
    db = tmp_path / "atlas.db"
    db.write_bytes(b"existing database")
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    entries["entries"][0]["sections"] = {
        "synonyms": {"items": ["стяг"], "source": "СУМ-11"}
    }
    entries["generated_at"] = "2026-01-02T03:04:05+00:00"
    manifest.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    counts = atlas_db.migrate_manifest(manifest, db)
    report = counts["soviet_citation_withholding"]
    assert report == {
        "stage": "migrate", "entries_touched": 1, "citations_withheld": 1,
        "by_section": {"synonyms": 1}, "clauses_withheld": 1,
        "items_withheld": 1, "items_kept": 0, "gate_notes_removed": 0,
        "relation_sections_touched": 1,
    }
    with sqlite3.connect(db) as conn:
        payload = json.loads(conn.execute(
            "SELECT payload_json FROM article_payloads WHERE slug='прапор'"
        ).fetchone()[0])
        assert "synonyms" not in payload.get("sections", {})
        assert payload["gate_provenance"]["synonyms"] == "source-withdrawn-unverified"
    out = tmp_path / "runtime"
    report = export_runtime_shards(db_path=db, out_dir=out, include_decks=False)
    assert report["sovietCitationWithholding"]["stage"] == "export"
    assert report["sovietCitationWithholding"]["citations_withheld"] == 0
    shard_dir = out / "atlas" / "versions" / report["dataVersion"] / "entries"
    records = [
        record
        for shard in shard_dir.glob("*.json.gz")
        for record in json.loads(gzip.decompress(shard.read_bytes()))["records"]
    ]
    exported = next(record["entry"] for record in records if record["slug"] == "прапор")
    assert "СУМ-11" not in json.dumps(exported, ensure_ascii=False)


def test_migration_withholds_unmarked_contrast_citation(tmp_path):
    manifest = _manifest(tmp_path)
    db = tmp_path / "atlas.db"
    db.write_bytes(b"existing database")
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    entries["entries"][0]["soviet_colonization_context"] = {
        "source": "СУМ-11", "sovietization_risk": 1
    }
    entries["entries"][0]["red_flag"] = True
    manifest.write_text(json.dumps(entries, ensure_ascii=False), encoding="utf-8")
    counts = atlas_db.migrate_manifest(manifest, db)
    assert counts["soviet_citation_withholding"]["by_section"] == {"soviet_colonization_context": 1}
    with sqlite3.connect(db) as conn:
        payload = json.loads(conn.execute(
            "SELECT payload_json FROM article_payloads WHERE slug='прапор'"
        ).fetchone()[0])
        assert "soviet_colonization_context" not in payload


def test_alias_helpers():
    assert atlas_db.unstressed("ро́звідка") == "розвідка"
    assert atlas_db.transliterate("розвідка") == "rozvidka"
    assert atlas_db.classify_entry_type({"lemma": "сліпа зона"}) == "multiword_term"
    assert atlas_db.classify_entry_type({"lemma": "виходити з ладу", "entry_type": "expression"}) == "expression"
    assert atlas_db.classify_entry_type({"lemma": "розвідка"}) == "lemma"


def test_verified_synonym_relations_are_symmetric_and_resolved_through_aliases(tmp_path):
    entries = [
        {"lemma": "краєвид", "url_slug": "landscape", "pos": "noun"},
        {"lemma": "пейзаж", "url_slug": "scenery", "pos": "noun"},
        {"lemma": "родина", "url_slug": "family", "pos": "noun"},
        {"lemma": "сім'я", "url_slug": "family-uk", "pos": "noun"},
        {"lemma": "кафе", "url_slug": "cafe", "pos": "noun"},
        {"lemma": "кав'ярня", "url_slug": "coffeehouse", "pos": "noun"},
    ]
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
    verdicts = tmp_path / "synonym_pair_verdicts.yaml"
    verdicts.write_text(
        """approved:
- a: краєвид
  b: пейзаж
  polarity: synonym
  sources: [synonyms]
- a: родина
  b: сім'я
  polarity: synonym
  sources: [synonyms_karavansky]
- a: кафе
  b: кав'ярня
  polarity: synonym
  sources: [sum20, vts, synonyms]
- a: self
  b: self
  polarity: synonym
  sources: [synonyms]
- a: відсутній
  b: пейзаж
  polarity: synonym
  sources: [synonyms]
- a: холодний
  b: гарячий
  polarity: antonym
  sources: [synonyms]
rejected:
- a: кафе
  b: ресторан
  polarity: synonym
  reason: Different establishments.
""",
        encoding="utf-8",
    )
    db = tmp_path / "atlas.db"

    counts = atlas_db.migrate_manifest(manifest, db, verdicts)

    conn = sqlite3.connect(db)
    rows = set(
        conn.execute(
            "SELECT slug, related_slug, relation, provenance FROM related_entries ORDER BY slug, related_slug"
        ).fetchall()
    )
    assert rows == {
        ("cafe", "coffeehouse", "synonym", "verified"),
        ("coffeehouse", "cafe", "synonym", "verified"),
        ("family", "family-uk", "synonym", "verified"),
        ("family-uk", "family", "synonym", "verified"),
        ("landscape", "scenery", "synonym", "verified"),
        ("scenery", "landscape", "synonym", "verified"),
    }
    assert all(slug != related_slug for slug, related_slug, _, _ in rows)
    assert all(provenance == "verified" for _, _, _, provenance in rows)
    assert counts["verified_synonym_pairs"] == 4
    assert counts["verified_synonym_pairs_unresolved"] == 1
    assert counts["verified_synonym_self_pairs_skipped"] == 1
    assert counts["related_entries"] == 6
    conn.close()


def test_alias_validator_reports_actionable_failures(tmp_path, capsys):
    db = tmp_path / "atlas.db"
    atlas_db.migrate_manifest(_manifest(tmp_path), db)
    conn = sqlite3.connect(db)
    conn.execute(
        "INSERT INTO aliases(alias, kind, source, target_slug) VALUES (?,?,?,?)",
        ("orphan-alias", "spelling_variant", "test", "missing-slug"),
    )
    conn.commit()
    conn.close()

    with pytest.raises(ValueError, match="alias target"):
        atlas_db.validate_alias_targets(db)

    captured = capsys.readouterr()
    assert "alias_target_integrity failure:" in captured.err
    assert "alias='orphan-alias'" in captured.err
    assert "target_slug='missing-slug'" in captured.err


def test_hardening_gates(tmp_path):
    """PR #4380 review findings: metaterm visibility, CHECKs, timestamps, display_head."""
    entries = [
        # grammar metaterm -> article kept but PRIVATE (the #3776 lexeme_filter
        # decision, encoded at the SSOT layer)
        {"lemma": "pluralia tantum", "url_slug": "pluralia-tantum", "gloss": "plural-only",
         "pos": "grammar term", "primary_source": "curriculum"},
        # distinct created_at / updated_at survive separately (agy finding);
        # display_head honored when present
        {"lemma": "ка́ва", "url_slug": "кава", "gloss": "coffee", "pos": "noun",
         "display_head": "ка́ва", "created_at": "2026-01-01", "updated_at": "2026-06-30",
         "primary_source": "curriculum"},
    ]
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
    db = tmp_path / "atlas.db"
    atlas_db.migrate_manifest(p, db)
    conn = sqlite3.connect(db)

    # metaterm is private, real word is public
    rows = dict(conn.execute("SELECT slug, visibility FROM articles").fetchall())
    assert rows == {"pluralia-tantum": "private", "кава": "public"}
    assert conn.execute("SELECT COUNT(*) FROM article_payloads").fetchone()[0] == 1

    # timestamps not conflated; display_head kept verbatim (incl. stress mark)
    head, created, updated = conn.execute(
        "SELECT display_head, created_at, updated_at FROM articles WHERE slug='кава'"
    ).fetchone()
    assert head == "ка́ва"
    assert (created, updated) == ("2026-01-01", "2026-06-30")

    # CHECK constraints are load-bearing: invalid enum values are REJECTED by
    # the storage layer (a filler bug cannot silently write them)
    for stmt, params in [
        ("INSERT INTO articles(slug, display_head, lemma, entry_type, review_state, visibility) VALUES (?,?,?,?,?,?)",
         ("x", "x", "x", "grammar term", "approved", "public")),  # not an entry-model type
        ("INSERT INTO articles(slug, display_head, lemma, entry_type, review_state, visibility) VALUES (?,?,?,?,?,?)",
         ("y", "y", "y", "lemma", "looks_fine", "public")),  # invalid review_state
        ("INSERT INTO aliases(alias, kind, source, target_slug) VALUES (?,?,?,?)",
         ("z", "typo_kind", "test", "кава")),  # invalid alias kind
        ("INSERT INTO enrichment(slug, section, payload_json, phase) VALUES (?,?,?,?)",
         ("кава", "unknown_section", "{}", "local")),  # invalid section
        ("INSERT INTO enrichment(slug, section, payload_json, phase) VALUES (?,?,?,?)",
         ("кава", "meaning", "{}", "guessed")),  # invalid phase
    ]:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(stmt, params)

    # NULL phase and NULL pos remain valid (the CHECKs constrain values, not presence)
    conn.execute("INSERT INTO enrichment(slug, section, payload_json) VALUES ('кава', 'etymology', '{}')")
    conn.execute(
        "INSERT INTO articles(slug, display_head, lemma, entry_type, review_state, visibility)"
        " VALUES ('тест', 'тест', 'тест', 'lemma', 'approved', 'public')"
    )
    conn.close()


def test_curated_aliases_loaded(tmp_path):
    entries = [
        {"lemma": "проєкт", "url_slug": "проєкт", "gloss": "project", "pos": "noun"},
    ]
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"entries": entries}, ensure_ascii=False), encoding="utf-8")
    curated = tmp_path / "curated_aliases.yaml"
    curated.write_text(
        """aliases:
  - alias: "проєк"
    kind: "spelling_variant"
    source: "curated"
    target_slug: "проєкт"
    visibility: "public"
  - alias: "proiek"
    kind: "transliteration"
    source: "curated"
    target_slug: "проєкт"
    visibility: "public"
""",
        encoding="utf-8",
    )
    db = tmp_path / "atlas.db"
    counts = atlas_db.migrate_manifest(
        manifest,
        db,
        curated_aliases_path=curated,
    )
    assert counts["curated_aliases"] == 2
    conn = sqlite3.connect(db)
    aliases = dict(conn.execute("SELECT alias, target_slug FROM aliases WHERE source = 'curated'").fetchall())
    assert aliases == {"проєк": "проєкт", "proiek": "проєкт"}
    conn.close()


@pytest.mark.parametrize("nested", [False, True])
def test_unnamed_meaning_is_rejected_before_replacing_the_database(tmp_path, nested):
    manifest = _manifest(tmp_path)
    data = json.loads(manifest.read_text())
    target = data["entries"][0]
    if nested:
        target["heteronyms"] = [{"headword": "пра́пор", "definition_cards": [{"definitions": ["probe"]}]}]
    else:
        target["enrichment"]["meaning"]["source"] = " "
    manifest.write_text(json.dumps(data))
    db = tmp_path / "atlas.db"
    db.write_bytes(b"untouched")
    with pytest.raises(ValueError, match="unnamed Atlas definition"):
        atlas_db.migrate_manifest(manifest, db)
    assert db.read_bytes() == b"untouched"


def test_legacy_search_evidence_cannot_become_an_unnamed_article_or_stage_a_card(tmp_path):
    manifest = _manifest(tmp_path)
    data = json.loads(manifest.read_text())
    target = data["entries"][0]
    cards = [{"id": "sum20", "definitions": ["index only"]}, {"source": "named", "definitions": ["visible"]}]
    target["enrichment"]["definition_cards"] = cards
    manifest.write_text(json.dumps(data))
    db = tmp_path / "atlas.db"
    atlas_db.migrate_manifest(manifest, db)
    with sqlite3.connect(db) as conn:
        payload = conn.execute("SELECT payload_json FROM article_payloads WHERE slug=?", (target["url_slug"],)).fetchone()
        assert json.loads(payload[0])["enrichment"]["definition_cards"] == cards[1:]
        assert json.loads(conn.execute("SELECT payload_json FROM enrichment WHERE section='definition_cards'").fetchone()[0]) == cards

    data["stage_a_descriptions"] = {}
    target.pop("gloss")
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="unnamed Atlas definition"):
        atlas_db.migrate_manifest(manifest, db)


def test_stage_a_rejects_restored_anonymous_gloss_even_beside_a_sourced_meaning(tmp_path, monkeypatch):
    from scripts.lexicon import source_heteronyms
    from scripts.lexicon.source_heteronyms import description_digest

    manifest = _manifest(tmp_path)
    data = json.loads(manifest.read_text())
    target = data["entries"][0]
    target.update(heteronyms=[], entry_type="lemma")
    data["stage_a_projection"] = {target["url_slug"]: source_heteronyms.projection_digest(target)}
    monkeypatch.setattr(source_heteronyms, "STAGE_A_ROUTES_SHA256",
                        source_heteronyms.projection_digest([target["url_slug"]]))
    data["stage_a_descriptions"] = {
        e["url_slug"]: description_digest(e["gloss"]) for e in data["entries"] if e.get("gloss")
    }
    manifest.write_text(json.dumps(data))
    db = tmp_path / "atlas.db"
    assert atlas_db.migrate_manifest(manifest, db)["articles"] == 3
    data["entries"][0]["gloss"] = "стяг"
    manifest.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="unapproved Atlas description"):
        atlas_db.migrate_manifest(manifest, db)


@pytest.mark.parametrize("change", ["drop_array", "drop_route", "drop_seal", "sibling_field"])
def test_enrolled_route_cannot_reactivate_bundled_or_unbound_content(tmp_path, monkeypatch, change):
    from scripts.lexicon import source_heteronyms as sources

    path = _manifest(tmp_path)
    entry = {"url_slug": "held", "lemma": "held", "heteronyms": [], "gloss": None, "entry_type": "lemma"}
    data = {"entries": [entry], "stage_a_descriptions": {},
            "stage_a_projection": {"held": sources.projection_digest(entry)}}
    monkeypatch.setattr(sources, "STAGE_A_ROUTES_SHA256", sources.projection_digest(["held"]))
    if change == "drop_array":
        del entry["heteronyms"]
    elif change == "drop_route":
        data["entries"] = []
    elif change == "drop_seal":
        data["stage_a_projection"] = {}
    else:
        entry["wiki_reference"] = {"wikipedia": {"summary": "other reading"}}
    path.write_text(json.dumps(data))
    db = tmp_path / "atlas.db"
    with pytest.raises(ValueError, match="Stage A"):
        atlas_db.migrate_manifest(path, db)
    assert not db.exists()


def test_migration_uses_attested_readings_instead_of_checker_gloss(tmp_path):
    """The release copies an already enriched asset, bypassing enrich_entry."""
    path = tmp_path / "source.json"
    db = tmp_path / "fixture.db"
    marked = [{"form": "просвітителі", "marker": "rare", "label": "множина, знахідний"}]
    gloss = "enlightener (Russian calque; standard Ukrainian: просвітник)"
    entry = {
        "lemma": "просвітитель", "url_slug": "просвітитель", "pos": "noun",
        "enrichment_version": 2, "gloss": gloss, "calque_warning": {"is_calque": True},
        "heritage_status": {"classification": "calque", "russian_shadow": True, "vesum_attested": True,
                            "calque_warning": {"standard_alternatives": ["просвітник"]}},
        "enrichment": {
            "meaning": {"definitions": [gloss], "source": "Культура слова"},
            "translation": {"en": [gloss], "source": "learner_english_gloss"},
            "literary_attestation": {"text": "просвітниками", "source": "Культура слова"},
            "morphology": {"source": "VESUM", "marked_forms": marked},
        },
    }
    path.write_text(json.dumps({"entries": [entry]}))
    atlas_db.migrate_manifest(path, db)
    with sqlite3.connect(db) as conn:
        payload = json.loads(conn.execute("SELECT payload_json FROM article_payloads").fetchone()[0])
        assert conn.execute("SELECT gloss, heritage_classification FROM articles").fetchone() == (
            payload["gloss"], "standard",
        )
    assert json.loads(path.read_text()) == {"entries": [entry]}
    assert "calque" not in payload["gloss"].lower()
    assert not payload.get("calque_warning")
    assert not payload["heritage_status"].get("calque_warning")
    assert not payload["heritage_status"]["russian_shadow"]
    block = payload["enrichment"]
    assert block["morphology"]["marked_forms"] == marked
    assert len(block["meaning"]["definitions"]) == 2
    assert block["meaning"]["definitions"][0].startswith("іст.")
    assert "просвітитель" in block["literary_attestation"]["text"]
    assert block["literary_attestation"]["chunk_id"] == "5d735322_c0004"
    assert block["translation"]["source"] == "dmklinger"
    assert len(block["translation"]["en"]) == 3


def test_migration_separates_reviewed_synonyms_from_suggestions_and_comparisons(tmp_path):
    path = tmp_path / "source.json"
    db = tmp_path / "fixture.db"
    entries = []
    for lemma, source, items in [
        ("давання", "curated authentic synonyms", ["подача"]),
        ("сердечний", "curated authentic synonyms", ["щирий"]),
        ("ряд", "curated standard alternatives", ["низка", "кілька", "чимало"]),
        ("бронювання", "Ukrajinet WordNet: gated synset → залучення", ["залучення"]),
        ("промисловість", "Словник синонімів української мови", ["промисловий", "індустрія"]),
    ]:
        section = {"items": items, "source": source, "source_urls": ["https://example.test/dict"]}
        entries.append({
            "lemma": lemma, "url_slug": lemma, "pos": "adjective" if lemma == "сердечний" else "noun",
            "enrichment_version": 2, "sections": {"synonyms": section},
        })
    section["synsets"] = [{"id": i, "members": [{"lemma": item}]} for i, item in enumerate(items)]
    path.write_text(json.dumps({"entries": entries}))
    atlas_db.migrate_manifest(path, db)
    with sqlite3.connect(db) as conn:
        sections = {s: json.loads(p).get("sections", {}) for s, p in conn.execute(
            "SELECT slug, payload_json FROM article_payloads"
        )}
    assert "synonyms" not in sections["давання"]
    assert "synonyms" not in sections["бронювання"]
    assert sections["ряд"]["synonyms"]["items"] == ["низка"]
    assert set(sections["сердечний"]["synonyms"]["items"]) == {"щирий", "задушевний"}
    restored = sections["сердечний"]["synonyms"]
    assert "https://example.test/dict" in restored["source_urls"]
    assert "https://lcorp.ulif.org.ua/dictua" in restored["source_urls"]
    assert "curated authentic synonyms" in restored["source"]
    assert "Словники України" in restored["source"]
    assert "→ задушевний" in restored["source"]
    assert sections["промисловість"]["synonyms"]["items"] == ["індустрія"]
    assert sections["промисловість"]["synonyms"]["synsets"] == section["synsets"][1:]


def test_review_does_not_override_other_senses_or_subsequent_source_revisions():
    from scripts.lexicon.article_evidence import project_article

    entry = {
        "lemma": "ряд", "url_slug": "ряд", "pos": "noun", "enrichment_version": 2,
        "sections": {"synonyms": {"items": ["ланцюг"], "source": "curated standard alternatives"}},
    }
    for change in ({"pos": "verb"}, {"lemma": "інше"}, {"enrichment_version": 3}):
        revised = {**entry, **change}
        assert project_article(revised) == revised


def test_legacy_avoid_gloss_keeps_the_supported_sense_and_citation():
    from scripts.lexicon.article_evidence import project_article

    entry = {
        "lemma": "слідуючий", "url_slug": "слідуючий", "pos": "adj", "enrichment_version": 2,
        "gloss": "avoid: наступний", "primary_source": "surzhyk_to_avoid",
        "enrichment": {"literary_attestation": {"chunk_id": "fd7ac70f_c0052"}},
    }
    projected = project_article(entry)
    assert projected["gloss"] == "next"
    note, = projected["sections"]["usage_notes"]["items"]
    assert "наступний" in note["text"]
    assert "Глазова" in note["source"] and "218" in note["source"]
    assert project_article(projected) == projected
    assert projected["enrichment"] == entry["enrichment"]
    assert entry["gloss"] == "avoid: наступний"


@pytest.mark.parametrize(("lemma", "pos", "terms"), [
    ("хотя", "particle", ["хоча"]),
    ("міроприємство", "noun", ["захід"]),
    ("слідуючий", "adj", ["дальший", "наступний", "черговий"]),
])
def test_corrections_and_wrong_sense_are_not_lexical_synonyms(lemma, pos, terms):
    from scripts.lexicon.article_evidence import project_article

    entry = {
        "lemma": lemma, "pos": pos, "enrichment_version": 2,
        "sections": {"synonyms": {"items": terms, "source": "curated standard alternatives"}},
        "heritage_status": {"curated_calque": {"corrections": terms}},
    }
    projected = project_article(entry)
    assert "synonyms" not in projected["sections"]
    assert projected["heritage_status"] == entry["heritage_status"]


def test_conflicting_parts_of_speech_cannot_certify_a_standard_reading():
    """ULIF во 45457 is a preposition, 7621 a canton. Neither attests the interjection."""
    from scripts.lexicon.article_evidence import project_article

    entry = {
        "lemma": "во", "pos": "interjection", "enrichment_version": 2,
        "calque_warning": {"is_calque": True},
        "heritage_status": {"classification": "russianism", "calque_warning": {"standard_alternatives": ["в"]}},
    }
    projected = project_article(entry)
    assert projected["heritage_status"]["classification"] == "unknown"
    assert not projected["heritage_status"].get("vesum_attested")
    assert not projected.get("calque_warning")


def test_migration_binds_flat_and_grouped_synonyms_to_the_same_senses(tmp_path):
    path = tmp_path / "source.json"
    db = tmp_path / "fixture.db"
    stale = {
        "source": "renamed", "items": ["будова", "unverified"],
        "synsets": [{"id": 8, "gloss": {"text": "old"}, "members": [{"lemma": "unverified"}]}],
    }
    unrelated = {"items": ["other"], "source": "fixture"}
    entries = [
        {"lemma": word, "url_slug": slug, "pos": "noun", "enrichment_version": 3,
         "sections": {"synonyms": stale, "antonyms": unrelated}}
        for word, slug in [("будівля", "будівля"), ("в'язниця", "в-язниця"), ("other", "other")]
    ]
    path.write_text(json.dumps({"entries": entries}))
    atlas_db.migrate_manifest(path, db)
    with sqlite3.connect(db) as conn:
        sections = {s: json.loads(p)["sections"] for s, p in conn.execute(
            "SELECT slug, payload_json FROM article_payloads"
        )}
        stored = {s: json.loads(p) for s, p in conn.execute(
            "SELECT slug, payload_json FROM enrichment WHERE section = 'synonyms'"
        )}
    assert sections["other"]["synonyms"] == stale
    assert all(section["antonyms"] == unrelated for section in sections.values())
    assert "synonyms" not in sections["в-язниця"]
    assert "в-язниця" not in stored
    scoped = sections["будівля"]["synonyms"]
    assert scoped == stored["будівля"]
    assert scoped["items"] == [m["lemma"] for g in scoped["synsets"] for m in g["members"]] == ["будова"]
    group, = scoped["synsets"]
    assert "споруда для житла" in group["gloss"]["text"]
    assert group["evidence"].startswith("ulif:section:")


def test_missing_or_incomplete_synonym_registry_cannot_expose_inherited_links(tmp_path, monkeypatch):
    from scripts.lexicon import article_evidence

    path = tmp_path / "missing.json"
    monkeypatch.setattr(article_evidence, "_SENSES", path)
    entry = {"lemma": "будівля", "url_slug": "будівля", "pos": "noun",
             "sections": {"synonyms": {"items": ["unverified"], "source": "old"}}}
    article_evidence._synonym_senses.cache_clear()
    with pytest.raises(FileNotFoundError):
        article_evidence.project_article(entry)
    for malformed in ("{}", "null", "[]"):
        path.write_text(malformed)
        with pytest.raises(ValueError):
            article_evidence.project_article(entry)


def test_prior_membership_alone_cannot_restore_an_inherited_synonym():
    from scripts.lexicon.article_evidence import project_article

    section = {"items": ["висиджування", "отримання"], "source": "Ukrajinet WordNet"}
    entry = {"lemma": "виведення", "url_slug": "виведення", "pos": "noun",
             "enrichment_version": 2, "sections": {"synonyms": section}}
    assert "synonyms" not in project_article(entry)["sections"]
    assert entry["sections"]["synonyms"] == section


def test_inherited_enrichment_and_stress_readings_cannot_bypass_article_scope():
    from scripts.lexicon.article_evidence import project_article

    stale = {"source": "legacy", "items": ["unverified"]}
    reading = {"sections": {"synonyms": stale, "antonyms": {"items": ["other"]}}}
    entry = {"lemma": "будівля", "url_slug": "будівля", "pos": "noun",
             "enrichment": {"synonyms": stale}, "heteronyms": [reading]}
    projected = project_article(entry)
    assert "synonyms" not in projected["enrichment"]
    assert projected["heteronyms"][0]["sections"] == {"antonyms": {"items": ["other"]}}
    assert "synonyms" in reading["sections"]


def test_withdrawn_synonym_credit_survives_only_for_another_citing_section():
    from scripts.lexicon.article_evidence import project_article

    stale = {"source": "legacy", "items": ["unverified"]}
    entry = {"lemma": "будівля", "url_slug": "будівля", "pos": "noun",
             "sections": {"synonyms": stale}, "enrichment": {"sources": ["legacy", "other"]}}
    assert project_article(entry)["enrichment"]["sources"] == ["other"]
    entry["sections"]["antonyms"] = {"source": "legacy", "items": ["other"]}
    assert project_article(entry)["enrichment"]["sources"] == ["legacy", "other"]
