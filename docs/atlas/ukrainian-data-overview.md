# Where our Ukrainian data comes from

17 December 2026

**Source order.** ULIF and VESUM are the single source of truth for everything
they have. VESUM establishes whether a form exists and its grammar. ULIF covers
stress, forms, short meanings, synonyms, antonyms and phrases. Their records
prevail when another source disagrees. Use official SUM-20 where they have no record for
the field. Its final letters are still unpublished, so a miss says nothing
about the word. Use VTS only for gaps after both steps, and always name it
because its correctness is uncertain. Use ESUM for origins, Hrinchenko as a
historical witness, Pravopys 2019 for spelling and Antonenko-Davydovych for
calques. SUM-11 serves only as labelled evidence of Soviet distortion, including
in model data. It has no role as a source of Ukrainian or as a check.

- **Atlas meanings.** The published archive has 17,933 articles with a
  Cyrillic-majority description and no source on that field. The proposed
  display filter would hide 17,900. VTS comes before SUM-20 on 4,674 of the
  4,704 routes with both definition boxes. On articles alone, it comes first on
  4,665 of 4,695. The Atlas meaning builder uses neither ULIF's short meanings
  nor its synonym-group explanations. [Proposed filter](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14026)
- **Atlas relations.** The archive has 4,171 synonym and 297 antonym sections
  with a Soviet dictionary label, for 4,468 section occurrences. The shipped
  reader strips those labels and links from the base relation sections.
  Before stress-pair tabs are overlaid, supported items remain on articles in
  2,480 of the flagged synonym sections and 213 of the flagged antonym sections.
  The fallback then reintroduces SUM-11 relation labels on 55 articles, with
  synonym labels on 55, antonym labels on six and a relation label on the first
  tab on 42. These are article counts after rendering. The ULIF stress-pair
  replacement is the mitigation.
  [Replacement proposal](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14029)
- **Stress pairs, practice and A1.** The fallback cites SUM-11 in 123 of 569
  Ukrainian meaning blocks. Its stress field cites SUM-11 on 124 of 841 sides
  across 71 of 420 groups. The unshipped #14029 candidate at
  `449b3e1e3c479d7927283cdc3b5b99001a80a99e` cites it for stress on zero of 482
  sides across zero of 241 groups. The older replacement from #14019 would use
  VTS on 565 of 614 variants. Practice still sources 143 of 5,072 stress items
  from Wiktionary.
  The A1 certificate starts its definition search at SUM-20 and contains 180
  definitions from the SUM-20 mirror and 84 from VTS. At this snapshot, some
  guidance and Sources hints also placed SUM-20 before ULIF. [Source-order work](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14028)

| Where | What supplies it at this snapshot |
| --- | --- |
| **Word Atlas** | Across 26,788 articles and 336 form routes, VESUM supplies 25,495 form sections. A ULIF-derived package supplies 18,619 stress readings and Wiktionary 726. Definition boxes cite VTS on 7,755 routes, SUM-20 on 5,852 and Hrinchenko on 4,290, with overlap. Anna Ohoiko's teaching examples occur on 2,203 entries and literary quotations on 24,395. Origins come from Wiktionary via Kaikki on 7,917 routes and directly on one, and from ESUM on 1,596, including 84 through Horokh. There are 22,633 translations, chiefly from the Klinger dictionary, course glosses, E2U and Wiktionary. The academic synonym dictionary appears in 4,886 sections and Karavansky in 2,727. |
| **Word cards** | The public pilot has 150 candidate cards with 2,978 field citations. ULIF supplies stress on 135 cards and forms on 104. VESUM supplies forms on 43, and the ULIF-derived package supplies stress on one. ULIF supplies the pilot's one cited synonym and one antonym. The pilot has zero definitions, examples, origins or translations. The newer A1 list contains 1,514 rows. Its separate 38-card certificate records 32 ready, three held and three blocked. |
| **Stress pairs** | The shipped fallback file has 420 groups and 841 variants. VTS appears in 467 of 569 Ukrainian meaning blocks. The 841 English glosses have no named source. The current unshipped replacement starts with ULIF. |
| **Dictionary practice** | The learner view withholds all 6,214 stored glosses. The ULIF-derived package supplies 4,929 of 5,072 stress items. VESUM supplies all 5,295 classification items. The 16,338 form prompts lack individual source labels. Of 3,641 sentence gaps, 3,576 cite textbooks and 13 Tatoeba. Synonym items total zero. The separate daily pool has 300 English glosses and 256 textbook examples. |
| **Language-model data** | The older grammar and general assistant manifests register 35,000 and 75,000 training rows. Both releases are sealed. The six old inventories list 412 files. The withdrawn correction product had 99 frozen test cases. Its receipt marks them ineligible for training. Current accepted training-source counts remain unknown. |

**Repair order.** Hide the unsourced descriptions and finish the ULIF stress-pair
replacement first. ULIF has a short meaning for 2,584 of the flagged articles.
Another 1,971 have a potential explanation after the exact leading headword in
a ULIF synonym group. Check those leads for sense and citation. Fill remaining gaps from official SUM-20
and then, where needed, named VTS. Apply the same checks to restore the A1 and
practice meanings, check Wiktionary stress items against ULIF, and require source
counts before admitting new model data.

The separate Atlas meaning restoration uses the explicitly labelled
**SUM-20 mirror** after the official SUM-20 stage and before named VTS.
[Atlas restoration decision](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14025)

## Counting notes

The Git snapshot for committed metadata, the Atlas builder and the A1 compiler
is `ff4a5916340daddc78aa37556ddf81c496c878ee`. The shipped reader is pinned to
`dab26a4d2f235c307c3096b3fbdc234a31cd761f` by the deployment marker. The Atlas ZIP
is GitHub release asset `553734444`. This is a read-only inventory of public
releases, archived candidates and committed metadata. It uses the project
Sources tool for the optional ULIF coverage tally. Use the committed site
lockfile and the repository's Python and Node versions. The audit uses the
existing entry-model census, practice package decoder, A1 receipt digest and
citation normalization.
It bundles the shipped display functions and the candidate filter in memory to
replay their actual behavior. Downloaded files and the extracted reader sources
go in scratch.

The Git snapshot includes the A1 card correction and the exclusion of sealed
dialect rows from training. [A1 card correction](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14016)
[Dialect exclusion](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14027)

Run from the repository root. Set `PY` to the project interpreter if it lives
outside `.venv/bin/python` in your checkout.

```bash
PY=${PY:-.venv/bin/python}
scratch=$(mktemp -d "${LU_TASK_SCRATCH:-${TMPDIR:-/tmp}}/ukrainian-overview.XXXXXX")
release=https://github.com/learn-ukrainian/learn-ukrainian.github.io/releases/download
snapshot=ff4a5916340daddc78aa37556ddf81c496c878ee
shipped=dab26a4d2f235c307c3096b3fbdc234a31cd761f
raw=https://raw.githubusercontent.com/learn-ukrainian/learn-ukrainian.github.io

curl -fsSL "$release/atlas-manifest/atlas-tree-runtime-78410e752029.zip" -o "$scratch/atlas.zip"
curl -fsSL "$release/atlas-practice-deck/lexicon-practice-deck-atlas-practice-v1-d26500bb53ce4002.json.gz" -o "$scratch/practice.gz"
curl -fsSL "$release/word-cards-v0.1/manifest.json" -o "$scratch/manifest.json"
curl -fsSL "$release/word-cards-v0.1/word-cards.jsonl" -o "$scratch/word-cards.jsonl"
curl -fsSL "$raw/64ad440cf258550a294ae3c33ab56f5b94b226ff/scripts/lexicon/curated_heteronyms.json" -o "$scratch/pairs.json"
curl -fsSL "$raw/449b3e1e3c479d7927283cdc3b5b99001a80a99e/scripts/lexicon/curated_heteronyms.json" -o "$scratch/ulif-pairs.json"
sha256sum "$scratch"/{atlas.zip,practice.gz,manifest.json,word-cards.jsonl,pairs.json,ulif-pairs.json}

mkdir -p "$scratch/reader" "$scratch/npm"
git archive "$shipped" site/src | tar -x -C "$scratch/reader"
git archive "$shipped" site/package.json site/package-lock.json site/.npmrc site/vendor | tar -x -C "$scratch/npm"
npm ci --prefix "$scratch/npm/site" --no-audit --no-fund

filter="$raw/1cfe47eee8cfa5f75fd77bf3343513a5d81ea708/site/src"
for file in lib/lexicon/unsourced-description.ts lib/lexicon/heritage-severity.ts data/lexicon-browse-meta.json; do
  mkdir -p "$scratch/filter/site/src/$(dirname "$file")"
  curl -fsSL "$filter/$file" -o "$scratch/filter/site/src/$file"
done

"$PY" -m scripts.audit.ukrainian_data_overview \
  --inputs "$scratch" --reader "$scratch/reader" --candidate "$scratch/filter" \
  --node-modules "$scratch/npm/site/node_modules" > "$scratch/counts.json"
jq '{atlas, reader, practice, cards, fallback_pairs, older_candidate_pairs, pair_stress, model_metadata}' "$scratch/counts.json"
jq '[.reader.raw.synonyms, .reader.raw.antonyms] | add' "$scratch/counts.json"
jq -e '.atlas.etymology_esum_routes | select(. == 1596)' "$scratch/counts.json"
git show "$snapshot:registry/projects/open_model_data/release/correction_protection_v1/receipt.json" |
  jq -e '{public_canaries_learning_eligible} | select(.public_canaries_learning_eligible == false)'
```

The counter verifies the ZIP, gzip, pilot files and both stress-pair proposals
against their SHA-256 pins. The npm install uses the shipped `.npmrc` alongside
the lockfile. The audit opens `atlas/current.json` inside the ZIP and only
opens entries named by its active manifest. The active manifest's SHA-256 is
`626906d480dd33beeab29d64d2a76796d82a6a05f3ffee241182895d2b3ca1e0`.
Atlas counts use the `source` on each counted field, strip citation locators and
count each named source at most once per field per route. The ESUM total counts
each route that cites ESUM directly or through Horokh once. The initial description
count uses a majority of Cyrillic letters. The candidate retains 34 of those
flags and newly hides one. Its pinned code is evaluated against the same archive.

The production HTTP reader applies `withholdLegacySovietCitations` before
`WordAtlasArticle` overlays the committed stress-pair fallback. The counter
checks rendered provenance labels and first-tab visibility after that overlay.
The same labels appeared on four sampled affected pages in the live browser.
Three ordinary flagged pages showed no such label.
The fallback dataset's Git blob at the snapshot is
`e173ad1325b00076e4cbb4e9668f56cdc1277495`. The published archive contains zero
routes with embedded stress pairs. The older proposal from #14019 had 615
stored boxes across 614 variants. The 565 VTS and 49 SUM-20 figures count
distinct variants by source. `pair_stress` counts sides whose `stress.source`
cites SUM-11 and groups with at least one such side. It reports the published
fallback and the pinned, unshipped #14029 candidate separately.

The practice gzip is the one named by
`site/src/data/lexicon-practice-deck.pointer.json`. Its 55 files contain 956
Cyrillic-majority glosses and 5,258 other raw glosses. The shipped practice
reader's meaning gate clears both gloss fields. Practice counts are per row in
the published dictionary practice files, plus the separate live daily pool.

Word Cards count `fields[].citation.source_id` both per assertion and once per
card for each field and source. A1 uses `words.json` and the certificate's
`records.jsonl` and `receipt.json` in `registry/atlas/a1-v9`. Model counts use
only inventory metadata, tombstones and the public coverage report. The output
also includes source-family counts for the former full correction bundle.
Current accepted training-source counts remain with the model data custodian.

### Compare with the live site

```bash
site=https://learn-ukrainian.github.io
curl -fsS "$site/atlas/current.json" | cmp - <(unzip -p "$scratch/atlas.zip" atlas/current.json)
curl -fsS "$site/.well-known/learn-ukrainian-deployment-$shipped.txt" | grep -Fx "$shipped"
curl -fsS "$site/lexicon/daily-pool.json" | cmp - <(git show "$snapshot:site/src/data/lexicon-daily-pool.json")
curl -fsS "$site/lexicon/practice-classify.C1.json" | sha256sum
git show "$snapshot:site/src/data/lexicon-practice-deck.pointer.json" |
  jq -r '.files[] | select(.path == "practice-classify.C1.json").sha256'
jq -r '.reader.controls | to_entries[] | .key as $group | .value[] |
  [$group, ("https://learn-ukrainian.github.io/lexicon/" + @uri + "/")] | @tsv' "$scratch/counts.json"
```

For the listed live controls, inspect `.provenance-list .src` within the article.
For affected pages with a later-tab label, select that tab to see it.

### Count potential ULIF coverage

Set `sources_mcp_url` to the approved read-only project Sources MCP endpoint.
The audit queries the pinned local DictUA copy with `query_ulif_records` and
reports aggregate counts.

```bash
"$PY" -m scripts.audit.ukrainian_data_overview \
  --inputs "$scratch" --reader "$scratch/reader" --candidate "$scratch/filter" \
  --node-modules "$scratch/npm/site/node_modules" --sources-url "$sources_mcp_url" |
  jq .ulif_coverage
```

Of the flagged articles, 17,620 have a checked ULIF record and 9,052 have a
synonym group. The audit finds 2,314 articles with a bracket lead and 13,378
with neither a short meaning nor a bracket lead. The headword comparison
normalizes stress, apostrophes and case while preserving group punctuation.
A lead requires a parenthetical phrase immediately after the exact first
headword in the group. These are coverage leads for sense and citation review.
