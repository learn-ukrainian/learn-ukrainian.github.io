---
paths:
  - "scripts/**"
  - "curriculum/**"
  - "data/**"
---

# MCP Sources Tools

> The project's MCP server at port 8766 is called **`sources`** — it serves
> SQLite FTS5 indices over textbooks, literary works, dictionaries, VESUM,
> and Wikipedia. Historically called the "RAG server" — the current
> implementation is not vector-based retrieval, so the name was misleading
> and was retired. All tool prefixes are now `mcp__sources__*`. The old
> prefix `mcp__rag__*` may still appear in archived orchestration prompts
> but is no longer the canonical name.

## Core tools (always use)
- `mcp__sources__verify_word` / `mcp__sources__verify_words` / `mcp__sources__verify_lemma` — VESUM decides form existence and grammar. It supplies morphological tags and historical-form markers.
- `mcp__sources__query_ulif` — ULIF («Словники України on-line» УМІФ НАН України) serves paradigms with per-form stress, synonyms, antonyms, and phraseology from the local copy. For the matching homonym's short meaning (`sense_gloss`), use `mcp__sources__query_ulif_records`. A `not_found` with a complete forms build receipt establishes absence from ULIF's headwords. An incomplete copy leaves the result unknown.
- `mcp__sources__check_modern_form` — VESUM metadata extraction to explicitly check if a word has modern codified forms vs only archaic forms.
- `mcp__sources__verify_stress` / `mcp__sources__verify_stresses` — consult the result's provenance for the homonym-checked ULIF reading. The oracle applies exact-form overrides from `scripts/data/stress_overrides.yaml` and can return labelled offline trie readings for uncovered forms. Unresolved choices remain `ambiguous` and an uncovered form without a reading is `pending`. Use `query_ulif` for direct access to the ULIF paradigm and `query_sum20` separately for an accented headword when ULIF has no applicable reading.
- `mcp__sources__search_sources` — **PREFERRED unified entry point** across textbooks, literary corpora, Wikipedia, external articles, and `ukrainian_wiki`
- `mcp__sources__search_text` — textbook content search (23K chunks, Grades 1-11)
- `mcp__sources__search_images` — textbook image search (14K images)
- `mcp__sources__search_literary` — primary literary sources (125K chunks — chronicles, poetry, legal texts)
- `mcp__sources__query_pravopys` — Ukrainian orthography rules (Правопис 2019, official authorized edition stored offline; answers by topic or § 1–168 with a page locator)
- `mcp__sources__query_wikipedia` — Ukrainian Wikipedia
- `mcp__sources__search_heritage` — **canonical heritage-defense lookup** for verifying potential archaisms, historisms, dialectisms, and inherited Ukrainian words against Russianism/surzhyk false positives. Merges Грінченко, ЕСУМ, slovnyk.me, and Антоненко-Давидович evidence.

> Start with `mcp__sources__search_sources` for general retrieval. Keep `mcp__sources__search_text` for explicit textbook-only scoping when you do not want literary, Wikipedia, external, or `ukrainian_wiki` results mixed in.
>
> **Note on graceful degradation**: Dense reranking inside `mcp__sources__search_sources` is a degradable enhancement. It runs when an index exists and the host has CUDA or MPS; a CPU-only host keeps FTS5 ranking unless `SOURCES_MCP_DENSE=1` opts in. If `SOURCES_MCP_NO_DENSE=1` is set, or the in-process FlagEmbedding BGE-M3 encoder cannot be loaded or fails while encoding (e.g. no `FlagEmbedding`/`torch` installed, device or memory failure), search queries degrade gracefully and silently to standard SQLite FTS5-only ranking instead of raising an exception. The FTS5 path needs no model or tokenizer assets.


## Dictionary tools (for quality and vocabulary)
- `mcp__sources__check_russian_shadow` — Detects Russian-pattern morphology (Surzhyk / false forms) in Ukrainian text without ingesting Russian text. Uses `pymorphy3` heuristic modeling.
- `mcp__sources__search_ua_gec_errors` — UA-GEC (Ukrainian Grammatical Error Corpus, Grammarly UA team, MIT). Returns human-annotated error→correction pairs from 8,937 rows, filtered to russianism-relevant tags (F/Calque, F/Collocation, G/Case, G/Gender). Highest-signal evidence for register/phraseological calques that aren't in Antonenko. Pair with `search_style_guide` (structured Antonenko) and `search_text source=antonenko-davydovych-yak-my-hovorymo` (full-text Antonenko prose) for the complete russianism evidence layer.
- `mcp__sources__search_style_guide` — Антоненко-Давидович **structured entries** (342 keyed headwords). **Calques and Russianisms.** HIGH PRIORITY. **Pair with `mcp__sources__search_text` against `source_file='antonenko-davydovych-yak-my-hovorymo'`** to also search the **full-book prose corpus (169 chunks)** — the structured index misses extensive rules, examples, and discussion present in the prose. For any Russianism verification, **query BOTH**: a phrase absent from `style_guide` may still be condemned in the prose body. Failing to do so was the H1 prompt bug (`audit/2026-05-17-judge-calibration-h1/COMPARISON.md`) — F1 collapsed because retrieval only hit the structured 342.
- `mcp__sources__query_cefr_level` — PULS CEFR vocabulary (5.9K words, A1-C1) — check level-appropriateness
- For modern lexical questions use [the authority for the facet](ukrainian-linguistics.md#ukrainian-linguistic-principles). VESUM and ULIF prevail within their respective facets. For a short meaning use the ULIF `sense_gloss` first. Use `query_sum20` for a gap, then a named ВТС record via `query_slovnyk_me` with `dict="vts"` if the gap remains. A СУМ-20 miss provides no evidence about the word. Keep СУМ-20 mirror records labelled as mirrors.
- `mcp__sources__vet_vocabulary` — `include_definitions` adds supplemental definitions from СУМ-20 or, where the tool finds no article, the stored ВТС copy. The helper does not query ULIF. Check `query_ulif_records` first and keep each definition's source label.
- `mcp__sources__search_grinchenko_1907` — use Грінченко's Ukrainian headwords and usage citations for pre-Soviet attestation. Use only Ukrainian-language evidence.
- `mcp__sources__search_esum` — ЕСУМ etymological dictionary — canonical name for ЕСУМ. Coverage: all 6 volumes (А–Я), ~36K entries (vols 1–6 fully ingested). Optional `volume` filter (1–6); omit to search all. Falls back to a goroh.pp.ua hint if word not found.
- `mcp__sources__search_slovnyk_me` — slovnyk.me single-source aggregator. Uses curated `sources.db` rows when present and optional live direct-entry `/dict/{slug}/{word}` fallback. Returns URL, dictionary slug, bounded snippet, `is_modern`, `is_dialect`, `is_russianism`, and `sovietization_risk`. Use when slovnyk.me specifically is required; prefer `search_heritage` for archaism-vs-Russianism decisions.
- `mcp__sources__search_idioms` — Фразеологічний provides supplemental evidence for idioms and expressions. Start with `query_ulif_phraseology`.
- `mcp__sources__search_synonyms` — Ukrajinet WordNet supplies candidates. Start with `query_ulif_synonyms` or `query_ulif_antonyms`. Many Ukrajinet synsets are auto-translated from Open English WordNet.
- `mcp__sources__translate_en_uk` — Балла EN→UK (79K entries) — English→Ukrainian translations. One-way only; UK→EN reverse not yet built.

## Heritage defense

Use `mcp__sources__search_heritage` when a word may be an authentic Ukrainian
archaism, historism, dialectism, regionalism, or contact borrowing rather than a
Russianism/surzhyk form.

The merger is intentionally conservative:

- Pre-Soviet Грінченко evidence ranks highest.
- ЕСУМ etymology ranks next, especially with Proto-Slavic cognate markers.
- slovnyk.me СУМ-20/regional dictionaries provide modern and regional
  attestation without duplicating the existing Грінченко/ЕСУМ tables.
- Антоненко-Давидович style-guide hits are included as warnings but demoted;
  a warning does not erase stronger historical or etymological evidence.
- slovnyk.me dictionaries that duplicate canonical local tools are blocked in
  `search_slovnyk_me`. Use `search_grinchenko_1907`, `search_style_guide`,
  `query_ulif_phraseology` or `search_idioms`, and `translate_en_uk` for
  their respective lookups.

For writer/reviewer prompts: call `search_heritage` before rejecting an
unfamiliar Ukrainian-looking word as Russianism. The load-bearing example is
`кобета`/`кобіта`: the tool surfaces Lviv/regional and СУМ-20 evidence and keeps
`is_russianism=false`.

## Historical Oppression & Decolonized Lexicography: Grinchenko vs СУМ-11 vs СУМ-20

Our lexicon tools do not erase historical dictionaries; they contextualize them with their historical conditions of production and oppression:

1. **Грінченко (1907–1909) — Tsarist Imperial Oppression:**
   - Compiled by Borys Hrinchenko in Kyiv under the severe restrictions of the **Valuev Circular (1863)** and the **Ems Ukaz (1876)**, which banned Ukrainian schooling, theater, and publishing.
   - It recorded living, authentic spoken and literary Ukrainian, rescuing vocabulary that Tsarist imperial policy denied existed.
   - Surfaced in Word Atlas with the imperial oppression note: *«Пам'ятка живої народної мови, укладена в добу царських заборон українського слова (Валуєвський циркуляр 1863, Емський указ 1876)»*.

2. **СУМ-11 (1970–1980) — Soviet Totalitarian Occupation:**
   - Compiled under Soviet totalitarian censorship and forced lexical Russification.
   - Closed to agents. Not erased: the Atlas build shows it to learners as `soviet_colonization_context` («Радянський окупаційний контекст») alongside its `sovietization_risk` and markers to teach learners how totalitarian censorship altered vocabulary and promoted Russian convergence.

3. **Contemporary Ukrainian:**
   - VESUM decides form existence and grammar. ULIF supplies authoritative paradigms, stress, short meanings, and lexical relations. Use СУМ-20 for gaps and named ВТС last.

## СУМ-11 is closed to agents — issues #1659, #8964

СУМ-11 is closed to agents, and no tool opens it, because it was made under Soviet occupation to push Ukrainian toward Russian. Never cite it, quote it or ask for it: `verify_source_attribution` answers such a claim as not
acceptable, and a review receipt from it is refused. Leave a meaning unresolved when ULIF,
СУМ-20, and named ВТС have no applicable answer.

The table stays in the database for programs outside the tools of agents, chiefly these two:

1. The scan that finds Soviet distortions: 7,152 of 127,069 entries (~5.6%) are flagged (755
   high-risk, 6,397 low-risk).
2. The Word Atlas build, which shows learners a red-flagged warning box
   (`soviet_colonization_context`, «Радянський окупаційний контекст») beside the modern standard.

The scan is reproducible:
`.venv/bin/python scripts/audit/sum11_sovietization_scan.py --db data/sources.db`.
Audit report at `audit/sum11_sovietization_scan_<DATE>.md`.

## Dictionaries (local, in sources.db or SQLite)

| Dictionary | Entries | Type | Collection/File |
|-----------|---------|------|-----------------|
| **ULIF** | 269K entries, 336K sections, 4.74M forms | Normative morphological paradigms, canonical stress (where attested), synonyms, antonyms, phraseology (УМІФ НАН України) | `data/sources.db` (`ulif_dictua_*`, `ulif_forms`) |
| **VESUM** | 409K lemmas, 6.7M forms | Morphological (POS, gender, inflections) | `data/vesum.db` (SQLite) |
| **UA-GEC** | 8.9K high-signal pairs | Human-annotated errors (calques, cases, etc.) | `data/sources.db` FTS5 |
| **СУМ-11** | 127K (7,152 flagged Sovietized — #1659) | Closed to agents: made under Soviet occupation to push Ukrainian toward Russian; read by the Sovietization scan and the Atlas warning box | `data/sources.db` |
| **Грінченко** | 67K | Historical Ukrainian (1907, lexicographic) | `data/sources.db` FTS5 |
| **ЕСУМ** | 36K entries, vols 1–6 (А–Я) | Etymological dictionary | `data/sources.db` FTS5 via `search_esum` |
| **slovnyk.me** | bounded per-word rows + live direct lookup | Modern/regional dictionary aggregator; no bulk mirror | `data/sources.db` `slovnyk_me_entries` + live `/dict/{slug}/{word}` |
| **Балла EN→UK** | 79K | English→Ukrainian translations | `data/sources.db` FTS5 |
| **Антоненко-Давидович** | 342 structured + 169 prose chunks | Style guide (calques, Russianisms) — `style_guide` table (keyed entries) + `textbooks` table (source_file=`antonenko-davydovych-yak-my-hovorymo`, full-book prose) | `data/sources.db` FTS5 |
| **Фразеологічний** | 25K | Ukrainian idioms and expressions | `data/sources.db` FTS5 |
| **Stress dictionary** | 2.7M forms | Labelled fallback in the ULIF-first stress oracle | via `ukrainian-word-stress` |

Source: [bakustarver/ukr-dictionaries-list-opensource](https://github.com/bakustarver/ukr-dictionaries-list-opensource) (СУМ-11, Балла, Фразеологічний)
