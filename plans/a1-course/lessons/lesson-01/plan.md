# A1+ lesson 1: "Hello!"

First version, corrected after three reviews. Page: `/preview/a1-lesson-01/` (unlisted, not indexed). Content: `site/src/data/a1/lessons/lesson-01/lesson.ts`.
Afterwards the learner can greet a friend, ask how they are and answer, and read, write and type six letters, six words and short sentences.

## Steps: 55 minutes

| Step | Min | What it teaches | What the learner does |
| --- | ---: | --- | --- |
| 1 Say hello | 9 | Привіт! Як справи? Добре. By ear only | hears a three-turn talk, repeats, chooses, takes both parts |
| 2 First two letters | 7 | М А, syllables, мама, the stress mark | hears, writes in print, finds, reads, traces the joined form, copies a word without help |
| 3 Two more letters | 8 | Т О, тато, там; "Тато там." without "is" | the same, builds words, reads handwriting |
| 4 Last two letters | 8 | У К, тут, так, мак; У is not an English y | the same, tells six words apart |
| 5 Here and there | 8 | тут "in this place", там "in that place"; sentences, a question by voice (words and arrows), an answer with Так | reads pictures and a talk, chooses, builds sentences |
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
Directions, help and feedback stay English even when the site language is Ukrainian (`englishOnly` on the quiz and the building exercise).
Typing accepts a statement with or without a full stop. A question mark there gets its own hint.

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
- The greeting talk is our own: Привіт! Як справи? Добре. Three common phrases, each a whole recording. No publisher's dialogue is shown or played.
- Meaning of тут and там: СУМ-20 (mirror copy), "у цьому місці" and "у тому місці, у тих місцях"; ULIF has no short meaning for them.
- Russianism check of the three phrases: nothing against them in Антоненко-Давидович (index and book text).
- Sentences with тут and там are our own, two or three words each.
- Letter sounds: heard in the recorded words мама, тато, тут, так. Anna Ohoiko's letter videos are optional links, because their slides show untaught words. Drawings and joined handwriting are made for this lesson.
- Word list: the A1 word list for lesson 1. Shape: the A1 course outline and research notes. No course's sentence, exercise or order is copied.

## Sound

Ten recordings from the Shtooka Project on Wikimedia Commons, all CC BY 3.0 US, stored with the page in `site/public/audio/a1/lesson-01/`.
Nothing plays from another host. Each clip is one whole recording, never joined from pieces.

| File | Recording | Authors named on Commons |
| --- | --- | --- |
| hi, fine, mum, dad, here, there, yes, poppy | Привіт, Добре, мама, тато, тут, там, так, мак | Halia Raptova, Nicolas Vion |
| how-are-you, all-fine | Як справи? У мене все добре. | Association Shtooka, Svitlana Churak |

Changes: silence cut, noise lowered in the second voice's two files, saved as MP3. The page says so and links every original.
In the talk Halia is always the first voice and Svitlana the second.
Speech recognition (faster-whisper small, 2026-12-23) writes the expected words for nine files. For "тато" it writes "тату" without help and "тато" when given the lesson's word list.
The sound itself fits о: the first formant of the last vowel is about 375 Hz, against about 360 in the same speaker's "добре" and 295 in "тут".
**No person has listened to the clips for this lesson yet.**

**Missing audio**, so there is no play button:

- Тато там. Мама там. Мама тут. Мак тут. Мак там.
- Мама тут? Так, мама тут. Тато тут? The page shows the voice with arrows.
- the syllables ма, ам, та, то, ат, от, ту, ут, ка, ак
- the six letter sounds on their own

## Open

- A person must listen to every clip once, "тато" first.
- A real beginner should be timed.
- Independent Ukrainian review and a second editor's version follow.
