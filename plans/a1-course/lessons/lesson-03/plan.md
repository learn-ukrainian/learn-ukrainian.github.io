# A1 lesson 3: Who is this?

The title is the one in `plans/a1-course/lessons.tsv`. Page: `/a1/lesson-03/`. Its text is `site/src/data/a1/lessons/lesson-03/lesson.ts`. `lesson.md` beside this file is the draft the page was built from; it is kept for its history and is not changed any more.
Afterwards the learner reads and writes П, Р, И, В, Х and Д, counts the syllables of a word, asks who and where, says he, she, one, two and three, and understands a friendly question about a name.

## Situation

Nina is still at Olena’s, where lesson 2 left her. They look at photos on Olena’s phone. Nina can read the names under a group photo but doesn’t know the faces, so she has to ask. One photo shows only the tail of the cat, and a new one is missing him. Vira, whom Nina has just seen in the photo, is late. Olena sends her a message, and Vira knocks at the door and asks Nina’s name.

People: Olena and Nina (from lesson 2); Vira, Pavlo, Ivan, Dmytro and Oksana in the photo. Oksana is the friend whom Olena’s father had in mind in lesson 2. Petro, Mariia and Andrii belong to lesson 4.

The photo conversation has 27 Ukrainian words. The whole situation can be understood without lesson 2.

## Order

| Part | Minutes |
| --- | ---: |
| 1. Six more letters: six cards, И and І, handwriting letter by letter; exercises 1 to 5 | 20 |
| 2. One vowel, one syllable; exercises 6 to 8 | 8 |
| 3. Who’s in the photo?: the conversation | 3 |
| 4. Who and where; exercises 9 and 10 | 6 |
| 5. One, two, three; exercises 11 and 12 | 6 |
| 6. Who’s there?; exercises 13 to 15 | 8 |
| 7. Words from this lesson | 1 |
| 8. A short check: exercise 16 | 3 |
| Together | 55 |

The minutes are an estimate, and they stay out of the text. The six videos are extra.

## Words

| Group | Words |
| --- | --- |
| New, to use | хто, де, він, вона́, ти, оди́н, два, три; by ear зва́ти, in “Як тебе́ зва́ти?” and “Мене́ зва́ти …” |
| New, to understand | сло́во |
| Back from lesson 1 | приві́т, now also to read; вода́, ка́ва, молоко́, сир, суп, теа́тр, метро́, рестора́н, кіт, кит; тут, так |
| Back from lesson 2 | це, не, ні, а, там |

`words.tsv` names одна, одне and дві as forms of the numbers. They are left to later lessons: the three genders come in lesson 15 and the plural after that, and without them a learner can only guess why the form changes. Here the numbers are for counting.
`words.tsv` also sends сік and будь ла́ска back into this lesson. Both are left out. Будь ла́ска: nobody in this situation asks for anything, and lesson 4 has it in a shop.
Some words of lesson 1 are taught in later lessons by the table (вода́ in 27, рестора́н in 7 and so on). Here they stand in the word list with their meaning, as words the learner can now read.
Letters of later lessons appear only in the two phrases for the ear.

## Pictures

All five prints come from the art register, `scene('…')`, unchanged. The objects are in museums; each address is in `site/src/trail-post/art/register.json`.

| Place | Drawing | Why there |
| --- | --- | --- |
| Cover | `birds-under-umbrella`, two birds side by side on a branch | Two friends with their heads together |
| 1 Six more letters | `bag-of-letters`, a woven bag full of letters | Letters of the other kind |
| 3 Who’s in the photo? | `magnifying-glass`, a lens over a book | A closer look; the cat on the painted chest is in lesson 2 |
| 5 One, two, three | `three-sheep`, a ram, a sheep and a lamb | Three to count |
| 6 Who’s there? | `bird-with-letter`, a bird with a letter | Olena’s message |

Part 2 has the syllable table, part 4 the picture of the cat, part 7 the word list, part 8 one exercise. кіт and кит have the pictures of lesson 1. Exercise 11 has small pictures of one to three cats or whales, drawn from lesson 1. кіт and кит both go with оди́н and два, so no picture asks for a form the learner hasn’t met. If the cover should show a phone, that is a new drawing.

## Exercises

| Exercise | Type | Practises | Items |
| --- | --- | --- | ---: |
| 1 Words you know | MatchUp | reading eight words known by ear | 8 |
| 2 Listen and read | Quiz | telling short words apart | 5 |
| 3 И or і | FillIn | и and і by ear and in writing | 6 |
| 4 Handwritten letters | ImageToLetter | п, д, в, р, и by hand and in print | 5 |
| 5 Handwriting practice | Handwriting | tracing six letters and four words (хто, він, вода́, приві́т), one copy without help | 10 |
| 6 How many syllables? | CountSyllables | one vowel, one syllable | 6 |
| 7 Syllable by syllable | DivideWords | where a syllable ends | 5 |
| 8 Word stress | PracticeStress | hearing the stress | 6 |
| 9 He or she? | GroupSort | він and вона́ from the end of a name; the cat has his picture just above | 8 |
| 10 What comes next? | Quiz | the reply that fits | 5 |
| 11 How many? | Quiz with pictures | оди́н, два, три by ear | 5 |
| 12 Build the word | Anagram | spelling the new words | 6 |
| 13 What do you say? | Quiz | the right sentence for a situation | 5 |
| 14 You and Vira | DialogueBox | saying one’s own lines | 4 |
| 15 Spelling | TypeWords | spelling by ear on Ukrainian keys | 6 |
| 16 Five questions | Quiz | a look back at the lesson | 5 |

Sixteen exercises, twelve types, 95 items. All types are the site’s own.
Against lesson 1: DivideWords is new; MarkTheWords, WatchAndRepeat and Order are not used. Order would need a recording of every line, and no free recording has the sentences of the photo conversation.
Exercise 7 has only words whose division cannot be argued about, with one consonant between the vowels or сл at the start.
Every choice has its own feedback, and a recording follows each answer.

## Handwriting

The shapes follow Iryna Husielnikova, «Мій перший зошит. Прописи. 1 клас» (Ранок, 2019): part 1 for И, В, П, Р and Д, part 2 for Х. So does the stroke order, except in capital Д. The names of the strokes were compared with the notebook of Vashulenko and Pryshchepa («Зошит для письма», Освіта, 2019). The joins follow the handbook compiled by N. O. Yanko, «Методика навчання каліграфічного письма в початковій школі» (Чернігів, 2021), pp. 66–67.
Two choices: capital Д is one stroke, down, through the flat loop and up the right side, as in Vashulenko and Pryshchepa, in Yanko (p. 64) and in the primer lessons of Ranok; Husielnikova starts the outer curve at the upper left. The round stroke of capital Р does not close.
The four short texts of each letter use the words and the order agreed with the writer of lesson 1.

## Language checks

- Forms: all words and names are in VESUM; `receipt.json` lists them.
- Stress: ULIF for every word of two or more syllables. Павло́ is the man’s name; “Па́вло” in the stress list is a form of the woman’s name Па́вла.
- Phrases: no Russianism and no calque found (Sources, `check_text`).
- Sentences: Хто це?, А це хто?, Це Ві́ра, Це Павло́, Він тут, Вона́ тут, Де він?, Ти де?, Хто там? and Як тебе́ зва́ти? stand in Ukrainian primers and textbooks; the sources are listed in the notes for unit 1. The others are built from the same patterns.
- Syllables: “a word has as many syllables as it has vowels” is the rule of Avramenko (grade 5, 2022, p. 84) and Vashulenko (grade 2, 2019, part 1, p. 19).
- Animals and хто: Zakhariichuk, primer, part 1, 2025, p. 21.

## Sound

Anna Ohoiko’s free pages first, then Wikimedia Commons. Nothing from a paid page, no computer voice. The page plays 41 recordings: 19 of its own and 22 of lesson 1. `voices.tsv` has the address of each original of this lesson and how well the file agrees with it: 0.90 or more, and always better than with any other original.

| Voice | Words of this lesson | Licence or source |
| --- | --- | --- |
| Anna Ohoiko | ти, він, там, це, оди́н, два, не, Як тебе́ зва́ти? and the joined Хто це?, Він там, Це кіт, Ні, це не він, Три, два, оди́н! | free pages of ukrainianlessons.com and her podcast, episode 1-03 |
| Halia Raptova, Shtooka | сло́во | CC BY 3.0 US |
| Zhenia Muzyka, Shtooka | Дмитро́, Павло́, Ні́на, Катери́на | CC BY 3.0 US |
| Tohaomg, Lingua Libre | Ві́ра | CC BY-SA 4.0 |

Cut from a longer phrase of hers, with an even fade at the end:

| Word | Original | Stretch |
| --- | --- | --- |
| не | «не далеко», `38_ne_daleko.mp3` | 0.03 to 0.255 s |
| Як тебе́ зва́ти? | podcast episode 1-03 | 302.74 to 304.04 s |

- **One voice in every comparison by ear.** кіт and кит are the pair of lesson 1. ні and не are both Anna Ohoiko’s; before, не was another speaker’s. Every joined phrase has one speaker.
- **One play sign, one line.** Мене́ зва́ти Ні́на is two buttons, because the name has another voice.
- Exercise 13, question 5, and exercise 16, question 5, have a sound on every choice: Мене́ зва́ти has a letter the learner can’t read yet, and a sound on that choice alone would give the answer away.
- The photo conversation has no recording as a whole. Its lines are reading text, and the words in them can be heard in the text around it.

## The page

- The strokes and guides of П, Р, И, В, Х and Д are in `letterStrokes.ts` and `letterGuides.ts`. The page takes them from there with `letterImage`; other lessons use the same drawings. Lesson 1 is finished and keeps its former ones.
- DivideWords is a kind of the lesson template, with a rule in `scripts/a1_course/exercises.py`.
- The row of зва́ти in `words.tsv` names “Як тебе звати?” as well as “Мене звати…”.
- The table of part 7 is the dictionary of the lesson: every word with its stress, meaning and recording.
- Printed italics are shown before the handwriting guide: п, и and д change the most.
- What changed against `lesson.md` after the page was built is in `edit-notes.md`, last part.

## Open

- No person has listened to the recordings of this lesson yet. They were measured and compared with their originals.
- The handwriting is drawn for this lesson after the copybook. A teacher should look at the finished letters.
- The videos load from YouTube’s privacy address. That they play could not be seen on the build machine, because YouTube asks it to sign in.
