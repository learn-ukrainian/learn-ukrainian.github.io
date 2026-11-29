# A1 source-completeness ledger

The 2,144 frozen A1 vocabulary rows and 854 projection targets reconcile at
`53278ef1fcb9a5af4b5c65a37dd14dad2beb4dd6`. The source manifest returned exit
`2` (`INCOMPLETE_DIAGNOSTIC`). All 20 requirements are `UNPARTITIONED`,
and the original 123-case membership remains unknown. This diagnostic
does not satisfy [#10512] AC-01 through AC-05, clear sources, or establish
Phase 1 exit. The 854 targets include preview candidates. Certification and
export require [certified word-card assertions](../../../schemas/word-card-v1.schema.json).

## Evidence blocking the cohort

| A1 targets affected | Evidence needed | Owner and dependency |
| --- | --- | --- |
| 854 of 854, tied | Approved ULIF + VESUM union membership with ordered source indexes, authenticated editions/ranges, homonym and sense identities, and links to the A1 target frame. | Open-model-data for the union and ledger, curriculum-upgrade for ULIF acquisition coordination. [#10512], [#9401], [#8400], [#8428]. |
| 854 of 854, tied | Source-to-consumer reconciliation on that frame. It must bind authentic custody, usable fields, independently adjudicated examples and admission to the consuming version. The current receipt supplies no indexed range or stage partitions. | Open-model-data for source accounting, Atlas/Practice for consumer evidence, Sources-qualified reviewers for examples. [#10512], [#9401], [#8579]. |
| Unknown overlap | The original 123 legacy members, their original consumer version, and exact ULIF/VESUM links. The issue retains all 123 obligations. | Open-model-data and Atlas/Practice. [#9401], [#8337]. |

The two counts apply the cohort rules to the same 854 distinct targets,
as measured below. Ranking individual source gaps requires
the missing target-to-unit links and applicable fields. The projection
binds 724 targets to one VESUM entry ID at selection time, and 130 have
no prebound VESUM entry ID. The latter count identifies selection work
without establishing source absence or excluding a ULIF identity.

## Reproduction and independent checks

The working directory was the `turn-cards-1-ledger-sol` dispatch checkout,
at the Git revision above. The task's private `run-manifest-worktree.log` retains
the literal cwd, expanded command and exit code. The command used
`cohort_python` for the prescribed interpreter.

```bash
artifacts="$LU_TASKS_DIR/turn-cards-1-ledger-sol.artifacts"
TMPDIR="$artifacts" "$cohort_python" -m scripts.projects.open_model_data.source_completeness_manifest \
  --requirements "$artifacts/requirements.json" \
  --source-manifest "$artifacts/source-manifest.json" \
  --stage-evidence "$artifacts/stage-evidence.json" \
  --lexical-universe "$artifacts/lexical-universe.json" \
  --legacy-membership "$artifacts/legacy-membership.json" \
  --puls-entries "$artifacts/entries.jsonl" \
  --output-dir "$artifacts/manifest-worktree"
```

The run at `2026-11-29T14:13:21Z` bound the
[requirements matrix](../../../registry/atlas/source-completeness/required-source-matrix.md)
and its [manifest contract](../../../registry/atlas/source-completeness/manifest-contract.md).
The requirements input transcribes the 20 matrix entries and applicable roles
with Atlas, Practice and dataset as the consumer projections. The fields and
consumers are diagnostic scope declarations pending authority review.
No ordered, independently indexed required range or exact stage evidence could
be supplied. The contract represents this with an empty range list and empty
stage records. It preserves the lexical and legacy memberships as `UNKNOWN`
with null counts. The optional PULS export supplies real census input.
Its exact-key observations have null coverage for every required source.
The producer's 263 gap records count field and membership diagnostics.
They do not count missing units or cards.

| File | SHA-256 |
| --- | --- |
| `required-source-matrix.md` | `66b01518921683598726bf148fb43cf11875a9d45726012bd8fdc2c1be545295` |
| `manifest-contract.md` | `9da8eaeee2228b436bcd90b82d3c03ed569dcfab37146c061453131721024365` |
| `a1-v1-inventory.json` | `4cbcb769f0e8379d43a2cd86e48ef353e2328e0b5a895b410f540547cc409a59` |
| `requirements.json` | `e1554dc33b1267412b683d2cce905469af6ef40f3b0fba6a042cacededfed134` |
| `source-manifest.json` | `fb741b2e847e27abd3bb922bf40f2491ed5865029d969acff32fbed308493a48` |
| `stage-evidence.json` | `b47fddc91713560242845424be8f432c944fe6b0bdf1beed1c9a11a3248a76f7` |
| `lexical-universe.json` | `290549ee1f00aba67341604673ebfde48bd6157622af6d0fa59a6b087342bd5e` |
| `legacy-membership.json` | `3628beac16d6a8a579b91be969c5cd86a362f482ad86fa26a6343b75fdd2cea7` |
| `entries.jsonl` | `1cc3e150a5cdf2aa38ee6f07b49338f8675427e92a8dd2f40c8f6b9dc2ee2875` |
| `manifest-worktree/manifest-receipt.json` | `d7703b4266f97cce4396a13abe1124de9a89a76daa7219a4c30a30d047ca424d` |
| `manifest-worktree/puls-census.json` | `414a4a996e2655bbd2a01a62f8f7a4831f129d43904c6a99246dbdaf985787f4` |
| `entries.source-rows.jsonl` | `847578961b37ecf32e103c3c7b9791a687b0b2526a9c7a8bd070f940c3b46387` |
| `acquisition-receipt.json` | `e981323882eaaf18f67bec978e855c0854fbf9c275341729bcba813910ab29bb` |
| `target-ids.json` | `2e09555e4195db3432a69702c6815e5a5e778850d972351d2dc430907afc86f5` |

The [source admission record](../../sources/admissions/2026-10-17-vts-sum20-source-admission.md)
documents the VTS and SUM-20 source roles. Their article and sense counts
below are local observations.

Run the retained `assemble-inputs.py` with the task artifacts directory
as its argument to reproduce the five required envelopes. The retained
`measure-cohort.py` reads the tracked inventory and frozen Git blobs.
It counts the rows in the inventory with `len(inventory["rows"])`, then
independently parses the 55 original YAML blobs with `yaml.safe_load` after
checking each blob's SHA-256 against `freeze.files`. Both methods counted
2,144. The script calls `a1_card_projection.population` and
`add_pilot_candidates` using the tracked word evidence and a read-only
VESUM connection. It measures target selection only. It found 845 base targets
plus nine pilot additions, and conserved 1,681 linked and 463 unmapped rows.

```bash
PYTHONPATH=. "$cohort_python" "$artifacts/measure-cohort.py"
jq -n --slurpfile ids "$artifacts/target-ids.json" \
  --slurpfile r "$artifacts/manifest-worktree/manifest-receipt.json" '
  ($ids[0] | unique | length) as $targets
  | {targets: $targets,
     targets_awaiting_union_freeze: (if $r[0].lexical_member_count == null then $targets else null end),
     targets_awaiting_stage_reconciliation: (if ($r[0].stage_counts | length) == 0 then $targets else null end)}'
```

PULS has a separate acquisition receipt for 10,361 rows on 208 captured pages.
The receipt's export SHA-256 matches `entries.jsonl`. Without reading the
producer output, `wc` and `jq` both counted 10,361 sidecar rows, with 10,361
distinct page/row coordinates. A separate byte comparison verified that
its original parser IDs and the export IDs agree in order, including
repetitions. The projection census also counted 10,361 rows, including
970 at A1. The local `puls_cefr` table contains 5,939 rows. It has no verified
one-to-one reconciliation to the retained export. These observations bound
the checked files and their row counts. Published source extent, lexical
coverage, exact raw page bytes and source-to-card bindings remain unproved.

```bash
cd "$artifacts"
wc -l < entries.source-rows.jsonl
jq -sc '{rows:length, coordinates:(unique_by([.page,.row])|length),
         pages:(map(.page)|unique|length)}' entries.source-rows.jsonl
cmp <(jq -r .original_parser_id entries.source-rows.jsonl) <(jq -r .id entries.jsonl)
jq -sc 'group_by(.level)|map({level:.[0].level,rows:length})' entries.jsonl
```

## Stage ledger

The frozen diagnostic returned `UNPARTITIONED` (`U`) and null range-state
counts for every row. The later SRC-PRAVOPYS entries cite stage evidence
for the pinned edition. The range states are `verified-complete`, `missing`, `corrupt`,
`quarantined`, and `genuinely_absent`. Those labels require ordered
membership and unit-level evidence. The table records missing proof
and observations that a later finite partition must reconcile. Local parser
failures, OCR defects and crawl `not_found` records retain their local
meaning. They establish neither an extent nor dictionary absence.

`R` means the manifest receipt with SHA-256 above. `DB` means read-only
`SELECT count(*) FROM <table>` on the matrix's discovery store, with the
matrix's selector where named. The measured counts are in `measure-cohort.log`.
`PULS` means the three retained acquisition files and the independent
sidecar count above. `Registry` means tracked repository data at the measured
revision. For each row the dependency column identifies where the remaining
evidence belongs. The open-model-data lane owns the complete ledger.

| Requirement | Stage | State | Observed evidence and remaining proof | Owner | Dependency | Open #10512 criteria |
| --- | --- | --- | --- | --- | --- | --- |
| SRC-ULIF | acquisition | U | R. No independently bounded register or checked homonym inventory. Keep checked register and unchecked extension separate. | open-model-data. ULIF acquisition and legacy cleanup: curriculum-upgrade | [#8400], [#8428], [#9401], [#8579] | AC-01, AC-02, AC-03, AC-04 |
| SRC-ULIF | raw_custody | U | R. Raw-cache discovery locator exists. Exact raw bytes and snapshot lineage per required source entry remain unresolved. | open-model-data. ULIF acquisition and legacy cleanup: curriculum-upgrade | [#8400], [#8428], [#9401], [#8579] | AC-02, AC-03, AC-04 |
| SRC-ULIF | parsing | U | DB. 269,269 entries, 336,396 sections, and 59 form failure rows. Reconcile failed parses and verify spacing repair applicability. | open-model-data. ULIF acquisition and legacy cleanup: curriculum-upgrade | [#8400], [#8428], [#9401], [#8579] | AC-02, AC-03, AC-04 |
| SRC-ULIF | admission | U | Entry, form and relation evidence still needs exact subject and sense bindings with review. | open-model-data. ULIF acquisition and legacy cleanup: curriculum-upgrade | [#8400], [#8428], [#9401], [#8579] | AC-02, AC-03, AC-04 |
| SRC-ULIF | consumer | U | No versioned Atlas/Practice/dataset unit crosswalk for the required register. | open-model-data. ULIF acquisition and legacy cleanup: curriculum-upgrade | [#8400], [#8428], [#9401], [#8579] | AC-02, AC-04 |
| SRC-VESUM | acquisition | U | Registry source lock pins v6.8.0, and the installed canonical digest matches the lock. Required ordered source-form scope remains unindexed. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-VESUM | raw_custody | U | R. Exact release bytes and ordered unit-to-byte custody were not supplied. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-VESUM | parsing | U | DB. 6,970,759 installed forms match the lock's expected count. There are 543,484 marker rows. Per-unit replay remains open. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-VESUM | admission | U | Projection selection has a VESUM ID for 724 targets. Exact entry-level admission and provenance remain open. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-VESUM | consumer | U | No ordered Atlas/Practice/dataset bindings for the VESUM obligations. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-SUM20 | acquisition | U | DB. 2,355 outcomes include 2,282 ok, 72 not_found and one transient error. Official published extent is unknown. | open-model-data. Atlas for presentation | [#8579], [#9401], [#8791] | AC-01, AC-02, AC-03, AC-04 |
| SRC-SUM20 | raw_custody | U | R. Official captures, mirror material and their lineages need separate exact-byte accounting. | open-model-data. Atlas for presentation | [#8579], [#9401], [#8791] | AC-02, AC-03, AC-04 |
| SRC-SUM20 | parsing | U | DB. 2,380 articles, 3,006 senses and 6,069 citations. Reconcile published range, stress, source role and applicable gaps. | open-model-data. Atlas for presentation | [#8579], [#9401], [#8791] | AC-02, AC-03, AC-04 |
| SRC-SUM20 | admission | U | No complete reviewed official or mirror assertion-to-sense census. | open-model-data. Atlas for presentation | [#8579], [#9401], [#8791] | AC-02, AC-03, AC-04 |
| SRC-SUM20 | consumer | U | No consumer reconciliation for definitions, stress, examples and provenance. | open-model-data. Atlas for presentation | [#8579], [#9401], [#8791] | AC-02, AC-04 |
| SRC-VTS | acquisition | U | DB. 140,918 rows with dictionary_slug='vts'. Edition and independently indexed article range are unresolved. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-VTS | raw_custody | U | R. Prove authentic capture bytes, completeness and origin for each required article. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-VTS | parsing | U | The local article count leaves numbered senses, citations and applicable stress retention unproved. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-VTS | admission | U | The existing source admission covers a source role. Per-card sense or field admission still requires reviewed receipts. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-VTS | consumer | U | No exact consumer proof for each article/sense, including the reported display stress loss. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-04 |
| SRC-GRAC | acquisition | U | R. Required corpus version, query set and filters lack an index. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-GRAC | raw_custody | U | R. Retained query results with exact source locators and denominator are unresolved. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-GRAC | parsing | U | No ordered concordance and frequency reconciliation by period, genre or region where applicable. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-GRAC | admission | U | Examples and collocations need independently adjudicated source spans, senses and context. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-GRAC | consumer | U | No versioned consumer-to-concordance crosswalk. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-LITERARY | acquisition | U | R. Required works, editions and passage inventory are unresolved. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-LITERARY | raw_custody | U | R. Authenticate exact retained work/passage bytes and publication witnesses. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-LITERARY | parsing | U | DB. 137,723 literary rows. Reconcile passage boundaries and applicable work dates independently. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-LITERARY | admission | U | No independently reviewed A1 quotation/sense census with authentic work metadata. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-LITERARY | consumer | U | No consumer reconciliation for passages, provenance and affected dates. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-04 |
| SRC-TEXTBOOK | acquisition | U | Registry source inventory and DB. 54,127 textbook rows and 40,151 section rows. Required editions and ordered passages remain unindexed. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-TEXTBOOK | raw_custody | U | R. Bind originals to the ordered passages and exact raw bytes. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-TEXTBOOK | parsing | U | DB counts measure local records. Verify book, page and passage lineage and usable quotation extraction. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-TEXTBOOK | admission | U | No independently adjudicated A1 evidence census for examples, selection and constructions. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-TEXTBOOK | consumer | U | No consumer unit reconciliation against approved book passages. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-PRAVOPYS | acquisition | verified-complete | Authorized 2019 edition, ISBN 978-966-00-1728-3. Pinned ULIF bytes and independently read contents establish 168 numbered paragraphs and their start pages. [Census evidence][pravopys-census]. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-PRAVOPYS | raw_custody | verified-complete | Exact 392-page ULIF PDF retrieved on 2026-11-29, SHA-256 matched the provenance row and pin. The copy is retained in the task artifacts. [PDF receipt][pravopys-census]. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-PRAVOPYS | parsing | U | 168 paragraph numbers, page ranges and text digests and all 44 body sections reparse. Two metadata defects remain. The stored § 162 title loses its ellipsis and section 18 stores the stress mark as U+F0A2. [Comparison][pravopys-census]. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-PRAVOPYS | admission | verified-complete | The [168-paragraph spelling census][pravopys-census] resolves the applicability of all 168 rules for word-card spelling. The independent Ukrainian review approved it at `3ad31070649d3772b694ea114c44d28ffaa77903`. [Review evidence](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/13460#issuecomment-7259790942). | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-PRAVOPYS | consumer | U | Projector consumer binding: bind each card spelling assertion to its governing § and make Правопис the spelling authority in the A1 projector and assertion checker, with ULIF/VESUM as form and morphology witnesses. Dispatch only after turn-a1-2-cards-neon ([PR #13457](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/13457)) lands, because this touches that packet's paths and the certification freeze fingerprint. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-ANTONENKO | acquisition | U | R. Required edition and full-book discussion/passage boundaries remain unresolved. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-ANTONENKO | raw_custody | U | R. Authenticate full-book bytes and passage locators. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-ANTONENKO | parsing | U | DB. 342 style-guide rows and 169 matching textbook chunks. Reconcile structured discussions and full-book prose. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-ANTONENKO | admission | U | No independently verified direction, sense and register map. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-ANTONENKO | consumer | U | No consumer crosswalk for each approved passage or correction. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-KARAVANSKY | acquisition | U | R. Identify required titles and editions with separate ordered entry inventories. | open-model-data | [#8791], [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-KARAVANSKY | raw_custody | U | R. Authenticate captures per book and source role. | open-model-data | [#8791], [#9401] | AC-02, AC-03, AC-04 |
| SRC-KARAVANSKY | parsing | U | No reviewed per-book sense/passage inventory. | open-model-data | [#8791], [#9401] | AC-02, AC-03, AC-04 |
| SRC-KARAVANSKY | admission | U | No source-scoped usage or correction admission census. | open-model-data | [#8791], [#9401] | AC-02, AC-03, AC-04 |
| SRC-KARAVANSKY | consumer | U | Atlas discovery lineage supplies consumer locators. Exact book/entry bindings remain unresolved. | open-model-data | [#8791], [#9401] | AC-02, AC-04 |
| SRC-UAGEC | acquisition | U | DB. 8,937 local correction rows. Required upstream release and original document/span extent are unresolved. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-UAGEC | raw_custody | U | R. Bind the upstream annotation bytes and original span locators. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-UAGEC | parsing | U | No ordered reconciliation of correction direction, context and phrase scope. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-UAGEC | admission | U | No approved subject/sense bindings for usable corrections. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-UAGEC | consumer | U | No versioned consumer mapping for admitted correction spans. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-ESUM | acquisition | U | DB. 36,177 etymology rows. Required volume and page extent remain unresolved. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-ESUM | raw_custody | U | R. Bind authentic volume/page bytes and record damaged captures. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-ESUM | parsing | U | #8579 reports OCR defects. Reconcile the affected text, parser output and historical layers to source bytes. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-ESUM | admission | U | No independently reviewed entry/sense census of usable etymologies. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-03, AC-04 |
| SRC-ESUM | consumer | U | No consumer proof for each usable and defective etymology unit. | open-model-data. Atlas for presentation | [#8579], [#9401] | AC-02, AC-04 |
| SRC-HRINCHENKO | acquisition | U | DB. 67,275 local rows. Required edition, volumes, pages and entry list remain unindexed. | open-model-data | [#9401], [#6460] | AC-01, AC-02, AC-03, AC-04 |
| SRC-HRINCHENKO | raw_custody | U | R. Retain authentic bytes, entry locators and capture digests. | open-model-data | [#9401], [#6460] | AC-02, AC-03, AC-04 |
| SRC-HRINCHENKO | parsing | U | No publisher-to-parsed concordance for historical entries. | open-model-data | [#9401], [#6460] | AC-02, AC-03, AC-04 |
| SRC-HRINCHENKO | admission | U | No complete reviewed historical meaning/attestation census. | open-model-data | [#9401], [#6460] | AC-02, AC-03, AC-04 |
| SRC-HRINCHENKO | consumer | U | No consumer crosswalk for the admitted historical context. | open-model-data | [#9401], [#6460] | AC-02, AC-04 |
| SRC-PHRASEOLOGY | acquisition | U | DB. 24,683 local rows. Required edition and published extent remain unresolved. | open-model-data | [#9401], [#6460] | AC-01, AC-02, AC-03, AC-04 |
| SRC-PHRASEOLOGY | raw_custody | U | R. Bind authentic expression/group bytes and locators. | open-model-data | [#9401], [#6460] | AC-02, AC-03, AC-04 |
| SRC-PHRASEOLOGY | parsing | U | No independent group, label and citation reconciliation. ULIF groups remain separately accounted. | open-model-data | [#9401], [#6460] | AC-02, AC-03, AC-04 |
| SRC-PHRASEOLOGY | admission | U | No reviewed expression-to-applicable-sense assertion census. | open-model-data | [#9401], [#6460] | AC-02, AC-03, AC-04 |
| SRC-PHRASEOLOGY | consumer | U | No consumer mapping for admitted groups and citations. | open-model-data | [#9401], [#6460] | AC-02, AC-04 |
| SRC-SPECIALIST | acquisition | U | R. Enumerate the required regional, specialist and inherited dictionary editions separately. | open-model-data. Atlas for inherited consumer layers | [#9401], [#6460], [#8791] | AC-01, AC-02, AC-03, AC-04 |
| SRC-SPECIALIST | raw_custody | U | R. Verify raw bytes per dictionary edition and entry. | open-model-data. Atlas for inherited consumer layers | [#9401], [#6460], [#8791] | AC-02, AC-03, AC-04 |
| SRC-SPECIALIST | parsing | U | No independently indexed sense/passage census across the inherited layers. | open-model-data. Atlas for inherited consumer layers | [#9401], [#6460], [#8791] | AC-02, AC-03, AC-04 |
| SRC-SPECIALIST | admission | U | No reviewed per-role evidence census with source identity preserved. | open-model-data. Atlas for inherited consumer layers | [#9401], [#6460], [#8791] | AC-02, AC-03, AC-04 |
| SRC-SPECIALIST | consumer | U | No complete consumer reconciliation for inherited source layers and removal dependencies. | open-model-data. Atlas for inherited consumer layers | [#9401], [#6460], [#8791] | AC-02, AC-04 |
| SRC-PULS | acquisition | U | PULS. The retained capture accounts for 208 pages. Required source extent and edition for this programme still need independent indexing. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-PULS | raw_custody | U | PULS. The retained export hash matches the acquisition receipt, and sidecar contains row digests. Raw page custody remains unresolved. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-PULS | parsing | U | PULS. Sidecar and export IDs agree in order over 10,361 rows. DB holds 5,939 rows, with no ordered crosswalk to the export. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-PULS | admission | U | No approved versioned sense-to-level, guideword and construction bindings. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-PULS | consumer | U | No consumer reconciliation to those source subjects and level assertions. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-CURRICULUM | acquisition | U | Registry has versioned curricula and source inventories. Establish the applicable authentic selection frame. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-CURRICULUM | raw_custody | U | R. Bind original cited textbook passages and exact bytes. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-CURRICULUM | parsing | U | No independently reconciled plan/construction-to-source span inventory. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-CURRICULUM | admission | U | No complete reviewed A1 selection/sense crosswalk. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-CURRICULUM | consumer | U | No consumer reconciliation for applicable versioned evidence. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-STRESS | acquisition | U | R. Required versions and form extent for each qualified stress source remain unresolved. | open-model-data. Atlas for presentation | [#9401], [#8400], [#8579] | AC-01, AC-02, AC-03, AC-04 |
| SRC-STRESS | raw_custody | U | R. Bind each stress reading to authentic preserved source bytes and locators. | open-model-data. Atlas for presentation | [#9401], [#8400], [#8579] | AC-02, AC-03, AC-04 |
| SRC-STRESS | parsing | U | No verified extraction census for variants, conflicting readings and affected text. | open-model-data. Atlas for presentation | [#9401], [#8400], [#8579] | AC-02, AC-03, AC-04 |
| SRC-STRESS | admission | U | No complete independently reviewed lexeme/POS/sense/form binding for stress. | open-model-data. Atlas for presentation | [#9401], [#8400], [#8579] | AC-02, AC-03, AC-04 |
| SRC-STRESS | consumer | U | No consumer reconciliation across source variants and the reported display loss. | open-model-data. Atlas for presentation | [#9401], [#8400], [#8579] | AC-02, AC-04 |
| SRC-SUM11 | acquisition | U | DB. 127,069 local historical rows. Edition and required historical range remain unresolved. | open-model-data | [#9401] | AC-01, AC-02, AC-03, AC-04 |
| SRC-SUM11 | raw_custody | U | R. Authenticate historical bytes and independent modern or pre-Soviet comparison locators. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-SUM11 | parsing | U | No verified complete extraction and contrast census for the scoped historical context. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-SUM11 | admission | U | No reviewed per-entry evidence of distortion, risk and keywords where applicable. | open-model-data | [#9401] | AC-02, AC-03, AC-04 |
| SRC-SUM11 | consumer | U | Consumer lineage must preserve the historical-role restriction and supporting comparisons. | open-model-data | [#9401] | AC-02, AC-04 |
| SRC-LEGACY123 | acquisition | U | R. Expected obligation 123. Original member count and IDs remain unknown. | open-model-data. original membership and consumer lineage: Atlas/Practice | [#9401], [#8337] | AC-01, AC-02, AC-03, AC-04 |
| SRC-LEGACY123 | raw_custody | U | The original version, snapshot and exact per-case locators remain unresolved. | open-model-data. original membership and consumer lineage: Atlas/Practice | [#9401], [#8337] | AC-02, AC-03, AC-04 |
| SRC-LEGACY123 | parsing | U | Original membership must be recovered before classifying exact ULIF/VESUM links and parser gaps. | open-model-data. original membership and consumer lineage: Atlas/Practice | [#9401], [#8337] | AC-02, AC-03, AC-04 |
| SRC-LEGACY123 | admission | U | No exact case-by-case review or evidence of genuine absence. | open-model-data. original membership and consumer lineage: Atlas/Practice | [#9401], [#8337] | AC-02, AC-03, AC-04 |
| SRC-LEGACY123 | consumer | U | No original versioned Atlas/Practice/dataset consumer crosswalk for all 123 cases. | open-model-data. original membership and consumer lineage: Atlas/Practice | [#9401], [#8337] | AC-02, AC-04 |

The inherited specialist layers, including the individually named #6460
keys, remain in the matrix. The #10512 dependency ruling limits #8428 and
#8791 to their applicable evidence gaps here. Each source still needs its
own required evidence as specified in the matrix.

## Programme criteria still open

| #10512 criterion | Unresolved evidence |
| --- | --- |
| AC-01 | No approved freeze of editions, boundaries, fields and ULIF + VESUM union membership with stable ordered units and locators. The original #9401 membership is unresolved. |
| AC-02 | All 100 requirement-stage rows have null partitions. Accession, damage, quarantine, parser loss and evidenced absence still need separate unit accounting. |
| AC-03 | Authentic exact bytes and usable fields require source-by-source reconciliation. In particular, ULIF raw and section lineage, applicable #8579 defects, and source evidence from #8791 remain unresolved where required. |
| AC-04 | The inventory and PULS count checks agree at their stated scope. Independent full reconciliation of ordered memberships, digests, consumer bindings and the original 123 cases remains open. |
| AC-05 | Every unresolved item above holds this criterion open. A complete-data receipt requires independent AC-01 through AC-04 proof. |

[pravopys-census]: pravopys-spelling-census.md
[#10512]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/10512
[#9401]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/9401
[#8337]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/8337
[#8400]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/8400
[#8428]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/8428
[#8579]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/8579
[#8791]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/8791
[#6460]: https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/6460
