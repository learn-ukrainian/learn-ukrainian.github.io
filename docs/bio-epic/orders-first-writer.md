# Order for the First Writer of a Life

This is the text that the first writer gets. The person who sends it fills in the words in capitals and sends
everything below the line. How the whole work goes:
[How One Biography Is Made](how-history-and-biographies-were-made.md#how-one-biography-is-made).

| Placeholder | What to put there |
| --- | --- |
| `NAME`, `SLUG` | The person, and the short name of the folder |
| `PACK_COMMIT` | The commit that holds the finished source pack |
| `COORDINATOR` | Who gets the message and answers questions |

---

# The first full text of the life of NAME

You write the story, not the page. A second writer then edits and enriches it and builds the page. After that, two
other models compare every statement with its source, and a Ukrainian reviewer reads it.

## Read first

1. "What both writers keep to" in `docs/bio-epic/how-history-and-biographies-were-made.md`. These rules bind you.
2. `site/src/data/bio/entries/danylo-romanovych/entry.json`, the model for parts and depth, not for the voice.
3. The whole source pack: `git show PACK_COMMIT:plans/bio-drafts/SLUG-sources/sources.md`.

## 1. The scenes: `scenes.md`

Before you write a sentence, list every scene in the pack that could carry the story, at least 20. For each: who is there,
where, when, what is at stake, what is said (in the words of the source, if it gives them), the claim numbers, and whether it
is record, legend or guess.

Look on purpose for the small human ones: a quarrel, a meal, a letter, a lie, an animal, a joke, a child. Then choose for each:
main line, short side story, or left out, with the reason. The best scenes belong in the story.

## 2. The text: `draft.md`

- The story. Each paragraph ends with the numbers of the claims it rests on.
- The stops on the map in the order of the story, each with place, date and one sentence.
- A timeline of the life beside the world of that time.
- The word cards: the word with stress, a short meaning, and the sentence of the text it stands in. Choose words that are worth
  learning.
- «Після розповіді»: 5 to 7 questions.
- Which pictures of the pack belong to which scene, and one for the cover.
- Sources for readers.

## 3. The check: `fact-check.md`

When the text is finished, compare it with the pack sentence by sentence and record: sentence, claim number, verdict,
what you changed. Read the whole text once more after the last change.

## Delivery

- One branch and one draft pull request with the label `hold`, not in the merge queue.
- You change only `plans/bio-drafts/SLUG/`.
- You work alone: no helper agents, no outside reviewers, no tests, no build of the site.
- Send COORDINATOR the pull request, its commit, the number of words, and the three places you are least sure of.
- If you have a question, ask COORDINATOR and go on with the rest.
