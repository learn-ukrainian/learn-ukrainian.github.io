# A1 lesson 1: Hello!

The title is the one in `plans/a1-course/lessons.tsv`. “The alphabet and the vowels” stands under it.

Page: `/a1/lesson-01/`, public since 25 December 2026. Content: `site/src/data/a1/lessons/lesson-01/lesson.ts`.
Design: Trail Post. The page is the template every A1 lesson uses, `site/src/trail-post/lesson/`; `site/src/trail-post/shell/design.md` says how to add a lesson.
Text: `plans/a1-course/lessons/lesson-01-text/lesson.md` at 59c53cd132 (PR #14336), with the changes below.
Afterwards the learner has met all 33 letters, hears the six vowels and the stress of a word, and can say hello and give a name.

## Order

1. A few things about Ukrainian
2. The alphabet: letters that look familiar, letters that only look familiar, joined handwriting, 33 cards; exercises 1 to 4; how six letters are written by hand; exercise 5
3. The vowels: names, each vowel alone and in words, words that differ by one vowel, stress; exercises 6 to 13
4. Hello, and your name; exercises 14 to 17
5. Words; exercise 18
6. A short check: exercise 19

## Pictures

| Place | Drawing | Why there | Source |
| --- | --- | --- | --- |
| Cover | A street with РЕСТОРАН, КАВА and the metro М; two people wave | The signs come back in part 2 and exercise 1 | Drawn for this lesson |
| 2 The alphabet | `ram-and-schoolbooks`, a ram planter with books and notebooks | The start of reading and writing | [Vessel “Ram”, KN-2441, Pistyn](https://honchar.org.ua/collections/detail/2977) |
| 4 Meeting someone | `bird-whistles`, one bird whistle calls and the other answers | A greeting and its reply | [Toy whistle “Bird” by Yurii Iliuk, KN-7716, Kosiv, 1995](https://honchar.org.ua/collections/detail/1121) |
| 5 Words from this lesson | `reader-and-cat`, a reader and a ginger cat | Reading the words again, with the cat among them | [Woman’s shirt, KN-12496, Berezna](https://honchar.org.ua/collections/detail/3275) |

These three are prints by GPT-6.3 Astra (OpenAI Codex, 14 December 2026) in `site/src/trail-post/art/scenes/`, used unchanged. They are original drawings after objects in the Ivan Honchar Museum; no museum photograph was copied or traced. Our drawings are CC BY-SA 4.0, as the rest of the content. Parts 1, 3 and 6 have none: part 1 follows the cover, part 3 has its own word pictures, part 6 is one exercise.

## Exercises

| Exercise | Type | Practises | Items |
| --- | --- | --- | ---: |
| 1 Signs | Quiz | recognising a whole word on a sign | 5 |
| 2 Find the letter | MarkTheWords | the shapes В, Н, Р, У, capital and small | 4 |
| 3 Handwritten letters | ImageToLetter | т, и, п, д, г by hand and in print | 5 |
| 4 Handwritten words | Quiz | reading мама, тато, тут, так by hand | 4 |
| 5 Write | Handwriting | tracing six letters and three words, one copy without help | 10 |
| 6 Six vowels with Anna | WatchAndRepeat | saying each vowel after a teacher | 6 |
| 7 The first vowel | Quiz | hearing the first vowel of a name | 5 |
| 8 The missing vowel | FillIn | і and и by ear | 6 |
| 9 Listen and look | Quiz | сік, сир, суп and кіт, кит by ear | 5 |
| 10 Syllables | CountSyllables | a word has as many syllables as vowels | 5 |
| 11 Word stress | PracticeStress | hearing the stress | 6 |
| 12 Build the word | Anagram | word and spelling | 5 |
| 13 Type the word | TypeWords | spelling by ear on Ukrainian keys | 6 |
| 14 Five phrases | MatchUp | what each phrase means | 5 |
| 15 What do you say? | Quiz | the right phrase for a situation | 4 |
| 16 Put the talk in order | Order | the course of a first meeting | 4 |
| 17 Talk with Anna | DialogueBox | saying one's own lines | 5 |
| 18 Family, food, places | GroupSort | the meaning of twelve words | 12 |
| 19 Five questions | Quiz | a look back at the whole lesson | 5 |

Nineteen exercises, fourteen types, 107 items. All types are the site's own.
Two small wrappers are not new types. `StressWords` runs `PracticeStress` through a list, because that component shows one word and waits for a parent.
`MatchUpAloud` adds sound and English labels to `MatchUp`, which itself must keep the settings of the shared activity kit.
No exercise asks which consonant makes which sound. Letters of later lessons are only recognised by shape, or stand inside a whole word that is heard.
Every answer gets a reason or a result, and the recording. A wrong answer can be tried again or shows the right one.

## Handwriting

Directly before exercise 5 the lesson teaches the letters that the exercise practises: А, М, Т, О, У, К, capital and small.
Each has four drawings: the capital and the small letter with numbered arrows, the join with the next letter, and a usual
mistake beside the right form. The first three write themselves on a click; without motion they grow in still steps, and the numbers show
the order on the still picture. Then мама, тато and так follow as joined words. No component could teach this, so there is one new one, `HandwritingGuide`.

**Sources of the forms.** Nothing was copied or traced; the drawings are our own.

- І. А. Гусельнікова, «Мій перший зошит. Прописи. 1 клас. До „Букваря“ К. І. Пономарьової», part 1, Ранок, 2019, approved for
  schools by the Institute of Education Content (ІМЗО). It says that its letters follow the Ministry's «Єдині зразки каліграфічного письма цифр,
  українських і російських букв та їх з’єднань» (18 July 2003, protocol 8/2-19). Each of the twelve letters and the joins were compared with it.
- О. В. Вашуленко, О. Ю. Прищепа, «Зошит для письма і розвитку мовлення. 1 клас», part 1, «Прописи», Освіта, 2019, approved by a commission of
  the Ministry's Scientific and Methodological Council (letter of the Institute of Education Content, 12 February 2019, 22.1/12-Г-41): the second comparison, for
  А (p. 19), У and у (pp. 25 and 26), М (p. 30), К and к (pp. 38 and 39) and Т (p. 49). It draws к in two strokes, the second from the upper right down, and
  gives А a plain straight bar, as this page does.
- М. І. Кальчук, М. В. Коченгіна, М. І. Чабайовська, «Навчання грамоти в 1 класі», Росток: the names and the order of the strokes.

**Changed to the school form:** all twelve. The slant is 65° to the line for all letters.

**Not sure, or not compared:**

- The other 27 letters of the alphabet cards and of exercises 3 and 4 were not compared one by one. Г, П, Н and Б with their wavy bars, and the loop
  of в, need a look first. A letter is compared when a lesson teaches it.
- After о, О and У the copybook has a second join, from the bottom, before letters such as л and м. The page shows only о before к.
- The small letters are a little taller than in the copybook: 0.46 of a capital, not 0.41.
- The Ministry ordered new samples in 2022 (order 978). No approved result was found, so the forms of 2003 stand.

**Time.** About 7 minutes: 530 words to read, and 2.5 minutes for all drawings once. The whole lesson takes about 50 minutes: 4 for the
text, 8 for cards and words, 7 for the new part, 7 for tracing and 24 for the other exercises. This is an estimate; no learner was timed.

## Changes to the text

- Left out: the column with English sound comparisons, the names of the consonants with their hints, "Twenty new letters", the minutes and the note about the play sign.
- Each letter now has a card: print, handwriting, one recorded word or name, and Anna Ohoiko's video, which opens inside the card.
- The six vowels are heard alone, then in three words each. кіт, кит and сік, сир, суп are compared by ear, with pictures.
- "Ukrainian has no articles", with one example.
- те́ма stands beside ма́ма, та́то, кіт and так, because Е was in none of the four. Exercise 10 counts суперма́ркет, not Украї́на: Ї is a letter of a later lesson.
- Added: "A word has as many syllables as it has vowels", because exercise 10 needs it.
- Added words, one for each letter that had none: банк, готель, ґудзик, екзамен, євро, журнал, зебра, Київ, лимон, меню, футбол, центр, чай, школа, борщ. They stand on the cards only and are not in the word list.
- Outside the exercises nothing tells the reader what to do. Credits are at the end.

`site/tests/unit/a1-lesson-01.test.tsx` fails when a production note, a description of a sound or an order outside an exercise comes back.

## Language checks

Forms of the added words: VESUM, all found. Stress: ULIF for every added word of two or more syllables.
All other forms and stress marks are those of the reviewed text.

## Sound

71 recordings in `site/public/audio/a1/lesson-01/`; each word, phrase and exercise item has one. No synthetic voice, nothing from a paid page.

| Voice | Recordings | Licence or source |
| --- | ---: | --- |
| Anna Ohoiko | 42 | free pages of ukrainianlessons.com |
| Halia Raptova, Shtooka | 16 | CC BY 3.0 US |
| Zhenia Muzyka, Shtooka | 7 | CC BY 3.0 US |
| Svitlana Churak, Shtooka | 2 | CC BY 3.0 US |
| Tohaomg, Lingua Libre | 3 (the vowels О and Е, Київ) | CC BY-SA 4.0 |
| Andriana, Lingua Libre | 1 (the vowel И) | CC0 |

Changes: silence cut, one loudness, saved as MP3. The address of every original is in `lesson.ts`.
`metro` and `yevro` are the last word of Anna Ohoiko's «станція метро» (`74_stantsiia_metro.mp3` from 0.775 s, with 0.03 s of fade-in) and «одне євро» (`64_odne_yevro.mp3` from 0.64 s). The Shtooka files sounded like «метру» and «євру».
кіт and кит are Anna Ohoiko’s `1.kit_.mp3` (0.080 to 0.630 s) and `63.kyt_.mp3` (0.150 to 0.710 s) from her page about animals. Halia Raptova’s і and и lie close together: her кит says кіт, and her дім was heard as дим. The vowels of nine pairs were measured on 25 December 2026, and Anna Ohoiko’s pair is the furthest apart (F1 293 and 392 Hz, F2 2475 and 2017 Hz). кит is not in `words.tsv`; here it stands with its meaning. сік and сир are Anna Ohoiko’s too, because Halia Raptova’s сир has the same narrow и.
`anna-hello` has one speaker, Anna Ohoiko, and one join: «Добрий день! Мене звати Анна.» is one take, the opening of her podcast episode 1-03 (30.42 to 32.82 s), and after 0.35 s comes «Як вас звати?» from her phrase page. No free recording was found that has all three sentences together.
Anna Ohoiko’s recordings come first, then Wikimedia Commons. No free recording of тема or Київ alone was found on her site. Київ is Tohaomg’s (0.28 to 0.86 s), because the end of the word was missing in Zhenia Muzyka’s.
зебра is Anna Ohoiko’s `36.zebra_.mp3` (0.29 to 0.98 s), and the vowel е is Tohaomg’s `Е.wav` (0.205 to 0.72 s). `tut` was made again from Anna Ohoiko’s `33_tut.mp3`, whole and only louder, because the earlier file could not be matched with its original beyond doubt.
`ya-tut` starts 0.48 s into Anna Ohoiko’s `Я-тут.wav`: before that a trace of «м» is heard.
In the browser each file loads, belongs to the word on its button, starts within 0.2 seconds and is equally loud within about 3 dB.
Consonants have no recording of their own: the free ones add a vowel, which would teach a wrong habit. A consonant is heard inside its word.

## Art

- Cover: a street in Kyiv with the signs РЕСТОРАН, КАВА and the metro М, and two people who greet each other. It is drawn for this lesson and has a day and a night (`scenes.ts`). The prints of parts 2, 4 and 5 come from the art register, `scene('bird-whistles')` and so on.
- Signs, food, cat and whale: drawn for this lesson (`pictures.ts`).
- One photo, the metro sign: [Kiev metro - metro sign.jpg](https://commons.wikimedia.org/wiki/File:Kiev_metro_-_metro_sign.jpg), Roland Geider, public domain, cropped.
- The ornaments come from the register of the design.

## Open

- On 26 December 2026 the sound check heard all 71 files: 66 good, none wrong. Five wait for a person: таксі, Київ, the vowel и, `you-dobryi-den` and `you-duzhe-pryiemno`. For the last three the check has no і of the same speaker to compare with.
- The videos load from YouTube's privacy address. That they play could not be proven on the build machine, because YouTube asks it to sign in.
- The handwriting is drawn for this lesson. A teacher should look at the letters named under “Handwriting”.
