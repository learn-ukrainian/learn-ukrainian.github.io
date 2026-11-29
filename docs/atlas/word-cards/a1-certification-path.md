# A1 word cards: from preview v2 to certified word-card-v1

This page is for the next author of A1 card certification under issue #11943
and epic #6321. It describes what a card from `scripts.atlas.a1_card_projection`
(`atlas-a1-word-card-preview.v2`) lacks before
`scripts/lexicon/export_open_dataset.py` will export it as a certified
[`word-card-v1`](../../../schemas/word-card-v1.schema.json) record. It ends with one proposed
implementation packet. That packet is a proposal for designated approval; this page
authorizes no change.

Line numbers refer to `main` at `53278ef1fcb9a5af4b5c65a37dd14dad2beb4dd6`.

## Bottom line

A preview v2 card cannot be converted into a v1 card. The preview is a
diagnostic projection over live store reads. Certification replays a different
artifact: the A1 slice build (`scripts/atlas/a1_word_cards.py` `build`,
lines 370–531). That build emits v1 cards from frozen claim manifests, allocated
identities and a retained Sources bundle. The exporter accepts a v1 card only
when the steward ledger holds exact-version approval and a replayable
`word-card-certification-receipt.v2` with status `CERTIFIED`.
`docs/atlas/word-cards/review-evidence-ledger.json` has zero `approved_reviews`
and no `snapshot_bindings` at this commit. No A1 card, in either format, can be
exported today.

The 40 complete preview cards fall into three groups:

| Group | Cards | Existing v1 route |
| --- | ---: | --- |
| Frozen ID in slices 2–6 (the #12638 cohort of 236 cards) | 11 | Code-first v2 certification of the slice build |
| Frozen pilot ID in slice 1 only | 2 | Legacy `rules-v1` pilot path (#11627) |
| `candidate-…` ID with no allocated identity | 27 | None. They need identity allocation and a new batch |

The recommended order follows the owner decision that one cohort is certified
end to end before scale: certify the existing 236-card slice cohort first.
Allocate the identity-less complete cards as a new batch only after that.

## Measured state and exporter probe (AC-4)

The full-data preview was regenerated into a fresh host-only directory
outside the worktree:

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

## The certification step (AC-3)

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
2. **Authority.** `CertificationAuthority` (78–138) reads the
   `word-card-review-evidence.v1` ledger. It fingerprints every
   `scripts/atlas/*.py` file and the other `IMPLEMENTATION_PATHS` (29–52), plus
   `RULE_PATHS` (53–66). Any later edit to a file under `scripts/atlas/`
   invalidates a frozen certification, including commits on the live A1 card
   paths. A freeze needs those paths to stop changing.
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
   | Non-nullable spec references: each batch's `assembly` and `sources` (335), and `original50_selection` and `original50_input` (340) | No hold. Evaluation raises before any receipt exists: `evaluate_a1_assertions` rebuilds each batch, and `_evaluate_code_first` dereferences both original50 files for `make_packet` (651–653) | Atlas. None of these files is tracked: the original50 pair is pinned only by digest (371–372). The slice Sources bundles were not found at the documented `batch_state/a1*/` locations on this host. Where any of them is kept is unverified |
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

Searched with `gh issue list --state open --search` for: word card
certification, original50, word-card-v1 A1, identity allocation A1 cards,
full-data preview, Sources-qualified review capacity, complete-data replay,
mechanics acceptance, removal snapshots overlay suppressions, certification
receipt v2. The original50 and removal-snapshot searches returned no open
issue. The receipt v2 search returned only the #6321 epic.

| # | Gap | Owner | Dependency |
| --- | --- | --- | --- |
| G1 | No ledger approvals or snapshot bindings for any A1 card | open-model-data (steward) | #12658, #12638 |
| G2 | No `word-card-certification-spec.v2` instance or receipt for slices 2–6, and no command that evaluates one | open-model-data | #12658 |
| G3 | No `original50` inspection by Gemini through AGY with Sources | Atlas (codex-atlas per certification-spec.md) with qualified review capacity | #12638 AC-02, #11943 AC-07 |
| G4 | No complete-data receipt | source owner | #10512 |
| G5 | No mechanics acceptance receipt | open-model-data | #12658 |
| G6 | No removal snapshots (overlay, suppressions) | open-model-data | #8980 |
| G7 | No human residual audit decisions | project owner via steward | #12658 AC6 |
| G8 | The non-nullable spec inputs are untracked: the five slice Sources bundles (not at their documented locations) and the `original50_selection`/`original50_input` files (digest pins only) | Atlas | #12638 AC-01, #11943 AC-07 |
| G9 | 488 preview cards (27 complete) have no allocated identity; the spec enum admits only `slice2`–`slice6`; `population` reads only slices 2–6 (1005) | Atlas | #11943 AC-02 |
| G10 | No A1 v1 producer for relations, etymology, heritage, proverbs or wiki reference. Five preview facets also have no v1 field name, so carrying them needs a schema, resolver and checker change (see the field map) | Atlas; the schema change needs designated approval | #11943, #12288 |
| G11 | Preview records live-read digests, not retained source records | Atlas | #11943 |
| G12 | Two slice-1 pilot cards depend on the legacy `rules-v1` path | Atlas | #11627 |
| G13 | Implementation fingerprint covers all of `scripts/atlas/*.py`, so active A1 card work invalidates any freeze | open-model-data with Atlas | #12658 |

## Proposed packet (AC-5)

**Status: proposal for designated approval. It is not authorized.**

**Outcome.** The word-cards driver can run one documented command that
evaluates a frozen `word-card-certification-spec.v2` for the existing
slice 2–6 cohort (236 cards, including 11 of the 40 complete preview cards).
The command writes the private receipt to a host-only path and prints
`certification_summary`. The cohort's holds are then measured by the real
consumer instead of listed by hand. Missing evidence stays a hold. The command
grants no approval and writes nothing to the ledger.

**Owned paths** (each confirmed with `git ls-files`):

- `scripts/atlas/word_card_certification.py`: a CLI over the existing
  `evaluate_certification` and `certification_summary`, following
  `cli-help-standard.md`, with host-only output enforced through the existing
  write guard
- `docs/atlas/word-cards/certification-spec.md`: the command and the
  measured hold codes
- `tests/test_word_card_certification.py`: updates to existing tests only. Any
  new CLI test case needs the CTO's approval first

**Acceptance criteria.**

1. The command refuses a spec whose `frozen` block does not match the current
   implementation, rules or inputs. It refuses a supplied evaluation argument,
   and refuses output paths inside the repository.
2. Run on slices 2–6 once the G8 inputs exist, it produces a receipt whose status is `HELD`. The
   printed summary lists each hold code from the table above that applies,
   and the exporter still refuses every card.
3. Existing certification and exporter tests pass, and Ruff is clean.
4. No change to certification guards, the ledger, schemas, registry files or
   the live A1 child's paths.

**Verify.** Run the command against a frozen spec for slices 2–6, then run
`.venv/bin/python -m pytest tests/test_word_card_certification.py tests/test_export_open_dataset_integrity.py`.

**Review path.** `review-loop` with the resolver pick for code at medium risk
or above, outside the author's family. The certification path is a release
gate.

**Dependencies.**

- G8: the five slice Sources bundles and the `original50_selection` and
  `original50_input` files must be located and match their pins. Without them,
  the command cannot produce even a `HELD` receipt. If the bundles are lost,
  the rebuilt cohort gets new card versions, and the pinned original50 then
  holds (`original50_source_or_version_unresolved`). Recovering from that is a
  new evidence decision, outside this packet.
- G13: the live A1 child's paths (`scripts/atlas/a1_card_*.py`,
  `word_card_meanings.py`, `word_card_sources.py`) must be quiet while the
  spec is frozen.
- The certification contract itself is #12658. Source completeness is #10512.

**Rejected alternative: a preview v2 to v1 converter.** It looks smallest
because it would start from the 40 complete cards. It is rejected on this
evidence:

- 27 of those cards have no identity, and their `candidate-` IDs fail the v1
  `card_id` pattern.
- Preview values lack every assertion-provenance property that v1 requires.
- The preview pin digests live reads (`a1_card_projection.py:1443`), while
  `check_assertion` needs a retained record for each claim
  (`word_card_assertion_check.py:319`).
- The spec v2 batch enum admits only `slice2`–`slice6`
  (`word_card_certification.py:334`).
- It would edit the live child's `a1_card_projection.py`.
- It would add a second cohort before any cohort is certified, which is
  against the owner's cohort-first decision.

A new `slice7` batch for the identity-less complete cards is the right
follow-up after the first certification, not before.
