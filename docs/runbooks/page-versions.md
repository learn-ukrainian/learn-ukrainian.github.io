# Page versions

Run from the root of a complete, up-to-date dispatch checkout. Each public
`bio/SLUG`, `hist/SLUG` or `a1/lesson-NN` has one
`site/page-versions/PAGE/index.json`. Its selected row supplies the footer.
The publication flag or lesson route still controls visibility.

## Record the change

Start with the current public edition committed at HEAD. Finish the page,
pictures, recordings and review files. Use one sentence for readers, in
English for A1 and Ukrainian for lives and history. For a **new** page, save
the output of the first command as its index. For an **existing** page,
run the second command before committing the edits.

```sh
.venv/bin/python -m scripts.review.page_versions --draft a1/lesson-02 "We added the lesson."
.venv/bin/python -m scripts.review.page_versions --prepare a1/lesson-01 draft "We corrected the map."
```

Use `draft` for corrections and `draft-rewrite` for rewrites. Preparation
keeps the previous public edition from HEAD and writes the new index.
After 1.0 the new text goes to main as “draft of 1.1” or “draft of 2.0”.
Keep serving the previous release until promotion. Never publish a draft.
Include the archive, index, sources and receipts in the same pull request.
A digest covers the page key, paths and bytes. Git-ignored scratch is excluded.
A manifest binds the pictures, recordings and proofs and records the hashes
of shared layouts and catalogs. Shared files stay in place. A later receipt
gets a separate manifest so both readings survive.

## Promote after the publisher has checked the page

Run on the coordinator's checkout with the publisher's record available.
Use `correction` for a fix or `rewrite` for a new text.

```sh
.venv/bin/python -m scripts.review.page_versions --prepare a1/lesson-01 correction "We checked the complete lesson."
```

The first proved edition is 1.0. After 1.0 a correction gives 1.1 and a
rewrite gives 2.0. The number follows the highest proved edition even after
a rollback. The version step follows publication. Neither it nor the later
live check counts toward its own result. The publisher proves the readings,
verdicts, approvals and sound runs. The files and recorded times on this
checkout prove the other steps, and `teacher_read` checks them against
`origin/main`, so fetch it first. Missing proof, a different input
or an unknown result stops promotion. Complete the missing checks and run
the command again. Never edit a number or copy another edition's approval.

## Switch and verify

Use a clean branch from main. Set `PAGE` to the page and copy the full
`sha256` of a `former` entry in its index into `DIGEST`. A `waiting` entry
cannot go public. The switch saves the public edition for the return trip.
To withdraw an unpromoted draft, switch to the last public digest. This
discards the draft without listing it as a former public edition.

```sh
.venv/bin/python -m scripts.review.page_versions --switch "$PAGE" "$DIGEST"
.venv/bin/python -m scripts.review.page_versions --base-ref origin/main
.venv/bin/python -m scripts.review.teacher_read check --no-dist --base-ref origin/main
```

Stop on any error. Never restore withdrawn audio or add an entry to
`before-check.json`. For a public life or history lesson whose pre-check
entry has retired, the teacher check uses the former 0.9 on the base branch.
Keep its files byte-for-byte, including the announcement and pictures.
A hidden page needs a new reading. A changed shared input needs a fresh review. Ask the
coordinator before adding more than 30 MB. Inspect the built page at 390
and 1280 pixels and check that only the selected edition appears. Submit
one page per pull request. CI checks the files and proof references. The
publisher must run `.venv/bin/python -m scripts.review.page_versions --publication`
and confirm the trusted result again before deployment. A refusal keeps
the current site live.

## What the first 1.0 still needed by hand

A1 lesson 1 on 27 December 2026. This is the list that #14753 automates.

1. Make the checkout complete (`git sparse-checkout disable`) and fetch `origin/main`.
2. Look up which steps the publisher and the site prove. The Monitor does not show the two lists apart.
3. Choose the kind (`correction` or `rewrite`), write the sentence and run `--prepare`.
4. Run the two checks and read the difference: one file, the same `sha256`.
5. Open the pull request with `Refs` to the page ticket that names the slug. Name a parent ticket in plain words.
6. Order the Ukrainian reviews at that head. A code review does not count for a page.
7. Wait for both verdicts and the CI, then enqueue and wait for the merge.
8. Save the public page before the publication: text, sounds and pictures as checksums.
9. Ask the coordinator to publish, and wait for the deployment.
10. Save the public page again at 390 and 1280 pixels, compare, and record the look in another pull request.
