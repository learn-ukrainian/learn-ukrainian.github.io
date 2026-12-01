# Embedder Survey for Split Retrieval Tiers

Date: 2026-04-19  
Issue: #1345  
Related: #1335, #1338, #1341, #1343

## Scope

This survey updates the embedder decision after the `#1335` tier split:

- T1-T2 modern Ukrainian: `modern`
- T3 Middle Ukrainian: `middle_ukrainian`
- T4 Old East Slavic: `old_east_slavic`

It combines:

- public evidence from official model cards, vendor docs, papers, the [MTEB leaderboard](https://huggingface.co/spaces/mteb/leaderboard), [MTEB Arena](https://huggingface.co/spaces/mteb/arena), and [Hugging Face feature-extraction trending](https://huggingface.co/models?other=feature-extraction&sort=trending)
- a local benchmark run in this repo via [scripts/rag/benchmark_embeddings.py](../../../scripts/rag/benchmark_embeddings.py) against SQLite-backed tier pools in [scripts/rag/benchmark_results.json](../../../scripts/rag/benchmark_results.json)

This bakeoff is now complete to the practical limit of this machine:

- full `sample_size=1000` dense runs completed for `bge-m3`, `jina-v3`, `multilingual-e5-large-instruct`, `gte-multilingual-base`, and `embeddinggemma-300m`
- `qwen3-0.6b` is the only remaining blocked dense candidate because the full run still hits MPS out-of-memory on `old_east_slavic`
- the legacy `bge-m3-hybrid` row remains as the prior-project baseline
- both dedicated rerankers completed at `sample_size=1000` against FTS5 top-50 candidate sets

## Executive Decision

> **Primary for T1-T2**: `BAAI/bge-m3`  
> It ties the top `modern` Recall@10 at `1.00`, leads `modern` nDCG@10 at `0.997`, and remains the strongest completed dense model overall (`Recall@10 0.600`, `nDCG@10 0.509`).

> **Secondary dense fallback if BGE replacement pressure appears later**: `intfloat/multilingual-e5-large-instruct`  
> It is the only completed challenger that stays close on `middle_ukrainian` (`Recall@10 0.433`, `nDCG@10 0.330`), but the `512`-token input cap truncated `2020/3048` sampled passages and keeps it behind BGE for section-scale retrieval.

> **Primary for T3-T4**: keep ADR-006 metadata-first routing  
> No tested dense model or reranker overturns that call: the best dense result is still only `0.50` / `0.30` Recall@10 on `middle_ukrainian` / `old_east_slavic`, and both dedicated rerankers leave archaic FTS5 candidate recall at `0.10` / `0.10`.

## What I Checked

- [MTEB leaderboard](https://huggingface.co/spaces/mteb/leaderboard): multilingual retrieval, long-context retrieval, and model metadata snapshots
- [MTEB Arena](https://huggingface.co/spaces/mteb/arena): secondary signal only; useful for global pairwise preference, but not Ukrainian- or archaic-specific
- [Hugging Face feature-extraction trending](https://huggingface.co/models?other=feature-extraction&sort=trending): adoption signal only, not a substitute for local relevance evaluation
- arXiv and public sources since 2026-01: no newer public Ukrainian retrieval bakeoff surfaced that supersedes the repo-local benchmark
- [Ukraine sovereign LLM announcement](https://digitalstate.gov.ua/news/govtech/ukraine-moves-toward-a-sovereign-ai-model-national-llm-to-enter-beta-in-2026): relevant as a future watch item, not an immediate embedder choice

## Local Benchmark

Method:

- Source chunks came from `data/sources.db`, not Qdrant.
- `modern` used all textbook grades because the benchmark ground truth spans grades 3-11.
- `middle_ukrainian` and `old_east_slavic` used `literary_texts` rows filtered by `source_file` allowlists derived from the corpus' original `language_period` metadata.
- Metrics: Recall@5, Recall@10, nDCG@10.
- Recommendation decisions use the dense rows. `bge-m3-hybrid` is retained only as a legacy baseline because the project previously used BGE dense+sparse.

### Dense Comparison

| Model | Status | Sample size | Modern Recall@10 | Middle Recall@10 | OES Recall@10 | Modern nDCG@10 | Middle nDCG@10 | OES nDCG@10 | Peak RSS MB | Notes |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| BGE-M3 dense | complete | 1000 | 1.000 | 0.500 | 0.300 | 0.997 | 0.262 | 0.269 | 4737 | Full local run on SQLite source pools |
| jina-embeddings-v3 | complete | 1000 | 1.000 | 0.283 | 0.150 | 0.979 | 0.175 | 0.118 | 4269 | Full run completed; the 20-sample smoke uplift collapsed at scale |
| multilingual-e5-large-instruct | complete | 1000 | 1.000 | 0.433 | 0.100 | 0.974 | 0.330 | 0.100 | 3836 | Strong middle slice, but `512`-token cap truncated `2020/3048` passages |
| gte-multilingual-base | complete | 1000 | 1.000 | 0.267 | 0.100 | 0.923 | 0.121 | 0.057 | 2416 | Fastest / lightest credible full run, but clearly behind BGE on quality |
| EmbeddingGemma-300M | complete | 1000 | 0.033 | 0.150 | 0.050 | 0.047 | 0.161 | 0.061 | 3951 | HF gating was unblocked, but retrieval quality was not competitive |
| Qwen3-Embedding-0.6B | blocked | 1000 target | blocked | blocked | blocked | blocked | blocked | blocked | n/a | MPS out-of-memory during full chunk encoding on `old_east_slavic` |

### BGE Hybrid Baseline

| Model | Status | Sample size | Modern Recall@10 | Middle Recall@10 | OES Recall@10 | Delta vs BGE dense |
|---|---|---:|---:|---:|---:|---|
| BGE-M3 hybrid | complete | 1000 | 1.000 | 0.450 | 0.200 | No gain on `modern`; worse on both archaic slices |

### Reranker Comparison

Cells use `Recall@10 / nDCG@10`.

| Model | Status | Sample size | Modern FTS5 baseline | Modern reranked | Modern delta | Middle FTS5 baseline | Middle reranked | Middle delta | OES FTS5 baseline | OES reranked | OES delta | Notes |
|---|---|---:|---|---|---|---|---|---|---|---|---|---|
| BGE-reranker-v2-m3 | complete | 1000 | 0.200 / 0.108 | 0.533 / 0.441 | +0.333 / +0.333 | 0.100 / 0.042 | 0.100 / 0.062 | +0.000 / +0.020 | 0.100 / 0.100 | 0.100 / 0.050 | +0.000 / -0.050 | Helps `modern`, flat on `middle_ukrainian`, worse ranking on `old_east_slavic` |
| jina-reranker-v2-base-multilingual | complete | 1000 | 0.200 / 0.108 | 0.533 / 0.426 | +0.333 / +0.318 | 0.100 / 0.042 | 0.100 / 0.047 | +0.000 / +0.005 | 0.100 / 0.100 | 0.100 / 0.100 | +0.000 / +0.000 | Same recall pattern as BGE reranker, slightly cheaper and lighter |

### Readout

- `BAAI/bge-m3` is the clear dense winner: it ties the top `modern` Recall@10 at `1.00`, posts the best `modern` nDCG@10 (`0.997`), and leads every completed challenger on at least one archaic tier.
- `jina-v3` changed from a live upset candidate to a negative result: its smoke numbers collapsed from `0.85 -> 0.283` on `middle_ukrainian` and from `0.60 -> 0.15` on `old_east_slavic` once the run scaled to `1000`.
- `multilingual-e5-large-instruct` is the only challenger that stayed within range on `middle_ukrainian`, but its `512`-token truncation penalty is material for this repo's section-scale retrieval.
- Dedicated rerankers help `modern` candidate ordering, but they do not rescue archaic tiers because the FTS5 candidate set itself tops out at `0.10` Recall@10 on both `middle_ukrainian` and `old_east_slavic`.
- The architecture-level result did not flip: modern retrieval justifies a dense stage, while T3-T4 still do not show enough semantic retrieval signal to replace metadata-first routing.

## Recommendation by Tier

### T1-T2 (`modern`)

Recommendation: keep `BAAI/bge-m3` as the implementation choice for `#1338`.

Reasoning:

- It wins the completed dense matrix on the metric that matters most here: `modern` Recall@10 stays at `1.00`, while `modern` nDCG@10 is the best observed result at `0.997`.
- It also remains the best full-run dense model on the archaic slices (`middle_ukrainian Recall@10 0.50`, `old_east_slavic Recall@10 0.30`), which matters because the same embedder choice informs cross-tier maintenance pressure.
- Its operational profile is still reasonable for the compile machine: about `673s` encode time, `4737 MB` peak RSS, and an already-integrated MIT-licensed local deployment path.
- This keeps the verdict aligned with ADR-006: `#1338` should proceed with BGE as the dense model inside the T1-T2 compile pipeline.

Secondary note:

- The jina-v3 smoke-to-full collapse changes the decision from "wait for the rerun" to "decision closed": it ties BGE only on `modern` Recall@10, loses on `modern` nDCG@10, loses on both archaic tiers, and takes more than `3x` BGE's encode time.
- `multilingual-e5-large-instruct` is the only meaningful fallback worth keeping on the board, but the passage truncation rate keeps it behind BGE for the actual section sizes used here.

### T3-T4 (`middle_ukrainian`, `old_east_slavic`)

Recommendation: keep the `#1341` direction of metadata-first routing with no dense stage as the primary path.

Reasoning:

- The best dense result is still BGE at Recall@10 `0.50` on `middle_ukrainian` and `0.30` on `old_east_slavic`; that is not strong enough to justify replacing metadata-first routing.
- The jina-v3 full run removes the only apparent overturn candidate from the earlier survey: its smoke lead on archaic slices does not survive the `1000`-sample run.
- The dedicated reranker results do not create a pivot path either. Both reranker models leave `middle_ukrainian` and `old_east_slavic` stuck at Recall@10 `0.10` from the FTS5 candidate set.
- The legacy BGE hybrid baseline stays worse than dense-only on both archaic tiers, so there is still no evidence for a dense+sparse rescue architecture.

## Does jina-v3 Late Chunking Remove #1337?

Short answer: no.

Why:

- Late chunking improves long-context representations, but `#1337` is not only about representation quality. It is also about explicit section identities, parent-context delivery, and deterministic citation units.
- `#1338` needs section-level retrieval outputs with stable `section_id` and `full_text` boundaries. A late-chunked embedder does not create those schema objects by itself.
- The local benchmark here is still chunk-level. Even if jina-v3 eventually wins a tier, the pipeline still needs the section/parent layer so the wiki compiler gets clean retrieval units.

Conclusion:

- jina-v3 may reduce the semantic cost of imperfect chunk boundaries.
- jina-v3 does not remove the need for `#1337` parent-section extraction or `#1338` section-level delivery.

## Candidate Fact Cards

### Local / open-weight candidates

| Model | Release | Params | Embedding dim | Max input | Languages explicitly claimed | Ukrainian-specific published data | Public retrieval signal | License | Hosting | Local fit | Late chunking | Instruction style | Practical note |
|---|---|---:|---:|---:|---|---|---|---|---|---|---|---|---|
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | 2024-02-05 ([paper](https://arxiv.org/abs/2402.03216)) | ~0.6B | 1024 | 8192 | Model card: "more than 100 working languages" | None found | Qwen's official multilingual table reports retrieval `54.60` | MIT | Local | Full local run succeeded at ~4.7 GB RSS | No | No query instruction required | Full 1000-sample winner in this repo |
| [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | 2025-06-05 ([paper](https://arxiv.org/abs/2506.05176)) | 0.6B | 1024 | 32K | Model card: 100+ languages | None found | Official multilingual retrieval `64.64` | Apache-2.0 | Local | Full local run blocked by MPS memory | No | Query-side prompt recommended by the card | Still blocked locally; deferred unless a future ticket funds CPU or smaller-batch execution |
| [Qwen/Qwen3-Embedding-4B](https://huggingface.co/Qwen/Qwen3-Embedding-4B) | 2025-06-05 ([paper](https://arxiv.org/abs/2506.05176)) | 4B | 2560 | 32K | Model card: 100+ languages | None found | Official multilingual retrieval `69.60` | Apache-2.0 | Local | Likely too heavy for the current single-machine compile workflow | No | Query-side prompt recommended | Publicly strong, but operationally expensive here |
| [Qwen/Qwen3-Embedding-8B](https://huggingface.co/Qwen/Qwen3-Embedding-8B) | 2025-06-05 ([paper](https://arxiv.org/abs/2506.05176)) | 8B | 4096 | 32K | Model card: 100+ languages | None found | Official multilingual retrieval `70.88` | Apache-2.0 | Local | Very unlikely to fit the current worker budget comfortably | No | Query-side prompt recommended | Public leaderboard weapon, not a pragmatic first deployment here |
| [google/embeddinggemma-300m](https://huggingface.co/google/embeddinggemma-300m) | current HF card checked Apr 2026 | 0.3B | 768 | not confirmed in checked source | Google positions it as multilingual | None found | No checked Ukrainian retrieval number surfaced | Gemma license | Local | Full local run succeeded after HF token setup | No | No special retrieval adapter documented in checked sources | Access was fixed, but the resulting retrieval quality rules it out |
| [jinaai/jina-embeddings-v3](https://huggingface.co/jinaai/jina-embeddings-v3) | 2024-09-16 ([paper](https://arxiv.org/abs/2409.10173)) | 570M | 1024 | 8194 | HF card explicitly includes `uk` | None found | Public MTEB signals exist; official card and docs emphasize task adapters | CC BY-NC 4.0 | Local | Full run succeeded at ~4.3 GB RSS | Yes | Native adapters: `retrieval.query` / `retrieval.passage` | Full-run collapse eliminated it as a BGE replacement |
| [intfloat/multilingual-e5-large-instruct](https://huggingface.co/intfloat/multilingual-e5-large-instruct) | 2024-02-08 ([paper](https://arxiv.org/abs/2402.05672)) | ~0.6B | 1024 | 512 | Card says 100 XLM-R languages | None found | Qwen's official multilingual retrieval table reports `57.12` | MIT | Local | Full run completed | No | Natural-language instruction required on the query side | Best completed fallback, but the `512`-token cap is a real downside for section-scale retrieval |
| [Alibaba-NLP/gte-multilingual-base](https://huggingface.co/Alibaba-NLP/gte-multilingual-base) | 2024-07-29 ([paper](https://arxiv.org/abs/2407.19669)) | 304M | 768 | 8192 | Card says 70+ languages and lists `uk` | No direct Ukrainian retrieval number found | Card points to multilingual retrieval validation and the MTEB leaderboard | Apache-2.0 | Local | Full run completed | No | No special adapter required | Attractive efficiency profile, but not enough retrieval quality to displace BGE |

### API / watchlist candidates

| Model | Release | Embedding dim | Max input | Public signal | Hosting | Decision |
|---|---|---:|---:|---|---|---|
| [OpenAI text-embedding-3-large](https://platform.openai.com/docs/models/text-embedding-3-large) | 2024-01-25 ([announcement](https://openai.com/index/new-embedding-models-and-api-updates/)) | 3072 max, shorten-able | 8192 | OpenAI reports MTEB average `64.6`; Qwen's multilingual table reports `59.27` | API only | Strong external reference point, but not the primary choice for a local-first pipeline |
| [Cohere embed-multilingual-v3.0](https://docs.cohere.com/v1/docs/embeddings) | vendor docs current | vendor-configured | vendor-configured | Qwen's multilingual table reports `59.16` | API only | Reasonable API baseline, but not enough upside over local options to justify the dependency |
| [Cohere embed-v4.0](https://docs.cohere.com/v1/docs/embeddings) | 2025-04-15 ([announcement](https://docs.cohere.com/changelog/embed-multimodal-v4)) | 256 / 512 / 1024 / 1536 | 128K | Technically attractive on context length, but no local result here | API only | Watch only |
| [mixedbread-ai/deepset-mxbai-embed-de-large-v1](https://huggingface.co/mixedbread-ai/deepset-mxbai-embed-de-large-v1) | 2024 | 1024 | not confirmed in checked card | Model card explicitly scopes it to German and English | Local / API | Rule out for Ukrainian |
| [EuroLLM collection](https://huggingface.co/collections/EuroLLM) | n/a for embeddings | n/a | n/a | No embedder candidate surfaced | n/a | Watch only; not actionable for `#1338` or `#1341` yet |

## Comparative Analysis

### Best fit for modern Ukrainian textbooks

`BAAI/bge-m3` is the only dense choice that still wins once the full matrix is in:

- It ties the best `modern` Recall@10 at `1.00`, but it separates on ranking quality with the best `modern` nDCG@10 (`0.997`).
- `multilingual-e5-large-instruct` is the only challenger worth keeping in reserve, but its `512`-token ceiling is misaligned with the repo's section lengths.
- `jina-v3` no longer deserves provisional-upset status after the full run. It ties BGE only on `modern` Recall@10, loses on `modern` nDCG@10, and is materially slower.
- `gte-multilingual-base` is the efficiency option, not the quality option. `EmbeddingGemma-300M` is out of contention on retrieval quality. `Qwen3-0.6B` remains blocked locally.

### Why the archaic recommendation differs

- Every completed dense result still shows a large modern-versus-archaic drop, and no dedicated reranker closes it on top of FTS5 candidates.
- That keeps the `#1335` split architecture intact: modern justifies a dense stage, while archaic still wants metadata-first routing and cleaner section/work boundaries.
- The T3-T4 dense question should be reopened only if we get either a historical-Slavic-aware embedder or new implementation evidence that metadata-first routing is failing in practice.

## Sovereign-Ukraine Watch Item

The [January 2026 sovereign-LLM announcement](https://digitalstate.gov.ua/news/govtech/ukraine-moves-toward-a-sovereign-ai-model-national-llm-to-enter-beta-in-2026) matters strategically, but it does not change `#1338` today:

- the public announcement is for a generative Ukrainian-adapted Gemma-based LLM, not an embedding model
- it is still the right watch item for a future Ukrainian-first embedder
- the implementation implication is architectural, not tactical: keep the dense stage swappable so a sovereign embedding model can drop in later without redesigning the retrieval stack

## Bottom Line

- `BAAI/bge-m3` is the `#1338` choice. It ties the top `modern` Recall@10 at `1.00`, posts the best `modern` nDCG@10 at `0.997`, and remains the strongest completed dense model across the full matrix.
- `#1341` stays metadata-first for `middle_ukrainian` and `old_east_slavic`. The best dense result is still only `0.50` / `0.30`, and both dedicated rerankers leave archaic FTS5 candidate recall at `0.10` / `0.10`.
- Dedicated rerankers are worth considering only as T1-T2 precision layers on top of a stronger candidate generator. They are not a rescue path for archaic retrieval.
- `Qwen3-Embedding-0.6B` stays deferred unless a future follow-up ticket funds CPU or smaller-batch execution for a new decision need. The completed matrix already resolved the current embedder and architecture choices without it.

## 2026-12-01 retrieval benchmark

Keep FTS5 for lexical search and retain metadata-first routing for historical
sources. Evaluate BGE-M3 as an additional candidate generator for Middle
Ukrainian first. On the shared pool it raised Recall@10 from 0.333 to 0.583 and
nDCG@10 from 0.279 to 0.361. Reranking the FTS5 candidates reached 0.383 and
0.289, and fusing FTS5 with BGE-M3 reached 0.517 and 0.330. Old East Slavic also
gained recall with dense BGE-M3, but it reached only 0.300. Modern's label
coverage and provenance warrant a larger human-labeled comparison before
changing retrieval there.

### Shared-pool scores

Each cell gives Recall@10 / nDCG@10, averaged over the ten original queries in
that tier. The benchmark scores against the original relevance lists, including
labels missing from the source snapshot. FTS5 uses BM25. The FTS5 fusion rows
combine its top 50 candidates with each dense method's top 50 using reciprocal
rank fusion with a rank constant of 60.

| Method | Modern | Middle Ukrainian | Old East Slavic |
|---|---:|---:|---:|
| FTS5 | 0.167 / 0.160 | 0.333 / 0.279 | 0.100 / 0.100 |
| FTS5 + BGE reranker | 0.167 / 0.200 | 0.383 / 0.289 | 0.100 / 0.100 |
| BGE-M3 dense | 0.200 / 0.220 | 0.583 / 0.361 | 0.300 / 0.269 |
| Granite dense | 0.167 / 0.153 | 0.300 / 0.226 | 0.200 / 0.150 |
| Harrier dense | 0.200 / 0.187 | 0.567 / 0.284 | 0.150 / 0.139 |
| FTS5 + BGE-M3 dense, reciprocal rank fusion | 0.200 / 0.214 | 0.517 / 0.330 | 0.300 / 0.192 |
| FTS5 + Granite dense, reciprocal rank fusion | 0.167 / 0.167 | 0.417 / 0.271 | 0.200 / 0.148 |
| FTS5 + Harrier dense, reciprocal rank fusion | 0.233 / 0.209 | 0.467 / 0.295 | 0.200 / 0.137 |
| BGE-M3 dense + BGE-M3 sparse, reciprocal rank fusion | 0.233 / 0.288 | 0.483 / 0.314 | 0.150 / 0.131 |

BGE-M3 led the dense models on the 21 human-curated queries pooled across
tiers, at 0.421 Recall@10 and 0.300 nDCG@10. Harrier was closest on Middle
Ukrainian recall among the dense challengers (0.567), with lower nDCG@10
(0.284). Both variants that reached 0.233 Modern recall gave up Middle
Ukrainian and Old East Slavic recall compared with dense BGE-M3.

### Coverage and full-tier FTS5

| Tier | Evaluated passages | Distinct evaluated chunk IDs | Available / original label IDs | Queries with zero available labels | Recall@10 ceiling | Shared-pool FTS5 top-50 recall | Full-tier FTS5 top-50 recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Modern | 396 | 396 | 12 / 30 | 2 | 0.400 | 0.200 | 0.100 |
| Middle Ukrainian | 393 | 393 | 9 / 9 | 0 | 1.000 | 0.467 | 0.200 |
| Old East Slavic | 394 | 393 | 9 / 12 | 1 | 0.800 | 0.100 | 0.100 |

The recall ceiling averages the fraction of labels available for each query,
so it can differ from the tier's aggregate label coverage. The April Modern
BGE-M3 recall of 1.000 is unattainable on this snapshot. Nine of the ten Modern
queries also use BGE-generated labels. Treat April as a historical result and
compare methods within the December snapshot.

The reranker can only recover labels in the FTS5 top 50. It reached that
candidate ceiling on Old East Slavic and improved the ordering on Modern
without recovering more labels at rank ten. In the separate full-tier FTS5 run,
Modern scored 0.000 / 0.000, Middle Ukrainian 0.100 / 0.042, and Old East Slavic
0.100 / 0.100. The full-tier pools were 54,127, 19,590, and 10,202 passages,
respectively. The dense and fusion methods were measured on the shared pools.

### Run and model revisions

The run targeted 1,000 randomly sampled passages per tier with seed 42. The
first BGE-M3 attempt exceeded the eight-process-thread limit at 13 threads and
was excluded. With the revised CPU thread settings, BGE-M3 reached 384
passages per tier before the runtime guard stopped sampling. The other
embedders used that prefix, and every shared-pool method included the available
labeled passages. Rankings count a chunk ID once.

The model runs used CPU inference in float32 with a 512-token limit, three
PyTorch math threads, an eight-process-thread limit, and a 12 GiB process
address-space limit. The log recorded a peak of seven process threads for each
embedder and the reranker. The runner allowed up to 90 minutes per inference
phase. The two open-weight challengers came from the MTEB model listings. Those
listings informed candidate selection. The scores above come from our queries
and sources. [Granite on MTEB](https://leaderboard.mteb.org/models/ibm-granite/granite-embedding-311m-multilingual-r2),
[Harrier on MTEB](https://leaderboard.mteb.org/models/microsoft/harrier-oss-v1-270m).

| Model ID | Pinned revision |
|---|---|
| `BAAI/bge-m3` | `5617a9f61b028005a4858fdac845db406aefb181` |
| `ibm-granite/granite-embedding-311m-multilingual-r2` | `44399559930365213510b1ee2eb15ded83374f0e` |
| `microsoft/harrier-oss-v1-270m` | `31de22b673913c7d658c0f03f792d77c2dcf8ebd` |
| `BAAI/bge-reranker-v2-m3` | `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e` |

- Harness commit `40b37bc248a922e86a1c1400671c2a086fadc624`
- Frozen queries SHA-256 `b477f1c4e0f3dd326f9072181329c1f185d335e787a6ac8cc07d7b55c012331c`
- Source snapshot SHA-256 `260213072fe896b83720394965cd783b58e8486a0002af85f450b81d429fc8a5`
- Runner SHA-256 `752474b13886f01422a442bf6b2ddedc28fa4a59221be42c2e4c26fc4999deae`
- Run log SHA-256 `2a75a746cd3aa85ba857235c585c4852398ca5a2419f56b26c574d50b143d330`
- Raw results SHA-256 `a4cac8b728462b7323f002b1a4d62cb463fb868bdb8391cc4c621032a2c3e8eb`

The [results JSON](../../../scripts/rag/benchmark_results.json) retains the
April rows and records the December scores, software versions, and pool
fingerprints under `2026-12-01`. The two runs used different source snapshots
and sample sizes. The December comparison measures relevance on the shared
pools. A move to pgvector has no demonstrated relevance benefit under identical
vectors, scoring, and search exactness. A storage decision needs production
latency and scale measurements.
