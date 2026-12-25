# Proposal: Docs as Code (Core Standard, Agent Practice, and Multi-Repository Rollout)

**Card:** [#14138](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14138) · **Date:** 2026-12-25 · **Status:** Proposal for council review (AC-04) and owner approval (AC-05)
**Owner of this initiative:** `agy/cto-docs1` (Gemini 4 Neon, High), taking over closed PR [#14141](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14141) and absorbing the open prompt/skill housekeeping of [`machinery#3221`](https://github.com/agentic-machinery/machinery/issues/3221)
**Scope:** Any repository adopting the shared tool — starting with `machinery`, `learn-ukrainian`, `kube-dojo`, and `machinery-infra` (private), plus future projects. Nothing is moved or deleted before council and owner approval.

---

## 0. One Page for the Owner

We have over 4,700 documentation files across our four repositories, and most are outdated, duplicated, or hidden among old notes. On 25 December a hand-edited guide listed a required reading step as no longer part of the work because someone edited it to match what had happened instead of what was decided. Docs as code is now the first step: the new interactive actions for the page workflow tool, the remaining A1 course rollout, and new incident guides build on it.

**What changes for you.** Every project uses one tool with one small settings file, so future projects join with one command. Designs, plans, decisions, and incident reports live in the repository with clear states (draft, accepted, built, replaced) and links to their ticket and code; tickets track progress, while the repository keeps the content. Whatever a program can know — workflow steps, command options, service addresses — is generated automatically, and stale pages fail checks. When behaviour changes, checks name the exact document to update in the same change. Your standing decisions sit in one dated register with a link; no page may contradict them, and removing one requires linking its replacement. For pages that steer live work — workflow steps, runbooks, rules — old text stops work immediately instead of waiting for a weekly report. Agents start with less text, receive five role onboarding guides and six standard runbooks automatically at task start, and every new guide is tested by an agent new to the work. Reviewers and the documentation owner judge quality, and any agent can report a faulty document with one command. Updating a part's document whenever you touch its code applies across every repository immediately as a working rule, with automated checks turning on as each repository adopts the tool.

**What gets deleted or cleaned up.** Beside the core rollout, outdated notes, duplicate HTML copies, finished plans, and copied prompts are deleted (Git keeps history) or archived, most-read pages first. Undocumented code is documented as touched and by risk order so the gap only shrinks.

**What you decide now.** Approve this final plan (Core A first, Cleanup B beside later work) so building Part A starts right after council approval, let the already-written first slices of the page workflow tool and A1 teacher-reading gate merge before Part A's example verifies against them, and name any old folder that must stay.

---

## 1. Context, Measured State, and Why Two-Tier Docs as Code

This proposal takes over the 2026-12-20 design from PR [#14141](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14141) and the census in [`docs/knowledge/inventory/docs-census-2026-12-20.csv`](../knowledge/inventory/docs-census-2026-12-20.csv) (`1,538` tracked `docs/` files on `c24e239378`: `543` current, `926` stale, `66` obsolete, `3` unknown). Research is not repeated; the Option A recommendation stands:

- **Option A (Recommended): Evolve `lu_machinery.docs` into a project-agnostic, two-tier docs-as-code system.** Zero new third-party dependencies, $0 recurring LLM cost, reversible per PR, and directly enforces accuracy against code, workflow files, and standing decisions.
- **Option B (Rejected): LangChain OpenWiki.** Generates a parallel LLM-written wiki in `openwiki/`; piloted under [#5541](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/5541) (PR #8171), closed `NOT_PLANNED` in [#5535](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/5535), and deleted in PR #13141. It does not classify, deduplicate, expire, or gate existing `docs/`.
- **Option C (Rejected): Static doc-site generator (MkDocs / Starlight).** Adds browser navigation without solving drift, duplicates, agent startup bloat, or code-doc parity.

### Measured State Across All Four Repositories (2026-12-25)

| Repository | Visibility | Tracked `docs/` Files | Markdown in `docs/` | Existing Catalogue? | Dominant Content |
| --- | --- | ---: | ---: | --- | --- |
| `agentic-machinery/machinery` | Public | 121 | 111 | No (owns the tool) | Runbooks (85), research (9), design (7), refactor (7), decisions (2) |
| `learn-ukrainian/learn-ukrainian.github.io` | Public | 1,550 *(1,553 incl. in-flight)* | 1,397 | Yes (`catalogue.yaml`, 25 residual) | Research dossiers (480+), curriculum specs, runbooks (52), decisions, plans |
| `kube-dojo/kube-dojo.github.io` | Public | 2,939 | 1,607 | No | Content-upgrade records (1,234), research (814), citation seeds (448), session state (254) |
| `agentic-machinery/machinery-infra` | Private | 121 | 102 | No | Private operational docs (totals only; folder breakdown stays private) |
| **Total** | — | **4,731** *(4,734)* | **3,217** | 1 of 4 | — |

**Delta since 2026-12-20 on `learn-ukrainian` (`b74e264dcf`):** `docs/` moved from `1,538` to `1,550` (`+73` added, `-61` removed as a retired curriculum track's epic and legacy research files were deleted). `catalogue.yaml` still holds `25` unclassified `residual` paths with no expiry, embeds `store_registry`, and sets `docs/proposals/*` default lifecycle to `archive`.

**Why steering docs must stop work, not wait for a weekly report:** On 2026-12-25 [`docs/bio-epic/how-history-and-biographies-were-made.md`](../bio-epic/how-history-and-biographies-were-made.md) listed a decided step (*"An outside reader after publication"*) under `## Steps That Are Not Part of the Work Today` because a hand edit reflected what happened on 24 December instead of what had been decided (repair open in PR [#14576](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14576); the faulty section is still on `main` at `b74e264dcf`). A weekly digest would catch that seven days too late.

---

## 2. Part A — The Core That Must Stand First (Exact Specification)

Docs as code is **Step 1 of the plan**: the new interactive actions build of the page workflow tool (`machinery#2805`), the remaining A1 course rollout, and new incident runbooks wait on Part A. The already-written first slices — `machinery` PR [#3537](https://github.com/agentic-machinery/machinery/pull/3537) (adding `page_life.py` and `page_life_router.py`) and `learn-ukrainian` PR [#14576](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14576) (adding `plans/workflow/a1.json` and the teacher-reading gate) — merge independently before `A-05` so that `A-05` can verify live `verified_against` paths and generate the A1 workflow table without circular dependencies. Part A is deliberately small (**five tickets, eight small PRs**) and specified completely below so implementation can begin the same day the council approves.

### A1. Project-Agnostic Configuration and Future Projects

**Nothing inside `lu_machinery.docs` names `learn-ukrainian`, `machinery`, `machinery-infra`, or `kube-dojo`.** Every repository — current or future — provides one small declarative settings file at `docs/knowledge/docs-as-code.yaml`:

```yaml
schema: docs-as-code.v1
project:
  key: machinery                     # opaque slug used by cross-repo tools
  visibility: public                 # public | private
paths:
  docs_root: docs
  catalogue: docs/knowledge/catalogue.yaml
  decisions: docs/decisions/registry.yaml
  onboarding: docs/onboarding
  runbooks: docs/runbooks
  undocumented_baseline: docs/knowledge/undocumented-units.json
  code_roots: [lu_machinery]         # directories scanned by boy-scout & coverage checks
  workflow_glob: "plans/workflow/*.json"  # optional; omitted if repo has no page workflows
owners:
  source: docs/knowledge/owners.yaml # or existing stream/area registry path
steering_paths:                      # stale or drifted docs here HARD-STOP work and CI
  - docs/onboarding/*.md
  - docs/runbooks/*.md
  - plans/workflow/*.json
  - agents_extensions/shared/rules/*.md
generators:
  - kind: docs-index
    output: docs/README.md
  - kind: api-routes
    source: lu_machinery/api/route_contracts.py
    target: docs/reference/api-routes.md
  - kind: cli-help
    source: lu_machinery/dispatcher/cli.py:build_parser
    target: docs/reference/page-workflow.md
dispatch_injection:                  # maps (role, task_kind, path_glob) -> onboarding + runbooks
  - role: writer
    path_globs: ["site/src/data/**", "plans/**"]
    onboarding: docs/onboarding/writer.md
    runbooks: [docs/runbooks/new-page.md, docs/runbooks/repair-page.md]
```

**One command to adopt in any new repository:**

```bash
.venv/bin/python -m lu_machinery.docs init --repo . --project <slug> --visibility <public|private>
```

`docs init` scaffolds `docs/knowledge/docs-as-code.yaml`, `docs/knowledge/catalogue.yaml`, `docs/knowledge/owners.yaml`, `docs/decisions/registry.yaml`, starter `docs/onboarding/` and `docs/runbooks/` templates, `docs/knowledge/undocumented-units.json`, and a single CI workflow step running `.venv/bin/python -m lu_machinery.docs.catalogue check --pr-diff origin/main`.

**Private and external-organization projects:**

- **Private repositories (`visibility: private`, e.g., `machinery-infra`):** run the exact same CLI and CI check strictly inside the private repo. Sensitive folders declare `content_searchable: false`. Public repos and public Monitor routes **never** read, index, cite, or mirror private repos (`docs.find --repo all-public` filters by `visibility: public` only; rules core P8).
- **Projects outside our GitHub organization:** install `lu-machinery` as a standard pinned Python package (or vendor the standalone `docs` CLI) and call `.venv/bin/python -m lu_machinery.docs.catalogue check` directly in their own CI workflow — zero organization-specific URLs, reusable-workflow tokens, or shared registries required. `docs-as-code.yaml` is completely self-contained.

**What differs across our four repos (expressed only in each repo's `docs-as-code.yaml`):** owner source (`issue_streams.yaml` in `learn-ukrainian` vs `owners.yaml` elsewhere), `code_roots`, `generators` (`plans/workflow/*.json` in content repos; `route_contracts.py` and CLI parsers in `machinery`; track/lab maps in `kube-dojo`), `visibility` (`private` in `machinery-infra`), and the ratio of Living docs to family-level Frozen records.

**Acceptance proof for A1 (new-project test):** an automated test creates a brand-new empty Git repository in a temp dir, runs `lu_machinery.docs init`, adds one Python module + its paired doc, commits, then modifies the module's behaviour in a branch without updating the doc — and asserts `lu_machinery.docs.catalogue check --pr-diff origin/main` exits non-zero and names the exact doc that must be updated.

### A2. Two Tiers, Places, States, and One Front-Matter Schema

Every tracked file under `docs/` is either **Living** (YAML front matter is the source of truth) or **Frozen / Data** (governed at the family level in `catalogue.yaml`, zero per-file front matter).

**Designs, plans, decisions, and post-mortems live in the repository as tracked Markdown documents, never only in issue comments or private notes.** GitHub tickets hold live progress (checklists, assignees, PR links, blockers); the repository holds the durable content, linked to both ticket and code:

| `doc_type` | Tier | Canonical Folder | Allowed `status` | Steering? | Freshness Rule |
| --- | --- | --- | --- | :---: | --- |
| `onboarding` | Living | `docs/onboarding/` | `draft`, `active`, `superseded`, `archived` | **Yes (hard stop)** | 60 days; blind trial before `active` |
| `runbook` | Living | `docs/runbooks/` | `draft`, `active`, `superseded`, `archived` | **Yes (hard stop)** | 60 days; blind trial before `active` |
| `contract` | Living | `docs/architecture/`, root contracts | `draft`, `active`, `superseded`, `archived` | Optional | 90 days |
| `standard` | Living | `docs/best-practices/`, `docs/templates/` | `draft`, `active`, `superseded`, `archived` | Optional | 90 days |
| `reference` | Living | `docs/reference/`, root references | `draft`, `active`, `superseded`, `archived` | Generated | Regenerated by CI; 60 days for prose |
| `design` | Living / tracked | `docs/design/`, `docs/proposals/` | `draft`, `accepted`, `built`, `replaced` | No | 60 days while `draft`/`accepted`; needs `ticket` + `verified_against` |
| `plan` | Living / tracked | `docs/plans/`, `docs/epics/` | `draft`, `accepted`, `built`, `replaced` | No | 30–60 days while `draft`/`accepted`; needs `ticket` |
| `decision` | Living / tracked | `docs/decisions/`, `docs/architecture/adr/` | `draft`, `accepted`, `built`, `replaced` | **Yes** (via registry) | Immutable once `accepted`; only changed via `replaced_by` |
| `postmortem` | Living / tracked | `docs/bug-autopsies/`, `docs/postmortems/` | `draft`, `accepted`, `built`, `replaced` | No | `built` once all follow-up fixes land; needs `ticket` + `verified_against` |
| `record` | Frozen / data | `docs/research/`, `docs/resources/`, `docs/archive/<YYYY>/` | Family-level in `catalogue.yaml` | No | None (zero per-file front matter) |

**Unified YAML front matter (Living Markdown only):**

```yaml
---
doc_type: runbook                  # onboarding | runbook | contract | standard | reference | design | plan | decision | postmortem
status: active                     # draft | active | superseded | archived  OR  draft | accepted | built | replaced
owner: infra-harness               # validated against owners.source in docs-as-code.yaml
steering: true                     # true => expired/drifted text stops CI and dispatch
last_verified: 2026-12-25          # YYYY-MM-DD
review_in_days: 60                 # 30 | 60 | 90
ticket: agentic-machinery/machinery#2805   # required for design, plan, decision, postmortem
verified_against:                  # tracked code/config/workflow paths that exist today
  - lu_machinery/api/page_life.py
planned_paths: []                  # optional for design/plan in draft|accepted before code exists
generated_from: []                 # machine sources in this repo driving generated blocks in this file
decision_id: ""                    # required when doc_type: decision
superseded_by: ""                  # required when status is superseded or replaced
blind_trial_verified: 2026-12-25   # required before onboarding or runbook moves from draft -> active
---
```

Authority precedence: **Code + tests > Config-as-policy / `plans/workflow/*.json` > Binding rules (`agents_extensions/shared/rules/`) > Standing decisions (`docs/decisions/registry.yaml`) > Steering docs (`onboarding`, `runbook`) > Other Living `docs/` > Frozen `record`/`archive`**.

### A3. Three Enforced Rules, Boy-Scout Ratchet, Steering Hard Stop, and Quality Governance

#### 1. Lint — What a Program Decides (`lu_machinery.docs.catalogue check`)

Every check runs deterministically in PR CI (<5 s, zero LLM cost):

- **Rule 1 — What a program can know is generated, never typed (`--generated`):** `lu_machinery.docs.generate` renders four block types inside `<!-- BEGIN GENERATED: ... -->` markers: `workflow-steps` (from `plans/workflow/*.json`), `api-routes` (from `route_contracts.py`), `cli-help` (from `build_parser()` introspection), and `docs-index` (`docs/README.md` <=150 lines + `FAMILIES.md`). CI re-renders in memory and fails on any SHA-256 mismatch, printing the diff and `lu_machinery.docs.generate --write`.
- **Rule 2 — Behaviour changes carry their document, plus Boy-Scout Rule and Ratchet (`--pr-diff origin/<base>`):**
  - *Existing documented code:* For every changed non-test file in `code_roots`, CI looks up Living docs whose `verified_against` matches it and **fails if none of those docs were updated or re-verified (`last_verified` bumped)**, naming the exact document(s). Deleting a `verified_against` path always fails CI.
  - *No filler:* A pure internal refactor with zero behavioural change adds one commit trailer `Doc-Impact: none (<one-line reason>)` — CI accepts it, and the PR reviewer checks whether the reason is honest and rejects false `none` claims.
  - *Boy-scout rule for undocumented or stale code (how the check knows "the part"):* Every file under `code_roots` maps deterministically to its **smallest unit**: (1) an exact `verified_against` file match if one exists, else (2) its immediate package/module directory (e.g., `scripts/review/`, `lu_machinery/api/`, `site/src/data/`), else (3) the standalone top-level script itself. Whoever changes behaviour in an undocumented or stale unit brings **only that unit's document** up to date in the same PR — keeping small repairs small.
  - *Ratchet:* `docs/knowledge/undocumented-units.json` records the count and list of undocumented units. CI fails if any PR adds a new undocumented unit or increases the count; the count may only stay flat or go down.
  - *Urgent repair escape hatch:* An emergency fix may declare `Doc-Defer: <owner> <YYYY-MM-DD>` (at most **7 calendar days** out, with a reason). CI allows the urgent PR to land and automatically records a tracked open point on the unit/ticket with that owner and due date. Once past due, CI refuses all non-urgent PRs touching that unit until the deferred doc lands.
- **Rule 3 — Standing decisions sit in one place, cannot be contradicted, and removal needs a linked replacement (`--decisions`):**
  - Canonical store per repo: `docs/decisions/registry.yaml` (`id`, `date`, `authority`, `status: active|replaced`, `link`, `statement`, `applies_to`, `invariants`, `replaced_by`).
  - CI fails if an `active` decision is deleted, weakened, or marked `replaced` without `replaced_by` naming a newer decision with a valid `date` and `link`; fails if a required step is removed from `plans/workflow/*.json` without a linked decision; and evaluates `invariants` (`require_workflow_steps`, `forbid_negative_sections`) so no Living doc can place a decided step under *"Not part of the work"* / *"Optional"* / *"Skipped"*.
- **Steering-doc hard stop (not a weekly report):** For every doc matching `steering_paths` or `steering: true` (workflow steps, runbooks, onboarding, binding rules), expired `last_verified + review_in_days < today` or unresolved `verified_against` drift **fails PR CI on any touched path and blocks `dispatch` from launching tasks that bind that runbook** until re-verified. Non-steering Living docs stay on a non-blocking weekly digest grouped by `owner`.
- **Structural lint:** dead internal links and `verified_against` paths, missing `owner`/`status`, informal superseded banners outside `docs/archive/` and ADRs, `residual` entries >30 days, and fenced shell examples tagged `verify` must execute and exit 0 against fixtures/dry-run.

#### 2. Quality — What a Program Cannot Decide

Lint stops missing or stale docs, but **people and independent reviewers guard clarity and truth**. **An author never approves their own document.**

1. **PR reviewer quality gate (added to `review-loop/references/policy.md`):** Whenever a PR adds or changes a doc (or claims `Doc-Impact: none`), the independent cross-family reviewer checks four explicit questions and refuses (`CHANGES_REQUESTED`) on failure:
   - *Accurate:* does every claim match the actual code, routes, flags, and workflow JSON?
   - *Clear:* can an unfamiliar agent or reader execute it without guessing or asking?
   - *Concise:* is it free of filler, duplicated rules, or prose that should be generated?
   - *Honest `Doc-Impact: none`:* if the author skipped a doc update, was the change truly zero-behaviour-impact?
2. **Documentation owner (`cto-docs`) ongoing audit:** reads a random sample of changed docs **every week** and the top-20 most-referenced docs **every month**, fixes systemic causes (templates, generators, lint rules), and publishes measured numbers (review defect rate, blind-trial pass rate, stale steering count, undocumented-unit ratchet trend).
3. **Real blind-agent trial (the ultimate test):** an agent that has not worked on the area executes one real small task using **only the document**. Every question it has to ask and every wrong turn it takes is logged as a fault of the document. **Required gate:** every `onboarding` page and every `runbook` must pass a blind trial before changing from `draft` to `active` (`blind_trial_verified: YYYY-MM-DD`), and must re-run after any major behavioural change.
4. **One-command fault reporting where agents meet bad docs:** any agent that hits a wrong, missing, or unclear doc runs:
   ```bash
   .venv/bin/python -m lu_machinery.docs.report <doc-path> --issue "<what failed or was missing>" [--task "$LEARN_UKRAINIAN_DISPATCH_TASK_ID"]
   ```
   (or `POST /api/knowledge/report`). This records an open point bound to `<doc-path>` (surfaced in `docs.find`, Monitor, and the documentation owner's weekly queue) until a PR fixes the doc and closes the point.

### A4. One Search Command and One Monitor Call (`lu_machinery.docs.find` + `/api/knowledge/find`)

**What exists today:** `.venv/bin/python -m lu_machinery.docs.find "<query>"` and the ungated `GET /api/knowledge/find?q=&limit=&family=` search `catalogue.yaml`, filenames, text, and code symbols with strict budgets and `coverage.incomplete` reporting.

**What is missing today (four gaps):**
1. *No typed target lookup* (`--file`, `--symbol`, `--page`, `--ticket`) to traverse `verified_against`, `ticket`, `decision_id`, and `plans/workflow/*.json`.
2. *Flat excerpt list*, not a role-grouped bundle answering what it is, how to use it, why it is built that way, its plan, its decisions, and its incidents.
3. *Noisy, slow default scope:* scans ~2,950 files including archives (~3.85 s) and misses informal superseded banners.
4. *Single-repo only:* cannot pass `--repo <key>` or `all-public` across public fleet repositories.

**Extended interface (backwards-compatible — no second competing tool or endpoint):**

```bash
.venv/bin/python -m lu_machinery.docs.find [--file PATH | --symbol NAME | --page KIND/SLUG | --ticket REF | QUERY] \
  [--repo KEY|all-public] [--type TYPE] [--include-records] [--include-archive] [--group-by role] [--json]
```

```text
GET /api/knowledge/find?q=...&file=...&symbol=...&page=...&ticket=...&repo=all-public&group_by=role
```

- `--file PATH` resolves `verified_against`, backlinks, and `decisions/registry.yaml` `applies_to`.
- `--symbol NAME` locates the defining file via existing `_symbol_scan`, then resolves `--file`.
- `--page KIND/SLUG` reads `plans/workflow/<kind>.json` and pulls every doc and decision governing that workflow.
- `--ticket REF` matches `ticket:` front matter, `decisions/registry.yaml` `link`, and repo backlinks.
- Free-text `q` scans **Living docs first** (~150–250 files, <0.3 s), auto-expanding to Frozen records only when Living hits < 3 or explicitly requested.
- `group_by=role` returns six structured buckets — `what_it_is` (`contract`, `reference`), `how_to_use` (`onboarding`, `runbook`, `standard`), `why_it_is_so` (`design`), `plan` (`plan`), `decisions` (`decision` + active `registry.yaml` rows), `postmortems` (`postmortem`) — with `[owner | status | last_verified | open_faults | STALE?]` on every hit and `coverage` preserved.

### A5. Agent Onboarding, Six Core Runbooks, Auto-Injection, and Prompt Slimming (Absorbing `machinery#3221`)

A passive document in `docs/runbooks/` is not followed if agents never receive it at startup or get drowned in 400 KB of overlapping rules and skills. Part A solves both together — ending with **less text at startup than today**.

#### 1. Five Role Onboarding Pages (`docs/onboarding/<role>.md`, <=1 page each)

One short, self-contained page per role: **`coordinator`**, **`writer`**, **`reviewer`**, **`builder`**, **`documentation-owner`**. Each answers exactly four things: (1) what this project is, (2) where things live, (3) what is never done, (4) which runbook/doc to read for each task. A brand-new agent must be able to execute a small real task using only its role onboarding page.

#### 2. Six Core Runbooks (`docs/runbooks/`, fixed 5-part form)

Every operational runbook uses the same five sections — **When to use**, **Steps**, **Proof of each step**, **When a step fails**, **Who decides**:

1. `new-page.md` (building a new learner page end to end; references generated `plans/workflow/*.json` steps)
2. `repair-page.md` (repairing a published or hidden page)
3. `release.md` (cutting, deploying, and adopting a `lu-machinery` release across servers and repos)
4. `incident.md` (service, pipeline, or Monitor incident triage and recovery)
5. `broken-signin.md` (broken provider sign-in / account authentication / pool lockout)
6. `full-server.md` (disk pressure, runaway processes, or host resource exhaustion)

#### 3. How Agents Are Made to Follow Them

1. **Automatic injection at dispatch start:** `lu_machinery/dispatcher/` reads `dispatch_injection` from `docs-as-code.yaml`, matches `(role, task_kind, owned_paths)`, and automatically injects the exact role onboarding page and relevant runbook(s) (with path and short SHA) into the task's startup context — never relying on the coordinator's memory.
2. **Checks that refuse:** every checkable step in a runbook names the automated gate that enforces it (`catalogue check`, `teacher_read check`, `verify_run`, `record_cf_verdict`, `merge_closeout`).
3. **Runbook provenance in reports:** every worker completion report declares `Runbook: <path>@<short-sha>` (or `none` for ad-hoc read-only queries), verified at settlement.
4. **Per-model blind compliance trial:** before rollout is marked done, a new agent from **each active model family (Claude, GPT, Gemini)** completes one real small task using only the onboarding page and auto-injected runbook; every question asked or missed step is fixed in the doc before sign-off.

#### 4. Audit of Startup Texts Today and What Happens to Each (Ending With Fewer Texts, Absorbing `machinery#3221`)

Measured on `lu-machinery 0.1.151` and `learn-ukrainian` `b74e264dcf` (2026-12-25):

| What an Agent Gets Today | Measured Size Today | Disposition Under Core (A) |
| --- | ---: | --- |
| `machinery` `rules/core.md` (injected at launch) | 35,352 B | **Shorten (~20–25% smaller):** keep only hard invariants & safety boundaries; replace duplicated workflow/runbook prose with pointers to `docs/onboarding/` and `docs/runbooks/`. |
| Repo root `AGENTS.md` / `CLAUDE.md` / `GEMINI.md` | 5,737 / 3,592 / 1,534 B | **Generated thin router (<=2 KB each):** generated from `docs-as-code.yaml`, pointing to `core.md`, `docs/onboarding/<role>.md`, and `docs.find`. Zero hand-copied rule paragraphs. |
| `rules/start.md`, `start-map.md`, `task-scoped-reading.md` | 2,013 / 7,547 / 4,706 B | **Replace / fold into `docs-as-code.yaml` + `docs/onboarding/`:** dispatcher injects the exact onboarding + runbook from `docs-as-code.yaml`; `task-scoped-reading.md` shrinks to a generated offline table. |
| Role rules `rules/coordinator.md`, `rules/reviewer.md` | 4,741 / 4,938 B | **Replace** with `docs/onboarding/coordinator.md` and `docs/onboarding/reviewer.md` (one source, blind-trial tested). |
| Large reference rules (`workflow.md` 54 KB, `model-assignment.md` 112 KB, `operator-expectations.md` 21 KB, `critical-rules.md` 15 KB) | 201,904 B (4 files of 24 rules = 394.6 KB) | **Stay on-demand only (never auto-loaded):** generate model/routing tables from `model_catalog.yaml`. |
| `machinery` `shared/skills/` (65 files; `review-loop`, `full-send`, `drive-epic`, etc.) | 395,163 B | **Keep procedural skills, delete runbook duplication, finish `machinery#3221`:** `#3269` and `#3270` are merged (27.8% reduction achieved; the 6 Opus 5.5 skill mentions and broken `review-stopping-rule` anchor from the 2026-12-23 note are already cleared in `0.1.151`); finish the remaining `#3221` items here — add the governor ledger reference (carried P2 of `#3275`), trim `verify-ukrainian/SKILL.md` (~2 KB paired with product SHA pin), confirm removed `caveman` wenyan modes (`#3247`), and cross the **>=30% total byte reduction** target. |
| Product `agents_extensions/shared/` (6 rules + 66 skills) | 56,727 B + 653,935 B | **Deduplicate against `docs/runbooks/`:** keep Ukrainian-specific skills; retire any skill step already enforced by `plans/workflow/*.json`. |
| Brief boilerplate sections (`SIMPLEST-FIRST`, `CLASS-FIRST`, etc.) | ~1–2 KB repeated per brief | **Pointer + auto-injected onboarding:** keep only task-specific brief fields (outcome, owned paths, acceptance criteria, `--page`); standard invariants live once in `core.md` + onboarding. |
| Scattered `docs/runbooks/` (52 in `learn-ukrainian`, 85 in `machinery`, plus private runbooks; incl. `agent-seat-onboarding.md` referencing retired KimiCC) | 137 public files (+ private) | **Consolidate:** replace `agent-seat-onboarding.md` with the 5 role onboarding pages; standardize the 6 core runbooks into the fixed 5-part form; retire/archive superseded runbooks in Part B. |

**Rollout to both servers:** All updated rules, skills, onboarding pages, and dispatcher injection ship together in a `lu-machinery` release so every Claude, Codex/GPT, and AGY/Gemini seat on both servers gets the identical reduced startup set.

---

## 3. First Real Example (Draft): The Page Workflow Tool (`machinery#2805`, `#3535`)

> **Draft example inside this proposal.** Grounded in `agentic-machinery/machinery` [#2805](https://github.com/agentic-machinery/machinery/issues/2805) (including the 2026-12-25 accepted design comment with interactive actions), [#3535](https://github.com/agentic-machinery/machinery/issues/3535), open first-slice PR [#3537](https://github.com/agentic-machinery/machinery/pull/3537), and open `learn-ukrainian` PR [#14576](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14576). **The `#2805` design with actions is the first accepted plan to become a repository `design` document.** The new interactive-actions build waits for Part A; once Part A and the first-slice PRs (`#3537`, `#14576`) merge, these four <=1-page documents ship in `A-05` with live generated blocks and blind-agent trials.

---

### Example Page 1 of 4 — Design (First Plan Document in Repo): Page Workflow Tool and Actions

*Planned path:* `machinery:docs/design/page-workflow.md`

```yaml
---
doc_type: design
status: accepted
owner: infra-harness
last_verified: 2026-12-25
review_in_days: 60
ticket: agentic-machinery/machinery#2805
verified_against:
  - lu_machinery/api/page_life.py
  - lu_machinery/api/page_life_router.py
  - lu_machinery/api/snapshot_store.py
  - lu_machinery/dispatcher/cli.py
---
```

**Why this exists.** A required workflow step (a teacher reading every Ukrainian learner page before publication) was skipped for days across published pages, and no single view could show which step was missing where. Answering the question took ad-hoc scripts over prompts, PRs, and files.

**Core architecture (accepted 2026-12-25):**

1. **Content-driven workflows (`plans/workflow/<kind>.json`).** Every content repo declares its page kinds and ordered steps in JSON; publication checks (`teacher_read.py`), the Monitor collector (`page_life.py`), and generated docs all read that one file. Adding a new track needs zero `machinery` code changes.
2. **Stored snapshot out of band.** The collector writes `state:pages:v1` into the read-only SQLite WAL snapshot store every 180 s (stale > 420 s); HTTP reads do zero Git or GitHub calls.
3. **Proof-only status, zero guessing.** Auditing 66 real pages closed seven traps (PR #3537): owner steps require an explicit owner verdict (never an agent verdict); checks missing required sections or below `min_version` report `does not count`; verdicts count only when the reviewed PR contained the page file; steps proved before missing prerequisites report `too_early`; read-only tasks are never listed as writers (`who_unknown: true`); non-JSON pages (`lesson.ts`) resolve metadata explicitly; checks older than the latest page edit report `outdated`.
4. **Explicit `--page <kind>/<slug>` label.** Tasks, traces, reviews, and messages carry their page label so one shared ticket never mixes pull requests from different pages (with `found_by_path` fallback for older tasks) and one permanent history record exists per page.
5. **Private prompt protection.** Local-only Monitor guard (`Cache-Control: no-store`); private tutor prompts appear only by name and SHA-256 fingerprint; all hydrated prompt text passes `opsec_scan`.

**Accepted interactive actions (2026-12-25 addition to `#2805`):**

| Action | Effect |
| --- | --- |
| **Repair this page** | Runs all open steps in order; each step starts only after the previous step has proof; stops where the owner is needed. |
| **Do this step / do it again** | Launches with the right model, prompt, page, and plan; shows beforehand who runs it and which later steps lose their validity. |
| **Report a fault** | Free text; stays open on the page until repaired and re-read; searches for the same fault across other pages. |
| **Yes / not yet** | Records the owner's reading; counts only for the exact text fingerprint that was read. |
| **Accept without a step** | Owner-only override with a mandatory reason, permanently visible on the page history. |
| **Take offline / put back** | Unpublishes or restores the page; nothing is deleted. |
| **Stop** | Ends a running step cleanly and preserves everything already produced. |
| **One step for many pages** | Runs in order with a concurrency limit, shows estimated cost first, and stops after three failures in a row. |

**Execution and security rules for actions:** the next step starts automatically once proof lands; a failed step retries once, then stops and reports; every click writes a recorded order; duplicate clicks are idempotent (never start two agents); pace and server limits apply; coordinator seats call the exact same API as the UI. Because accepting state-changing clicks is new for Monitor, the actions endpoint requires a dedicated **critical-tier security review** before activation.

---

### Example Page 2 of 4 — How to Use the Page Workflow Tool (Fixed 5-Part Runbook)

*Planned path:* `machinery:docs/runbooks/page-workflow-usage.md`

```yaml
---
doc_type: runbook
status: draft
owner: infra-harness
steering: true
last_verified: 2026-12-25
review_in_days: 60
ticket: agentic-machinery/machinery#2805
verified_against:
  - lu_machinery/api/page_life_router.py
  - lu_machinery/dispatcher/cli.py
---
```

**When to use.** Use this runbook to see which learner pages are missing required steps, inspect one page's full history, tag a new task with its page, or register a new page kind. (`MONITOR_URL` is the local loopback Monitor address.)

**Steps.**

1. **Check all pages of a track (missing/invalid steps sort first):**
   ```bash
   curl -s "$MONITOR_URL/api/state/pages/v1?kind=a1&missing=any" | jq '.kinds, [.pages[] | {slug, missing_steps, invalid_steps, waiting_for}]'
   ```
   Pass `&missing=<step_id>` (e.g. `teacher_read`) to filter to one specific missing step.
2. **Inspect one page in full:**
   ```bash
   curl -s "$MONITOR_URL/api/state/page/v1/a1/lesson-01" | jq '.page | {title, published, waiting_for, steps: [.steps[] | {id, status, reason, explanation, who, when}]}'
   ```
3. **Tag every dispatched task with its page:** pass `--page <kind>/<slug>` to `dispatch`, or put one `Page: <kind>/<slug>` header line in the brief:
   ```bash
   .venv/bin/python -m lu_machinery.dispatch dispatch --page a1/lesson-01 ...
   ```
4. **Register a new kind of page:** add a valid `page-workflow.v1` file at `plans/workflow/<kind>.json` in the content repository. No `machinery` code edit is needed; the track appears on the next 180 s refresh.

**Proof of each step.** Step 1–2: JSON response has `availability: "ok"`, `stale: false`, and `schema_version` matching `page-life-list.v1` / `page-life-detail.v1`. Step 3: task record and `task.settled` event carry `"page": "<kind>/<slug>"`. Step 4: new `kind` appears in `.kinds[]` with zero `workflow_errors`.

**When a step fails.** If Monitor returns 503, `stale: true`, `workflow_errors`, or an unexpected `does not count` status, switch immediately to `docs/runbooks/page-workflow-incidents.md`. If `dispatch` rejects `--page`, check `<kind>/<slug>` matches `^[a-z0-9][a-z0-9_-]*$`.

**Who decides.** Track drivers and coordinators run queries and dispatch tagged tasks. Only the owner may approve removing a workflow step or using **Accept without a step**.

---

### Example Page 3 of 4 — Page Workflow Tool Reference

*Planned path:* `machinery:docs/reference/page-workflow.md`

```yaml
---
doc_type: reference
status: draft
owner: infra-harness
last_verified: 2026-12-25
review_in_days: 60
ticket: agentic-machinery/machinery#2805
verified_against:
  - lu_machinery/api/page_life.py
  - lu_machinery/api/page_life_router.py
  - lu_machinery/api/route_contracts.py
  - lu_machinery/config/monitor_schedule.yaml
  - lu_machinery/dispatcher/cli.py
generated_from:
  - lu_machinery/api/route_contracts.py
  - lu_machinery/dispatcher/cli.py
---
```

**Monitor HTTP routes** *(generated from `lu_machinery/api/route_contracts.py`)*:

<!-- BEGIN GENERATED: api-routes filter="/api/state/page" src="lu_machinery/api/route_contracts.py" -->

| Route | Params | Schema | Source & Freshness | Access |
| --- | --- | --- | --- | --- |
| `GET /api/state/pages/v1` | `?kind=<slug>&missing=<step\|any>` | `page-life-list.v1` | Snapshot `state:pages:v1` (180 s interval, 420 s stale, 30 s timeout). No prompt bodies. | Local-only (403 remote, `no-store`) |
| `GET /api/state/page/v1/{kind}/{slug}` | `kind`, `slug` | `page-life-detail.v1` | Same snapshot. Non-private prompt text; private prompts by name + SHA-256 only. | Local-only (403 remote, `no-store`) |

<!-- END GENERATED: api-routes -->

**Dispatcher CLI flag** *(generated from `lu_machinery/dispatcher/cli.py`)*:

<!-- BEGIN GENERATED: cli-help cmd="dispatch" flag="--page" src="lu_machinery/dispatcher/cli.py" -->

- `--page KIND/SLUG`: Optional content page label (e.g. `bio/oleksa-dovbush`, `hist/baturyn-1708`, `a1/lesson-01`). Fallback: single `Page: <kind>/<slug>` brief header. Emitted on `task.settled` and `review.round`.

<!-- END GENERATED: cli-help -->

**Step states, proof kinds, and invalidation reasons (`lu_machinery/api/page_life.py`):**

- **Five states:** `done`, `missing`, `does not count` (always paired with a plain-English `explanation`), `next`, `not yet`.
- **Seven proof kinds:** `file`, `json_field`, `source_check`, `language_check`, `teacher_read`, `a1_receipt`, `github_verdict`.
- **Invalidation reasons (`does not count`):** `too_early`, `outdated`, `checked_with_older_check`, `verdict_without_page_file`, `open_faults`, `open_must_items`, or non-owner verdict on `actor: "owner"`.
- **Content-repo workflow tables:** each content repository generates its own step table from its local `plans/workflow/<kind>.json` so CI checks never reach across repositories (for A1, see `learn-ukrainian:plans/a1-course/README.md`).

*Generated workflow-steps excerpt that lives in `learn-ukrainian:plans/a1-course/README.md` (same repo as `plans/workflow/a1.json`):*

<!-- BEGIN GENERATED: workflow-steps src="plans/workflow/a1.json" -->

| # | Step ID | Title | Required | Needs | Proof |
| ---: | --- | --- | :---: | --- | --- |
| 1 | `plan` | Plan of the lesson | Yes | — | `file` (`plan.md`) |
| 2 | `write` | Text and page by the writer | Yes | `plan` | `file` (`lesson.ts`) |
| 3 | `auto_checks` | Automatic checks (text, letters, handwriting, italics, meanings, Ukrainian, links) | Yes | `write` | `a1_receipt` (`receipt.json`) |
| 4 | `sound` | Sound sourcing and sound check | Yes | `auto_checks` | `a1_receipt` (section `sound`) |
| 5 | `teacher_read` | Teacher reading by Gemini Neon (private tutor prompt by SHA-256) | Yes | `sound` | `teacher_read` |
| 6 | `teacher_repairs` | Every point repaired or declined with proof | Yes | `teacher_read` | `teacher_read` (`require_settled`) |
| 7 | `teacher_reread` | Second teacher reading until nothing wrong is left | Yes | `teacher_repairs` | `teacher_read` (`require_exact_fingerprint`) |
| 8 | `review_of_record` | Independent review of record on the last head | Yes | `teacher_reread` | `github_verdict` (`ukrainian`) |
| 9 | `owner_read` | Owner reading (lessons 1–4, unit starts 27/56/84/108, open questions) | Yes | `review_of_record` | `github_verdict` (`actor: owner`) |
| 10 | `publish` | Publication (all prior records present, zero open points, CI green) | Yes | `owner_read` | `file` (`lesson.ts`) |
| 11 | `live_check` | Post-publish look at the public page | No | `publish` | `file` (`plans/teacher-reads/a1/{slug}.json`) |

<!-- END GENERATED: workflow-steps -->

---

### Example Page 4 of 4 — Page Workflow Tool Incident Runbook (Fixed 5-Part Runbook)

*Planned path:* `machinery:docs/runbooks/page-workflow-incidents.md`

```yaml
---
doc_type: runbook
status: draft
owner: infra-harness
steering: true
last_verified: 2026-12-25
review_in_days: 60
ticket: agentic-machinery/machinery#2805
verified_against:
  - lu_machinery/api/page_life.py
  - lu_machinery/api/page_life_router.py
  - lu_machinery/config/monitor_schedule.yaml
---
```

**When to use.** Use this runbook when `/api/state/pages/v1` or `/api/state/page/v1/{kind}/{slug}` returns an error, stale snapshot, `workflow_errors`, `git_available: false`, or an unexpected `missing`/`does not count` status. Never bypass a step by hand-editing snapshot rows.

**Steps (symptom -> diagnosis -> recovery).**

| Symptom | Diagnosis | Recovery |
| --- | --- | --- |
| **HTTP 503** `snapshot_not_ready` / `availability: "warming"` | `curl -i -s "$MONITOR_URL/api/state/pages/v1" \| head -n 20` (check `Retry-After`, `X-Snapshot-Source`). | Wait one 180 s collector cycle or trigger `?view=snapshot` from loopback. If still 503 after 5 min, check collector logs for `state:pages:v1` 30 s timeout. |
| **HTTP 200** `stale: true` (`X-Snapshot-State: stale`, `age_s > 420`) | Read `age_s`, `collected_at`, `reason`, and collector logs for `state:pages:v1`. | Clear the failing collector input (git lock, slow task dir over `_MAX_TASK_FILES=5000`); confirm next cycle returns `stale: false`. |
| **`availability: "unavailable"`** with `workflow_errors` | `curl -s "$MONITOR_URL/api/state/pages/v1" \| jq '{availability, reason, workflow_errors}'` | Fix the malformed `plans/workflow/*.json` via PR (depth <= 32, size <= 512 KiB, valid step IDs and paths); verify with `teacher_read.py` tests. |
| **`git_available: false`** | Verify the content repo checkout is readable (`git status`). | Restore git health; `outdated` checks resume on the next 180 s snapshot. |
| **HTTP 403** `Cache-Control: no-store` | Confirm caller hits loopback (`MONITOR_URL`), not an external interface. | Run only from local host tooling or local Monitor UI; never expose prompt routes publicly. |
| **Unexpected `does not count` or `missing`** | `curl -s "$MONITOR_URL/api/state/page/v1/<kind>/<slug>" \| jq '.page.steps[] \| select(.status != "done") \| {id, status, reason, explanation}'` | Fix the missing/outdated proof (re-run check, resolve open `MUST` items, or obtain owner verdict). Only if valid proof is misread, file a bug on `page_life.py` with a fixture. |

**Proof of each step.** `curl -s "$MONITOR_URL/api/state/pages/v1"` returns HTTP 200 with `availability: "ok"`, `stale: false`, `git_available: true`, and `workflow_errors: []`.

**When a step fails.** If recovery does not restore `stale: false` within 10 minutes or requires restarting host services, escalate to `infra-harness` / CTO with the raw JSON and collector log lines (redacted per P8).

**Who decides.** `infra-harness` owns collector and Monitor recovery; content-track drivers own workflow JSON and missing proof repairs; only the owner may waive a required step.

---

## 4. Part B — Work Running Beside Later Projects (Old Code, Duplicates, Clean-Up)

Everything in Part B runs **in parallel with normal product work** once Part A is live, never blocking `#2805` or A1.

### B1. Older Code Without Documentation

Measured on `learn-ukrainian` `origin/main` (2026-12-25): **`1,687` code files across `124` areas in `scripts/` + `site/src/`, of which `1,065` files (63.1%) have zero exact-path mention in `docs/`**. In `machinery`, `lu_machinery` has **`728` `.py` files across `47` subpackages** with no `verified_against` map.

- **Programmatic discovery (`lu_machinery.docs.coverage`):** enumerates every smallest unit under `code_roots` plus CLI entrypoints, Monitor routes, and CI-invoked scripts; flags units with zero covering Living doc; ranks them by `priority = 3 * fixes_90d + 2 * inbound_callers + commits_90d + bus_factor_bonus` (single-author or untouched >180 d).
- **Highest-priority undocumented areas in `learn-ukrainian` (90-day Git history, 2026-09-25 to 2026-12-25):**
  1. *Most broken + critical:* `scripts/review` (273 commits, 171 fixes, 5/23 files referenced), `scripts/build` (195 / 105, 34/82), `scripts/audit` (185 / 102, 100/213), `site/src/data` (172 / 83, 0/7).
  2. *High churn, low coverage:* `scripts/curriculum` (118 / 51, 12/68), `scripts/publish` & `scripts/storage` (107 / 54, 0/2), `site/src/lib` & `site/src/components` (125 / 80, 30/192), `site/src/trail-post` & `site/src/pages` (104 / 32, 9/113).
  3. *Nobody knows them (high bus-factor):* `scripts/{generate_mdx,eval,tools,pipeline,practice_deck}` (129 / 67, 24/99).
- **How a retroactive doc is checked against code:** (1) `catalogue check --verify-refs` checks every backticked path, symbol, `--flag`, and `/api/...` route against `git ls-files`, AST exports, `build_parser()`, and `route_contracts.py`; (2) factual tables are generated (§A3 Rule 1); (3) `verify`-tagged command examples run in CI; (4) an independent cross-family reviewer compares doc vs code line by line before `last_verified` is accepted.
- **Continuous burn-down:** the boy-scout rule + ratchet (§A3) ensures every normal PR shrinks the undocumented-unit count automatically while dedicated Part B tickets clear the highest-risk areas.

### B2. Duplicate and Near-Duplicate Documents

**Method (`lu_machinery.docs.dups`, deterministic, <5 s, $0 LLM cost):** (1) format twins (`.md` + `.html` sharing a stem); (2) exact & frontmatter/whitespace-normalized SHA-256; (3) 5-word shingle Blake2b MinHash (`J >= 0.35` or Containment `C >= 0.65`); (4) identical normalized H1 titles, duplicate non-generic basenames, and colliding `(doc_type, verified_against)` Living docs.

**First measured list from `learn-ukrainian` (census + live scan, 2026-12-25):**

| Category | Count | Concrete Examples | Disposition |
| --- | ---: | --- | --- |
| Exact byte-SHA-256 duplicates | 0 | Census verified | Keep CI guard at 0 |
| `.md` + `.html` format twins | **15 pairs** | 4 in `architecture/`, 6 in `best-practices/`, 3 in `decisions/`, 2 in `proposals/` | Delete the 15 `.html` copies after removing any remaining internal link (e.g., `docs/architecture/codebase-diagram.md` line 7 -> `codebase-diagram.html`) and confirming zero live references |
| Copied orchestrator prompts (`J=0.62–0.69`, `C=0.78–0.84`) | **69 pairs (17 files)** | 15 `suite-orchestrator.md`, 4 `quality-audit-orchestrator.md`, 3 `remediation-build-orchestrator.md` | Retire dead tracks; collapse active tracks to one shared base + short delta |
| Non-orchestrator near-dups (`J>=0.30` / `C>=0.60`) | **7 pairs** | `docs/style-cards/{a1,a2,b1plus}.md` (`J=0.55–0.78`), A1/A2 checkpoint templates, B2 templates, LIT status | Shared base + delta for style cards; delete frozen `docs/status/` |
| Identical normalized H1 titles | **2 pairs** | `B2-GEMINI-EXPANSION-PROPOSAL.md` ↔ `_archive/B2-CURRICULUM-PLAN.md`; `ua-open-weight-eval` READMEs | Retire superseded copy; link export README |
| Duplicate non-generic basenames | **10 groups** | `ARCHITECTURE.md` (2), `b2-history-module-template.md` (2), 5 dead `agent-channels/*/context.md` | Delete dead channels & obsolete `ARCHITECTURE.md`; merge template |
| Version/archive twins & status snapshots | **15 + 23 files** | `*-ORIGINAL.md` vs `*-DECISION.md`, 13 `l2-uk-en/_archive/*`, 23 `docs/status/*-STATUS.md` | Delete dead snapshots and `-ORIGINAL`; archive retained history under `docs/archive/<YYYY>/` |
| Overlapping subject clusters | **11 pipeline, 5 Monitor, 33 A1** | `v6-pipeline-review` / `convergent-pipeline` / `v7-pipeline`; 5 Monitor docs; old A1 upgrade arcs | One canonical Living doc per `(subject, doc_type)`; link or delete others |

### B3. Clean-Up Order — Most-Read First

Top stale/obsolete files in `learn-ukrainian` ranked by exact repo-relative `path_refs` (from the 2026-12-20 census, excluding generic `README.md` basename noise): `docs/MONITOR-API.md` (187 refs -> regenerate), `docs/epics/fresh-build-a2-arc.md` (45), `docs/epics/fresh-build-a1-arc.md` (43, obsolete), `docs/epics/fresh-build-plan-schema.md` (40), `docs/best-practices/agent-activity-matrix.md` (34), `docs/SCRIPTS.md` (29 -> regenerate), `docs/lesson-contract.md` (28), `docs/best-practices/bio-naming-canonical.md` (27), `docs/north-star.md` (26), `docs/best-practices/agent-cooperation.md` (26), `docs/runbooks/ci-gate.md` (25), `docs/agent-runtime-guide.md` (24).

---

## 5. Ordered Work Plan — Part A (Exact Core) Then Part B (Beside-Work)

**Rollout order across repositories:** `machinery` -> `learn-ukrainian` -> `kube-dojo` -> `machinery-infra` (private) & future projects. **The boy-scout rule applies in every repository immediately upon approval as a working rule checked by PR reviewers**; automated CI enforcement and the `undocumented-units.json` ratchet turn on in each repository as it adopts `docs-as-code.yaml`.

### Part A — Core (Must Stand Before the `#2805` Actions Build, Remaining A1 Rollout, and New Incident Runbooks Proceed)

Exact acyclic sequence ready to start the day the council approves (**five tickets, eight small PRs**). First-slice PRs `machinery#3537` and `learn-ukrainian#14576` merge before `A-05` so `A-05` validates live code/workflow paths:

| Ticket | Repo | Outcome | Owned Paths | Size |
| --- | --- | --- | --- | :---: |
| **A-01** Check, fields, places, `init`, decisions, ratchet, fault reporter & `machinery` config bootstrap | `machinery` | Project-agnostic `docs-as-code.yaml` loader and `lu_machinery.docs init` (with empty-repo proof test refusing undocumented code changes); unified Living front matter + `draft`/`accepted`/`built`/`replaced` states (with optional `planned_paths` on `draft`/`accepted` designs); `--pr-diff` boy-scout smallest-unit check + `Doc-Impact: none` + 7-day `Doc-Defer` + undocumented-unit ratchet; `decisions/registry.yaml` single-home/no-contradiction check; steering-doc hard stop; `lu_machinery.docs.report` + `POST /api/knowledge/report`; split `stores.yaml`, 30-day residual TTL, broadened banner guard; bootstrap `machinery`'s own `docs/knowledge/{docs-as-code.yaml,catalogue.yaml,owners.yaml}` and `docs/decisions/registry.yaml`. | `lu_machinery/docs/{config,init,catalogue,pr_diff,decisions,report,store_census}.py`, `lu_machinery/api/knowledge_router.py`, `docs/knowledge/*`, `docs/decisions/registry.yaml`, `tests/docs/test_core_*.py` | M (2 small PRs) |
| **A-02** Generators & byte-parity check | `machinery` | Add `lu_machinery.docs.generate` (`workflow-steps`, `api-routes`, `cli-help`, `docs-index`, thin root routers) and `--generated` blocking check in `catalogue check` (same-repo sources only; never cross-repo CI fetches). | `lu_machinery/docs/generate.py`, `lu_machinery/docs/catalogue.py`, `tests/docs/test_generate.py` | S–M (1 PR) |
| **A-03** Search command & Monitor call | `machinery` | Extend `lu_machinery.docs.find` and `GET /api/knowledge/find` with `--file`, `--symbol`, `--page`, `--ticket`, `--repo` (`all-public` excluding private repos), Living-first (<0.3 s), `group_by=role` (6 buckets), and open doc-fault counts. | `lu_machinery/docs/find.py`, `lu_machinery/api/{knowledge_router,route_contracts}.py`, `tests/docs/test_find*.py` | M (1 PR) |
| **A-04** Five role onboarding pages, six core runbooks, auto-injection & prompt slimming (`#3221`) | `machinery` | Author `docs/onboarding/{coordinator,writer,reviewer,builder,documentation-owner}.md` and 6 fixed-form runbooks (`new-page`, `repair-page`, `release`, `incident`, `broken-signin`, `full-server`); add `dispatch_injection` + `Runbook:` report provenance in `lu_machinery/dispatcher/`; add 4-question doc quality gate to `review-loop/references/policy.md`; trim `core.md`, generate thin root `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` routers using `A-01` + `A-02`, and close remaining open points of `machinery#3221` (governor ledger P2 `#3275`, `verify-ukrainian` paired trim, `caveman` confirmation `#3247`, >=30% total reduction); run blind-agent trials on Claude, GPT, and Gemini before marking `active` and release to both servers. | `docs/onboarding/*.md`, `docs/runbooks/*.md`, `lu_machinery/dispatcher/*`, `agents_extensions/shared/{rules,skills}/**`, `tests/dispatcher/test_doc_injection.py` | M (2 small PRs + release to both servers) |
| **A-05** Wire CI gates and move current plans & first example in *(after `#3537` and `#14576` merge)* | `machinery` then `learn-ukrainian` | Wire `catalogue check` into `machinery`'s PR CI gate and publish the 4 `#2805` pages from §3 (`docs/design/page-workflow.md` with accepted actions + `planned_paths` for unbuilt actions, `reference/page-workflow.md` with same-repo generated route/CLI blocks, and the two runbooks). Then adopt in `learn-ukrainian` (`docs-as-code.yaml`, `stores.yaml`, clear 25 residuals, seed `decisions/registry.yaml` with `DEC-2026-12-25-teacher-read-required`, generate A1 steps in `plans/a1-course/README.md` from `plans/workflow/a1.json`, wire CI gate). **Unblocks `#2805` interactive-actions build and remaining A1 rollout.** | `machinery:docs/{design/page-workflow.md,reference/page-workflow.md,runbooks/page-workflow*.md}`, `.github/workflows/ci-gate.yml`; `learn-ukrainian:docs/knowledge/*`, `docs/decisions/registry.yaml`, `plans/a1-course/README.md` | M (2 PRs: 1 per repo) |

### Part B — Ordered List Running Beside Later Work

Nothing in Part B deletes or moves files until owner approval (AC-05) is recorded:

| Order | Ticket | Repo | Outcome | Owned Paths | Size |
| :---: | --- | --- | --- | --- | :---: |
| 1 | **B-01** Add `dups` & `coverage` CLI commands | `machinery` | Ship deterministic `lu_machinery.docs.dups` (4-stage duplicate/near-duplicate check) and `lu_machinery.docs.coverage` (risk-ranked missing-doc scanner + `--verify-refs` AST/flag/route checker). | `lu_machinery/docs/{dups,coverage}.py`, `tests/docs/test_dups_coverage.py` | M (1 PR) |
| 2 | **B-02** Onboard remaining `machinery` docs | `machinery` | Add verified front matter to the remaining ~105 Living `.md` files in `machinery`, remove/archive superseded runbooks, and generate `docs/README.md`. | `docs/**` in `machinery` | M (2 PRs) |
| 3 | **B-03** Refresh/regenerate top-20 most-read `learn-ukrainian` docs | `learn-ukrainian` | Regenerate `docs/MONITOR-API.md` (187 refs) and `docs/SCRIPTS.md` (29); retire `fresh-build-a1-arc.md` (43, obsolete); refresh and add front matter to the next 17 top-referenced Living docs (§B3). | Top-referenced root, `docs/epics/`, `docs/best-practices/`, `docs/runbooks/` | M (2 PRs) |
| 4 | **B-04** Delete duplicates, `.html` twins & `#14139` `delete` rows | `learn-ukrainian` | Delete the 15 `.html` twins (after updating any remaining links such as `codebase-diagram.md` line 7), 23 `docs/status/*`, 5 `docs/agent-channels/*`, dead queues (`phase-4-wiki-queue.md`), `-ORIGINAL` twins, and confirmed `#14139` `delete` rows after zero-ref proof. | Deleted paths + `docs/knowledge/catalogue.yaml` | M (1–2 PRs) |
| 5 | **B-05** Collapse near-dups, archive history & generate `docs/README.md` | `learn-ukrainian` | Collapse the 69 orchestrator near-dups and `docs/style-cards/*`; move `#14139` `archive` rows to `docs/archive/<YYYY>/`; consolidate 60 -> <=15 folders and 27 -> <=8 root files; onboard remaining Living docs; generate `docs/README.md` (<=150 lines) + weekly freshness digest. | `docs/prompts/orchestrators/**`, `docs/style-cards/**`, `docs/archive/**`, remaining Living `docs/**`, `docs/README.md` | M (3 PRs) |
| 6 | **B-06** Roll out to `kube-dojo` | `kube-dojo` | Run `docs init`, classify 2,939 `docs/` files (family-level Frozen records for `content-upgrade/`, `research/`, `citation-seeds/`, `session-state/`), clean up 32 root files, wire CI gate + boy-scout ratchet. | `docs/knowledge/*`, `docs/decisions/registry.yaml`, root `docs/*.md`, `.github/workflows/` | M (2 PRs) |
| 7 | **B-07** Roll out to `machinery-infra` (private) & other fleet repos | `machinery-infra` + others | Run `docs init --visibility private`, onboard ~102 `.md` docs, wire `catalogue check` into the private repository's own CI, keep strict private isolation; enable automated boy-scout ratchet across remaining fleet repos. | Private repo `docs/knowledge/*`, `docs/decisions/registry.yaml`, Living `docs/**`, and the private repository's own CI | M (2 PRs) |
| 8 | **B-08** Retroactive docs for Tier-1 & Tier-2 undocumented code | `learn-ukrainian` & `machinery` | Document highest-risk undocumented areas (`scripts/{review,build,audit,curriculum,publish,storage}`, `site/src/{data,lib,components,trail-post,pages}`, core `lu_machinery` packages) with `--verify-refs` + cross-family review, steadily shrinking `undocumented-units.json`. | `docs/{architecture,runbooks,reference}/`, `docs/knowledge/undocumented-units.json` | M (4–5 small PRs) |

---

## 6. Cost, Quality Measures, Risks, and Rollback

- **Cost:** $0 SaaS/LLM tooling spend; PR CI checks run in <5 s deterministically. Blind-agent trials run only when an `onboarding` page or `runbook` is created or undergoes a major change.
- **Weekly & monthly health metrics (reported by `cto-docs`):** (1) startup prompt bytes vs 2026-12-25 baseline (target >=30% reduction); (2) blind-agent trial first-pass rate per model family (Claude, GPT, Gemini); (3) open doc-fault points filed via `docs.report`; (4) steering-doc staleness count (target 0); (5) `undocumented-units.json` ratchet burn-down per repo.
- **Risks and guardrails:**
  1. *Filler edits to satisfy lint* -> prevented by `Doc-Impact: none (<reason>)` plus mandatory PR reviewer check against filler.
  2. *Blocking urgent production fixes* -> 7-day `Doc-Defer` with named owner and automatic open point lets urgent fixes land while guaranteeing follow-through.
  3. *Broken links during Part B deletions* -> zero-ref proof via `docs_inventory` + `git grep` before every deletion PR; 90-day pointer stubs for externally linked paths.
  4. *Private leakage* -> `visibility: private` enforced in `docs-as-code.yaml` and `docs.find --repo all-public`; public repos never reference private paths or hosts.
- **Rollback:** every ticket is an isolated, `git revert`-able PR; deleted docs remain in Git history; `docs.find` Living-first scoping can always be widened via `--include-records --include-archive`.
