# One Page, One Pull Request

Keep the source collection, drafts, page and proofs on one branch in one held draft pull request.
The collector opens it from `main` with the first ten claims, a `[hold]` title and the `hold` label.
Push after each section and keep each excerpt to at most 25 words.

One person holds the branch at a time. Between assignments it returns to the coordinator.
Accept ownership before pushing, keep earlier commits and merge `origin/main` when needed.
Keep the proof, counts and credit in the same pull request. Readers make no commits.
Reserve a family that wrote no commit on the branch for the independent Ukrainian review of record.

## Choose the page

For a new life, the coordinator puts `<!-- life: 2 -->` alone on the first line of `plans/bio-drafts/<slug>-sources/sources.md`.
The collection exists before writing, so the choice travels with the work and stays off the public page.
Leave earlier collections unmarked. Their records keep the rules under which they began.

Follow [the life instructions](new-page.md#new-lives) or [the history instructions](new-page.md#history-lessons).
Print the steps and the file that proves each one from the repository root.

```bash
jq -r '.steps[] | "\(.id) (\(.redo.role)) → \(.proof.path // .proof.kind)"' plans/workflow/life.json
# For a history lesson use plans/workflow/history.json.
```

For a life, one writer writes, reworks and repairs. For history, keep the two writers in different families.
Before review, put the publication switch and, for a life, its series entry in the branch.
A page already merged while hidden gets one publication pull request.

## Publication

The coordinator obtains independent approval of the exact pushed commit. Any new commit needs its own
approval and green CI. With both in place and no unresolved findings, lift the hold, mark ready and land.
The program assigns the [edition](page-versions.md). After deployment the coordinator looks at the public page.
