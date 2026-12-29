---
doc_type: runbook
status: active
lifecycle: active
owner: infra-harness
last_verified: 2026-12-25
review_in_days: 60
blind_trial_verified: 2026-12-25
verified_against:
  - plans/workflow/a1.json
  - scripts/a1_course/check.py
  - scripts/a1_course/vowels.py
  - scripts/review/teacher_read.py
  - site/scripts/source-check.mjs
  - docs/runbooks/new-page.md
---

# Repair a Public Page Runbook

Read [Writer Onboarding](../onboarding/writer.md) first.

## When to use

When someone reports a fault on a public A1 lesson, life or history lesson: a wrong sound, stress, fact, link or
picture, or a letter that was not taught yet. For the sound of the Word Atlas, see
[Pronunciation Audio](pronunciation-audio.md). For a page that is not public yet, use [New page](new-page.md).

## Steps

### 1. See the fault yourself

Change nothing until you have found it. If the report does not say which word, sentence or picture, ask the coordinator for the
reader's own words.

| Page | Where to look |
| --- | --- |
| A1 lesson | `site/src/data/a1/lessons/lesson-NN/lesson.ts`, the recordings in `site/public/audio/a1/lesson-NN/`, and `plans/a1-course/lessons/lesson-NN/receipt.json` |
| Life | `site/src/data/bio/entries/<slug>/entry.json` and the source that the sentence names |
| History lesson | `site/src/data/history/lessons/<slug>/lesson.json` and the source that the sentence names |

**A sound:** a transcript does not tell you how it sounds. Make a list with one recording on a line, with tabs between the
file, the word with its stress mark, the speaker and the source address. Keep the list in
`$LU_TASK_SCRATCH` and give each file with its full path. Then let the sound check listen:

```bash
.venv/bin/python -m scripts.a1_course.vowels <list.tsv> --page "$LU_TASK_SCRATCH/doubts.html"
```

`good` does not prove the reader wrong, because the check does not hear an unnatural tune or a strange voice. Ask the
coordinator for a person who listens.

**If the report is mistaken,** change nothing and send the coordinator the proof.

**If the report is right,** that alone does not permit the change. A change to an accepted page needs the operator's
decision. A decision already given counts: now this is
[#14751](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14751) for the 57 pages on the
news list. Without a decision, change nothing and send the coordinator the proof. If you do not know whether the page is
accepted, ask the coordinator.

**If the page is technically broken** (a dead button, a page that does not load), the lead of the area may repair it at
once and reports it. If you are not the lead, tell the coordinator.

### 2. Repair it in one pull request

- Link the decision in the pull request. For a technically broken page, say what was broken.
- Repair the fault everywhere it stands: text, notes, word cards, timeline, map, captions, exercises and news. Change nothing else.
- **A sound:** try the sources in the order that step `sound` of [`a1.json`](../../plans/workflow/a1.json) gives, and check each
  candidate with the command above. The computer voice [is not ready for lessons](new-page.md#steps-an-a1-lesson). Put
  the new file in place, remove the old one, and correct the address in `recordings` of `lesson.ts` and the credit on the page.
- **A life** keeps its date and its place in the series.
- **A history lesson:** add the old and the new words to `site/tests/unit/history-corrections/<slug>.json`. The tests compare
  the page with the approved one and accept only the corrections in that file.

### 3. Repeat what the repair made old

| You changed | Repeat |
| --- | --- |
| A1: only a recording | [Build and check](new-page.md#steps-an-a1-lesson) as for a new lesson, then every step in `redo.invalidates` of `sound` in `a1.json`, in order. The text is the same, but the old readings no longer count |
| A1: text, stress, handwriting or an exercise | Build and check, then every step in `redo.invalidates` of `write` |
| Life or history: words anywhere on the page, also the name of a place, a label on the map or the address of a source | [Dictionary Check](language-checks.md), then [the changed sentences against their source](../bio-epic/source-check.md#when-you-change-a-sentence-on-a-public-page), [teacher reading](new-page.md#teacher-reading), review of record |
| Life or history: only a stress mark, a picture size or the position of a marker on the map | Dictionary Check for a stress mark, then review of record. Run `teacher_read check`: if it says that the learner text changed, also the teacher reading |

The checks of the lesson itself must pass at once. `teacher_read check` stays red until the last of these steps has its record.
To print the steps after a changed recording:

```bash
jq -r '.steps[] | select(.id == "sound") | .redo.invalidates[]' plans/workflow/a1.json
```

**Pages from before the teacher check** are listed in `plans/teacher-reads/before-check.json`. When the learner text or a
recording changes, the page leaves the list (`teacher_read record` takes it out) and needs a full record. For an A1
lesson that means every required step in `a1.json`, not only the repeated ones.

### 4. Land it and look

Follow [Publication](new-page.md#publication) from step 2. On the public page, look at the repaired place itself: play
the sound, open the link, read the sentence.

## Proof of each step

| Step | Proof |
| --- | --- |
| The fault is real, or not | In the pull request or your report: the passage, the dictionary answer or the output of the sound check |
| A1 checks | The renewed `receipt.json` of the lesson |
| Life or history checks | The renewed `site/src/data/language-checks/<page>.json` and `site/src/data/source-checks/<page>.json` |
| Everything after that | The same as for a [new page](new-page.md#proof-of-each-step) |

## When a step fails

- **No good recording or source exists:** tell the coordinator what you tried. Do not leave the fault in silently.
- **The fault stands on other pages or in a shared file:** repair only your page and tell the coordinator about the rest.
- **A check refuses an old page:** never add a page to `before-check.json` or to `WAITING` in `scripts/a1_course/check.py`.
- Everything else: [New page](new-page.md#when-a-step-fails).

## Who decides

- **You:** whether the report is right, with proof. That does not permit the change.
- **The operator:** every change to an accepted page. A decision already given counts, as in
  [step 1](#1-see-the-fault-yourself). A reviewed fix is then published without a second approval.
- **The lead of the area:** the repair of a page that is technically broken, at once and with a report.
- **The coordinator:** whether a page is taken down until it is repaired.

For everything else, see [New page](new-page.md#who-decides). The repairs that you decide there are those on a page that is
not public yet.
