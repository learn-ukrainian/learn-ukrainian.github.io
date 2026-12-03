# A1 word cards: from preview v2 to certified word-card-v1

This page is for the next author of A1 card certification under issue #11943
and epic #6321. It describes what a card from `scripts.atlas.a1_card_projection`
(`atlas-a1-word-card-preview.v2`) lacks before
`scripts/lexicon/export_open_dataset.py` will export it as a certified
[`word-card-v1`](../../../schemas/word-card-v1.schema.json) record. It also
records a local candidate export through the dataset projection CLI.

## Decision: certify the A1 selection build (#13625)

This decision replaces the earlier order "certify the existing 236-card slice
cohort first". It needs designated approval, recorded on its PR. Line
references in this section point to `main` at `64135354af`.

**Route.** The A1 cards that get certified are the cards
`word_card_assembly build` produces from the reviewed W-plan selection
(`registry/atlas/a1/selection.json`). Today that selection has 311 words,
279 selected cards and 32 held words. They are certified as one batch under
`word-card-certification-spec.v4`, as defined in
[`certification-spec.md`](certification-spec.md#a1-selection-contract-version-4-decided-not-implemented).
The certifier does not accept this build yet. The changes are listed in the
[follow-up card](#follow-up-card-certifier-changes) below.

**Disposition of #12638: retire it.** `claude-cto` closes #12638 as not
planned and cites this decision. Its parts move as follows:

| #12638 part | Goes to |
| --- | --- |
| AC-01: freeze the 236-card artifact | Obsolete. The freeze becomes the version 4 freeze of the selection build. |
| AC-02: at least 50 held-out cards reviewed by Gemini through AGY with Sources | The version 4 `heldout_receipt`, over held-out cards of the selection build. The producer rule is unchanged. |
| AC-03: guarded visibility, practice and lesson links | A visibility card for selection cards that `claude-cto` files. That work is outside #13625. |
| AC-04: review, landing and deploy | The same visibility card. Deploy still needs a current operator GO. |
| Parent #11943 obligations (2,144 inventory rows, 150 #11361 dispositions, nine criteria) | Unchanged. They stay on #11943. |

**Why.**

1. Two A1 builders would certify the same card IDs. 64 of the 279 selection
   card IDs also appear in the slice2–slice6 manifests, which are built by a
   different builder under different rules versions
   (`word_card_assembly.py:1831` and `word_card_certification.py:292`).
   `certified_inventory` refuses a duplicate ID only within one inventory
   (`word_card_certification.py:393-394`). Nothing would choose between two
   certified versions of one card.
2. No certification work is lost. The review ledger has 0
   `approved_reviews` and 0 `snapshot_bindings`. No original50 inspection was
   ever accepted (certification-spec.md § Code-first A1 contract, version 2).
   The 2026-11-29 probe could not find the twelve v2 inputs at their documented
   paths.
3. The selection is the current A1 subject. It pins the lesson word store
   (`word_store` in the selection). The slices come from the older 2,144-row
   inventory.
4. A freeze needs every module in the replay import closure to stop
   changing. That closure includes the builder and the certifier, and versions
   2–4 hash it (`word_card_certification.py:86-143,182-184`). The held-out
   review needs AGY capacity.
   Both are scarce, so they should go to the cards the curriculum ships, once.

**Cohort cards outside the selection.** 172 of the 236 cohort card IDs are not
selected. Five of them are candidates for words the selection holds, and 167
are outside its 311 words. Their identities stay allocated in the registry,
and no card or identity is deleted. They are not A1-certified. A later
selection or range that includes their lemmas certifies them. Counts were
measured at `64135354af` by reading the selection records and every `card_id`
in the five slice manifests.

**Order before the freeze.** The replay fingerprint covers the builder and
the certifier, so the freeze comes after every change to either:

1. #13622 (ВТС positions) and a new Sources generation with a matching receipt.
2. PR #13527 lands and the selection is regenerated from the merged word
   store. This gives a new `A1_SELECTION_SHA256` (`word_card_assembly.py:65`).
3. The builder card that seeds senses and Ukrainian meaning (ULIF, then
   СУМ-20, then ВТС). A replay of the selection build on 2026-12-02 found 215
   cards with no sense and no assertion from СУМ-20 or ВТС.
4. The A1 build manifest with stored output (#13568).
5. The certifier follow-up below. It can be built in parallel with steps 1–4,
   but it must land before the freeze.

After the freeze, in order: the steward binds the snapshots, a non-author
freezes the held-out 50, the AGY inspection runs, the human residual audit
(census) runs, the remaining prerequisites are recorded, and then the batch is
admitted. G4–G7 below still apply to version 4.

Historical line references below this section point to `main` at
`53278ef1fcb9a5af4b5c65a37dd14dad2beb4dd6`.

## Bottom line

A preview v2 card cannot be converted into a v1 card. The preview is a
diagnostic projection over live store reads. Certification replays a different
artifact: the A1 slice build (`scripts/atlas/a1_word_cards.py` `build`,
lines 370–531). That build emits v1 cards from frozen claim manifests, allocated
identities and a retained Sources bundle. The exporter accepts a v1 card only
when the steward ledger holds exact-version approval and a replayable
`word-card-certification-receipt.v2` with status `CERTIFIED`.
The [review evidence ledger](review-evidence-ledger.json) has zero
`approved_reviews` and zero `snapshot_bindings` at the candidate replay
baseline. The dataset projection CLI can export an assembled A1 card locally
with explicit candidate opt-in.

The historical preview's 40 complete cards fell into three groups:

| Group | Cards | Existing v1 route |
| --- | ---: | --- |
| Frozen ID in slices 2–6 (the #12638 cohort of 236 cards) | 11 | Code-first v2 certification of the slice build |
| Frozen pilot ID in slice 1 only | 2 | Legacy `rules-v1` pilot path (#11627) |
| `candidate-…` ID with no allocated identity | 27 | None. They need identity allocation and a new batch |

The earlier recommendation here was to certify the existing 236-card slice
cohort first. [The decision above](#decision-certify-the-a1-selection-build-13625)
replaces it. The cohort that is certified end to end before scale is now the
A1 selection build.

## Measured state and exporter probe (AC-4)

This earlier full-data replay used a fresh host-only directory outside the
worktree. The candidate replay later in this page records a separate run.

```sh
.venv/bin/python -m scripts.atlas.a1_word_cards --batch full-data --capture-sources \
  --sources "$work/source-pin.json" --output "$work/parity.json" --site-output "$work/preview"
```

The run exited with code 0 after 5 min 31 s. `parity.json` SHA-256 is
`81a7aea699726d67441bf2b21bdcf4a1be68d21705d2ae60e7d20a11156eec45`.
`counts` reports 854 cards, 40 `complete`, 814 `held`, 454
`code_fields_complete`, 2,144 inventory rows and 337 inventory gap keys.
Of all 854 cards, 488 carry `candidate-` IDs.

The exporter CLI reads a fixed manifest path
(`export_open_dataset.py:40`). In a worktree without that ignored file, the
exporter fails before any certification check:

| Command (cwd: worktree root) | Exit | Output |
| --- | ---: | --- |
| `.venv/bin/python scripts/lexicon/export_open_dataset.py` | 2 | `refusing to export the open dataset without --write` |
| `.venv/bin/python scripts/lexicon/export_open_dataset.py --write` | 1 | `FileNotFoundError: Manifest not found at …/site/src/data/lexicon-manifest.json` |

To feed the preview cards to the real exporter, `main(["--write"])` was
called in-process with `MANIFEST_PATH` pointed at host-only files and
`DATASET_ROOT` at a host-only directory:

| Input given as the manifest | Exit | Refusal |
| --- | ---: | --- |
| The complete `parity.json` document | 2 | `REFUSED: unreviewed fields outside card inventory` |
| `{"cards": <all 854 preview cards>}` | 2 | `REFUSED: invalid word-card schema` |
| `{"cards": [<one complete slice-cohort card>]}` | 2 | `REFUSED: invalid word-card schema` |

The export target directory did not exist after any of the three runs, and
`git status --porcelain` stayed empty. Schema validation of a complete
`candidate-` card gives 15 errors: additional properties
(`atlas_slug`, `entry_ids`, `gap_ledger`, `holds`, `inventory_rows`, `legacy`,
`lemma`, `observations`, `slices`, …), every required v1 property except
`card_id`, plus the conditional `merged_into`/`split_into`. The 15th error is
the `card_id` pattern. A complete card with a frozen slice ID gives the same
errors apart from the `card_id` pattern, 14 in total.

## Field map (AC-1)

Dispositions: **mapped** (same meaning, carried as is), **needs-transform**
(a v1 home exists but the value must be derived or reshaped),
**no-v1-home**, and **v1-required-but-no-producer** (v1 requires it and the
preview path has no producer).

### Preview v2 fields

Producer lines are in `scripts/atlas/a1_card_projection.py`. Schema lines are
in `schemas/word-card-v1.schema.json`.

| Preview v2 field | Emitted at | v1 target (schema line) | Disposition |
| --- | --- | --- | --- |
| `schema_version` = `atlas-a1-word-card-preview.v2` | 1297 | `schema_version` const `"1"` (23) | needs-transform. v2 versions the population document, v1 versions each card |
| `inventory_sha256` | 1297 | `build.inputs` (257–306) through the batch manifest, as the slice build binds it under `O` (`a1_word_cards.py:475`) | needs-transform |
| `source_reads_sha256` | 1298 | `build.inputs.S` (257–306; `hashed_input` 821–844) | needs-transform, with a blocking gap: it digests live reads (`run`, 1443). v1 needs the digest of a retained records bundle (`a1_word_cards.py:472`) |
| `inventory_gaps` | 1300 | none at card level. The slice build keeps rows in `result["rows"]` (`a1_word_cards.py:515`) | no-v1-home |
| `counts` | 1301 | none | no-v1-home |
| `cards[].card_id` | 1285 | `card_id` (26; pattern at 325–328) | mapped for frozen `wc_` IDs. v1-required-but-no-producer for `candidate-` IDs (1087, 1127) |
| `cards[].lemma` | 1285 | `key_at_creation.spelling` (55–95) | needs-transform. Taken from the allocation entry, not the preview (`a1_word_cards.py:407`) |
| `cards[].entry_ids` | 1285 | `key_at_creation.paradigm_key`/`source_keys`, `identity.source_keys` (96–139) | needs-transform |
| `cards[].atlas_slug` | 1285 | `identity.source_keys[]` with `source_id: atlas0` (source key, 356–379) | needs-transform |
| `cards[].slices` | 1286 | none. v1 records the batch in `build.rules_version` (`a1-sliceN-v1`) | no-v1-home |
| `cards[].inventory_rows` | 1286 | none. Slice build accounting (`a1_word_cards.py:506–514`) | no-v1-home |
| `cards[].status` (`complete`/`held`) | 1286 | none. v1 `state` (36–44) is lifecycle. `complete` is not review status | no-v1-home. Must not populate `quality.linguistic_review` |
| `cards[].version` | 1287 | `build.card_version` (`cv_` over every non-`build` property, 252–256) | needs-transform. Different hash basis |
| `cards[].values[]` | 730 (`EntryValue`, 91–98) | `assertions[]` (162–175; definition 585–772) | needs-transform. See the next table |
| `cards[].legacy` | 1288 | none. atlas0 parity is evidence only | no-v1-home |
| `cards[].observations` | 1288 | none. Absence in v1 is a missing field resolution plus build accounting | no-v1-home |
| `cards[].gap_ledger` (`outcome`, `reasons`, `sources_searched`; 1161–1191) | 1288 | none. Closest analogue: slice `accounting` rows (`a1_word_cards.py:506–514`) | no-v1-home |
| `cards[].holds` | 1289 | none | no-v1-home |

The `values[]` items and the facets they carry:

| Preview value key or facet | v1 target | Disposition |
| --- | --- | --- |
| `field` | `assertion.field` (free string) and the `card_field_name`/`sense_field_name` enums (380–411) | needs-transform. `gloss_en` is card-level in v2: v1 card field `english_gloss` or sense field `gloss_en`. `heritage` maps to `heritage_status`. For `etymology`, `phraseology`, `proverbs`, `wiki_reference` and `soviet_colonization_context` the disposition is **no-v1-home**. The schema accepts any string as `assertion.field` (629–631), but `word_card_resolver._recompute` (`word_card_resolver.py:323–333`) turns every card- or sense-subject assertion into a `fields` entry. The `propertyNames` enums (155–157, 474–476) then reject the card. `word_card_assertion_check.FACET_CAPABILITIES` (17–28) also has no capability for these names. Carrying them needs a schema, resolver and checker change. The v1 home for Soviet contrast evidence is the sense field `russification_exposed` (408) |
| `source_id` | `assertion.source_id` | mapped. It must resolve in `docs/sources/permissions-register.yaml` |
| `source_label` | `licence_ref.register_source_id`/`register_version` | needs-transform. The label is display text |
| `locator` (store table and row, for example `forms_all:entry:<id>/pos`) | `assertion.locator` | needs-transform. v1 uses the receipt locator, payload pointer and span (`a1_word_cards.py:453`) |
| `value` | `assertion.value` | mapped. Both are verbatim extracts |
| `scope` (`entry`, `slot`, `source_sense`, `source_group`, `context`) | `subject.kind` plus `mapping.basis`. `source_sense` needs an allocated `sense_id` (`sense`, 412–486) | needs-transform |
| `source_key` | `senses[].sense_map[].source_sense_key`, paradigm slot keys | needs-transform |
| none | `assertion_id`, `value_norm`, `snapshot_id`, `extraction_version`, `extraction_confidence`, `producer`, `review`, `licence_ref`, `status` (required list 588–603), and `source_record_id` (optional in the schema at 762, but required on the slice path by `check_assertion`, `word_card_assertion_check.py:351`) | v1-required-but-no-producer on the preview path. The slice extractor produces them from claims (`a1_word_cards.py:450–462`) |

### Every v1 required property

| v1 required property (line) | Preview source | Disposition | Existing producer on the slice path |
| --- | --- | --- | --- |
| `schema_version` (23) | none | needs-transform (constant) | `a1_word_cards.py:406` |
| `card_id` (26) | `card_id` | mapped / no producer for `candidate-` | allocation companion `registry/atlas/identity/a1-v1-sliceN.json` |
| `card_kind` (29) | none | v1-required-but-no-producer | allocation entry `card_kind` (`a1_word_cards.py:406`) |
| `state` (36) | none | needs-transform (`active` for a new card) | `a1_word_cards.py:406` |
| `merged_into`, `split_into` (conditional, 1143–1212) | none | needs-transform (`null`) | `a1_word_cards.py:407` |
| `key_at_creation` (55) | `lemma`, `entry_ids` | needs-transform | copied from allocation (`a1_word_cards.py:407`) |
| `identity` (96) | none | v1-required-but-no-producer | allocation match method (`a1_word_cards.py:408–409`) |
| `senses` (140) | none. `source_key` only names source senses | v1-required-but-no-producer | companion `senses` (`a1_word_cards.py:396–403`) |
| `links` (146) | none | needs-transform (an empty list is valid) | `a1_word_cards.py:410` emits `[]` |
| `fields` (152) | none | needs-transform (computed) | `word_card_resolver._recompute` (`word_card_resolver.py:323`) |
| `assertions` (162) | `values[]` | needs-transform | `a1_word_cards.py:422–465` |
| `quality` (176) | none | needs-transform. `linguistic_review` starts at `none` | `a1_word_cards.py:411–412` |
| `build` (236) | `version`, `source_reads_sha256` | needs-transform | `a1_word_cards.py:471–482` |

## Producers and provenance by facet (AC-2)

| Facet | Preview producer | v1 producer and checker | Authority | Receipt | Gap |
| --- | --- | --- | --- | --- | --- |
| Identity | `population` (990) binds frozen IDs and mints none | Allocation companions validated by the slice readers (for example `a1_slice6_inputs.allocation`, 143) and `a1_card_receipts.validate_allocation` (114). Pilot: `allocate_pilot_identities.py` | VESUM entry, ULIF entry | Allocation events, `allocation_pins.combined_sha256`, `source_records` | 488 preview cards (27 of the 40 complete ones) have no allocation |
| Forms (POS, gender, aspect, paradigm) | `card_values` (713–893): VESUM `forms_all`, ULIF forms through `_paradigm` (`a1_card_capture.py:241`) | Slice claims, then `a1_word_cards.build`, then `word_card_assertion_check.check_assertion` (306) | VESUM morphology, ULIF paradigm | `make_receipt` `wr_…` (`a1_card_receipts.py:215`) | Preview locators are row references, not receipts |
| Stress | `headword_ulif_stress` (208), official СУМ-20 headword (500), labelled mirror (538) | `choose_stress` (`a1_word_cards.py:176`, order at 46), `_stress_decision` (`word_card_assertion_check.py:195`) | ULIF, then СУМ-20, then ВТС. VESUM never sets stress | `wr_` receipt from `stress_attempts` | none on the slice path |
| Meaning (`definition_uk`, `register`, gloss, CEFR) | `modern_meanings` (406): СУМ-20 official, mirror, ВТС. `entry_witnesses` (577) dmklinger gloss. `secondary_witnesses` (625) slovnyk.me ukreng. `puls_witnesses` (677) | Slice claims. `check_assertion` returns `unresolved`/`context_selection_requires_judgment` for every `CONTEXT_FIELDS` member (`word_card_assertion_check.py:29`) | СУМ-20, ВТС, PULS. СУМ-11 only as `soviet_colonization_context` | `wr_` receipt with sense key | Even an exact extraction needs judgment (sampled human audit) |
| Example | СУМ-20 citations (514). `a1_card_examples.search_corpora` (`a1_card_examples.py:301`) over textbooks and literary corpus | Example claims need a manifest `example_approvals` row with `reviewer_family: google` and `APPROVE` (`a1_word_cards.py:430–441`), else they stay in `pending_examples` | СУМ-20 citations, textbook and literary corpora (retrieved, never model-written) | `wr_` receipt plus approval digest | Preview examples carry no approval |
| Citations and licence | `EntryValue.locator`/`source_label`, and `source_reads_sha256` as a digest only | `source_record_id`, `source_record_key`, `licence_ref` (`a1_word_cards.py:450–462`) | Permissions register | `wr_` receipt, register digest in `build.inputs.R` | No retained records bundle behind the preview |
| Relations | `ulif_groups` (322) synonyms, antonyms, phraseology as `source_group` values; slovnyk.me synonyms, phraseology, proverbs | None on the A1 path. `links` is `[]` (`a1_word_cards.py:410`). Slice claims carry no synonym, antonym, phraseology, etymology or heritage fields. The pilot assembler only derives `homograph_of` (`word_card_assembly.py:1074`) | ULIF, Фразеологічний, slovnyk.me | none | No v1 producer for relation facets on A1 |

## The certification step (AC-3, version 2 route, retiring)

This section records the slice route that the decision above retires. The
version 4 route for the selection build reuses its prerequisites, apart from
the per-card ledger rows and the fixed original50 pins.

The path is defined in `scripts/atlas/word_card_certification.py` and
[`certification-spec.md`](certification-spec.md) § Code-first A1 contract,
version 2.

1. **Export consumer.** `export_dataset` (`export_open_dataset.py:150–239`)
   calls `certified_inventory` (`word_card_certification.py:257–283`) before
   creating any output. Every card goes through
   `load_certified_card_for_export` (162–227). Build versions
   `a1-slice2-v1`…`a1-slice6-v1` route to `_load_code_first_card` (230–254).
   That check requires an active ledger row approved for `dataset`, with a
   matching `card_version`, `build_sha256`, implementation and rules
   fingerprints, and a replayable receipt naming the card's exact digest.
2. **Authority.** `CertificationAuthority` reads the
   `word-card-review-evidence.v1` ledger. At `64135354af` (class at
   `word_card_certification.py:155`), versions 2 and 3 freeze two separate
   values. `implementation_sha256` is `replay_implementation`
   (`word_card_certification.py:182-184`, checked at 344 and 765), the hash of
   the replay import closure (`word_card_certification.py:86-143`) and the
   runtime locks. `rules_sha256` is `rules`, the hash of `RULE_PATHS`
   (`word_card_certification.py:175`). `IMPLEMENTATION_PATHS`, which covers
   every `scripts/atlas/*.py` file (`word_card_certification.py:37-60`,
   property at 178-180), is the version-1 fingerprint only. A freeze needs
   every module in the replay closure, the runtime locks and the rule paths to
   stop changing.
3. **Specification and receipt.** A `word-card-certification-spec.v2`
   (`CODE_FIRST_SPEC`, 330–342) names batches from the closed enum
   `slice2`…`slice6` (334). `_evaluate_code_first` (601–708) rebuilds each batch
   through `evaluate_a1_assertions` (567–598), runs `check_assertion` on every
   assertion and builds the human packet. It returns
   `word-card-certification-receipt.v2` with `CERTIFIED` only when no hold
   remains. `verify_certification_receipt` (891–900) replays the receipt at
   export time; a copied status is refused.
4. **Inputs an A1 cohort lacks today.** No spec v2 instance and no receipt of
   any version are tracked. The ledger is empty. What
   `_evaluate_code_first` does without each input:

   | Missing input | Hold | Who supplies it |
   | --- | --- | --- |
   | Ledger `snapshot_bindings` for batch-qualified S/V/I/O | `current_input_authority_missing:…` | Steward |
   | `removal_snapshots` (overlay, suppressions) | `current_removal_authority_missing` | Steward, suppression contract #8980 |
   | `original50_receipt` (`a1-original50-inspection.v1`) | `missing_original50_receipt` | Qualified reviewer task plus steward admission |
   | `complete_data_receipt` (`a1-complete-data-replay.v1`) | `missing_complete_data_receipt` | Source completeness #10512 |
   | `mechanics_receipt` (`word-card-mechanics-acceptance.v1`) | `missing_mechanics_receipt` | Independent accepting actor |
   | Human residual audit decisions | `audit_status` other than `HUMAN_AUDIT_ACCEPTED` (`word_card_human_audit.py:160`) | Project owner (reviewer of record, certification-spec.md § Human residual audit) |
   | Per-card `code_first_prerequisites` and `dataset` approval | `…_not_steward_admitted`, export refusal | Steward |
   | Non-nullable spec references: each batch's `assembly` and `sources` (335), and `original50_selection` and `original50_input` (340) | Evaluation raises before it writes a receipt if these inputs are missing. `evaluate_a1_assertions` rebuilds each batch, and `_evaluate_code_first` dereferences both original50 files for `make_packet` (651–653) | Atlas. See G8 for the status of the certification input packet. |
   | Unchanged original50 card versions and captured sources | `original50_source_or_version_unresolved` (657–659). `_native50_scope` refuses `original50_membership_version_or_source_changed` (375–386) | Atlas. A cohort rebuilt under new card versions cannot satisfy the pinned original50 |

5. **Sources-qualified review.** #11943 AC-07 requires an independent
   cross-family Ukrainian reviewer using the Sources tools on a held-out
   sample of at least 50 exact-version cards, with zero wrong meanings or
   stresses. The code is narrower than "GPT or Gemini". `_verify_native50`
   requires the `original50` producer to be a finished AGY task of the
   `google` family (`word_card_certification.py:481`). It also requires
   50 judgments, each with meaning and stress verdicts, a reason and real
   completed Sources calls with quoted spans (`NATIVE_JUDGMENTS`, 365–367).
   The selection and input pins are fixed constants (371–372). A GPT
   reviewer can review language through Sources elsewhere, but cannot
   produce this receipt. A Claude seat is never the Ukrainian reviewer here.
   Example approvals in slice manifests also require `reviewer_family:
   google`. This review capacity is the binding constraint for every cohort.

## Gaps (AC-6)

Under version 4, G2, G3, G8, G9 and G12 are replaced by the follow-up card
and the held-out inspection of the selection build. G1, G4–G7, G10, G11 and
G13 still apply. For G13, versions 2–4 hash the replay import closure, not
every `scripts/atlas/*.py` file. That file list is the v1 fingerprint
(`word_card_certification.py:37-60,178-180`).

Searched with `gh issue list --state open --search` for: word card
certification, original50, word-card-v1 A1, identity allocation A1 cards,
full-data preview, Sources-qualified review capacity, complete-data replay,
mechanics acceptance, removal snapshots overlay suppressions, certification
receipt v2. The original50 and removal-snapshot searches returned no open
issue. The receipt v2 search returned only the #6321 epic.

| # | Gap | Owner | Dependency |
| --- | --- | --- | --- |
| G1 | No ledger approvals or snapshot bindings for any A1 card | open-model-data (steward) | #12658, #12638 |
| G2 | No pinned `word-card-certification-spec.v2` instance or receipt for slices 2–6. The certification CLI was added in #13461. | open-model-data | #12658 |
| G3 | No `original50` inspection by Gemini through AGY with Sources | Atlas (codex-atlas per certification-spec.md) with qualified review capacity | #12638 AC-02, #11943 AC-07 |
| G4 | No complete-data receipt | source owner | #10512 |
| G5 | No mechanics acceptance receipt | open-model-data | #12658 |
| G6 | No removal snapshots (overlay, suppressions) | open-model-data | #8980 |
| G7 | No human residual audit decisions | project owner via steward | #12658 AC6 |
| G8 | Certification needs a replayable spec input packet with the matching slice assemblies and Sources bundles, plus the pinned `original50_selection` and `original50_input` files. | Atlas | #12638 AC-01, #11943 AC-07 |
| G9 | 488 preview cards (27 complete) have no allocated identity; the spec enum admits only `slice2`–`slice6`; `population` reads only slices 2–6 (1005) | Atlas | #11943 AC-02 |
| G10 | No A1 v1 producer for relations, etymology, heritage, proverbs or wiki reference. Five preview facets also have no v1 field name, so carrying them needs a schema, resolver and checker change (see the field map) | Atlas; the schema change needs designated approval | #11943, #12288 |
| G11 | Preview records live-read digests, not retained source records | Atlas | #11943 |
| G12 | Two slice-1 pilot cards depend on the legacy `rules-v1` path | Atlas | #11627 |
| G13 | An edit to any file in the measured replay import closure or a runtime lock invalidates the implementation pin. The closure includes the A1 builder and the certifier, so active builder work invalidates a freeze; modules outside it, such as `a1_card_projection.py` and `a1_card_examples.py`, do not (`tests/test_word_card_certification.py:75-76`) | open-model-data with Atlas | #12658 |

The November 29, 2026 certification probe reported missing inputs at the
paths named by its spec. The candidate replay found digest-matched archive
copies of all five Sources bundles. Atlas still needs to assemble the full
certification input packet, including the two original50 files at their
pinned digests. See the [certification command](certification-spec.md#certification-command).

## Candidate export for one A1 card

The full-data preview yielded 63 complete cards out of 854. Of those, 24 had
frozen IDs in slices 2–6. The bridge uses the preview to select an ID and the
frozen slice to replay its assertions and receipts. See the [replay
receipt](../../../data/datasets/word-cards/receipts/a1-candidate-bridge.json).

To repeat the export, set `WC_PY` to the project interpreter and `BUNDLES` to
the directory holding the recovered Sources bundles. Use a fresh private
`TMPDIR` outside every checkout.

```sh
mkdir -p "$TMPDIR/wcbridge-replay"
"$WC_PY" -m scripts.atlas.a1_word_cards --batch slice2 \
  --sources "$BUNDLES/slice2-sources.json" \
  --output "$TMPDIR/wcbridge-replay/slice2.json" --require-chain
jq -ce --arg id wc_5b36dst0her6 '.cards[] | select(.card_id == $id)' \
  "$TMPDIR/wcbridge-replay/slice2.json" > "$TMPDIR/wcbridge-replay/card.json"
"$WC_PY" -m scripts.projects.open_model_data.word_cards.dataset_projection \
  --cards "$TMPDIR/wcbridge-replay/card.json" --version v0.1.0-a1-bridge \
  --output "$TMPDIR/wcbridge-replay/release" --allow-candidates
sha256sum "$TMPDIR/wcbridge-replay/release/word-cards.jsonl"
```

The export emits one `CANDIDATE` row. Its eight citations match the eight
dataset-eligible assertions. Two assertions are outside dataset scope under
the permissions register, including the definition. The assembled definition
and reviewed example share a sense ID. The exported stress assertion belongs
to the single `G-ULIF` lineage.

## Certification milestone in #12658

Under version 4, a selection card reaches `CERTIFIED` through the dataset
projection after the steward admits the build's batch entry and its v4
receipt replays at export time. The follow-up card, G1, G4–G7 and G13 block
that milestone. Run certification from a pinned
checkout whose implementation and rules fingerprints match the ledger.
See the [certification command](certification-spec.md#certification-command).

Before the universe-intake PR, #12658 needs a designated decision on the
post-A1 assembler. The options are v1 assembly from retained preview source
records or reuse of `word_card_assembly`.

## Follow-up card: certifier changes

`claude-cto` files this card after the decision above is approved. It
implements version 4 and nothing else.

**Title.** Word cards: certifier accepts the A1 selection build
(`word-card-certification-spec.v4`) and retires spec v2.

**Outcome.** `scripts.atlas.word_card_certification` evaluates a frozen v4
spec over one selection build and writes a `word-card-certification-receipt.v4`.
The export loader accepts a selection card only through an active batch entry
and a replayed v4 receipt that contains the card's exact digest. Spec v2 and
the slice export route are deleted. Version 3 takes a v4 receipt as its A1
anchor.

**Owned paths.** `scripts/atlas/word_card_certification.py`,
`scripts/atlas/word_card_human_audit.py`,
`tests/test_word_card_certification.py`,
`tests/word_card_certification_fixtures.py`,
`docs/atlas/word-cards/certification-spec.md` (status lines only).

**Changes** (line numbers at `main` `64135354af`):

1. Add the closed `word-card-certification-spec.v4` schema next to
   `RANGE_SPEC` (`word_card_certification.py:459-469`). Add
   `_evaluate_selection`, which replays `word_card_assembly.load_inputs`, then
   `build`, then `verify_a1` (`word_card_assembly.py:430,2077,2463`), checks
   `build_id`, `assembly_sha256` and the selection denominator, and shares
   v3's mechanics, complete-data and human-audit code
   (`word_card_certification.py:942-973`). Do not copy that code. The shared
   mechanics check must also reject an accepting actor whose ID or family
   matches any held-out inspection author the adapter returns
   (`word_card_certification.py:673`), as v2 does
   (`word_card_certification.py:828-838`). Without authenticated inspection
   authors it holds with `mechanics_independent_acceptance_unbound`.
   `assembly_sha256` uses the exact envelope in the spec, over
   `output_payload` (`word_card_assembly.py:2410-2425`).
2. Add a batch-qualified snapshot check for the six `selection:` bindings
   (including `identity_registry`, the effective-registry digest) plus
   `O/overlay` and `O/suppressions`, with the empty overlay, sharing
   `_check_range_snapshots` (`word_card_certification.py:880-903`).
3. Add the v4 packet builder to `word_card_human_audit.py`. Examples quote
   the string `inputs.sources.example_span` returns (`word_card_sources.py:417`).
   Every other active assertion quotes the source field that its
   `word_card_verify.Resolver` reader compares, taken from `Resolver.row`
   (`word_card_verify.py:61-63`) or the store value that reader checks. The
   value readers return `None` or a reason code
   (`word_card_verify.py:111-139,160-249`), which is not source text. An
   assertion is `missing` when `Resolver.check` returns `row_missing` or
   `locator_unsupported` (`word_card_verify.py:84-109`). The builder also
   emits the held-out rows the scope check reads
   (`word_card_certification.py:527-531,658`).
4. Rebind the held-out adapter: the scope check takes the spec's
   `heldout_selection` and `heldout_input` pins and this build's cards
   (`word_card_certification.py:517-533`). The admission check reads the
   batch entry instead of per-card `approved_reviews` rows
   (`word_card_certification.py:664,666-669`). Custody, transcript and Sources
   checks stay as they are (`word_card_certification.py:572-663,665`).
5. Dispatch v4 in `evaluate_certification` (`word_card_certification.py:993-1000`).
   Add the v4 receipt shape to `_read_certification_receipt`
   (`word_card_certification.py:1141-1167`) and a v4 summary to
   `certification_summary` (`word_card_certification.py:1184-1211`). Make
   `_required_replay_inputs` and `main` select the v4 schema, its
   non-nullable inputs (`selection.*` and `heldout_*`) and its prerequisite
   names (`word_card_certification.py:1214-1220,1289-1296`). Otherwise a v4
   spec reaches the v2 branch, which fails with a `KeyError`.
6. Extend the batch build-ID pattern to `a1-selection-assembly.v1@sha256:`
   (`word_card_certification.py:83,470-480`). Route
   `a1-selection-assembly.v1` cards in `load_certified_card_for_export` to the
   batch loader with the v4 receipt version (`word_card_certification.py:289-293,354-365`).
   For selection build IDs, the closed `prerequisites` schema of the batch
   entry takes `frozen`, `heldout_receipt`, `complete_data_receipt`,
   `mechanics_receipt`, `human_audit`, `heldout_authors` and
   `heldout_freezer` (`word_card_certification.py:478`). Otherwise
   `CertificationAuthority` refuses the ledger (`word_card_certification.py:173`).
7. Make the v3 `original50_receipt` replay require
   `word-card-certification-receipt.v4` (`word_card_certification.py:950`).
8. Delete v2: `CODE_FIRST_SPEC`, `CODE_FIRST_PREREQUISITES` (inline its
   names into `RANGE_PREREQUISITES`, `word_card_certification.py:458`),
   `evaluate_a1_assertions`, `_evaluate_code_first`, `_load_code_first_card`,
   the slice route, the v2 receipt and summary shapes, the v2 branches of
   `_required_replay_inputs` and `main`, and the v2 help text
   (`word_card_certification.py:292-293,334-351,444-457,713-851,993-996,1151-1156,1199-1203,1214-1220,1255,1261,1273,1289-1296`).
   Delete `make_packet`, which has no other caller (`word_card_human_audit.py:49`).
   In `_replay_import_paths`, replace the slice reader imports
   (`word_card_certification.py:96-99`) with `scripts.atlas.a1_selection` and
   `scripts.atlas.word_card_verify`. The v4 replay loads both lazily
   (`word_card_assembly.py:287,2465`), and `a1_selection` imports the slice6
   reader chain (`a1_selection.py:14`). Delete the v2 tests with the reason in
   the commit.
9. Measure one full replay of the selection build and record the time in
   `certification-spec.md`, because export replays once per run.

**Proposed tests.** Each one needs `claude-cto` approval before it is added.
Each must be able to fail for the defect class it names. They use synthetic
fixtures and a fake `load_inputs`/`build` seam, never the live stores.

| Test | Defect class it catches |
| --- | --- |
| v4 refuses a delivered assembly whose digest differs from the replay | Delivered-artifact drift |
| v4 refuses a spec whose `build_id` differs from the replayed build | Input substitution (changed reads, judgments or selection) |
| v4 refuses when a selected record has no card, or a card has no selected record | Denominator loss |
| v4 holds with `missing_heldout_receipt` when `heldout_receipt` is null, and with `heldout_refused:…` for a producer from an author family or outside AGY | Self-review or unqualified Ukrainian review |
| v4 holds when one `selection:` snapshot binding is missing or changed | Stale source authority |
| v4 refuses mechanics accepted by a held-out inspection author or that author's family, and holds when no inspection authors are authenticated | Self-accepted mechanics |
| Export refuses a selection card without an active batch entry, and one whose digest is not in the replayed v4 receipt | Borrowed or unapproved certification |
| Export refuses a slice-cohort (`a1-slice*-v1`) card after v2 is deleted | Retired route still admitting |
| v3 refuses a v2 receipt as its A1 anchor | Stale anchor version |
| The v4 replay fingerprint changes when `a1_selection.py` or `word_card_verify.py` changes | Executed module outside the fingerprint |
| The ledger accepts a v4 batch entry with the v4 prerequisites and refuses one with v3 names | Prerequisite schema mismatch |

**Non-goals.** Builder changes, visibility, dataset release, widening the
held-out producer beyond AGY, and Ukrainian content.

**Verify.** The changed tests and the tests that import the certifier, then
Ruff. CI runs the rest.

**Acceptance criteria.** AC-01: every change above lands with its approved
tests. AC-02: a synthetic v4 spec reaches `CERTIFIED` end to end, and each
falsifier above refuses or holds. AC-03: exact-head review, a green CI Gate
on the same head, landed through the queue, closeout OK.

**Review.** The certifier is an admission gate, so it is routed as security
code: the author is Opus 5.5, Sol 6.2 or Neon, and the reviewer is resolved
at `--risk critical`.

**Dependency.** This decision, landed with designated approval.
