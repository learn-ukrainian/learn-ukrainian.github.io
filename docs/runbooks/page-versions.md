# Page versions

Run from the root of a complete, up-to-date dispatch checkout. Each public
`bio/SLUG`, `hist/SLUG` or `a1/lesson-NN` has one
`site/page-versions/PAGE/index.json`. Its selected row supplies the footer.
The publication flag or lesson route still controls visibility.

## A new A1 lesson is 1.0 from its first minute

Write its index with `--draft`, as below, and leave the number alone. The
index says 0.9, because the lesson is approved before the publisher can prove
its steps. The footer says “Version 1.0”. The publisher refuses a lesson with
a missing, refused or foreign proof, so no reader sees that number too early.
A build on your own computer shows it as well, but that is not a publication.

The first correction after that is 1.1 and a rewrite is 2.0. `--prepare` and
`--switch` write the first edition into the list of former editions as 1.0.
The same first edition is 1.0 again after a rollback.

The live check on main shows that a lesson was public. Record it before you
correct a public lesson. If you correct a new lesson before its first
publication, use `first`. The corrected text then stays the first edition.

```sh
.venv/bin/python -m scripts.review.page_versions --prepare a1/lesson-08 first "We added the lesson with a clearer map."
```

Lives and history pages keep the number in their index. Many of them were
public before every step was required, so they stay at 0.9 until somebody
promotes them.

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

This is for corrections and rewrites of a lesson, and for every number of a
life or history page. A first lesson needs none of it.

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

For an A1 lesson, restore both `plans/a1-course/lessons/lesson-NN/voices.tsv`
and `site/tests/unit/a1-lesson-NN.test.tsx` from the commit before the edition
you are withdrawing in the same pull request.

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
