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
   otherwise that source is held (`source_partitions_not_unique`). Whole-row
   and first-section fallbacks do not exist.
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

It minted 114 holding senses: СУМ-20 1, СУМ-20 mirror 84 and ВТС 29. The new
companion digest is
`8bb4a43588bc3c5bebec12f3d54a6665a9b71955cfc203277107860d9fa09322`, and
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
| СУМ-20 mirror (`definition_uk`) | 84 |
| ВТС (`definition_uk`) | 29 |
| **Total cited** | **118** |

| Specific hold | Count |
| --- | ---: |
| `ulif_structured_sense_absent` (no modern source binds) | 65 |
| `existing_inventory_holding_sense_unallocated` (a modern source binds; the card's earlier inventory has no holding sense) | 48 |
| `ulif_identity_unresolved` (no modern source binds) | 21 |
| `ulif_proper_name_kind_unbound` (personal names) | 10 |
| `modern_source_unbound` (existing inventory, no source binds) | 8 |
| `ulif_entry_absent` (no modern source binds) | 5 |
| `ulif_seeded_inventory` (existing ULIF-seeded senses) | 3 |
| `ulif_label_held` (`ulif_source_label_case_error`) | 1 |
| **Total held** | **161** |

The modern-source reasons for the held cards (one card can list several) are
as follows. СУМ-20 official: `capture_absent` 157. Mirror: `capture_absent` 53,
`source_partition_unresolved` 36, `unbound_partition` 32,
`mirror_definition_unresolved` 11 and `source_partitions_not_unique` 2. ВТС:
`source_partition_unresolved` 56, `unbound_partition` 35 and
`ВТС not captured` 18. These counts are in `report.json`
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

Seven of the 51 cite the СУМ-20 mirror and two cite ULIF.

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
| W-025 | на | 6938 | 4 | sum20_slovnyk_mirror | — | — |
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
| W-131 | ферма | 12152 | 2 | sum20_slovnyk_mirror | — | — |
| W-138 | сім'я | 259090 | 2 | ulif | — | — |
| W-145 | бак | 19906 | 2 | sum20_slovnyk_mirror | — | — |
| W-148 | бук | 491 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-151 | кава | 4779 | 3 | — | modern_source_unbound | source_partition_unresolved |
| W-154 | коло | 5418 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-161 | птах | 105995 | 2 | sum20_slovnyk_mirror | — | — |
| W-163 | де | 1904 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-164 | що | 12867 | 3 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-178 | рись | 110521 | 2 | — | ulif_identity_unresolved | source_partition_unresolved |
| W-181 | свято | 10603 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-182 | зв'язок | 190156 | 2 | — | ulif_identity_unresolved | unbound_partition |
| W-185 | кувати | 5921 | 2 | sum20_slovnyk_mirror | — | — |
| W-210 | мати | 6523 | 2 | — | ulif_structured_sense_absent | source_partition_unresolved |
| W-225 | стіл | 11326 | 2 | — | existing_inventory_holding_sense_unallocated | — |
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

The build produces 279 cards and 4,785 assertions with build id
`a1-selection-assembly.v1@sha256:6c30b1b1395008e655193ac74ff6154f63427924b3ac7e1ae9e85038106dc388`.
`verify` passes. It re-reads all 4,785 locators with 0 errors, rebuilds the
cards and finds them byte-identical to the written output. Two separate builds
produce identical SHA-256 digests:

- `build-manifest.json`: `0277f1ae9a5cf05a2c0d2f67e8de18f097731a705e2b76d426896e54006e938b`
- `decision-queue.json`: `084c87b047ca6e7251e5ad8e503702ad6c0c193d0771c28e81db10ac13f06bdb`
- `ledger.json`: `ff8f1b07f3c4b9629694e137780a472f24ea5ac3a9c5df8dfd6ff95107ef5822`
- cards (concatenated in file-name order): `b0d7e0ea3e7352eeaa01df0792321e55abf8130feddc7f3c2eda0238213e14f2`

## Remaining holds

The 48 `existing_inventory_holding_sense_unallocated` cards already had sense
IDs from earlier A1 slices, mostly seeded from ВТС sense units. A modern source
binds for each of them. Attaching the definitions needs one more appended
holding sense per card from the same mint command, which this change does not
allocate. The other 113 holds have no binding source partition in this
generation.
