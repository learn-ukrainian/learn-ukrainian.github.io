# Docs census — 2026-12-20

Deterministic census for issue [#14139](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14139) (AC-01 only).
Generated from Git history and tracked files only; no files under `docs/` were deleted or modified.
AC-02 (disposition) and AC-03 (cleanup tickets) are out of scope for this PR.

## Snapshot and verification

| Field | Value |
| --- | --- |
| Base commit | `c24e2393789722a2c173535c1c7121a34b74fc67` |
| `git ls-files docs \| wc -l` on base | 1538 |
| CSV data rows | 1538 |
| Tracked files scanned for `inbound_refs` | 29773 |
| Reference date for age calculations | `2026-12-20` |
| Output CSV | [`docs-census-2026-12-20.csv`](docs-census-2026-12-20.csv) |
| Exact byte-SHA-256 duplicate groups | 0 |
| Whitespace-normalized duplicate groups (informational) | 0 |
| Random spot-check (seed 14139) vs `git log -1` and `git grep -I -F` | 20 rows, 0 mismatches |

## State totals

| State | Count | Share |
| --- | ---: | ---: |
| `current` | 543 | 35.3% |
| `stale` | 926 | 60.2% |
| `obsolete` | 66 | 4.3% |
| `duplicate` | 0 | 0.0% |
| `unknown` | 3 | 0.2% |
| **Total** | **1538** | **100.0%** |

## Classification rules (deterministic priority order)

1. **`obsolete`** — strong top-of-file status marker (frontmatter `lifecycle`/`status` or top banner/heading declaring `SUPERSEDED`, `ARCHIVED`, `OBSOLETE`, or `DEPRECATED`), OR under `docs/archive/` or `docs/**/_archive/`, OR last commit ≥180 days ago with `path_refs=0` and `dead_code_refs>=3`.
2. **`duplicate`** — exact raw SHA-256 match with another tracked `docs/` file (canonical copy kept with highest `path_refs`, non-archive path, shortest path).
3. **`unknown`** — binary/non-text, empty, or missing commit date.
4. **`stale`** — `dead_code_refs>=2`, OR last commit ≥180 days ago, OR last commit ≥120 days ago with `path_refs=0` and no non-generic `basename_refs`.
5. **`current`** — remaining active files (recent `<120d` or referenced with `<2` dead refs).

## Counts per top-level folder and state

| Top folder | Total | current | stale | obsolete | duplicate | unknown |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `research` | 480 | 104 | 373 | 3 | 0 | 0 |
| `l2-uk-en` | 134 | 11 | 105 | 18 | 0 | 0 |
| `references` | 102 | 10 | 91 | 0 | 0 | 1 |
| `projects` | 99 | 75 | 20 | 4 | 0 | 0 |
| `decisions` | 66 | 18 | 38 | 10 | 0 | 0 |
| `best-practices` | 64 | 35 | 29 | 0 | 0 | 0 |
| `architecture` | 63 | 23 | 36 | 4 | 0 | 0 |
| `atlas` | 50 | 49 | 0 | 0 | 0 | 1 |
| `runbooks` | 48 | 36 | 12 | 0 | 0 | 0 |
| `bug-autopsies` | 44 | 22 | 22 | 0 | 0 | 0 |
| `prompts` | 44 | 34 | 9 | 1 | 0 | 0 |
| `resources` | 37 | 5 | 32 | 0 | 0 | 0 |
| `(root)` | 27 | 10 | 15 | 2 | 0 | 0 |
| `plans` | 24 | 13 | 11 | 0 | 0 | 0 |
| `status` | 23 | 0 | 21 | 2 | 0 | 0 |
| `epics` | 21 | 10 | 5 | 6 | 0 | 0 |
| `practice` | 19 | 12 | 7 | 0 | 0 | 0 |
| `l2-uk-direct` | 18 | 1 | 16 | 1 | 0 | 0 |
| `poc` | 14 | 6 | 8 | 0 | 0 | 0 |
| `audits` | 13 | 4 | 8 | 1 | 0 | 0 |
| `design` | 13 | 3 | 9 | 1 | 0 | 0 |
| `proposals` | 12 | 2 | 10 | 0 | 0 | 0 |
| `folk-epic` | 11 | 6 | 5 | 0 | 0 | 0 |
| `issues` | 9 | 0 | 9 | 0 | 0 | 0 |
| `archive` | 8 | 0 | 0 | 8 | 0 | 0 |
| `session-state` | 7 | 6 | 1 | 0 | 0 | 0 |
| `templates` | 7 | 7 | 0 | 0 | 0 | 0 |
| `style-cards` | 6 | 6 | 0 | 0 | 0 | 0 |
| `agent-channels` | 5 | 1 | 4 | 0 | 0 | 0 |
| `dev` | 5 | 0 | 5 | 0 | 0 | 0 |
| `dispatch-briefs` | 5 | 2 | 3 | 0 | 0 | 0 |
| `evaluations` | 5 | 5 | 0 | 0 | 0 | 0 |
| `knowledge` | 5 | 4 | 1 | 0 | 0 | 0 |
| `pedagogy` | 5 | 0 | 5 | 0 | 0 | 0 |
| `sources` | 5 | 5 | 0 | 0 | 0 | 0 |
| `bio-epic` | 4 | 2 | 1 | 1 | 0 | 0 |
| `lexicon` | 4 | 4 | 0 | 0 | 0 | 0 |
| `guides` | 3 | 0 | 2 | 1 | 0 | 0 |
| `rules` | 3 | 0 | 3 | 0 | 0 | 0 |
| `eval` | 2 | 0 | 2 | 0 | 0 | 0 |
| `experiments` | 2 | 1 | 1 | 0 | 0 | 0 |
| `reboot` | 2 | 0 | 2 | 0 | 0 | 0 |
| `strategy` | 2 | 1 | 0 | 1 | 0 | 0 |
| `agents` | 1 | 0 | 0 | 1 | 0 | 0 |
| `ci` | 1 | 1 | 0 | 0 | 0 | 0 |
| `datasets` | 1 | 1 | 0 | 0 | 0 | 0 |
| `dispatch-queue` | 1 | 1 | 0 | 0 | 0 | 0 |
| `examples` | 1 | 0 | 0 | 0 | 0 | 1 |
| `guardrails` | 1 | 1 | 0 | 0 | 0 | 0 |
| `handoffs` | 1 | 0 | 1 | 0 | 0 | 0 |
| `machinery` | 1 | 0 | 1 | 0 | 0 | 0 |
| `monitor-api` | 1 | 1 | 0 | 0 | 0 | 0 |
| `ocr` | 1 | 0 | 1 | 0 | 0 | 0 |
| `ops` | 1 | 1 | 0 | 0 | 0 | 0 |
| `playbooks` | 1 | 1 | 0 | 0 | 0 | 0 |
| `reports` | 1 | 0 | 1 | 0 | 0 | 0 |
| `test-prune` | 1 | 1 | 0 | 0 | 0 | 0 |
| `third-party` | 1 | 0 | 1 | 0 | 0 | 0 |
| `token-usage` | 1 | 1 | 0 | 0 | 0 | 0 |
| `verification` | 1 | 1 | 0 | 0 | 0 | 0 |
| `workflows` | 1 | 0 | 0 | 1 | 0 | 0 |
| **Total** | **1538** | **543** | **926** | **66** | **0** | **3** |

## Top 30 clearest obsolete candidates

Ranked deterministically by: strong status marker, `docs/archive/` location, zero repo-relative `path_refs`, higher `dead_code_refs`, and older `last_content_commit_date`.

| # | Path | Last commit | path_refs | inbound_refs | dead_code_refs | Signal |
| ---: | --- | --- | ---: | ---: | ---: | --- |
| 1 | `docs/archive/ua-eval-harness/README.md` | 2026-07-30 | 2 | 335 | 0 | L1: # Archived UA evaluation harness documentation |
| 2 | `docs/architecture/adr/adr-018-entire-acp-context-layer.md` | 2026-10-28 | 0 | 1 | 11 | L3: **Status**: Superseded — the Entire integration was removed from the repository, with no successor |
| 3 | `docs/epics/a1-upgrade-inventory.md` | 2026-11-18 | 0 | 1 | 0 | L3: **Superseded (2026-09-21).** `--upgrade` is abandoned for A1–B2 |
| 4 | `docs/prompts/orchestrators/a1/remediation-build-orchestrator.md` | 2026-12-20 | 0 | 12 | 0 | L3: > **Superseded.** The module paths below have been retired. Do not run this prompt. |
| 5 | `docs/decisions/2026-06-14-v7-1-wiki-driven-writer.md` | 2026-06-14 | 1 | 1 | 5 | L1: # SUPERSEDED — V7.1 wiki-driven writer (LLM-as-renderer via structural refactor + wiki quality phase) |
| 6 | `docs/design/build-module-v5.md` | 2026-10-01 | 3 | 3 | 4 | L2: lifecycle: superseded |
| 7 | `docs/architecture/ARCHITECTURE.md` | 2026-11-22 | 15 | 41 | 4 | L2: lifecycle: superseded |
| 8 | `docs/decisions/2026-06-14-a1-m15-24-shape-contract.md` | 2026-06-14 | 1 | 1 | 2 | L1: # SUPERSEDED — a1-m15-24 module shape contract: dialogue format, citation discipline, source-blockquote exemption |
| 9 | `docs/decisions/2026-07-22-pytest-four-shard-matrix.md` | 2026-10-01 | 2 | 2 | 2 | L2: lifecycle: superseded |
| 10 | `docs/workflows/review-content.md` | 2026-10-01 | 2 | 4 | 2 | L2: lifecycle: superseded |
| 11 | `docs/agents/AGENT-CAPABILITY-MATRIX.md` | 2026-11-17 | 7 | 16 | 2 | L2: lifecycle: superseded |
| 12 | `docs/v5-v3-to-v6-phase-mapping.md` | 2026-04-17 | 3 | 3 | 1 | L3: > **STATUS — SHELVED (2026-04-14).** This migration was superseded by |
| 13 | `docs/decisions/2026-06-14-autonomous-codex-dispatch-narrow-class.md` | 2026-10-01 | 3 | 3 | 1 | L2: lifecycle: superseded |
| 14 | `docs/epics/a1-upgrade-operating-rules.md` | 2026-11-18 | 3 | 6 | 1 | L3: **Superseded (2026-09-21).** `--upgrade` is abandoned for A1–B2 |
| 15 | `docs/epics/fresh-build-a1-arc.md` | 2026-12-20 | 43 | 48 | 1 | L2: lifecycle: superseded |
| 16 | `docs/decisions/2026-06-14-wiki-driven-prompt-generator.md` | 2026-06-14 | 1 | 1 | 0 | L1: # SUPERSEDED — Wiki-driven prompt generator (V7.1 evolution, NOT V8 greenfield) |
| 17 | `docs/audits/bio-4005-bilash-agy-review-2026-06-29.md` | 2026-06-29 | 1 | 1 | 0 | L1: > **Superseded framing note (2026-06-29):** this raw AGY review is retained as |
| 18 | `docs/projects/open-model-data/cycle007-evidence-compile-throughput.md` | 2026-09-14 | 1 | 2 | 0 | L5: > Superseded by the active ULDR dataset architecture under epic `#6321`. |
| 19 | `docs/projects/open-model-data/cycle007-storage-custody.md` | 2026-09-14 | 1 | 2 | 0 | L5: > Superseded by the active ULDR dataset architecture under epic `#6321`. |
| 20 | `docs/projects/open-model-data/PHASE_3_7_PRODUCTION_SHARDS.md` | 2026-09-22 | 1 | 2 | 0 | L4: > **ARCHIVED / SUPERSEDED (2026-09-22):** |
| 21 | `docs/epics/a1-upgrade-landing-contract.md` | 2026-09-27 | 3 | 4 | 0 | L3: **Superseded (2026-09-21).** `--upgrade` is abandoned for A1–B2 |
| 22 | `docs/epics/curriculum-upgrade-phase1-spec.md` | 2026-09-27 | 5 | 8 | 0 | L3: **Superseded (2026-09-21).** `--upgrade` is abandoned for A1–B2 |
| 23 | `docs/architecture/ADR_013_LITERARY_POLTAVA_ALIGNMENT.md` | 2026-10-01 | 4 | 4 | 0 | L2: lifecycle: superseded |
| 24 | `docs/architecture/ADR_016_BASE_MODEL_LEAPFROGGING_AND_DATASET_VALUATIONS.md` | 2026-10-01 | 1 | 1 | 0 | L2: lifecycle: superseded |
| 25 | `docs/guides/HUGGINGFACE_GEMMA_FINETUNING_GUIDE.md` | 2026-10-01 | 6 | 6 | 0 | L2: lifecycle: superseded |
| 26 | `docs/l2-uk-en/ACTIVITY-GUIDELINES.md` | 2026-10-01 | 4 | 6 | 0 | L2: lifecycle: superseded |
| 27 | `docs/research/DATASET_UNIQUENESS_AND_UNLP_GAP_ANALYSIS.md` | 2026-10-01 | 4 | 4 | 0 | L2: lifecycle: superseded |
| 28 | `docs/research/UNLP_DATASET_SURVEY_AND_EVALUATION.md` | 2026-10-01 | 4 | 4 | 0 | L2: lifecycle: superseded |
| 29 | `docs/strategy/STRATEGY_MAKING_GOOGLE_NOTICE_OUR_BENCHMARKS.md` | 2026-10-01 | 6 | 6 | 0 | L2: lifecycle: superseded |
| 30 | `docs/MASTER-PLAN.md` | 2026-10-02 | 6 | 6 | 0 | L2: lifecycle: superseded |

## Method notes and known limits

- `inbound_refs` is the count of matching lines across all tracked non-binary repository files (excluding the file itself) matching either the repo-relative `path` or the `basename`, matching `git grep -I -F -e <path> -e <basename>`. The `evidence` column breaks this into `path_refs` and `basename_refs` and flags generic basenames (e.g., `README.md`, `index.md`, `STATUS.md`).
- `dead_code_refs` counts unique inline-backtick paths (outside fenced code blocks) starting with tracked repository prefixes (plus historical `starlight/`) that do not exist in `git ls-files`. Every counted path is listed in full in the CSV `evidence` column (`dead_refs=N(...)`, no truncation). Curriculum shorthand `plans/<track>/...` resolves against `curriculum/l2-uk-en/plans/<track>/...` when present. Paths explicitly described in source text as unbuilt/absent/not-existing are excluded from `dead_code_refs` and recorded separately in `evidence` as `unbuilt_refs=N(...)`. External/runtime/deployed paths (`lu_machinery/`, `dashboards/`, `.agent/`, `.claude/`, `.codex/`, `.gemini/`, `data/`, `audit/`, `batch_state/`) are excluded to avoid false positives. Note that `docs/architecture/writer-worker-lifecycle.md` references rules that moved to `lu_machinery`.
- Top-level status/lifecycle markers require file-level metadata (YAML column-0 keys, JSON top-level keys, Markdown frontmatter, or a top-of-file banner/heading). Nested record statuses (such as individual entries in `docs/decisions/decisions.yaml`) are not treated as document status.
- Age ≥180 days drives a large share of `stale` counts in static dossiers and reference catalogues (especially `docs/research/` and `docs/references/`); AC-02 should weigh document family before retiring old reference material.
- `proposed_state` is a deterministic triage signal for AC-02, not a deletion decision.
