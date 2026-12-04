# Position 8 repair proposal

Approve the lesson 1–2 plan changes as a package with the r7 evidence request. Publishable lesson output depends on the shared word record, a rebuilt pack, and delivery of the two picture panels and three spoken models. The diff is based on plan v13.0 with SHA-256 `c0b9d8b4b1b21bb71a13f75dffb80c244b36b5baabd02b8a9adb988ca490aa92`. [Pilot card #8425](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/8425)

## Changes and reasons

| Change | Reason |
| --- | --- |
| Version and pack reference | Record v14.0 in the plan history and replace the pinned v13 pack digest when the approved r7 pack and lock exist. |
| L1 door record | Admit `двері` as incidental recognition only, so the exact printed label resolves without adding an active vocabulary or sorting target. |
| L1 s1 and a3 quote | Cite T-701 for the singular-gender rule and place T-705 before a3, so the quiz has one eligible quote host that prints one label. |
| L1 picture and sound sequence | Pair each object with its model before label print, then revisit the two worked panels before the workbook sort. |
| L1 a2 | Keep all six singular entries in the Gender sort and bind each one to its record for its key and feedback. |
| L2 a2 | Fix the noun in the prompt and choose one possessive for the cued owner, so every option is a stored single form and the item has one agreeing key. |
| L2 a3 | Match owner-and-noun cues to individual possessives, so each form side needs one binding while learners still complete and say singular labels. |
| L1 and L2 s2 | Keep s2 for rehearsal and the workbook lead-in. Give each workbook activity exactly one presentation link in consolidation. |
| L3–5 | The incidental door label never enters known vocabulary. L2 retains both owner families, all three singular genders and the same core nouns. Later lessons need no changes as a consequence of this repair. |

### Activity placement

Writer contract §1 and §2 and the plan schema's `steps[].practice`, `consolidation` and `placement` fields agree with `check_3_structure`. The engine compares each step's activity blocks with that step's ordered `practice` list, and separately compares the draft's `consolidation.activities` with the plan. It accepts the plan's lists even when an ID appears in both. A workbook activity linked by a step also acquires a lesson-page injection marker in the assembler. In both d2 and d8 the writer supplied consolidation and omitted the s2 activity blocks. The v13 duplication therefore triggered `step_practice_order` in both cases. [Writer contract](../../../../../../../../docs/epics/fresh-build-writer-contract.md) · [Plan schema](../../../../../../../../docs/epics/fresh-build-plan-schema.md) · [Structure gate](../../../../../../../../scripts/build/fresh/runner.py#L187) · [Activity renderer](../../../../../../../../scripts/build/fresh/assemble.py#L2561)

| Lesson | s1 inline order | s2 activity blocks | Consolidation and workbook order |
| --- | --- | --- | --- |
| 1 | a1, a3 | Empty | a2 |
| 2 | a1 | Empty | a2, a3 |

The lesson-level `practice.patterns` is the practice-deck reference list. Leave those IDs in place. The targeted replays use d2's existing L2 structure and d8's L1 structure with the proposed s1 quote and s2 citations. Both reproduce `step_practice_order` on v13 and pass check 3 with those structural inputs aligned to v14.

### L2 items

- **a2.** Present one owner cue and a blank followed by the fixed noun in a standalone label. Offer the three nominative singular forms from the owner record on that item, all with the same aligned W-010 or W-011 binding. Use the other two genders as distractors for that same owner. Gender is the skill tested. Each item must supply its complete slot requirements, including nominative case and singular number, and the independent language-seat receipt required for the exact prompt and key. Across the six noun contexts, use both owners with every gender and repeat at least one noun with both owners. Keep the existing L2 teaching matrix and say the completed label after feedback. This activity uses the form contract, so it has no comprehension or listening host dependency.
- **a3.** Use an English owner cue plus the printed Ukrainian noun on the question side. Bind the bare possessive on the form side. Assign the textbook to the first owner, paper to the second, and the book and bed to both owners in separate cues. This yields six distinct right-side forms. The learner needs the owner cue even when the noun repeats. Say the assembled label after matching. T-702 and S-701 ground the pattern. V-702 stays general listening.

## Source and delivery requests

**T-705 and provisional W-321.** Extract the one-word span from Litvinova grade 6, p. 134, category 5, Sources row 100698, section 47336, chunk `6-klas-ukrmova-litvinova-2023_s0139`. T-704 retains the five-category provenance. The source registry permits the attributed one-word excerpt, and the extractor returned the five-character span with SHA-256 `01ecd73c4aab3d7c3519e6a2d33d0b605a46f414af0a5bb31409a1aabcb826e2`. The plan declares the host in the a3 focus, which the C12 quote-byte check reads. s1 declares a video need and cites T-701 as grounding. Adding a step-wide quote need would send every T-record cited there through quote publication validation. T-701 is 1,126 characters against its 800-character registry limit. [Publication registry](../../../../../../../../docs/l2-uk-direct/textbook-selection.yaml#L3871) · [Fresh preflight](../../../../../../../../scripts/build/fresh/preflight.py#L274)

Allocate the noun in the shared A1 store from VESUM entry 88280, PULS row 4831 and the DictUA paradigm (`двері#1`, nominative row 910772). The nominative spelling is the recognition label. The source licenses and provenance remain with the word record, separate from the textbook excerpt attribution. W-321 was the next ID in a read-only allocation against this checkout. Use the actual ID from the word-store update, rebuild its lock, then build and lock r7 and update the plan digest. [Word registry allocation](../../../../../../../../scripts/curriculum/evidence/registry.py#L118) · [Source licensing](../../../../../../../../LICENSE-CONTENT.md)

The ARASAAC pictogram corpus provides the component images. Credit Sergio Palao and ARASAAC, Government of Aragón, and retain CC BY-NC-SA 4.0 for the adapted panels as separately attributed media. Compose a book, phone and window panel for s1/a1 and a study-room panel for s1/a3. Each label should remain separate lesson text. Render the T-705 quote beside the study-room door and reuse only the six singular labels for the sort. Pakhomova grade 5, Sources chunk `5-klas-angliiska-mova-pakhomova-2022_s0138`, gives the chair, notebook and classroom-board senses for these pictures. [ARASAAC terms](https://aulaabierta.arasaac.org/en/terms-of-use)

| Panel and object | Word record or quote | ARASAAC catalogue locator | Shtooka spoken model and provenance |
| --- | --- | --- | --- |
| First panel, book | W-204 | [2450](https://arasaac.org/pictograms/en/2450) | Existing first-panel instruction |
| First panel, phone | W-207 | [25269](https://arasaac.org/pictograms/en/25269) | Existing first-panel instruction |
| First panel, window | W-251 | [2611](https://arasaac.org/pictograms/en/2611) | Existing first-panel instruction |
| Study room, chair | W-231 | [3155](https://arasaac.org/pictograms/en/3155) | [Commons revision 528995131](https://commons.wikimedia.org/w/index.php?oldid=528995131), whole clip, Галя Раптова and Nicolas Vion, CC BY 3.0 US |
| Study room, notebook | W-255 | [7142](https://arasaac.org/pictograms/en/7142) | [Commons revision 1139148352](https://commons.wikimedia.org/w/index.php?oldid=1139148352), whole clip, Женя Музика and Nicolas Vion, CC BY 3.0 US |
| Study room, chalkboard | W-257 | [2526](https://arasaac.org/pictograms/en/2526) | [Commons revision 1113645585](https://commons.wikimedia.org/w/index.php?oldid=1113645585), whole clip, Галя Раптова and Nicolas Vion, CC BY 3.0 US |
| Study room, one door | T-705 and provisional W-321 | [3244](https://arasaac.org/pictograms/en/3244) | Print recognition only |

The stills are in `static.arasaac.org/pictograms/<id>/<id>_300.png`. All seven downloaded PNGs decoded. The three Commons originals probed as mono Vorbis with the corresponding Ukrainian title in the file metadata. Those checks cover source availability and identity. The lesson's playback order still needs a rendered proof. Follow R-18 and Q9 by packaging the recordings into supported audiovisual lesson media, with the picture visible and each recording leading its printed word. List the three W-IDs as word models only once someone verifies the finished video, exact timings and recording content. V-701 retains its recorded general-listening use. [Audio corpus catalogue](https://www.yojik.eu/oldshtooka/download.html#ukr-balm-galja) · [Fresh-build requirements](../../../../../../../../docs/epics/fresh-build-requirements.md)

The r7 request keeps the existing request schema. It adds T-705 in `texts` and tracks the picture and speech additions in `unsupported`. The current request has no picture or standalone audio field, and the fresh theory block list has no image or audio block. Its ordinary video block renders a link. The existing A1 image field belongs to image-to-letter items. The curriculum driver owns U-701–703 until the two panels and word models render in the intended learner sequence. An approved build would also need to confirm L2 s1's existing illustration instructions through the same delivery path. [Pack request schema](../../../../../../../../schemas/evidence-pack-request-v1.schema.json) · [A1 draft schema](../../../../../../../../schemas/lesson-draft-a1-v1.schema.json) · [Fresh assembler](../../../../../../../../scripts/build/fresh/assemble.py#L2506)

## Canary coverage

The eight canary reports contain 15 check-2 gap rows and two check-3 failures. The proposal addresses nine check-2 rows and both check-3 failures. Six check-2 rows depend on the three open media requests. [Frozen canary tree](https://github.com/learn-ukrainian/learn-ukrainian.github.io/tree/cdd2e49dd58a24ca50298358be17d50a5d1edb7b/curriculum/l2-uk-en/evidence/a1/_state/things-have-gender/canary/a1-16)

| Draft and check | Reported gap | Disposition |
| --- | --- | --- |
| d1 · 2/s2 | L2 a2 has 36 two-word choices | a2 uses six single forms in two owner-specific banks. |
| d1 · 2/s2 | L2 a3 complete answers need two bindings | a3 keeps the noun in the question and binds the one-word possessive answer. |
| d2 · 3/s2 | L2 `step_practice_order` | L2 s2 has zero activity blocks. a2/a3 link in consolidation. |
| d3 · 2/s2 | L2 a2 has zero single-record choices | a2 uses a fixed noun and a single-record possessive choice. |
| d4 · 2/s1 | Missing first and study-room pictures | U-701 and U-702 specify source images. Rendered panels are open. |
| d4 · 2/s1 | Missing word-level spoken models | U-703 supplies source recordings. Playable before-print delivery is open. |
| d4 · 2/s1 | Full T-704 prints beyond the intended label | T-705 supplies the one-word quote host in s1 before a3. |
| d4 · 2/s2 | Workbook lacks worked study-room pictures | U-702 requests reuse before the workbook. The render path is open. |
| d5 · 2/s2 | L2 two-word pool and double placement | a2 uses single forms. Both workbook IDs link only in consolidation. |
| d5 · 2/s2 | L2 quiz has no eligible dialogue, quote or listening host | a2 explicitly uses the form contract, with T-702 and S-701 grounding agreement. |
| d6 · 2/s1 | Door word missing from the allowlist | Allocate the VESUM-bound record and admit it as L1 incidental. |
| d6 · 2/s1 | No eligible quote with only the door word | T-705 supplies the exact word from page 134. |
| d7 · 2/s1 | Missing first picture and study-room door picture | U-701 and U-702 specify renderable panels and single door. Delivery is open. |
| d7 · 2/s1 | No spoken models for W-231, W-255 and W-257 | U-703 supplies the three source recordings. Delivery is open. |
| d7 · 2/s1 | Full T-704 prints past the selected word | T-705 binds the comprehension item to one printed label. |
| d7 · 2/s2 | Sort lacks both picture sets with six worked labels | U-701 and U-702 request both sets before the workbook sort. Delivery is open. |
| d8 · 3/s2 | L1 `step_practice_order` | L1 s2 has zero activity blocks. a2 links in consolidation. |

A check skipped after an earlier failure supplies no evidence about later behavior. L3's workbook duplicate and L4's similar placement and composite label patterns predate this repair and were outside the eight-draft denominator. The L1–2 edits do not force a change to those lessons.

## Verification

`git apply --check` passed against v13. The patched plan and r7 request passed their Draft 2020-12 JSON Schemas. The canonical plan and pack kept their original hashes. The L3–5 section was byte-identical after applying the diff in memory. The targeted controls used `check_3_structure`, `_host_eligible`, `classify_form_analyses` and `_structural_activity_error`. They reproduced both reported structure errors, passed the two repaired structure checks and verified a unique eligible form in six owner-by-gender slots and six valid match-up form bindings. The source span and local quote attribution check also passed. The driver owns the remaining word-store/pack rebuild and locking, media render and native listening check, independent item receipts and a new build after approval. No new writer draft, full gate run or independent reviewer verdict is part of this proposal.

## Ukrainian evidence

The form rows cover the replacement choices and the Ukrainian labels in the proposal's source and activity changes. PULS reports the level of the lemma. The existing book synonym at W-241 is PULS A2 and remains position-8 material under arc r6 §12(a)/(g). A Russian-shadow clear means the tool returned `matches_russian: false`. These lookups returned no suspicions. Stress rows cite the exact marked inputs and the DictUA form rows. Ukrainian strings already present in the r6 request are verbatim extraction anchors.

| Item | Facet | Checked form | Status | Tool | Receipt | Correction |
| --- | --- | --- | --- | --- | --- | --- |
| двері | Form | двері | attested | `verify_words` | VESUM lemma `двері`, POS `noun`, 3 matches. `noun:inanim:p:v_naz:ns`, `noun:inanim:p:v_zna:ns`, `noun:inanim:p:v_kly:ns` | none |
| двері | CEFR | двері | attested | `query_cefr_level` | PULS row 4831, 1 hit, A1. | none |
| двері | Russian shadow | двері | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| двері | Stress | две́рі | attested | `verify_stress` | `две́рі`. DictUA form rows 910771, 910772, 910775, 910779. | none |
| стілець | Form | стілець | attested | `verify_words` | VESUM lemma `стілець`, POS `noun`, 2 matches. `noun:inanim:m:v_naz`, `noun:inanim:m:v_zna` | none |
| стілець | CEFR | стілець | attested | `query_cefr_level` | PULS row 905, 1 hit, A1. | none |
| стілець | Russian shadow | стілець | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| стілець | Stress | стіле́ць | attested | `verify_stress` | `стіле́ць`. DictUA form rows 3977110, 3977111, 3977118. | none |
| зошит | Form | зошит | attested | `verify_words` | VESUM lemma `зошит`, POS `noun`, 2 matches. `noun:inanim:m:v_naz`, `noun:inanim:m:v_zna` | none |
| зошит | CEFR | зошит | attested | `query_cefr_level` | PULS row 4059, 1 hit, A1. | none |
| зошит | Russian shadow | зошит | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| зошит | Stress | зо́шит | attested | `verify_stress` | `зо́шит`. DictUA form rows 1470972, 1470973, 1470980. | none |
| дошка | Form | дошка | attested | `verify_words` | VESUM lemma `дошка`, POS `noun`, 1 match. `noun:inanim:f:v_naz` | none |
| дошка | CEFR | дошка | attested | `query_cefr_level` | PULS row 4596, 1 hit, A1. | none |
| дошка | Russian shadow | дошка | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| дошка | Stress | до́шка | attested | `verify_stress` | `до́шка`. DictUA form rows 1048298, 1048299. | none |
| мій | Form | мій | attested | `verify_words` | VESUM lemma `мій`, POS `adj`, 3 matches. `adj:m:v_naz:pron:pos`, `adj:m:v_zna:rinanim:pron:pos`, `adj:m:v_kly:pron:pos` | none |
| мій | CEFR | мій | attested | `query_cefr_level` | PULS row 3226, 1 hit, A1. | none |
| мій | Russian shadow | мій | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| моя | Form | моя | attested | `verify_words` | VESUM lemma `мій`, POS `adj`, 2 matches. `adj:f:v_naz:pron:pos`, `adj:f:v_kly:pron:pos` | none |
| моя | CEFR | мій | attested | `query_cefr_level` | PULS row 3226, 1 hit, A1. | none |
| моя | Russian shadow | моя | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| моє | Form | моє | attested | `verify_words` | VESUM lemma `мій`, POS `adj`, 3 matches. `adj:n:v_naz:pron:pos`, `adj:n:v_zna:pron:pos`, `adj:n:v_kly:pron:pos` | none |
| моє | CEFR | мій | attested | `query_cefr_level` | PULS row 3226, 1 hit, A1. | none |
| моє | Russian shadow | моє | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| твій | Form | твій | attested | `verify_words` | VESUM lemma `твій`, POS `adj`, 3 matches. `adj:m:v_naz:pron:pos`, `adj:m:v_zna:rinanim:pron:pos`, `adj:m:v_kly:pron:pos` | none |
| твій | CEFR | твій | attested | `query_cefr_level` | PULS row 738, 1 hit, A1. | none |
| твій | Russian shadow | твій | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| твоя | Form | твоя | attested | `verify_words` | VESUM lemma `твій`, POS `adj`, 2 matches. `adj:f:v_naz:pron:pos`, `adj:f:v_kly:pron:pos` | none |
| твоя | CEFR | твій | attested | `query_cefr_level` | PULS row 738, 1 hit, A1. | none |
| твоя | Russian shadow | твоя | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| твоє | Form | твоє | attested | `verify_words` | VESUM lemma `твій`, POS `adj`, 3 matches. `adj:n:v_naz:pron:pos`, `adj:n:v_zna:pron:pos`, `adj:n:v_kly:pron:pos` | none |
| твоє | CEFR | твій | attested | `query_cefr_level` | PULS row 738, 1 hit, A1. | none |
| твоє | Russian shadow | твоє | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| книжка | Form | книжка | attested | `verify_words` | VESUM lemma `книжка`, POS `noun`, 1 match. `noun:inanim:f:v_naz` | none |
| книжка | CEFR | книжка | attested | `query_cefr_level` | PULS row 3764, 1 hit, A1. | none |
| книжка | Russian shadow | книжка | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| телефон | Form | телефон | attested | `verify_words` | VESUM lemma `телефон`, POS `noun`, 2 matches. `noun:inanim:m:v_naz`, `noun:inanim:m:v_zna` | none |
| телефон | CEFR | телефон | attested | `query_cefr_level` | PULS row 717, 1 hit, A1. | none |
| телефон | Russian shadow | телефон | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| вікно | Form | вікно | attested | `verify_words` | VESUM lemma `вікно`, POS `noun`, 3 matches. `noun:inanim:n:v_naz`, `noun:inanim:n:v_zna`, `noun:inanim:n:v_kly` | none |
| вікно | CEFR | вікно | attested | `query_cefr_level` | PULS row 5226, 1 hit, A1. | none |
| вікно | Russian shadow | вікно | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| стіл | Form | стіл | attested | `verify_words` | VESUM lemma `стіл`, POS `noun`, 2 matches. `noun:inanim:m:v_naz`, `noun:inanim:m:v_zna` | none |
| стіл | CEFR | стіл | attested | `query_cefr_level` | PULS row 906, 1 hit, A1. | none |
| стіл | Russian shadow | стіл | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| лампа | Form | лампа | attested | `verify_words` | VESUM lemma `лампа`, POS `noun`, 1 match. `noun:inanim:f:v_naz` | none |
| лампа | CEFR | лампа | attested | `query_cefr_level` | PULS row 3501, 1 hit, A1. | none |
| лампа | Russian shadow | лампа | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| ліжко | Form | ліжко | attested | `verify_words` | VESUM lemma `ліжко`, POS `noun`, 3 matches. `noun:inanim:n:v_naz`, `noun:inanim:n:v_zna`, `noun:inanim:n:v_kly` | none |
| ліжко | CEFR | ліжко | attested | `query_cefr_level` | PULS row 3447, 1 hit, A1. | none |
| ліжко | Russian shadow | ліжко | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| підручник | Form | підручник | attested | `verify_words` | VESUM lemma `підручник`, POS `noun`, 2 matches. `noun:inanim:m:v_naz`, `noun:inanim:m:v_zna` | none |
| підручник | CEFR | підручник | attested | `query_cefr_level` | PULS row 2277, 1 hit, A1. | none |
| підручник | Russian shadow | підручник | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| книга | Form | книга | attested | `verify_words` | VESUM lemma `книга`, POS `noun`, 1 match. `noun:inanim:f:v_naz` | none |
| книга | CEFR | книга | attested | `query_cefr_level` | PULS row 3767, 1 hit, A2. | none |
| книга | Russian shadow | книга | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| папір | Form | папір | attested | `verify_words` | VESUM lemma `папір`, POS `noun`, 4 matches. `noun:inanim:m:v_naz:xp1`, `noun:inanim:m:v_zna:xp1`, `noun:inanim:m:v_naz:xp2`, `noun:inanim:m:v_zna:xp2` | none |
| папір | CEFR | папір | attested | `query_cefr_level` | PULS row 2502, 1 hit, A1. | none |
| папір | Russian shadow | папір | clear | `check_russian_shadow` | `matches_russian: false`, confidence 0.0. | none |
| двері | Number | двері | attested | `query_ulif` | DictUA `двері#1`, register 2019:1, “множинний іменник”. The paradigm shows no singular forms. | none |
| двері | Label sense | двері | attested | `get_chunk_context`, `search_slovnyk_me` | Litvinova p. 134 row 100698, category 5, “Назви парних предметів”. The dictionary aggregator returns the entry under the entrance synonym group. | none |

Checked 63 item-facet rows for 19 word forms, with zero unresolved and zero unavailable dispositions. The form batch returned 43 analyses and cites `vesum:e8f5d53c0d33a2f9ad06f391f03de131534639205ac1a70b5972797312863804`. The isolated-audio content and lesson timing remain open.
