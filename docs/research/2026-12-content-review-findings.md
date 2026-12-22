# Which content mistakes repeat in reviews, and which checks earn their place

Study for #14258 (AC-01 and AC-02). Window: 2026-11-22 to 2026-12-22. Nothing is deleted here.

## Result

1. **Most repeated mistakes are about meaning, and no program finds them.** The four largest classes (evidence, facts, quiz questions, labs) hold 703 of 878 findings, 80%.
2. **Few findings can be found by reading the text with a program, but they block.** Here it is 11 of 188 findings, in 8 pull requests: letters and spaces that look right but are wrong, words cut by extraction, a missing full stop after a quotation, internal identifiers. In four of the eight (#14076, #14093, #14105, #14178) such a finding blocked approval; in #14178 it was the only one.
3. **The checks for them partly exist, but nobody runs them on the text under review.** `lint_seminar_quality.py` calls itself a filter that runs before review. No CI job or hook starts it; only the biography readiness scripts and one skill configuration use it, for plans and wiki articles. With `--paths` it also reads a biography entry, but it skips the `sources` block, where the quoted excerpts are.
4. **In KubeDojo the largest class is not about lessons at all.** 161 of its 282 evidence findings are in written review and repair records. The strongest saving there is to generate those records or stop committing them, not another check.
5. Of 123 check scripts, 4 should run before review, 107 stay as they are and 12 are candidates for deletion.

## How the findings were counted

Source: the public verdict comments on pull requests in both projects, read through the GitHub API. Counted are findings on lesson, plan, biography, history and Ukrainian text, and on the records that support them.

| | Ukrainian reviews | Lesson reviews |
| --- | --- | --- |
| This repository | 363 (208 approved, 150 changes requested, 5 blocked) | 98 (51, 46, 1) |
| KubeDojo | 43 (25, 18, 0) | 1,247 (855, 391, 1) |

These gave 878 findings in 305 pull requests: 188 here, 690 in KubeDojo.

Limits:

- Findings here were labelled one by one by a single reader. KubeDojo's structured findings were sorted by path and title rules; in a hand check of 100 random rows about 8 were arguable.
- Reviewers kept some findings private: 334 here and 737 in KubeDojo, over all review types. Only their number is public, so they are not in the classes.
- A finding repeated in a second round counts twice.

## The ten most frequent classes

| # | Class | All | Here | KubeDojo | Can a program find it? |
| --- | --- | --- | --- | --- | --- |
| 1 | Evidence: a source record, census or citation entry does not support or match the page | 284 | 2 | 282 | Partly. It can confirm that a cited file, line or digest exists. Whether the source supports the claim needs a reader. Generating the records removes the bookkeeping part. |
| 2 | Fact: a claim is wrong, too broad or goes beyond its source | 183 | 43 | 140 | No. It needs the source and an understanding of the claim. |
| 3 | Quiz: an unclear question, an answer that gives itself away, two right answers | 130 | 13 | 117 | No. Whether another option is also right, or an answer gives itself away, is a question of meaning. |
| 4 | Lab: setup, cleanup, a command or its expected output is wrong | 106 | 0 | 106 | Not by reading. Running the lab finds it, so the check is a lab run. |
| 5 | Twin page: a translation, changelog or linked page was left behind | 27 | 0 | 27 | Yes, as a warning: the English page changed and its Ukrainian page did not. |
| 6 | Sense: a dictionary sense, label or example does not match the word | 26 | 26 | 0 | No. ULIF lists the senses; choosing one needs the sentence. |
| 7 | Locator: wrong page, link, note, author or paragraph | 23 | 21 | 2 | Partly, by the author: `verify_source_attribution` in the Sources tools. CI has no copy of the sources. |
| 8 | Debris: Latin letters in Ukrainian words, split letters, non-breaking spaces, cut words, truncated text | 17 | 17 | 0 | **Yes for 4 of 17**, those visible in the text. The other 13 are truncated definitions and wrong fields that a program produced for word cards; their check is a test of that program. |
| 9 | Form: calque, case, spelling, euphony | 17 | 11 | 6 | Partly, as warnings: `check_text` compares with VESUM and the calque lists. It needs the dictionaries, so the author runs it. |
| 10 | Quote: the text differs from its source | 10 | 10 | 0 | Partly, by the author: `verify_quote`. CI has no copy of the sources. |

Below the ten: exam or tool version 9, stress 8, style 8, other 7, punctuation 6, gloss 6, coverage 6 (all in one pull request), internal text on the page 5. Seven of these can also be found in the text: three punctuation errors, three internal identifiers or tool names, and one word printed with two stress marks. They belong in the same command.

## What the checks would have found

A trial on the first reviewed version of ten texts (eight biographies and two history drafts):

- **Certain errors in 5 of 10:** Latin letters inside Ukrainian words in three biographies, split letters in one draft, non-breaking or invisible characters in both drafts and three biographies.
- **Suspicions that need a look:** words cut by a hyphen (`під- писанням`), two stress marks in one word, no full stop after `!»`, `?»` or `…»` at the end of a statement (Правопис 2019, § 164, п. 1, прим. 2).
- **False alarms already seen:** the title `НейроNEWS` and foreign names in `ё` or `ѣ` are correct although they mix scripts; compound prefixes such as `Києво- Могилянської` look like cut words.

Source excerpts quoted in a biography contain most of the mixed letters. The check therefore reports certain errors only in changed lines, and an exception must be possible for a correct title. The exact counts of caught findings and false alarms (AC-05) will be measured with the finished command.

A run over 403 current pages also showed which rules must not block: Latin joined by a hyphen (`B1-помилки`) appears 622 times on accepted pages.

## What runs before review

One command for the text a pull request changes, built from what exists:

| Check | Level | Built from |
| --- | --- | --- |
| Latin letters inside a Ukrainian word | error | `lint_seminar_quality.py` |
| Split letters, invisible characters | error | new rule beside it |
| Internal identifiers and build text | error | `check_no_internal_ids.py` |
| Non-breaking spaces, two stress marks, cut words, no full stop after a closed quotation | warning | new rules beside it |
| Known Russianisms and calques | warning | `lint_seminar_quality.py` |

A suspicion never blocks. Only changed lines are read, so accepted pages stay as they are. `check_text` stays the author's step in the Sources tools, because CI has no dictionaries.

**KubeDojo** already has the place for this: `check_uk_changed.py` runs in CI on changed Ukrainian pages, and `verify_module.py` on modules. Its command should call both and add one warning, class 5. That is a separate change in that repository.

## Existing check scripts

The task card counts 81 scripts by file name. The table has 123, because it also covers names that carry the word in the middle or at the end (`..._gate`, `..._audit`). Sixteen more files in the root of `scripts/` start a script in the table under a shorter path and share its decision.

"Last found something" comes from three sources:

- the 400 failed runs of the main CI workflow from 2026-11-18 to 2026-12-22, and the recorded failures of the plan, workflow, deploy and pull-request-text workflows;
- a run of the script on the current tree on 2026-12-22, where it could run without a database or the network;
- otherwise "no record". This means that no trace was found. It does not prove that the script never found anything.

"Run by" counts workflows, hooks, `package.json`, `Makefile`, skills, rules, and scripts whose code (not a comment) imports or names the file. It also counts "a documented command": a current guide, runbook, README or prompt shows how to start the script by hand. Dated studies, session notes and archives do not count. "Only tests" means that nothing but test files uses it, "nobody" that not even a test does.

### Candidates for deletion

No program starts these scripts, and no current document tells a person to. Each needs its own decision by the owner. **Most of the test files also cover live code**, so the last column says what happens to them.

| Script | Reason | Its tests |
| --- | --- | --- |
| `audit/check_atlas_intake_freeze.py` | compares an intake run before and after; no run calls it | keep `test_atlas_intake_foundation.py`; remove only the cases for this script |
| `audit/check_content_spelling.py` | `check_text` does the same VESUM lookup with better sentence-start and label rules | `test_content_spelling_gate.py` goes with it |
| `audit/check_promote_quality_changed.py` | wrapper nobody calls; `promote_quality_gate.py` itself is used | `test_check_promote_quality_changed.py` goes with it |
| `audit/naturalness_check.py` | asks two models for an opinion; the review of record replaced it | keep `test_coverage_bridge_audit.py`, `test_stale_model_defaults.py`; remove only the cases for this script |
| `build/phases/plan_validator.py` | served the retired v6 pre-build gate | keep the four `check_plan.py` cases in `test_plan_validator.py`; remove the other two |
| `build/preflight_check.py` | expects the old module layout; no caller, no test | none |
| `lexicon/verify_synonym_pairs.py` | one extraction; no caller | keep `test_synonym_verdicts_pipeline.py`; remove only the cases for this script |
| `projects/open_model_data/v4_a3_d1_transition_validator.py` | 10-line redirect to the runtime package | keep; point the imports at `learn_ukrainian_v4_runtime` |
| `projects/open_model_data/v4_a3_reference_check.py` | 10-line redirect to the runtime package | keep; point the imports at `learn_ukrainian_v4_runtime` |
| `projects/open_model_data/v4_a3_split_duplicate_check.py` | 10-line redirect to the runtime package | keep; point the imports at `learn_ukrainian_v4_runtime` |
| `tools/check_gate.py` | stages `skeleton`, `content`, `activities` no longer exist | keep `test_track_deterministic_audit.py`; remove only the cases for this script |
| `validate/validate_activities_schema.py` | looks for `<level>/activities/*.yaml`; no such file is tracked, so it reports success on 0 files | none |

Four of them are still described in a document, without a command: `check_content_spelling.py` and `verify_synonym_pairs.py` (`docs/atlas/word-cards/lexdata-consumer-inventory.md`), `naturalness_check.py` (`docs/runbooks/fleet-comms-open-gaps.md`) and `plan_validator.py` (`docs/best-practices/plan-version-drift.md`). Those lines go with the script, and so do its entries in the baseline and fingerprint files.

**Not candidates, although no program starts them:**

- `verify_stem_coverage.py` is step 7 of the STEM ingestion runbook.
- `audit_sum11_relations.py`, `paronym_residual_audit.py` and `relation_residual_audit.py` reproduce published tables, and `lint_anti_menu.py` has two examples in `docs/SCRIPTS.md`.
- `check_citation_resolution.py` is a hard gate in the biography wiki rubric. It reports all 191 files, because it looks for a source list the wiki files no longer carry. The gate needs a repair or a new rule.
- `validate_activities_v2.py` is a step of the A2 certification prompt. The prompt passes a file path, but the script expects a level and a lesson name, so the step fails. The prompt needs a repair.
- `v4_a10_pilot_review_gate.py`, `v4_a11_silver_release_gate.py` and `v4_a12_gold_overlay_gate.py` only redirect to the runtime package, but the package reads their hash into its receipts.

### All scripts

| Script | Run by | Last found something | Decision |
| --- | --- | --- | --- |
| `atlas/word_card_assertion_check.py` | 7 other scripts | no record | keep |
| `atlas/word_card_human_audit.py` | 1 other script | no record | keep |
| `audit/alignment_audit.py` | a skill or rule; 1 other script | no record | keep |
| `audit/atlas_intake_gate.py` | 2 other scripts | no record | keep |
| `audit/audit_atlas_poc_richness.py` | 4 other scripts | no record | keep |
| `audit/audit_atlas_thin_enriched.py` | 3 other scripts | no record | keep |
| `audit/audit_external_resources.py` | only tests | no record | keep |
| `audit/audit_level.py` | package.json | no record | keep |
| `audit/audit_module.py` | a skill or rule; 9 other scripts; a documented command | no record | keep |
| `audit/check_adrs.py` | 1 other script; a documented command | run 2026-12-22: one decision open for 161 days, index out of date | keep |
| `audit/check_atlas_intake_freeze.py` | only tests | no record | delete |
| `audit/check_atlas_manifest_enrichment.py` | CI: checks.sh; pre-commit; 1 other script | no failure in the window | keep |
| `audit/check_content_spelling.py` | only tests | no record | delete |
| `audit/check_decisions.py` | 2 other scripts; a documented command | run 2026-12-22: overdue decision reviews | keep |
| `audit/check_locked_module_not_published.py` | CI: checks.sh; pre-commit | no failure in the window | keep |
| `audit/check_mdx_forward_parity.py` | CI: checks.sh; pre-commit | no failure in the window | keep |
| `audit/check_mdx_generation_drift.py` | CI: checks.sh; 1 other script; a documented command | no failure in the window | keep |
| `audit/check_mdx_source_parity.py` | CI: checks.sh; pre-commit; 3 other scripts; a documented command | CI, 2026-12-10 (24 failed runs) | keep |
| `audit/check_module_continuity.py` | only tests | no record | keep |
| `audit/check_no_internal_ids.py` | CI: ci.yml; pre-commit; 3 other scripts | no failure in the window | run before review |
| `audit/check_no_private_source_review_exports.py` | pre-commit | no record | keep |
| `audit/check_plan.py` | a skill or rule; 1 other script; a documented command | no record | keep |
| `audit/check_postmortems.py` | CI: checks.sh; a documented command | no failure in the window | keep |
| `audit/check_promote_quality_changed.py` | only tests | no record | delete |
| `audit/check_research_registry.py` | 1 other script; a documented command | no record | keep |
| `audit/check_research_registry_pilot.py` | only tests | no record | keep |
| `audit/check_review_issues.py` | nobody | no record | keep |
| `audit/check_static_practice_assets.py` | CI: checks.sh; Makefile | no failure in the window | keep |
| `audit/check_teacher_cloze_content.py` | CI: checks.sh; 1 other script | no failure in the window | keep |
| `audit/check_teacher_deck.py` | 1 other script; a documented command | no record | keep |
| `audit/check_ua_eval_public_doc_language.py` | pre-commit | no record | keep |
| `audit/check_untrusted_workflow_interpolation.py` | CI: actionlint.yml; 1 other script | no failure in the window | keep |
| `audit/check_workflows.sh` | CI: actionlint.yml | CI, 2026-12-01 (its workflow, 15 failed runs) | keep |
| `audit/check_writer_prompt_size.py` | only tests | no record | keep |
| `audit/checks/meta_validator.py` | 1 other script | no record | keep |
| `audit/checks/morphological_validator.py` | 6 other scripts | no record | keep |
| `audit/checks/yaml_lint.py` | 1 other script | no record | keep |
| `audit/lint_agent_trailer.py` | pre-commit; 1 other script; a documented command | no record | keep |
| `audit/lint_anti_menu.py` | a documented command | no record | keep |
| `audit/lint_bio_dossier_xref.py` | pre-commit; 2 other scripts; a documented command | no record | keep |
| `audit/lint_dispatch_brief.py` | pre-commit | no record | keep |
| `audit/lint_opsec_leaks.py` | CI: ci.yml, pr-body-guard.yml, pr-publication-scan.yml; pre-commit; pre-push; 1 other script | no failure in the window | keep |
| `audit/lint_pr_closing_references.py` | CI: pr-body-guard.yml; a documented command | CI, 2026-11-05 (14 failed runs) | keep |
| `audit/lint_session_state.py` | pre-commit; a documented command | no record | keep |
| `audit/lint_word_atlas.py` | CI: checks.sh; a skill or rule; a documented command | no failure in the window | keep |
| `audit/module_quality_audit.py` | a skill or rule; 1 other script; a documented command | no record | keep |
| `audit/module_size_policy_audit.py` | a skill or rule; 3 other scripts; a documented command | no record | keep |
| `audit/naturalness_check.py` | only tests | no record | delete |
| `audit/nightly_audit.py` | only tests | no record | keep |
| `audit/paronym_residual_audit.py` | a documented command | no record | keep |
| `audit/plan_references_audit.py` | a documented command | no record | keep |
| `audit/practice_quality_gate.py` | 1 other script | no record | keep |
| `audit/qg_tier2_canary_check.py` | a skill or rule | no record | keep |
| `audit/relation_residual_audit.py` | a documented command | no record | keep |
| `audit/track_deterministic_audit.py` | a skill or rule; 2 other scripts; a documented command | no record | keep |
| `audit/ulp_fidelity_gate.py` | 2 other scripts | no record | keep |
| `audit/validate_atlas_conformance.py` | 4 other scripts | no record | keep |
| `audit/verbatim_overlap_gate.py` | only tests | no record | keep |
| `audit/wiki_completeness_gate.py` | 9 other scripts | no record | keep |
| `audit/wiki_coverage_gate.py` | 6 other scripts | no record | keep |
| `build/activity_validator.py` | 1 other script | no record | keep |
| `build/fresh/path_guard.py` | 19 other scripts | no record | keep |
| `build/mdx_render_gate.py` | 1 other script | no record | keep |
| `build/phases/plan_validator.py` | only tests | no record | delete |
| `build/preflight_check.py` | nobody | no record | delete |
| `build/promote_quality_gate.py` | 3 other scripts | no record | keep |
| `build/verify_shippable.py` | a skill or rule; 4 other scripts; a documented command | no record | keep |
| `ci/bio_preparation_gate.py` | CI: checks.sh | CI, 2026-11-16 (2 failed runs) | keep |
| `curriculum/learner_state/inventory_gate.py` | 4 other scripts | no record | keep |
| `dataset/audit_literary_poltava_candidate.py` | only tests | no record | keep |
| `deploy/check_site_size.py` | CI: deploy-pages.yml; a documented command | no failure in the window | keep |
| `deploy/verify_pages_deployment_marker.py` | CI: deploy-pages.yml | no failure in the window | keep |
| `ingest/verify_stem_coverage.py` | a documented command | no record | keep |
| `lexicon/audit_sum11_relations.py` | a documented command | no record | keep |
| `lexicon/check_manifest_freshness.py` | CI: checks.sh; a skill or rule; a documented command | no failure in the window | keep |
| `lexicon/check_manifest_vocabulary_coverage.py` | only tests | no record | keep |
| `lexicon/runner/sources_guard.py` | 3 other scripts | no record | keep |
| `lexicon/validate_paradigm_stress.py` | 3 other scripts; a documented command | no record | keep |
| `lexicon/verify_manifest.py` | Makefile; 4 other scripts; a documented command | through the manifest canary: CI, 2026-12-18 (23 failed runs) | keep |
| `lexicon/verify_synonym_pairs.py` | only tests | no record | delete |
| `media/check_youtube.py` | only tests | no record | keep |
| `projects/open_model_data/audit_assistant_quality.py` | nobody | no record | keep |
| `projects/open_model_data/audit_corpus_training_usability.py` | only tests | no record | keep |
| `projects/open_model_data/audit_dataset_acceptance.py` | 1 other script; a documented command | no record | keep |
| `projects/open_model_data/audit_model_ready_receipts.py` | a documented command | no record | keep |
| `projects/open_model_data/phase3_cycle007_evidence_validator.py` | 1 other script | no record | keep |
| `projects/open_model_data/phase3_disposition_audit.py` | 4 other scripts | no record | keep |
| `projects/open_model_data/phase3_live_ingest_gate.py` | 1 other script | no record | keep |
| `projects/open_model_data/phase3_vspu_post_ingest_audit.py` | 1 other script | no record | keep |
| `projects/open_model_data/v4_a10_pilot_review_gate.py` | the V4 runtime (reads the file's hash) | no record | keep |
| `projects/open_model_data/v4_a11_silver_release_gate.py` | the V4 runtime (reads the file's hash) | no record | keep |
| `projects/open_model_data/v4_a12_gold_overlay_gate.py` | the V4 runtime (reads the file's hash) | no record | keep |
| `projects/open_model_data/v4_a3_d1_transition_validator.py` | only tests | no record | delete |
| `projects/open_model_data/v4_a3_reference_check.py` | only tests | no record | delete |
| `projects/open_model_data/v4_a3_split_duplicate_check.py` | only tests | no record | delete |
| `projects/open_model_data/v5_pretraining_contradiction_audit.py` | only tests | no record | keep |
| `projects/open_model_data/validate_source_records.py` | 4 other scripts; a documented command | no record | keep |
| `projects/open_model_data/verify_phase3_source_universe_freeze.py` | 5 other scripts | no record | keep |
| `projects/ua_eval_harness/validate_v02_annotations.py` | only tests | no record | keep |
| `projects/ua_eval_harness/verify_release_freeze.py` | 2 other scripts; a documented command | no record | keep |
| `projects/ua_eval_harness/verify_release_freeze_v011.py` | 2 other scripts; a documented command | no record | keep |
| `review/integration_check.py` | only tests | no record | keep |
| `tools/check_gate.py` | only tests | no record | delete |
| `validate/check_citation_resolution.py` | a documented gate | run 2026-12-22: 191 of 191 files | keep |
| `validate/check_discovery_integrity.py` | 2 other scripts; a documented command | run 2026-12-22: 2 of 187 files | keep |
| `validate/check_wiki_subject.py` | 2 other scripts; a documented command | run 2026-12-22: 1 of 191 files | keep |
| `validate/check_wiki_verify_markers.py` | 2 other scripts | run 2026-12-22: 289 open markers in 191 files | keep |
| `validate/lint_seminar_quality.py` | a skill or rule; 2 other scripts; a documented command | run 2026-12-22: 13 certain, 974 suspected in 550 plans | run before review |
| `validate/validate_activities.py` | 1 other script; a documented command | no record | keep |
| `validate/validate_activities_schema.py` | nobody | run 2026-12-22: 0 files read | delete |
| `validate/validate_activities_v2.py` | a documented command | run 2026-12-22: 0 files read | keep |
| `validate/validate_direct.py` | 1 other script; a documented command | no record | keep |
| `validate/validate_mdx.py` | package.json; 3 other scripts | no record | keep |
| `validate/validate_plan_config.py` | CI: validate-yaml.yml; a skill or rule; 2 other scripts; a documented command | CI, 2026-06-26 (3 failed runs) | keep |
| `validate/validate_plan_ordering.py` | CI: validate-yaml.yml; a skill or rule | CI, 2026-12-19 (13 failed runs) | keep |
| `validate/validate_plans.py` | CI: validate-yaml.yml; package.json; a skill or rule; 2 other scripts; a documented command | no failure in the window | keep |
| `validate/validate_vocab_yaml.py` | 1 other script; a documented command | no record | keep |
| `validate/validate_yaml.py` | CI: validate-yaml.yml; package.json | no failure in the window | keep |
| `validate/verify_track.py` | a documented command | no record | keep |
| `verification/check_ru_morph.py` | 9 other scripts | no record | run before review |
| `verification/check_text.py` | 8 other scripts | no record | run before review |
| `verification/verify_antonenko_citations.py` | a documented command | no record | keep |
| `wiki/quality_gate.py` | 2 other scripts; a documented command | no record | keep |
