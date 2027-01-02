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
  - plans/workflow/life.json
  - plans/workflow/history.json
  - plans/a1-course/README.md
  - scripts/a1_course/check.py
  - scripts/a1_course/sound.py
  - scripts/review/teacher_read.py
  - site/src/trail-post/bio/build-fixture.mjs
  - site/src/trail-post/history/build-fixture.ts
  - docs/runbooks/one-page-one-pull-request.md
---

# New Page Runbook

Read [Writer Onboarding](../onboarding/writer.md). For an existing page use [Repair a public page](repair-page.md).
Confirm the page, stage and paths in your order. Push that stage and report to the coordinator.

## Steps: an A1 lesson

[`plans/workflow/a1.json`](../../plans/workflow/a1.json) holds the steps, their order, who does each and its proof. The
[A1 course guide](../../plans/a1-course/README.md) says how to do them. The table of steps belongs here:

<!-- BEGIN GENERATED: workflow-steps src="plans/workflow/a1.json" -->
<!-- END GENERATED: workflow-steps -->

Leave the table empty until it can be generated. Print it with
`jq -r '.steps[] | "\(.id) (\(.redo.role)): \(.title)"' plans/workflow/a1.json`.

- **On `main` no lesson is hidden.** Every `site/src/data/a1/lessons/lesson-NN/lesson.ts` there is a public page. Until the
  lesson is finished it stays in its held pull request, and CI stays red: `teacher_read check` names each step that
  has no record yet.
- **The computer voice is not ready for lessons.** The lesson check accepts only recordings by Anna Ohoiko and from
  Wikimedia Commons ([Computer Voice](computer-voice.md), section 1). If neither has the word, ask the coordinator.

The `teaches` column in [lessons.tsv](../../plans/a1-course/lessons.tsv) selects the
[checks and teacher questions](../../plans/a1-course/README.md#what-is-checked-in-each-lesson).
Ask the coordinator about a mismatch. Put the main text in one section with ID `main-text` for the word count.
Build lesson N (`NN` has two digits), then follow [Teacher reading](#teacher-reading) and [Publication](#publication).

```bash
npm --prefix site run build:shell
.venv/bin/python -m scripts.a1_course.check N --receipts --page "$LU_TASK_SCRATCH/doubts.html"
.venv/bin/python -m scripts.review.teacher_read check-a1 N
(cd site && ./node_modules/.bin/playwright test e2e/a1-lessons.spec.ts)
```

## New lives

Use [one held pull request](one-page-one-pull-request.md) and [the six steps](../../plans/workflow/life.json).
The coordinator marks the chosen [source collection](../best-practices/story-sources.md) before writing.
The author and every reader get the same short sheet about the reader; after it each gets his own job.
Fill in and send only the assigned [`@@` block](../bio-epic/new-way-orders.md). Keep private text outside Git.

1. **Draft.** The writer uses prompt v3, given by the coordinator, and writes from the collection in
   `plans/bio-drafts/<slug>/draft.md`.
2. **Letter and rework.** Give Gemini Neon the first block, the private teacher text at the marked place
   and the whole story. Give the same writer the free letter, the fifth block, the page and the collection.
   In `changes.md`, put the public letter under `## Gemini Neon` and the revised story under `## Rework`.
   Put the text and announcement into `entry.json` while the page is hidden.
3. **Words.** Run `.venv/bin/python -m scripts.story_checks bio/<slug> --receipts`.
   Keep the [dictionary record](language-checks.md) and give the writer any doubts for step 5.
4. **Sources.** [Two readers from different companies](../bio-epic/source-check.md) independently compare
   every sentence and entry with the collection, the Sources corpus and the main reference for the period.
   Use the translated chronicle for medieval lives and the encyclopedia and academic edition for others.
   Open the original page for disputed dates, identities, numbers and quotations. Keep findings out of the story.
   Before repair, the collector adds each missing passage a reader finds to the collection as a new numbered statement.
5. **One repair.** Give the writer both reports, the word list and block six. Correct each fact wherever it occurs.
   Refresh the word record for changed text. Have one reader compare only the passages the program lists, using
   block three. Save the decisions in the source record. If anything remains open, hold the page.
6. **Whole page and publication.** Finish the pictures and links and [build the page](#build-a-hidden-page).
   Give one fresh reader the whole page once, including phone pictures. Read as a learner across the story,
   captions, map, cards and questions. Use the commands below. Hold any unresolved finding for the coordinator.
   Set `published` to true and include the person in `series.json`. Follow
   [publication on the same branch](one-page-one-pull-request.md#publication).

Set `LU_TEACHER_TUTOR_PATH` to the input used for the letter. The program binds its digest but sends the fresh
reader only block four, the page and its pictures. Use a reader who has never seen the page.
Keep the one JSON answer unchanged. Supply the actual UTC times in order, including when repair finished
if no changes were needed. The last time is the fresh reading. Use catalogue model IDs. The example assumes a clean answer.

```bash
.venv/bin/python -m scripts.review.teacher_read prepare "$page" --dist "$dist" --out-dir "$LU_TASK_SCRATCH/read"
.venv/bin/python -m scripts.review.teacher_read record "$page" --dist "$dist" --writer "$writer" --model "$reader" \
  --read-fingerprint "$fingerprint" --response-file "$answer" --could 0 \
  --step-ts draft="$draft" --step-ts rework="$rework" --step-ts language_check="$words" \
  --step-ts source_check="$sources" --step-ts repair="$repair" --step-ts teacher_read="$whole"
```

The program copies the writer into the editor field. Leave the final verdict and its time to the publisher,
which checks the exact commit. After deployment the coordinator looks at the public page.

## History lessons

Follow [history.json](../../plans/workflow/history.json) on [one branch](one-page-one-pull-request.md).
Use [the history guide](../bio-epic/how-history-and-biographies-were-made.md#how-one-history-lesson-is-made)
and [the import instructions](../../site/src/trail-post/history/README.md).
Include the announcement with the hidden page. Follow the [dictionary](language-checks.md),
[source](../bio-epic/source-check.md), [teacher](#teacher-reading) and [publication](#publication) instructions.

## Build a hidden page

A normal build omits hidden pages. The fixture prints the test folder. Set `dist` to that folder.

```bash
(cd site && node src/trail-post/bio/build-fixture.mjs)      # lives
(cd site && node src/trail-post/history/build-fixture.ts)   # history lessons
```

For the build only, put `entry.json`’s `person` in `series.json`’s `order`. Commit it at publication.

## Teacher reading

For A1 and history. For a new life use [the whole-page reading](#new-lives).

Gemini Neon reads the finished page as a teacher. When Neon wrote or edited the page, `claude-opus-5-6` gives all its
teacher readings instead, with the same tutor text and the same briefs
([decision](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14800#issuecomment-8111687284)). Opus must
not have written, edited or committed the page. `changes.md` (A1: `edit-notes.md`) must then name both on lines of their
own, `Writer: <model>` and `Editor: <model>`. Below, "Neon" means whichever of the two reads. The teacher may also give the
final review, but only in a separate session. `<page>` is `a1/lesson-NN` or `hist/<slug>`. `prepare`
and `record` need the private tutor text: set `LU_TEACHER_TUTOR_PATH` or add `--tutor <file>`. If you have neither, ask the
coordinator. The text never goes into the repository. CI checks the digest in `docs/workflow/tutor.sha256`.
When the tutor text changes, the CTO updates that digest and gives the reason in the same change.
Repeat the reading if the tutor changes. A changed plan, including a change to shared course tables,
requires a reading with the current packet. Step 4 explains how to keep the first reading after repairs.
Pages still on the pre-check list keep their exemption while unchanged.
Use the page's checked-in plan for publication. An experimental plan passed with `--plan` must produce the
same reading packet before you can publish.

1. **Prepare.** This prints the fingerprint of the page text and writes a brief for each part and one for the whole page. Add
   `--dist <dist>` for a hidden page:

   ```bash
   .venv/bin/python -m scripts.review.teacher_read prepare <page> --out-dir "$LU_TASK_SCRATCH/read" --parts
   ```

2. **Read.** The coordinator gives the briefs to Gemini Neon, which changes no files. For an A1 lesson only the briefs of
   the parts are used, not the one for the whole page.
3. **Settle every `MUST`,** a point that is wrong or misleads a learner. Repair it, or decline it with proof; if Neon does not
   accept the proof, ask the coordinator. `COULD` is a matter of taste, and you choose. After a repair, build and prepare
   again, and Neon reads what changed, until nothing wrong is left. Tell the coordinator about each doubt on the plan and
   each question for the owner, and keep them for the record. In A1 `edit-notes.md`, every line that names the
   owner and asks for something is open until it ends with `settled: <answer>`; with no question, write
   `Questions for the owner: none`.
4. **Record** the reading, with the fingerprint of the text that was read last and the real times in UTC
   (`YYYY-MM-DDTHH:MM:SSZ`):

   ```bash
   .venv/bin/python -m scripts.review.teacher_read record <page> --model gemini-4-neon-high \
     --read-fingerprint <fingerprint> --response-file <answer.txt> --must-file <must.json> --could <number> \
     --recorded-at <first reading> --step-ts teacher_reread=<last reading>
   ```

   Save each public answer verbatim on one line of `answer.txt`, in order, including for entrances.
   Keep the first answers when adding a rereading. Each answer repeats the fingerprint, plan and tutor
   digests and lists `place`, `issue` and exact `quote` for each point in `must`. Use `[]` for no points.
   Keep private text, prompts and transcripts out of Git.

   After repairs, give `--before-fingerprint <original>` and `--before-text <read-….json>` for each repaired
   version from the snapshots in scratch. If the first plan differed, supply its exact public packet with
   `--before-plan <first-reading-dir>/plan.md`. Keep those answers together at the start. Never supply the
   tutor as a plan. Repeat a reading if the packet is missing or changed. Every answer needs the current
   tutor, every rereading needs the current plan and the last answer must match the current page.

   The program checks whole quotes first, then excerpts joined by ` / `, `...` or `…`. All must occur in the
   original. At least one must disappear or occur less often. Counts allow another occurrence to remain.
   If a quote must stay, put the newly visible explanation in `added`. It can open on a press. A declined
   point must still quote this version. In `must.json`, keep the same order and supply `place`, `issue`,
   `status` (`repaired` or `declined`) and `proof`. Use `--about-plan "<doubt>"` for each doubt and follow
   the [A1 guide](../../plans/a1-course/README.md#how-a-lesson-is-made) for open questions.
   Supply every option each time because the command replaces the record.

**The record of an A1 or history lesson also needs the time of every other required step,** one `--step-ts <step>=<time>` for each. For the writing steps (`sources`, `scenes`, `draft`, `fact_check`, `edit`, `additions`, `render`, `hidden_page`), use the time of the commit that first held the file; equal times are right. In A1
the `sound` time comes from the receipt. If a repair repeated the dictionary or
the source check, give the time of the repeated check. `teacher_read` keeps the time of the first reading.
Add `final_read` (when the final review ended) and `publish` (when you freeze the page for landing) at the end. That
commit moves the head, so the old approval and the old CI run no longer count. The reviewer of record confirms the new head, and CI runs again.

Also add `--writer <model> --editor <model> --reviewer <model>` and the full GitHub comment link
`--final-read-url <link>`, for A1 lessons `--ukrainian-check-url <link>` too. Use a comment of its own for each, on this PR or its page ticket. Each holds the reviewer's own answer word for word. The automatic "Cross-family review" comment does not count. A line `Authored by: <model>` or `Reviewer model: <model>` may name only the reviewer. Each starts with
these lines in this form and nothing before or between them; what stands below is never read as a verdict:

```text
<model> in <harness>, <Ukrainian check | final reading>
Step: <ukrainian_check | final_read>
Page: <page>
Fingerprint: <fingerprint>
Sound run: <run_id> <sound_sha256>
VERDICT: APPROVED
```

`Sound run` stands only in the final reading of an A1 lesson. A comment on several pages repeats `Page` and `Fingerprint`.
If you repair a MUST after the Ukrainian check, that verdict may name the earlier fingerprint. The check may also follow the
repairs: then it must approve the repaired text, and it still precedes the final reading.
The final review must name the current one. The model in its title is exactly the recorded reviewer, with or without the
effort; the Ukrainian check is by any model of the catalogue but the writer. The repairs always follow the first reading. Use each comment's GitHub creation time for its step. CI opens both links.
Use exact catalogue IDs. The reviewer must be active for Ukrainian review and from a different family than
both writer and editor. Each checking, repair, publication or owner-reading step must be later than its prerequisites, even within the same minute.
When no reading of an A1 lesson raised a `MUST` and all were for the current text, that first reading counts as
`teacher_reread`: `teacher_repairs` and `teacher_reread` may be omitted (or kept at their real times, not earlier than
`teacher_read` and before `final_read`), and `ukrainian_check` may precede `teacher_read`. Before ordering a reading or
closing step, check whether it is needed, already settled for this digest, or ordered too early:

```bash
.venv/bin/python -m scripts.review.teacher_read check-step <page> --step <step>
```

The command returns `0` for `run` or `skip` and `1` for `wait` (missing prerequisites).

For A1 recordings, run `.venv/bin/python -m scripts.a1_course.check N --receipts` in the recording environment.
The run may come before, between or after the readings of the text, once the final text and the final files exist. It counts
while each recording on the page has the file and the text of the run. The final reading plays the recordings, so it follows the run.
The English edit may end beside the sound run, the first teacher reading and the Ukrainian check; the repairs and the last
reading follow it. The automatic checks run again with each build. `auto_checks` is the time of their last run, after the edit
and before `publish`; it may be later than the final reading. Give only times that happened. The last reading, the final verdict
and the sound run must be for the finished text and files, and among the readings the final one comes last.
The reviewer checks the run against the receipt and adds a line `Sound run: <run_id> <sound_sha256>` to the
final verdict. Copy the values from the new receipt. A person who settles a doubt sets `"listened": true` and
records their name in `"listener"` on each recording. Renew the receipt after listening. A wrong recording
must be replaced. The check compares all near pairs in an exercise, even across questions with different options.

## Existing lives and history lessons

Follow [Repair a public page](repair-page.md). Keep the original `required_since` dates.
Before 26 December 2026 a reading alone suffices. Dictionary and source records still apply.
A whole comparison needs the page, matching sentence IDs and over half the page still standing.
See [how changes are counted](../bio-epic/source-check.md#when-you-change-a-sentence-on-a-public-page).
For history after a larger rewrite, use `source:order -- <page> --all` for both readers.

For a link target alone, keep the edition and proofs. Update the index digest and date and append
`date`, `before_sha256`, `after_sha256` and `links` (old, new and reason) to `plans/link-repairs/<page>.json`
with schema `link-repairs.v1`. The net changes must pair addresses one to one with no overlapping ends.
Ambiguous changes need comparison. An HTML address containing `&amp;` needs a new edition.

For judged mistakes on a life in `before-check.json`, change only the listed sentences. Append the receipt to
`plans/text-repairs/bio/<slug>.json` as in the publisher guide. Update the index digest and date,
the waiting fingerprint from `teacher_read fingerprint bio/<slug>` and the extra dictionary receipt with
`story_checks bio/<slug> --receipts`. Commit those five files together. Keep the edition and old records.

A change to either picture size or the announcement needs a current reading. For history and A1 keep
the plan and notes specific to the lesson. The packet binds the full plan and fact check by digest.

## Publication

For a new life use [publication on the same branch](one-page-one-pull-request.md#publication).

1. **Switch on the history lesson** with `published` true in `lesson.json` before review. A1 has no switch.
   A page merged while hidden or hidden again needs one publication PR. Its `final_read` must come after
   the last text change on `main` and appear on the PR or name it by number. Earlier readings of unchanged
   text still count. Hiding ends the pre-check exemption. Set `whats_new.published` to publication time.
   Repeat text checks for any change including the announcement.
2. **Get the review of record** on the pushed head with the `review-loop` skill and `--review-profile ukrainian`. The reviewer
   comes from a model family that has no commit on the branch.
3. **Resolve open points.** Give each changed page, even a receipt or notes change, a ticket naming its slug.
   Put each reference, including parent epics, on its own PR line with `Refs #9` or the appropriate number.
   [Collect threads](../../plans/a1-course/README.md#how-a-lesson-is-made), include PR `number` and `files`, then
   run `.venv/bin/python -m scripts.review.teacher_read check-conditions --pr-json "$out/pr.json" --linked-issues`.
   Use `MUST: resolved` in place of each settled heading or line, or `MUST: none` for a clean report.
   Open points block the queue. After a fresh `build:shell` run
   `.venv/bin/python -m scripts.review.teacher_read check --verify-github-comments --pull-request <number>`.
4. **Land** with the `full-send` skill, when the approval and green CI are on the same head. Take off `[hold]` and the `hold`
   label first.
5. **Look at the public page** when the site is deployed, and record it:

   ```bash
   .venv/bin/python -m scripts.review.teacher_read record-live <page> --url https://learn-ukrainian.github.io/<page>/
   ```

   The page's pull request is merged by then. The coordinator puts this record into a following one.

6. **Owner reading of an A1 lesson.** The owner reads the lesson after it goes public. Only the owner can
   attest to that reading, using a comment with `Approved <page> <fingerprint>.` for the published text.
   Record the link to that comment. The owner has already read lesson 1. Keep its receipt unchanged
   until a new edition of that lesson goes public.

   ```bash
   .venv/bin/python -m scripts.review.teacher_read record-owner <page> --approved-by owner --source <full GitHub comment URL>
   ```

## Proof of each step

See `proof` in [A1](../../plans/workflow/a1.json), [lives](../../plans/workflow/life.json) or
[history](../../plans/workflow/history.json). On a life, `repair.proof.path` holds the comparisons.
The additional paths keep the collection and any older files with the edition. Never request those older files.
Readings are in `plans/teacher-reads/<page>.json`, with A1 owner readings in `owner-reads/` and A1 and
history deployment records in `live-checks/` below it. The merged head needs approval and green CI.

## When a step fails

- **Too little reliable material for a life:** stop. The life stays out. Report what is missing.
- **A recording is `Wrong`:** take another one. **`Doubtful`:** a person must listen. Send the coordinator the page
  `doubts.html`, and never set `"listened": true` yourself.
- **The text changed after a check:** the later checks no longer count. Repeat the steps in `redo.invalidates` of the
  step that changed the text, once and in the order of the file. In a life or history lesson only the changed sentences are compared again.
- **`teacher_read check` names another page or a shared file:** do not repair it. Tell the coordinator.

## Who decides

You handle the text, exercises and repairs in your paths. The A1 or history teacher identifies difficulties
for learners and leaves recordings to the sound check. The reviewer judges this version. The coordinator
sets the order, assigns paths, settles doubts and handles publication. The owner decides plan changes,
the owner reading and standing rules.
