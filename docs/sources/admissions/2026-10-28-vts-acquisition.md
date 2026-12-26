# ВТС acquisition source snapshot

This snapshot binds the unattended ВТС acquisition to the source-published
article index observed on 2026-10-28. It does not establish equivalence between
the digital mirror and every entry in the printed edition.

## Source and denominator

[NBUV record UKR0000989](https://irbis-nbuv.gov.ua/ulib/item/UKR0000989)
identifies the 2005 Бусел/Перун edition, VIII + 1,728 pages, and links fourteen
alphabet sections covering А–Я. A direct viewer request returned HTTP 403.
That access attempt stopped. No NBUV article structure was acquired or verified.

[The digital ВТС](https://slovnyk.me/dict/vts) publishes five sitemap files
through its robots.txt sitemap index. Together they enumerate **202,270 unique
article URLs**. All 33 initial letters are represented, including the single
entry under ь. The advertised approximately 250,000 words and phrases is a
bibliographic description, not an exact article count.

| Sitemap | URLs | SHA-256 of downloaded gzip bytes |
| --- | ---: | --- |
| [words-vts-indx1.xml.gz](https://slovnyk.me/sitemap/words-vts-indx1.xml.gz) | 50,000 | `7e5b39176f30cd0010e0148a911ae5d3d3ece2d3aca07d3dadcb8551bca0b07f` |
| [words-vts-indx2.xml.gz](https://slovnyk.me/sitemap/words-vts-indx2.xml.gz) | 50,000 | `acc09108243d763e6b37c49ca699ba7b58915be69e9cead5a480774d832b394f` |
| [words-vts-indx3.xml.gz](https://slovnyk.me/sitemap/words-vts-indx3.xml.gz) | 50,000 | `12cc12439a6e567e8a750c51536877d7d2ffbd30a4dcf9ac57577e65dd610fb6` |
| [words-vts-indx4.xml.gz](https://slovnyk.me/sitemap/words-vts-indx4.xml.gz) | 2,270 | `78999aa20f9b10008684759d1e35d7d57e44e6b3c9be103ea568e7fd32a77f6b` |
| [words-vts.xml.gz](https://slovnyk.me/sitemap/words-vts.xml.gz) | 50,000 | `f77d86ae9e22823b2ddefd3c40fbded3ca52cee6243171c7ab5da938e9df43ad` |

The frozen manifest uses `source_headwords: true` and contains every decoded
article suffix exactly once. All 202,270 suffixes round-trip to their sitemap
URLs and contain no slash, query or fragment characters, surrounding whitespace,
or control and format characters. Its first 117 targets exercise differences
from learner-lemma normalization: 55 closing-parenthesis cases and 62 case
differences. Twenty additional targets follow, selected by ascending SHA-256
of their UTF-8 suffix. The remaining targets retain sitemap order.

The uncompressed manifest SHA-256 is:

`066fe4f1455ada3fddea25d4975651c0e38f5c45baa5f2bf6ad5b5c7d814c46b`

The manifest and its gzip copy remain in the operator-owned acquisition root.
They are acquisition inputs, not learner content. Review binds the complete
manifest bytes by this hash. Use the same root for all companion jobs.

At a four-second quiet interval, 202,270 network targets require at least
**809,080 seconds**, or **9 days, 8 hours, 44 minutes, 40 seconds**, plus
request time, retries, local processing and other traffic sharing the host lock.
Use the runbook supervisor with delay 4, timeout 30, backoff 4, four attempts
and three no-progress restarts. Keep identifying headers and all terminal stops.
Sitemap targets returning 404 remain coverage gaps even when the job completes.

## СУМ-20 import boundary

The existing mirror has 164,838 articles, all with outcome `ok`, and a complete
checkpoint dated 2026-10-12. Its final URL is the article ґуґля. Preserve the
artifact without downloading it again. The SQLite file SHA-256 observed for
this snapshot is:

`32e77a09e004a7ad740fa8acd350d0f5a743cb13f751e9d134ffcec5db595194`

The mirror store has no tracked producer or promotion writer. The catalogue
and backup allowlist retain it as staging. `resolve_sum20_articles` already
reads it on an official-key miss and labels results `mirror_candidate`.
`lookup_sum20_articles` uses this resolver. The strict `query_sum20` reader and
the word-card source inventory read official `sum20_articles`. A mirror lookup
does not establish official verification or word-card sense readiness.

Reproduce the read-only inventory comparison with:

```bash
"$ACQ_PY" -m scripts.lexicon.reconcile_sum20 \
  --repository-root "$PRIMARY_CHECKOUT" \
  --staging "$PRIMARY_CHECKOUT/data/sum20_slovnyk_staging.db" \
  --official "$PRIMARY_CHECKOUT/data/sources.db"
```

The snapshot has 2,380 official records with 2,340 identities. Of 2,196 shared
identities, 2,004 match after transport normalization and 192 differ. The mirror
has 162,642 additional identities and lacks 144 official identities. Forty
official identity groups contain multiple records. Reconciliation reports
differences only and has no apply mode.

Eleven official rows remain quarantined, with wordids 300044, 300051, 300052,
300053, 300054, 300055, 300059, 300060, 300061, 300064 and 300066. Preserve their
marks and the existing quarantine and reconciliation tests.

`scripts.ingest.slovnyk_me_ingest --cache-dir` imports per-lemma cache JSON
into `slovnyk_me_entries`, preserving its `newsum` source role. It does not
import the staged mirror SQLite file or write official `sum20_articles`.
The documented official writer is `scripts.ingest.sum20_official_ingest`,
which acquires official articles and writes their official wordids and provenance.
The detached companion writes staging only. There is no documented import
from this mirror into the official store. Do not fabricate official wordids
or relabel mirror rows to bypass that boundary.

The source-acquisition coordinator owns the separate import disposition after
the acquisition stops. Official population must use the documented official
writer. Importing either mirror or companion staging into another collection
needs its own reviewed writer change and reconciliation proof. No live store
is written by this acquisition change.

## ВТС staging import into `slovnyk_me_entries`

`scripts/ingest/slovnyk_me_ingest.py --staging PATH` is the reviewed writer
for the ВТС companion staging. It reads only `results` rows with status
`positive`, and it never writes the staging file. It opens the file read-only
and reads 2,000-row position chunks, each fetched completely, so no read lock
outlasts a chunk and the live job's 1-second busy wait is never starved.
Positive rows are final; rows the job adds meanwhile are read now or by the next
run. Each row keeps the observed source URL,
the original `fetched_at` and the full article text with its SHA-256.
`importer_version` is `slovnyk-staging-ingest/1`, and `cache_path` names
`staging:vts#position=N`, the row's position in the frozen 202,270-headword
manifest, which is independent of where a copy lives. The importer requires that
manifest as `--manifest` and refuses any file whose SHA-256 is not the one bound
above, recorded in the importer's `FROZEN_SOURCE_MANIFESTS`. A split job's own
manifest is a valid manifest too, so only that record tells the full one apart.
The importer finds each row's position by its exact source headword. A dictionary
without a manifest of record imports without `--manifest` and keeps its staging
job's own positions. It never takes the staging row's own position, because a split job
numbers its part from 0. A row whose headword the frozen manifest lacks is
rejected as `not_in_manifest`. Atlas `full_vts` authenticates the text
from the row alone.

Staging keys on exact source headwords, while the store keys on learner-lemma
normalization. Every row keys on `normalize_word(article.word)`. It maps when
that key equals the frozen lookup key. It also maps when the source URL suffix
encodes the key exactly, with spaces and apostrophes as `_` and an optional
three-hex-digit homonym suffix (`аве_марія`, `об_яв`, `авто_ea0`). Two
classes are rejected and counted. `prefix_entry` covers combining-form
articles such as `авто...`. `key_mismatch` covers bracketed variant headwords
such as `ла[/'][']я`. Rows are upserted on
`(normalized_word, dictionary_slug, source_url)`. Only new or changed rows
are written, after the standard pre-import backup, so a run with nothing new
writes nothing and takes no backup. The public ВТС export stays withheld by
the permissions register.

The ВТС definition card now reads `slovnyk_me_entries` when the per-lemma
cache has no ВТС row, before any live fetch. Only rows whose text matches their
SHA-256 qualify, so bounded 200-character cache imports never stand in for an
article.

The acquisition spec freezes `parser_sha256` as the hash of
`scripts/lexicon/enrich_manifest.py`, so this change moves it, although the
parser itself is unchanged. A job running from an updated checkout refuses
with `frozen_input_mismatch` at its next `run` launch. Recover with the
existing `rebind` action, and do the same for the Mac copy when its checkout
updates.

### Re-run runbook

Run each import from the primary checkout on `main`, while no other writer
holds `sources.db`. The pre-import backup needs free local disk at least the
size of the current generation, about 7.1 GB.

1. Dry run, then import, for new server data:

   ```bash
   M="$ACQ_ROOT/vts-source-headwords-20261028.json"
   .venv/bin/python scripts/ingest/slovnyk_me_ingest.py --staging "$ACQ_ROOT/vts/staging.sqlite3" --manifest "$M" --dry-run
   .venv/bin/python scripts/ingest/slovnyk_me_ingest.py --staging "$ACQ_ROOT/vts/staging.sqlite3" --manifest "$M"
   ```

   The live acquisition can keep running, because the importer holds only
   brief per-chunk read locks.
2. For the Mac copy or a split part, sync its staging file into a separate
   local directory, never over the server file. Then run the same two commands
   with that path and the same frozen manifest, never the part's own manifest. Rows from either copy share the store key, so they reconcile by
   upsert: the same article unchanged, a refetched article updated.
3. Record the printed identity line (job fingerprint, job and frozen manifest
   SHA-256, positions and positive-row digest), the generation and the counts below.
   `rejected not_in_manifest` must be 0.
   A second run must report `new=0 updated=0 written=0`.

### Reconciliation proof

The pre-merge dry run ran on 2026-11-13 at 10:02 UTC against generation
`sources.20261030T191244Z-485bfef02834.db`, which held 31,687 ВТС rows.

| Field | Value |
| --- | --- |
| Staging job fingerprint | `0a9b698858e980a63f564f6e092fd26d17564949c65e1a5f429218ac00139555` |
| Manifest SHA-256 | `066fe4f1455ada3fddea25d4975651c0e38f5c45baa5f2bf6ad5b5c7d814c46b` |
| Positions read | 0–131,803 of 202,270 |
| Positive-row digest | `71960d4cde45f800fcb44bb1d2e06d2dfa9a1027fd7f49cfc1e6fff16661717a` |
| Staged positives | 131,804 |
| Mapped | 131,690 |
| Rejected `prefix_entry` | 106 |
| Rejected `key_mismatch` | 8 |
| New rows | 108,868 |
| Updated rows | 22,822 (cache-imported 200-character rows gaining full text) |
| Unchanged rows | 0 |

Of the 31,687 earlier rows, 8,865 are cache words not yet staged, and they
remain unchanged. The first real import runs after this writer lands, against
a later snapshot. Its counts are recorded in the import closeout.

### Split-file coverage and corrected import (#13622)

The server job settled frozen positions 0–132,891, then stopped. Two split jobs
fetched the rest, each from its own sub-manifest numbered from 0: part A2
(34,109 headwords, frozen positions 132,892–167,000, manifest
`211c8ff5487d7d866d06eb9139a6e02e296b4a3fbe0395094f5cdd5592d6bf3a`) and part B
(35,269 headwords, positions 167,001–202,269, manifest
`0532eeb5eccf622367b26c2b6d53100dadf22cbd6ee71d4f07d08c12e24468ad`). A
read-only proof on 2026-12-02 showed that the three staging files cover all
202,270 frozen positions exactly once, and that every staged headword equals the
frozen manifest headword at its position.

The earlier import of the split files stored each part's 0-based row number as
the frozen position. In the active generation 35,255 position values were then
shared by more than one headword. The importer now places every row by headword
in the frozen manifest. The pre-merge dry run below ran on 2026-12-02 at 21:15 UTC
against generation `sources.20261030T191244Z-485bfef02834.db`, with frozen
manifest `066fe4f1…c46b`. It wrote nothing.

| Staging file | Positions | Staged | Mapped | `not_in_manifest` | `prefix_entry` | `key_mismatch` | New | Updated | Unchanged |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| server | 0–132,891 | 132,892 | 132,778 | 0 | 106 | 8 | 590 | 100 | 132,088 |
| A2 | 132,892–167,000 | 34,109 | 34,101 | 0 | 6 | 2 | 7,793 | 26,308 | 0 |
| B | 167,001–202,269 | 35,269 | 35,231 | 0 | 29 | 9 | 0 | 35,231 | 0 |

The 202,110 mapped rows occupy 202,110 distinct positions, and none is shared by
two headwords. With the 160 rejected rows they account for all 202,270 positions.
The import would insert 8,383 rows and update 61,639; 132,088 rows are already
identical. Each of the 192,502 staging-located ВТС rows in the active generation
shares its store key with a row these three files produce, so the import either
updates it or finds it already correct, and none keeps a wrong position. The corrected
rows reach readers only in a new Sources generation, published separately.

### Published generation and 50-word source proof (#13923)

A read-only audit on 2026-12-25 (UTC), opening the active store through
`lu_machinery.storage.topology.resolve_store` and
`lu_machinery.lib.readonly_sqlite.open_readonly` without writing to any
database, verified that the published generation holds the corrected harvest.

| Field | Value |
| --- | --- |
| Selected generation | `sources.20261219T173955Z-db66648454b9.db` |
| Receipt | `sources.20261219T173955Z-db66648454b9.db.receipt.json` (`sources-generation.receipt.v1`, `state: published`, `mode: publish`, `published_at: 2026-12-19T17:39:55Z`, `previous: sources.20261219T154133Z-2d38c12febb2.db`) |
| SHA-256 (verified by `verify_selection_hash` at `2026-12-25T23:46:41Z`) | `db66648454b915b0f10c72ac9b3e131598e27855661feda89a120a91e1f1bffc` |
| File size | `7,899,013,120` bytes |
| Staging-imported ВТС rows (`slovnyk-staging-ingest/1`) | `202,110` (`132,778` in positions `0–132,891`; `69,332` in `132,892–202,269`) |
| Distinct frozen positions (`staging:vts#position=%`) | `202,110` (span `0–202,269`; `160` rejected positions absent, reconciling `202,110 + 160 = 202,270`) |
| Shared positions | `0` |
| Legacy cache ВТС rows (`slovnyk-cache-ingest/2`) | `9` pre-existing combining-form rows (`авто...`, `агро...`, `аеро...`, `анти...`, `архі...`, `астро...`, `аудіо...`, `ауто...`, `екс-...`, manifest positions `152–46,128`, untouched because staging rejects `prefix_entry` and never deletes existing rows; `5` of the `9` hold bounded 200-character text whose `content_sha256` does not match `text` and are excluded by the full-article SHA-256 gate) |
| Total `dictionary_slug = 'vts'` rows | `202,119` (`202,110` staging + `9` legacy cache) |
| ВТС rows without text (`text IS NULL OR trim(text) = ''`) | `0` |
| Staging rows with `content_sha256 != sha256(text)` | `0` |

To verify the newly harvested range against the live source, a stratified random
sample of **50** positions was drawn without replacement from the **69,378**
frozen positions `132,892–202,269` (`69,332` mapped + `46` rejected: `35`
`prefix_entry` and `11` `key_mismatch`) using Python `random.Random(13923)`:
**45** mapped rows and **5** rejected positions. Each page was fetched once
between `2026-12-25T23:46:57Z` and `2026-12-25T23:50:13Z` from
`https://slovnyk.me/dict/vts/<quote(target, safe='')>` using the project's
collector `User-Agent` (`DEFAULT_USER_AGENT` from `scripts/wiki/slovnyk_me.py`,
imported by `scripts/ingest/slovnyk_me_ingest.py`), a 4-second quiet interval
between requests, a 30-second timeout, `allow_redirects=False`, and at most one
retry after a transient error. All **50/50** pages returned HTTP 200 on the
first attempt (`0` unreadable, `0` replacements needed).

Comparison against the stored database rows and the raw fetched article HTML:

- **Harvest and import fidelity (45/45 mapped, 5/5 rejected):** every mapped
  row matches the live page parsed by `_parse_slovnyk_entry` byte-for-byte on
  headword, full entry text, `source_url`, `content_sha256`, and all Unicode
  combining acute (`U+0301`) primary headword stress marks (`43/45` single-homonym
  entries) as well as literal source ASCII backtick stress marks (`2/45`
  multi-homonym entries: `провозитися`, `товчія`). Zero stray mid-word spaces
  occurred. All 5 rejected positions are absent from `slovnyk_me_entries` (by
  both `cache_path` and `source_url`) and `_staging_key` on the live parsed
  headword reproduces each documented rejection reason (`3` `prefix_entry`, `2`
  `key_mismatch`).
- **Inline HTML stress marks (12/45 mapped differ from rendered HTML):** on 12
  of the 45 mapped pages (and 2 of the 5 rejected pages), `slovnyk.me` marks
  stress on secondary forms, inflectional endings, and phraseological
  sub-entries with HTML `<u>vowel</u>` tags (24 tags across the 12 mapped
  entries). `_SlovnykArticleParser` strips HTML tags with an empty-string join
  (avoiding mid-word spaces, #6465) and therefore drops those 24 `<u>`-encoded
  inline stress marks while keeping all primary headword stress intact.

What these numbers mean for the whole (exact 95% confidence intervals):

- **Harvest / text / headword / primary-stress mismatch rate** (`0/45` mapped):
  point estimate **0.0%** (**0** rows), exact 95% Clopper–Pearson CI
  **0.0%–7.9%**, or **0–5,457** of the 69,332 new mapped rows (hypergeometric
  finite-population 95% upper bound: **5,455**; if uniform across all 202,110
  mapped rows: **0–15,908**).
- **Invalid-rejection rate** (`0/5` rejected): point estimate **0.0%** (**0**
  positions), exact 95% hypergeometric CI **0–22** of the 46 rejected positions
  in `132,892–202,269` (**0.0%–47.8%**; binomial Clopper–Pearson upper bound
  **52.2%**, **25** positions).
- **Dropped HTML `<u>` inline stress marks** (`12/45` mapped): point estimate
  **26.7%** (**18,489** of the 69,332 new mapped rows), exact 95%
  Clopper–Pearson CI **14.6%–41.9%**, or **10,125–29,082** of the 69,332 new
  mapped rows (if uniform across all 202,110 mapped rows: point estimate
  **53,896**, 95% CI **29,516–84,775**). Stress repair is an explicit non-goal
  of #13923 (tracked under #8579), and ВТС is used in this project only for
  meaning gaps where ULIF, ВЕСУМ, and СУМ-20 have nothing—never as a stress
  authority.

| Position | Stratum | Headword | Result | What differs |
| ---: | --- | --- | --- | --- |
| 135,004 | mapped | призбирувач | Equal | — |
| 135,175 | mapped | прикінчувати | Different | Headword, full text, and `U+0301` primary stress equal; drops 3 HTML `<u>` inline stress marks: `прикінч<u>и</u>ти`, `-ч<u>у</u>`, `-ч<u>и</u>ш` |
| 136,076 | mapped | приписатися | Equal | — |
| 138,036 | mapped | провозитися | Different | Headword, full text, and source literal backtick primary stress (``пров`озитися``, ``провоз`итися``) equal; drops 2 HTML `<u>` inline stress marks: `-ож<u>у</u>ся`, `-<u>о</u>зишся` |
| 138,593 | mapped | продряпуватися | Different | Headword, full text, and `U+0301` primary stress equal; drops 1 HTML `<u>` inline stress mark: `продр<u>я</u>патися` |
| 139,252 | mapped | пром'ятий | Equal | — |
| 143,001 | mapped | північноєвропейський | Equal | — |
| 146,597 | mapped | пірофітовий | Different | Headword, full text, and `U+0301` primary stress equal; drops 2 HTML `<u>` inline stress marks: `Піроф<u>і</u>тові`, `в<u>о</u>дорості` |
| 148,463 | mapped | ратифікація | Equal | — |
| 151,230 | mapped | розвора | Equal | — |
| 151,810 | mapped | роздимати | Equal | — |
| 153,748 | mapped | розпочати | Equal | — |
| 157,689 | mapped | сальпінгостоматопластика | Equal | — |
| 159,786 | mapped | сек'юриті | Equal | — |
| 161,429 | mapped | синусфлебіт | Equal | — |
| 163,011 | mapped | скореговано | Equal | — |
| 164,065 | mapped | словенці | Different | Headword, full text, and `U+0301` primary stress equal; drops 2 HTML `<u>` inline stress marks: `слов<u>е</u>нець`, `слов<u>е</u>нка` |
| 165,848 | mapped | спайка | Equal | — |
| 167,883 | mapped | спірит | Equal | — |
| 168,238 | rejected | `сто[/'][']їще` | Equal (rejected) | Absent from store; live headword confirms `key_mismatch` (target `сто[-_][_]їще`) |
| 169,126 | rejected | `стерео...` | Equal (rejected) | Absent from store; live headword confirms `prefix_entry` (target `стерео_2a9`) |
| 170,122 | mapped | страхопуд | Equal | — |
| 171,432 | mapped | суничник | Equal | — |
| 174,737 | mapped | текстиль | Equal | — |
| 174,903 | mapped | телекомплекс | Equal | — |
| 176,791 | mapped | товчія | Different | Headword, full text, and source literal backtick primary stress (``товч`ія``, ``товчі`я``) equal; drops 1 HTML `<u>` inline stress mark: `-<u>ї</u>` |
| 178,961 | mapped | трихомоноз | Equal | — |
| 180,727 | mapped | увіз | Different | Headword, full text, and `U+0301` primary stress equal; drops 1 HTML `<u>` inline stress mark: `ув<u>о</u>зу` |
| 180,749 | mapped | увічнення | Different | Headword, full text, and `U+0301` primary stress equal; drops 1 HTML `<u>` inline stress mark: `(вв<u>і</u>чнення)` |
| 181,660 | mapped | уклінно | Different | Headword, full text, and `U+0301` primary stress equal; drops 4 HTML `<u>` inline stress marks: `Укл<u>і</u>нно`, `прош<u>у</u>`, `Укл<u>і</u>нно`, `д<u>я</u>кую` |
| 181,756 | mapped | укрупнювання | Equal | — |
| 185,863 | rejected | `флу[/'][']ер` | Equal (rejected) | Absent from store; live headword confirms `key_mismatch` (target `флу[-_][_]ер`) |
| 186,276 | rejected | `фоно...` | Equal (rejected) | Absent from store; live headword confirms `prefix_entry` (target `фоно`) |
| 188,406 | mapped | халабудистість | Equal | — |
| 189,031 | mapped | хилитися | Different | Headword, full text, and `U+0301` primary stress equal; drops 1 HTML `<u>` inline stress mark: `-л<u>ю</u>ся` |
| 189,557 | mapped | хмародер | Equal | — |
| 189,861 | mapped | холінолітичний | Equal | — |
| 189,919 | mapped | хонінгувати | Different | Headword, full text, and `U+0301` primary stress equal; drops 2 HTML `<u>` inline stress marks: `-<u>у</u>ю`, `-<u>у</u>єш` |
| 190,448 | mapped | хроніст | Equal | — |
| 190,916 | mapped | царський | Different | Headword, full text, and `U+0301` primary stress equal; drops 4 HTML `<u>` inline stress marks: `Ц<u>а</u>рська`, `гор<u>і</u>лка`, `Ц<u>а</u>рські`, `ск<u>і</u>фи` |
| 190,990 | mapped | циркульний | Equal | — |
| 192,079 | rejected | `цито...` | Equal (rejected) | Absent from store; live headword confirms `prefix_entry` (target `цито`) |
| 192,116 | mapped | цитотрофобласт | Equal | — |
| 192,491 | mapped | цілепокладання | Equal | — |
| 196,721 | mapped | шкатулочка | Equal | — |
| 197,724 | mapped | штаб-ротмістрський | Equal | — |
| 199,293 | mapped | ярутка | Equal | — |
| 199,593 | mapped | єдиновірний | Equal | — |
| 199,998 | mapped | ізолятор | Equal | — |
| 200,223 | mapped | ілеоцистопластика | Equal | — |
