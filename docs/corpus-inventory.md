# Corpus Inventory — what's actually in our data

> **Read this when you need to know what source material we have** (for writing, review,
> verify_quote, RAG grounding, or deciding whether to scrape something new). Sessions
> kept re-discovering the corpus from scratch — this doc is the durable, current answer.
>
> **Last refreshed: 2026-07-31** (by querying `data/sources.db` directly and
> reconciling retained raw-source identities — see
> [§ Refreshing this doc](#refreshing-this-doc)). When the corpus grows, update this file
> AND `docs/best-practices/v7-design-and-corpus.md` §2 (the #M-11 SSOT cross-links here).

---

## TL;DR

- The live store is **`data/sources.db`** — a selector symlink to an immutable,
  read-only (`0444`) **9.4 GB SQLite + FTS5** generation sealed in **DELETE journal
  mode** with no sidecars (grown from 1.8 GB by the ULIF DictUA walk's cached entries
  and raw responses, 2026-09). The MCP `sources` server (port 8766) reads it; every
  `mcp__sources__*` tool, `verify_quote`, `search_literary`, etc. hit this store.
- **Published generations are sealed in DELETE mode by the generation publisher,
  and managed `store_writer` stages stay in DELETE mode; private pre-publication
  candidates may use WAL before sealing, and standalone non-Sources targets keep
  WAL.** Stage-aware in-process writers (including `fetch_ulif_homonyms.py parse`,
  `scripts.wiki.sources_db --migrate`, and pattern-A ingest/migration scripts)
  write to a private staged copy through `generations.store_writer`, which keeps
  the stage in DELETE mode, seals it (`0444`, no sidecars), and atomically
  switches `data/sources.db`. Candidate-based publishers (`build_sources_db.py`,
  which builds its temp DB in WAL and folds it back to DELETE, plus
  `resource_catalogue_ingest.py --publish` and `sum20_mirror_import.py`, whose
  candidate helper places the private candidate in WAL before handoff) publish
  through `publish_generation`, which seals the published generation to DELETE
  (`0444`, no sidecars). For standalone non-Sources databases
  (`store_kind == "other"`), `fetch_ulif_homonyms.py parse` and
  `build_sources_db.py` (`declare_wal`) set and assert `PRAGMA journal_mode=WAL`.
  Evidence readers (`build-words`, `words-verify`, `build-pack`, `pack-verify`)
  **pin one snapshot per session**: against published generations they hold an
  immutable file, so writers never block on them — see
  `docs/runbooks/storage-topology.md` § Journal mode.
- It holds **137.7K literary chunks + 55.0K textbook chunks + ~1M dictionary rows +
  22.4K wiki + Wikipedia** across ~27 content/dictionary tables.
- It is **BUILT from the bulk raw-source root** (SMB mirror preferred, Google Drive
  fallback), not from local scraper output under `data/`. That split is the #1
  gotcha — see
  [§ Architecture](#architecture--where-the-data-lives-the-1-gotcha).
- **What we have a LOT of:** chronicles (litopys/izbornyk), Грушевський, encyclopedias,
  authored literature (Франко/Нечуй/Гончар/Шевченко…), and dictionaries (СУМ-11, Грінченко,
  ЕСУМ, ukrajinet WordNet, Балла).
- **What's thin:** anonymous **folk genre primaries** (думи/колядки/щедрівки as verbatim
  texts) — only ~35 `narod` chunks (added 2026-06-15, #3193); the rich folk material is
  *embedded inside* scholarly works (Грушевський, Драгоманов, Костомаров, ЕУ), not standalone.

---

## Architecture — where the data lives (the #1 gotcha)

```
  scrapers (scrape_ukrlib.py, scrape_litopys.py, …)
        │ write jsonl →  data/literary_texts/        ← LOCAL repo (data/ is gitignored)
        │
        ▼
  build_sources_db.py  (scripts/wiki/)
        │ reads literary + textbooks ← GDRIVE_DATA  ←  bulk raw-source root (see below)
        │ reads external             ← data/external_articles/  (local)
        ▼
  data/sources.db  (9.4 GB SQLite + FTS5, DELETE generations)  ←  what the MCP `sources` server serves
                                                    (ALWAYS local — never open from SMB)
```

### Storage topology v1 (bulk root + local DB)

- **Active DB:** `data/sources.db` stays on the Mac repository volume. Sources MCP
  and ordinary tests depend on this local file; an SMB outage must not break them.
  `scripts/pre_commit/project_python.sh -I -m lu_machinery.storage status` reports its size, `journal_mode` (read from
  the SQLite header, no connection opened) and the `-wal` sidecar size.
- **Readers pin one snapshot per session.** `scripts/curriculum/evidence/sources.py` opens
  `sources.db` read-only with an explicit deferred `BEGIN` and keeps that read transaction
  for the whole build/verify; the identity a lock records is the digest of the rows it
  cites (`built_with.sources_db_scheme: rows-v2`), never a digest of the file. Published
  DELETE generations carry no `-wal` sidecar (`wal_bytes` is 0); on a standalone or
  legacy WAL database a pinned session prevents checkpointing past its read mark, so the
  reader still stops itself (`snapshot_limit`) if `-wal` exceeds 4 GiB or free disk on
  the data volume drops below 10 GiB (`lu_machinery/storage/generations.py`; env
  overrides `LU_EVIDENCE_WAL_CEILING_BYTES` / `LU_EVIDENCE_FREE_DISK_FLOOR_BYTES`).
- **Bulk raw-source root** (legacy name `GDRIVE_DATA` in `scripts/wiki/config.py`)
  is resolved by `lu_machinery.storage.topology.resolve_bulk_root`:
  1. `LU_BULK_ROOT` when marker-valid
  2. Windows **UkrainianData** SMB mirror
     (`…/raw-sources/learn-ukrainian-data`) when mounted and marker-valid
  3. Google Drive File Provider
     (`My Drive/Projects/learn-ukrainian-data` or `LU_GDRIVE_DATA`) when marker-valid
  4. Structured **unavailable** (no path guessing)
- **Markers:** both `literary_texts/` and `textbook_chunks/` must exist.
- **Status CLI (read-only):** `scripts/pre_commit/project_python.sh -I -m lu_machinery.storage status`
- **Windows mirror maintenance:** `lu_machinery/storage/windows/` (`rclone copy` only;
  verify before receipt). Full contract: [`docs/runbooks/storage-topology.md`](runbooks/storage-topology.md).

- **`GDRIVE_DATA`** is the bulk-root alias above (SMB preferred, Drive fallback).
  It contains 229 `literary_texts/*.jsonl` files and 158 public
  `textbook_chunks/grade-*/*.jsonl` files on the full mirror. Never commit an
  operator-specific mount path. This is the rebuild source of record.
- **⚠️ DIR MISMATCH:** scrapers write to LOCAL `data/literary_texts/`, but `build_sources_db.py`
  reads literary from **`GDRIVE_DATA/literary_texts/`**. A freshly-scraped jsonl in `data/`
  is **invisible** to a `--force` rebuild until it's also placed on the GDrive mount.
- **`build_sources_db.py --force`** does a **FULL destroy + rebuild** of `sources.db` from
  GDrive. It is **destructive**; only safe when the GDrive mount is fully present (it is, as of
  2026-06-15: 137,688 literary + 11 textbook grades). **`--dry-run` does NOT preview** on a
  populated DB — it short-circuits to the same "refuse without --force" message.
- The FTS tables (`literary_fts`, `textbooks_fts`, …) are **external-content FTS5** with only
  an `AFTER INSERT` trigger — no delete/update trigger. After any delete/bulk change, resync with
  `INSERT INTO <name>_fts(<name>_fts) VALUES('rebuild')`.

For the #4593 STEM books, follow the
[incremental textbook recipe](runbooks/stem-textbook-incremental-ingest.md),
including guarded acquisition, explicit database selection, and native-text
admission. A worktree database copy is not the live Sources MCP database.

### Safe recipe to ADD literary content (no destructive rebuild)

Used 2026-06-15 to land the expanded folk corpus (#3193) without a `--force`:
1. Scrape → `data/literary_texts/<source>.jsonl`.
2. **Copy the jsonl to `GDRIVE_DATA/literary_texts/`** (so a future `--force` keeps it).
3. **Incremental-insert** into the live `data/sources.db` in one transaction: back up the DB,
   `DELETE FROM literary_texts WHERE source_file=<src>`, insert rows via
   `scripts/wiki/sources.py::build_literary_row`, then `literary_fts('rebuild')`, commit.
4. Verify via the MCP: `mcp__sources__search_literary` / `verify_quote`.

### Reclaiming local disk — symlink a Drive-duplicated FILE (verify identity per file)

Some files in `data/` are byte-identical copies of what already sits on the Drive mount but were
never deleted locally. For a file **proven identical** to its Drive copy, replace the local file
with a **symlink to the streamed Drive copy** — it takes 0 local bytes when idle and materializes
on demand, so builds that read the **local** path (the dir-mismatch gotcha above) still work. This
is **per-file**, not per-directory: prove identity for each file; do NOT blanket-symlink a directory
(most `data/` subdirs are NOT pure duplicates — see caveat b).

Resolve the mount path the way the runbooks do — the env override is **`LU_GDRIVE_DATA`** (see
`scripts/wiki/config.py`), NOT `GDRIVE_DATA`:
```bash
GDRIVE="${LU_GDRIVE_DATA:-$(ls -d "$HOME/Library/CloudStorage/"GoogleDrive-*/"My Drive/Projects/learn-ukrainian-data" 2>/dev/null | head -1)}"
```
Recipe (used 2026-07-16 for `ubertext-freq/frequency.db`, 1.2 GB reclaimed):
1. **Prove byte-identical** (not just "exists on Drive"): `cmp -s data/<x> "$GDRIVE/<x>"` — or, for a
   very large file you trust, matching size **and** mtime via `ls -la`.
2. **Confirm valid + mount healthy:** e.g. `head -c 16` of a SQLite file reads `SQLite format 3`.
3. **Confirm nothing has it open:** `lsof data/<x>` is empty.
4. **Swap, keeping the local copy until verified:**
   ```bash
   mv "data/<x>" "data/<x>.localbak"
   ln -s "$GDRIVE/<x>" "data/<x>"
   ```
5. **Functional test (mandatory):** actually open/read it through the symlink (e.g. a `sqlite3
   SELECT`) — the reader must work. THEN `rm -rf "data/<x>.localbak"`. If it fails, `mv` the bak back.

**Caveats:** (a) A regenerating writer (e.g. `convert_phase2.py` DROP/CREATE/INSERTs `frequency.db`
from `ubertext_freq.csv.xz`) writes **through** the symlink to Drive; unlink first for a fresh local
rebuild. (b) **Directories are usually NOT pure duplicates.** As of 2026-07-16 only
`ubertext-freq/frequency.db` was proven identical; `literary_texts/` local (~27 files) is a partial
subset of Drive's source-of-truth (~232), and `native-reviewer-lessons/` + `raw/` diverge
(different tree/mtime). Verify each file — never trust the directory.

**Never symlink these — runtime-hot / build-essential, keep local:** `sources.db` (MCP `sources`
server), `vesum.db` (VESUM `verify_*`), **`embeddings/`** (dense reranker — `search_sources` defaults
to `unified_dense` → `rerank_candidates` → `data/embeddings/manifest.db` + shards), `mphdict/`,
`lexicon/` (offline Atlas/enrich/build deps).

---

## Table inventory (`data/sources.db`, 2026-07-31)

### Content corpora

| Table | Rows | MCP tool | What it is |
| --- | ---: | --- | --- |
| `literary_texts` / `literary_fts` | **137,723** | `search_literary` | Primary sources: chronicles, encyclopedias, authored literature, scholarly works, **folk primaries (35)**. See [breakdown](#literary_texts-breakdown). |
| `textbooks` / `textbooks_fts` | **54,127** (209 `source_file`s) | `search_text` | 48,341 public/external school-textbook rows across grades 1–11 plus 5,786 rows from **8 private ULP/Ohoiko refs** (foreign-student university books excluded per #10102) — see [§ Private reference sources](#private-reference-sources-textbooks). |
| `textbook_sections` | **40,151** | (internal) | Section hierarchy for textbook chunks. |
| `zno_documents` | **33** | (direct SQL) | ZNO/NMT booklet metadata (2010–2025, Ukrainian language). Ingest: `scripts/ingest/zno_ingest.py`. |
| `zno_tasks` / `zno_tasks_fts` | **1,646** | (direct SQL) | Parsed ZNO tasks from zno.osvita.ua; FTS on `stem`, `options_json`, `topic_tag`. Consumer: #4506 paronym/stress worksheets. |
| `ukrainian_wiki` / `_fts` | 22,385 | `search_sources` | Our OWN compiled wiki pedagogy (`wiki/**`), keyed by article slug + track. |
| `external_articles` / `external_fts` | 1,205 | `search_external` | Curated external articles + YouTube/blog transcripts (register/decolonization tagged). |
| `wikipedia` / `_fts` | 1,029 | `query_wikipedia` | Cached Ukrainian Wikipedia articles (+ a separate negative cache). |

### Textbook chunk stability & citation resolution invariant (#8403)

- **Root Cause Diagnosis (AC-01):** In earlier textbook ingestion pipelines, sequential chunk IDs (e.g. `_s0711`) were assigned linearly. Subsequent re-chunking, bounding recalculations, and curriculum cohort updates (such as foreign-student textbook exclusion per #10102) caused sequential IDs to shift across ingestions. As a result, 93 historical B2 grammar wiki registries (`wiki/grammar/b2/*.sources.yaml`) cited obsolete chunk IDs.
- **Stable Citation Strategy (AC-02):** Per the accepted decision in `docs/epics/fresh-build-plan-schema.md`, authentic text citations must never rely solely on transient sequential chunk IDs. Citations are anchored by **verbatim text + content hash + (source file, page)**. In `tests/test_citation_resolution_invariant.py`, `registry_entry_resolves_to_sources_db` resolves textbook entries by `chunk_id` in `textbooks`, `section_id` in `textbook_sections`, and `id` in `textbooks`.
- **CI-Visible Fixture Guard (AC-04):** Because `sources.db` is an uncommitted local asset not mounted in CI, `test_citation_resolution_fixture_guard` runs an in-memory SQLite fixture guard in CI verifying resolution and rejection of dangling citations without requiring a full database download. In full environments, `test_published_citations_resolve_invariant` validates all published articles.
- **Corpus Inventory (AC-05):** Verified counts for active textbook holdings as of 2026-10-11 (issue #8403): 54,127 chunks across 209 distinct `source_file`s and 40,151 sections.

### Curated listening and reading catalogues (#9409)

`resource_catalogue` / `resource_catalogue_fts` indexes metadata from every entry
in these files under `docs/resources/`: `podcasts/podcast_db.json`, all three
`podcasts/raw_lists/*.txt` lists, `podcasts/ulp_mapping.yaml`,
`external_resources.yaml`, `ulp-resources.yaml`, `ulp-alphabet.yaml`, `ulp-articles-index.yaml`,
`ulp-article-mappings.yaml`, `trusted_sources.yaml`, and the `dobraforma`,
`talkukrainian` and `verba` article catalogues. Internal trusted-source collections
use `sources://collection/...` locators; they have no HTTP link check.

Run the incremental metadata ingestion with an explicit **local** database:

```bash
<shared-project-python> -m scripts.ingest.resource_catalogue_ingest \
  --ingest --db data/sources-copy.db
```

For rehearsals, first create a consistent SQLite backup of the active database;
do not copy a running WAL database's main file alone. `--no-network` skips new
HTTP requests and retains previous checks. The script creates the table and FTS
idempotently, replaces only catalogue rows in one transaction, and reports each
file's input entries and distinct output URLs. Every original locator, title and
module mapping survives URL deduplication. `rows_out` per file overlaps other
files; only the global count represents distinct resources. After a full corpus
rebuild, rerun this incremental ingest as for the separately ingested ZNO tables.

To change the Sources store itself, publish a new generation instead (#9471). The
mode follows the СУМ-20 mirror importer (`scripts/ingest/sum20_mirror_import.py`)
and the generation layout in `docs/runbooks/storage-topology.md`:

```bash
<shared-project-python> -m scripts.ingest.resource_catalogue_ingest --ingest --publish \
  --store <selector> --expect-generation <selected generation name> \
  --expect-input-sha256 <catalogue input digest>
```

- **Bindings.** `--store` names the selector explicitly; there is no default and no
  environment override. The primary checkout's store is accepted only from the
  primary checkout, and any other directory under its `data/` is refused.
  `--expect-generation` must equal the generation the selector selects (see
  `scripts/pre_commit/project_python.sh -I -m lu_machinery.storage generations --store <selector>`). The input digest is
  `sha256sum` over every catalogue file in the module's `CATALOGUES` order, run
  from the repository root and piped to `sha256sum` again. The run reads each file
  once and parses those same bytes, so a change after the check cannot be ingested.
- **Sequence.** It takes the store writer lock without lifting the selected
  generation, so a busy lock is refused. It then checks the bindings and that the
  generation is held read-only. Before copying, it needs room for two generations
  plus the publisher's free-disk floor and WAL allowance. That covers the
  candidate, the publisher's own guard, and a later `restore-generation`. It takes
  an online SQLite backup of the complete selected database into a candidate beside
  the selector and runs this ingest on the candidate only. The candidate must pass
  a full `integrity_check`, an unchanged schema and row-count inventory of every
  non-catalogue table, an unchanged full-row `external_articles` digest, FTS row
  coverage and source-entry reconciliation. After candidate verification (the
  helper places the private candidate in WAL to clear sidecars) and the repeated
  space check with actual sizes, `publish_generation` checkpoints and seals the
  candidate to DELETE (`0444`, no sidecars) and switches the selector under the
  same lock.
- **Outcomes.** It prints one JSON object. Exit 0 means published, with the new
  and previous generation names. Exit 1 means the ingest or verification failed,
  and exit 2 means the run was refused. In both cases the selection is unchanged,
  the candidate is removed, and the output reports the generation actually
  selected. Exit 3 means the selector switched, then a later step failed. The new
  generation is selected; reconcile through the publisher or `restore-generation`.
  Never re-run the ingest. Nothing is retried automatically.
- **Rollback.** The previous generation is retained and held. Restore it with
  `scripts/pre_commit/project_python.sh -I -m lu_machinery.storage restore-generation --store <selector> <previous generation path>`.

Live activation is still an operator-approved driver operation. It needs
data-owner approval, the current production GO and the SRE preflight; merging this
mode does not activate it.

Use **`mcp__sources__search_resources`** with `query`, `kind`, `level`, `module`,
`free_only` and optionally `live_only` and `mode`. The default `mode: text`
searches full text even for one-letter words; empty text queries browse using filters.
Only explicit `mode: letter` uses the evidenced letter index, accepting a single
letter. Curriculum curation selects letter mode only for letter requirements.
The `letters` and `letter_evidence` columns preserve publisher-evidenced pairings
from `ulp-alphabet.yaml`; `access_evidence` records the evidence required for
`access: free`. Databases missing these columns require re-ingestion before any
resource search; the driver backs up and re-ingests the live database immediately
after merge.
Levels reflect explicit catalogue levels and module prefixes; absence stays
unknown. Module IDs preserve existing catalogue mappings rather than claiming
they match a current lesson plan. Results use `sources.tool-result.v1` and carry
source-entry provenance, HTTP status and UTC check date. `free_only` requires
an explicit free resource or free audio fact; missing access stays `unknown`.
It does not prove present availability or include premium notes. `live_only`
requires a recorded successful HTTP check, whose date remains visible.
Ingest classifies each link with the evidence pack's honest identifying checker
(bounded retries, `Retry-After`): `link_check` is `live`, `dead_link` (404/410),
`bot_blocked` (401/403), `unverifiable` (other statuses, exhausted retries or
connection failures), `not_applicable` (`sources://`) or `not_checked`.

ULP/FMU rows have `access: mixed`, `audio_access: free` and `notes_access: premium`.
Podcast page aliases (`/lesson/2/`, `/episode2/`) share a canonical URL.
Existing `external_articles` text is linked by normalized URL (including
catalogue-related URLs) or ULP/FMU series and episode identity. Its text joins the
FTS index; `discovery_evidence` records the chunk, source file, URL and relation.
Ukrainian queries therefore match stored source text rather than keyword aliases.
The ingest reports `linked_resources`; it downloads no media, article bodies or
premium material. Linked text is discovery evidence, not independent audio or
word-level timestamp verification.

Responses return at most 20 hits with a short prose summary and structured hits.
Each row is bounded to 24 KiB; provenance list budgets total 3,584 UTF-8 JSON bytes.
Other metadata lists have 512-byte budgets and scalar strings have 256-byte
budgets. Lists retain complete-record prefixes with total counts and truncation
flags; full provenance remains in the database. Before catalogue ingestion the
tool returns `status: error`, `error_code: resource_catalogue_missing`.

### Dictionaries & lexical resources

| Table | Rows | MCP tool | What it is |
| --- | ---: | --- | --- |
| `sum11` | 127,069 | none: closed to agents | СУМ-11, made under Soviet occupation to push Ukrainian toward Russian. Read by the Sovietization scan and the Atlas warning box. |
| `esum_cognate_forms` | 134,836 | None (no MCP consumer; see decision record) | ЕСУМ cognate/related forms (historical 134k forms preserved under frozen contract; see `docs/decisions/2026-10-11-esum-cognate-forms-foreign-key-triage.md`). |
| `esum_etymology` / `_meta` | 36,177 | `search_esum` | ЕСУМ etymology (vols 1–6, А–Я; exact lemma + FTS5 body search). |
| `ukrajinet` | 122,441 | `search_synonyms` | Ukrajinet WordNet synsets (⚠ largely auto-translated from English WordNet). |
| `balla_en_uk` | 78,704 | `translate_en_uk` | Балла EN→UK translations. |
| `grinchenko` | 67,275 | `search_grinchenko_1907` | Грінченко 1907 historical dict (pre-Soviet attestation). |
| `wiktionary` | 50,278 | (via `search_sources`) | Wiktionary entries (+ `wiktionary_etymology` 4). |
| `dmklinger_uk_en` | 30,111 | (UK→EN) | dmklinger UK→EN dictionary. |
| `frazeolohichnyi` | 24,683 | `search_idioms` | Фразеологічний — idioms & set expressions. |
| `ua_gec_errors` / `_fts` | 8,937 | `search_ua_gec_errors` | UA-GEC human-annotated error→correction pairs (calques/cases/gender). |
| `puls_cefr` | 5,939 | `query_cefr_level` | PULS CEFR vocabulary (A1–C1). |
| `style_guide` | 342 | `search_style_guide` | Антоненко-Давидович structured entries (Russianism/calque authority). |
| `grinchenko`/`goroh_etymology` | 41 | — | Горох etymology stubs (small). |
| `paronyms_cache` | 6 | — | Paronym pair cache. |

### ULIF DictUA: complete local copy, one refresh path (2026-10-28)

We hold the whole ULIF «Словники України» register locally, so every Sources ULIF tool
(`query_ulif`, `query_ulif_synonyms`, `query_ulif_antonyms`, `query_ulif_phraseology`,
`query_ulif_records`) answers from `data/sources.db` alone and never calls
`lcorp.ulif.org.ua`.

| Table | Rows | What it holds |
| --- | ---: | --- |
| `ulif_dictua_entries` | 269,269 | 262,812 register entries from the walk (`homonym_checked = 1`; 262,735 `ok`, 77 `parse_error`), plus 6,457 rows left by the retired per-query cache, which the tools ignore. |
| `ulif_dictua_sections` | 336,396 | Paradigm, synonym, antonym and phraseology groups. |
| `ulif_forms` | 4,742,272 | Stressed inflected forms derived from the paradigms. |
| `ulif_forms_failures` | 59 | Register entries whose article is empty in the source (`empty_visible_article`). |
| `ulif_forms_build` | 1 | Build receipt: `complete`, parser `ulif-forms-v4`, 262,753 of 262,812 entries built, finished 2026-09-30T06:22:48Z, with a source fingerprint. |

A word that is not a register headword gets an authoritative `not_found`, which cites the
build receipt (`local_copy`). It says whether the entry is one of the 59 build failures, and
names the headwords the word is an inflected form of. If the receipt is not complete, a miss
is `unavailable` instead.

**The one supported refresh path** is the DictUA register walk followed by the forms build:

```bash
.venv/bin/python -m scripts.lexicon.runner.fetch_ulif_homonyms walk \
    --state-dir batch_state/ulif-homonyms/state --db data/sources.db --delay 1.0
.venv/bin/python -m scripts.lexicon.runner.fetch_ulif_homonyms parse \
    --state-dir batch_state/ulif-homonyms/state --db data/sources.db
.venv/bin/python -m scripts.lexicon.runner.ulif_forms build --db data/sources.db
```

`fetch_ulif_homonyms run` refetches named spellings through the same client. No other code
fetches DictUA.

### Sources MCP tool backing (2026-10-28)

Which store answers each Sources tool. Counts are live `sqlite3 -readonly` results.

| Tool | Backing | Evidence |
| --- | --- | --- |
| `query_ulif`, `query_ulif_synonyms`, `query_ulif_antonyms`, `query_ulif_phraseology`, `query_ulif_records` | Complete local copy | ULIF tables and build receipt above. |
| `verify_word`, `verify_words`, `verify_lemma`, `inspect_word`, `inspect_words`, `inspect_lemma`, `check_modern_form` | Complete local copy | `data/vesum.db` 6,632,807 forms / 408,202 lemmas; receipt `vesum_build_metadata`. |
| `verify_stress`, `verify_stresses` | Complete local copy | `ukrainian-word-stress` trie plus `ulif_forms` (receipt above); the orthoepy overlay is the partial `slovnyk_me_entries` cache. |
| `check_text`, `vet_vocabulary`, `check_russian_shadow` | Local | VESUM, ULIF forms, `ua_gec_errors` 8,937, `puls_cefr` 5,939, `sum20_articles`, `slovnyk_me_entries` (СУМ-20 and ВТС copies), pymorphy3. |
| `query_pravopys` | Complete local copy, live fallback | `pravopys_paragraphs` 168 of 168 (receipt `pravopys_sources`); 2019.pravopys.net only when the store is unavailable. |
| `search_sources`, `search_text`, `search_literary`, `search_external`, `get_full_text`, `get_chunk_context`, `verify_quote` | Local curated corpora | `textbook_sections` 40,151; `textbooks` 54,127; `literary_texts` 137,723; `external_articles` 1,242; `wikipedia` 1,029; `ukrainian_wiki` 22,385. |
| `search_grinchenko_1907`, `search_esum`, `search_idioms`, `search_synonyms`, `translate_en_uk`, `search_style_guide`, `query_cefr_level`, `search_ua_gec_errors` | Local | `grinchenko` 67,275; `esum_etymology` 36,177; `frazeolohichnyi` 24,683 + ULIF sections; `ukrajinet` 122,441; `balla_en_uk` 78,704; `style_guide` 342; `puls_cefr` 5,939; `ua_gec_errors` 8,937. No completeness receipts. |
| `query_sum20` | Partial local copy | `sum20_articles` 2,380 (crawl checkpoint: 2,282 ok, 72 not_found, 1 transient). |
| `query_wikipedia_cached` | Partial local cache | `data/wiki_cache.db` 8 rows plus `wikipedia` 1,029. |
| `search_slovnyk_me` | Partial local cache, then network | `slovnyk_me_entries` 145,191 + `slovnyk_me_lookup_misses` 245,879; live slovnyk.me when `live` is true (default). |
| `search_heritage`, `verify_source_attribution` | Local, then network | Local dictionaries, then live slovnyk.me (and Wikipedia for attribution). |
| `query_grac` | Partial local snapshot, then network | `data/grac_frequency.db` 42,110 lemma items, checkpoint `complete=0` (expected 1,147,918); concordance and collocations are live only (sketch.uacorpus.org). |
| `query_wikipedia` | Network, cache first | uk.wikipedia.org after `wiki_cache.db` and `wikipedia`; writes the cache. |
| `query_r2u`, `query_e2u`, `query_slovnyk_me` | Network | r2u.org.ua, e2u.org.ua, slovnyk.me; no local copy is read. |
| `search_resources`, `word_card`, `collection_stats`, `mcp_server_identity` | Local metadata / computed | `resource_catalogue` 1,086; the pinned word-card release; table counts; file hashes. |

**Network-backed tools whose source we already hold completely:** `query_slovnyk_me` with
`dict=newsum`, and the `newsum` part of `search_slovnyk_me`. The whole slovnyk.me СУМ-20
mirror is in `data/sum20_slovnyk_staging.db` (`sum20_slovnyk_articles` 164,838, checkpoint
164,838 complete), but neither tool reads it. `query_pravopys` is already local-first. No
other network-backed tool has a complete local copy: r2u, e2u, GRAC, Wikipedia and the
non-newsum slovnyk.me dictionaries are held partially or not at all.

### Usage advice & word pairs (lexicon / style grounding)

| Database | Tables | Ingest module | What it is |
| --- | --- | --- | --- |
| `data/movne_pytannya.db` | `movne_pytannya_issues`, `movne_word_pairs` | `scripts.ingest.usage_advice_ingest` | Glavcom «Мовне питання» archive by Olha Vasylieva (~48 issues, ~200 reader Q&A word/usage pairs with rationale, preferred vs incorrect forms). |
| `data/movaua.db` | `movaua_articles`, `movaua_usage_pairs` | `scripts.ingest.usage_advice_ingest` | Мова – ДНК нації (mova.ua / ukr-mova.in.ua, ~582 articles, structured pairs across anti-surzhyk, paronyms, orthography, stress, synonyms, idioms). |

### Private reference sources (`textbooks`)

Owned books and premium notes are private references for grounding and pedagogy
research. Their raw files, extracted JSONL and digest receipts stay outside the
repository. The committed `registry/sources/owned-rights.yaml` is a mandatory
publication overlay: `owned_cite_only` permits a Resources credit but refuses any
printed quote; `private_permission` refuses both quotes and citations, with typed
errors. Pack claims and injected textbook-selection registries cannot override it.
An unreadable or malformed rights record also fails publication closed.

The private inventory is the denominator (23 work rows at the #9581 intake).
Existing Ohoiko word/verb books and the pronunciation reference retain their
`source_file`; ULP Seasons 1–6 retain `ulp-N-00-lesson-notes`. New sources use
`owned-<inventory-id>`. The inventory also covers workbooks and transcripts,
premium text packs and charts, readers and children's books, and two private
teacher-material sets, used with permission. Teacher identities are absent from
public records and corpus metadata. Audio, decks, derived study files and an
intentional missing source have explicit skip states.

Regenerate against a local backup before applying to the active corpus:

```bash
<shared-project-python> -m scripts.ingest.owned_books_ingest \
  --inventory <private>/INVENTORY.yaml --out-dir <private>/jsonl \
  --db <local>/sources-copy.db
<shared-project-python> -m scripts.ingest.owned_books_ingest \
  --inventory <private>/INVENTORY.yaml --out-dir <private>/jsonl \
  --db <local>/sources-copy.db --check
```

The sibling `drive-ukrainian/` directory holds inventory-matched inputs. Extraction
supports PDF, DOCX, EPUB spine order, PPTX presentation order and UTF-8 CSV text,
including ZIP
members and one nested archive level. Oversized members, unreadable documents,
missing expected files and PDF pages without text remain accounted for; predominantly
scanned PDFs and validated JPEG image pages require OCR. Available text is ingested even when another file is
missing, but the row remains an error and `--check` fails. PDF pages with more than
20% letters outside Ukrainian and ASCII English are reported as `garbled_text_layer`
and withheld for OCR; clean pages remain ingestable. The same classifier filters
extracted slides and other text units. Zero-letter pages count as
`page_no_text`. Garbled pages are excluded from the scanned-PDF threshold.
An `already_ingested` row supplies either `source_file` or a nonempty, unique
`source_files` list. Every identity must exist in the corpus and rights record.
Before extraction or cached-artifact reuse, each new identity must have a rights
record matching the inventory's class; missing or mismatched records fail closed.
ULP premium packs map to the six existing season identities without new extraction.
Unknown ingest modes fail with `unknown_ingest`. Terminal `/**` globs select all
regular files recursively; `.DS_Store` and AppleDouble (`._*`) metadata are ignored
on disk and in archives. Owner-only password PDFs remain extractable and carry
`owner_restricted: true` accounting; user-password PDFs are refused as `encrypted`.
Within each work, NFC-normalised, whitespace-collapsed file text is hashed with
SHA-256 before chunking. Identical files and files wholly contained in an earlier
retained file add no chunks and point to the earliest donor as `duplicate_of:f<index>`
(including archive-member indexes). The same applies when every non-empty
normalised page or slide equals a unit in one earlier retained file, regardless
of order. A file with even one new unit stays fully retained; individual units
are never removed. Empty text retains its no-text accounting;
partially overlapping files remain ingestable. CSV
text retains serialized rows, separators and quotes without guessing its dialect.

Unchanged reruns make no writes. A changed input digest is `stale_input` until
`--force` explicitly replaces that work's JSONL, corpus rows, FTS entries and
section links. `--dry-run` extracts and accounts without writes; `--only ID`
selects one work. Accounting exposes only inventory ids, numeric file/page
locators, counts and statuses. The driver owns backup, live application, Sources
restart and MCP verification; rehearsal on a copy does not establish live delivery.

> Also available separately (not in `sources.db`): **VESUM** morphological dict at `data/vesum.db`
> (409K lemmas / 6.7M forms) via `verify_word`/`verify_words`/`verify_lemma`; **stress dict** (2.7M
> forms) via `ukrainian-word-stress`. Full Antonenko PROSE (169 chunks) lives in `textbooks`
> under `source_file='antonenko-davydovych-yak-my-hovorymo'` — pair with `style_guide` for any
> Russianism check (the structured 342 misses the prose discussion).

---

## `literary_texts` breakdown

### By genre (137,723 chunks)

| Genre | Chunks | | Genre | Chunks |
| --- | ---: | --- | --- | ---: |
| scholarly | 40,480 | | drama | 1,183 |
| prose | 33,186 | | letters | 1,175 |
| chronicle | 18,777 | | legal | 1,022 |
| poetry | 14,184 | | diary | 939 |
| encyclopedia | 11,459 | | fable | 832 |
| philosophy | 2,954 | | documents | 635 |
| polemic | 2,844 | | hagiography | 425 |
| biography | 2,446 | | religious | 379 |
| anthology | 1,624 | | travelogue | 335 |
| memoir | 1,442 | | rhetoric / reference / grammar | ~855 |
| | | | **folk** (carol/duma/spring/harvest/historical_song) | **35** |

### Key sources (by `source_file` / `work`)

- **Chronicles (litopys.org.ua / izbornyk):** Іпатіївський (1,865), Величко (1,678+1,676), Новгородський
  (1,120), Лаврентіївський (1,033), Київський, Самовидець, ПВЛ, Литовсько-білоруські літописи.
  Scraped by `scrape_litopys.py` / `batch_scrape_izbornyk.py`. (litopys.org.ua = izbornyk.org.ua,
  HTTP only, confirmed live 2026-06-15.)
- **Грушевський** «Історія України-Руси» — all volumes (~14K chunks).
- **Encyclopedias:** Українська літературна енциклопедія (5,555), Енциклопедія українознавства (3,242),
  Шевченківський словник (2,420).
- **Authored literature (ukrlib бібліотека):** Франко (4,466), Нечуй-Левицький (4,370), Гончар (3,975),
  Самчук (3,804), Лепкий (2,236), Багряний (1,877), Кобилянська (1,750), Шевченко (1,166), Хвильовий,
  Мирний, Йогансен, Довженко, Сковорода, Прокопович, Вишня, Грінченко… (`source_file=ukrlib-<author>`).
- **Folk scholarship:** Костомаров «Слов'янська міфологія» (958), + folk attestations embedded in
  Грушевський / Драгоманов / ЕУ (this is where most folk *verbatims* actually live).
- **Folk primaries (standalone):** `ukrlib-narod-dumy` — 35 chunks / 29 works (думи, колядки, щедрівки,
  веснянки, жниварські, історичні пісні). Added 2026-06-15 (#3193). Scraper: `scrape_ukrlib.py --narod`.

---

## How to query the corpus

- **Prefer the MCP tools** (see table above). Start with `mcp__sources__search_sources` (unified) or
  scope with `search_literary` / `search_text` / `query_sum20` / `search_esum` / etc.
- **Verify a quote is real:** `mcp__sources__verify_quote` (returns confidence + chunk_id).
- **Direct SQL** (forensics / counts):
  ```bash
  .venv/bin/python -c "import sqlite3; d=sqlite3.connect('data/sources.db'); \
    print(d.execute(\"SELECT COUNT(*) FROM literary_fts WHERE literary_fts MATCH 'щедрівочка'\").fetchone())"
  ```

## Known gaps & caveats

- **#6107 — recovery and lineage baseline:** the
  [existing-corpus audit](research/EXISTING_CORPUS_ASSET_RECOVERY_AND_LINEAGE_AUDIT.md)
  and machine-readable ledger reconcile all 229 literary JSONL source stems to
  the 229 database groups, separate 49,193 public textbook rows from 5,786
  private rows, and identify two database textbook sources whose raw chunk was
  unresolved at that snapshot. The later
  [training-usability decision](research/UKRAINIAN_CORPUS_TRAINING_USABILITY_DECISION.md)
  found source locators on all 137,723 literary raw rows and verified retained
  textbook chunks, PDFs, selection metadata, and URL mappings. The operator
  approved local research and model learning after required preprocessing;
  raw-source redistribution and publication remain separate decisions.
- **#4594 — deterministic gap audit:** see
  [docs/corpus-gap-audit.md](corpus-gap-audit.md) for the 2026-07-06 register × domain ×
  CEFR/track evidence table and DRAFT consumer-driven acquisition queue.
- **#2901 — `source_url` dropped during ingestion:** ~92% of
  `literary_texts` database rows have NULL `source_url`, but all 137,723 raw
  literary JSONL rows retain `source_url` or `source`. Restore links from the
  raw records; do not classify these rows as source-unknown.
- **Folk genre primaries are thin** — standalone folk texts are only the 35 narod chunks; the rest of
  folk is embedded in scholarly works. Expanding the narod scrape further (more genres: байки, вертеп)
  or ingesting Грушевський/Драгоманов folk anthologies as tagged primaries would deepen #3162.
- **СУМ-11 Sovietization** (~5.6% flagged) and **ukrajinet auto-translation** — see the
  `mcp-sources-and-dictionaries` rule for the per-tool caveats.
- **Dir mismatch** (scraper-local vs builder-GDrive) — see
  [§ Architecture](#architecture--where-the-data-lives-the-1-gotcha).

## Refreshing this doc

```bash
# row counts per table:
.venv/bin/python -c "import sqlite3; d=sqlite3.connect('data/sources.db'); \
  print([(t,d.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]) for (t,) in \
  d.execute(\"SELECT name FROM sqlite_master WHERE type='table'\") if not t.endswith(('_fts','_config','_data','_docsize','_idx','_meta'))])"
# curated view: mcp__sources__collection_stats
# literary by genre: SELECT genre,COUNT(*) FROM literary_texts GROUP BY genre ORDER BY 2 DESC;
```
After refreshing, bump the "Last refreshed" date at the top and re-sync `v7-design-and-corpus.md` §2.
