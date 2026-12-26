# Page versions

Each public life, history lesson and new A1 lesson has one record at
`site/page-versions/<track>/<slug>/index.json`. Use `bio`, `hist` or `a1`.
The site shows the selected version, UTC date and one sentence below the lesson.
The publication flag or A1 lesson route still controls visibility.

## Add a page or correct a 0.9 page

Use a complete checkout. Finish the text, pictures and recordings first.
Give the reader one sentence about the change, in Ukrainian for lives and
history or English for A1. For example, from the repository root run

```sh
.venv/bin/python -m scripts.review.page_versions --draft a1/lesson-01 "We corrected the map."
```

Review the output, then save it as the page's `index.json`. The command reads
the previous file, so redirecting straight into that file would truncate it.
Include the record in the same pull request as the change. The digest covers
the page key, file names and bytes, including pictures and lesson audio.
Leave the teacher records and the pre-check list to the existing review process.

## Check before publishing

```sh
.venv/bin/python -m scripts.review.page_versions --base-ref origin/main
.venv/bin/python -m scripts.review.teacher_read check --no-dist --base-ref origin/main
```

A missing or stale record names the page to fix. Regenerate it from the intended
files and check the sentence and date. A correction at 0.9 stays at 0.9.
The first release requires proof of every applicable publication step.
Never type a release number into a record. The initial checker refuses release
numbers and nonempty archives until proof-based switching is available.
