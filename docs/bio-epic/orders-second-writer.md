# Order for the Second Writer of a Life

This is the text that the second writer gets. The person who sends it fills in the words in capitals and sends
everything below the line. How the whole work goes:
[How One Biography Is Made](how-history-and-biographies-were-made.md#how-one-biography-is-made) and
[One Page, One Pull Request](../runbooks/one-page-one-pull-request.md).

| Placeholder | What to put there |
| --- | --- |
| `NAME`, `SLUG` | The person, and the short name of the folder |
| `BRANCH`, `PR` | The single branch and open draft pull request holding the source pack and first writer's commits |
| `WEAK_PLACES` | The three places the first writer was least sure of. They are information, not orders |
| `COORDINATOR` | Who gets the message and answers questions |

---

# The finished, hidden page of the life of NAME

The first writer has told the story. You make it better and richer, and you build the page: story, moving map, timeline,
word cards, pictures and questions. The page stays hidden.

## Read first

1. "What both writers keep to" in `docs/bio-epic/how-history-and-biographies-were-made.md`. These rules bind you.
2. `docs/runbooks/one-page-one-pull-request.md` (how this shared branch is owned and how reviewer independence is kept).
3. The first text with its scene list and check on this branch: `plans/bio-drafts/SLUG/draft.md`, `scenes.md`, and `fact-check.md`.
4. The whole source pack on this branch: `plans/bio-drafts/SLUG-sources/sources.md`.
5. `site/src/data/bio/entries/danylo-romanovych/entry.json`, the model for the parts of the page, not for the voice.

Weak places: WEAK_PLACES

Work in this order: text, check, page.

## 1. Edit and enrich the text

- Improve the Ukrainian, the rhythm, the clarity and the transitions. Think of a reader who knows nothing about that time.
- Keep the first writer's voice and pace. Change what gets better by it, and say what and why in `changes.md`.
  Do not make sentences shorter without a reason that you could name.
- Bring in a scene that was left out where it makes the story richer.
- Decide the weak places from the pack.
- The first text ends each paragraph with claim numbers. In your `draft.md` a numbered source note takes their place:
  author, work, page. The draft and the page must say the same.

## 2. Check every addition

This is the core of your work. In the pages we studied, more than half of the faults came in with the second edit, because
nobody had asked for a recorded check of what it added. So a scene or a fact comes in only with its passage open in front of
you. *Passage* means the page of the source that the pack links to. If it cannot be opened, use the words quoted in the pack
and say so in the row.

Write `additions.md`, with one row for every sentence with a fact that you added or changed:

| Sentence | Claim number | Exact words of the passage | Does the sentence say more than the passage? | What you corrected |
| --- | --- | --- | --- | --- |

- For the fourth column compare person, number, date, place, who says it, and how sure they are.
- A sentence without a passage goes out.
- The most frequent faults are a sentence that says more than its source and a wrong page or reference. Look for them first.
- Copy page numbers, names and titles from the pack. If one is wrong there, use the right one in
  every place of this life, and tell COORDINATOR, who has the pack corrected.

## 3. Build the page

Start only when the table for the text is finished.

- `entry.json` with every part that the model page has. Everything the reader sees rests on the pack or on a row of
  the table.
- Captions, dates, map cards, timeline, word cards, links and the news note get their rows in `additions.md` when you
  write them.
- `"published": false`, and not in `series.json`.
- Run `.venv/bin/python -m scripts.story_checks bio/SLUG --receipts`, correct what it finds, and commit the receipt it
  writes to `site/src/data/language-checks/bio/SLUG.json` with the page
  ([what each message means](../runbooks/language-checks.md)).
- Look at the page at 390 and 1440 pixels: the map follows the story, nothing overlaps, all pictures load, no text is cut
  off. Screenshots go to your task's files, not into Git.

## Delivery

- Work on the existing branch (`BRANCH`) and open draft pull request (`PR`), keeping `[hold]` and the `hold` label and
  updating the PR body with credit to the collector and both writers (see `docs/runbooks/one-page-one-pull-request.md`).
  Accept PR ownership before pushing, never rebase or rewrite earlier commits (merge `origin/main` if the base moved),
  and verify CI is green.
- You change only `plans/bio-drafts/SLUG/`, `site/src/data/bio/entries/SLUG/` and the receipt. If a shared file must change, ask
  COORDINATOR first.
- Run only the biography tests, one test process at a time, and build the site at most once.
- Order no reviewers. COORDINATOR orders the comparison with the sources and the Ukrainian review.
- Send COORDINATOR the pull request (`PR`), your commit, the number of words, map stops, word cards and pictures, the facts added, the
  facts changed, the rows corrected by your check, and what you are least sure of.
