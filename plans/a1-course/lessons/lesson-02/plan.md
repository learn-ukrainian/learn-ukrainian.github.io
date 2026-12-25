# A1 lesson 2: This is…

The title is the one in `plans/a1-course/lessons.tsv`. “Six letters, hard and soft” stands under it.

Text: [`lesson.md`](lesson.md), complete. The page is built from `site/src/data/a1/lessons/lesson-02/` with the template of lesson 1.
Afterwards the learner reads six more letters, says what something is and isn’t, asks “Is this…?”, answers yes or no, and can take a glass of juice politely.

## Situation

Nina visits Olena for the first time. Olena’s mum and dad are at home. Oksana, the other friend, is only named, because Dad mistakes Nina for her. The cat has no name.
Every sentence of the grammar comes from that evening: who is who, what is on the table, where the cat is, what the picture on the wall shows.
The evening comes back whole in “The whole evening”, 22 words without a new one.

## Order

| Part | What the learner gets | Exercises | Minutes |
| --- | --- | --- | ---: |
| 1 At Olena’s | це, а, тут, там in two lines | 1 | 5 |
| 2 Six letters | Н І Е С Ц Л, each with print, handwriting, a word and a video; five whole words | 2 to 5 | 13 |
| 3 Hard and soft | Н, Л, С, Ц before е and before і, four pairs by ear | 6, 7 | 7 |
| 4 Yes, no and not | ні and не, a question by voice, the whole evening | 8 to 11 | 11 |
| 5 Thank you | Дякую and the three uses of будь ласка | 12, 13 | 5 |
| 6 By hand | the six letters explained one by one, three joined words, then practice | 14 | 12 |
| 7 Words from this lesson | to use, to recognise | 15 | 4 |
| 8 A short check | five questions | 16 | 2 |

59 minutes together. This is an estimate; nobody has timed a learner. Part 6 is counted as in lesson 1: 5 minutes to read and watch, 7 to write. The six letter videos are extra.

## Exercises

| Exercise | Type | Practises | Items |
| --- | --- | --- | ---: |
| 1 Words you’ve met | MatchUp | the small words of lesson 1 and part 1 | 6 |
| 2 Capitals and small letters | MarkTheWords | the shapes of the six letters | 6 |
| 3 Which word is it? | Quiz | reading whole words by ear | 5 |
| 4 Letter order | Anagram | word and spelling | 5 |
| 5 Word stress | PracticeStress | hearing the stress | 6 |
| 6 Hard or soft? | GroupSort | the rule: the next letter decides | 8 |
| 7 The missing vowel | FillIn | hard and soft by ear, with е and і | 6 |
| 8 What’s in the picture? | Quiz | це and це не with a picture | 4 |
| 9 Ні or не? | Quiz | the two words in a sentence | 4 |
| 10 The whole evening | Quiz | understanding the reading | 3 |
| 11 Places in a city | Quiz | це and a name in real, longer speech | 3 |
| 12 What do you say? | Quiz | the right word for a situation | 3 |
| 13 A glass of juice | DialogueBox | saying one’s own lines | 5 |
| 14 Letters and words by hand | Handwriting | the six pairs of letters, joins, one word copied | 11 |
| 15 Spelling | TypeWords | spelling by ear on Ukrainian keys | 6 |
| 16 Five questions | Quiz | a look back | 5 |

Sixteen exercises, ten types, 86 items. All types are the site’s own.
“Fill in” stays with single words. A gap in a sentence would need a recording of that sentence, and there is none.

The English of “The whole evening” stands open after exercise 10, so that the learner tries the Ukrainian first and nothing on the page is folded.

## Words

All ten words that `words.tsv` gives lesson 2 are in the text. Back from lesson 1: мама, тато, тут, так, Привіт!, and the names Олена and Оксана. як does not come back here: я is not taught yet.
It also teaches там and мак: там in part 1, before exercise 1 asks for it, and мак in part 2. PR #14527 moves both to lesson 2 in `words.tsv`, because the page of lesson 1 has neither. The name Ніна is new as well.
Two words are extra, to recognise only, because the soft Л and Ц need one each: літо (`words.tsv`: lesson 70) and ціна (lesson 32).
Only letters of lessons 1 and 2 are printed in Ukrainian words, apart from Привіт!, Дякую! and Будь ласка!, which the learner hears.

## Sound

Addresses of Anna Ohoiko’s files continue `https://e786f826.delivery.rocketcdn.me/wp-content/uploads/`. All are linked from free pages of ukrainianlessons.com; nothing comes from a paid page.

| Word | Voice | File |
| --- | --- | --- |
| мама, тато | Anna Ohoiko | `2016/09/4_mama.mp3`, `2016/09/5_tato.mp3` |
| так, ні, Привіт! | Anna Ohoiko | `2022/04/5_tak.mp3`, `6_ni.mp3`, `2_pryvit.mp3` |
| тут, там, село | Anna Ohoiko | `2022/05/33_tut.mp3`, `34_tam.mp3`, `23_selo.mp3` |
| це | Anna Ohoiko | `2022/04/39_tse.mp3` |
| сік | Anna Ohoiko | `2022/05/50_sik.mp3` |
| Дякую! | Anna Ohoiko | `2022/04/9_diakuiu.mp3` |
| Будь ласка! (please, here you are) | Anna Ohoiko | `2022/04/8_bud_laska.mp3` |
| Будь ласка! (you’re welcome) | Anna Ohoiko | `2022/04/11_bud_laska.mp3` |
| літо | Anna Ohoiko | `2016/07/2-lito.mp3` |
| кіт, не, а, мак, кіно, ціна | Shtooka | Commons: `Uk-кіт.ogg`, `Uk-не.ogg`, `Uk-а.ogg`, `Uk-мак.ogg`, `Uk-кіно.ogg`, `Uk-ціна.ogg` |
| Ніна, Олена, Оксана | Shtooka | Commons: `Uk-Ніна.ogg`, `Uk-Олена.ogg`, `Uk-Оксана.ogg` |
| Exercise 11 | PodorozhiUA | <https://podorozhiua.com/wp-content/uploads/2018/08/1.3-4-audio.mp3>, 17 seconds |

- The recordings that lesson 1 does not have lie in `site/public/audio/a1/lesson-02/`. `scripts/a1_course/sound.py` found all of them whole and credited; [`receipt.json`](receipt.json) has the result for each file.
- A speech recogniser wrote down something else for five of them: кіно (“Кіну”), не (“Нее”), це (“С”), ціна (“Цінна”) and the Будь ласка! of “you’re welcome” (“Подласка”). Listen to these first. **No person has listened yet.**
- No free recording of the sentences was found. On the page every word of a sentence is its own button. So the learner reads that a question lives in the voice, but cannot hear «Це Оксана.» beside «Це Оксана?». A recording by a person would help most here.
- The PodorozhiUA licence (CC BY-NC-ND 4.0) allows the whole file with credit and no changes. The page has the original file, byte for byte. `sound.py` accepts the site as a source and does not judge its loudness or its first pause, because neither may be corrected. It is about 10 dB quieter than the other recordings.

## Drawings

| Place | Drawing | Source |
| --- | --- | --- |
| Cover | `painted-chest`, a cat on a painted chest | [Painted chest, 1909, KN-15872](https://honchar.org.ua/collections/detail/2964), used in the Chernivtsi region |
| 4 Yes, no and not | `windmill`, the picture on Olena’s wall | [Decorated egg “Windmills”, 1960s, NDF-2714](https://honchar.org.ua/collections/detail/1083), Novyi Dorohyn |
| Exercise 8 | a cat, a glass of juice, a poppy, a village | the glass from lesson 1; the other three are new, in `pictures.ts` |

Both prints are in the art register, which suggests them for units 5 and 8. They fit here because the text speaks about what they show.
The text names a windmill, a village and red flowers. Only the day version of `windmill` has poppies in its description, so it stays on the page at night too.

## Handwriting

Part 6 has the shape of the handwriting part of lesson 1: capital, small letter, the join with the next letter, a usual slip, then three joined words, and the practice directly after them. The order is І, Л, Ц, Н, С, Е, from the simplest stroke to the hardest.
On the page the block is `HandwritingGuide`. The words of `lesson.md`, the arrows and the drawing of each slip are in `letterGuides.ts`.

Source of the forms: І. А. Гусельнікова, «Мій перший зошит. Прописи. 1 клас. До „Букваря“ К. І. Пономарьової», Ранок, 2019. Part 1, pages 27–28 (І), 29–30 (Е), 31–32 (Л), 35–36 (С), 37–38 (Н); part 2, pages 34 and 36 (Ц). Joins: the words on the same pages and the table in part 2, page 63.
The copybook shows forms, arrows and joins. **The usual slips are deduced from the forms, not taken from it**, and a teacher should look at them.

The six letters in `letterStrokes.ts` were compared with part 1 of this source and follow it now: І, Л, Н, С, Е, capital and small. Capital Н has its loop, and small н has three strokes with a level bar.
Part 2 was not at hand for the drawing. Ц and ц follow the text and the same author’s «Зошит-шаблон»; capital Ц should be compared with part 2, page 36.
Lesson 1 shows the same letters on its alphabet cards, so they changed there too.

## Language checks

- Forms: VESUM, every Ukrainian word found. The Sources text check on all sentences found no Russian shadow and no known learner error.
- Stress: ULIF. For Дякую it also knows a second verb with another stress; here it is дя́кувати.
- Hard and soft Н, Л, С, Ц: Большакова, grade 2, 2019, page 42; Заболотний, grade 5, 2023, page 75.
- “Here you are” for Будь ласка: Anna Ohoiko’s «Ось, будь ласка», “Here you go”. ULIF has the phrase without a meaning. “You’re welcome”: Ukrainian Lessons Podcast, lesson 54.
- The text and course rules of `scripts/a1_course` find nothing. Its rules for exercises, sound and links find nothing on the built page either.

## Open

- A person listens to every recording.
- A teacher looks at the handwriting part.
- A recording of «Це Оксана?» beside «Це Оксана.» would let the learner hear the question.
- Capital Ц: compare the drawing with part 2 of the copybook.
