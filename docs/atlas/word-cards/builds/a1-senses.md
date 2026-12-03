# A1 word-card senses: ULIF, then СУМ-20, then ВТС (#13624)

The A1 selection build (`registry/atlas/a1/selection.json`, 279 cards) now
gives each card a cited Ukrainian sense from the first modern dictionary that
binds to the card's selected identity, or records a specific hold. СУМ-11 is
never a meaning source.

Inputs: product base `d12f80e9c4`, Sources generation `f08e0c616bf2`
(`sources` file SHA-256 `f08e0c616bf28a8bd4e2e9911bf18f26aa2004459be977ff260133b1ac64d560`).

## Rule

1. **ULIF.** Checked ULIF sense units have priority. Earlier ULIF-seeded senses
   also keep priority unless the build adds no ULIF sense units, every earlier
   ULIF seed records a null `literal_gloss_unit` and the basis
   `unaligned source unit; no structured seed`, and the checked ULIF entry
   produces no structured sense witness. A card meeting all of these conditions
   can use a bound modern dictionary partition under rule 2 (#13664).
2. **СУМ-20, its slovnyk.me mirror, then ВТС.** The build probes
   `a1_card_projection.card_values` for `definition_uk` values before choosing
   the sense inventory. It uses those values when ULIF does not keep priority.
   A source-local homonym section qualifies only when it binds to the card's
   VESUM/ULIF identity. The
   first source that binds supplies the card's definitions, each with its exact
   source span. Values must fall inside exactly one bound partition of one row,
   otherwise that source is held (`source_partitions_not_unique`). A partition
   is read under its own row's headword, so a possessive sub-entry such as
   `її` cites its parent pronoun's page. The projection may withhold part of
   what it bound, for example a second bound homonym section that the row's
   stored staged parse (`senses_json`) gives no definitions for, or a staged
   definition that ends at a semicolon and is therefore incomplete
   (`mirror_definition_truncated`). In that case the source is held
   (`source_partially_withheld`), unless every withheld decision places the
   partition with another identity (`unbound_partition`,
   `vts_header_genitive_conflicts_with_bound_entry`). Whole-row and
   first-section fallbacks do not exist.
3. **Holding sense.** The definitions sit on one `unsplit` holding sense
   minted for that bound partition, with an `unresolved`, ambiguous mapping
   (operator decision 2026-09-29: no cross-source sense alignment; schema.md
   §6, §16.3 item 1). The build checks the mint's source, partition locator,
   snapshot and row digest against the partition it binds, and refuses on any
   difference. A card that already had senses from an earlier A1 slice keeps
   them unchanged. The definitions go on its appended holding sense, never on
   one of its earlier senses.
4. **Verify** re-reads every СУМ-20, mirror and ВТС assertion from its
   authenticated served row. It checks the snapshot and the exact span text.

## Allocation (recorded mint)

```bash
.venv/bin/python -m scripts.atlas.word_card_assembly mint-a1-senses \
  --manifest registry/atlas/a1/selection.json \
  --registry registry/atlas/identity/registry.json \
  --register docs/sources/permissions-register.yaml
```

The command mints for two kinds of card:

- **Previously unsensed cards** that the build holds with
  `sense_allocation_missing`. The card's only sense is the holding sense.
- **Cards that already have senses** from an earlier A1 slice. The build
  reports these as `existing_inventory_holding_sense_unallocated`. Their
  earlier senses keep their IDs, order and state. The holding sense is added
  after them, so its order is one more than the number of earlier senses.

The first mint (#13633) started from the merge-base companion and added 111
holding senses, all to previously unsensed cards: СУМ-20 1, СУМ-20 mirror 79
and ВТС 31 (companion digest
`c14441588079e2a4a7befe270bbe62d7687361fdaa54ced09f35ca1a4ec6f40f`). The
second mint added 47 holding senses to the 47 cards with earlier senses:
СУМ-20 mirror 29 and ВТС 18. Of those cards, 46 had one earlier active sense
and `бачити` had two. The new companion digest is
`325496cfc036cf1be039273451e00ab03932202fca9b1c897d7b08b47af42aef`.

The third mint (#13664) adds one mirror-local holding sense each to якщо and
ще. Their ULIF entries replay without structured sense units. The new
definitions are on the two appended senses. The previously selected examples
still belong to the existing ВТС senses, and the holding senses are excluded
from meaning practice. The companion digest is
`1d16a78cdb0cc79891825f1d3778b554fca157724616ff15996121d3e682fab9`.

Each mint appends to `registry/atlas/identity/a1-selection-senses.json`.
Each new ID is checked against
every card, sense, source-record and event ID in the effective identity
registry and the companion. `A1_SENSE_ALLOCATION_SHA256` pins the current
companion. Running the command again mints nothing.

## Result over the 279 selected cards

| Cards citing a sense | Count |
| --- | ---: |
| ULIF (`sense_label`) | 4 |
| СУМ-20 official (`definition_uk`) | 1 |
| СУМ-20 mirror (`definition_uk`) | 110 |
| ВТС (`definition_uk`) | 49 |
| **Total cited** | **164** |

| Specific hold | Count |
| --- | ---: |
| `ulif_structured_sense_absent` (no modern source binds) | 66 |
| `ulif_identity_unresolved` (no modern source binds) | 24 |
| `ulif_proper_name_kind_unbound` (personal names) | 10 |
| `modern_source_unbound` (existing inventory, no source binds) | 9 |
| `ulif_entry_absent` (no modern source binds) | 4 |
| `ulif_seeded_inventory` (structured ULIF seed) | 1 |
| `ulif_label_held` (`ulif_source_label_case_error`) | 1 |
| **Total held** | **115** |

The modern-source reasons for the held cards (one card can list several) are
as follows. СУМ-20 official: `capture_absent` 113. Mirror: `capture_absent` 42,
`source_partition_unresolved` 35, `unbound_partition` 28,
`mirror_definition_unresolved` 14, `source_partially_withheld` 5,
`mirror_definition_truncated` 1 and `source_partitions_not_unique` 1. ВТС:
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
- On `вона` only section II, the pronoun, binds. The СУМ-20 mirror ranks
  first and binds its own pronoun section (`ВОНА́`, row 20332
  `[article_text:401:2321]`; its currency-noun section `ВО́НА` stays unbound),
  so the card cites the mirror and ВТС is not reached.

Five of the 51 cite the СУМ-20 mirror (вона, той, без, або, птах) and two cite
ULIF. The other 44 are held.

For ферма, бак and кувати, both homonym sections of the mirror article bind
to the card's one VESUM identity. The row's stored staged parse
(`senses_json`) covers only the first homonym (ФЕ́РМА¹, БАК¹, КУВА́ТИ¹), so
the projection finds no definitions for the second
(`mirror_definition_unresolved`). Those cards are held
(`source_partially_withheld`) rather than shown one homonym.

W-025 на is held for a different reason. Mirror row 57403 has four sections:
НА¹ (preposition), НА² (particle) and НА³, НА⁴ (interjections). Only НА¹ binds
to the card's identity; the other three are `unbound_partition`. In two places
inside НА¹ the dictionary text gives a sense, then a semicolon, then a
subordinate sense marked `//`. The row's stored staged parse (`senses_json`)
ends each of those two definitions at the semicolon. The projection finds
them in the article (`a1_card_projection.mirror_definitions`), sees the
closing semicolon and withholds them as incomplete
(`mirror_definition_truncated` at `[article_text:125:160]` and
`[article_text:956:1008]`). The dictionary text itself is complete. The card
is held (`source_partially_withheld`) rather than shown part of НА¹. Its ВТС
article is `source_partition_unresolved`.

Witness W-032 `під` (ВТС row 9787) has a noun section I («Низинне місце;
западина.») and a preposition section II. It is held. The mirror's section I
is `unbound_partition` and its section II is `mirror_definition_unresolved`,
so no section I text reaches the card. W-097 `коса` (row 5755, four sections
whose headers II–IV print no headword) is held as
`source_partition_unresolved`.

| W | word | ВТС row | sections | cited source | hold | ВТС reason (when reached) |
| --- | --- | ---: | ---: | --- | --- | --- |
| W-004 | вона | 1018 | 2 | sum20_slovnyk_mirror | — | — |
| W-017 | той | 11707 | 2 | sum20_slovnyk_mirror | — | — |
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
  --register docs/sources/permissions-register.yaml \
  --judgments registry/atlas/judgments/a1.json --output "$TMPDIR/a1-build"
.venv/bin/python -m scripts.atlas.word_card_assembly verify \
  --manifest registry/atlas/a1/selection.json \
  --registry registry/atlas/identity/registry.json \
  --register docs/sources/permissions-register.yaml \
  --judgments registry/atlas/judgments/a1.json --output "$TMPDIR/a1-build"
```

The #13664 build with committed judgments produces 279 cards and 6,860
assertions under
`a1-selection-assembly.v2@sha256:7ee56df5b96067bfa76d983c8714f3c877c490fb8a6342ebc8669c89d0d2e78a`.
The same judged inputs on the #13660 baseline produced 6,852 assertions.
The eight new assertions are one definition span from mirror row 162703
for якщо and seven from row 161765 for ще. The verifier re-read all 6,860
locators and matched all 279 rebuilt cards and their build records to the
written output. The other 277 cards match the baseline apart from the
build block and the version in `identity.decided_by`.

The #13660 baseline without judgments produced 279 cards and 6,568 assertions with build ID
`a1-selection-assembly.v1@sha256:a1e7175a2979dd8568d0b8d8d7571df1d179b9aea56155883cfa157f22bfac20`.
`verify` passes. It re-reads all 6,568 locators with 0 errors, rebuilds the
cards and finds them byte-identical to the written output. Two separate builds
produce identical SHA-256 digests:

- `build-manifest.json`: `a61aba0cc5f470afe9b48bdb31a60439d4f64848122a727573d16fb30b644719`
- `decision-queue.json`: `66040c82e040facd2fb54a05e5b7e1925a17baeaf730d4bdfab65b9bb1e78957`
- `ledger.json`: `aacb3ff4b50b8e003c7d4f0fea244af3e27ac9b6440192681b0f9fbfb87aa9d6`
- cards (concatenated in file-name order): `f026624b47befde8300b2d327773d7bb2ce3d9e3c8c0f5ce453eed25de8275c6`

**ULIF slot forms (#13660).** Each card with a bound ULIF entry also carries
that entry's stressed slot forms beside the VESUM slots. The pilot's
authentication, entry and slot holds apply. Every card is accounted for:

- **146 cards** carry 1,716 ULIF slot assertions.
- **56 cards** have a bound, authenticated entry with no inflected slot.
- **28 cards** hold the whole ULIF paradigm as `forms_unauthenticated`
  (all `stale_source_snapshot`).
- **49 cards** bind no ULIF entry and hold the paradigm with the reason:
  `ulif_identity_unresolved` 34, `ulif_proper_name_kind_unbound` 10 and
  `ulif_entry_absent` 5.

Within emitted entries, 431 slots are held: `preposition_bound` 284,
`asterisk_marked` 143 and `unmapped_label` 4. `verify` checks that each
card's ULIF slots and slot holds are exactly those of its re-derived bound
entry. Nothing outside the ULIF paradigm assertions and paradigm ledger
entries differs from the 4,852-assertion build.

Compared with the build before the second mint, only the 47 newly allocated
cards change, apart from the build block every card carries. Each keeps its
earlier senses and assertions and gains one holding sense with 117
`definition_uk` assertions in total.

## Remaining holds

All 115 holds come from the sources or from the ULIF-first rule.

- **113 cards: no modern dictionary section binds fully** in this generation.
  These are `ulif_structured_sense_absent` 66, `ulif_identity_unresolved` 24,
  `ulif_proper_name_kind_unbound` 10, `modern_source_unbound` 9 and
  `ulif_entry_absent` 4. Their per-source reasons are listed above.
- **Україна keeps its ULIF-seeded inventory** (`ulif_seeded_inventory`).
  Its ULIF entry yields a structured proper-name label. The assembler probes
  later sources and keeps the ULIF disposition.
- **1 card has its ULIF label held** (`ulif_label_held`: Київ,
  `ulif_source_label_case_error`).
