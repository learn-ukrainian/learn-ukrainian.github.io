# Dictionary Check of Lives and History Lessons

A public life or history lesson cannot land with a word that no dictionary has, or with a stress mark on a word card that
ULIF contradicts. The author asks the dictionaries once for each text. CI only compares, because it has no dictionaries.

## For the author

After every change of a text, before you ask for a review:

```bash
.venv/bin/python -m scripts.story_checks bio/<slug> --receipts     # or hist/<slug>
```

It takes about ten seconds and needs the Sources server on your machine. It prints each fault with file, line and what
to do, and lists words to look at. It writes the receipt `site/src/data/language-checks/bio/<slug>.json`; commit it with the
text. Without `--receipts` the command does what CI does.

| It says | What to do |
| --- | --- |
| `no dictionary has “…”`, `VESUM marks “…” as wrong` | Correct the word. If it is quoted, put it in «…» |
| `the stress of “…” is wrong` | Take the stress of ULIF |
| Either, but the word is right | Add it to `site/src/data/language-checks/accepted.json`, with the source or the reason. This also holds for a declined form that only the tables of ULIF have |
| `the dictionary receipt is old` or `is missing or cannot be read` | Run the command above |
| `look at: …` | Decide yourself. Most of these are right, so CI does not stop them |

`accepted.json` holds for all pages. The reviewer reads each new line of it.

## What it covers

- Every word outside quotations that starts with a small letter: story, notes, cards, captions, questions, sources. It must be
  in VESUM or ULIF. So must the word on a card. The parts of a compound are looked up one by one.
- Every stress mark on a word card. A card without one is caught by
  `trail-post-bio-series.test.ts` and `trail-post-history-series.test.ts`.
- Hidden pages are checked when you name them, but CI asks for a receipt only when `published` is set.

## What it does not cover

- Words with a capital letter, so also a misspelt first word of a sentence, and the spelling of names.
- Quotations («…», `<q>`, `<blockquote>`, the cards of the questions) and lines with two or more words in old
  letters such as ѣ or ъ.
- A wrong word that exists: «кіт» for «кит», a wrong case, a paronym.
- A stress that ULIF does not have. The command lists it.
- An adjective in -ський that no dictionary has, such as «добжинський». Those found so far come from a place and are right. The
  command lists them. One that VESUM marks as wrong, such as «бразільський», is still a fault.
- Russianisms. The lists of Antonenko-Davydovych and UA-GEC gave 53 firm findings on the first 35 pages, nearly all of them in
  quotations or right in their sentence. The command lists what it finds outside quotations.

## What leaves the review order

The Ukrainian reviewer of a life or a lesson no longer checks these two points, and the order says so:

1. whether each word form in the page's own text exists;
2. whether the stress marks on the word cards agree with ULIF.

The reviewer still reads everything else in the list above, and judges the new lines of `accepted.json`.
