---
doc_type: runbook
status: active
lifecycle: active
owner: infra-harness
last_verified: 2026-12-25
review_in_days: 60
blind_trial_verified: 2026-12-25
verified_against:
  - scripts/a1_course/check.py
  - scripts/a1_course/sound.py
  - scripts/a1_course/vowels.py
  - scripts/story_checks/check.py
  - site/scripts/source-check.mjs
  - site/src/trail-post/history/import.ts
---

# New Page Runbook

Read [Writer Onboarding](../onboarding/writer.md) first.

## When to use

Use this runbook to create or advance a new Ukrainian learner page — an **A1 lesson** (`a1/lesson-NN`), a **biography** (`bio/<slug>`, lowercase hyphenated slug), or a **history lesson** (`hist/<slug>`) — from first source or plan to publication and live check. For a fault on an already-public page, use [Repair a Public Page](repair-page.md).

## Steps

### Common to every page kind

1. **One branch, one PR.** Every page uses one branch and one PR from first source/draft to publication ([One Page, One Pull Request](one-page-one-pull-request.md)). Work in your dispatch worktree (never `main`). Open the draft PR with `[hold]` and the `hold` label early (for bio/history, at claim 10; push after each section; cap excerpts at 25 words):
   ```bash
   "$LU_PYTHON" -m lu_machinery.publish pr-create --draft --title "[hold] <type>(<scope>): <title>" \
     --body-file <body.md> --base main --head <branch>
   "$LU_PYTHON" -m lu_machinery.publish pr-edit --number <PR> --add-labels hold
   ```
   Joining an existing branch: accept ownership (`"$LU_PYTHON" -m lu_machinery.orchestration.pr_ownership accept --pr <PR> --repo learn-ukrainian/learn-ukrainian.github.io`), never rebase/rewrite earlier commits (`git merge origin/main` only), and cap write commits at **two model families** so the third stays clean for review. Every commit carries `X-Agent: <agent>/<task-id>` and `X-Verified: <commands>`.
2. **Source and material gate.** Follow [Story and Lesson Source Rules](../best-practices/story-sources.md): no Russian-language sources, no СУМ-11, no Soviet commentary. **A life without enough reliable material stays out** — stop and message the coordinator.
3. **Teacher reading before review of record.** After deterministic checks pass, **Gemini Neon** (`gemini-4-neon-high`) reads the finished page with three inputs: the tutor text (path from `LU_TEACHER_TUTOR_PATH` or `--tutor`, supplied by the environment/coordinator and never committed; ask the coordinator if unset), the built page (learner text + tiled phone screenshots), and the plan + standing decisions (`scripts/review/teacher_read.py`, PR #14576). The page worker settles every `MUST` point — **repair or decline with proof** (no silent drops; forward plan doubts apart) — and Gemini Neon **reads what changed again** until nothing wrong is left.
4. **Publication metadata before final review.** Commit `"published": true`, the `whats_new` field inside `entry.json` / `lesson.json`, and `site/src/data/bio/series.json` (for biographies) **before** running the final exact-head review of record and CI Gate. Flipping `published` does not change the learner-text fingerprint, whereas committing after review voids exact-head approval and CI.
5. **Independent Ukrainian review of record.** A third-family reviewer checks the exact pushed final head with `sources` MCP via [review-loop](../../agents_extensions/shared/skills/review-loop/SKILL.md) (`lu_machinery.review.tiers`, `closeout_cli resolve-reviewer`, `--review-profile ukrainian`, `record_cf_verdict`).
6. **Owner read, landing, and live check.** Where required (check `owner_read.applies_to` in `plans/workflow/a1.json`, or any open owner question), record human approval: `.venv/bin/python -m scripts.review.teacher_read record-owner <page> --approved-by owner --source <approval-url-or-#N>`. Save `gh issue view` and `gh pr view` JSON to `$LU_TASK_SCRATCH` and run `.venv/bin/python -m scripts.review.teacher_read check-conditions --issue-json <issue.json> --pr-json <pr.json>` (plus `--receipt <receipt.json>` for A1; without these inputs it checks nothing). Confirm `teacher_read check`, exact-head `APPROVE`, and green CI Gate. Check queue mode (`"$LU_PYTHON" -m lu_machinery.publish read queue-status --repo learn-ukrainian/learn-ukrainian.github.io --number <PR> --branch main` -> `isMergeQueueEnabled`), clear `[hold]`/`hold`, run `publish pr-ready` and `publish pr-merge --repo learn-ukrainian/learn-ukrainian.github.io --number <PR> --match-head <sha> --expect-queue <true|false>`. After the merge commit's Pages deploy finishes, inspect `https://learn-ukrainian.github.io/<a1|bio|hist>/<slug>/` and record `teacher_read record-live <page> --url <public-url>`.

### A1 lessons (`a1/lesson-NN`)

The canonical A1 steps live in [`plans/workflow/a1.json`](../../plans/workflow/a1.json) (PR #14576). **Do not copy the step list by hand** — read `plans/workflow/a1.json` directly until the generated table renders in the slot below.

> *Generated workflow-steps table slot (`plans/workflow/a1.json`):* open `plans/workflow/a1.json` and follow `steps[]` in `needs` order; each step names `redo.role` (owner), `redo.invalidates` (downstream steps to rerun after edits), `inputs`, `proof`, and `applies_to`.

Binding A1 rules: **only taught letters** in print (L1–6 words with untaught letters are `ear` in `plans/a1-course/words.tsv`, heard only); **handwriting from lesson 1 is full and never optional** (`guide` block directly before each practice, `guided: true`, Ukrainian school copybook); **sound order** is **Anna Ohoiko** free recordings -> **Wikimedia Commons** (file + free-licence link) -> **our own computer voice** ([Computer Voice](computer-voice.md)), never unconsented voices, and a transcript-only model never counts as a listener (`scripts.a1_course.check --receipts` writes the `sound` section of `receipt.json` from local audio models; never hand-edit it, except to add `"listened": true` after a person has listened to a `Doubtful` recording).

Commands (writer / sound worker / coordinator):
```bash
.venv/bin/python plans/a1-course/check_words.py
npm --prefix site run build:shell
.venv/bin/python -m scripts.a1_course.check <N> --receipts --page "$LU_TASK_SCRATCH/doubts.html"
.venv/bin/python -m scripts.a1_course.vowels <list.tsv> --page "$LU_TASK_SCRATCH/doubts.html"
(cd site && ./node_modules/.bin/playwright test e2e/a1-lessons.spec.ts)
.venv/bin/python -m scripts.review.teacher_read check-a1 <N> --allow-preview
.venv/bin/python -m scripts.review.teacher_read prepare a1/lesson-<NN> --out-dir "$LU_TASK_SCRATCH/read" --allow-preview --parts
.venv/bin/python -m scripts.review.teacher_read record a1/lesson-<NN> --model gemini-4-neon-high --read-fingerprint <fp> --allow-preview
.venv/bin/python -m scripts.review.teacher_read check
```

### Biographies (`bio/<slug>`) and history lessons (`hist/<slug>`)

Biographies and history lessons will get `plans/workflow/bio.json` and `plans/workflow/hist.json` soon. Complete your assigned stage and hand back to the coordinator so the next stage runs on the required model family.

> *Generated workflow-steps table slot (`plans/workflow/bio.json`, `plans/workflow/hist.json` — pending).*

| Stage | Who | Action & command |
| --- | --- | --- |
| 1. Sources | Collector (Family A) | Write numbered claims (<=25-word excerpts, pages, links, fact/dispute/guess/legend) in `plans/bio-drafts/<slug>-sources/sources.md` (or history dossier/source pack under `plans/history-drafts/<slug>/`), saving cited pages + SHA-256 hashes alongside. Open single `[hold]` draft PR at claim 10; push per section; spot-check 30 random claims (or all claims if fewer than 30). Stop if material is insufficient (life stays out). |
| 2. First text | First writer (Family B) | Write `plans/<bio\|history>-drafts/<slug>/{scenes.md,draft.md,fact-check.md}` (>=20 candidate scenes; bio ~2,500–3,300 words, 8–12 map stops, 40–55 stressed word cards, 8–12 free-licence pictures, open «Після розповіді» questions with no quiz/answer keys; history ~1,900–2,000 words, 25–30 cards, myths + evidence). Push to the same branch. |
| 3. Second text & hidden page | Second writer (Family A) | Edit `draft.md`; write `changes.md` and `additions.md` (verify every added/changed fact in the opened source before building the page). Build hidden page (`"published": false`): `site/src/data/bio/entries/<slug>/entry.json` with its images in that folder (structural model: `site/src/data/bio/entries/danylo-romanovych/entry.json`), or import history (`cd site && node src/trail-post/history/import.ts ../plans/history-drafts/<name> --slug <slug> --year=<Y> --era <era>`). Run `.venv/bin/python -m scripts.story_checks <bio\|hist>/<slug> --receipts` (valid non-dictionary forms go in `site/src/data/language-checks/accepted.json` with source) and `cd site && ./node_modules/.bin/vitest run tests/unit/trail-post-<bio\|history>-series.test.ts`. Inspect at 390px and 1440px (`npm --prefix site run build:trail-post` + `preview:trail-post`, or `node src/trail-post/history/build-fixture.ts`; screenshots in `$LU_TASK_SCRATCH`). |
| 4. Source check & repairs | Two read-only checkers (two companies, neither wrote page), then repair editor (Family A or B) | `npm --prefix site run source:order -- <bio\|hist>/<slug>` (`--all` for checker 2); record both before edits: `npm --prefix site run source:record -- <bio\|hist>/<slug> --answer <file> --checker "<model>" --wrote "<writer>"`. Open the source for each finding: fix true faults everywhere on the page, or keep false ones (`--keep <fault>="<source>"`). Re-check changed sentences with one checker; refresh `scripts.story_checks ... --receipts`. |
| 5. Teacher reading & repairs | Gemini Neon (read-only), page worker, Gemini Neon reread | `npm --prefix site run build:shell`; `teacher_read prepare\|start <bio\|hist>/<slug> --out-dir "$LU_TASK_SCRATCH/read"`; settle every `MUST` (repair or decline with proof); reread changed parts; `teacher_read record ...`. |
| 6. Publish prep, review & land | Coordinator & reviewer (Family C, read-only) | Commit `"published": true`, `whats_new` (in `entry.json`/`lesson.json`), and `site/src/data/bio/series.json`; push final head; run `review-loop` (`--review-profile ukrainian`, `record_cf_verdict`) alongside CI; confirm `teacher_read check` and `teacher_read check-conditions --issue-json <issue.json> --pr-json <pr.json>`; land (`publish pr-ready` + `pr-merge`); then `teacher_read record-live <bio\|hist>/<slug> --url https://learn-ukrainian.github.io/<bio\|hist>/<slug>/`. |

## Proof of each step

| Step | Committed or recorded proof |
| --- | --- |
| Sources / drafts | `plans/a1-course/lessons/lesson-<NN>/plan.md`; for bio/history, `plans/<bio\|history>-drafts/<slug>-sources/sources.md` (or history dossier under `plans/history-drafts/<slug>/`) and `plans/<bio\|history>-drafts/<slug>/{scenes.md,draft.md,fact-check.md,changes.md,additions.md}` |
| A1 checks & sound | `plans/a1-course/lessons/lesson-<NN>/receipt.json` (0 faults; `sound` section written by `scripts.a1_course.check --receipts`) + green `e2e/a1-lessons.spec.ts` |
| Bio / history dictionary & source check | `site/src/data/language-checks/<bio\|hist>/<slug>.json` (0 faults) + `site/src/data/source-checks/<bio\|hist>/<slug>.json` (`may be public`) + green `trail-post-<bio\|history>-series.test.ts` |
| Teacher reading | `plans/teacher-reads/<page>.json` (current fingerprint, 0 open `MUST`; `teacher_read check` exit 0) |
| Review, owner read, live check | Exact-head `APPROVE` (`record_cf_verdict`) + green CI Gate; `plans/teacher-reads/owner-reads/<page>.json` when required; `plans/teacher-reads/live-checks/<page>.json` after Pages deploy |

## When a step fails

- **Thin biography material:** stop; the life stays out. Report missing Ukrainian/primary sources to the coordinator.
- **Wrong or doubtful A1 sound:** `Wrong` stops the lesson and **must be replaced** (`"listened": true` never clears it). `Doubtful` stops until a human listens via `--page doubts.html` and adds `"listened": true`.
- **Stale receipt or changed text:** follow `redo.invalidates` in `plans/workflow/a1.json` (or stages 3–6 for bio/history); refresh receipts and rerun invalidated steps before review.
- **Blocked gate, third-family commit, or shared-file fault:** stop and message the coordinator; never bypass checks or edit outside owned paths.

## Who decides

- **Writer / page worker:** prose, scenes, word cards, exercises, deterministic repairs within owned paths.
- **Teacher reader (Gemini Neon):** flags learner faults (`MUST`) and taste notes (`COULD`); does not edit files or judge recordings.
- **Ukrainian reviewer (third family):** formal `APPROVE` or `CHANGES_REQUESTED` on the exact head.
- **Coordinator (`claude-cto` or stream driver):** dispatches stages, grants paths, settles plan doubts, removes `[hold]`, lands PRs.
- **Owner:** approves plan changes, owner-read pages, standing decisions, and whether a thin biography stays out.
