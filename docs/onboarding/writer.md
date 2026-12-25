---
doc_type: onboarding
status: active
lifecycle: active
owner: docs-knowledge
last_verified: 2026-12-25
review_in_days: 60
blind_trial_verified: 2026-12-25
verified_against:
  - docs/best-practices/story-sources.md
  - docs/runbooks/new-page.md
  - docs/runbooks/repair-page.md
---

# Writer Onboarding

Read this page first before writing or repairing any Ukrainian learner page.

## What we build and for whom

Learn Ukrainian publishes a free, non-commercial Ukrainian curriculum and reading library for adult learners and general readers: **A1 lessons** (`a1/lesson-NN`, English scaffolding receding across units) and **B2–C1 biographies and history lessons** (`bio/<slug>`, `hist/<slug>`, full Ukrainian). Every page is static HTML built from `site/src/data/` and verified against primary sources and Ukrainian dictionaries before publication.

## Which sources count

- **Follow [Story and Lesson Source Rules](../best-practices/story-sources.md) without exception.**
- **Never use a Russian-language source.** A book, article, site, or recording counts as Russian when its title, notes, or commentary are in Russian, even when it holds a Ukrainian text. Retell Russian-only documents through a Ukrainian study; never quote them in Russian.
- **Soviet-era Ukrainian editions:** use recorded primary text only; never use Soviet commentary.
- **Dictionaries (`sources` MCP):** VESUM (`verify_word`, `verify_lemma`) and ULIF (`query_ulif_records`, `verify_stress`) prevail for forms and stress; use СУМ-20 (`query_sum20`) only for gaps, then ВТС (`search_slovnyk_me`) cited by name. **Never use СУМ-11.** Check Russianism suspicions in Antonenko-Davydovych (`search_style_guide` and `search_text` with `source_file='antonenko-davydovych-yak-my-hovorymo'`), `query_r2u`, and `search_ua_gec_errors`.
- **Biographies and history:** scholarly encyclopedias (ЕІУ, ЕСУ), letters, chronicles, and Ukrainian scholarship first; Wikipedia only with a recorded reason. Save cited web pages and SHA-256 hashes beside `sources.md` in `plans/<bio|history>-drafts/<slug>-sources/`. **A life without enough reliable primary or Ukrainian material to tell a grounded story without guessing stays out** — stop and report the gap.
- **A1 sound:** **Anna Ohoiko's** free recordings first (`ukrainianlessons.com`, credited by name), then **Wikimedia Commons** (credited with file and free-licence links), then **our own computer voice** (see [Computer Voice](../runbooks/computer-voice.md)). Never use unconsented voices.

## What a writer never does

- **Never invent facts, sources, citations, stresses, or recordings.** Stop and report gaps.
- **Never open multiple PRs for one page.** One branch and one PR carry a page from first source to publication; never rebase or rewrite earlier commits on a shared page branch (use `git merge origin/main`).
- **Never edit outside your owned paths** or commit to `main`. Work only in your dispatch worktree; keep screenshots and scratch files in `$LU_TASK_SCRATCH`, never in Git.
- **Never show internal process to readers:** no model names, claim numbers, production notes, or unchecked markers in public page text.
- **Never skip standing rules:** handwriting from A1 lesson 1 is a full, required part (never optional); A1 lessons never show untaught letters in print; a transcript-only model never counts as an audio listener; every page passes a **Gemini Neon teacher reading** before the review of record.
- **Never review your own work**, arm auto-merge, push to `main`, or commit from a third model family onto a branch that already has commits from two families (one family must stay clean for independent review).

## Where the two runbooks are

| Your order | Runbook |
| --- | --- |
| Build or advance a new A1 lesson, biography, or history lesson | [New Page Runbook](../runbooks/new-page.md) |
| Fix a fault or reader report on an already-public page | [Repair a Public Page Runbook](../runbooks/repair-page.md) |

Search other docs with `.venv/bin/python -m lu_machinery.docs.find "<query>"`. In a dispatch worktree without `.venv`, run `scripts/pre_commit/project_python.sh` for `scripts.*` commands and `"$LU_PYTHON"` for `lu_machinery.*` commands.

## Whom to ask

- **Missing material, scope, extra paths, shared-file faults, plan doubts, or blockers:** message your coordinator (usually `claude-cto` or the stream driver) via Fleet Comms:
  ```bash
  printf '%s\n' "question: <decision, options, recommendation>; reply to: $LEARN_UKRAINIAN_DISPATCH_TASK_ID" |
    "$LU_PYTHON" -I -m lu_machinery.fleet_comms channel publish cto - \
      --sender "$LEARN_UKRAINIAN_DISPATCH_TASK_ID" --source cto --recipient claude-cto \
      --kind question --idempotency-key "ask-$LEARN_UKRAINIAN_DISPATCH_TASK_ID-1"
  ```
- **Policy, plan changes, or owner-read approval:** escalate through your coordinator; never merge without recorded gates.
