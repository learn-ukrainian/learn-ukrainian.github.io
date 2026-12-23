# A1+ lesson 1: "Hello!"

First version, corrected after two reviews. Page: `/preview/a1-lesson-01/` (unlisted, not indexed). Content: `site/src/data/a1/lessons/lesson-01/lesson.ts`.
Afterwards the learner can greet a friend, ask how they are and answer, and read, write and type six letters, six words and short sentences.

## Steps: 55 minutes

| Step | Min | What it teaches | What the learner does |
| --- | ---: | --- | --- |
| 1 Say hello | 9 | Привіт! Як справи? Добре. By ear only | hears a talk, repeats, chooses, takes one part |
| 2 First two letters | 7 | М А, syllables, мама, the stress mark | hears, writes in print, finds, reads, traces the joined form, copies a word without help |
| 3 Two more letters | 8 | Т О, тато, там; "Тато там." without "is" | the same, builds words, reads handwriting |
| 4 Last two letters | 8 | У К, тут, так, мак; У is not an English y | the same, tells six words apart |
| 5 Here and there | 8 | тут "in this place", там "in that place"; sentences, a question by voice (heard first), an answer with Так | reads pictures and a talk, chooses, builds sentences |
| 6 Write and type | 6 | two handwritten sentences, the six keys | traces, writes from memory, types |
| 7 About you | 3 | the same sentences about the learner's own family | types, says them, greets a real person |
| 8 Words | 2 | lesson dictionary | reads, listens |
| 9 Check yourself | 4 | five questions, links back to each step | answers without looking back |

The 55 minutes are an estimate. No learner has been timed yet.
"More practice" is outside them: a longer listen, a word hunt, four words to build. The teacher part is the only folded part.

## Letters

М А, then Т О, then У К: exactly the letters of the six words for reading. A new step uses only letters taught so far.
Each letter comes first in print, capital and small with numbered strokes, then joined, then in a word copied without a model.
The stroke order is one common order; no source prescribes it here.
Everything else in Ukrainian is under the visible sign 👂 "listen and repeat". `site/tests/unit/a1-lesson-01.test.tsx` checks both.

## Words and where they return

| Word | First met | Comes back in |
| --- | --- | --- |
| ма́ма, mum | 2 | 3, 5, 6, 7, 8, more |
| та́то, dad | 3 | 5, 6, 7, 8, 9 |
| там, there | 3 | 4, 5, 6, 7, 8, 9, more |
| тут, here | 4 | 5, 6, 7, 8, 9, more |
| так, yes | 4 | 5, 6, 8, 9, more |
| мак, poppy | 4 | 5, 6, 8, 9, more |
| 👂 Приві́т! | 1 | 1 (choices, talk), 7, 8, 9 |
| 👂 Як спра́ви? | 1 | 1 (choices, talk), 7, 8, 9, more |
| 👂 До́бре. | 1 | 1 (choices, talk), 8, 9, more |

## State Standard 2024, A1

Greets and answers a greeting; asks and answers a simple question; confirms with так; says where somebody is (тут, там); follows a short dialogue on a familiar topic; knows printed and handwritten letters, capital and small; tells a statement from a question by voice and by the question mark; copies words.

## Sources

- Forms: all 15 forms checked are in VESUM (мама, тато, тут, там, так, мак, привіт, як, справи, справа, добре and others). Stress: ULIF for справи and добре, stress check for мама, тато, привіт.
- Comma in "Так, мама тут.": Правопис 2019, § 158, I.10.
- The greeting talk: Anna Ohoiko, ULP 1-01, all seven turns as recorded. Speakers and words follow the publisher's lesson notes. The learner needs three of the phrases; the rest is only heard, with English beside it.
- Stress in the talk: чудо́во, тебе́, ба́чити from ULIF; ра́да from the stress check; у те́бе (after a preposition) from Авраменко, grade 6, § 102.
- Meaning of тут and там: СУМ-20 (mirror copy), "у цьому місці" and "у тому місці, у тих місцях"; ULIF has no short meaning for them.
- Russianism check of the three phrases: nothing against them in Антоненко-Давидович (index and book text).
- Sentences with тут and там are our own, two or three words each.
- Letter sounds: heard in the recorded words мама, тато, тут, так. Anna Ohoiko's letter videos are optional links, because their slides show untaught words. Drawings and joined handwriting are made for this lesson.
- Word list: the A1 word list for lesson 1. Shape: the A1 course outline and research notes. No course's sentence, exercise or order is copied.

## Sound

Every recording is Anna Ohoiko's public one, played from her own hosts with a link to its page.

| Recording | Source |
| --- | --- |
| Привіт!, тут, там, так | her phrasebook |
| the talk, Як справи?, Добре. | podcast ULP 1-01 |
| мама, тато; "У тебе є?" and "У тебе є." | podcast ULP 1-06 |

Checked on 2026-12-23: in Chrome with an ordinary desktop user agent every clip plays and stops at its edge.
The podcast host refuses automated browsers, so a test needs such a user agent.
Speech recognition finds the expected words, and the edges lie in the pauses between them.
In "У тебе є?" the voice rises at the end (from about 174 to 400 Hz); in "У тебе є." it falls (from about 240 to 170 Hz).
**No person has listened to the clips for this lesson yet.**

**Missing audio**, so there is no play button:

- мак
- Тато там. Мама там. Мама тут. Тато там. Мак тут. Мама там.
- Мама тут? Так, мама тут. Тато тут? Тато там.
- the syllables ма, ам, та, то, ат, от, ту, ут, ка, ак
- the six letter sounds on their own

## Open

- A person must listen to every clip once in an ordinary browser.
- A real beginner should be timed.
- Independent Ukrainian review and a second editor's version follow.
