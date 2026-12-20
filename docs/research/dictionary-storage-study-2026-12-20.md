# Dictionary and Corpus Storage Study

*Second-pass empirical measurement and prototyping study conducted `2026-12-20T09:38Z–10:22Z` at commit `37a6ac8ceda1` using Python 3.14.10 (stdlib `compression.zstd`, SQLite 3.53.1 with `dbstat` and `FTS5`) and an isolated prototype environment (`duckdb 2.0.1`, `pyarrow 26.0.1`, `lmdb 3.0.0`, `marisa-trie 1.4.2`, `tantivy 0.27.0`). All live data files were opened read-only; all cold-cache eviction tests and format prototypes ran on temporary copies that were deleted after measurement.*

---

## Executive Summary

**Headline recommendation:** Keep **SQLite** as the primary serving engine across dictionary and corpus stores, **fix two dominant Python read-path bottlenecks first**, **normalize schemas + apply per-column Zstandard with 64 KiB trained dictionaries** (stdlib `compression.zstd`), and **split `data/sources.db`** (7.90 GB) into domain-scoped immutable `DELETE`-mode SQLite generations. Do **not** migrate live serving to DuckDB, Parquet, or LMDB. Adopt **Tantivy** only if corpus full-text search tail latency under cold cache becomes a product bottleneck (tuned SQLite FTS5 improves warm literary search strongly but regresses cold literary p95 **1.67×** from 750.65 ms to 1,250.08 ms, whereas Tantivy cuts cold literary p95 to 66.86 ms — **11.2× faster than live** and **18.7× faster than tuned SQLite** — at nearly identical disk size). Keep **Zstd Parquet** strictly for offline archival and analytical dataset exports (53.1 MB for all 6.97M VESUM rows; 171.1 MB for all ULIF tables).

Two discoveries from profiling the real product code paths reshape the priority order:

1. **83.3% of profiled `vesum.verify_word` time** (0.567 ms unprofiled warm p50) is spent inside `lu_machinery.storage.topology.resolve_store()` calling `psutil.disk_partitions()` and resolving paths on every single word lookup — not inside SQLite (whose normalized mmap-tuned prototype executes the query in **0.0063 ms p50** outside the product wrapper).
2. **92.7% of profiled `sources_db.get_ulif_word_records` time** (32.82 ms unprofiled warm p50, 98.77 ms p95) is spent running **~37 `BeautifulSoup` HTML parses per word lookup** at read time (`_derive_identity_from_raw` + `correct_cached_ulif_relation_terms`), and the MCP handler (`handle_query_ulif_records`) opens **two** separate SQLite connections per call. Swapping the storage engine underneath without pre-materializing parsed identity/relation fields would recover less than 8% of latency.

### Summary of Measured Current vs Target Footprint and Latency

*Measurement discipline: Prototype timings below measure the storage engine query path directly (bypassing `resolve_store()` and MCP handler framing). Where a target format combines measured components or awaits paired product-path benchmarks (for example, packed SQLite ULIF, compressed `raw_html_zstd`, and indexed ЕСУМ/СУМ-20 product calls), values are explicitly labelled **projected**.*

| Store / Domain | Measured Disk Size Today | Recommended Target Format | Target Size (Measured or Projected) | Measured Prototype vs Live Product Latency & Notes |
| --- | ---: | --- | ---: | --- |
| `data/sources.db` — ULIF (`ulif_dictua_*`, `ulif_forms`) | **4,245.0 MB** | Dedicated `data/ulif.db`: keep all `homonym_checked=0` entries, pre-materialize parsed identity/relations, Zstd-9 + 64 KiB dict `payload_zstd`, preserve section HTML losslessly in cold `raw_html_zstd` for `detail="full"`, pack per-entry `forms_zstd` + `WITHOUT ROWID` `form_owners` | **550–610 MB** *(projected: ~390–430 MB packed compact core + ~160–180 MB cold `raw_html_zstd`; measured prototypes: relational SQLite `compact` 829.0 MB, LMDB packed `compact` 378.1 MB)* | Live `sdb.get_ulif_word_records`: 32.82 ms warm / 71.31 ms cold p50. Measured `compact` engine prototypes: **0.086 ms warm / 17.46 ms cold** (relational SQLite), **0.075 ms warm / 8.68 ms cold** (packed LMDB). End-to-end product packed-SQLite latency: *projected ~0.2–0.5 ms warm / ~9–12 ms cold* |
| `data/sources.db` — СУМ-20 + reference dicts (`sum20_*`, `slovnyk_me_*`, `esum_*`, `grinchenko`, `frazeolohichnyi`, `balla`, `wiktionary`, `ukrajinet`, `dmklinger`, `puls_cefr`, `style_guide`, `ua_gec`, `pravopys`) | **1,972.0 MB** *(incl. 118.6 MB `slovnyk_me_lookup_misses`)* | Dedicated `data/dictionaries.db` (8 KiB pages, Zstd-9 + 64 KiB dict bodies, drop `snippet`/`newsum`/`text` duplicates, external-content `esum` FTS with updated loader + indexed `lemma_folded`, RAM-cached `style_guide`) + separate read-only/crawl-state store for `slovnyk_me_lookup_misses` (kept bound to `search_slovnyk_me` so 404 suppression stays intact) | **380–460 MB** `dictionaries.db` *(projected from measured Zstd-9 bodies: `sum20_mirror` 40.7 MB, `slovnyk_me` 50.9 MB)* + **118.6 MB** relocated miss store *(current size)* | Live warm/cold p50: `search_esum` **34.45 / 524.91 ms** (28.7 MB cold scan), `query_sum20` **2.53 / 20.03 ms**, `search_style_guide` **7.74 ms**. Target speedups (*projected* pending paired product benchmark): `search_esum` <0.2 ms warm, `style_guide` <0.1 ms warm, `query_sum20` <0.2 ms warm |
| `data/sources.db` — Prose corpora (`literary_texts`, `textbooks`, `textbook_sections`, `ukrainian_wiki`, `wikipedia`, `external_articles`, `historical`, `zno`, `resource_catalogue`) | **1,446.0 MB** | Dedicated `data/corpus.db` (16 KiB pages, Zstd-9 + 64 KiB dict `text_zstd`, contentless FTS5, `char_count >= 300`, keep `textbook_sections` rollup compressed as `full_text_zstd`). *Optional Phase 4: Tantivy sidecar for cold FTS tail* | **665–725 MB** *(measured `literary`+`textbooks` prototype: 504.6 MB vs 1,060.1 MB today; +~160–220 MB projected for remaining tables incl. compressed `textbook_sections.full_text_zstd`)* | Live `search_literary`: 21.91/161.33 ms warm, 82.10/750.65 ms cold (p50/p95). Measured SQLite `corpus_opt.db`: **0.32/3.31 ms warm** (68×/49× faster), **31.48 ms cold p50** (2.6× faster), **1,250.08 ms cold p95** (**1.67× slower regression**). Tantivy: **0.30/0.48 ms warm**, **22.72/66.86 ms cold** (11.2× faster cold p95 vs live) |
| `data/sources.db` — СУМ-11 (Soviet-era, quarantined) | **235.0 MB** | Separate read-only archive `data/sum11_archive.db` (drop duplicate `text`, indexed `word_folded`, Zstd-9 dict `definition` = **33.0 MB** measured; migrate dedicated historical reader) | **45–55 MB** *(projected from 33.0 MB measured body)* | Physically quarantined from hot MCP DB; eliminates `SCAN sum11` |
| `data/vesum.db` (6.97M forms, 442K entries) | **2,021.5 MB** | Tuned compact SQLite (`entries` + Zstd `paradigm_zstd`, `WITHOUT ROWID` `forms_all` clustered on `word_form_folded`, 1-byte `marker_mask`, 8 KiB pages). *Optional edge/CI artifact: MARISA-Trie (100.7 MB)* | **457.3 MB** *(measured exact prototype, 0 mismatches)* | Live product API: 0.567 ms warm / 14.22 ms cold (`verify_word`), 0.574 ms warm / 23.15 ms cold (`verify_lemma`). Measured compact SQLite engine: **0.0063 ms warm / 12.52 ms cold** (`verify_word`), **0.0207 ms warm / 13.18 ms cold** (`verify_lemma`). End-to-end product latency depends on Phase 0 `resolve_store()` caching (*projected ~0.03–0.06 ms warm*) |
| `data/lexicon/cache/ulif_raw.sqlite` | **1,148.8 MB** *(already compressed 10.6× from ~12.19 GB uncompressed HTML)* | Keep `ulif_raw.sqlite` as-is (already optimal Zstd-9 + 64 KiB trained dict) | **1,148.8 MB** *(measured unchanged)* | Archive/re-parse store only; remove from hot `get_ulif_word_records` path |
| `data/sum20_slovnyk_staging.db` + `data/sum20_staging.db` | **917.4 MB** | Retire/archive off local `data/` only after migrating `sum20_store.py` fallback reader to `sum20_mirror_articles`, verifying enrichment parity, and obtaining operator approval | **0 MB** live *(archived offsite)* | Eliminates 4× redundant copies (`raw_html` + `senses_json` + `paragraphs_json` + `text`) |
| `data/atlas.db` | **462.8 MB** | Keep SQLite; Zstd-9 + 64 KiB dict compress `article_payloads` (**192.9 → 30.1 MB**) and `enrichment` (**156.4 → 30.1 MB**) | **95–110 MB** *(projected from 60.2 MB measured Zstd-9 bodies)* | ~4.5× smaller with ~9 µs/row decompression |
| `data/mphdict/` (4 SQLite DBs) | **337.3 MB** | Keep `etym.db`, `mph_ua.db`, `synsets_ua.db` (197.2 MB); rebuild `.mphdict-lookup.sqlite3` (140.0 MB, 31.5 MB unused slack) as `WITHOUT ROWID` | **245–265 MB** *(projected)* | Cuts lookup index bloat by ~50% |
| `data/movaua.db` + `data/movne_pytannya.db` | **28.1 MB** | Keep SQLite; Zstd-9 dict compress `raw_html` (measured `movaua.raw_html`: **18.91 → 0.72 MB**, 26.1×) | **8.5–9.5 MB** *(projected from 0.72 MB measured body)* | ~3× smaller while keeping full HTML fidelity |
| Unchanged small SQLite stores (`kaikki.sqlite`, `grac_frequency.db`, `wiki_cache.db`, minor stubs) | **20.9 MB** | Keep as-is (`WITHOUT ROWID` optional on `grac_frequency.db.items`) | **20.9 MB** *(measured unchanged)* | Already compact and fast |
| `data/lexicon/slovnyk_cache/` (38,193 loose JSON files) | **569.5 MB** *(481.0 MB logical)* | **Scenario A:** Retire after operator approval & ingestion verification; **Scenario B:** Pack into a single Zstd-dict SQLite archive | **0 MB** (Scenario A) · **110–140 MB** (Scenario B, *projected*) | Eliminates 88.5 MB ext4 block waste + 38K inode overhead |
| **Total Live Footprint — Scenario A** *(all 19 live dictionary/corpus SQLite DBs + `slovnyk_cache`; `slovnyk_cache` retired after approval; relocated 118.6 MB miss store included)* | **13.41 GB** *(13,405.1 MB)* | Split tuned SQLite + Zstd-dict + lossless `raw_html_zstd` & `full_text_zstd` + relocated miss store + authorized staging/cache retirement | **3.73–3.98 GB** *(saves **9.43–9.67 GB** / **70.3–72.1%**)* | Exact arithmetic sum of every row above (3,734.0–3,980.0 MB) |
| **Total Live Footprint — Scenario B** *(same 13.41 GB baseline; `slovnyk_cache` packed & retained; relocated 118.6 MB miss store included)* | **13.41 GB** *(13,405.1 MB)* | Same as Scenario A plus packed Zstd-dict `slovnyk_cache` (+110–140 MB) | **3.84–4.12 GB** *(saves **9.29–9.56 GB** / **69.3–71.3%**)* | Exact arithmetic sum of every row above (3,844.0–4,120.0 MB) |

---

## 1. Full Inventory: Dictionary and Corpus Stores Under `data/`

All 19 live dictionary and corpus SQLite databases under `data/` (including `data/sources-generations/`, `data/lexicon/cache/`, `data/lexicon/side/`, `data/lexicon/runner_work/`, and `data/mphdict/`) were inspected read-only via `PRAGMA` and `dbstat`. Reader counts were measured across the full repository tree using `git grep -l -E <pattern> HEAD -- scripts/ .mcp/ src/ site/ lu_machinery/`.

### 1.1 Complete Live Dictionary & Corpus SQLite Inventory (19 Files, 12,835.69 MB Total)

Every live database currently uses `page_size = 4096`, `encoding = UTF-8`, `auto_vacuum = 0`, and `journal_mode = delete` (five files also carry idle 0-byte `-wal` + 32 KiB `-shm` sidecars from prior WAL sessions: `atlas.db`, `sum20_slovnyk_staging.db`, `wiki_cache.db`, `ulif_dump.db`, and `mphdict/.mphdict-lookup.sqlite3`).

| Store Path (repo-relative) | Disk Size (MB) | Pages | Free Pages (MB) | `dbstat` Unused Slack (MB) | Overflow Pages | Reg. / Virt. Tables | Key Row Counts | Readers (`git grep` files) |
| --- | ---: | ---: | ---: | ---: | ---: | :---: | --- | ---: |
| `data/sources.db` (active generation) | **7,899.01** | 1,928,470 | 248 (1.02) | **850.77** | **515,550** | 45 / 13 | 4.74M `ulif_forms`, 336K `ulif_dictua_sections`, 316K `slovnyk_me`, 165K `sum20_mirror`, 146K `literary_texts`, 127K `sum11` | **213** |
| `data/vesum.db` | **2,021.49** | 493,527 | 0 (0.00) | 26.03 | 0 | 3 / 0 | `forms_all`: 6,970,759; `form_markers`: 543,484; `metadata`: 4 | **105** |
| `data/lexicon/cache/ulif_raw.sqlite` | **1,148.79** | 280,466 | 0 (0.00) | **150.50** | 59,420 | 2 / 0 | `ulif_dictua_raw_responses`: 943,693 (Zstd-9 64 KiB dict); `dictionary`: 1 | **8** |
| `data/sum20_slovnyk_staging.db` | **908.09** | 221,701 | 0 (0.00) | **136.29** | 89,102 | 3 / 0 | `sum20_slovnyk_articles`: 164,838; `outcomes`: 164,838 | **4** |
| `data/atlas.db` | **462.83** | 112,996 | 206 (0.84) | **54.27** | 42,848 | 7 / 1 | `articles`: 27,128; `article_payloads`: 27,471; `enrichment`: 191,771; `aliases`: 28,295 | **49** |
| `data/mphdict/.mphdict-lookup.sqlite3` | **140.03** | 34,187 | 0 (0.00) | **31.46** | 0 | 2 / 0 | `normalized_words`: 415,714; `metadata`: 2 | **13** *(group)* |
| `data/mphdict/etym.db` | **88.96** | 21,718 | 0 (0.00) | 2.38 | 185 | 6 / 0 | `etymons`: 347,698; `e_classes`: 111,275; `bibl`: 82,679 | *(in `mphdict`)* |
| `data/mphdict/mph_ua.db` | **68.93** | 16,829 | 0 (0.00) | 0.62 | 0 | 14 / 0 | `nom`: 261,499; `flexes`: 48,142; `minor_acc`: 23,586 | *(in `mphdict`)* |
| `data/mphdict/synsets_ua.db` | **39.34** | 9,604 | 0 (0.00) | 4.50 | 146 | 5 / 0 | `wlist`: 68,016; `synsets`: 18,129 | *(in `mphdict`)* |
| `data/movaua.db` | **20.52** | 5,009 | 0 (0.00) | 0.58 | 4,444 | 2 / 0 | `movaua_articles`: 580; `movaua_usage_pairs`: 580 | **4** |
| `data/lexicon/side/kaikki.sqlite` | **16.70** | 4,077 | 0 (0.00) | 1.06 | 0 | 2 / 0 | `kaikki`: 53,763; `meta`: 4 | **12** |
| `data/sum20_staging.db` | **9.30** | 2,270 | 0 (0.00) | 1.65 | 260 | 5 / 1 | `sum20_articles`: 2,282; `senses`: 2,840; `citations`: 5,373 | **1** (allowlist only) |
| `data/movne_pytannya.db` | **7.55** | 1,843 | 0 (0.00) | 0.99 | 847 | 5 / 0 | `issues`: 78; `word_pairs`: 789; `crosscheck`: 789 | **3** |
| `data/grac_frequency.db` | **3.37** | 822 | 0 (0.00) | 0.16 | 0 | 5 / 0 | `items`: 42,110; `provenance`: 96 | **6** |
| `data/wiki_cache.db` | **0.70** | 172 | 0 (0.00) | 0.03 | 151 | 1 / 0 | `wiki_cache`: 81 | **2** |
| `data/lexicon/side/balla_reverse.sqlite` | **0.02** | 6 | 0 (0.00) | 0.00 | 0 | 2 / 0 | `balla_reverse`: **0** (empty skeleton) | **2** |
| `data/lexicon/side/dmklinger.sqlite` | **0.02** | 6 | 0 (0.00) | 0.00 | 0 | 2 / 0 | `dmklinger`: **0** (empty skeleton) | **2** |
| `data/lexicon/runner_work/staged_manifest.sqlite` | **0.02** | 5 | 0 (0.00) | 0.00 | 0 | 2 / 0 | `entries`: 1; `meta`: 2 | **2** |
| `data/ulif_dump.db` | **0.02** | 4 | 0 (0.00) | 0.00 | 0 | 1 / 0 | `ulif_entries`: 1 (legacy stub) | **3** |

*Additional dictionary and corpus assets under `data/`:*

- **Non-SQLite corpus & dictionary files:**
  - `data/textbook_chunks/`: **806 MiB** (source JSONL chunks ingested into `sources.db.textbooks`; 22 code references).
  - `data/lexicon/slovnyk_cache/`: **38,193 loose JSON files**, **480.98 MB** logical bytes occupying **569.45 MB** on disk (**88.47 MB** ext4 block fragmentation waste; 26 code references).
  - `data/ua-gec/`: **180 MiB** (8 code references); `data/lexicon/source-inventory/`: **153 MiB**; `data/ubertext-freq/ubertext_freq.csv.xz`: **89.0 MB** (3 references); `data/lexicon/kaikki_uk_lookup.json`: **13 MB** (duplicates `lexicon/side/kaikki.sqlite`); `data/puls/`: **4.8 MiB** (3 references).
- **Unused zero-byte dictionary/corpus stubs:** `data/slovnyk_download.db`, `data/slovnyk_mirror.db`, and `data/wiki_sources.db` (0 bytes each).
- **`data/lexdata.db`** is not currently present on disk, but `scripts/lexdata/schema.py` defines `lookup_ulif_*`, `lookup_vesum_forms`, `lookup_sum20_*`, `lookup_vts_*`, `lookup_esum`, and `lookup_grinchenko` tables that would duplicate **~5–8 GB** of raw reference tables if built unmodified.

### 1.2 Top `dbstat` Breakdown: `data/sources.db` (7,899.01 MB) and `data/vesum.db` (2,021.49 MB)

#### `data/sources.db` — Top 22 Objects by On-Disk Size (850.77 MB Total Unused Page Slack)

| Object | Rows | Size (MB) | % DB | Payload (MB) | Unused Slack (MB) | Overflow Pages | Primary Role & Readers |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `ulif_dictua_sections` | 336,396 | **2,463.32** | 31.2% | 2,189.60 | **265.26** | **375,946** | Parsed ULIF sections embedding uncompressed `raw_html` inside `payload_json`. MCP `query_ulif_*`, `sources_db.py` |
| `ulif_forms` | 4,742,272 | **1,416.49** | 17.9% | 1,324.40 | 50.20 | 0 | Derived inflected stress/tag table (`ulif-forms-v4`). MCP `query_ulif_records`, `verify_stress`, `check_text` |
| `slovnyk_me_entries` | 315,623 | **692.99** | 8.8% | 588.59 | **99.89** | 48,465 | 13 dictionary slugs (`vts` 202K, `orthography` 25K, `newsum` 22K dup, `ukreng` 20K, `synonyms` 14K). MCP `search_slovnyk_me`, `search_heritage` |
| `literary_texts` | 145,820 | **602.82** | 7.6% | 480.22 | **119.20** | 8,711 | Literary prose corpus chunks. MCP `search_literary`, `verify_quote`, `search_sources` |
| `sum20_mirror_articles` | 164,838 | **455.09** | 5.8% | 370.56 | **81.79** | 26,165 | Imported from `sum20_slovnyk_staging.db`. MCP `query_sum20`, `word_card` |
| `sum11` | 127,069 | **231.24** | 2.9% | 196.29 | 33.30 | 15,680 | **Quarantined Soviet corpus** (closed to agents). `sum11_sovietization_scan.py`, `sum20_lookup.py` warning box |
| `textbooks` | 56,892 | **199.43** | 2.5% | 142.58 | **55.63** | 1,333 | Textbook chunks. MCP `search_text`, `search_sources` |
| `literary_fts_data` | — | **197.32** | 2.5% | 194.08 | 1.79 | 0 | External-content FTS5 (`unicode61`) for `literary_texts` |
| `slovnyk_me_entries_fts_data` | — | **192.52** | 2.4% | 189.61 | 1.50 | 0 | External-content FTS5 indexing **both** `snippet` and `text` |
| `textbook_sections` | 42,598 | **171.17** | 2.2% | 138.79 | 31.50 | 12,557 | Ordered section rollups; `full_text` (135.9 MB) read directly by `search_sources` for retrieval & reranking unit keys |
| `idx_ulif_forms_form_unstressed` | — | **160.06** | 2.0% | 130.14 | 15.22 | 0 | Index for `verify_stress`, `_ulif_form_owners` |
| `slovnyk_me_lookup_misses` | 245,734 | **108.24** | 1.4% | 100.52 | 5.57 | 0 | Negative HTTP-404 lookup cache (+ 10.3 MB autoindex; consulted by both crawler and default `search_slovnyk_me` 404 suppression) |
| `ulif_dictua_entries` | 269,269 | **107.01** | 1.4% | 95.83 | 8.87 | 0 | Primary parsed ULIF register (+ 17.3 MB indexes; includes 6,457 `homonym_checked=0` entries that back `unverified`/`partial_unverified` status) |
| `frazeolohichnyi` + `_fts_data` | 24,683 | **147.44** | 1.9% | 131.03 | 15.43 | 3,278 | Phraseology dict (74.13 MB) + trigram FTS5 (73.31 MB). MCP `search_idioms` |
| `ukrainian_wiki` | 22,385 | **65.04** | 0.8% | 44.58 | 20.06 | 0 | Derived wiki chunks (+ 10.6 MB FTS). MCP `search_sources` |
| `idx_ulif_forms_entry_id` | — | **64.73** | 0.8% | 42.21 | 8.10 | 0 | Entry-to-forms join index |
| `textbooks_fts_data` | — | **57.53** | 0.7% | 56.57 | 0.54 | 0 | External-content FTS5 (`unicode61`) for `textbooks` |
| `sqlite_autoindex_slovnyk_me_entries_1` | — | **42.52** | 0.5% | 37.44 | 3.89 | 0 | Unique index on `slovnyk_me_entries` |
| `wikipedia` | 1,029 | **40.67** | 0.5% | 39.84 | 0.77 | 9,228 | Cached Ukrainian Wikipedia (+ 14.8 MB FTS). MCP `query_wikipedia_cached` |
| `historical_source_records` | 4,157 | **35.03** | 0.4% | 31.62 | 3.30 | 5,516 | Historical records (+ 2.2 MB FTS) |
| `balla_en_uk` | 78,704 | **31.44** | 0.4% | 27.87 | 2.93 | 609 | En-Uk dictionary. MCP `translate_en_uk` |
| Remaining objects (`esum_*` 81.4 MB, `sum20_mirror` indexes 41.7 MB, `grinchenko`/`wiktionary`/`ukrajinet`/`dmklinger` 84.2 MB, `external_articles` 29.9 MB, `resource_catalogue` 16.4 MB, `sum20_articles` 11.0 MB, `zno`/`pravopys`/`style_guide`/`puls_cefr`/`ua_gec` ~45 MB) | — | **~490.0** | 6.2% | — | — | — | Reference dicts & curated corpora |

#### `data/vesum.db` — All Objects (2,021.49 MB Total)

| Object | Rows | Size (MB) | % DB | Payload (MB) | Unused Slack (MB) | Notes |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `forms_all` | 6,970,759 | **1,083.88** | 53.6% | 1,006.77 | 20.76 | Denormalized: repeats `lemma`, `pos`, `source_location` across 16.5 forms/entry |
| `idx_forms_all_word_form_folded` | 6,970,759 | **225.61** | 11.2% | 203.12 | 0.91 | 91.4% identical to `word_form`; used by 4 scripts |
| `idx_forms_all_word_form` | 6,970,759 | **225.60** | 11.2% | 203.12 | 0.91 | Used by `verify_word`, `verify_words`, `inspect_word` |
| `idx_forms_all_lemma` | 6,970,759 | **222.33** | 11.0% | 199.88 | 0.89 | Indexes 422,656 distinct lemmas 16.5× each |
| `idx_forms_all_lemma_folded` | 6,970,759 | **222.33** | 11.0% | 199.88 | 0.88 | **0 SQL consumers** in codebase (dead index + 158.1 MB dead column) |
| `form_markers` + 3 indexes | 543,484 | **41.73** | 2.1% | 31.77 | 1.68 | Only 8 distinct markers (`alt`, `arch`, `bad`, `dialect`, `obsc`, `slang`, `subst`, `vulg`); `idx_form_markers_form_id` (6.53 MB) duplicates PK prefix |

### 1.3 Verified Bloat & Cross-Store Duplication (Exact Measurements)

1. **Uncompressed `raw_html` inside `sources.db.ulif_dictua_sections` (1,673.7 MB raw overhead):** Measuring all 336,396 rows directly confirms `payload_json` shrinks from **2,179.8 MB → 506.1 MB** (4.31×) when `raw_html` keys are separated out and to **110.7 MB** (19.69×) after Zstd-9 + 64 KiB trained-dict compression. Because default `query_ulif_records(detail="full")` returns section-level `raw_html` (and section writers can store section HTML independently of full raw pages in `ulif_raw.sqlite`, which already achieves 10.6× compression on ~12.19 GB of raw ULIF HTML → 1,148.8 MB), separating `raw_html` into a dedicated Zstd-9 dict cold column (`raw_html_zstd`, projected ~160–180 MB at ~10.6× HTML compression) eliminates >1.5 GB of uncompressed bloat while keeping default `detail="full"` 100% lossless and keeping `detail="compact"` completely free of HTML I/O.
2. **Repeated entry-level metadata on all 4.74M `ulif_forms` rows (~887 MB):** `source_page_sha256` (303.5 MB), `source_entry_fingerprint` (303.5 MB), `parser_version` (61.7 MB, 1 distinct value), `entry_key` (108.4 MB), and `pedagogical_stressed_form` (111.3 MB, identical to `form_stressed` on 98.96% of rows).
3. **Quadruple-stored СУМ-20 mirror (`sum20_slovnyk_staging.db` 908.09 MB + `sources.db` ~550 MB):** `sum20_slovnyk_articles` stores `raw_html` (197.45 MB) + `senses_json` (160.40 MB) + `paragraphs_json` (140.95 MB) + `text` (133.81 MB) = 632.61 MB payload + 132.31 MB page slack. All 164,838 rows are already imported into `sources.db.sum20_mirror_articles` (455.09 MB + 41.70 MB indexes), AND `slovnyk_me_entries` duplicates 22,074 of those same articles under `dictionary_slug = 'newsum'`. Note that `scripts/lexicon/sum20_store.py` still falls back to `sum20_slovnyk_staging.db` on official misses, so that reader must be migrated before retiring the staging file.
4. **Uncompressed JSON in `data/atlas.db` (349.32 MB / 75.5% of DB):** `article_payloads.payload_json` (192.89 MB) and `enrichment.payload_json` (156.43 MB) compress to **30.06 MB (6.42×)** and **30.11 MB (5.20×)** respectively with Zstd-9 + 64 KiB dicts.
5. **Uncompressed `raw_html` in `data/movaua.db` (18.91 MB / 92.2% of DB):** Compresses **26.08×** to **0.72 MB** (`article_text` is only 0.23 MB).
6. **Other verified `sources.db` duplicates & slack:** `slovnyk_me_entries.snippet` (~200.6 MB + ~90 MB duplicate FTS index), `textbook_sections.full_text` (135.9 MB uncompressed rollup that duplicates `textbooks.text` content — must stay compressed/materialized while `search_sources` reads it directly), `esum_etymology_content` (25.9 MB dup of `esum_etymology_meta`), duplicate `text`/`definition` columns across legacy dicts (~145 MB), `slovnyk_me_lookup_misses` (118.6 MB negative HTTP-404 lookup/crawl cache), and **850.77 MB** of 4 KiB page-alignment slack across `sources.db` alone (**1,261.4 MB** combined across all 19 live dictionary/corpus SQLite DBs).

---

## 2. Retrieval Performance Today (Real Product Code Paths & MCP Handlers)

### 2.1 Benchmark Design & Cold-Cache Verification

- **Deterministic query sample (`n = 240`):** 80 common A1–A2 CEFR lemmas present in both ULIF and СУМ-20 mirror (`абетка`, `алкоголь`, `багет`, `безпечний`, …), 80 rare non-CEFR ULIF lemmas (`громадянський`, `бребоя`, `голяк`, `активнодіючий`, …), and 80 inflected VESUM forms (`word_form != lemma`, e.g., `айпади`, `антималярійній`, `афірмативних`, `бахчисарайською`, …). Plus `n = 60` FTS queries (30 common + 30 rare) and `n = 60` ЕСУМ/style-guide queries (30 known ЕСУМ hits + 30 rare).
- **Warm protocol:** Executed with the product interpreter (`.venv/bin/python`, `nice -n 10`) calling the exact functions in `scripts/verification/vesum.py`, `scripts/wiki/sources_db.py`, and async handlers in `.mcp/servers/sources/server.py`. Each benchmark ran **5 interleaved rounds** after warmup; reported figures are the median across rounds with full min–max p50 range, verified hit counts, and **0 errors**.
- **True OS-cold protocol (without root):** Copied `data/vesum.db` (and separately `data/sources.db` + `data/lexicon/cache/ulif_raw.sqlite`) to isolated task scratch, deleted immediately after each suite. Before **every** cold query, the SQLite connection was closed and `os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)` was called on the scratch copy. Real disk I/O was verified via `/proc/self/io` `read_bytes` deltas on every query. Live files were never evicted or modified.

### 2.2 Measured Warm & True OS-Cold Latencies (Product APIs & MCP Handlers)

| Product Code Path | Workload | Warm p50 (ms) | Warm p50 Range (5 runs) | Warm p95 (ms) | Warm Max (ms) | OS-Cold p50 (ms) | OS-Cold p95 (ms) | OS-Cold Median Disk Read |
| --- | --- | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| `vesum.verify_word` | 240 words × 5 (cold: 30) | **0.567** | 0.530–4.799 | 4.572 | 218.96 | **14.223** | 24.958 | 84.0 KB |
| `vesum.verify_words` (batch 60) | 4 batches × 5 | **2.334** *(39 µs/w)* | 1.680–4.513 | 4.307 | 8.66 | — | — | — |
| `vesum.verify_lemma` | 160 lemmas × 5 (cold: 30) | **0.574** | 0.540–1.244 | 1.032 | 29.14 | **23.146** | 37.072 | 90.0 KB |
| `vesum.inspect_word` | 240 words × 5 (cold: 30) | **0.685** | 0.617–0.766 | 1.750 | 61.45 | **11.512** | 54.467 | 184.0 KB |
| `sdb.get_ulif_word_records` | 80 lemmas × 5 (cold: 20) | **32.822** | 30.046–59.790 | **98.765** | 625.98 | **71.311** | 289.471 | 442.0 KB |
| `sdb.query_ulif_local` | 80 lemmas × 5 (cold: 20) | **6.089** | 5.412–6.339 | 52.925 | 267.01 | **27.100** | 57.556 | 176.0 KB |
| `sdb.query_sum20` | 80 lemmas × 5 (cold: 20) | **2.527** | 2.405–4.428 | 7.492 | 20.96 | **20.031** | 105.763 | 142.0 KB |
| `sdb.search_textbooks` | 60 queries × 5 (cold: 20) | **1.653** | 1.539–16.733 | 12.033 | 686.15 | **61.073** | 893.403 | 574.0 KB |
| `sdb.search_literary` | 60 queries × 5 (cold: 20) | **21.913** | 17.384–27.221 | **161.329** | 630.68 | **82.098** | 750.650 | 584.0 KB |
| `sdb.search_esum` | 60 queries × 5 (cold: 20) | **34.451** | 31.895–56.776 | 58.875 | 326.18 | **524.905** | 670.397 | **28,672.0 KB** |
| `sdb.search_style_guide` | 60 queries × 5 | **7.735** | 7.646–8.448 | 19.131 | 26.67 | — | — | — |
| `mcp.handle_verify_word` | 60 words × 5 | **1.414** | 1.155–1.533 | 3.068 | 13.99 | — | — | — |
| `mcp.handle_verify_lemma` | 60 lemmas × 5 | **1.511** | 1.270–1.879 | 2.990 | 7.27 | — | — | — |
| `mcp.handle_inspect_word` | 60 words × 5 | **1.116** | 0.967–1.383 | 2.476 | 9.35 | — | — | — |
| `mcp.handle_query_ulif_records(full)` | 30 lemmas × 5 | **34.161** | 28.162–76.625 | **110.712** | 1,215.79 | — | — | — |
| `mcp.handle_query_ulif_records(compact)` | 30 lemmas × 5 | **30.248** | 28.257–31.076 | 75.633 | 103.21 | — | — | — |
| `mcp.handle_query_sum20` | 60 lemmas × 5 | **3.026** | 2.332–3.550 | 16.729 | 173.37 | — | — | — |
| `mcp.handle_search_text` | 40 queries × 5 | **2.428** | 1.918–14.650 | 21.459 | 109.43 | — | — | — |
| `mcp.handle_search_literary` | 40 queries × 5 | **19.157** | 15.826–19.977 | 45.777 | 119.71 | — | — | — |
| `mcp.handle_search_esum` | 40 queries × 5 | **38.686** | 35.736–43.518 | 165.977 | 374.69 | — | — | — |

### 2.3 Profiled Root-Cause Limiters (`cProfile` + `EXPLAIN QUERY PLAN`)

1. **`resolve_store()` calls `psutil.disk_partitions()` on every single VESUM lookup (83.3% of profiled `verify_word`):**
   - `cProfile` over 240 `vesum.verify_word` calls (281 ms total under profiler): **234 ms (83.3%)** is inside `lu_machinery.storage.topology.resolve_store()` — specifically `_store_locality()` → `_fs_type_for_path()` → `psutil.disk_partitions()` (107 ms) plus `main_checkout_root()` / 1,440 `realpath()` calls (56 ms) and 2,160 `stat()` calls (35 ms). Only ~40 ms (~0.16 ms/call under profiler) is spent in SQLite.
   - Inside `mcp.handle_verify_word` (1.414 ms p50), `asyncio.to_thread` + POS filter validation + JSON/markdown formatting add another ~0.85 ms on top of `verify_word`.
2. **Read-time BeautifulSoup HTML re-parsing takes 92.7% of profiled `get_ulif_word_records` (32.82 ms unprofiled p50):**
   - `cProfile` over 20 `sdb.get_ulif_word_records` calls (1,604 ms total under profiler):
     - **1,023 ms (63.8%)** is inside `_derive_identity_from_raw()` → `parse_ulif_entry()` → `_article_identity()`, opening `ulif_raw.sqlite`, decompressing raw HTML, and running `BeautifulSoup` at read time.
     - **464 ms (28.9%)** is inside `correct_cached_ulif_relation_terms()`, parsing `raw_html` out of `ulif_dictua_sections.payload_json` via `BeautifulSoup`.
     - Total: **746 `BeautifulSoup()` instantiations for 20 lookups (~37 HTML parses per word!)**.
   - Furthermore, `mcp.handle_query_ulif_records` (`.mcp/servers/sources/server.py:4345-4356`) calls `get_ulif_word_records(words)` AND `read_ulif_local_copy()` sequentially, opening **two** brand-new SQLite connections and running `sqlite_master` / `PRAGMA table_info` catalog queries twice per call.
3. **Per-call connection churn & untuned SQLite PRAGMAs:** `query_ulif_local`, `get_ulif_word_records`, and `query_sum20` open and close a fresh SQLite handle on every call. `_open_conn` leaves `mmap_size = 0` and `cache_size = -2000` (2 MiB for a 7.90 GB DB), and `SerializedConnection` disables statement caching (`cached_statements=0`) under a single `RLock`.
4. **Full table scans on indexed dictionaries:**
   - `search_esum`: `replace(lemma, char(0x301), '') = ? COLLATE NOCASE` defeats `idx_esum_etymology_meta_lemma` → full `SCAN esum_etymology_meta` reading **28.7 MB from disk per cold query** (**524.9 ms** cold p50; **34.45 ms** warm p50).
   - `lookup_sum11_colonization_context`: `WHERE lower(word) = ?` defeats `idx_sum11_word` → full `SCAN sum11` (127,069 rows).
   - `search_style_guide`: reloads all 342 rows (1.31 MB) from SQLite on every query (**7.74 ms** warm p50) instead of caching in memory per generation.
5. **FTS5 overflow-page filter bottleneck:** `_fts_search` (`scripts/wiki/sources_db.py:3686-3698`) filters on `length(s.text) >= 300` and sorts `ORDER BY rank, s.id` where `rank` is the alias `bm25(fts_table, 5.0, 1.0)`. Filtering on `length(s.text)` forces SQLite to read multi-KB overflow pages for every matching document before discarding short chunks. We verified across all 202,712 rows (`literary_texts` + `textbooks`) that **`char_count` has 0 mismatches vs `length(text)`**, so filtering on `s.char_count >= 300` is 100% semantically equivalent and avoids overflow-page reads. Note that keeping the weighted `bm25(..., 5.0, 1.0)` alias and `s.id` tie-breaker preserves exact ranking semantics; switching to the hidden FTS5 `rank` column without explicitly configuring the FTS5 table's `rank` auxiliary function (`'bm25(5.0, 1.0)'`) would silently revert to unweighted BM25 and drop deterministic tie ordering.

---

## 3. Empirical Candidate Format Prototypes (Full Real Datasets)

Every candidate was built from the **complete live dataset** (no toy subsets) in an isolated scratch virtual environment (`duckdb 2.0.1`, `pyarrow 26.0.1`, `lmdb 3.0.0`, `marisa-trie 1.4.2`, `tantivy 0.27.0`, Python 3.14 stdlib `compression.zstd`). Warm latency is median across **5 rounds** (3 rounds for slow DuckDB/Parquet paths); OS-cold latency evicts every prototype file via `posix_fadvise(POSIX_FADV_DONTNEED)` before each cold query and records `/proc/self/io` `read_bytes`.

*Comparison note:* Prototype rows measure direct storage-engine queries (without `resolve_store()` or MCP handler overhead). The live product API baseline row is shown alongside them for end-to-end context, not as a 1:1 apples-to-apples engine comparison.

### 3.1 Workload A — VESUM Morphology (`verify_word` + `verify_lemma`, All 6,970,759 Forms / 442,458 Entries)

Every engine stored all 6,970,759 forms with exact clean-view filtering (`marker_mask & 84 == 0` for `bad | obsc | subst`) and achieved **0 parity mismatches** across all 240 `verify_word` and 160 `verify_lemma` reference queries.

| Candidate Format (Entry Point) | Disk Size (MB) | vs Live `vesum.db` | Build Time (s) | Warm `verify_word` p50 / p95 (ms) | Warm `verify_lemma` p50 / p95 (ms) | Cold `verify_word` p50 / p95 (ms) | Cold `verify_lemma` p50 / p95 (ms) | Cold Median I/O (word / lemma) | Parity Errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Live `vesum.db` (product API incl. `resolve_store`)** | 2,021.49 | 1.0× | — | 0.5670 / 4.5720 | 0.5740 / 1.0320 | 14.22 / 24.96 | 23.15 / 37.07 | 84 / 90 KB | ref |
| **SQLite Compact (direct SQL: `WITHOUT ROWID` + Zstd `paradigm_zstd`, 8 KiB pg)** | **457.28** | **4.4×** | 57.8 | **0.0063 / 0.0115** | **0.0207 / 0.0438** | **12.52 / 17.26** | **13.18 / 18.65** | 1,784 / 1,772 KB | **0** |
| **SQLite Dual-Index (direct SQL: `WITHOUT ROWID` on `entry_id` + covering `idx_forms_wff`)** | 706.39 | 2.9× | 60.4 | **0.0078 / 0.0144** | **0.0174 / 0.0421** | **7.81 / 14.97** | **8.83 / 16.53** | 1,132 / 1,400 KB | **0** |
| **MARISA-Trie (direct C++: `RecordTrie` wf + lem + Zstd meta)** | **100.65** | **20.1×** | 59.2 | **0.0028 / 0.0056** | **0.0254 / 0.0709** | 233.01 / 603.04* | 232.00 / 744.07* | 4,310 / 5,904 KB | **0** |
| **LMDB (direct C: binary packed `wf` + `lem` + `meta` sub-DBs)** | 527.22 | 3.8× | 58.4 | **0.0021 / 0.0037** | **0.0138 / 0.0360** | 1,113.41 / 1,612.06* | 1,140.85 / 1,794.06* | 10,420 / 10,420 KB | **0** |
| **DuckDB Native (direct SQL + ART indexes on `word_form` & `lemma`)** | 434.65 | 4.7× | 17.8 | 4.2576 / 12.9863 | 13.1456 / 67.9547 | 65.80 / 231.05 | 116.63 / 196.08 | 2,096 / 4,656 KB | **0** |
| **Zstd Parquet (direct DuckDB query, sorted by `word_form`)** | **53.06** | **38.1×** | **5.0** | 23.6576 / 147.4404 | 10.1390 / 32.3322 | 72.29 / 115.72 | — | 454 KB | **0** |

*\*MARISA-Trie and LMDB cold open times include loading the 442K-entry lemma string table into process RAM on handle open (one-time cost in a long-lived server; moving the lemma table into an on-disk sub-DB in LMDB would drop cold single-lookup time to ~5–10 ms at the cost of a second B+tree hop).*

**VESUM verdict:** **SQLite Compact (457.3 MB)** wins cleanly for production serving. It cuts disk footprint **4.4×** (saving **1.56 GB**), serves direct warm `verify_word` in **6.3 µs** and `verify_lemma` in **20.7 µs** (only 3–4 µs behind LMDB/MARISA-Trie — invisible beneath Python/MCP overhead), beats every non-SQLite candidate on cold start, adds **zero** new dependencies, and preserves 100% SQL + `open_readonly` + `generations.py` compatibility. **MARISA-Trie (100.7 MB)** is a proven optional future artifact only if compact CI/edge distribution is ever required. **Zstd Parquet (53.1 MB, 5.0 s build)** is ideal for offline dataset/archive exports and **unsuitable for online lookup** (3,755× slower than compact SQLite warm).

### 3.2 Workload B — ULIF DictUA Article by Lemma (All 269,269 Entries, 336,396 Sections, 4,742,272 Forms)

All 336,396 `ulif_dictua_sections` rows were separated from `raw_html` (**2,179.8 MB → 506.1 MB**) and compressed with Zstd-9 + a 64 KiB trained dictionary (**→ 110.7 MB**, **19.7×** reduction). All 3 prototypes measured the `detail="compact"` (stripped structured section + forms) read path and verified **0 mismatches** across all 160 sample lemmas (178 homonym entries, 451 sections, 3,257 forms). Retaining a lossless Zstd-9 dict cold column (`raw_html_zstd`) for default `detail="full"` compatibility adds a *projected* ~160–180 MB on disk without affecting `detail="compact"` lookup speed.

| Candidate Format (Entry Point) | Disk Size (MB) | vs Live ULIF (4,245 MB) | Build Time (s) | Warm p50 / p95 (ms) | Cold p50 / p95 (ms) | Cold Median I/O | Parity Errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Live `sources.db` (product API `sdb.get_ulif_word_records`, `full`)** | 4,245.00 | 1.0× | — | 32.8220 / 98.7650 | 71.31 / 289.47 | 442 KB | ref |
| **Live `sources.db` (product API `sdb.query_ulif_local`)** | 4,245.00 | 1.0× | — | 6.0890 / 52.9250 | 27.10 / 57.56 | 176 KB | ref |
| **SQLite-opt (direct SQL: relational `ulif_forms` + Zstd-9 dict `compact` sections, 8 KiB pg)** | **829.00** | **5.1×** | 289.7 | **0.0857 / 0.5403** | **17.46 / 42.87** | 1,932 KB | **0** |
| **LMDB (direct C: packed Zstd-9 dict `compact` article+forms bundle + `form_owners` sub-DB)** | **378.07** | **11.2×** | 164.7 | **0.0752 / 0.3596** | **8.68 / 19.30** | **112 KB** | **0** |
| **Zstd Parquet (3 `compact` files queried via DuckDB)** | **171.05** | **24.8×** | **44.2** | 54.9868 / 398.5175 | 243.71 / 630.14 | 18,404 KB | **0** |

**Key empirical insight on ULIF:** The size and cold-latency gap between relational SQLite-opt (**829.0 MB**, **17.5 ms** cold) and LMDB (**378.1 MB**, **8.7 ms** cold, **112 KB** I/O) is caused by **row layout, not engine overhead**: relational `ulif_forms` keeps 4.74M individual rows plus a 4.74M-row secondary index (~550 MB), whereas LMDB packs each entry's forms into one Zstd-dict frame per headword alongside a compact `form_unstressed → entry_ids` map. Applying that packed layout **inside SQLite** (per-entry `forms_zstd BLOB` + `ulif_form_owners(form_unstressed, entry_id) WITHOUT ROWID`, plus a cold `raw_html_zstd` column for default `detail="full"`) is *projected* to reach **~550–610 MB** (~390–430 MB compact core + ~160–180 MB `raw_html_zstd`) with ~0.08 ms direct warm / ~9–12 ms cold `compact` speed — keeping 100% SQLite compatibility, `open_readonly`, `generations.py`, and avoiding LMDB's `MDB_NOLOCK` read-only hazard. Paired packed-SQLite prototype verification is required as the first implementation step of Phase 1.

### 3.3 Workload C — Full-Text Search (`literary_texts` 145,820 + `textbooks` 56,892 = 202,712 Chunks)

All candidates indexed the exact same 202,712 prose chunks and returned BM25 top-10 full texts with `char_count >= 300` (60 queries × 5 rounds warm; 20 queries OS-cold via `posix_fadvise`). *Scope note:* This prototype benchmarked chunk-level `textbooks` (`search_textbooks`) and `literary_texts` (`search_literary`); it did **not** benchmark section-level `search_sources` (`textbook_sections.full_text`), which must be covered in Phase 1 parity tests.

| Candidate Format (Entry Point) | Disk Size (MB) | vs Live (1,060.1 MB) | Build Time (s) | Warm `textbooks` p50 / p95 (ms) | Warm `literary` p50 / p95 (ms) | Cold `textbooks` p50 / p95 (ms) | Cold `literary` p50 / p95 (ms) | Cold Median I/O (tb / lit) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Live `sources.db` (product API `sdb.search_textbooks` / `search_literary`)** | 1,060.07 | 1.0× | — | 1.653 / 12.033 | 21.913 / 161.329 | 61.07 / 893.40 | 82.10 / **750.65** | 574 / 584 KB |
| **SQLite `corpus_opt.db` (direct SQL: 16 KiB pg + Zstd-9 dict `text_zstd` + contentless FTS5 + `char_count`)** | **504.59** | **2.1×** | 125.7 | **0.307 / 1.324** | **0.322 / 3.310** | **35.61 / 481.00** | **31.48 / 1,250.08** *(1.67× slower cold p95)* | 4,212 / 3,168 KB |
| **Tantivy (direct Rust: inverted index + Zstd docstore)** | **517.89** | **2.0×** | **43.2** | **0.227 / 0.378** | **0.301 / 0.482** | 53.48 / **105.97** | **22.72 / 66.86** | 1,576 / 1,498 KB |
| **DuckDB FTS (direct SQL: `PRAGMA create_fts_index`)** | 1,025.26 | 1.0× | 67.4 | 118.086 / 203.771 | 537.518 / 1,242.446 | 590.87 / 816.18 | 2,842.74 / 3,592.86 | 167.7 / 748.8 MB |
| **Zstd Parquet (archival only, no FTS)** | **165.78** | **6.4×** | **10.9** | — | — | — | — | — |

**FTS verdict:**

- **SQLite `corpus_opt.db` (504.6 MB)** cuts chunk storage **2.1×** (`literary` text 449.3 → **153.0 MB** [2.94×], `textbooks` text 133.8 → **44.8 MB** [2.99×]), accelerates warm literary search **68× p50 / 49× p95**, cuts cold literary median **2.6×**, and requires **zero** new dependencies. However, note the measured trade-off: cold literary **p95 regressed 1.67×** (750.65 → **1,250.08 ms**) because 16 KiB pages + optimized FTS5 posting merges read larger contiguous blocks (**3.17 MB** median I/O vs 584 KB) on high-frequency common terms when completely evicted from page cache.
- **Tantivy (517.9 MB, 43.2 s build)** eliminates that cold-tail trade-off: its block-max WAND BM25 scoring skips low-scoring postings, delivering **0.48 ms direct warm p95** (6.9× better than tuned SQLite's 3.31 ms direct warm p95) and **66.86 ms direct cold p95** (**11.2× faster than live**, **18.7× faster than tuned SQLite**). Because steady-state MCP cache residency is not yet empirically measured on the product search path, Tantivy should remain an **optional Phase 4 sidecar** pending Phase 0 paired product benchmarks confirming whether MCP users hit the cold FTS5 tail.
- **DuckDB FTS** is disqualified (1,025 MB, 538 ms warm p50, 2.84 s cold p50, 749 MB disk read per cold query).

### 3.4 Suite D — Exact Full-Table Zstd-9 + 64 KiB Trained-Dict Compression Measurements

| Store :: Column | Rows Compressed | Uncompressed Payload (MB) | Zstd-9 + 64 KiB Dict (MB) | Compression Ratio | Build Time (s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `sources.db` :: `ulif_dictua_sections.payload_json` *(stripped)* | 336,396 | 506.10 *(2,179.80 raw)* | **110.70** | **4.57×** *(19.69× vs raw)* | 166.6 |
| `sources.db` :: `literary_texts.text` | 145,820 | 449.30 | **153.00** | **2.94×** | ~55 |
| `sources.db` :: `textbooks.text` | 56,892 | 133.80 | **44.80** | **2.99×** | ~16 |
| `sources.db` :: `sum20_mirror_articles.article_text` | 164,838 | 133.81 | **40.65** | **3.29×** | 13.3 |
| `sources.db` :: `slovnyk_me_entries.text` *(excl. `newsum`)* | 293,548 | 169.60 | **50.93** | **3.33×** | 42.4 |
| `sources.db` :: `sum11.definition` | 127,069 | 94.22 | **33.04** | **2.85×** | 15.6 |
| `atlas.db` :: `article_payloads.payload_json` | 27,471 | 192.89 | **30.06** | **6.42×** | 10.3 |
| `atlas.db` :: `enrichment.payload_json` | 191,771 | 156.43 | **30.11** | **5.20×** | 10.6 |
| `movaua.db` :: `movaua_articles.raw_html` | 580 | 18.91 | **0.72** | **26.08×** | 0.8 |

---

## 4. Recommendations, Source-of-Truth Invariants, Migration Plan, and Risks

### 4.1 Non-Negotiable Content & Authority Invariants

- **ULIF and ВЕСУМ are the authoritative sources of truth; nothing in any storage migration may alter, filter, drop, or reinterpret their lexical content.** Every migration must prove 100% content parity (form sets, stress marks, tags, markers, headwords, glosses, unchecked-entry status, and both `detail="full"` and `detail="compact"` ULIF outputs) via automated diff tests against the prior generation before activation.
- **Verbatim ULIF HTML remains preserved:** Full raw responses stay content-addressed in `data/lexicon/cache/ulif_raw.sqlite`, and section-level `raw_html` stays losslessly stored in a cold Zstd-9 dict column (`raw_html_zstd`) inside `ulif.db` so `query_ulif_records(detail="full")` reproduces byte-identical section HTML even when section HTML was written independently of a raw page.
- **СУМ-11 remains strictly quarantined** as labelled bad Soviet-era material (`soviet_colonization_context`, `sovietization_risk`, `sovietization_keywords`), never served as a modern source or check, and physically moved out of the hot agent-facing database into a dedicated read-only `data/sum11_archive.db` bound explicitly by the historical heteronym reader.

### 4.2 Recommended Target Format per Store

1. **`data/vesum.db` → Compact Tuned SQLite (457.3 MB measured, down 4.4× from 2,021.5 MB):**
   - Schema: `entries(entry_id PK, lemma, pos_id, source_location, paradigm_zstd)` + `idx_entries_lemma`, `pos_lookup`, `tags_lookup`, `forms_all(word_form_folded, entry_id, id, word_form, tag_id, marker_mask, source_comment) WITHOUT ROWID`, `form_markers(form_id, marker, origin, marker_class) WITHOUT ROWID`, `page_size = 8192`, `DELETE` mode `0444`.
   - Expose backward-compatible `forms` / `forms_all` views (or Python helpers in `scripts/verification/vesum.py`) so existing callers continue working without disruption.
2. **`data/sources.db` (7,899 MB) → Split into 4 Immutable `DELETE`-Mode SQLite Generations (projected ~1.64–1.85 GB total, down ~4.5×):**
   - **`data/ulif.db` (projected 550–610 MB):** Retain **all** `ulif_dictua_entries` rows (including all 6,457 `homonym_checked=0` entries so `unverified` and `partial_unverified` records are preserved identically), add pre-materialized parsed identity and corrected relation columns (eliminating read-time `BeautifulSoup`), store stripped `payload_zstd` + lossless cold `raw_html_zstd` (both Zstd-9 + 64 KiB trained dicts; `detail="compact"` never reads `raw_html_zstd`), pack per-entry `forms_zstd` + `ulif_form_owners(form_unstressed, entry_id) WITHOUT ROWID`, `page_size = 8192`.
   - **`data/dictionaries.db` (projected 380–460 MB) + relocated `slovnyk_me_lookup_misses` store (118.6 MB):** `sum20_articles`, `sum20_mirror_articles` (Zstd-9 dict `article_text`, derive/drop redundant `senses_json`), `slovnyk_me_entries` (drop `snippet` dup & `newsum` rows already in `sum20_mirror_articles`, Zstd-9 dict `text`, single-column FTS5), `esum_etymology_meta` (add indexed `lemma_folded`, convert `esum_etymology` FTS5 to external-content `content='esum_etymology_meta'` **together with updating `scripts/ingest/esum_load.py`** so reloads never leave stale FTS postings), legacy dicts (`grinchenko`, `frazeolohichnyi`, `balla_en_uk`, `dmklinger_uk_en`, `wiktionary`, `ukrajinet` without duplicate `text` columns), `puls_cefr`, `style_guide` (cached in RAM per generation), `ua_gec_errors`, `pravopys_*`, `page_size = 8192`. Move `slovnyk_me_lookup_misses` (118.6 MB) into a separate lookup/crawl-state DB kept bound to `search_slovnyk_me` (`scripts/wiki/sources_db.py:5076,5144`, `tests/test_slovnyk_me_tool.py`) so 404 suppression remains intact while decoupling crawl-miss writes from `dictionaries.db` generation rebuilds; its 118.6 MB footprint is counted in both summary totals.
   - **`data/corpus.db` (projected 665–725 MB):** `literary_texts`, `textbooks`, `textbook_sections` (retain ordered section rollups compressed as `full_text_zstd` so `search_sources` preserves identical section text and reranking child unit keys), `ukrainian_wiki`, `wikipedia`, `external_articles`, `historical_source_records`, `zno_*`, `resource_catalogue` with `page_size = 16384`, Zstd-9 64 KiB dict `text_zstd`, contentless FTS5 (`content=''`), and `char_count >= 300`.
   - **`data/sum11_archive.db` (projected 45–55 MB):** Quarantined read-only SQLite containing `sum11` (drop duplicate `text`, add indexed `word_folded`, Zstd-9 dict `definition` = 33.0 MB), physically separated from hot MCP serving; migrate `lookup_sum11_colonization_context` (`scripts/lexicon/sum20_lookup.py`) to bind this archive and project `definition` directly.
3. **`data/lexicon/cache/ulif_raw.sqlite` (1,148.8 MB) → Keep as-is:** Already optimal (10.6× Zstd-9 dict compression from its ~12.19 GB uncompressed HTML baseline).
4. **`data/atlas.db` (462.8 MB) → Keep SQLite + Zstd-9 dict compress `article_payloads` and `enrichment` (projected 95–110 MB):** Reuses the same stdlib `compression.zstd` dict helper; saves ~360 MB.
5. **`data/movaua.db` (20.5 MB) & `data/movne_pytannya.db` (7.6 MB) → Keep SQLite + Zstd-9 dict `raw_html` (projected 8.5–9.5 MB total).**
6. **`data/mphdict/` (337.3 MB) → Keep upstream `etym.db`, `mph_ua.db`, `synsets_ua.db`; compact `.mphdict-lookup.sqlite3`** (140.0 MB → projected ~65 MB via `WITHOUT ROWID` + 8 KiB pages).
7. **Staging & loose cache retirement (`data/sum20_slovnyk_staging.db` 908.1 MB, `data/sum20_staging.db` 9.3 MB, `data/lexicon/slovnyk_cache/` 569.5 MB, and 3 zero-byte dictionary stubs):** Retire/archive off hot `data/` **only after**: (a) switching `scripts/lexicon/sum20_store.py` fallback reads to `sum20_mirror_articles` and proving `enrich_manifest` / `tests/test_sum20_lookup.py` parity on official misses, (b) verifying ingestion completeness and offsite backups, and (c) obtaining explicit operator approval. If `slovnyk_cache/` must remain locally writable for ongoing crawls, pack it into a single Zstd-dict SQLite cache (Scenario B, ~110–140 MB).
8. **`data/lexdata.db` (architectural guardrail):** Keep `lexdata.db` restricted to derived L1/L2/L3 tables referencing immutable generation receipts of `ulif.db`, `vesum.db`, and `dictionaries.db`; **do not copy 11.7M raw ULIF/VESUM/SUM-20/VTS rows into `lookup_*` tables** (prevents ~5–8 GB of future duplication).
9. **Offline exports/analytics:** Use **Zstd Parquet** (53.1 MB VESUM, 171.1 MB ULIF, 165.8 MB prose corpus) when exporting datasets for analytical pipelines or open-model data builds; never use DuckDB/Parquet on live MCP lookup paths.

### 4.3 Phased Migration Plan

*Note: Destructive deletions of existing data files/staging caches and new multi-store topology layouts require the designated approvals specified in repository policy before execution.*

1. **Phase 0 — Zero-format-risk read-path fixes (1–2 days; immediate latency win):**
   - Cache `resolve_store()` locality/mount checks per `(store_name, resolved_path, mtime_ns)` instead of invoking `psutil.disk_partitions()` on every `verify_word` call.
   - Eliminate per-call connection churn and duplicate `read_ulif_local_copy()` opens in `get_ulif_word_records`, `query_ulif_local`, `query_sum20`, and `mcp.handle_query_ulif_records`; cache schema/metadata probes once per `(path, ino, mtime_ns)`.
   - Replace single-lock `SerializedConnection(cached_statements=0)` with thread-local read-only connections (re-enabling SQLite prepared statement caching safely per thread) and set `PRAGMA mmap_size = 2147483648` and `PRAGMA cache_size = -131072` in `_open_conn`.
   - Fix `_fts_search` to filter on `s.char_count >= 300` instead of `length(s.text) >= 300` while **preserving the existing weighted `bm25(fts_table, 5.0, 1.0)` + `s.id` ranking and tie-breaker contract** (any future `ORDER BY` change requires `EXPLAIN QUERY PLAN` proof and ordered top-k parity, e.g., by configuring the FTS5 table's `rank` auxiliary function to `bm25(5.0, 1.0)`).
   - Cache `style_guide` (342 rows) in memory per generation; fix `search_esum` and `lookup_sum11_colonization_context` index-defeating expressions (`lemma_folded` / `word_folded`).
   - Re-run paired warm & cold product benchmarks across all affected APIs (`verify_word`, `query_sum20`, `search_esum`, `search_style_guide`, `search_sources`, `search_literary`) to replace projections with measured product numbers.
2. **Phase 1 — Pre-materialize ULIF parsed fields + compact `sources.db` generation (3–5 days; ~5.5–6.0 GB saved):**
   - Persist `_derive_identity_from_raw` and `correct_cached_ulif_relation_terms` outputs during ULIF ingest/build so `get_ulif_word_records` performs **0** `BeautifulSoup` calls and **0** `ulif_raw.sqlite` reads on the hot path.
   - Move section `raw_html` into a lossless Zstd-9 dict cold column (`raw_html_zstd`) so `detail="compact"` never reads it while `detail="full"` returns exact verbatim HTML; retain all `homonym_checked=0` entries; apply Zstd-9 + 64 KiB trained-dict compression to `payload_zstd`, `article_text_zstd`, `text_zstd`, and `textbook_sections.full_text_zstd`; pack per-entry `ulif_forms` (verifying paired packed-SQLite size/latency first).
   - Drop `slovnyk_me_entries.snippet`, `newsum` duplicates, and legacy duplicate `text` columns; convert `esum_etymology` to external-content FTS5 **in the same PR that updates `scripts/ingest/esum_load.py`** to delete FTS rows before replacing metadata (or rebuild the external-content FTS index inside the same transaction) with a reload test proving replaced terms stop matching.
   - Publish via `publish_generation` after passing an automated parity suite covering: all 44 MCP tool handlers, ULIF `detail="full"` + `detail="compact"` + unchecked-only + mixed records (`tests/test_ulif_word_records.py`), section-level `search_sources` (including child reranking unit keys), and ЕСУМ volume reload.
3. **Phase 2 — Compact `vesum.db` shadow build & activation (2–3 days; 1.56 GB saved):**
   - Update `scripts/rag/build_vesum_shadow.py` to emit the compact normalized schema (`entries` + `paradigm_zstd` + `WITHOUT ROWID` `forms_all` + `marker_mask` + compatibility views), run full 6.97M-row parity verification (`verify_word`, `verify_words`, `verify_lemma`, `inspect_word`, `inspect_lemma`), and activate via `activate_vesum_db.py`.
4. **Phase 3 — Split `sources.db` into domain generations + compress `atlas.db`/`movaua.db` + migrate fallback readers & operator-approved cleanup (1–2 weeks):**
   - Register `ulif`, `dictionaries`, `corpus`, and `sum11_archive` in `lu_machinery/storage/topology.py` and `generations.py` (so updating `sum20` or `resource_catalogue` rewrites a ~400 MB generation instead of copying a 7.90 GB monolith).
   - Migrate `lookup_sum11_colonization_context` (`scripts/lexicon/sum20_lookup.py`, used by `scripts/lexicon/enrich_heteronyms.py`) to bind `data/sum11_archive.db` and project `definition` without selecting `text`, gated by `tests/test_enrich_heteronyms.py` parity.
   - Migrate `scripts/lexicon/sum20_store.py` fallback reads (used by `lookup_sum20_articles` and `enrich_manifest`) from `data/sum20_slovnyk_staging.db` to `sum20_mirror_articles`, gated by `tests/test_sum20_lookup.py` parity on official misses.
   - Apply Zstd-dict compression to `atlas.db` (`article_payloads`, `enrichment`) and `movaua.db`/`movne_pytannya.db` (`raw_html`).
   - Update `scripts/lexdata/schema.py` to link domain generations by receipt rather than duplicating raw tables.
   - Only after the fallback migrations above pass parity AND offsite backups are verified AND explicit operator authorization is granted, retire `sum20_slovnyk_staging.db`, `sum20_staging.db`, loose `slovnyk_cache/` files (or pack under Scenario B), and the 3 zero-byte dictionary stubs.
5. **Phase 4 (Optional, demand-driven only):**
   - Add a **Tantivy** FTS sidecar (~518 MB) only if corpus growth or cold-cache restarts make tuned SQLite FTS5's cold literary p95 (**1,250 ms**) a real user bottleneck.
   - Add a **MARISA-Trie** VESUM export (~101 MB) only if a self-contained edge/CI/WASM morphological checker becomes a product requirement.

### 4.4 Risk Register & Mitigations

| Risk | Severity | Mitigation |
| --- | --- | --- |
| **Silent lexical or contract drift in ULIF or ВЕСУМ** (e.g., losing `detail="full"` `raw_html` or `homonym_checked=0` unverified status) | Critical | Keep all `homonym_checked=0` entries and store lossless `raw_html_zstd`; run shadow-build + exhaustive automated parity tests across all 6.97M VESUM rows and 100% of ULIF entries (`full`, `compact`, unchecked-only, mixed) as a hard gate before `publish_generation` / `activate_vesum_db.py`. |
| **Breaking downstream enrichment or section-retrieval callers** (`enrich_manifest` СУМ-20 fallback, `search_sources` `textbook_sections.full_text`, `enrich_heteronyms` `sum11`) | High | Keep `textbook_sections.full_text_zstd` compressed rather than dropping section rollups; migrate `sum20_store.py` and `sum20_lookup.py` readers BEFORE retiring staging DBs or moving `sum11`; add `search_sources`, `tests/test_sum20_lookup.py`, and `tests/test_enrich_heteronyms.py` to migration parity gates. |
| **Stale ЕСУМ FTS5 postings on volume reload** after external-content conversion | High | Update `scripts/ingest/esum_load.py` in the exact same PR to delete old FTS postings before replacing `esum_etymology_meta` (or run FTS5 `'rebuild'` inside the reload transaction) and verify replaced terms stop matching in an automated reload test. |
| **Tuned SQLite cold FTS5 p95 regression** (750.65 → 1,250.08 ms on common literary terms) | Medium | Documented transparently in §3.3; direct-SQL warm p95 is 3.31 ms, but steady-state MCP cache residency is treated as an unverified hypothesis conditional on the Phase 0 paired product benchmark. Tantivy (66.86 ms direct cold p95) is benchmarked and ready as an optional Phase 4 sidecar if product-path measurements confirm cold-tail impact. |
| **Breaking direct-SQL consumers** across 213 `sources.db` / 105 `vesum.db` code references | High | Keep SQL compatibility views (`forms`, `forms_all`) during Phase 2 and introduce domain routing in `scripts/wiki/sources_db.py` behind existing helper functions before splitting files in Phase 3; audit direct SQL readers via `git grep` before retiring monolith tables. |
| **Zstd dictionary mismatch or corruption** on compressed BLOB columns | Medium | Follow the proven `scripts/lexicon/ulif_raw_cache.py` contract: store `dict_id` + SHA-256 in a singleton table inside the same immutable DB file, verify dictionary hash on load (`_checked_dictionary`), and fail closed on frame/digest mismatch. |
| **Cross-generation inconsistency or sandbox bind-mount mismatch** after splitting `sources.db` | Medium | Pin a generation manifest or per-request `reader_pin()` across `ulif.db`, `dictionaries.db`, and `corpus.db`; update `lu_machinery/storage/topology.py` and read-only sandbox bind-mount lists atomically in the same PR with fail-closed tests. |
| **Premature deletion of staging/raw caches** (`sum20_slovnyk_staging.db`, `sum20_staging.db`, `slovnyk_cache/`) | High | Never delete any bulk file without migrated fallback readers, verified offsite backup receipts, and explicit operator authorization. |
| **Operational hazards of rejected alternatives (LMDB / DuckDB / Tantivy)** | Medium | Rejected LMDB (`MDB_NOLOCK` corruption risk on accidental concurrent write, no SQL/FTS5, custom backup tooling) and DuckDB/Parquet (500×–3,700× slower point lookups) for serving; deferred Tantivy until cold FTS tail justifies a second storage engine and generation contract. |
