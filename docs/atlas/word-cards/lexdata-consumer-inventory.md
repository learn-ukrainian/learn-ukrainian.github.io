# Lexdata consumer inventory

The card projection migrates first. Sources MCP migrates after card replay and the timed card build pass. SUM-11 remains a colonization-context source, and Pravopys keeps its existing spelling reader in phase 1.

**Migrate** applies to the phase-1 lookup within the card and MCP call paths. Shared modules can keep legacy access for callers outside those paths. **Stay** keeps the current reader, including readers of VESUM, ULIF raw pages, or other legacy inputs. **Reference** marks a literal hit in configuration, documentation, tests, or reference data. **Store implementation** covers lexdata's own readers, builder, and support code.

## Store contract

The builder reads Sources through its published generation receipt. It checks the file size and SHA-256 before opening the inputs and before publishing the candidate. A selected source contributes a snapshot digest and an ordered digest of the source records bound to parsed units. The logical SHA-256 covers the source pins, transform and identity-store fingerprints, and ordered lookup rows. The build report also records the SHA-256 of the closed SQLite file. Build timestamps, lineage, and reuse counts are outside the logical digest.

Source-native locators identify units. Parser-local leaf identities distinguish items within each unit. A uniqueness violation aborts the candidate. The builder reserves at least 15 GB of free space in addition to its peak disk budget and retains one verified backup. SUM-11 and Pravopys are excluded from phase-1 materialization.

## Census

The starting search covered tracked application and operational code outside the test and archive trees. Import searches and the card and MCP entry points add readers that do not name a store file directly. The table also records the storage boundary in the installed machinery package. It lists 253 operational and implementation paths plus 22 reference-only paths.

```sh
git grep -lE 'sources\.db|vesum\.db|ulif_raw\.sqlite|lexdata' -- scripts .mcp packages site .github
git grep -lE 'scripts\.(wiki\.(sources_db|pravopys_official|slovnyk_me)|atlas\.(a1_card_projection|a1_card_examples|word_card_sources|word_card_meanings)|lexicon\.(sum20_lookup|sum20_store|ulif_raw_cache))|sources_db import|import sources_db' -- scripts .mcp packages site .github
```

| Path | Disposition | Operation |
| --- | --- | --- |
| `.github/workflows/atlas-grow.yml` | Stay | Passes dictionary stores to Atlas enrichment. |
| `.mcp/servers/sources/server.py` | Migrate | Dispatches dictionary headword, form, witness, and corpus queries. SUM-11 context and Pravopys spelling stay on Sources. |
| `.mcp/servers/sources/word_card.py` | Migrate | Looks up a word card and verifies the word when the Atlas lookup needs evidence. |
| `lu_machinery/storage/generations.py` | Stay | Reads the Sources selector, generation metadata, and publication receipts. |
| `lu_machinery/storage/topology.py` | Stay | Resolves Sources, VESUM, and lexdata file identities for readers. |
| `packages/v4-runtime/src/learn_ukrainian_v4_runtime/provenance/v1/blobs/sha256/810a99504898a6147a906ef0d0966a721d2cf165ca94e1263c40a7d094f28303.blob` | Reference | Archived source provenance mentions the store. |
| `packages/v4-runtime/src/learn_ukrainian_v4_runtime/provenance/v1/blobs/sha256/e320e98f995f015c9ebbd9913b2ba317189b0d6991840bb214c30126d386eeda.blob` | Reference | Archived source provenance mentions the store. |
| `packages/v4-runtime/src/learn_ukrainian_v4_runtime/provenance/v1/blobs/sha256/e91987fe55034a2996c8c20d68fd247c44990a798b148c2311db497b8719b0be.blob` | Reference | Archived source provenance mentions the store. |
| `packages/v4-runtime/src/learn_ukrainian_v4_runtime/v4_a13_cleanup_recovery.py` | Stay | Checks source-store availability when rehearsing artifact cleanup and recovery. |
| `packages/v4-runtime/src/learn_ukrainian_v4_runtime/v4_a4_deterministic_extraction.py` | Stay | Reads `source_admission_steward`, `V4_source_byte_ingestion`. |
| `packages/v4-runtime/src/learn_ukrainian_v4_runtime/v4_source_byte_ingestion_admission.py` | Stay | Reopens admitted SQLite rows to reproduce the source bytes used in extraction. |
| `scripts/atlas/a1_card_capture.py` | Stay | Captures ULIF entry, section, and form rows with their raw-page fingerprints. Reads VESUM build identity. |
| `scripts/atlas/a1_card_examples.py` | Migrate | Reads textbook and literary chunks, verifies target-form readings, and requests examples by sense. |
| `scripts/atlas/a1_card_projection.py` | Migrate | Reads Atlas articles, ULIF entries and forms, VESUM, VTS, SUM-20, and other witnesses. Requests corpus examples and records source-read receipts. SUM-11 context stays on Sources. |
| `scripts/atlas/a1_vocabulary_inventory.py` | Stay | Checks the availability of ULIF and other source inputs for the A1 vocabulary inventory. |
| `scripts/atlas/a1_word_cards.py` | Migrate | Runs the card projection with a pinned source set and verifies the rendered output. |
| `scripts/atlas/fill_local.py` | Stay | Reads `articles`, `article_provenance`. |
| `scripts/atlas/paronyms/build.py` | Stay | Reads `sum20_mirror_articles`, `textbooks`, `textbooks_fts`. |
| `scripts/atlas/word_card_assembly.py` | Migrate | Looks up ULIF raw witnesses and assembles paradigms, spellings, senses, and source attestations. |
| `scripts/atlas/word_card_meanings.py` | Migrate | Looks up VTS by headword and reads SUM-20 articles and ordered senses. |
| `scripts/atlas/word_card_sources.py` | Migrate | Queries ULIF entry sections and paradigms, VESUM form and marker rows, PULS, and secondary witnesses. |
| `scripts/audit/atlas_source_census.py` | Stay | Reads `textbooks`. Also calls `read_source_inventories`. |
| `scripts/audit/atlas_source_entry_count.py` | Stay | Uses `classify_entry`, `read_source_inventories`, `verify_words`. |
| `scripts/audit/check_content_spelling.py` | Stay | Checks form attestation through the content lexicon reconciler. |
| `scripts/audit/check_plan.py` | Stay | Reads `textbooks`, `sources_db`. |
| `scripts/audit/check_static_practice_assets.py` | Stay | Checks generated practice assets against their recorded source evidence. |
| `scripts/audit/check_teacher_deck.py` | Stay | Reads `forms`, `textbooks`, `article_payloads`, `forms_all`. |
| `scripts/audit/checks/activity_validation.py` | Stay | Uses `verify_lemma`, `verify_word`. |
| `scripts/audit/flag_contested_calque_gold.py` | Stay | Checks form and heritage attestation before flagging contested calques. |
| `scripts/audit/generate_practice_deck.py` | Stay | Reads `forms`, `forms_all`, `form_markers`, `article_payloads`. Also calls `read_end_dictionary_stress_overlay`, `verify_stress`. |
| `scripts/audit/generate_source_inventory_review_candidates.py` | Stay | Checks exact VESUM lemma attestation for proposed inventory merges. |
| `scripts/audit/hramatka_qg_rules.py` | Stay | Reads `puls_cefr`. Also calls `classify_surface_form`, `verify_word`. |
| `scripts/audit/ingest_ua_gec_gold.py` | Stay | Reads annotated text and source metadata for gold examples. |
| `scripts/audit/lint_opsec_leaks.py` | Reference | Policy scanner references store names in public-text rules. |
| `scripts/audit/plan_references_audit.py` | Stay | Reads `textbooks`. |
| `scripts/audit/practice_quality_gate.py` | Stay | Reads `textbooks`. Also calls `inspect_word`, `verify_words`. |
| `scripts/audit/probe_uk_writing_score.py` | Stay | Uses `verify_words`. |
| `scripts/audit/sum11_sovietization_scan.py` | Stay | Reads `sum11`. |
| `scripts/audit/validate_atlas_conformance.py` | Stay | Reads `forms`, `esum_etymology`. |
| `scripts/audit/verbatim_overlap_gate.py` | Stay | Reads `sources_conn`, `literary_texts`. |
| `scripts/backup-data.sh` | Stay | Collects legacy store files for backup. |
| `scripts/benchmarks/generate_synthetic_atlas.py` | Stay | Reads `aliases`, `articles`, `article_payloads`, `article_provenance`. |
| `scripts/build/alphabet_modules.py` | Stay | Uses `verify_word`. |
| `scripts/build/linear_pipeline.py` | Stay | Reads `textbooks`, `textbook`, `corpus`. Also calls `search_heritage`, `search_literary`. |
| `scripts/build/module_memory.py` | Stay | Reads source identity and schema metadata for cached module evidence. |
| `scripts/build/phases/linear-write-seminar-folk-rules.md` | Reference | Documentation mentions the store. |
| `scripts/build/textbook_refs.py` | Stay | Reads `chunk`, `textbooks`. |
| `scripts/ci/checks.sh` | Reference | Selects checks for store readers. |
| `scripts/ci/pytest-file-durations.json` | Reference | Configuration or reference data mentions the store. |
| `scripts/config/backup-allowlist.json` | Reference | Configuration or reference data mentions the store. |
| `scripts/config/package_boundary.yaml` | Reference | Configuration mentions the store. |
| `scripts/config/sqlite_reference_allowlist.json` | Reference | Configuration or reference data mentions the store. |
| `scripts/content/video_discovery_helpers.py` | Stay | Reads `keywords`. |
| `scripts/curriculum/evidence/codes.py` | Reference | Defines source evidence reason codes. |
| `scripts/curriculum/evidence/pack.py` | Stay | Packages word and source evidence for a curriculum plan. |
| `scripts/curriculum/evidence/sources.py` | Stay | Reads `forms_all`, `textbooks`, `textbook_sections`, `literary_texts`. Also calls `lookup_ulif_label`, `search_resources`. |
| `scripts/curriculum/evidence/verify.py` | Stay | Uses `verify_words_store`, `verify_plan_glosses`, `verify_pack`. |
| `scripts/curriculum/evidence/words.py` | Stay | Builds word evidence from form, stress, sense, and attestation queries. |
| `scripts/curriculum/monitor_surface.py` | Stay | Reads `forms`. |
| `scripts/dataset/audit_literary_poltava_candidate.py` | Stay | Reads `literary_texts`. |
| `scripts/etymology/build_data_manifest.py` | Stay | Reads `esum_etymology_meta`, `esum_cognate_forms`. |
| `scripts/ingest/README.md` | Reference | Documentation mentions the store. |
| `scripts/ingest/antonenko_full_book_ingest.py` | Stay | Reads `textbooks`, `textbook_sections`. |
| `scripts/ingest/apply_zno_annotations.py` | Stay | Applies ZNO answer and topic annotations to existing source records. |
| `scripts/ingest/build_a1_closed_class.py` | Stay | Reads `puls_cefr`. |
| `scripts/ingest/build_ohoiko_a1_reference.py` | Stay | Reads `forms`. |
| `scripts/ingest/dictionary_acquisition.py` | Stay | Fetches an official SUM-20 article by word ID and parses its headword and senses. |
| `scripts/ingest/dictionary_ingest.py` | Stay | Imports dictionary entries into Sources and checks the target schema. |
| `scripts/ingest/esum_load.py` | Stay | Reads `esum_etymology_meta`, `esum_etymology`. |
| `scripts/ingest/goroh_etymology_ingest.py` | Stay | Reads `goroh_etymology`. |
| `scripts/ingest/incremental_dmklinger_ingest.py` | Stay | Checks the Sources schema before importing the translation dictionary. |
| `scripts/ingest/incremental_historical_source_ingest.py` | Stay | Reads `historical_source_records`, `historical_source_records_fts`. |
| `scripts/ingest/incremental_textbook_ingest.py` | Stay | Reads `textbooks`, `textbook_sections`, `textbooks_fts`. |
| `scripts/ingest/ohoiko_books_ingest.py` | Stay | Reads `textbooks`, `textbook_sections`. |
| `scripts/ingest/ohoiko_verbs_ingest.py` | Stay | Reads `textbooks`, `textbook_sections`. |
| `scripts/ingest/pohribnyi_pronunciation_ingest.py` | Stay | Reads `textbooks`, `textbook_sections`. |
| `scripts/ingest/pravopys_2019_ingest.py` | Stay | Reads `pravopys_paragraphs`, `pravopys_sections`. |
| `scripts/ingest/private_teacher_lessons_ingest.py` | Stay | Reads `textbooks`, `textbook_sections`. |
| `scripts/ingest/resource_catalogue_ingest.py` | Stay | Reads `resource_catalogue`, `external_articles`, `resource_catalogue_fts`, `resource_catalogue_fts_docsize`. |
| `scripts/ingest/slovnyk_me_coverage.py` | Stay | Reads `puls_cefr`, `articles`, `slovnyk_me_entries`. |
| `scripts/ingest/slovnyk_me_ingest.py` | Stay | Reads `slovnyk_me_entries`, `slovnyk_me_lookup_misses`. |
| `scripts/ingest/sum20_mirror_import.py` | Stay | Reads `sum20_mirror_articles`, `sum20_slovnyk_articles`, `sum20_slovnyk_outcomes`, `sum20_articles`. Also calls `query_sum20`. |
| `scripts/ingest/sum20_official_ingest.py` | Stay | Reads the ingest checkpoint and official word IDs before updating parsed articles. |
| `scripts/ingest/sum20_quarantine_unverified.py` | Stay | Checks verification metadata on SUM-20 records before quarantine. |
| `scripts/ingest/ua_gec_ingest.py` | Stay | Imports annotated error and correction pairs into Sources. |
| `scripts/ingest/ulp_lesson_notes_ingest.py` | Stay | Reads `textbooks`, `textbook_sections`. |
| `scripts/ingest/ulp_to_jsonl.py` | Stay | Reads `textbooks`. |
| `scripts/ingest/verify_stem_coverage.py` | Stay | Reads `textbooks`, `textbooks_fts`. |
| `scripts/ingest/wiktionary_etymology_ingest.py` | Stay | Reads `wiktionary_etymology`. |
| `scripts/ingest/zno_ingest.py` | Stay | Imports official exam records into Sources. |
| `scripts/lexdata/__init__.py` | Store implementation | Package entry point. |
| `scripts/lexdata/__main__.py` | Store implementation | Delegates to the store CLI. |
| `scripts/lexdata/build_store.py` | Store implementation | Reads pinned upstream stores and reusable parsed units. |
| `scripts/lexdata/canonical.py` | Store implementation | Hashes canonical records and store files. |
| `scripts/lexdata/case_signal.py` | Store implementation | Computes case metadata on lexical forms. |
| `scripts/lexdata/cli.py` | Store implementation | Reads a generation for status and verification. |
| `scripts/lexdata/derive.py` | Store implementation | Derives leaf keys and provenance fingerprints. |
| `scripts/lexdata/generation.py` | Store implementation | Pins a read-only generation and checks manifest dependencies. |
| `scripts/lexdata/l2_stage.py` | Store implementation | Reads L1 leaves and derives links for L2. |
| `scripts/lexdata/normalization_vectors.json` | Store implementation | Fixture for the bound normalizer. |
| `scripts/lexdata/normalize.py` | Store implementation | Normalizes source forms for lookup keys. |
| `scripts/lexdata/records.py` | Store implementation | Defines source rows, unit fingerprints, and selection digests. |
| `scripts/lexdata/rights.py` | Store implementation | Binds a source to its rights register. |
| `scripts/lexdata/rule_tables.py` | Store implementation | Defines parser dispositions and refusal reasons. |
| `scripts/lexdata/schema.py` | Store implementation | Defines store tables, provenance partitions, and integrity constraints. |
| `scripts/lexdata/stress.py` | Store implementation | Computes stressed and unstressed lookup keys. |
| `scripts/lexdata/transforms.py` | Store implementation | Reads registered parser and normalizer digests. |
| `scripts/lexdata/verify.py` | Store implementation | Reads stored rows, provenance, and manifest metadata for verification. |
| `scripts/lexicon/README.md` | Reference | Documentation mentions the store. |
| `scripts/lexicon/admit_fmu_boosters.py` | Stay | Uses `verify_word`. |
| `scripts/lexicon/admit_stem_slice_2a.py` | Stay | Matches STEM lemmas and source-inventory fingerprints before Atlas admission. |
| `scripts/lexicon/admit_teacher_table.py` | Stay | Uses `verify_words`. |
| `scripts/lexicon/admit_textbook_book_glossary.py` | Stay | Uses `resolve_sources_db`. |
| `scripts/lexicon/audit_sum11_relations.py` | Stay | Reads `article_payloads`, `articles`. |
| `scripts/lexicon/build_data_manifest.py` | Stay | Records source availability and lexical inputs in the build manifest. |
| `scripts/lexicon/build_teacher_deck_cloze.py` | Stay | Reads `textbook`, `textbooks_fts`. Also calls `verify_lemma`. |
| `scripts/lexicon/calque_corrections.py` | Reference | Defines calque correction evidence and its source roles. |
| `scripts/lexicon/census_atlas_6371_textbook_leftover.py` | Stay | Uses `load_atlas_lemma_keys`. |
| `scripts/lexicon/curated_heteronyms_batch3.py` | Stay | Checks VESUM evidence for candidate heteronym identities. |
| `scripts/lexicon/curated_membership_evidence.py` | Stay | Reads `ulif_dictua_sections`, `ulif_dictua_entries`. |
| `scripts/lexicon/curated_seed_atlas_admission.py` | Stay | Reads `puls_cefr`. |
| `scripts/lexicon/curated_textbook_jsonl_repromote.py` | Stay | Reads `textbooks`. Also calls `verify_word`, `verify_words`. |
| `scripts/lexicon/curriculum_atlas_intake.py` | Stay | Uses `classify_lemma`. |
| `scripts/lexicon/enrich_heteronyms.py` | Stay | Reads `sum20_articles`, `headword`, `article_payloads`. Also calls `open_sum20`, `lookup_decolonized_heteronym_evidence`. |
| `scripts/lexicon/enrich_manifest.py` | Stay | Reads `ulif_dictua_entries`, `literary_texts`, `ulif_dictua_sections`. Also calls `lookup_key`, `classify_lemma`. |
| `scripts/lexicon/extract_textbook_chunk_headword_inventory.py` | Stay | Reads `chunk`. Also calls `verify_words`. |
| `scripts/lexicon/fix_esum_garbled_etymologies.py` | Stay | Finds garbled ESUM entries and checks replacement Goroh witnesses. |
| `scripts/lexicon/generate_antonym_candidates.py` | Stay | Reads `forms`. |
| `scripts/lexicon/generate_vesum_aliases.py` | Stay | Uses `verify_word`. |
| `scripts/lexicon/generate_vesum_form_shards.py` | Stay | Reads `forms`. |
| `scripts/lexicon/grow_lexicon_from_content.py` | Stay | Matches content lemmas against current lexicon entries before adding candidates. |
| `scripts/lexicon/heritage_calque_wave.py` | Stay | Uses `verify_words`. |
| `scripts/lexicon/heritage_classifier.py` | Stay | Reads `literary_texts`, `esum_etymology_meta`, `sum11`, `esum_etymology`. Also calls `verify_lemma`, `verify_word`. |
| `scripts/lexicon/import_ohoiko_vocab.py` | Stay | Reads `textbook_sections`, `textbooks`. |
| `scripts/lexicon/load_relation_candidates.py` | Stay | Reads `relation_pairs`, `slovnyk_me_entries`. |
| `scripts/lexicon/migrate_sum11_sovietization.py` | Stay | Checks whether the SUM-11 table has the colonization-context columns before migration. |
| `scripts/lexicon/mine_wikipedia_relations.py` | Stay | Reads `forms`. |
| `scripts/lexicon/ohoiko_quality_enrichment.py` | Stay | Reads `textbooks`, `textbook_sections`. |
| `scripts/lexicon/promote_atlas_6370_named_multiword_residual.py` | Stay | Checks source-inventory attestation for selected multiword Atlas entries. |
| `scripts/lexicon/promote_teacher_lesson_intake.py` | Stay | Uses `verify_words`. |
| `scripts/lexicon/reconcile_calque_clusters.py` | Stay | Reads `articles`, `article_payloads`, `textbooks_fts`. Also calls `verify_lemma`. |
| `scripts/lexicon/reconcile_sum20.py` | Stay | Reads `sum20_slovnyk_articles`, `sum20_articles`. Also calls `open_sources`. |
| `scripts/lexicon/reenrich_thin_manifest_entries.py` | Stay | Uses `verify_word`. |
| `scripts/lexicon/repair_ohoiko_headwords.py` | Stay | Reads `textbooks`. Also calls `inspect_word`. |
| `scripts/lexicon/repair_plural_noun_aliases.py` | Stay | Reads plural and singular lemma evidence when repairing Atlas aliases. |
| `scripts/lexicon/repair_truncated_definition_cards.py` | Stay | Checks candidate Atlas definitions against dictionary evidence before repair. |
| `scripts/lexicon/runner/README-offline-enrich.md` | Reference | Documentation mentions the store. |
| `scripts/lexicon/runner/enrich_offline_20k.py` | Stay | Reads staged Sources evidence for offline lexicon enrichment. |
| `scripts/lexicon/runner/fetch_ulif_homonyms.py` | Stay | Reads `ulif_dictua_entries`, `DictUA`, `ulif_dictua_sections`, `puls_cefr`. |
| `scripts/lexicon/runner/generate_pr1_fixture.py` | Stay | Uses `resolve_sources_slice`. |
| `scripts/lexicon/runner/launch_enrich.sh` | Stay | Passes legacy evidence inputs to the enrichment runner. |
| `scripts/lexicon/runner/launch_reenrich_class_b.sh` | Stay | Passes staged Sources evidence to the re-enrichment runner. |
| `scripts/lexicon/runner/launch_reenrich_class_b_remote.sh` | Stay | Stages lexicon evidence for the re-enrichment runner. |
| `scripts/lexicon/runner/network_cache.py` | Stay | References the Sources path to prevent cache code from opening it. |
| `scripts/lexicon/runner/network_worker.py` | Stay | Refuses direct Sources DB access in the network worker. |
| `scripts/lexicon/runner/reduce_ulif_20k.py` | Stay | Uses staged ULIF entry and paradigm evidence during reduction. |
| `scripts/lexicon/runner/sources_guard.py` | Stay | Identifies the Sources store to enforce read restrictions. |
| `scripts/lexicon/runner/sqlite_ro.py` | Stay | Opens a staged Sources store for read-only queries. |
| `scripts/lexicon/runner/ulif_dictua_parse.py` | Stay | Reads `headword`. |
| `scripts/lexicon/runner/ulif_dictua_store.py` | Stay | Checks and updates the ULIF entry schema in the runner store. |
| `scripts/lexicon/runner/ulif_forms.py` | Stay | Reads `ulif_forms_failures`, `ulif_forms`, `ulif_dictua_entries`, `ulif_forms_build`. Also calls `verify_stress`. |
| `scripts/lexicon/sum20_lookup.py` | Stay | Looks up SUM-20 articles and builds separate SUM-11 colonization context and heteronym evidence. |
| `scripts/lexicon/sum20_store.py` | Migrate | Reads canonical SUM-20 articles and senses and resolves official and mirror results. The existing lexdata selector still validates its generation. |
| `scripts/lexicon/teacher_deck.py` | Stay | Builds teacher-deck entries from staged lexical records. |
| `scripts/lexicon/teacher_deck_shard.py` | Stay | Reads `textbooks`, `textbooks_fts`, `article_payloads`, `forms_all`. Also calls `verify_words`, `verify_lemma`. |
| `scripts/lexicon/thin_page_report.py` | Stay | Reads `ulif_dictua_entries`, `sum20_articles`, `esum_etymology_meta`, `puls_cefr`. |
| `scripts/lexicon/tools/migrate_ulif_raw.py` | Stay | Reads `ulif_dictua_entries`, `ulif_dictua_sections`. |
| `scripts/lexicon/triage_needs_review.py` | Stay | Uses `verify_words`. |
| `scripts/lexicon/ulif_raw_cache.py` | Stay | Reads ULIF raw response bytes by authenticated cache locator. |
| `scripts/lexicon/ulp_glossary_parse.py` | Stay | Parses headwords, stress, and sense order for ULP glossary ingestion. |
| `scripts/lexicon/ulp_taught_pair_extractor.py` | Stay | Reads `textbooks`. Also calls `classify_lemma`, `verify_word`. |
| `scripts/lexicon/verify_manifest.py` | Stay | Checks Atlas entries for evidence roles and marks SUM-11 colonization context. |
| `scripts/lexicon/verify_synonym_pairs.py` | Stay | Checks proposed synonym pairs against source text and dictionary evidence. |
| `scripts/lint/mypy_baseline.json` | Reference | Configuration or reference data mentions the store. |
| `scripts/practice/extract_textbook_error_corrections.py` | Stay | Reads `textbooks`, `textbook`, `form_markers`, `forms_all`. |
| `scripts/practice/interjection_mechanics_engine.py` | Stay | Reads `forms_all`. |
| `scripts/practice/pronoun_mechanics_engine.py` | Stay | Reads `forms_all`, `forms`. |
| `scripts/practice_deck/end_dictionaries.py` | Stay | Reads `textbook_sections`, `definitions`. |
| `scripts/practice_deck/publish.py` | Stay | Checks the end-dictionary evidence used by a practice-deck release. |
| `scripts/practice_deck/recover_markup_osvita.py` | Stay | Reads ZNO option text and retrieves markup for comparison. |
| `scripts/practice_deck/zno.py` | Stay | Reads question and answer context for practice-deck items. |
| `scripts/project_api/route_contracts.py` | Reference | Declares request and response contracts for store-backed APIs. |
| `scripts/project_api/wiki_router.py` | Stay | Dispatches wiki article, source inventory, and module evidence requests. |
| `scripts/projects/open_model_data/audit_assistant_quality.py` | Stay | Reads `forms_all`, `textbooks`. |
| `scripts/projects/open_model_data/audit_dataset_acceptance.py` | Stay | Reads `forms_all`. |
| `scripts/projects/open_model_data/build_decolonization_cases.py` | Stay | Reads `external_articles`, `forms_all`, `sum20_articles`, `ulif_dictua_entries`. |
| `scripts/projects/open_model_data/build_grammar_component_8342.py` | Stay | Reads `forms_all`. |
| `scripts/projects/open_model_data/decolonization_evidence_catalog.py` | Stay | Records the provenance and permitted use of evidence for decolonization data. |
| `scripts/projects/open_model_data/evidence_cache_canaries.py` | Stay | Reads `ulif_dictua_entries`, `ulif_dictua_sections`, `slovnyk_me_entries`. |
| `scripts/projects/open_model_data/generate_atlas_pairing.py` | Stay | Reads Atlas lemma and article records for dataset pairing. |
| `scripts/projects/open_model_data/grammar_linguistic_catalog.py` | Stay | Reads `forms_all`. |
| `scripts/projects/open_model_data/holdings_manifest.py` | Stay | Reads `ulif_dictua_sections`, `textbooks`, `sum20_articles`, `forms_all`. |
| `scripts/projects/open_model_data/inventory_existing_assets.py` | Stay | Reads `literary_texts`, `textbooks`, `forms`, `external_articles`. |
| `scripts/projects/open_model_data/language_contact_detector.py` | Stay | Uses `verify_words`. |
| `scripts/projects/open_model_data/model_ready_view_production.py` | Stay | Uses `verify_words`. |
| `scripts/projects/open_model_data/phase3_cycle007_evidence_compiler.py` | Stay | Uses `verify_words`. |
| `scripts/projects/open_model_data/phase3_decolonization_partition.py` | Stay | Reads `forms_all`, `textbooks`. |
| `scripts/projects/open_model_data/phase3_heldout_partition.py` | Stay | Uses `verify_role_binding`, `verify_heldout_seal_custody`, `verify_artifacts`. |
| `scripts/projects/open_model_data/phase3_lexical_coverage.py` | Stay | Checks which source-backed lexical references occur in dataset rows. |
| `scripts/projects/open_model_data/phase3_live_ingest_gate.py` | Stay | Reads `textbooks`, `textbooks_fts`, `textbook_sections`. |
| `scripts/projects/open_model_data/phase3_saint_sophia_db_reconciliation.py` | Stay | Reads `historical_source_records`, `historical_source_records_fts`. |
| `scripts/projects/open_model_data/phase3_school_context_negative_recovery.py` | Stay | Uses `verify_existing`. |
| `scripts/projects/open_model_data/phase3_vspu_db_cutover.py` | Stay | Reads `textbooks`, `textbook_sections`, `textbooks_fts`. |
| `scripts/projects/open_model_data/quarantine.py` | Stay | Uses `verify_inventory`. |
| `scripts/projects/open_model_data/review_build/README.md` | Reference | Documentation mentions the store. |
| `scripts/projects/open_model_data/review_build/components/WP6.md` | Reference | Documentation mentions the store. |
| `scripts/projects/open_model_data/review_build/components/antonenko.py` | Stay | Reads `forms_all`. |
| `scripts/projects/open_model_data/review_build/components/c5.py` | Stay | Reads `pravopys_paragraphs`. |
| `scripts/projects/open_model_data/review_build/components/c6b.py` | Stay | Builds dataset review evidence from the pinned component inputs. |
| `scripts/projects/open_model_data/review_build/components/wp3_sources.py` | Stay | Links source evidence to sense units for dataset review. |
| `scripts/projects/open_model_data/review_build/request.py` | Stay | Declares the source inputs for a dataset review request. |
| `scripts/projects/open_model_data/review_build/snapshot.py` | Stay | Checks VESUM attestation and binds the source snapshot for review. |
| `scripts/projects/open_model_data/silver_evidence_factory.py` | Stay | Reads `ulif_dictua_entries`, `slovnyk_me_entries`. |
| `scripts/projects/open_model_data/v4_decolonization_reasoning.py` | Stay | Reads `textbooks`, `forms`, `textbooks_fts`, `forms_all`. |
| `scripts/projects/open_model_data/v4_differential_soviet_miner.py` | Stay | Reads `forms_all`, `sum11`. |
| `scripts/projects/open_model_data/v4_human_source_dataset.py` | Stay | Uses `verify_dataset`, `resolve_record_text`. |
| `scripts/projects/open_model_data/v4_mine_corpus_calques.py` | Stay | Reads `textbook`, `textbooks`, `forms_all`. |
| `scripts/projects/open_model_data/v4_mine_gold_seeds.py` | Stay | Reads `forms`, `forms_all`, `vesum_attestation`. |
| `scripts/projects/open_model_data/v4_mine_stem_controls.py` | Stay | Reads `forms`, `forms_all`, `textbooks`. |
| `scripts/projects/open_model_data/v4_mine_uagec_calques.py` | Stay | Reads `textbooks`, `forms_all`. |
| `scripts/projects/open_model_data/v4_pilot_canary_evaluation.py` | Stay | Reads `forms_all`. |
| `scripts/projects/open_model_data/v4_production_shards_assembly.py` | Stay | Reads `forms_all`, `forms`. |
| `scripts/projects/open_model_data/v4_provenance_restoration.py` | Stay | Verifies lookup evidence used to restore dataset provenance. |
| `scripts/projects/open_model_data/v4_reproduce_deliverables.py` | Stay | Uses `resolve_record_text`, `verify_delivery`. |
| `scripts/projects/open_model_data/v4_source_custody_access.py` | Stay | Uses `check_chunk_file_lineage`, `resolve_source_access`, `read_source_stream`. |
| `scripts/projects/open_model_data/v4_verify_trajectory_claims.py` | Stay | Reads `forms_all`, `ulif_dictua_entries`, `sum11`, `ulif_entries`. |
| `scripts/projects/open_model_data/v5_build_dialect_historical_protection_suite.py` | Stay | Reads `literary_texts`. |
| `scripts/projects/open_model_data/v5_mine_dialect_corpus.py` | Stay | Reads `forms_all`. Mining is closed and refuses (#8964). |
| `scripts/projects/open_model_data/v5_mine_kyivan_rus_epigraphy.py` | Stay | Reads `forms_all`, `historical_source_records`, `literary_texts`. |
| `scripts/projects/open_model_data/v5_mine_middle_ukrainian.py` | Stay | Reads `literary_texts`. |
| `scripts/projects/open_model_data/v5_pretraining_contradiction_audit.py` | Stay | Reads `forms_all`, `sum20_articles`. |
| `scripts/projects/open_model_data/v6_mine_grammar_valency.py` | Stay | Reads `forms_all`, `forms`. |
| `scripts/rag/activate_vesum_db.py` | Stay | Reads `forms`, `vesum_build_metadata`, `forms_all`, `form_markers`. Also calls `inspect_word`, `verify_word`. |
| `scripts/rag/benchmark_embeddings.py` | Stay | Uses `load_period_chunks`. |
| `scripts/rag/benchmark_results.json` | Reference | Configuration or reference data mentions the store. |
| `scripts/rag/convert_phase2.py` | Stay | Extracts SUM-11 register evidence and converts corpus frequency data. |
| `scripts/rag/migrate_add_literary_source_url.py` | Stay | Reads `literary_texts`. |
| `scripts/rag/query.py` | Stay | Reads `textbooks`. |
| `scripts/rag/scrape_wikisource.py` | Stay | Reads `Wikisource`, `literary_texts`. |
| `scripts/rag/source_query.py` | Stay | Reads `pravopys`. Also calls `lookup_offline`, `query_sum20`. |
| `scripts/rag/vesum_reingest.py` | Stay | Reads `form_markers`, `forms_all`. |
| `scripts/review/receipts/ledger.py` | Stay | Reads source version and tool-use metadata to bind review evidence. |
| `scripts/verification/bench_check_text.py` | Stay | Reads `textbooks`. Also calls `verify_stresses`, `verify_words`. |
| `scripts/verification/check_text.py` | Stay | Verifies text tokens with VESUM and stress evidence. Reads the VESUM build metadata. |
| `scripts/verification/eval_hooks.py` | Stay | Uses `verify_stress`, `verify_words`. |
| `scripts/verification/stress.py` | Stay | Uses `verify_word`. |
| `scripts/verification/stress_comparison.py` | Stay | Compares corpus forms against ULIF stress rows and build metadata. |
| `scripts/verification/teaching_stress.py` | Stay | Reads `slovnyk_me_entries`. |
| `scripts/verification/ulif_stress.py` | Stay | Uses `lookup_ulif_label`. |
| `scripts/verification/vesum.py` | Stay | Reads `forms`, `forms_all`, `form_markers`, `vesum_build_metadata`. |
| `scripts/wiki/backfill_source_attribution.py` | Stay | Resolves stored source references to corpus chunk attribution. |
| `scripts/wiki/build_sources_db.py` | Stay | Reads `literary_texts`, `textbooks`. |
| `scripts/wiki/cold_encode.py` | Stay | Reads corpus units through the dense encoder to build retrieval embeddings. |
| `scripts/wiki/compiler.py` | Stay | Reads `textbooks`, `literary_texts`, `external_articles`. |
| `scripts/wiki/dense_rerank.py` | Stay | Reads `textbook_sections`, `textbooks`, `external_articles`, `literary_texts`. |
| `scripts/wiki/diagnostics/corpus_gaps/audit.py` | Stay | Searches source evidence for the forms and concepts in uncovered Atlas articles. |
| `scripts/wiki/diagnostics/retrieval_bakeoff_9233.py` | Stay | Reads `chunks`, `forms_all`, `chunks_fts`, `textbooks`. |
| `scripts/wiki/diagnostics/retrieval_playback.py` | Stay | Reads `textbooks`. Also calls `search_sources`, `search_textbooks`. |
| `scripts/wiki/diagnostics/retrieval_probe_9233.py` | Stay | Reads `textbooks`, `forms_all`, `form_markers`, `textbooks_fts`. |
| `scripts/wiki/enrichment.py` | Stay | Uses `lookup_by_url`, `search_sources`. |
| `scripts/wiki/extract_sections.py` | Stay | Reads `textbook_sections`, `textbooks`. |
| `scripts/wiki/fetch_external_sources.py` | Stay | Reads `external_resources`, `resources`. |
| `scripts/wiki/fetch_wikipedia.py` | Stay | Imports Wikipedia text and checks the Sources write target. |
| `scripts/wiki/migrate_external_chunks.py` | Stay | Reads `external_articles`. |
| `scripts/wiki/pravopys_official.py` | Stay | Looks up official spelling paragraphs, section spans, and topic matches. Uses VESUM for form evidence. |
| `scripts/wiki/restore_literary_metadata.py` | Stay | Reads `literary_texts`. |
| `scripts/wiki/review.py` | Stay | Reviews compiled evidence passages supplied by Sources retrieval. |
| `scripts/wiki/rollback_sections.py` | Stay | Reads `textbooks__before_parent_rollback`. |
| `scripts/wiki/run_chunk_policy_bakeoff.py` | Stay | Uses `load_period_chunks`. |
| `scripts/wiki/slovnyk_me.py` | Stay | Resolves the dictionary slug and headword, then reads or fetches the corresponding dictionary entry. |
| `scripts/wiki/source_attribution.py` | Stay | Reads `literary_texts`, `external_articles`, `textbook_sections`, `textbooks`. |
| `scripts/wiki/sources_db.py` | Migrate | Queries ULIF, contemporary definitions, secondary witnesses, and ranked corpus discovery. Supplies separate SUM-11 context. |
| `scripts/wiki/ukrainian_wiki_corpus.py` | Stay | Uses `search_style_guide`. |
| `site/src/components/ErrorCorrectionPractice.tsx` | Reference | Displays source provenance attached to exported correction items. |
| `site/tests/unit/word-atlas-article-model.test.ts` | Reference | Checks source evidence in the static Atlas article model fixture. |
