# A1 adapt mode

Design for #13779 at base `38ba37249b81f0e7a9cdfd1e2709bc3105db4575`. Engine paths below are relative to `scripts/build/fresh/`.

The A1-PHASED-1207 decision changes R-11, the DEC-397F-A1CLEAN paragraph, the per-module Contract 1 review cycle and the active A1 plan route. The rules revision for #13778 lands before this engine change.

## One build path

`build a1 <module> --lesson <n> --adapt --writer-seat <agent:model>` runs the existing module driver for one lesson. The driver adds the validated selection to its writer prompt and uses the existing draft, assembly, and review paths. There is one initial writer call. An evidence gap, failure, or required confirmation follows the existing gate and routing rules. A recap still receives its built upstream lessons.

| Input | How the phase supplies it |
| --- | --- |
| Plan entry | Author a normal lesson-plan entry for each cut-map lesson, with the old module slug, phase position, lesson number, job, inventory, steps, and activity IDs. The phase review covers the map and its bindings to these entries. The entry is still the engine's build input (`cli.py:543–605`, `runner.py:1696–1727`). |
| Locked evidence pack | Keep the current pack and lesson-lock formats. The phase author cites verified audio, examples, and other records that the cut lesson needs and runs the normal validation and lock tooling (`cli.py:581–673`, `module.py:293–309`). Keep evidence claims separate from selected legacy material. Contract 2 starts from the lesson attempt manifest. |
| Word store | Reuse the locked A1 store. Resolve any missing teaching records and stress through the existing Sources-backed process. The writer receives the records cited by the plan entry (`cli.py:608–636`). |
| Learner state | The existing computation reads the ordered active cut-phase plan entries and word store. Compare the selection's prior letters and grammar with this state. Check 9 needs every earlier position's plan and check 12 needs earlier built lessons within the module (`module.py:181–210`, `assemble.py:2927–2949`, `manifest.py:585–616`). |
| Style card | Reuse the A1 card and its published digest (`module.py:192–197`, `manifest.py:599–608`). |

These are input projections from the phase's reviewed cut map. The cut phase has no per-module Contract 1 review or promotion cycle. Lesson, teacher, fresh-learner, and phase preview reviews retain their assigned evidence and verdicts. The proof uses a scratch repository layout so the cut positions and locks can coexist with the current active A1 plans during this change. L1.2 needs an actual L1.1 page, observed state, resolution receipt, and provenance for its upstream digest (`scripts/review/digest/generator.py:370–427`). The proof prepares those with the engine and keeps both lessons out of this PR.

## Selection and lineage

- Read `evidence/a1/_state/<module>/lesson-<n>.adapt.json` relative to `curriculum/l2-uk-en/`. The phase review pins its bytes in the adjoining `.json.lock` with the existing evidence lock format. Validate the JSON against `a1-adapt-selection-v1.schema.json`. It identifies the cut position, module and lesson, lists prior letters and grammar, and gives each selected block an ID, source file and inclusive line range or activity ID and one-based item, and a destination step or activity ID. It lists fix IDs and their instructions. Source files carry whole-file SHA-256 pins. Reject duplicate IDs, wrong lesson or destination, invalid locators, and drift. The selection hash binds the verified source bytes.
- Append a labelled section in Python after the existing prompt render. Include the hash, block IDs, selected text, destinations, and fixes. Run the existing check 0 over the augmented prompt, including regeneration feedback. Strip source stress marks from the prompt copy and hash the original bytes. Keep legacy path locators in provenance. The plan, pack, and learner state govern how the material is adapted.
- Give the draft an adapt-only input hash and a lineage entry for each content block and activity item. The writer identifies its output with an existing draft pointer and records `kept`, `adapted`, `replaced`, or `new`. Source-backed entries name selected IDs whose destinations match the outputs. The entry also identifies the fixes it applies. Check 1 requires the adapt hash, complete output and source coverage, and a claim for each listed fix. The engine resolves IDs to file and line locators in the manifest's pinned provenance. The reviewer can judge each claimed fix against those locators. The review freshness check revalidates the selection and source bytes. The original regeneration key list and prompt template still produce the same bytes for ordinary builds.
- Leave `checked_path` as the general boundary (`path_guard.py:38–54`). The adapt reader accepts only file paths listed in the validated selection under `curriculum/l2-uk-en/a1-v1/`. It verifies each path component before reading. Absolute paths, traversal, symlinks, wiki and old plan paths are refused. The reader admits source lesson text and activity items, with no arbitrary file input.

## Printed text and publishing

Check 9 checks learner-visible print after stress and gloss expansion. Title, job and sidebar label use prior letters. Body units and inline activities use letters taught at their step. Workbook activities, vocabulary and resource labels use the lesson's cumulative letters. The full page also goes through the existing Markdown and component-prop reader so feedback, captions, and credits receive the same check. Use the existing tokenizer and spelling normalization for case, stress and composed characters. Report `adapt_untaught_print_letter` with the printed token, letter, and location before writing the page. The source determines whether the error is in the plan, pack, word store or writer output.

When a generated Resources bibliography label needs untaught letters, adapt mode displays the author and title in Latin script using the repository's KMU 2010 transliteration. The same label goes into the expanded document and the page. The citation registry and evidence record retain the original bibliography, and a public link still points to the same source.

A by-ear greeting uses a cited audio model with a decodable or English playback label and oral practice prompts. The pack may carry the spoken text in its model metadata. The page carries the player and credit with the script omitted from captions, options, and feedback. Standalone audio gets the existing ear-taught credit for its recorded targets. The engine omits an ear-taught vocabulary entry before expanding the vocabulary tab when its spelling needs untaught letters. The inventory and its evidence still reach the existing checks. Missing usable audio stops the activity.

The Vocabulary tab gives each omitted word or expression its standalone recording, using the clip's label and source credit. Resources lists those cited recordings under Audio. The Activities tab shows the planned workbook exercises when present. Step practice stays beside the lesson material it exercises.

A same-origin recording has `checked: null` in the pack. Online pack creation and strict pack verification check its attribution and read the regular file under `site/public`. Local audio verification requires the `file` command for content-based MIME detection. Remote resources keep their HTTP URL check.

The four bilingual tab names and the fixed navigation copy follow the A1 interface language setting (#13764). Decodability applies to lesson content in all four tabs. In a workbook link back to a named section, the section title still counts as lesson content.

Use the existing generated `/a1/<old-slug>/<n>/` layout and its lesson metadata (`module.py:366–368`, `assemble.py:2965–2986`). The phase replaces the applicable A1 plan inputs before generating those routes. The existing `/a1-v1/` collection keeps its own routes (`site/src/content.config.ts:8`). The existing `sidebar.order` field carries the lesson number on numeric lesson routes (`scripts/generate_mdx/core.py:587–599`). #13780 owns the shell's lesson label. The proof writes into scratch.

## Independent design critique

The critique of `6a8b13bb75ea8abbe097cd4ef8dc0fb2667b3ba4` came from a separate Claude Opus 5.5 seat. It asked for the rules dependency, stable ordinary identities, a mandatory adapt hash, a learner-print boundary, and audio-only vocabulary treatment. The design above incorporates those points and the requested source stress and fix tracking.

- Use the literal worktree bytes for old-source admission. Reading the Git object alone would hide drift or a missing selected file in the build tree. The reader opens only the two approved source filenames in a module directory and refuses links at each component and non-regular files. It excludes the audit and discovery directories.
- Keep the selection pin inside the existing provenance input. A new manifest input would also require editing the closed location table in `scripts/review/prompts/eligibility.py:132–158`. The usual Contract 2 reader already renders the provenance, and freshness follows its selection pin through the adapt reader.
- Keep prior-state assertions in the selection and compare them against the engine's learner state. Keep destination IDs so the engine can reject selected material mapped outside that lesson before payment. The phase uses one pack and module lock for all its cut lessons. Its author writes the curated selections.
- Use the tokenizer for the offending printed word in the check 9 diagnostic. The listening predicate has a boolean result and remains in use for letter-choice checks.
- Route module verdict promotion to the A1.1 phase. `scripts/review/fixloop.py:1002–1004` still requires a promoted plan for its module verdict. The single-lesson build and Contract 2 use the evidence described here.

## Proposed tests for approval

| Test | Defect it catches |
| --- | --- |
| `test_adapt_selection_refuses_unmapped_or_changed_source` | Missing selection, wrong lesson or destination, unlisted source, source byte drift, or a forbidden source path reaches extraction. |
| `test_adapt_build_writes_pinned_lineage_and_refuses_stale_inputs` | The normal build path accepts unbound lineage, keeps stale output current, or fails to carry verified locators into the manifest's provenance. |
| `test_adapt_print_gate_checks_final_page_and_allows_audio_only_model` | Untaught print in page metadata, activities, feedback, gloss expansion, or vocabulary slips through, or oral-only pack text is mistaken for learner print. |
| `test_adapt_hash_preserves_non_adapt_writer_identity` | Introducing adapt inputs changes the historical input hash, prompt bytes, or task ID for an ordinary build. |

## Proof

For the L1.2 writer call, success means a learner hears the three planned letter models, meets each printed letter before using it, and can decode the lesson's first word. The build must pass the existing gates, retain their existing `not_checked` states, and recover the selected old lines and fixes through its manifest. Stop at an unavailable verified audio model, an invalid lock or upstream artifact, an unresolved language finding, or a failed semantic outcome. Record the writer seat, input digests, gate report, page path, and lineage excerpt for the exact build. The independent engineer reviews the code and proof. The phase owner reviews the learner content before publishing.

## A1 trial switch (#13966)

Under the council decision on `#13905` (comment `7750386518`), `scripts/build/fresh/a1_trial.yaml` (loaded by `scripts/build/fresh/a1_trial.py`) scopes four temporary rule changes to the named A1 trial lessons (`sounds-letters-and-hello` lesson 1 and `my-family` lesson 1), expiring at the lesson 8 review (`expires_at: a1-lesson-8-review`) and refused for any level above A1:

1. **Print with support (Change 1):** trial pages may print Ukrainian that has a matching recording, checked stress, and English help beside it, skipping whole-page `adapt_untaught_print_letter` and Latin Resursy transliteration while keeping `learner_reads` / C21 and unaided-reading letter checks intact.
2. **Planned words (Change 2):** only `use_alone` (`core`) words must appear, be practised, and count as known in later lessons; non-use-alone words require a gloss where they appear and never fail when omitted; every word tested by a scored task must be taught or modelled before that task.
3. **Writer step freedom (Change 3):** the approved plan fixes `job`, closing `task`, `inventory`, and allowed help, while the trial writer supplies the step/activity list (`lesson-<n>.steps.yaml`) that Check 3 compares against. Change 3 cannot be enabled without Change 4.
4. **Reviewer structure judgement (Change 4):** the lesson review and re-review prompts permit rejecting step order, load, or choice of material when the finding names the place and what the learner cannot do because of it (preference alone does not block; the approved outcome stays fixed).

All five program stops apply to every trial lesson (printed dialogue line without its own recording, answer visible or playable before the first try on any tab including writer-added activities, half or more of activities unscored, unknown word / pending stress / missing gloss / broken source link, and missing use-alone word or untaught letters in unaided reading). The settings file hash is pinned inside the lesson slice (`inputs.slice`) and gate report. Lessons outside the settings file keep all existing rules unchanged.

| Closing plan fields | What the learner sees |
|---|---|
| `task.context_en`, `task.instruction_en`, `task.success_criteria_en` | Context, directions and criteria as written. The validator refuses Cyrillic, record IDs and word tiers in these fields. |
| `task.response_mode`, `task.learner_reads` | A response-mode label and the selected source text without stress marks, with its source credit. |
| `task.id`, `task.action`, step `uses` and `evidence`, lesson `rationale` | The metadata and rationale stay in the plan. Cited records may supply resource links or source credit. Put examiner scripts, answer keys and scoring notes in `rationale`. |
