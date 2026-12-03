# A1 word-card senses: ULIF, then СУМ-20, then ВТС (#13624)

The A1 selection build (`registry/atlas/a1/selection.json`, 279 cards) now
gives each card a cited Ukrainian sense from the first modern dictionary that
binds to the card's selected identity, or records a specific hold. СУМ-11 is
never a meaning source.

Inputs: product base `d12f80e9c4`, Sources generation `f08e0c616bf2`
(`sources` file SHA-256 `f08e0c616bf28a8bd4e2e9911bf18f26aa2004459be977ff260133b1ac64d560`).

## Rule

1. **ULIF.** A card whose checked ULIF entry has structured sense units keeps
   them as active senses with `sense_label` assertions (unchanged), and so does
   a card whose existing inventory was seeded from ULIF.
2. **СУМ-20, its slovnyk.me mirror, then ВТС.** Otherwise the build asks
   `a1_card_projection.card_values` for `definition_uk` values. Its partition
   reader and correspondence rules are unchanged: a source-local homonym
   section is used only when it binds to the card's VESUM/ULIF identity. The
   first source that binds supplies the card's definitions, each with its exact
   source span. Values must fall inside exactly one bound partition of one row,
   otherwise that source is held (`source_partitions_not_unique`). A partition
   is read under its own row's headword, so a possessive sub-entry such as
   `її` cites its parent pronoun's page. The projection may withhold part of
   what it bound, for example a second bound homonym section without
   definitions, or a truncated sense. In that case the source is held
   (`source_partially_withheld`), unless every withheld decision places the
   partition with another identity (`unbound_partition`,
   `vts_header_genitive_conflicts_with_bound_entry`). Whole-row and
   first-section fallbacks do not exist.
3. **Holding sense.** The definitions sit on one `unsplit` holding sense
   minted for that bound partition, with an `unresolved`, ambiguous mapping
   (operator decision 2026-09-29: no cross-source sense alignment; schema.md
   §6, §16.3 item 1). The build checks the mint's source, partition locator,
   snapshot and row digest against the partition it binds, and refuses on any
   difference.
4. **Verify** re-reads every СУМ-20, mirror and ВТС assertion from its
   authenticated served row. It checks the snapshot and the exact span text.

## Allocation (recorded mint)

```bash
.venv/bin/python -m scripts.atlas.word_card_assembly mint-a1-senses \
  --manifest registry/atlas/a1/selection.json \
  --registry registry/atlas/identity/registry.json \
  --register docs/sources/permissions-register.yaml
```

Starting from the merge-base companion, it minted 111 holding senses: СУМ-20 1,
СУМ-20 mirror 79 and ВТС 31. The new companion digest is
`c14441588079e2a4a7befe270bbe62d7687361fdaa54ced09f35ca1a4ec6f40f`, and
`A1_SENSE_ALLOCATION_SHA256` now pins it. The change only appends to
`registry/atlas/identity/a1-selection-senses.json`, and `git diff` shows no
removed line. Each new ID is checked against every card, sense, source-record
and event ID in the effective identity registry and the companion. Mints are
limited to previously unsensed cards that the build holds with
`sense_allocation_missing`. Running the command again mints nothing.

## Result over the 279 selected cards

| Cards citing a sense | Count |
| --- | ---: |
| ULIF (`sense_label`) | 4 |
| СУМ-20 official (`definition_uk`) | 1 |
| СУМ-20 mirror (`definition_uk`) | 79 |
| ВТС (`definition_uk`) | 31 |
| **Total cited** | **115** |

| Specific hold | Count |
| --- | ---: |
| `ulif_structured_sense_absent` (no modern source binds) | 66 |
| `existing_inventory_holding_sense_unallocated` (a modern source binds; the card's earlier inventory has no holding sense) | 47 |
| `ulif_identity_unresolved` (no modern source binds) | 24 |
| `ulif_proper_name_kind_unbound` (personal names) | 10 |
| `modern_source_unbound` (existing inventory, no source binds) | 9 |
| `ulif_entry_absent` (no modern source binds) | 4 |
| `ulif_seeded_inventory` (existing ULIF-seeded senses) | 3 |
| `ulif_label_held` (`ulif_source_label_case_error`) | 1 |
| **Total held** | **164** |

The modern-source reasons for the held cards (one card can list several) are
as follows. СУМ-20 official: `capture_absent` 160. Mirror: `capture_absent` 53,
`source_partition_unresolved` 36, `unbound_partition` 32,
`mirror_definition_unresolved` 15, `source_partially_withheld` 6,
`mirror_definition_truncated` 2 and `source_partitions_not_unique` 1. ВТС:
`source_partition_unresolved` 61, `unbound_partition` 35 and
`ВТС not captured` 17. These counts are in `report.json`
(`sense_inventory.uncited_modern_source_reasons`).

## The 51 Roman-marked ВТС articles

Among the selected cards, 51 have an authenticated ВТС article with at least two
sequential printed Roman sections, ignoring numerals inside a `див.`/`те саме,
що` reference. This matches the scoping census. **No ВТС assertion is attached
on any of them.** On 48 the existing partition reader refuses the article
(`source_partition_unresolved`). On the remaining three the reader splits the
article, with the following outcomes:

- On `зв'язок` and `дякувати` neither section binds (`unbound_partition`).
- On `вона` only section II, the pronoun, binds. The card already has a
  СУМ-20 mirror source that ranks first, and its existing inventory has no
  holding sense, so the card is held.

Three of the 51 cite the СУМ-20 mirror and two cite ULIF. The mirror binds
both homonym sections of ферма, бак, кувати and на for the card's one VESUM
identity but parses definitions for only one of them, so those cards are held
(`source_partially_withheld`) rather than shown one homonym.

Witness W-032 `під` (ВТС row 9787) has a noun section I («Низинне місце;
западина.») and a preposition section II. It is held. The mirror's section I
is `unbound_partition` and its section II is `mirror_definition_unresolved`,
so no section I text reaches the card. W-097 `коса` (row 5755, four sections
whose headers II–IV print no headword) is held as
`source_partition_unresolved`.

| W | word | ВТС row | sections | cited source | hold | ВТС reason (when reached) |
| --- | --- | ---: | ---: | --- | --- | --- |
| W-004 | вона | 1018 | 2 | — | existing_inventory_holding_sense_unallocated | — |
| W-017 | той | 11707 | 2 | — | existing_inventory_holding_sense_unallocated | — |
| W-018 | у | 11912 | 3 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-019 | в | 558 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-021 | з | 3237 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-025 | на | 6938 | 4 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-026 | до | 2199 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-030 | без | 21345 | 2 | sum20_slovnyk_mirror | — | — |
| W-031 | за | 3238 | 3 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-032 | під | 9787 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-038 | перед | 8355 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-048 | о | 7630 | 3 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-050 | і | 12996 | 4 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-051 | й | 4744 | 3 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-052 | та | 11485 | 3 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-053 | а | 1 | 5 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-054 | але | 112 | 3 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-055 | бо | 413 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-056 | або | 9 | 2 | sum20_slovnyk_mirror | — | — |
| W-058 | щоб | 12868 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-059 | щоби | 142299 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-062 | ні | 7592 | 2 | — | modern_source_unbound | source_partition_unresolved |
| W-063 | же | 3096 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-064 | ж | 181455 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-070 | лише | 67296 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-071 | лиш | 67272 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-073 | саме | 10531 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-097 | коса | 5755 | 4 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-122 | яма | 12951 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-131 | ферма | 12152 | 2 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-138 | сім'я | 259090 | 2 | ulif | — | — |
| W-145 | бак | 19906 | 2 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-148 | бук | 491 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-151 | кава | 4779 | 3 | — | modern_source_unbound | source_partition_unresolved |
| W-154 | коло | 5418 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-161 | птах | 105995 | 2 | sum20_slovnyk_mirror | — | — |
| W-163 | де | 1904 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-164 | що | 12867 | 3 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-178 | рись | 110521 | 2 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-181 | свято | 10603 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-182 | зв'язок | 190156 | 2 | — | ulif_identity_unresolved | unbound_partition |
| W-185 | кувати | 5921 | 2 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-210 | мати | 6523 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-225 | стіл | 11326 | 2 | — | modern_source_unbound | source_partition_unresolved |
| W-250 | сон | 10951 | 4 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-254 | диван | 2071 | 3 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-264 | дякувати | 2702 | 2 | — | ulif_identity_unresolved | unbound_partition |
| W-268 | ласка | 6099 | 2 | ulif | — | — |
| W-279 | як | 12932 | 4 | — | modern_source_unbound | source_partition_unresolved |
| W-280 | жаль | 3060 | 2 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-286 | це | 12471 | 2 | — | ulif_identity_unresolved | source_partition_unresolved |

## Replay

These commands are run with the pinned inputs above (see
[`a1-w5-parity.md`](a1-w5-parity.md#reproduce) for the full recipe):

```bash
.venv/bin/python -m scripts.atlas.word_card_assembly build \
  --manifest registry/atlas/a1/selection.json \
  --registry registry/atlas/identity/registry.json \
  --register docs/sources/permissions-register.yaml --output "$TMPDIR/a1-build"
.venv/bin/python -m scripts.atlas.word_card_assembly verify \
  --manifest registry/atlas/a1/selection.json \
  --registry registry/atlas/identity/registry.json \
  --register docs/sources/permissions-register.yaml --output "$TMPDIR/a1-build"
```

The build produces 279 cards and 4,735 assertions with build id
`a1-selection-assembly.v1@sha256:90bc2192c00478d976cf4ac229ff3521aaf23f6ef371212405e8d85ffc9c0b0e`.
`verify` passes. It re-reads all 4,735 locators with 0 errors, rebuilds the
cards and finds them byte-identical to the written output. Two separate builds
produce identical SHA-256 digests:

- `build-manifest.json`: `285000fd60c3430f1d48305faf2bcda36ebcd85cfd22a73822240bae23ff9e1b`
- `decision-queue.json`: `8e6f5cc06debaf7b15390098e21dcbb957cefe2b03d0e50c7777987680b48007`
- `ledger.json`: `9ce0a5317e065a8e716faee102fe304abe615640b1f91c63f84e6a6b4578d030`
- cards (concatenated in file-name order): `b88227f694f982fc67dc3ad4b3fcfd6537e8f621a654463c02899b3c1be9c7d8`

## Remaining holds

The 47 `existing_inventory_holding_sense_unallocated` cards already had sense
IDs from earlier A1 slices, mostly seeded from ВТС sense units. A modern source
binds for each of them. Attaching the definitions needs one more appended
holding sense per card from the same mint command, which this change does not
allocate. The other 117 holds have no fully bound source partition in this
generation.
