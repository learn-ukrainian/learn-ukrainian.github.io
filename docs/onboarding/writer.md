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
  - docs/runbooks/one-page-one-pull-request.md
  - scripts/pre_commit/project_python.sh
---

# Writer Onboarding

Start here before you write or repair a Ukrainian learner page. Then open the one runbook that fits your order.

| Your order | Runbook |
| --- | --- |
| Make a new A1 lesson, life or history lesson, or do one stage of it | [New page](../runbooks/new-page.md) |
| Repair a fault on a page that is already public | [Repair a public page](../runbooks/repair-page.md) |

## What we build and for whom

A free, non-commercial course and reading library for adults who learn Ukrainian:

- **A1 lessons** (`a1/lesson-NN`): for beginners, explained in English.
- **Lives** (`bio/<slug>`) and **history lessons** (`hist/<slug>`): stories in Ukrainian for B2–C1 readers.

## Which sources count

- [Story and Lesson Source Rules](../best-practices/story-sources.md) decide which books, sites, recordings and Soviet-era
  editions you may use. No Russian-language source, ever.
- Check every Ukrainian form, stress and meaning with the `sources` tools. The `verify-ukrainian` skill says which tool
  answers which question. Never use СУМ-11, and never trust your memory.
- If good sources are missing, stop and report what you looked for. Do not fill the gap.

## What a writer never does

- Invent a fact, source, quotation, stress or recording.
- Edit outside the paths your order gives you, or in the main checkout, or push to `main`.
- Open a second pull request for the same page, or rebase its shared branch
  ([One Page, One Pull Request](../runbooks/one-page-one-pull-request.md)).
- Commit to a branch where two other model families already have commits. The third family must stay free to review.
- Review your own work, or skip a step because the page looks finished.
- Show readers how the page was made: no model names, claim numbers or notes to the team.
- Commit screenshots or scratch files. They go to `$LU_TASK_SCRATCH`.

## Commands

The runbooks write `.venv/bin/python`. A dispatch worktree has no `.venv`. There, use:

- `scripts/pre_commit/project_python.sh` for `scripts.*` modules and script files;
- `"$LU_PYTHON"` for `lu_machinery.*` modules.

To find any other document: `"$LU_PYTHON" -m lu_machinery.docs.find "<words>"`.

## Whom to ask

Ask the coordinator named in your order (otherwise `claude-cto`) about missing sources, more paths, doubts about the plan,
a fault in a shared file, or anything the owner must decide. Go on with the rest while you wait.

```bash
printf '%s\n' "question: <the decision, the options, what you recommend>; reply to: $LEARN_UKRAINIAN_DISPATCH_TASK_ID" |
  "$LU_PYTHON" -I -m lu_machinery.fleet_comms channel publish cto - \
    --sender "$LEARN_UKRAINIAN_DISPATCH_TASK_ID" --source cto --recipient claude-cto \
    --kind question --idempotency-key "ask-$LEARN_UKRAINIAN_DISPATCH_TASK_ID-1"
```

Use a new number at the end of the key for each question. The `full-send` skill says how to receive the answer.
