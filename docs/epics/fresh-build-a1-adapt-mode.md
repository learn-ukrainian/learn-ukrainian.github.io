# A1 adapt mode

Design for #13779 at base `38ba37249b81f0e7a9cdfd1e2709bc3105db4575`. Engine paths below are relative to `scripts/build/fresh/`.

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

- Read `evidence/a1/_state/<module>/lesson-<n>.adapt.json` relative to `curriculum/l2-uk-en/`. Validate it against `a1-adapt-selection-v1.schema.json`. It identifies the cut position, module and lesson, lists prior letters and grammar, and gives each selected block an ID, a source file and inclusive line range or activity ID and one-based item, and a destination step or activity ID. It lists fix IDs and their instructions. Source files carry whole-file SHA-256 pins. Reject duplicate IDs, wrong lesson or destination, invalid locators, and drift. Hash the validated selection bytes, which bind the verified source bytes.
- Give the writer a delimited section with the hash, block IDs, selected text, destinations, and fixes. Preserve the existing prompt checks over the augmented prompt (`prompt.py:674–764`). Keep legacy path locators in provenance. The source text is material to adapt and check against the plan, pack, and learner state.
- Give the draft an adapt-only input hash and a lineage entry for each content block and activity item. The writer identifies its output with an existing draft pointer and records `kept`, `adapted`, `replaced`, or `new`. Source-backed entries name a selected ID whose destination matches that output. Validate coverage and reject unknown IDs before assembly. The engine resolves IDs to file and line locators in the provenance the manifest already pins (`assemble.py:1832–1905`, `manifest.py:639–675`). The reviewer opens that provenance alongside the page and sees the input hash and source locators. The review freshness check revalidates the selection and source bytes. Include the same hash in adapt draft and regeneration identity. Keep the existing field sets and digests for other builds (`runner.py:1645–1652,1696–1711`, `regeneration.py:50–76`).
- Leave `checked_path` as the general boundary (`path_guard.py:38–54`). The adapt reader accepts only file paths listed in the validated selection under `curriculum/l2-uk-en/a1-v1/`. It verifies each path component before reading. Absolute paths, traversal, symlinks, wiki and old plan paths are refused. The reader admits source lesson text and activity items, with no arbitrary file input.

## Printed text and publishing

Check 9 checks learner-visible print after stress and gloss expansion, including the final frontmatter, body, activities and feedback, vocabulary, and resource labels. Start with the prior taught letters and use the plan's ordered lesson teaching steps to admit newly taught letters at their first teaching location. Check the complete final page against the cumulative letters as well. Use the existing tokenizer and spelling normalization for case, stress, and composed characters, and decode renderer entities before checking. Report `adapt_untaught_print_letter` with the printed token, letter, and location. Run this before writing the rendered page (`assemble.py:3003–3031,3124–3202,3225–3227`). The letter-choice validation stays in `listening.py:85–143`.

A by-ear greeting uses a cited audio model with a decodable or English playback label and oral practice prompts. The pack may carry the spoken text in its model metadata. The page carries the player and credit with the script omitted from captions, options, feedback, and vocabulary. The existing ear-taught coverage already checks the pack model (`listening.py:146–200,226–248`). Missing usable audio stops the activity.

Use the existing generated `/a1/<old-slug>/<n>/` layout and its lesson metadata (`module.py:366–368`, `assemble.py:2965–2986`). The phase replaces the applicable A1 plan inputs before generating those routes. The existing `/a1-v1/` collection keeps its own routes (`site/src/content.config.ts:8`). The proof writes into scratch. A phase preview exercises routing and lesson labels before any public release.

## Proposed tests for approval

| Test | Defect it catches |
| --- | --- |
| `test_adapt_selection_refuses_unmapped_or_changed_source` | Missing selection, wrong lesson or destination, unlisted source, source byte drift, or a forbidden source path reaches extraction. |
| `test_adapt_build_writes_pinned_lineage_and_refuses_stale_inputs` | The normal build path accepts unbound lineage, keeps stale output current, or fails to carry verified locators into the manifest's provenance. |
| `test_adapt_print_gate_checks_final_page_and_allows_audio_only_model` | Untaught print in page metadata, activities, feedback, gloss expansion, or vocabulary slips through, or oral-only pack text is mistaken for learner print. |
| `test_adapt_hash_preserves_non_adapt_writer_identity` | Introducing adapt inputs changes the historical input hash, prompt bytes, or task ID for an ordinary build. |

## Proof

For the L1.2 writer call, success means a learner hears the three planned letter models, meets each printed letter before using it, and can decode the lesson's first word. The build must pass the existing gates, retain their existing `not_checked` states, and recover the selected old lines and fixes through its manifest. Stop at an unavailable verified audio model, an invalid lock or upstream artifact, an unresolved language finding, or a failed semantic outcome. Record the writer seat, input digests, gate report, page path, and lineage excerpt for the exact build. The independent engineer reviews the code and proof. The phase owner reviews the learner content before publishing.
