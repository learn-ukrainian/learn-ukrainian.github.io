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

Read [Writer Onboarding](../onboarding/writer.md) first.

## When to use

For a new A1 lesson (`a1/lesson-NN`), life (`bio/<slug>`) or history lesson (`hist/<slug>`), from the first source to the
look at the public page. For a page that is already public, use [Repair a public page](repair-page.md).

Your order names the page, one stage and your paths. If one of them is missing, ask before you begin, also when the order just
says "write the life of X". Do that one stage, push it and report to the coordinator, who starts the next one.

## Steps: an A1 lesson

[`plans/workflow/a1.json`](../../plans/workflow/a1.json) holds the steps, their order, who does each and its proof. The
[A1 course guide](../../plans/a1-course/README.md) says how to do them. The table of steps belongs here:

<!-- BEGIN GENERATED: workflow-steps src="plans/workflow/a1.json" -->
<!-- END GENERATED: workflow-steps -->

It stays empty until our tools can write it from the file. Do not fill it in by hand. Print the steps instead:

```bash
jq -r '.steps[] | "\(.id) (\(.redo.role)): \(.title)"' plans/workflow/a1.json
```

What the guide does not tell you:

- **On `main` no lesson is hidden.** Every `site/src/data/a1/lessons/lesson-NN/lesson.ts` there is a public page. Until the
  lesson is finished it stays in its held pull request, and CI stays red: `teacher_read check` names each step that
  has no record yet.
- **The computer voice is not ready for lessons.** The lesson check accepts only recordings by Anna Ohoiko and from
  Wikimedia Commons ([Computer Voice](computer-voice.md), section 1). If neither has the word, ask the coordinator.

Before you build, make sure of two things. Without them the checks below refuse the lesson:

- The column `teaches` of [`lessons.tsv`](../../plans/a1-course/lessons.tsv) says what the lesson teaches. It selects the
  checks and the teacher's questions ([what each kind needs](../../plans/a1-course/README.md#what-is-checked-in-each-lesson)).
  If it does not fit your lesson, ask the coordinator.
- The main text stands in one section with the ID `main-text`. The check counts its words.

Build and check lesson N (`NN` has two digits):

```bash
npm --prefix site run build:shell
.venv/bin/python -m scripts.a1_course.check N --receipts --page "$LU_TASK_SCRATCH/doubts.html"
.venv/bin/python -m scripts.review.teacher_read check-a1 N
(cd site && ./node_modules/.bin/playwright test e2e/a1-lessons.spec.ts)
```

Then follow [Teacher reading](#teacher-reading) and [Publication](#publication).

## Steps: a life or a history lesson

[`life.json`](../../plans/workflow/life.json) and [`history.json`](../../plans/workflow/history.json) hold the steps, their
order, who does each and its proof. [One Page, One Pull Request](one-page-one-pull-request.md) prints them and says who holds
the branch. For your step, open:

| Step | Instructions |
| --- | --- |
| `sources` | [How One Biography Is Made](../bio-epic/how-history-and-biographies-were-made.md#how-one-biography-is-made), step 1, and the [source rules](../best-practices/story-sources.md) |
| `scenes` to `fact_check` | [Order for the first writer](../bio-epic/orders-first-writer.md) |
| `edit` to `language_check` | [Order for the second writer](../bio-epic/orders-second-writer.md) and [Dictionary Check](language-checks.md). Write the announcement `whats_new` now: all later checks read it too |
| `source_check` | [Every Statement Against Its Source](../bio-epic/source-check.md) |
| `teacher_read` to `teacher_reread` | [Teacher reading](#teacher-reading) |
| `final_read` to `live_check` | [Publication](#publication) |

A history lesson has other sources, another size and another way into the site:
[How One History Lesson Is Made](../bio-epic/how-history-and-biographies-were-made.md#how-one-history-lesson-is-made) and
[History lessons on the site](../../site/src/trail-post/history/README.md).

**To see a hidden page,** build a test copy of the section. No normal build shows it. The command prints the folder of the
built copy, `<dist>`:

```bash
(cd site && node src/trail-post/bio/build-fixture.mjs)      # lives
(cd site && node src/trail-post/history/build-fixture.ts)   # history lessons
```

The copy of the lives needs the number `person` of `entry.json` in `order` of `site/src/data/bio/series.json`. Add it for
the build, and do not commit it before publication.

## Teacher reading

The teacher must come from a different model family than both the writer and the editor.
Gemini Neon normally reads the finished page. When any Google model wrote or edited it, `claude-opus-5-6` gives all its
teacher readings instead, with the same tutor text and the same briefs
([decision](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14800#issuecomment-8111687284)). Opus must
not have written, edited or committed the page. `changes.md` (A1: `edit-notes.md`) must then name both on lines of their
own, `Writer: <model>` and `Editor: <model>`. Below, "Neon" means whichever of the two reads. The teacher may also give the
final review, but only in a separate session. `<page>` is `a1/lesson-NN`, `bio/<slug>` or `hist/<slug>`. `prepare`
and `record` need the private tutor text: set `LU_TEACHER_TUTOR_PATH` or add `--tutor <file>`. If you have neither, ask the
coordinator. The text never goes into the repository. CI checks the digest in `docs/workflow/tutor.sha256`.
When the tutor text changes, the CTO updates that digest and gives the reason in the same change.
Repeat the reading if the tutor changes. A changed plan, including a change to shared course tables,
requires a reading with the current packet. Step 4 explains how to keep the first reading after repairs.
Pages still on the pre-check list keep their exemption while unchanged.
Use the page's checked-in plan for publication. An experimental plan passed with `--plan` must produce the
same reading packet before you can publish.

**When one reading is enough.** For a life or history lesson, the publisher still requires a second reading,
so order and record it before `final_read` even if `check-step` says `skip`. Use the rule below for these pages only when
`.venv/bin/python -I -m lu_machinery.ops.page_proof --page bio/<slug>` (or `hist/<slug>`) no longer reports
`teacher_reread` missing for a single clean run.

For an A1 lesson, a life or a history lesson, the first teacher reading also counts
as the rereading if the assigned teacher read the whole page, every part has an answer for the current text,
no answer raised a `MUST` and the text has stayed the same. Keep the first reading and its time. You may omit
`teacher_repairs` and `teacher_reread`. The independent final review still follows the teacher reading.
Leaving a `COULD` aside changes nothing. If you take one up, prepare the revised page and have the same teacher
reread the changed passages. Keep both answers and record the repair and rereading times. The record identifies
the two page versions but does not show which passages the teacher reread.

1. **Prepare.** This prints the fingerprint of the page text and writes a brief for each part and one for the whole page. Add
   `--dist <dist>` for a hidden page:

   ```bash
   .venv/bin/python -m scripts.review.teacher_read prepare <page> --out-dir "$LU_TASK_SCRATCH/read" --parts
   ```

2. **Read.** The coordinator gives the briefs to Gemini Neon, which changes no files. For an A1 lesson only the briefs of
   the parts are used, not the one for the whole page. Before counting a first reading, match the answers to
   the whole-page brief or to every part that `prepare` produced. The answer alone cannot show whether the teacher read
   the whole page, one part or only the changes.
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
     --recorded-at <first reading>
   ```

   Keep Neon's public answers in `answer.txt` for every page, including entrances, lives and history lessons.
   Copy each part's JSON answer on its own line in reading order. Keep the original lines when adding a rereading.
   Each answer repeats the page fingerprint and the plan and tutor digests from its brief. Its `must` list contains
   one object per point with `place`, `issue` and `quote` (the exact passage to fix). An empty list means no points.
   After a repair, supply `--before-fingerprint <original>`. When a second reading is needed, add
   `--step-ts teacher_repairs=<settled>` and `--step-ts teacher_reread=<last reading>`. Every answer must use the current tutor.
   If the first reading used a different plan, add `--before-plan <first-reading-dir>/plan.md` and keep
   all lines of the first reading together at the start. Each must have the original fingerprint and
   match the exact digest of this **public** packet, which the command saves in the record. Include the
   first snapshot with `--before-text`. Every rereading must use the current plan. If the original packet
   is missing or changed, repeat the reading. Never supply the tutor file as a plan.
   For each version with a repair, add `--before-text <read-….json>` using the file that `prepare` saved in
   the reading directory. Keep these snapshots in scratch. The command checks each quote against the original.
   A quote is checked as a whole first. When a reader joins excerpts with ` / `, `...` or `…`, every excerpt
   must occur in the original snapshot and at least one must disappear or occur less often after repair.
   The last answer must match the current page. The quote of a point that you decline on this version must be there.
   A repair can leave another occurrence of the phrase or move the correct option marker. The record keeps
   counts from the original so the check can compare it again.
   When the quoted text must stay, such as a line of an old source that needs a gloss, give the exact words you added as
   `added` in the object of the point. A learner must see them on the built page now, or open them with a press on the word,
   and they may not have stood on the page that was read.
   The answer goes into the public record. Never include the private tutor text, prompts or a private transcript.
   In the same order, put one object per point in `must.json` with `place`, `issue`, `status` (`repaired` or `declined`) and `proof`.
   Add `--about-plan "<doubt>"` for each doubt on the plan. For an open question about lesson content, follow the
   [A1 course guide](../../plans/a1-course/README.md#how-a-lesson-is-made). Each run writes the whole record again, so give every option again.

**The record of a new page also needs the time of every other required step,** one `--step-ts <step>=<time>` for each. For the writing steps (`sources`, `scenes`, `draft`, `fact_check`, `edit`, `additions`, `render`, `hidden_page`), use the time of the commit that first held the file; equal times are right. In A1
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
On an unchanged A1 lesson with no `MUST`, `ukrainian_check` may precede `teacher_read`. Before ordering a reading or
closing step, check whether it is needed, already settled for this digest, or ordered too early:

```bash
.venv/bin/python -m scripts.review.teacher_read check-step <page> --step <step>
```

The command returns `0` for `run` or `skip` and `1` for `wait` (missing prerequisites).

For A1 recordings, run `.venv/bin/python -m scripts.a1_course.check N --receipts` on the main server.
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

**The source check keeps the page and the numbers of the sentences that each checker answered** (`ids`). A whole reading counts only when
it names this page, its numbers give the text it names and more than half of the page still stands as it was read. After a larger rewrite,
let two models read the whole page again: `source:order -- <page> --all`. Whole readings from before 26 December 2026
are listed in `site/scripts/source-check.mjs` and stay valid.

**A correction of a life or history lesson** owes only the steps that were in force when the page was published
(`required_since`). For a page published before 26 December 2026 the reading alone is enough: no other times, models or links.
The dictionary and source checks have their own records and stay necessary.

**Repairing an outside link on a public page** keeps the page's version number and existing proofs when only the
target address changes (no other text, formatting or proof files change), `site/page-versions/<page>/index.json`
updates the digest and matches the repair date, and `plans/link-repairs/<page>.json` (`schema: "link-repairs.v1"`)
appends a receipt entry listing `date`, `before_sha256`, `after_sha256` and `links` (`old`, `new` and `reason`)
without changing earlier entries. The comparison record in `site/src/data/source-checks/<page>.json` stays untouched when the receipt's net address pairs are one to one and no address is both old and new; merged links (two old addresses to one new), splits, swaps and circles get no credit from the source check and need a new comparison. A sentence that was compared with both the old and the new address also needs a new comparison when only the old one is repaired, because the receipt does not say which place changed. One exception: an address written with `&amp;` in the HTML text of a life or
history lesson needs a new version of the page until the publisher supports it.

**Repairing judged mistakes in an old life** (one in `before-check.json`) keeps its version number and its old records. Change
only the listed sentences, append one entry to `plans/text-repairs/bio/<slug>.json` (its form: `publish-lesson-site.md` of the
machinery repository), give `site/page-versions/bio/<slug>/index.json` the new digest and the date of the entry, and
`before-check.json` the output of `teacher_read fingerprint bio/<slug>`. Then run `story_checks bio/<slug> --receipts`: it writes
a second record under `site/src/data/language-checks/text-repairs/`. Commit all five files in one pull request.

Prepare another reading after changing either size of a picture or the announcement on a life or history lesson.
The reader sees the scenes, course outline and unit sources when present. The packet includes the A1 plan
up to `Changes to the text` and the SHA-256 digests of the whole plan and `fact-check.md`. This binds the
reading to those files without showing earlier findings. Give each lesson its own plan and editing notes.

## Publication

The coordinator does this, or you when your order says so.

1. **Switch the page on in the pull request of the page, before the review of record.** A page that already landed hidden gets
   one small publication pull request. So does a page that was public and was hidden again. Its final review (`final_read`)
   must be newer than the last change of the text on `main` and must stand on that pull request or name it, like `#123`.
   Earlier readings of the same text stay valid. A page on the pre-check list loses its exemption when it is hidden. Set `"published": true` in `entry.json` of a life or `lesson.json` of a history lesson, and put a life into `series.json`.
   `whats_new.published` is the time the page goes public. If you change `whats_new` or
   any other text now, repeat the checks of the text first. An A1 lesson has no switch.
2. **Get the review of record** on the pushed head with the `review-loop` skill and `--review-profile ukrainian`. The reviewer
   comes from a model family that has no commit on the branch.
3. **Prove that nothing is open.** Give each ticket its own keyword in the PR body, such as `Refs #9` and
   `Refs #12` on separate lines. Collect the PR and review
   threads as in [the A1 course guide](../../plans/a1-course/README.md#how-a-lesson-is-made). Run
   `.venv/bin/python -m scripts.review.teacher_read check-conditions --pr-json "$out/pr.json" --linked-issues`
   with `number` and `files` from the PR to check page tickets and comments. Each changed page needs
   a linked ticket naming its slug in the title or body. Reference parent epics separately with `Refs`. CI reports
   open points on the pull request and refuses them in the merge queue. After resolving a point, replace its original heading or line
   with `MUST: resolved`. For a clean report write `MUST: none` on one line. On a fresh `build:shell`, run `.venv/bin/python -m scripts.review.teacher_read check --verify-github-comments --pull-request <number>`.
   A change of only the editing notes, the dictionary receipt or the source receipt needs the page ticket too.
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

| Step | Proof |
| --- | --- |
| A1 steps | The `proof` of each step in `plans/workflow/a1.json` |
| Life or history steps | The `proof` of each step in `plans/workflow/life.json` or `history.json` |
| Teacher reading | `plans/teacher-reads/<page>.json` |
| Owner reading | `plans/teacher-reads/owner-reads/<page>.json` |
| Review and landing | The recorded approval and a green CI Gate on the head that was merged |
| Look at the public page | `plans/teacher-reads/live-checks/<page>.json` |

## When a step fails

- **Too little reliable material for a life:** stop. The life stays out. Report what is missing.
- **A recording is `Wrong`:** take another one. **`Doubtful`:** a person must listen. Send the coordinator the page
  `doubts.html`, and never set `"listened": true` yourself.
- **The text changed after a check:** the later checks no longer count. Repeat the steps in `redo.invalidates` of the
  step that changed the text, once and in the order of the file. In a life or history lesson only the changed sentences are compared again.
- **`teacher_read check` names another page or a shared file:** do not repair it. Tell the coordinator.

## Who decides

- **You:** the text, the exercises and the repairs inside your paths.
- **Gemini Neon as teacher, or Opus in its place:** what a learner would stumble over. It judges no recordings.
- **The reviewer of record:** whether this exact version is good enough.
- **The coordinator:** the order of stages, more paths, doubts about the plan, and when a page goes public.
- **The owner:** changes of the plan, the owner reading and the standing rules.
