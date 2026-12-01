"""lexdata generation schema (design r3 §4 L1, §5.4 adjudication, §6 meta).

L1 containers (``l1_source_unit``, ``l1_line``, ``l1_unit_disposition``,
``l1_unit_input``) are never linked to L2. Every L1 leaf (``l1_lex_item``) has
exactly one ``l2_link``. ``l3_card_input`` is a view, so it is recomputed with
every generation. The L1 DDL hash is part of every source's transform digest;
the L2/meta DDL is not, because L2 and L3 are recomputed per generation.

Additions beyond the §4 column list, needed by §6: ``l1_lex_item.item_key``
(the parser-stable leaf identity adjudications bind to across generations),
``l1_source_unit.parent_l0_locator`` and ``l1_unit_input`` (the unit's L0 join
closure, so ``verify`` can recompute ``unit_input_fingerprint``).
"""

from __future__ import annotations

from scripts.lexdata.canonical import sha256_text

L1_SCHEMA_VERSION = "2"
LOOKUP_SCHEMA_VERSION = "1"
GENERATION_SCHEMA_VERSION = "3"

PHASE1_EXCLUDED_SOURCES = ("sum11", "sum_11", "sum-11", "pravopys", "pravopys_2019", "pravopys-2019")
EXCLUDED_SLOVNYK_SLUGS = ("sum", "sum11", "sum_11", "sum-11")


L2_STATUSES = ("refused", "unavailable", "held", "split", "exact", "ambiguous", "unmatched")
HOLD_REASONS = ("capital_only", "unknown_competitor", "ulif_unresolved", "vesum_unbridged",
                "pos_conflict", "adjudication_invalidated")
ADJUDICATION_STATES = ("proposed", "admitted", "invalidated")


def _in(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{value}'" for value in values)


L1_DDL = f"""
CREATE TABLE l1_source_unit (
    unit_id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL CHECK (lower(source_id) NOT IN ({_in(PHASE1_EXCLUDED_SOURCES)})),
    l0_locator TEXT NOT NULL,
    unit_input_fingerprint TEXT NOT NULL CHECK (length(unit_input_fingerprint) = 64),
    l1_transform_digest TEXT NOT NULL CHECK (length(l1_transform_digest) = 64),
    unit_kind TEXT NOT NULL CHECK (unit_kind IN ('file', 'chunk', 'section', 'page', 'zone')),
    parent_l0_locator TEXT,
    parent_unit_id INTEGER REFERENCES l1_source_unit(unit_id),
    UNIQUE (source_id, l0_locator)
);
CREATE TABLE l1_unit_input (
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    l0_row_locator TEXT NOT NULL,
    l0_row_fingerprint TEXT NOT NULL CHECK (length(l0_row_fingerprint) = 64),
    PRIMARY KEY (unit_id, l0_row_locator)
) WITHOUT ROWID;
CREATE TABLE l1_line (
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    line_no INTEGER NOT NULL,
    raw_line_sha256 TEXT NOT NULL CHECK (length(raw_line_sha256) = 64),
    disposition TEXT NOT NULL,
    PRIMARY KEY (unit_id, line_no)
) WITHOUT ROWID;
CREATE TABLE l1_unit_disposition (
    unit_id INTEGER PRIMARY KEY REFERENCES l1_source_unit(unit_id),
    disposition TEXT NOT NULL
);
CREATE TABLE l1_lex_item (
    item_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    item_key TEXT NOT NULL UNIQUE,
    line_no INTEGER,
    span_start INTEGER,
    span_end INTEGER,
    parent_item_id INTEGER REFERENCES l1_lex_item(item_id),
    member_index INTEGER,
    role TEXT NOT NULL CHECK (role IN ('headword', 'equivalent_lexeme', 'variant', 'aspect_partner', 'form', 'mwe')),
    raw_span TEXT NOT NULL,
    surface TEXT NOT NULL,
    key_stressed TEXT,
    key_unstressed TEXT,
    key_fold TEXT,
    case_signal TEXT CHECK (case_signal IS NULL OR case_signal IN ('lower', 'initial_cap', 'all_caps', 'mixed')),
    grammar_raw TEXT,
    grammar_parsed TEXT,
    homonym_marker TEXT,
    norm_flags TEXT NOT NULL,
    proposed_repairs TEXT NOT NULL,
    refusal_code TEXT,
    rights_class TEXT NOT NULL,
    row_sha256 TEXT NOT NULL CHECK (length(row_sha256) = 64),
    importer_version TEXT NOT NULL,
    CHECK ((parent_item_id IS NULL) = (member_index IS NULL)),
    CHECK ((refusal_code IS NULL AND key_stressed IS NOT NULL AND key_unstressed IS NOT NULL
            AND key_fold IS NOT NULL)
        OR (refusal_code IS NOT NULL AND key_stressed IS NULL AND key_unstressed IS NULL
            AND key_fold IS NULL))
);
CREATE INDEX l1_lex_item_unit ON l1_lex_item(unit_id);
CREATE INDEX l1_lex_item_fold ON l1_lex_item(key_fold);
CREATE TABLE l1_sense (
    item_id INTEGER NOT NULL REFERENCES l1_lex_item(item_id),
    sense_no INTEGER NOT NULL,
    gloss_raw TEXT NOT NULL,
    applies_to TEXT NOT NULL CHECK (applies_to IN ('self', 'all_members')),
    PRIMARY KEY (item_id, sense_no)
) WITHOUT ROWID;
CREATE TABLE l1_example (
    item_id INTEGER NOT NULL REFERENCES l1_lex_item(item_id),
    ex_no INTEGER NOT NULL,
    uk_raw TEXT,
    en_raw TEXT,
    PRIMARY KEY (item_id, ex_no)
) WITHOUT ROWID;
CREATE TABLE l1_verb_form (
    item_id INTEGER NOT NULL REFERENCES l1_lex_item(item_id),
    form_no INTEGER NOT NULL,
    aspect TEXT,
    tense TEXT,
    person_number TEXT,
    form_raw TEXT NOT NULL,
    PRIMARY KEY (item_id, form_no)
) WITHOUT ROWID;
CREATE TABLE l1_government (
    item_id INTEGER NOT NULL REFERENCES l1_lex_item(item_id),
    gov_no INTEGER NOT NULL,
    pattern_raw TEXT NOT NULL,
    PRIMARY KEY (item_id, gov_no)
) WITHOUT ROWID;
"""

L2_DDL = f"""
CREATE TABLE l2_link (
    link_id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL UNIQUE REFERENCES l1_lex_item(item_id),
    key_stressed TEXT,
    key_unstressed TEXT,
    key_fold TEXT,
    status TEXT NOT NULL CHECK (status IN ({_in(L2_STATUSES)})),
    hold_reason TEXT CHECK (hold_reason IS NULL OR hold_reason IN ({_in(HOLD_REASONS)})),
    unavailable_reason TEXT,
    lexeme_id TEXT,
    candidate_set_sha256 TEXT CHECK (candidate_set_sha256 IS NULL OR length(candidate_set_sha256) = 64),
    adjudication_id INTEGER REFERENCES l2_adjudication(adjudication_id),
    resolver_version TEXT NOT NULL,
    CHECK ((status = 'held') = (hold_reason IS NOT NULL)),
    CHECK ((status = 'unavailable') = (unavailable_reason IS NOT NULL))
);
CREATE INDEX l2_link_fold ON l2_link(key_fold);
CREATE INDEX l2_link_lexeme ON l2_link(lexeme_id);
CREATE TABLE l2_candidate (
    link_id INTEGER NOT NULL REFERENCES l2_link(link_id),
    lexeme_id TEXT NOT NULL,
    headword_stressed TEXT,
    pos TEXT,
    is_proper INTEGER,
    eligibility TEXT NOT NULL CHECK (eligibility IN ('eligible', 'unknown')),
    entry_fingerprint TEXT,
    dropped_by_rule TEXT,
    PRIMARY KEY (link_id, lexeme_id)
) WITHOUT ROWID;
CREATE TABLE l2_adjudication (
    adjudication_id INTEGER PRIMARY KEY,
    item_key TEXT NOT NULL,
    link_id INTEGER REFERENCES l2_link(link_id),
    target_lexeme_id TEXT NOT NULL,
    evidence TEXT NOT NULL,
    input_fingerprint TEXT NOT NULL CHECK (length(input_fingerprint) = 64),
    resolver_version TEXT NOT NULL,
    store_fingerprints TEXT NOT NULL,
    seat TEXT NOT NULL,
    model TEXT NOT NULL,
    family TEXT NOT NULL,
    harness TEXT NOT NULL,
    receipt TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ({_in(ADJUDICATION_STATES)})),
    invalidated_reason TEXT,
    CHECK ((state = 'invalidated') = (invalidated_reason IS NOT NULL))
);
CREATE INDEX l2_adjudication_item ON l2_adjudication(item_key);
CREATE VIEW l3_card_input AS
SELECT l.lexeme_id AS lexeme_id,
       l.link_id AS l2_link_id,
       u.source_id AS source_id,
       u.l0_locator AS l0_locator,
       i.rights_class AS rights_class,
       i.item_id AS item_id,
       i.key_stressed AS key_stressed,
       i.key_unstressed AS key_unstressed,
       i.key_fold AS key_fold,
       l.adjudication_id AS adjudication_id
FROM l2_link AS l
JOIN l1_lex_item AS i ON i.item_id = l.item_id
JOIN l1_source_unit AS u ON u.unit_id = i.unit_id
WHERE l.lexeme_id IS NOT NULL
  AND (l.status = 'exact'
       OR (l.status = 'held' AND EXISTS (
            SELECT 1 FROM l2_adjudication AS a
            WHERE a.adjudication_id = l.adjudication_id AND a.state = 'admitted')));
"""

META_DDL = """
CREATE TABLE meta (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    generation TEXT NOT NULL,
    generation_seq INTEGER NOT NULL,
    generation_schema_version TEXT NOT NULL,
    l1_schema_version TEXT NOT NULL,
    created_at TEXT NOT NULL,
    input_manifest TEXT NOT NULL,
    input_manifest_sha256 TEXT NOT NULL,
    transform_manifest TEXT NOT NULL,
    l1_transform_digests TEXT NOT NULL,
    normalizer_manifest TEXT NOT NULL,
    normalizer_digest TEXT NOT NULL,
    store_fingerprints TEXT NOT NULL,
    resolver_version TEXT NOT NULL,
    diff_receipt TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('candidate', 'published')),
    logical_sha256 TEXT CHECK (length(logical_sha256) = 64),
    verify_receipt_sha256 TEXT,
    CHECK ((status = 'published') = (verify_receipt_sha256 IS NOT NULL)),
    CHECK ((status = 'published') = (logical_sha256 IS NOT NULL))
);
"""

LOOKUP_DDL = f"""
CREATE TABLE lookup_provenance (
    provenance_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    source_id TEXT NOT NULL CHECK (lower(source_id) NOT IN ({_in(PHASE1_EXCLUDED_SOURCES)})),
    edition TEXT NOT NULL,
    raw_locator TEXT NOT NULL,
    raw_sha256 TEXT NOT NULL CHECK (length(raw_sha256) = 64),
    source_native_id TEXT NOT NULL,
    parser_version TEXT NOT NULL,
    UNIQUE (source_id, raw_locator, source_native_id)
);
CREATE INDEX lookup_provenance_unit ON lookup_provenance(unit_id);

CREATE TABLE lookup_ulif_entries (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    headword_key TEXT NOT NULL,
    homonym_ordinal INTEGER NOT NULL CHECK (homonym_ordinal >= 1),
    canonical_headword TEXT NOT NULL,
    grammatical_label TEXT NOT NULL,
    sense_gloss TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    register_position TEXT NOT NULL,
    homonym_checked INTEGER NOT NULL CHECK (homonym_checked IN (0, 1)),
    raw_response_ref TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    response_sha256 TEXT NOT NULL,
    entry_parser_version TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('ok', 'not_found', 'transient_error', 'parse_error')),
    UNIQUE (headword_key, homonym_ordinal)
);
CREATE INDEX lookup_ulif_entries_key ON lookup_ulif_entries(headword_key, homonym_ordinal, source_id);
CREATE INDEX lookup_ulif_entries_unit ON lookup_ulif_entries(unit_id);

CREATE TABLE lookup_ulif_sections (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    entry_id INTEGER NOT NULL REFERENCES lookup_ulif_entries(source_id),
    kind TEXT NOT NULL CHECK (kind IN ('paradigm', 'synonyms', 'antonyms', 'phraseology')),
    source_order INTEGER NOT NULL CHECK (source_order >= 0),
    sense_or_group_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    UNIQUE (entry_id, kind, source_order)
);
CREATE INDEX lookup_ulif_sections_entry ON lookup_ulif_sections(entry_id, kind, source_order, source_id);
CREATE INDEX lookup_ulif_sections_unit ON lookup_ulif_sections(unit_id);

CREATE TABLE lookup_ulif_auth (
    entry_id INTEGER PRIMARY KEY REFERENCES lookup_ulif_entries(source_id),
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    auth_status TEXT,
    failure_reason TEXT,
    entry_fingerprint TEXT NOT NULL CHECK (length(entry_fingerprint) = 64),
    manifest_sha256 TEXT NOT NULL,
    page_sha256 TEXT NOT NULL,
    forms_parser_version TEXT NOT NULL,
    is_invariable INTEGER NOT NULL CHECK (is_invariable IN (0, 1)),
    replayed_headword TEXT NOT NULL,
    replayed_content_sha256 TEXT NOT NULL,
    record_json TEXT NOT NULL
);
CREATE INDEX lookup_ulif_auth_unit ON lookup_ulif_auth(unit_id);

CREATE TABLE lookup_ulif_forms (
    form_row_id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    entry_id INTEGER NOT NULL REFERENCES lookup_ulif_entries(source_id),
    source_ordinal INTEGER NOT NULL CHECK (source_ordinal >= 1),
    entry_key TEXT NOT NULL,
    form_key TEXT NOT NULL,
    form_unstressed TEXT NOT NULL,
    form_stressed TEXT NOT NULL,
    stress_vowel_indices_json TEXT NOT NULL,
    grammatical_tags_json TEXT NOT NULL,
    unmapped_labels_json TEXT NOT NULL,
    variant_order INTEGER NOT NULL,
    preposition TEXT NOT NULL,
    marked_asterisk INTEGER NOT NULL CHECK (marked_asterisk IN (0, 1)),
    is_lemma INTEGER NOT NULL CHECK (is_lemma IN (0, 1)),
    is_invariable INTEGER NOT NULL CHECK (is_invariable IN (0, 1)),
    dual_stress_flag INTEGER NOT NULL CHECK (dual_stress_flag IN (0, 1)),
    pedagogical_stressed_form TEXT NOT NULL,
    source_page_sha256 TEXT NOT NULL,
    parser_version TEXT NOT NULL,
    source_entry_fingerprint TEXT NOT NULL,
    UNIQUE (entry_id, source_ordinal)
);
CREATE INDEX lookup_ulif_forms_entry ON lookup_ulif_forms(entry_id, source_ordinal);
CREATE INDEX lookup_ulif_forms_key ON lookup_ulif_forms(form_key, entry_id, source_ordinal);
CREATE INDEX lookup_ulif_forms_unit ON lookup_ulif_forms(unit_id);

CREATE TABLE lookup_vesum_forms (
    form_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    entry_id INTEGER NOT NULL,
    lemma_key TEXT NOT NULL,
    form_key TEXT NOT NULL,
    lemma TEXT NOT NULL,
    word_form TEXT NOT NULL,
    pos TEXT NOT NULL,
    tags TEXT NOT NULL,
    source_comment TEXT,
    source_location TEXT NOT NULL,
    has_hidden_marker INTEGER NOT NULL CHECK (has_hidden_marker IN (0, 1))
);
CREATE INDEX lookup_vesum_forms_lemma_key ON lookup_vesum_forms(lemma_key, entry_id, form_id);
CREATE INDEX lookup_vesum_forms_lemma ON lookup_vesum_forms(lemma, entry_id, form_id);
CREATE INDEX lookup_vesum_forms_form_key ON lookup_vesum_forms(form_key, form_id);
CREATE INDEX lookup_vesum_forms_unit ON lookup_vesum_forms(unit_id);

CREATE TABLE lookup_vesum_markers (
    form_id INTEGER NOT NULL REFERENCES lookup_vesum_forms(form_id),
    marker TEXT NOT NULL,
    origin TEXT NOT NULL CHECK (origin IN ('tag', 'comment')),
    marker_class TEXT NOT NULL,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    PRIMARY KEY (form_id, marker, origin)
) WITHOUT ROWID;
CREATE INDEX lookup_vesum_markers_form ON lookup_vesum_markers(form_id, marker);
CREATE INDEX lookup_vesum_markers_unit ON lookup_vesum_markers(unit_id);

CREATE TABLE lookup_puls (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    headword_key TEXT NOT NULL,
    word TEXT NOT NULL,
    guideword TEXT NOT NULL,
    level TEXT NOT NULL,
    pos TEXT NOT NULL,
    entry_type TEXT NOT NULL,
    text TEXT NOT NULL,
    source_label TEXT NOT NULL
);
CREATE INDEX lookup_puls_key ON lookup_puls(headword_key, source_id);
CREATE INDEX lookup_puls_unit ON lookup_puls(unit_id);

CREATE TABLE lookup_vts_entries (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    dictionary_slug TEXT NOT NULL CHECK (dictionary_slug = 'vts'),
    headword_key TEXT NOT NULL,
    word TEXT NOT NULL,
    dictionary_label TEXT NOT NULL,
    source_url TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    has_source_footer INTEGER NOT NULL CHECK (has_source_footer IN (0, 1)),
    quarantined INTEGER NOT NULL CHECK (quarantined IN (0, 1)),
    CHECK (has_source_footer = 1 OR quarantined = 1)
);
CREATE INDEX lookup_vts_entries_key ON lookup_vts_entries(dictionary_slug, headword_key, source_id);
CREATE INDEX lookup_vts_entries_unit ON lookup_vts_entries(unit_id);

CREATE TABLE lookup_vts_partitions (
    partition_id INTEGER PRIMARY KEY,
    source_id INTEGER NOT NULL REFERENCES lookup_vts_entries(source_id),
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    dictionary_slug TEXT NOT NULL CHECK (dictionary_slug = 'vts'),
    headword_key TEXT NOT NULL,
    rule_mode TEXT NOT NULL CHECK (rule_mode IN ('standard', 'a1')),
    partition_ordinal INTEGER NOT NULL CHECK (partition_ordinal >= 1),
    homonym_roman TEXT NOT NULL,
    headword_stressed TEXT NOT NULL,
    stress_variants_json TEXT NOT NULL,
    pos TEXT,
    aspect TEXT,
    genitive TEXT,
    implicit_head INTEGER NOT NULL CHECK (implicit_head IN (0, 1)),
    sense_numbers_json TEXT NOT NULL,
    body_text TEXT,
    span_start INTEGER NOT NULL CHECK (span_start >= 0),
    span_end INTEGER NOT NULL CHECK (span_end >= span_start),
    refusal_reason TEXT,
    UNIQUE (source_id, rule_mode, partition_ordinal)
);
CREATE INDEX lookup_vts_partitions_key
    ON lookup_vts_partitions(dictionary_slug, headword_key, rule_mode, source_id, partition_ordinal);
CREATE INDEX lookup_vts_partitions_unit ON lookup_vts_partitions(unit_id);

CREATE TABLE lookup_vts_quarantine (
    source_id INTEGER PRIMARY KEY REFERENCES lookup_vts_entries(source_id),
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    dictionary_slug TEXT NOT NULL CHECK (dictionary_slug = 'vts'),
    headword_key TEXT NOT NULL,
    refusal_code TEXT NOT NULL,
    raw_sha256 TEXT NOT NULL CHECK (length(raw_sha256) = 64)
);
CREATE INDEX lookup_vts_quarantine_key ON lookup_vts_quarantine(dictionary_slug, headword_key, source_id);
CREATE INDEX lookup_vts_quarantine_unit ON lookup_vts_quarantine(unit_id);

CREATE TABLE lookup_sum20_articles (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    wordid INTEGER NOT NULL UNIQUE,
    headword_key TEXT NOT NULL,
    headword TEXT NOT NULL,
    stressed_headword TEXT NOT NULL,
    pos TEXT NOT NULL,
    grammar TEXT NOT NULL,
    article_text TEXT NOT NULL,
    definition_text TEXT NOT NULL,
    official_url TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    article_parser_version TEXT NOT NULL,
    quarantine_reason TEXT NOT NULL
);
CREATE INDEX lookup_sum20_articles_key ON lookup_sum20_articles(headword_key, source_id);
CREATE INDEX lookup_sum20_articles_unit ON lookup_sum20_articles(unit_id);

CREATE TABLE lookup_sum20_senses (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    article_id INTEGER NOT NULL REFERENCES lookup_sum20_articles(source_id),
    sense_order INTEGER NOT NULL,
    definition TEXT NOT NULL,
    register_labels_json TEXT NOT NULL,
    UNIQUE (article_id, sense_order)
);
CREATE INDEX lookup_sum20_senses_article ON lookup_sum20_senses(article_id, sense_order, source_id);
CREATE INDEX lookup_sum20_senses_unit ON lookup_sum20_senses(unit_id);

CREATE TABLE lookup_sum20_citations (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    article_id INTEGER NOT NULL REFERENCES lookup_sum20_articles(source_id),
    sense_ref INTEGER NOT NULL,
    citation_order INTEGER NOT NULL,
    citation_text TEXT NOT NULL,
    parsed_bib_fields_json TEXT NOT NULL,
    UNIQUE (article_id, citation_order)
);
CREATE INDEX lookup_sum20_citations_article ON lookup_sum20_citations(article_id, citation_order, source_id);
CREATE INDEX lookup_sum20_citations_unit ON lookup_sum20_citations(unit_id);

CREATE TABLE lookup_sum20_mirror_articles (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    mirror_url TEXT NOT NULL UNIQUE,
    source_url TEXT NOT NULL,
    mirror TEXT NOT NULL,
    lemma TEXT NOT NULL,
    headword TEXT NOT NULL,
    headword_key TEXT NOT NULL,
    title TEXT NOT NULL,
    article_text TEXT NOT NULL,
    senses_json TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    content_sha256 TEXT NOT NULL,
    import_id INTEGER NOT NULL,
    official_relation TEXT NOT NULL CHECK (
        official_relation IN ('mirror_only', 'agrees_with_official', 'official_quarantined', 'differs_from_official')
    ),
    is_served INTEGER NOT NULL CHECK (is_served IN (0, 1))
);
CREATE INDEX lookup_sum20_mirror_key ON lookup_sum20_mirror_articles(headword_key, source_id);
CREATE INDEX lookup_sum20_mirror_unit ON lookup_sum20_mirror_articles(unit_id);

CREATE TABLE lookup_sum20_mirror_partitions (
    partition_id INTEGER PRIMARY KEY,
    article_id INTEGER NOT NULL REFERENCES lookup_sum20_mirror_articles(source_id),
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    headword_key TEXT NOT NULL,
    rule_mode TEXT NOT NULL CHECK (rule_mode IN ('standard', 'a1')),
    partition_ordinal INTEGER NOT NULL CHECK (partition_ordinal >= 1),
    partition_label TEXT NOT NULL,
    headword_stressed TEXT NOT NULL,
    pos TEXT,
    aspect TEXT,
    body_text TEXT,
    span_start INTEGER NOT NULL CHECK (span_start >= 0),
    span_end INTEGER NOT NULL CHECK (span_end >= span_start),
    refusal_reason TEXT,
    UNIQUE (article_id, rule_mode, partition_ordinal)
);
CREATE INDEX lookup_sum20_mirror_parts_key
    ON lookup_sum20_mirror_partitions(headword_key, rule_mode, article_id, partition_ordinal);
CREATE INDEX lookup_sum20_mirror_parts_unit ON lookup_sum20_mirror_partitions(unit_id);

CREATE TABLE lookup_esum (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    headword_key TEXT NOT NULL,
    lemma TEXT NOT NULL,
    vol INTEGER NOT NULL,
    page INTEGER NOT NULL,
    entry_hash TEXT NOT NULL,
    etymology_text TEXT NOT NULL,
    cognates_json TEXT NOT NULL,
    source_label TEXT NOT NULL
);
CREATE INDEX lookup_esum_key ON lookup_esum(headword_key, source_id);
CREATE INDEX lookup_esum_lemma ON lookup_esum(lemma, source_id);
CREATE INDEX lookup_esum_unit ON lookup_esum(unit_id);

CREATE TABLE lookup_grinchenko (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    headword_key TEXT NOT NULL,
    word TEXT NOT NULL,
    definition TEXT NOT NULL,
    source_label TEXT NOT NULL,
    evidence_role TEXT NOT NULL CHECK (evidence_role = 'pre_soviet_witness')
);
CREATE INDEX lookup_grinchenko_key ON lookup_grinchenko(headword_key, source_id);
CREATE INDEX lookup_grinchenko_word ON lookup_grinchenko(word, source_id);
CREATE INDEX lookup_grinchenko_unit ON lookup_grinchenko(unit_id);

CREATE TABLE lookup_atlas_articles (
    slug TEXT PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    lemma_key TEXT NOT NULL,
    lemma TEXT NOT NULL,
    display_head TEXT NOT NULL,
    entry_type TEXT NOT NULL,
    pos TEXT,
    gloss TEXT,
    review_state TEXT NOT NULL,
    visibility TEXT NOT NULL,
    cefr TEXT,
    heritage_classification TEXT,
    created_at TEXT,
    updated_at TEXT,
    route_order INTEGER,
    is_public_route INTEGER CHECK (is_public_route IS NULL OR is_public_route IN (0, 1)),
    payload_json TEXT
);
CREATE INDEX lookup_atlas_articles_key ON lookup_atlas_articles(lemma_key, slug);
CREATE INDEX lookup_atlas_articles_lemma ON lookup_atlas_articles(lemma, slug);
CREATE INDEX lookup_atlas_articles_unit ON lookup_atlas_articles(unit_id);

CREATE TABLE lookup_atlas_aliases (
    target_slug TEXT NOT NULL REFERENCES lookup_atlas_articles(slug),
    alias TEXT NOT NULL,
    kind TEXT NOT NULL,
    alias_key TEXT NOT NULL,
    source_label TEXT,
    visibility TEXT NOT NULL,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    PRIMARY KEY (target_slug, kind, alias)
) WITHOUT ROWID;
CREATE INDEX lookup_atlas_aliases_key ON lookup_atlas_aliases(alias_key, target_slug);
CREATE INDEX lookup_atlas_aliases_unit ON lookup_atlas_aliases(unit_id);

CREATE TABLE lookup_atlas_enrichment (
    slug TEXT NOT NULL REFERENCES lookup_atlas_articles(slug),
    section TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    source_label TEXT,
    filled_at TEXT,
    phase TEXT,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    PRIMARY KEY (slug, section)
) WITHOUT ROWID;
CREATE INDEX lookup_atlas_enrichment_unit ON lookup_atlas_enrichment(unit_id);

CREATE TABLE lookup_atlas_relations (
    slug TEXT NOT NULL REFERENCES lookup_atlas_articles(slug),
    related_slug TEXT NOT NULL,
    relation TEXT NOT NULL,
    provenance_label TEXT NOT NULL,
    entry_type TEXT,
    component_role TEXT,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    PRIMARY KEY (slug, related_slug, relation, provenance_label)
) WITHOUT ROWID;
CREATE INDEX lookup_atlas_relations_unit ON lookup_atlas_relations(unit_id);

CREATE TABLE lookup_atlas_provenance (
    slug TEXT NOT NULL REFERENCES lookup_atlas_articles(slug),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 1),
    source_family TEXT,
    source_locator TEXT,
    extraction_mode TEXT,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    PRIMARY KEY (slug, ordinal)
) WITHOUT ROWID;
CREATE INDEX lookup_atlas_provenance_unit ON lookup_atlas_provenance(unit_id);

CREATE TABLE lookup_wiktionary (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    headword_key TEXT NOT NULL,
    word TEXT NOT NULL,
    definitions TEXT NOT NULL,
    synonyms TEXT NOT NULL,
    antonyms TEXT NOT NULL,
    text TEXT NOT NULL,
    source_label TEXT NOT NULL
);
CREATE INDEX lookup_wiktionary_key ON lookup_wiktionary(headword_key, source_id);
CREATE INDEX lookup_wiktionary_word ON lookup_wiktionary(word, source_id);
CREATE INDEX lookup_wiktionary_unit ON lookup_wiktionary(unit_id);

CREATE TABLE lookup_dmklinger (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    headword_key TEXT NOT NULL,
    word TEXT NOT NULL,
    pos TEXT NOT NULL,
    translations_json TEXT NOT NULL,
    text TEXT NOT NULL,
    source_label TEXT NOT NULL
);
CREATE INDEX lookup_dmklinger_key ON lookup_dmklinger(headword_key, source_id);
CREATE INDEX lookup_dmklinger_word ON lookup_dmklinger(word, source_id);
CREATE INDEX lookup_dmklinger_unit ON lookup_dmklinger(unit_id);

CREATE TABLE lookup_slovnyk (
    source_id INTEGER PRIMARY KEY,
    unit_id INTEGER NOT NULL REFERENCES l1_source_unit(unit_id),
    provenance_id INTEGER NOT NULL REFERENCES lookup_provenance(provenance_id),
    dictionary_slug TEXT NOT NULL CHECK (
        lower(dictionary_slug) NOT IN ('vts', {_in(EXCLUDED_SLOVNYK_SLUGS)})
    ),
    headword_key TEXT NOT NULL,
    word TEXT NOT NULL,
    dictionary_label TEXT NOT NULL,
    source_url TEXT NOT NULL,
    text TEXT,
    content_sha256 TEXT NOT NULL,
    use_role TEXT NOT NULL,
    is_modern INTEGER NOT NULL CHECK (is_modern IN (0, 1)),
    is_dialect INTEGER NOT NULL CHECK (is_dialect IN (0, 1)),
    is_russianism INTEGER NOT NULL CHECK (is_russianism IN (0, 1)),
    has_source_footer INTEGER NOT NULL CHECK (has_source_footer IN (0, 1)),
    quarantined INTEGER NOT NULL CHECK (quarantined IN (0, 1)),
    refusal_code TEXT
);
CREATE INDEX lookup_slovnyk_slug_key ON lookup_slovnyk(dictionary_slug, headword_key, source_id);
CREATE INDEX lookup_slovnyk_key ON lookup_slovnyk(headword_key, dictionary_slug, source_id);
CREATE INDEX lookup_slovnyk_unit ON lookup_slovnyk(unit_id);
"""

FULL_DDL = L1_DDL + L2_DDL + LOOKUP_DDL + META_DDL


def l1_ddl_sha256() -> str:
    return sha256_text(L1_DDL)


def lookup_ddl_sha256() -> str:
    return sha256_text(LOOKUP_DDL)


def schema_contents() -> dict[str, object]:
    return {
        "l1_schema_version": L1_SCHEMA_VERSION,
        "l1_ddl_sha256": l1_ddl_sha256(),
        "lookup_schema_version": LOOKUP_SCHEMA_VERSION,
        "lookup_ddl_sha256": lookup_ddl_sha256(),
    }
