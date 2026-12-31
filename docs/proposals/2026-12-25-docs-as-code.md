# Proposal: Docs as Code (Small Core First, Dated Follow-On Plan)

**Card:** [#14138](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14138) · **Date:** 2026-12-25 · **Status:** Revised to apply binding council conditions (AC-04) and PR #14580 review findings (`V2-F1`–`V2-F7`) for owner approval (AC-05)
**Council verdict:** Claude Opus 5.6 and GPT-6.3 Astra independently gave `APPROVE WITH CHANGES` on PR [#14578](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14578) (`eb738ec167`, tasks `cto-docs-council-opus`, `cto-docs-council-astra`); their changes are binding.
**Scope:** All four repositories with one tool (`lu_machinery.docs`) — three public (`machinery`, `learn-ukrainian`, `kube-dojo`), the private repository (neutral pointer only, no private details here), and future projects. Nothing old is deleted or moved before owner approval (AC-05).

---

## 0. One Page for the Owner

Our public repositories hold over 4,600 documentation files; in Learn Ukrainian, the one censused so far, nearly two-thirds (992 of 1,538) are stale or obsolete. On 25 December a hand-edited guide listed a decided reading step as not part of the work because it matched what happened instead of what was decided.

**What we build first.** All four repositories and future projects share one tool, one settings file each, with no repository named inside. Standing decisions extend our register with review dates so they never expire alone. Page steps live in structured files that generate tables. Checks against the trusted base stop removing or weakening steps, decisions, mappings, or exclusions, publishing without proof, or changing any exact-mapped file without its document (or a confirmed reason). Everywhere at once, touching undocumented behaviour updates that part's document, and a ratchet stops undocumented parts growing. Writers get two runbooks and onboarding at task start, tried by an unfamiliar agent.

**Safety net and what waits.** On 8 January, the first look (2027-01-08), an independent audit checks fixed limits; two failures return the code rule to a warning. Cleanup waits beside the work; nothing old is deleted or moved before your approval.

---

## 1. Context, Measured State, Runtime, and Cost

This plan takes over the 2026-12-20 design (closed PR [#14141](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14141)) and census ([`docs-census-2026-12-20.csv`](../knowledge/inventory/docs-census-2026-12-20.csv): `1,538` tracked `docs/` files on `c24e239378` — `543` current, `926` stale, `66` obsolete, `3` unknown). **Option A (chosen)** evolves `lu_machinery.docs` into one project-agnostic docs-as-code tool across all four repositories and future projects. Rejected: Option B (OpenWiki: pilot `#5541` closed `COMPLETED`, epic `#5535` closed `NOT_PLANNED`, removed in `#13141`) and Option C (static doc-site generators such as MkDocs/Starlight, which do not stop drift).

| Public Repository | Tracked `docs/` Files | Markdown in `docs/` | Existing Catalogue |
| --- | ---: | ---: | --- |
| `agentic-machinery/machinery` | 121 | 111 | No (owns the tool) |
| `learn-ukrainian/learn-ukrainian.github.io` | 1,550 | 1,397 | Yes (`docs/knowledge/catalogue.yaml`, 25 residual) |
| `kube-dojo/kube-dojo.github.io` | 2,939 | 1,607 | No |
| **Public total (2026-12-25)** | **4,610** | **3,115** | **1 of 3** |

- **Incident driving this order:** On 2026-12-25 [`how-history-and-biographies-were-made.md`](../bio-epic/how-history-and-biographies-were-made.md) placed a decided post-publish outside-reader step under `## Steps That Are Not Part of the Work Today` (repair open in [#14576](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14576); first-slice `machinery#3537` merged 2026-12-25).
- **Measured runtime and cost:** `lu_machinery.docs.catalogue check` takes **5.7 to 6.1 seconds** (measured; not under 5 seconds). There is no new third-party or SaaS fee, **but agents' work costs** — writing and updating documents, reviewing `Doc-Impact: none` claims, running blind-agent trials, and conducting the 8 January, the first look (2027-01-08) audit all consume agent tokens and time.

---

## 2. The Core (Blocks Other Plans; Built First)

The core below blocks the remaining `#2805` interactive-actions build and later rollout plans; the core deletes nothing. `cto-docscore` builds the machinery and core parts now and writes the real `#2805` pages directly against live code (the four draft example pages previously in PR `#14578` are removed).

### 2.1 Authority Rule and Same-PR Contract / Schema Updates

**Rule about authority:** Rules and decisions say how it must be; code and tests say how it is. A difference is a fault to settle; code never repeals a decision.

In **the same pull request as the core**, update these six files together:
1. Header of [`docs/decisions/decisions.yaml`](../decisions/decisions.yaml) so every entry has a `kind`: **technical** decisions keep `expires` and existing statuses (`active` | `superseded` | `expired` | `archived`), while **standing** decisions of the owner omit `expires`, carry `review_by`, are never `expired`, and end only through a linked `superseded_by` replacement.
2. Its decision schema (`schemas/decision.schema.json`, matching the header reference) to enforce `kind`, technical `expires`, and standing `review_by`.
3. `scripts/audit/check_decisions.py` (invoked via `scripts/check_decisions.py`) to validate `kind`, keep expiry checks for technical entries, warn (never expire) on overdue `review_by` for standing entries, and require a linked replacement to close a standing entry.
4. [`docs/best-practices/decision-journal.md`](../best-practices/decision-journal.md) to document `kind`, technical `expires`, and non-expiring standing owner `review_by`.
5. [`docs/architecture/docs-authority-lifecycle.md`](../architecture/docs-authority-lifecycle.md) to state the authority rule above, update its **Decision journal** row (standing owner entries are non-expiring and rank above code rather than "Nothing permanent"), and add `draft` / `accepted` / `built` / `replaced` states for tracked designs, plans, decisions, and postmortems.
6. [`docs/knowledge/catalogue.schema.json`](../knowledge/catalogue.schema.json) (and `lu_machinery.docs.catalogue`) to remove `learn-ukrainian`-specific `tracked_roots`/`local_store_root` constants so any repo validates, align `lifecycle` (`draft` | `active` | `superseded` | `archive`, plus tracked plan/design states), validate Living-doc front-matter fields (`verified_against`, `generated_from`, `last_verified`, `review_in_days`, `blind_trial_verified` — keeping `review_by` strictly on `decisions.yaml`), and set `docs/proposals/*` default lifecycle to `draft`.

### 2.2 Eight Core Deliverables

1. **One settings file per repository (`docs/knowledge/docs-as-code.yaml`):** All four repositories and future projects use one tool; **no repository is named anywhere inside `lu_machinery.docs`.** Missing or unreadable config exits non-zero (fail closed).
   ```yaml
   schema: docs-as-code.v1
   project: {key: "<slug>", visibility: public}   # public | private
   paths:
     docs_root: docs
     catalogue: docs/knowledge/catalogue.yaml
     decisions: docs/decisions/decisions.yaml
     onboarding: docs/onboarding
     runbooks: docs/runbooks
     code_roots: [lu_machinery]                   # or [scripts, site/src]
     workflow_glob: "plans/workflow/*.json"       # optional
   owners: {source: docs/knowledge/owners.yaml}   # or existing stream/area registry
   generators: [{kind: workflow-steps, source: "plans/workflow/*.json"}]
   dispatch_injection:
     - {role: writer, path_globs: ["site/src/data/**", "plans/**"], onboarding: docs/onboarding/writer.md, runbooks: [docs/runbooks/new-page.md, docs/runbooks/repair-page.md]}
   ```
   **Proof:** an automated test creates a **second, minimal test repository** in a temporary directory with its own `docs-as-code.yaml`, `catalogue.yaml`, `decisions.yaml`, one code file, and one mapped doc; commits the base; edits the code file without updating the doc; and verifies the check exits non-zero naming that doc. (Once `lu_machinery.docs init` ships in the first follow-on PR, the same test proves one-command empty-repo setup refuses a change without its document.)

2. **One decision register (extend existing `docs/decisions/decisions.yaml`):**
   - Extend [`docs/decisions/decisions.yaml`](../decisions/decisions.yaml) and its checker (`scripts/audit/check_decisions.py` via `scripts/check_decisions.py`); **never create a second register**.
   - Every entry declares a `kind`: **technical** entries keep `expires: YYYY-MM-DD` and existing status words (`active` | `superseded` | `expired` | `archived`) as today; **standing** entries of the owner omit `expires`, use `review_by: YYYY-MM-DD`, are never `expired`, and end only through a linked replacement (`superseded` + `superseded_by`).
   - Add optional fields alongside existing entries: `authority` (`owner` | `council` | `stream`), `link` (issue/PR URL), `applies_to` (exact repo-relative paths/globs), `invariants` (`require_workflow_steps`, `forbid_negative_sections`). Overdue `review_by` warns and gives the owner a point; it never auto-expires or invalidates the decision.
   - Store **neutral rules only — never the owner's words** (rules core P8).

3. **Page workflow steps in `plans/workflow/<kind>.json` with generated tables:**
   - `plans/workflow/a1.json` exists in PR [#14576](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14576); lives (`bio`) and history (`hist`) follow as separate PRs.
   - Step tables render inside `<!-- BEGIN GENERATED: workflow-steps src="plans/workflow/<kind>.json" -->` ... `<!-- END GENERATED: workflow-steps -->` from the local repository's JSON only (never cross-repo CI fetches); `catalogue check` re-renders in memory and stops on SHA-256 mismatch (`--write` updates).
   - **Pre-publish and post-publish steps are distinct obligations** (`phase: pre_publish | post_publish` or separate pre/post lists); the post-publish look at the live page requires **proof captured from the live published page** (never a pre-publish file check).

4. **Trusted-base anti-weakening check (`--base origin/<base>`):**
   - Compares the PR head against the **trusted base commit** (`git show <base_sha>:<path>`), not only head self-consistency.
   - Refuses removing or weakening any required workflow step, proof type, prerequisite, `post_publish` obligation, active decision, `verified_against` mapping (including weakening an exact file mapping to a directory match), or exclusion (including privacy/search exclusions such as `content_searchable: false` and adding or widening check exclusions), or deleting a file holding them, unless `decisions.yaml` links a replacement decision (`superseded_by` pointing to a new active entry with `date`, `authority`, and `link`) — or, for a `verified_against` mapping without a new place, a reason that the independent reviewer confirms.
   - **Taking the decision and the protected step, mapping, or exclusion out in the same PR does not get around it**, because both existed on the trusted base.
   - **Renamed or split files need no decision:** when an exact-mapped file is renamed or split, the check follows the document's `verified_against` mapping to the new exact path(s) in the same pull request. Weakening an exact `verified_against` mapping to a directory match is refused without a linked replacement decision; a `verified_against` mapping that disappears without a new place is refused without a linked replacement decision or a reason that the independent reviewer confirms.

5. **Code-to-document parity:**
   - Living Markdown docs declare YAML front matter (distinct from `decisions.yaml`, where `review_by` lives):
     ```yaml
     doc_type: runbook   # onboarding|runbook|contract|standard|reference|design|plan|decision|postmortem
     status: active      # Living: draft|active|superseded|archive; Tracked plan/design: draft|accepted|built|replaced
     owner: infra-harness
     last_verified: 2026-12-25
     review_in_days: 60  # 30 | 60 | 90 (separate from decisions.yaml review_by)
     verified_against: [lu_machinery/api/page_life.py]
     generated_from: []  # optional; ticket, superseded_by, blind_trial_verified as needed
     ```
   - When a PR changes **any file** matching an **exact `verified_against` path** (not only non-test code — every file with an exact mapping, including tests, configs, workflows, and scripts), the PR must include a substantive update to that document, or one line `Doc-Impact: none (<reason>)` that the independent reviewer confirms.
   - **A new date alone never counts:** the diff check strips `last_verified`-only edits and refuses if no substantive doc change remains.
   - **A match by directory only warns** and never stops the PR.

6. **File lookup and Monitor call (`lu_machinery.docs.find --file <path>` and `GET /api/knowledge/find`):**
   - `.venv/bin/python -m lu_machinery.docs.find --file <path> [--json]` and Monitor `GET /api/knowledge/find` resolve exact and directory `verified_against` documents and active `decisions.yaml` rows whose `applies_to` covers `<path>`, printing owner, status, review date (`review_by` for decisions; `last_verified` + `review_in_days` for docs), and staleness flags.

7. **Two runbooks, writer onboarding, task-start delivery, quality governance, blind trials:**
   - Author `docs/runbooks/new-page.md`, `docs/runbooks/repair-page.md` (fixed 5-part form: *When to use*, *Steps*, *Proof of each step*, *When a step fails*, *Who decides*), and `docs/onboarding/writer.md` (<=1 page: project, locations, prohibitions, task-to-runbook map).
   - Dispatcher reads `dispatch_injection` from `docs-as-code.yaml` and delivers the writer onboarding page and matching runbook(s) with the order at task start.
   - **Lint vs. quality:** lint refuses changed behaviour without its document; **the independent reviewer and the documentation owner judge quality**. Add the **four document questions** to `review-loop/references/policy.md` (checked on every PR touching docs or claiming `Doc-Impact: none`): (1) accurate against code/workflow? (2) clear to an unfamiliar agent? (3) concise, without hand-typed generated facts? (4) honest `Doc-Impact: none`?
   - **Blind trial:** each of the three pages is tried on a real small task by an unfamiliar agent before moving `draft` -> `active` (`blind_trial_verified: YYYY-MM-DD`).

8. **End-to-end incident replay test (`tests/docs/test_incident_replay.py`):**
   - Replays the 2026-12-25 incident against a trusted base and asserts all three attempts exit non-zero: (a) publication with missing required proof, (b) a Living doc placing a decided step under a negative heading ("not part of the work" / "optional" / "skipped"), and (c) a PR deleting both the active decision and the required step together.

### 2.3 Stops vs. Warns, Touched Code (Boy-Scout Rule), Ratchet, and Urgent Deferrals

For documents that steer work (page steps, runbooks, rules), **a weekly report is not enough**: pull-request checks stop drift immediately via the Stops column below, while an elapsed review date alone warns with a visible note at task start and assigns a point to the document owner.

| Stops (blocks CI / merge) | Warns and gives the document owner a point |
| --- | --- |
| Required step, active decision, `verified_against` mapping (including exact-to-directory weakening), or exclusion removed or weakened without a linked replacement (or, for a mapping without a new place, a reviewer-confirmed reason) | Review date has passed (`review_by` on standing decisions; `last_verified` + `review_in_days` on Living docs) |
| Generated part differs from its source | Match is only by directory, or uncertain |
| Publication without a required proof (including missing live-page proof for live check) | An unrelated old document |
| An exact `verified_against` mapping is weakened to a directory match without a linked replacement, a mapped path is deleted without updating the mapping to its new exact path(s), or a mapping disappears without a new place and without a linked replacement or a reviewer-confirmed reason | A task starts with an old runbook (it starts, with a visible note) |
| Any file with an exact `verified_against` mapping changed with no substantive doc edit and no confirmed `Doc-Impact: none (<reason>)` | — |
| New code part added without a document, or undocumented-parts count rising above the base (ratchet) | — |

- **Urgent repair deferral:** an urgent repair may bring its document within **7 calendar days** (`Doc-Defer: <owner> <YYYY-MM-DD> <reason>`) with a named owner — **never for publication or safety**.
- **Touched code (boy-scout rule, owner 25 December, applies in every repository at once):** whoever changes behaviour in a code part without a current document writes or updates the document of that part in the same pull request — **only that part, at most one new document per pull request**. Reviewers check it from today; CI enforces it as soon as a repository adopts `docs-as-code.yaml`.
- **Ratchet (no shared counter file):** the number of code parts without a document is **computed in CI** for both the base and the change; it may never rise, and a new part without a document stops the PR. Never store a shared counter file in Git (20 concurrent agents would collide on one file).

### 2.4 Not Public

Operational recovery runbooks (broken sign-ins, full servers) and all details of the private repository stay in the private repository; public text carries only a neutral pointer. Public checks, tables, and search commands never read, index, or cite private paths, host topology, or private prompt material.

---

## 3. First Look Gate — 8 January, the First Look (2027-01-08)

On **8 January, the first look** (`2027-01-08`, two weeks after this 25 December plan), an independent agent of another family reads **all exceptions** (`Doc-Impact: none`, `Doc-Defer`, overrides) and **30 random pull requests**.

**Failed when any threshold triggers:**
1. One decided step was lost (`>= 1`).
2. One overdue deferral (`>= 1`).
3. Over `10%` false `Doc-Impact: none` ("no document needed") claims.
4. Over `5%` wrong stops (false-positive CI refusals).
5. Over `10 minutes` extra median time for a normal pull request.
6. Under `80%` of new agents finish the task with the runbook alone.

**Fallback:** on **two failures**, the rule for code-to-document mapping goes back to a warning until it is repaired and re-verified.

---

## 4. Dated Delivery Schedule

**Rollout order:** `machinery` -> `learn-ukrainian` -> `kube-dojo` -> others (including the fourth, private repository via its own private config), while the touched-code rule applies everywhere at once. **Build order:** checks, fields, and places -> search command and Monitor call -> role onboarding and first runbooks (blind-tried) -> generated parts -> current plans move into managed states; cleanup runs beside it.

### Core (Blocks Other Plans; Deletes Nothing)

| Target Dates | Owner / Repo | Deliverable |
| --- | --- | --- |
| **2026-12-26 – 2026-12-30** | `cto-docscore` (`machinery`, `learn-ukrainian`) | Core items 1–8; same-PR updates to `docs/decisions/decisions.yaml` header, `schemas/decision.schema.json`, `scripts/audit/check_decisions.py`, `docs/best-practices/decision-journal.md`, `docs/architecture/docs-authority-lifecycle.md`, and `docs/knowledge/catalogue.schema.json`; second minimal test repo; incident replay test; writer onboarding + 2 runbooks with blind trials; real `#2805` pages. |
| **2026-12-31 – 2027-01-03** | Track drivers (`learn-ukrainian`) | Separate PRs for `plans/workflow/bio.json` (lives) and `plans/workflow/hist.json` (history) with generated step tables and post-publish live-page proof. |
| **2027-01-08** | Cross-family auditor | **8 January, the first look:** audit of all exceptions + 30 random PRs against Section 3 limits. |

### Follows Beside Other Work (Non-Blocking; Nothing Old Deleted or Moved Before Owner AC-05)

| Target Dates | Repo | Deliverable |
| --- | --- | --- |
| **2027-01-09 – 2027-01-13** | `machinery` | `lu_machinery.docs init` command (proven by setting up a new empty repository with one command and refusing a change without its document); other generators (`api-routes`, `cli-help`, thin root `AGENTS.md`/`CLAUDE.md`/`GEMINI.md` routers). |
| **2027-01-12 – 2027-01-16** | `machinery` | Search over all public repositories (`find --repo all-public`, `--symbol`, `--page`, `--ticket`, `group_by=role`) and Monitor `GET /api/knowledge/find` filters; fault report command (`lu_machinery.docs.report` / `POST /api/knowledge/report`). |
| **2027-01-14 – 2027-01-18** | `machinery` | Remaining public onboarding pages (`coordinator`, `reviewer`, `builder`, `documentation-owner`) and remaining public runbooks (`release`, `incident`), each blind-trial tested; move current active plans into tracked `draft`/`accepted`/`built`/`replaced` states. |
| **2027-01-16 – 2027-01-22** | `machinery` + `learn-ukrainian` | Prompt and skill slimming (`machinery#3221`): >=30% total startup byte reduction across deployed skills, agent definitions, and prompts (remaining open scope after merged `#3247` and `#3275`: deduplicate skills against runbooks, trim verbose/unused prompts, pass skill/link/deploy checks). |
| **2027-01-20 – 2027-01-26** | `learn-ukrainian` *(after AC-05)* | Duplicates (`lu_machinery.docs.dups`): delete 15 `.html` twins after updating links, collapse 69 copied orchestrator near-dups and style cards, remove dead `docs/status/` and `docs/agent-channels/`. |
| **2027-01-22 – 2027-01-29** | `learn-ukrainian`, `kube-dojo`, others *(after AC-05)* | Clean-up most-read first (`docs/MONITOR-API.md` 187 refs, `docs/SCRIPTS.md` 29 refs, top stale epics/specs, `docs/archive/<YYYY>/` moves with zero-ref proof); onboard `kube-dojo` (`2,939` `docs/` files) and remaining repositories. |
| **2027-01-25 – 2027-02-05** | `machinery`, `learn-ukrainian` | Old code without docs: CI-computed coverage report (`lu_machinery.docs.coverage`, risk-ranked by 90-day fixes and churn) and retroactive docs for highest-risk areas (`scripts/{review,build,audit,curriculum,publish,storage}`, `site/src/{data,lib,components,trail-post,pages}`, core `lu_machinery` packages). |

**Rollback:** Every ticket lands as a small, independently `git revert`-able PR; Git history preserves any post-AC-05 deletion.
