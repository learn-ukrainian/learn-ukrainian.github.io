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

# Repair a Public Page Runbook

Read [Writer Onboarding](../onboarding/writer.md) first.

## When to use

Use this runbook when a reader, reviewer, or automated check reports a fault on an **already-public** Ukrainian page — an **A1 lesson** (`a1/lesson-NN`), a **biography** (`bio/<slug>`), or a **history lesson** (`hist/<slug>`) — such as a wrong sound, wrong stress, factual error, broken link, untaught letter, or layout fault. For Word Atlas / Practice TTS audio, see [Pronunciation Audio](pronunciation-audio.md). For an unpublished page, use [New Page](new-page.md).

## Steps

### 1. Verify the report and open one branch and PR

1. **Locate and reproduce before editing (repair editor).**
   - **A1 lesson:** inspect `site/src/data/a1/lessons/lesson-<NN>/lesson.ts`, `site/public/audio/a1/lesson-<NN>/`, and `plans/a1-course/lessons/lesson-<NN>/receipt.json`. Verify Ukrainian spelling/stress via `sources` MCP (VESUM, ULIF, then СУМ-20; never СУМ-11). Build and check: `npm --prefix site run build:shell` and `.venv/bin/python -m scripts.a1_course.check <N>`. For isolated clips, write a tab-separated list (`file<TAB>word_with_stress<TAB>speaker<TAB>source_url`) in `$LU_TASK_SCRATCH/` and run `.venv/bin/python -m scripts.a1_course.vowels <list.tsv> --page "$LU_TASK_SCRATCH/doubts.html"`. A transcript-only model never counts as a listener.
   - **Biography or history lesson:** inspect `site/src/data/bio/entries/<slug>/entry.json` or `site/src/data/history/lessons/<slug>/lesson.json`. Open the cited primary/Ukrainian source before editing (never Russian sources; never trust a claim summary alone).
   - If the report is mistaken, edit nothing and report the primary-source or dictionary proof to the coordinator.
2. **One branch, one PR (repair editor).** In your dispatch worktree, branch from `origin/main` and open one PR for this page's repair (use `[hold]` + `hold` label if `full-stop`). Cap write commits at two model families so the third stays clean for review. Every commit carries `X-Agent: <agent>/<task-id>` and `X-Verified: <commands>`.

### 2. Apply the minimal repair everywhere the fault repeats

- **Wrong sound (A1):** replace the clip in `site/public/audio/a1/lesson-<NN>/` in strict source order: **Anna Ohoiko's** free recordings first (`https://www.ukrainianlessons.com/`, credited by name — preferred especially for words with `и`), then **Wikimedia Commons** (`https://commons.wikimedia.org/wiki/File:...` beside its free-licence link), then **our own computer voice** ([Computer Voice](computer-voice.md); never unconsented voices). Pre-test candidate clips with `scripts.a1_course.vowels`. Update `recordings` credit/licence and any audio reference in `lesson.ts`; leave unrelated text untouched.
- **Wrong Ukrainian form, stress, letter, or handwriting (A1):** fix every occurrence. Never show an untaught letter in print (`plans/a1-course/words.tsv` marks L1–6 untaught-letter words `ear`); keep handwriting from lesson 1 complete (`guide` directly before practice, `guided: true`).
- **Wrong fact, stress, or link (bio / history):** fix the fact everywhere it repeats (story, notes, word cards, timeline, map, questions, captions, news). Preserve the original publication date and position in `site/src/data/bio/series.json` (or `year`/`era` for history). When re-importing history, retain every entry in `site/tests/unit/history-corrections/<slug>.json`. If a biography lacks enough reliable material to stand truthfully, stop and escalate — a life without enough material stays out.

### 3. Re-run invalidated checks and workflow steps

For A1 lessons, open [`plans/workflow/a1.json`](../../plans/workflow/a1.json) (PR #14576) and follow `redo.invalidates` for the edited step (do not copy the list by hand — a generated table replaces the slot below). Biographies and history lessons will use `plans/workflow/bio.json` and `plans/workflow/hist.json`.

> *Generated workflow-steps table slot (`plans/workflow/a1.json`; `plans/workflow/bio.json`, `plans/workflow/hist.json` pending).*

| What changed | Required checks & who runs them |
| --- | --- |
| **A1 sound only** (audio/credit changed; learner text unchanged) | **Repair editor:** `npm --prefix site run build:shell`, `.venv/bin/python -m scripts.a1_course.check <N> --receipts --page "$LU_TASK_SCRATCH/doubts.html"`, `(cd site && ./node_modules/.bin/playwright test e2e/a1-lessons.spec.ts)`, `.venv/bin/python -m scripts.review.teacher_read check`. Replacing even one recording makes every step in `redo.invalidates` of `sound` in `plans/workflow/a1.json` outdated — even when the text fingerprint stays the same — so repeat those invalidated steps in order (recording the new teacher reading time with `--recorded-at`). |
| **A1 text, stress, handwriting, or exercises** | **Repair editor:** commands above plus `.venv/bin/python -m scripts.review.teacher_read check-a1 <N>`. Open `plans/workflow/a1.json` and repeat every step in `redo.invalidates` of `write` in order, including Gemini Neon teacher reading (`teacher_read prepare a1/lesson-<NN> --out-dir "$LU_TASK_SCRATCH/read" --parts`; tutor path from `LU_TEACHER_TUTOR_PATH` or coordinator), settling every `MUST` (repair or decline with proof), Gemini Neon reread, `teacher_read record`, and every subsequent required step in `a1.json`. |
| **Bio / history factual sentence** | **Repair editor:** `.venv/bin/python -m scripts.story_checks <bio\|hist>/<slug> --receipts` and `cd site && ./node_modules/.bin/vitest run tests/unit/trail-post-<bio\|history>-series.test.ts`. **One independent checker:** `npm --prefix site run source:order -- <bio\|hist>/<slug>` (changed sentences in context only) and `npm --prefix site run source:record -- <bio\|hist>/<slug> --answer <file> --checker "<model>" --wrote "<repair-model>"` (`--keep <fault>="<reason>"` for mistaken findings); confirm `npm --prefix site run source:status`. Then **Gemini Neon teacher reading** -> settle/reread -> `teacher_read record` -> **Ukrainian review of record** -> **live check**. |
| **Bio / history stress, non-factual wording, or layout** | If Ukrainian words/stress changed: `scripts.story_checks ... --receipts` + unit tests (`source-check` ignores stress marks, picture size, and map pins, and reopens automatically on sentence edits). Run `teacher_read check`: if the learner-text fingerprint changed, run **Gemini Neon teacher reading** + `teacher_read record`. Always run **Ukrainian review of record** (for learner content) and **live check**. |

### 4. Review, land, and verify live

1. **Independent review of record (third family, read-only):** run [review-loop](../../agents_extensions/shared/skills/review-loop/SKILL.md) (`"$LU_PYTHON" -m lu_machinery.review.tiers --repository learn-ukrainian/learn-ukrainian.github.io --pr <PR>`, `closeout_cli resolve-reviewer`, `--review-profile ukrainian` for learner content, `record_cf_verdict`) in parallel with PR CI.
2. **Owner read & landing (coordinator or briefed worker, unless `full-stop`):** if owner read applies (check `owner_read.applies_to` in `plans/workflow/a1.json`, or any open owner question), record human approval via `.venv/bin/python -m scripts.review.teacher_read record-owner <page> --approved-by owner --source <approval-url-or-#N>`. Save `gh issue view` and `gh pr view` JSON to `$LU_TASK_SCRATCH` and run `.venv/bin/python -m scripts.review.teacher_read check-conditions --issue-json <issue.json> --pr-json <pr.json>` (plus `--receipt <receipt.json>` for A1; without these inputs it checks nothing). Confirm `teacher_read check`, exact-head `APPROVE`, and green CI Gate. Read queue mode (`"$LU_PYTHON" -m lu_machinery.publish read queue-status --repo learn-ukrainian/learn-ukrainian.github.io --number <PR> --branch main` -> `isMergeQueueEnabled`) and land via `"$LU_PYTHON" -m lu_machinery.publish pr-merge --repo learn-ukrainian/learn-ukrainian.github.io --number <PR> --match-head <sha> --expect-queue <true|false>`.
3. **Post-publish live check (Gemini Neon / teacher-reader):** after the merge commit's Pages deploy finishes, open `https://learn-ukrainian.github.io/<a1|bio|hist>/<slug>/`, verify the repair (play the sound or read the fixed text), and record proof: `.venv/bin/python -m scripts.review.teacher_read record-live <page> --url <public-url>`.

## Proof of each step

| Step | Proof committed or recorded |
| --- | --- |
| Diagnosis & source proof | Primary source passage, VESUM/ULIF lookup, or `scripts.a1_course.check` / `vowels` output in PR body |
| A1 sound & check receipts | Updated `plans/a1-course/lessons/lesson-<NN>/receipt.json` (0 faults; `sound` section written by `scripts.a1_course.check --receipts`; `"listened": true` only for human-verified `Doubtful`) + green `e2e/a1-lessons.spec.ts` |
| Bio / history receipts | Updated `site/src/data/language-checks/<bio\|hist>/<slug>.json` + `site/src/data/source-checks/<bio\|hist>/<slug>.json` (`may be public`) + green `trail-post-<bio\|history>-series.test.ts` |
| Teacher reading (when invalidated by change) | Updated `plans/teacher-reads/<page>.json` matching current fingerprint and step timestamps, 0 open `MUST` (`teacher_read check` exit 0) |
| Review, landing & live check | Exact-head `APPROVE` (`record_cf_verdict`), green CI Gate, merged SHA, and `plans/teacher-reads/live-checks/<page>.json` after Pages deploy |

## When a step fails

- **Sound check says `Wrong`:** replace the recording (Anna Ohoiko -> Wikimedia Commons -> our own computer voice); `"listened": true` never clears `Wrong`.
- **Sound check says `Doubtful`:** build `--page "$LU_TASK_SCRATCH/doubts.html"` and escalate to the coordinator for human listening before setting `"listened": true`.
- **No clean source or audio exists:** never ship broken, unconsented, or Russian-sourced material; stop and message the coordinator with what was tried.
- **Shared-file fault or `WAITING`/`before-check.json` page:** never edit outside owned paths and never add a page to `WAITING` or `before-check.json` (editing a listed page brings it under the full check); escalate shared faults to the coordinator.

## Who decides

- **Repair editor:** reproduces the report, applies minimal fixes everywhere the fault repeats, refreshes receipts, runs affected tests.
- **Independent source checker (bio/history):** verifies changed sentences in context against opened sources.
- **Teacher reader (Gemini Neon):** reads changed learner text before review of record; does not judge recordings.
- **Ukrainian reviewer (third family):** gives exact-head `APPROVE`.
- **Coordinator (`claude-cto` or stream driver):** handles missing audio/sources, shared-file faults, path grants, human-listening escalation, and landing after `full-stop`.
- **Owner:** decides plan changes, owner-read lessons, `WAITING`/`before-check.json` exceptions, and whether a thin biography stays out.
