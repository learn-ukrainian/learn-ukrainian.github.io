# The word list of the A1+ course

The list has 1,505 words for the 114 lessons of the accepted outline: 1,053 to use and 452 to understand.
It is a draft until the independent Ukrainian review approves it. The findings of the first round are worked in.

| File | What it holds |
| --- | --- |
| [`words-by-lesson.md`](words-by-lesson.md) | The readable page. Written from the tables; do not edit it. |
| `words.tsv` | One row a word: where it is new, where it returns, meaning, stress, level, sources, doubts. |
| `lessons.tsv` | The outline: number, unit, title, example sentence, lesson or review. |
| `standard-exceptions.tsv` | Words of the State Standard's lists that are not in the course, each with the reason. |
| `check_words.py` | Checks the list. `--self-test` plants errors that must be caught. `--page` writes the page. |

## How the words were chosen

1. Every word of the topic and intention lists of the State Standard 2024 for A1. The 79 word forms left out
   are headings of the Standard, names in its examples, and `прибори`, which VESUM does not recommend
   (the course has `столові прилади`).
2. The A1 words of PULS that fit a lesson situation: 861 of its 962 A1 entries are covered. The rest are mostly
   school and grammar terms, second forms of a word already taught, and words that no lesson situation needs.
3. Words the lesson situations need, compared by frequency in GRAC. 69 words to use are B1 or B2 in PULS.

No textbook's word list was copied. Only totals were compared: a common A1 minimum list has 1,001 words,
one A1 textbook has 1,656.

## Rules of the table

- **Returns.** A word to use returns in at least three later lessons: the unit review, soon after it is new,
  and again in a later unit with the same topic. A script planned this, so a lesson writer may swap a return for
  a better place as long as the check still passes. The words of unit 14 have too few lessons left. They are
  marked `A2`: they return at the start of A2.
- **Load.** A lesson brings back at most 44 words, a review at most 77 (Unit 4, because of the hundreds).
  Most need only one line of practice.
- **By ear.** In lessons 1-6 a word with a letter not yet taught is marked `ear`. The learner hears it first.
- **Closed sets.** Lessons 13, 21, 31, 50, 51, 70 and 71 teach numbers, days, months or hours. A set is
  taught whole, so these lessons may have more words to use than the others.
- **Forms.** `lemma` is the VESUM headword when the course teaches another form (`відчинено`, `навушники`).
  `also` has the feminine, a second form, or a plural the learner needs at once (`діти`, `люди`, `очі`).
- **Two words, one spelling.** `мати` ("mother", "to have") and `ніж` ("knife", "than") have two rows each.
- **Verb pairs.** `verb impf` and `verb pf` carry the aspect. The English does not say "once" or "often" for it.

## Sources

- VESUM: every word and every second form. ULIF: stress, and the short meaning where it has one.
- ULIF gives the short meaning of 140 words. The others were looked up in СУМ-20, then in ВТС, in that order;
  `meaning_source` says which one has the word; the script does not compare the senses. When it is not ULIF,
  `ulif_entry` is cited for the stress only and `ulif_gloss` is empty.
- The English was compared with two Ukrainian-English dictionaries.
- Stress that ULIF does not give comes from the project's stress oracle, the orthoepic dictionary or СУМ-20.
- ULIF allows two stresses for 24 words of the list. The list takes the project's override (`та́кож`, `за́вжди`), else
  the first form in the orthoepic dictionary (`ді́вчина`, `че́рга`). Six words are not in it and keep both marks:
  `ко́штува́ти`, `смі́ття́`, `ма́бу́ть`, `за́три́мка`, `зали́ши́ти`, `виши́ва́нка`. Both stresses are correct.
- Антоненко-Давидович: `знаходитися` ("to be situated") and `відкривати`, `закривати` (a door) were
  taken out for this reason. The course teaches `відчиняти` and `зачиняти`. `відкрити` and `закрити` are to
  understand, for a suitcase, eyes or an account.
- Better words were taken for `вид` (`краєвид`), `відправлятися` (`вирушати`) and `жарко` (`спекотно`).

## Doubts

| Word | Doubt |
| --- | --- |
| `вай-фай` | VESUM and PULS have it, but no source gives its stress, so none is marked. To read only. <!-- VERIFY --> |

`поліціянт` is colloquial (СУМ-20). `поліцейський` and `поліцейська`, the official forms, stand beside it: VESUM marks
them as bad, but the law and PULS use `поліцейський`, so the learner must recognise them. To speak, the learner uses
`поліція`. The A2 of this row is the PULS level of `поліцейський`; PULS does not have `поліціянт`.

## Rules for the text

- **The reader is a grown-up.** The text uses the normal term and explains it once in a plain sentence: a syllable is a
  *syllable*, with `склад` beside it, never a "beat". No nursery words, no pet names for letters, no cheering.
- **Handwriting and italics are taught from Lesson 1, never optional.** Every A1 lesson that brings new letters teaches
  their handwriting and shows them in italics, because printed italics have the shapes of handwriting (`т`, `и`, `п`, `д`,
  `г`) and learners who never wrote by hand struggle to read them (Anna Ohoiko teaches handwriting from the start too).
  The block `guide` stands directly before a handwriting practice, after one short paragraph. For each letter it shows
  where the pen starts, the order and direction of the strokes, the height against the lines, the join with the next
  letter and one usual mistake beside the right form. Two or three joined words follow. The practice and the teaching
  part link to each other (`guided: true`).
- **A letter is taught in the form of the Ukrainian school.** Compare it with a Ukrainian copybook, name the copybook in the
  plan of the lesson, and draw the letter yourself. Then `letterStrokes.ts` gets the form and `letterGuides.ts` the arrows and
  the texts; the lesson only names its letters: `letterGuides('П', 'Р')`.

## How a lesson is made

The exact ordered workflow and its proof records live in [`plans/workflow/a1.json`](../workflow/a1.json). A step without
its record stops the next one, and a step can only be removed with a link to the owner's decision.

| Step | Who |
| --- | --- |
| 1. Plan of the lesson (what was taught before, what this lesson teaches, what comes later, and standing owner decisions) | course planner |
| 2. Write the text and build the page, hidden, with the exercise types the site already has | Claude Opus 5.6 |
| 3. Run the automatic checks below (`scripts/a1_course/check.py` and `scripts/review/teacher_read.py check-a1`: text, exercises, every shown letter with an example word, exercise letters already taught, handwriting and italics for new letters, one English meaning per word, Ukrainian receipts and links) and repair what they find | the writer |
| 4. Sound: Anna Ohoiko's free recordings first, then Wikimedia Commons, then the Eneida recipe, and the sound check (a model given only a transcript never counts as a listener) | sound worker |
| 5. Teacher reading of the finished page in parts plus whole (`scripts/review/teacher_read.py prepare --parts`: text with all paginated exercise items and tiled phone pictures, Ukrainian tutor text, lesson plan, prior/next lessons and standing owner decisions; flags headings or English explanations that could be taken for a grammar term or mislead a beginner; does not judge recordings; doubts about the plan are reported apart) | Gemini Neon |
| 6. Check every point from the teacher reading: repair confirmed ones or decline with proof (no silent drops; record in `plans/teacher-reads/`) | page worker |
| 7. Second teacher reading of what changed, repeated until nothing wrong is left | Gemini Neon |
| 8. Independent review of record on the last head (explicitly asks whether a beginner is misled, not only about forms and keys; no open review points or ticket conditions) | Sol, or another eligible seat outside the writer's family |
| 9. Read the page: lessons 1 to 4, the first lesson after each change in the share of Ukrainian (27, 56, 84 and 108, where units 4, 7, 10 and 13 start), and each lesson with a question for the operator | the operator |
| 10. Freeze the lesson and publish it (CI refuses publication or a changed learner text without a settled record in `plans/teacher-reads/`, required `owner_read` record and valid `receipt.json` sound section; before landing, the publisher runs `.venv/bin/python -m scripts.review.teacher_read check-conditions --issue-json ... --pr-json ...` to verify zero open ticket conditions or review points) | after the operator's yes; the lessons not named in step 9 after the review of record |
| 11. Look at the public page once | Gemini Neon |

**Replacing even one word recording** makes step 4 and every later step outdated, even when the text
fingerprint stays the same. Check the sound again and record the UTC time in `receipt.json` as
`sound_recorded_at`. That receipt renews only step 4. Repeat steps 5–11 in order, including step 9
when it applies. Record the new teacher reading time with `--recorded-at`.

**The final review** comes after all repairs. The reviewer goes through the built page like a learner, at 390 and 1440 px:
reads all of it, does every exercise once right and once wrong, plays every sound and looks at every picture. A reviewer
without a browser gets pictures of every part, the sound files with their words, and the results of the exercises from a
browser run. The review answers four questions: what would a learner stumble over, what is wrong, what is dull or childish,
and may the page go on. When something changes afterwards, the reviewer looks at that part again.

A person judges whether a lesson is good. The machine finds the mistakes that can be described.
**When a reader finds such a mistake, it becomes a check in the same week**, with a planted fault in
`tests/a1_course` that proves it.

```bash
npm --prefix site run build:shell
.venv/bin/python -m scripts.a1_course.check      # every lesson; add a number for one
```

The browser part is `npm --prefix site exec playwright test e2e/a1-lessons.spec.ts`; CI runs it with the other
browser tests. At 390 and 1440 px, by day and by night, it finds a cover without a picture, a word that is cut,
covered or outside the screen, a lost picture, pale letters, labels in another language and errors of the page. It
does each exercise once right and once wrong.

The command prints one line for each fault. CI runs it after each build of the site. It finds
a lesson by its folder `site/src/data/a1/lessons/lesson-NN` and its page `a1/lesson-NN` (or hidden `preview/a1-lesson-NN`).

| Checked | Rules |
| --- | --- |
| Text | no production notes, no descriptions of sounds, no orders outside an exercise, no Ukrainian directions in units 1-6, no syllable called a beat |
| Course | title and number as in `lessons.tsv`; complete letter cards; only letters already met |
| Exercises | one right answer, a key that agrees with the recording, feedback for each answer, no answer shown before |
| Handwriting | a teaching part directly before each practice of joined letters, with every letter that is practised alone and two or three words |
| Links | each link and video opens (outside addresses are asked once, with `--receipts`); a letter card has the video of its own letter |
| Sound | each Ukrainian word has a recording by Anna Ohoiko or from Wikimedia Commons, credited on the page with its licence; none is lost, silent, cut, late or much louder than the others |
| Sounds | each recording clearly says its word: no і for и, no и for і or е, no а for a weak о, no hard ґ for г, no soft consonant before е or и, no missing end; two words that an exercise asks to tell apart by ear differ clearly and are said by one speaker |
| Ukrainian | each form is in VESUM, each stress is one the dictionaries give, no Russianism; the words `words.tsv` gives this lesson, and none it gives a later one |

CI has no dictionaries. So the writer runs the check with `--receipts`: it asks VESUM and the stress sources and
writes their answers to `lessons/lesson-NN/receipt.json`, which is committed with the lesson. When the Ukrainian on
the page changes, the receipt is old and the check fails until it is renewed.

With `--receipts` two free models also listen once to each new recording, on this machine; lesson 1 takes about a
minute and a half. The first knows letters and no words. It compares the recording with the word and with every spelling
that is one sound away. For и and і the vowel is also measured, and compared with the і of the same speaker. There are
two results:

- **Wrong** stops the lesson: the fault names the file, the word and what was heard. Take another recording.
- **Doubtful** stops it until a person has listened; `--page doubts.html` writes a page that plays each one. After
  listening, the person adds `"listened": true` to that recording in the receipt. This does not settle a wrong one.

Lesson 1 was public before this check. It stands on the list `WAITING` in `scripts/a1_course/check.py`: its result is
printed as “not passed” and fails nothing while its text, recordings and receipt stay as they are. After
any change the whole check counts, and the entry can go. The list only gets shorter; a new entry is for the owner of the
course to decide.

How far to trust it (25 December 2026, `scripts/a1_course/vowels.py`):

| 74 recordings the check had not met, by three speakers | Stopped |
| --- | --- |
| With another word | 74 of 74 |
| With a word wrong by one sound: і for и, и for і, а for о, є for е, or an end that is missing | 186 of 189; the other 3 doubtful |
| With и asked for and е said, mostly in weak syllables, where the two are close by nature | 13 of 45; 20 doubtful |
| With their own word | 6: five say more than their label, and in «родина» the и is measured as і |

Before that, with 589 recordings it was set on, it stopped 21: «Київ» without its end, and 20 of Halia Raptova, whose
stressed и is mostly nearly her і. It stopped none of the 350 of Anna Ohoiko. So take a word with и from Anna.
It does not hear an unnatural tune or a strange voice.

The second model hears the stress. A stress on another syllable is only ever doubtful, because the model also knows many
words: of 322 single words by Anna Ohoiko and on Commons with the right stress, it doubts 16, such as «таксі́» and
«дя́кувати». Of 26 wrong stresses that were put on recordings it had not met, it found 25. That it listens and does not
only guess was tried with 60 pairs of syllables that make no word: the same letters, once with the first and once with
the second stressed. Its answer moved the right way in 58 pairs. It hears a stress only where the page marks one.

For any other list of recordings: `.venv/bin/python -m scripts.a1_course.vowels list.tsv --page doubts.html`.

A link that refuses the machine but opens for a person gets `"opened": true`,
and the video of a letter also its `"title"`.

What the check needs: the lesson stands in `<main>` with its title as the `h1`; exercises have the heading
"Exercise N. Name"; the lesson's word list is in `section id="words"`;
`lesson.ts` exports `recordings`, file name to `{ source }`. A new exercise type needs a rule in
`scripts/a1_course/exercises.py`; without one the check fails.
