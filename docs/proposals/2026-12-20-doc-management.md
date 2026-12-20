# Proposal: Usable Documentation Management Model for `learn-ukrainian`

**Issue:** [#14138](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14138) · **Date:** 2026-12-20 · **Status:** Proposal for council review (AC-04) and operator decision (AC-05)
**Author:** Gemini 4 Neon (High) (`cto-neon-14138`) · **Scope:** Tracked `docs/` in `learn-ukrainian` (curriculum content and `lu-machinery` docs are out of scope)

---

## Executive Summary & Recommendation

**Recommendation: Evolve our existing `docs/knowledge/catalogue.yaml` and `lu_machinery.docs` tooling into a strict two-tier docs-as-code model (Option A). Do not adopt LangChain OpenWiki (Option B) or a static doc-site generator (Option C).**

We already have 100% CI-enforced file coverage and one deterministic search tool (`lu_machinery.docs.find` / `GET /api/knowledge/find`, built in [#9412](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/9412)). Documentation feels unusable because **~100–150 living operational specs are buried inside ~1,400 frozen records, research dossiers, and retired plans**, with **no freshness clock**, **60 fragmented folders**, and **superseded files left in place with informal banners** that slip past CI.

Five bounded upgrades to our existing tools solve the root cause with zero new dependencies and $0 recurring LLM cost:

1. **Split Living docs from Frozen records** using 6 explicit `doc_type` values (`contract`, `runbook`, `standard`, `reference`, `proposal`, `record`).
2. **Use YAML frontmatter as source of truth on Living Markdown docs only** (`doc_type`, `status`, `owner`, `last_verified`, `review_in_days`, `verified_against`); keep frozen records and non-Markdown files governed at the family level in `catalogue.yaml`.
3. **Delete obsolete docs by default and move retained history to `docs/archive/`** — banning informal in-place superseded banners outside immutable ADRs.
4. **Scope `docs.find` and a fully generated `docs/README.md` to active Living docs first**, shrinking default search from 2,950 files (~3.85 s) to ~150–250 files (<0.3 s).
5. **Move SQLite `store_registry` (764 lines) out of `catalogue.yaml` into `docs/knowledge/stores.yaml`**, and run a weekly non-blocking freshness and code-drift digest per owner stream.

---

## 1. Current State on `origin/main` (Measured 2026-12-20)

- **Volume & sprawl:** **1,538** tracked files under `docs/` (1,425 `.md`, 37 `.json`, 32 `.yaml`, 26 `.html`, including **15 `.md`+`.html` duplicate pairs**) spread across **60 top-level folders** (**33 with <=5 files**, 15 single-file) plus **27 loose root files**. Over half are dossiers, references, or project archives (`research/` 480, `l2-uk-en/` 134, `references/` 102, `projects/` 99).
- **Monolith & low frontmatter:** Only **31 / 1,425 Markdown files (2.2%)** carry YAML frontmatter. Status lives in a **2,979-line (154 KB)** `docs/knowledge/catalogue.yaml` that also holds 764 lines of SQLite `store_registry` rows and **27 `residual` paths** unclassified since 2026-10-01.
- **Unenforced banners & live search failure:** **52 `.md` files** mention superseded/deprecated/obsolete/archived in their first 800 characters, yet `test_docs_catalogue_coverage.py` only checks the literal phrase `"superseded by"`. Running `lu_machinery.docs.find "bio wiki queue"` scans **2,950 files in 3.85 s** (7,116 candidates) and returns `docs/bio-epic/**` as `[current]` (#1) and `docs/bio-epic/phase-4-wiki-queue.md` as `[unclassified]` (#2), completely missing its `> **SUPERSEDED (2026-12-19):**` banner.
- **Entry-map & proposal friction:** Hand-written prose in `docs/README.md` still claims "36 top-level files", "33 best-practices" (64 actual), and retired command `scripts.docs.catalogue`. Worse, `docs/proposals/*` defaults to `lifecycle: archive`, so even a brand-new proposal is flagged `historical` unless someone hand-edits `catalogue.yaml`.

---

## 2. Research & Alternatives (AC-01)

### 2.1 Established Docs-as-Code Practice for Agent-Used Repos

- **Purpose-based doc types + immutable records:** **Diátaxis** ([diataxis.fr](https://diataxis.fr/), Daniele Procida, established 2014–2021, ongoing) splits docs by purpose (*tutorials, how-to guides, reference, explanation*). Engineering teams pair it with immutable numbered ADRs such as **MADR** ([github.com/adr/madr](https://github.com/adr/madr), pushed 2026-12-11) and separate *living* specs from *frozen* historical records.
- **Explicit owners & freshness dates:** *Software Engineering at Google*, Ch. 10 ("Documentation", Winters, Manshreck, Wright; O'Reilly March 2020; HTML [abseil.io/resources/swe-book/html/ch10.html](https://abseil.io/resources/swe-book/html/ch10.html), April 2021) documents `g3doc` freshness headers (`owner` + `reviewed` date) with automated reminders. UK GDS **Tech Docs Template** ([github.com/alphagov/tech-docs-gem](https://github.com/alphagov/tech-docs-gem), MIT, active 2026-12-19) standardizes YAML frontmatter `last_reviewed_on` + `review_in` (e.g., `3 months`, `6 months`), alerting owners asynchronously without blocking unrelated PRs.
- **Progressive disclosure for AI agents:** **Anthropic** (*Effective Context Engineering for AI Agents*, [anthropic.com/research/effective-context-engineering-for-ai-agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents), 2025-09-29; [code.claude.com/docs/en/memory](https://code.claude.com/docs/en/memory), active 2026) recommends lean root context plus just-in-time retrieval. **OpenAI** (*Harness Engineering*, Ryan Lopopolo, [openai.com/index/harness-engineering/](https://openai.com/index/harness-engineering/), 2026-02-11) warns monolithic manuals rot and prescribes a short routing map (`AGENTS.md`, [github.com/agentsmd/agents.md](https://github.com/agentsmd/agents.md), MIT, 26,142 stars, updated 2026-09-10) over a structured `docs/` tree with mechanical freshness/link linters. **`/llms.txt`** ([github.com/AnswerDotAI/llms-txt](https://github.com/AnswerDotAI/llms-txt), Apache-2.0, created 2024-09-01, active 2026-12-19; [llmstxt.org](https://llmstxt.org/)) formalizes a compact generated Markdown index so agents locate the right file in one read.

### 2.2 LangChain "OpenWiki" Verification (GitHub API, 2026-12-20)

- **Existence & nature:** **Exists** — [github.com/langchain-ai/openwiki](https://github.com/langchain-ai/openwiki) (npm `openwiki`, built on `deepagentsjs`). It is a Node.js (>=22.22.0) CLI and coding-agent MCP integration that uses an LLM to **generate and incrementally update a linked Markdown code wiki in `openwiki/`** (OKF v0.3), tracking source-line "Claims" in `openwiki/.claims/`, with multi-repo linking (`openwiki link`) and a CDN-backed graph viewer (`openwiki visualize`).
- **Licence & maintenance:** **MIT** licence; very active — created 2026-06-22, **18,422 stars**, 261 open issues, latest release **v0.10.1** (2026-12-19), pushed **2026-12-20**.
- **Fit for `learn-ukrainian`: Does NOT fit as our doc management model.**
  1. *Wrong problem:* OpenWiki generates a second, parallel LLM-written wiki from code; it does **not** classify, own, expire, or retire our 1,538 existing `docs/` files.
  2. *Already piloted and deleted:* Piloted under ADR-013 / [#5541](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/5541) (PR #8171, 2026-09-17, v0.5.2, 8 pages). Epic [#5535](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/5535) closed `NOT_PLANNED` (2026-10-28) because it had no runtime consumer beyond CI mapping and duplicated `docs.find`; `openwiki/` was deleted in PR #13141 (2026-11-17).
  3. *Governance friction:* Defaults to injecting routing blocks into `AGENTS.md`/`CLAUDE.md` (conflicting with `agents_extensions/` deploy copies), requires Node 22.22+ and ongoing LLM/CI spend (plus a write-scoped PAT for scheduled PRs), and risks paraphrasing binding rules or Ukrainian-language policy out of sync with code and VESUM. *(Only revisit later if we want an optional, read-only cross-repo code browser across `learn-ukrainian`, `lu-machinery`, and `hramatka`.)*

### 2.3 Alternatives Comparison

| Criterion | **Option A: Evolve `catalogue.yaml` + Two-Tier Docs-as-Code (Recommended)** | **Option B: LangChain OpenWiki (`openwiki/`)** | **Option C: Static Doc-Site (MkDocs Material / Starlight)** |
| --- | --- | --- | --- |
| Fixes 1,538-file sprawl & retirement | **Yes** — clear types, delete/archive rules, residual = 0 | **No** — leaves `docs/` unmanaged behind a parallel tree | **Partial** — adds nav chrome; still needs metadata & pruning |
| Freshness & code-drift checks | **Yes** — `last_verified`, `review_in_days`, `verified_against` | **Code summaries only** — not curated `docs/` | **No** — needs custom scripts anyway |
| Agent discovery speed & safety | **High** — generated map + living-first `docs.find` (<0.3 s) | **Medium** — synthesized prose risks rule/language drift | **Low/Medium** — built for browser UI, not CLI agents |
| Cost & complexity | **Minimal** — extends `lu_machinery.docs`; $0 LLM cost | **High** — Node 22.22+, recurring tokens, CI PR churn | **Medium** — build pipeline & theme maintenance (Starlight already rejected for `site/`) |
| Rollback | **Trivial** — per-wave `git revert` | Easy to delete; high sunk cost (proved in #5535 -> #13141) | **Hard** — heavy layout/link churn |

---

## 3. Target Design (AC-02)

### 3.1 Two Tiers, Six Document Types & Directory Hygiene

Every file under `docs/` is either **Living** (accurate today; target ~100–150 files) or **Frozen / Data** (immutable once merged; ~1,350 files):

| `doc_type` | Tier | Purpose & Canonical Homes | Freshness SLA |
| --- | --- | --- | --- |
| `contract` | Living | Binding architecture, schemas, north star, lesson contracts (`docs/architecture/`, `docs/north-star.md`, `docs/lesson-contract.md`, `docs/lesson-schema*`) | 90 days |
| `runbook` | Living | Repeatable operational and pipeline procedures (`docs/runbooks/`) | 60 days |
| `standard` | Living | Engineering, review, pedagogy, and authoring best practices (`docs/best-practices/`, `docs/templates/`) | 90 days |
| `reference` | Living | Script, API, workstream, and corpus inventories — prefer generated (`docs/SCRIPTS.md`, `docs/MONITOR-API.md`, `docs/WORKSTREAMS.md`, `docs/corpus-inventory.md`) | 60 days |
| `proposal` | Living (time-boxed) | Active RFCs, designs, and work plans (`docs/proposals/`, `docs/design/`, `docs/plans/`, `docs/epics/`) | 30–60 days (graduate or retire) |
| `record` | Frozen / Data | ADRs (`docs/architecture/adr/`), dated decisions (`docs/decisions/`), bug autopsies (`docs/bug-autopsies/`), research dossiers (`docs/research/`), resource tables (`docs/resources/`, `docs/references/`), completed audits, `docs/archive/` | None (immutable; ADRs use `superseded_by`) |

After [#14139](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14139) cleanup, merge the 33 sparse folders (<=5 files) into canonical homes (**<=15 top-level folders**, down from 60), trim root files from **27 to <=8**, and delete the **15 unreferenced `.html` twins**. High-traffic folders (`architecture/`, `runbooks/`, `best-practices/`, `decisions/`, `research/`, `knowledge/`, `archive/`) stay put. Authority precedence remains unchanged from `docs/architecture/docs-authority-lifecycle.md`: Code + tests > Config-as-policy > `agents_extensions/shared/rules/` (`/api/rules`) > Living `docs/` > Frozen `record`/`archive`.

### 3.2 Metadata, Ownership & Freshness

- **Split the monolith:** Move `store_registry` (764 lines) and `data_store` entries out of `docs/knowledge/catalogue.yaml` into `docs/knowledge/stores.yaml`. Change `docs/proposals/*` default lifecycle from `archive` to `draft`.
- **Frontmatter-first on Living Markdown docs only:** Every Living `.md` file carries YAML frontmatter, which overrides the family default (eliminating duplicate YAML overrides):

```yaml
---
doc_type: runbook            # contract | runbook | standard | reference | proposal
status: active               # draft | active | superseded | archived
owner: infra-harness         # valid stream/area key from scripts/config/issue_streams.yaml
last_verified: 2026-12-20    # YYYY-MM-DD last checked against code/behavior
review_in_days: 60           # 30 | 60 | 90
verified_against:            # optional tracked code/config paths this doc describes
  - lu_machinery/docs/catalogue.py
superseded_by: ""            # required only when status: superseded
---
```

- **Zero churn on Frozen records:** Research dossiers (453 BIO/FOLK files), resource tables, and non-Markdown files need **no frontmatter** — they inherit `doc_type: record` and lifecycle from their family entry in `catalogue.yaml`.
- **Two-signal freshness without PR gridlock:**
  1. *Clock:* `last_verified + review_in_days < today` marks a Living doc **overdue**.
  2. *Code drift:* Any `verified_against` path modified in Git after `last_verified` flags **drift-suspect**; a **deleted** `verified_against` path fails PR CI immediately.
  - Time-based expiry **never blocks unrelated PRs**. A weekly scheduled report groups overdue and drift-suspect docs by `owner` stream for CTO / driver triage.

### 3.3 Agent Discovery, Retirement & CI Checks

- **Generated compact entry map (`docs/README.md`, <=150 lines):** Fully generated from Living doc frontmatter + `catalogue.yaml` (`llms.txt` style) — active Living docs grouped by `doc_type` with one-line purpose, owner, and `last_verified`. Full family/archive tables move to a generated `docs/knowledge/FAMILIES.md`. Update `agents_extensions/shared/rules/task-scoped-reading.md` to point agents to `docs/README.md` + `lu_machinery.docs.find`.
- **Living-first `lu_machinery.docs.find` & `GET /api/knowledge/find`:** Default queries search **active Living docs + `entrypoints`** first (~150–250 files, <0.3 s), expanding to Frozen records/archives automatically when hits < 3 or when `--include-records`/`--include-archive` is passed. Add `--type <doc_type>` and show `[owner | last_verified | STALE]` on every hit.
- **Retirement policy (no in-place zombies):**
  - **Delete by default** for obsolete operational docs, dead queues, finished one-shot plans, and duplicate HTMLs (Git history is the archive), after `docs_inventory` backlinks + `git grep` confirm zero live code/rule/curriculum references.
  - **Move to `docs/archive/<YYYY>/`** when historical context still has readers (`status: archived` or `superseded_by`), excluded from default search.
  - **Ban in-place superseded banners** outside `docs/archive/` and immutable ADRs (`docs/architecture/adr/`). High-traffic externally linked paths may keep a <=10-line redirect stub for 90 days before deletion.
  - **Residual cap:** Clear all 27 legacy `residual` paths via [#14139](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14139); future `residual` entries require `added_on` and fail CI after **30 days**.
- **CI checks (zero new third-party dependencies):**
  - *Blocking PR Gate (<5 s):* `catalogue check` (100% coverage, Living frontmatter schema on new/edited docs, valid `owner`, existing `verified_against` paths, broadened banner-drift guard catching `superseded|deprecated|obsolete|retired` in the first 20 lines, generated `docs/README.md`/`FAMILIES.md` fresh, residual TTL <=30 days), `docs_inventory` changed-doc link check, and `.markdownlint.json`.
  - *Weekly scheduled audit (non-blocking):* `catalogue freshness --json` + `docs_inventory` orphan Living docs report.

### 3.4 Cost, Risks & Rollback

- **Cost:** $0 SaaS/LLM spend; ~7 small PRs across 4 waves; ~2 min per PR editing a Living doc.
- **Risks & mitigations:** (1) *Frontmatter fatigue* -> required on Living docs (~100–150 files) only, paired with deterministic `verified_against` drift checks. (2) *Broken links on deletion* -> mandatory `docs_inventory` + `git grep` reference proof before every Wave 2 PR (the pattern that saved 179 referenced files in PR #13141). (3) *Cross-repo tooling (`lu-machinery`)* -> Wave 1 tooling rolls in via a normal pin bump while Wave 2A cleanup proceeds independently.
- **Rollback:** Every wave is an isolated PR revertible with `git revert`; deleted files stay in Git history; `docs.find` scoping is bypassable via `--include-records --include-archive`.

---

## 4. Ordered Migration Plan (AC-03)

**Wave 0 (Prerequisite, in flight):** [#14139](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14139) produces `docs/knowledge/inventory/docs-census-2026-12-20.csv` and Opus dispositions (`delete` / `archive` / `merge` / `refresh`). Each ticket below consumes those dispositions.

| Wave & Ticket | Owner Stream | Depends On | Outcome | Owned Paths | Acceptance Checks |
| --- | --- | --- | --- | --- | --- |
| **1A:** Upgrade `lu_machinery.docs` for frontmatter, freshness & living-first search | `infra-harness` | #14138 GO | Support Living frontmatter, `doc_type`, `last_verified`/`review_in_days`/`verified_against`, split `stores.yaml`, broadened banner guard, 30-day residual TTL, generated `docs/README.md`/`FAMILIES.md`, and living-first `docs.find` (`--type`, `--include-records`/`--include-archive`). | `lu_machinery/docs/{catalogue,find,store_census}.py` (in `lu-machinery`), `pyproject.toml`, `uv.lock`, `tests/test_docs_*.py` | Unit tests cover frontmatter precedence, `phase-4-wiki-queue.md`-style banners, deleted `verified_against`, and living-first ranking; `test_docs_catalogue_coverage.py` green. |
| **1B:** Split `stores.yaml`, amend authority contract & clear 27 residuals | `epics` | 1A, #14139 AC-02 | Extract `store_registry` to `docs/knowledge/stores.yaml`; set `docs/proposals/*` default to `draft`; clear all 27 legacy `residual` entries; amend `docs-authority-lifecycle.md` (superseding ADR-013 OpenWiki clauses) and remove host path from `docs/knowledge/inventory/README.md`. | `docs/knowledge/{catalogue.yaml,catalogue.schema.json,stores.yaml}`, `docs/knowledge/inventory/README.md`, `docs/architecture/docs-authority-lifecycle.md` | `catalogue check --json` exits 0 with `residual: 0`; `store_census` passes on `stores.yaml`; zero host paths in `docs/knowledge/`. |
| **2A:** Delete obsolete docs, dead queues & unreferenced HTML twins | `epics` | #14139 AC-02 *(parallel with 1A)* | Remove all #14139 `delete` rows (including `docs/bio-epic/phase-4-wiki-queue.md`, obsolete root snapshots, and unreferenced `.html` pairs) after verifying zero live references. | File list from #14139 `delete` rows, `docs/knowledge/catalogue.yaml`, `docs/README.md` | `docs_inventory` + `git grep` show 0 broken references from `scripts/`, `site/`, `agents_extensions/`, `curriculum/`, or active `docs/`; `catalogue check` green. |
| **2B:** Archive historical docs & consolidate sparse folders | `epics` | 2A, 1B | Move #14139 `archive` rows under `docs/archive/<year>/`; merge sparse folders (<=5 files) into canonical homes (<=15 top-level folders, <=8 root files); use 90-day redirect stubs only for externally linked paths. | #14139 `archive` paths, `docs/archive/**`, `docs/knowledge/catalogue.yaml` | Top-level `docs/` folders <=15 and root files <=8 (or documented exceptions); 0 newly broken internal links in `docs_inventory`; `catalogue check` green. |
| **3A:** Onboard Living infra, ops, architecture & standard docs | `infra-harness` | 1B, 2B | Add verified frontmatter (`doc_type`, `status`, `owner`, `last_verified`, `review_in_days`, `verified_against`) to Living docs in `architecture/`, `runbooks/`, `best-practices/`, `design/`, `templates/`, and root references; refresh or retire stale pages. | Living `.md` files in `docs/architecture/*.md`, `docs/runbooks/**`, `docs/best-practices/**`, `docs/design/**`, `docs/templates/**`, root reference `.md` | `catalogue check --strict-frontmatter` exits 0 on owned paths; every `verified_against` path exists in Git. |
| **3B:** Onboard Living curriculum, atlas, practice & planning docs | `curriculum-upgrade` | 1B, 2B | Add verified frontmatter to Living docs in `l2-uk-en/`, `atlas/`, `practice/`, `pedagogy/`, `plans/`, `epics/`, `proposals/`; resolve #14139 `refresh` rows in those trees. | Living `.md` files in `docs/l2-uk-en/**`, `docs/atlas/**`, `docs/practice/**`, `docs/pedagogy/**`, `docs/plans/**`, `docs/epics/**`, `docs/proposals/**` | `catalogue check --strict-frontmatter` exits 0 across 100% of Living `docs/`; 0 broken `verified_against` paths. |
| **4A:** Enable strict CI gates, weekly freshness digest & agent wiring | `infra-harness` | 3A, 3B | Regenerate `docs/README.md` (<=150 lines) + `docs/knowledge/FAMILIES.md`; turn on blocking PR frontmatter/banner/link gates; add weekly freshness/code-drift workflow; wire discovery pointer in `agents_extensions/shared/rules/task-scoped-reading.md` (`npm run agents:deploy`). | `docs/README.md`, `docs/knowledge/FAMILIES.md`, `.github/workflows/`, `tests/test_docs_catalogue_coverage.py`, `agents_extensions/shared/rules/task-scoped-reading.md` (+ deployed copies) | PR CI Gate passes; `docs/README.md` <=150 lines & matches `catalogue readme --check`; default `docs.find` scans Living docs (<0.5 s) & passes lookup tests; `agent_deploy --check` exits 0; weekly audit succeeds on `workflow_dispatch`. |
