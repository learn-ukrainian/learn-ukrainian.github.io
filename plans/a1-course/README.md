# The word list of the A1+ course

The list has 1,480 words for the 114 lessons of the accepted outline: 1,039 to use and 441 to understand.
It is a draft until the independent Ukrainian review is done.

| File | What it holds |
| --- | --- |
| [`words-by-lesson.md`](words-by-lesson.md) | The readable page. Written from the tables; do not edit it. |
| `words.tsv` | One row a word: where it is new, where it returns, meaning, stress, level, sources, doubts. |
| `lessons.tsv` | The outline: number, unit, title, example sentence, lesson or review. |
| `standard-exceptions.tsv` | Words of the State Standard's lists that are not in the course, each with the reason. |
| `check_words.py` | Checks the list. `--self-test` plants errors that must be caught. `--page` writes the page. |

## How the words were chosen

1. Every word of the topic and intention lists of the State Standard 2024 for A1. The 77 word forms left out
   are headings of the Standard, names in its examples, and `прибори`, which VESUM does not recommend.
2. The A1 words of PULS that fit a lesson situation: 860 of its 968 A1 entries are covered. The rest are mostly
   school and grammar terms, second forms of a word already taught, and words that no lesson situation needs.
3. Words the lesson situations need, compared by frequency in GRAC. 68 words to use are B1 or B2 in PULS.

No textbook's word list was copied. Only totals were compared: a common A1 minimum list has 1,001 words,
one A1 textbook has 1,656.

## Rules of the table

- **Returns.** A word to use returns in at least three later lessons: the unit review, soon after it is new,
  and again in a later unit with the same topic. A script planned this, so a lesson writer may swap a return for
  a better place as long as the check still passes. The words of unit 14 have too few lessons left. They are
  marked `A2`: they return at the start of A2.
- **Load.** A lesson brings back at most 44 words, a review at most 70. Most need only one line of practice.
- **By ear.** In lessons 1-6 a word with a letter not yet taught is marked `ear`. The learner hears it first.
- **Closed sets.** Lessons 13, 21, 31, 50, 51, 70 and 71 teach numbers, days, months or hours. A set is
  taught whole, so these lessons may have more words to use than the others.
- **Forms.** `lemma` is the VESUM headword when the course teaches another form (`відчинено`, `навушники`).

## Sources

- VESUM: every word and every second form. ULIF: stress, and the short meaning where it has one.
- ULIF gives a short meaning for 141 words only. The others were looked up in СУМ-20, then in ВТС, in that order;
  `meaning_source` says which one has the word; the script does not compare the senses.
- The English was compared with two Ukrainian-English dictionaries.
- Stress that ULIF does not give (eight words) comes from the project's stress oracle or the orthoepic dictionary.
- Антоненко-Давидович: `знаходитися` ("to be situated") and `відкривати`, `закривати` (a door) were
  taken out for this reason. The course teaches `відчиняти` and `зачиняти`.

## Doubts for the reviewer

| Word | Doubt |
| --- | --- |
| `застосунок`, `вай-фай` | Not in ULIF; no source for the stress, so none is marked. <!-- VERIFY --> |
| `акція` | ULIF does not give the shop meaning "special offer". <!-- VERIFY --> |
| `поліцейський` | VESUM does not recommend it, but the law uses it and PULS lists it at A2. To understand only. <!-- VERIFY --> |
