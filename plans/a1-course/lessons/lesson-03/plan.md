# A1 lesson 3: Who is this?

The title is the one in `plans/a1-course/lessons.tsv`. The text is `lesson.md` beside this file; the page is built from `site/src/data/a1/lessons/lesson-03/`.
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
| 3. Who’s in the photo?; exercises 9 and 10 | 9 |
| 4. One, two, three; exercises 11 and 12 | 6 |
| 5. Who’s there?; exercises 13 to 15 | 8 |
| 6. Words from this lesson | 1 |
| 7. A short check: exercise 16 | 3 |
| Together | 55 |

The minutes are an estimate, and they stay out of the text. The six videos are extra.

## Words

| Group | Words |
| --- | --- |
| New, to use | хто, де, він, вона́, ти, оди́н (одна́, одне́), два (дві), три; by ear зва́ти, in “Як тебе́ зва́ти?” and “Мене́ зва́ти …” |
| New, to understand | сло́во |
| Back from lesson 1 | приві́т, now also to read; вода́, ка́ва, молоко́, сир, суп, теа́тр, метро́, рестора́н, дім, дим; тут, так |
| Back from lesson 2 | це, не, ні, а, кіт, там |

`words.tsv` also sends сік and будь ла́ска back into this lesson. Сік is the glass in exercise 11, as a picture. Будь ла́ска is left out: nobody in this situation asks for anything, and lesson 4 has it in a shop.
Some words of lesson 1 are taught in later lessons by the table (вода́ in 27, рестора́н in 7 and so on). Here they stand in the word list with their meaning, as words the learner can now read.
Letters of later lessons appear only in the two phrases for the ear.

## Pictures

All five prints come from the art register, `scene('…')`, unchanged. The objects are in museums; each address is in `site/src/trail-post/art/register.json`.

| Place | Drawing | Why there |
| --- | --- | --- |
| Cover | `birds-under-umbrella`, two birds side by side on a branch | Two friends with their heads together |
| 1 Six more letters | `bag-of-letters`, a woven bag full of letters | Letters of the other kind |
| 3 Who’s in the photo? | `magnifying-glass`, a lens over a book | A closer look; the cat on the painted chest is in lesson 2 |
| 4 One, two, three | `three-sheep`, a ram, a sheep and a lamb | Three to count |
| 5 Who’s there? | `bird-with-letter`, a bird with a letter | Olena’s message |

Part 2 has the syllable table, part 6 the word list, part 7 one exercise. Exercise 11 needs small pictures of cats, glasses and cups, one to three of each, drawn from the cat, the juice and the coffee of lesson 1. If the cover should show a phone, that is a new drawing.

## Exercises

| Exercise | Type | Practises | Items |
| --- | --- | --- | ---: |
| 1 Words you know | MatchUp | reading eight words known by ear | 8 |
| 2 Listen and read | Quiz | telling short words apart | 5 |
| 3 И or і | FillIn | и and і by ear and in writing | 6 |
| 4 Handwritten letters | ImageToLetter | п, д, в, р, и by hand and in print | 5 |
| 5 Handwriting practice | Handwriting | tracing six letters and four words, one copy without help | 10 |
| 6 How many syllables? | CountSyllables | one vowel, one syllable | 6 |
| 7 Syllable by syllable | DivideWords | where a syllable ends | 5 |
| 8 Word stress | PracticeStress | hearing the stress | 6 |
| 9 He or she? | GroupSort | він and вона́ from the end of a name; the cat has his picture | 8 |
| 10 What comes next? | Quiz | the reply that fits | 5 |
| 11 How many? | Quiz with pictures | оди́н and одна́, два and дві, три by ear | 5 |
| 12 Letter order | Anagram | spelling the new words | 6 |
| 13 What do you say? | Quiz | the right sentence for a situation | 5 |
| 14 You and Vira | DialogueBox | saying one’s own lines | 4 |
| 15 Spelling | TypeWords | spelling by ear on Ukrainian keys | 6 |
| 16 Five questions | Quiz | a look back at the lesson | 5 |

Sixteen exercises, twelve types, 95 items. All types are the site’s own.
Against lesson 1: DivideWords is new; MarkTheWords, WatchAndRepeat and Order are not used. Order would need a recording of every line, and no free recording has the sentences of the photo conversation.
Exercise 7 has only words whose division cannot be argued about, with one consonant between the vowels or сл at the start.
Every choice has its own feedback, and a recording follows each answer.

## Handwriting

Shapes and stroke order follow Inna Husielnikova, «Мій перший зошит. Прописи. 1 клас» (Ранок, 2019): part 1 for И, В, П, Р and Д, part 2 for Х. The names of the strokes were compared with the notebook of Vashulenko and Pryshchepa («Зошит для письма», Освіта, 2019).
Two choices: the capital Д has two strokes, as in Husielnikova (Vashulenko and Pryshchepa draw it in one), and the round stroke of the capital Р does not close.
The four short texts of each letter use the words and the order agreed with the writer of lesson 1.

## Language checks

- Forms: all 42 words and names are in VESUM.
- Stress: ULIF for every word of two or more syllables. Павло́ is the man’s name; “Па́вло” in the stress list is a form of the woman’s name Па́вла.
- Phrases: no Russianism and no calque found (Sources, `check_text`).
- Sentences: Хто це?, А це хто?, Це Ві́ра, Це Павло́, Він тут, Вона́ тут, Де він?, Ти де?, Хто там? and Як тебе́ зва́ти? stand in Ukrainian primers and textbooks; the sources are listed in the notes for unit 1. The others are built from the same patterns.
- Syllables: “a word has as many syllables as it has vowels” is the rule of Avramenko (grade 5, 2022, p. 84) and Vashulenko (grade 2, 2019, part 1, p. 19).
- Animals and хто: Zakhariichuk, primer, part 1, 2025, p. 21.

## Sound

Anna Ohoiko’s free pages first, then Shtooka. Nothing from a paid page, no synthetic voice.

| Voice | Words | Licence or source |
| --- | --- | --- |
| Anna Ohoiko | хто, де, він, вона́, ти, приві́т, ні, тут, там, Мене́ зва́ти (`ph-essential/`, `ph-needs/`); оди́н, два, три (`ph-numbers/`); вода́, ка́ва, молоко́, сир, суп, рестора́н; це (`39_tse.mp3`, as in lesson 2) | free pages of ukrainianlessons.com |
| Anna Ohoiko, first word of a longer phrase | одна́ from «одна хвилина» (`199_odna_khvylyna.mp3`), одне́ from «одне євро» (`64_odne_yevro.mp3`), дві from «дві, три, чотири хвилини» (`200_dvi_try_chotyry_khvylyny.mp3`), each up to about 0.64 s | the same free pages, `ph-numbers/` |
| Halia Raptova or Zhenia Muzyka, Shtooka | Іва́н, Оле́на, Окса́на, Дмитро́, Павло́, Ні́на, Катери́на, сло́во, не, Як тебе́ зва́ти? | CC BY 3.0 US |
| Tohaomg, Lingua Libre | Ві́ра | CC BY-SA 4.0 |

Кіт, теа́тр, метро́, дім and дим are in lesson 1 already, and so are most of the others: `site/public/audio/a1/lesson-01/`.
One play sign can start several of them in a row: Хто це? (хто, це), Три, два, оди́н!, Мене́ зва́ти Ні́на, and the choices of exercise 13, question 5, and exercise 16, question 5. Those choices have a sound because Мене́ зва́ти has a letter the learner can’t read yet, and a sound on that choice alone would give the answer away. A play sign stands in `lesson.md` only where these recordings exist. The photo conversation has no recording as a whole: its lines are reading text, and the words in them can be heard in the text around it.

## The page

- The strokes and guides of П, Р, И, В, Х and Д are in `letterStrokes.ts` and `letterGuides.ts`. The capital Р is drawn again: its round stroke stays open. The alphabet cards of lesson 1 use the same shapes.
- DivideWords is a kind of the lesson template, with a rule in `scripts/a1_course/exercises.py`.
- The row of зва́ти in `words.tsv` names “Як тебе звати?” as well as “Мене звати…”.
- The table of part 6 is the dictionary of the lesson: every word with its stress, meaning and recording.
- Small differences from `lesson.md`: the groups of exercise 9 are “Він · he” and “Вона́ · she”; одна́, одне́ and дві are glossed as forms of “one” and “two”; the numbers stand in rows; дім, дим and кіт have pictures; the guide says “A usual mistake”, as in lesson 1.

## Open

- No person has listened to the recordings for this lesson yet.
- A teacher should look at the handwriting: it is drawn, but nobody has compared the finished letters with the copybook.
