# One Page, One Pull Request

Every new biography or history lesson uses **one branch and one pull request** from the first source pack through the
finished page to merge. Do not open separate pull requests for the source pack, the first text, and the finished page.

This stops one page from leaving three open pull requests in the queue and keeps the source pack, scene list, drafts,
checks, and page data in one reviewable history.

## Steps

The steps, their order, who does each and the file that proves it stand only in the approved workflow files:
[`life.json`](../../plans/workflow/life.json) and [`history.json`](../../plans/workflow/history.json). Print them:

```bash
jq -r '.steps[] | "\(.id) (\(.redo.role)): \(.title) → \(.proof.path // .proof.kind)"' plans/workflow/life.json   # or history.json
```

A page that was not public before 26 December 2026 needs every step marked `required_for_publish`. CI refuses the page when one is
missing. When a step changes the text, repeat the steps in its `redo.invalidates` once, in the order of the file. For a
repair after the teacher reading these are the dictionary check, the source check and the last reading. The first reading
keeps its time.

## Who holds the branch

Exactly one actor owns the branch and pull request at each step (`lu_machinery.orchestration.pr_ownership`). Between
worker runs, ownership returns to the coordinator (`claude-cto` or the assigned stream driver). The pull request stays a
held draft until the final review has approved it.

| Steps | Who holds the branch | What they do with the pull request |
| --- | --- | --- |
| `sources` | Collector | Branches from `main` and opens the one draft PR with `[hold]` and the `hold` label as soon as the **first ten claims** are written. **Pushes after each part** so a stopped run loses nothing. Keeps every excerpt to **at most 25 words** (longer passages trigger the provider's copyrighted-text filter and stop the run) |
| `scenes` to `fact_check` | First writer | Checks out the same branch (`--branch` or `pr_ownership accept`), reads the source pack from the checkout, pushes new commits and updates the same PR body with credit |
| `edit` to `language_check` | Second writer | Checks out the same branch, pushes new commits and credits every contributor. Writes the announcement `whats_new` with the hidden page (`"published": false`), so that every later check reads it too. Names the desktop and the phone picture of the page in the PR |
| `source_check` | Repair editor; the two checkers only read | Accepts ownership, commits the corrections, renews the dictionary record, has the corrected sentences compared and then commits the source-check record |
| `teacher_read` to `teacher_reread` | Page worker; Gemini Neon only reads | Commits the repairs and the reading. A text repair repeats the dictionary and the source check before the last reading |
| `final_read` and `publish` | Coordinator or briefed worker; the reviewer only reads | Sets `"published": true` and, for a life, adds the entry in `series.json` **before** the final review. After approval, green CI and zero open conditions removes `[hold]` and `hold`, marks the PR ready, lands it and runs closeout |
| `live_check` | Coordinator | Looks at the public page after deployment and records it in a following pull request |

**A page that already landed hidden** gets one small publication pull request with the switch, for a life the series entry, and a
fresh final review.

## Rules for working on the shared branch

- **Push early and often while collecting sources.** Open the draft PR with the first ten claims and push after each
  section; on 2026-12-25 a 40-minute collector run was stopped by the provider with nothing saved. Keep every quoted
  excerpt to at most 25 words so the copyrighted-text filter does not halt the run.
- **Accept ownership before writing.** Each new worker takes ownership of the open PR before pushing
  (`pr_ownership accept --pr <N> --repo learn-ukrainian/learn-ukrainian.github.io`, or a coordinator `--branch` /
  `--pr-scope` dispatch).
- **Never rewrite earlier commits.** Keep the collector's and first writer's commits intact so git history preserves the
  first version and every contributor's `X-Agent` and `Co-Authored-By` credit. When `main` advances, bring it in with a
  plain `git merge origin/main`, never a rebase or force push.
- **Keep one PR body current.** Each worker adds its proof, counts, and credit to the same pull request description
  rather than opening a new pull request.

## Reviewer independence across a multi-author branch

The reviewer resolver and verdict recorder check **every commit in `origin/main..HEAD`** and exclude **every model family**
that authored a commit on the branch.

Because the fleet has three frontier families (Anthropic, OpenAI, Google), plan the branch's authors before dispatching
the collector:

1. **Cap write commits on the branch at two families.** Collector, first writer, second writer, any repair editor or
   page worker, and whoever makes the publication commit (`"published": true` and `series.json`) together must use
   **at most two** model families so that the third family stays completely clean for the independent review of record.
2. **Keep the two writers in different families.** As [How One Biography Is Made](../bio-epic/how-history-and-biographies-were-made.md#how-one-biography-is-made)
   requires, the first writer and second writer come from different families.
3. **Never add a commit from the third family before review.** If all three families commit on the branch, no independent
   family remains to review the whole diff and `resolve-reviewer` fails closed.

Example family plan for one page:

| Role | Family | Example model |
| --- | --- | --- |
| Collector (commits) | Family A | `claude-opus-5-6` |
| First writer (commits) | Family B | `gpt-6.3-astra` |
| Second writer (commits) | Family A | `claude-opus-5-6` |
| Repair editor (commits) | Family A or B | `claude-opus-5-6` or `gpt-6.2-sol` |
| Page worker and publication commit (commits) | Family A or B | `claude-opus-5-6` or `gpt-6.2-sol` |
| Ukrainian reviewer of record (read-only) | Family C | `gemini-4-neon-high` |

The two independent source-claim checkers of `source_check` are read-only (they make no commits) and follow
[Every Statement Against Its Source](../bio-epic/source-check.md): neither wrote the page, and they come from two
different companies.

## Related documents

- [How the Lives and History Lessons Are Made](../bio-epic/how-history-and-biographies-were-made.md)
- [Order for the First Writer of a Life](../bio-epic/orders-first-writer.md)
- [Order for the Second Writer of a Life](../bio-epic/orders-second-writer.md)
- [Every Statement Against Its Source](../bio-epic/source-check.md)
- [Dictionary Check of Lives and History Lessons](language-checks.md)
