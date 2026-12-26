# One Page, One Pull Request

Every new biography or history lesson uses **one branch and one pull request** from the first source pack through the
finished page to merge. Do not open separate pull requests for the source pack, the first text, and the finished page.

This stops one page from leaving three open pull requests in the queue and keeps the source pack, scene list, drafts,
checks, and page data in one reviewable history.

## Stages, files, and ownership

Exactly one actor owns the branch and pull request at each step (`lu_machinery.orchestration.pr_ownership`). Between
worker runs, ownership returns to the coordinator (`claude-cto` or the assigned stream driver).

| Stage | Who runs | What they do on the branch | Files they add or update | PR state & owner after step |
| --- | --- | --- | --- | --- |
| 1. Sources | Collector | Branches from `main`, opens the one draft PR with `[hold]` and the `hold` label as soon as the **first ten claims** are written, and **pushes after each part** so a stopped run loses nothing. Keeps every excerpt to **at most 25 words** (longer passages trigger the provider's copyrighted-text filter and stop the run) | `plans/<bio\|history>-drafts/<slug>-sources/sources.md` | Draft, held; owner returns to coordinator |
| 2. First text | First writer | Checks out the same branch (`--branch` or `pr_ownership accept`), reads `sources.md` directly from the checkout, adds scenes, first draft, and sentence check, pushes new commits, and updates the same PR body with credit | `plans/<bio\|history>-drafts/<slug>/{scenes.md,draft.md,fact-check.md}` | Draft, held; owner returns to coordinator |
| 3. Second text & hidden page | Second writer | Checks out the same branch, reads the pack and first text from the checkout, edits `draft.md`, writes `changes.md` and `additions.md`, builds the hidden page (`"published": false`) and dictionary receipt, pushes new commits, and updates the same PR body with credit to every contributor | `plans/<bio\|history>-drafts/<slug>/{draft.md,changes.md,additions.md}`, `site/src/data/<bio/entries\|history/lessons>/<slug>/`, `site/src/data/language-checks/<bio\|hist>/<slug>.json` | Draft, held; CI green; owner returns to coordinator |
| 4. Source check & repairs | Claim checkers (read-only), then repair editor | Two independent checkers compare every statement against its opened source at the pushed head; the repair editor accepts ownership on the same branch, commits fixes and the source-check record, and updates the dictionary receipt | Page files, `site/src/data/source-checks/<bio\|hist>/<slug>.json`, updated language-check receipt | Draft, held; owner returns to coordinator |
| 5. Teacher reading & repairs | Gemini Neon (read-only), then repair editor | Gemini Neon reads the page with the tutor text, the finished page and its plan (`scripts/review/teacher_read.py`); the page worker repairs confirmed points or declines with proof and repeats the reading on what changed until nothing wrong is left | Page files, `plans/teacher-reads/<bio\|hist>/<slug>.json` | Draft, held; owner returns to coordinator |
| 6. Review & landing | Reviewer of record (read-only), then coordinator or briefed worker | Independent Ukrainian review runs on the exact pushed head. Once review, source check, dictionary check, teacher reading, and CI Gate pass with zero open conditions, remove `[hold]` and `hold`, mark ready, land the PR, and run closeout | `published` flag, `series.json`, and `whats_new` (on this PR or in the final publication commit) | `MERGED`; worktree and branch cleaned up |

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
- **Keep one PR body current.** Each stage adds its proof, counts, and credit to the same pull request description
  rather than opening a new pull request.

## Reviewer independence across a multi-author branch

The reviewer resolver and verdict recorder check **every commit in `origin/main..HEAD`** and exclude **every model family**
that authored a commit on the branch.

Because the fleet has three frontier families (Anthropic, OpenAI, Google), plan the branch's authors before dispatching
the collector:

1. **Cap write commits on the branch at two families.** Collector, first writer, second writer, and any repair editor
   together must use **at most two** model families so that the third family stays completely clean for the independent
   review of record.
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
| Ukrainian reviewer of record (read-only) | Family C | `gemini-4-neon-high` |

The two independent source-claim checkers in stage 4 are read-only (they make no commits) and follow
[Every Statement Against Its Source](../bio-epic/source-check.md): neither wrote the page, and they come from two
different companies.

## Related documents

- [How the Lives and History Lessons Are Made](../bio-epic/how-history-and-biographies-were-made.md)
- [Order for the First Writer of a Life](../bio-epic/orders-first-writer.md)
- [Order for the Second Writer of a Life](../bio-epic/orders-second-writer.md)
- [Every Statement Against Its Source](../bio-epic/source-check.md)
- [Dictionary Check of Lives and History Lessons](language-checks.md)
