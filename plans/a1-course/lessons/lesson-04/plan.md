# A1 lesson 4: Good day!

The title is the one in `plans/a1-course/lessons.tsv`. “Six letters, and a loaf of bread” stands under it.

Page and text: [`lesson.ts`](../../../../site/src/data/a1/lessons/lesson-04/lesson.ts), on the template of lesson 1. As in lesson 1 there is no second copy of the text. [`edit-notes.md`](edit-notes.md) keeps the changes and their reasons.
Afterwards the learner reads six more letters, knows what Ь does, hears a voiced from a voiceless consonant, buys bread politely, and answers Як справи?

## Situation

At noon Андрій buys bread in a small shop and says goodbye. On the street he meets his friend Марія, who smells the bread and asks where the shop is.
The two talks set the polite and the friendly side of Ukrainian next to each other: До́брий день! and До поба́чення! in the shop, Приві́т! and Бува́й! on the street.
До́брий день! has been known by ear since lesson 1. Here it becomes readable, and the last words copied by hand are those two.
The short passage in part 7 brings the day back without a new word.
The talk on the street is the main text of the lesson (20 Ukrainian words).

## Order

| Part | What the learner gets | Exercises | Minutes |
| --- | --- | --- | ---: |
| 1 Six letters | Б З Г Й Я Ь, each with print, handwriting, words and a video; Й and И; the two jobs of Я; five signs | 1 to 3 | 11 |
| 2 The soft sign | лі́тера and звук; what Ь does; ліс and лось, пан and кінь | 4, 5 | 6 |
| 3 Voiced and voiceless | four pairs of consonants, two pairs of words, the voiced end of a word | 6, 7 | 6 |
| 4 By hand | the shapes in italics, the six letters explained one by one, then traced; words with joins | 8 | 11 |
| 5 In the shop | the talk in the shop, до́брий, і, bread and salt | 9 | 6 |
| 6 A friend on the street | the main text: Як спра́ви?, the two ways to say goodbye | 10, 11 | 6 |
| 7 Names and friends | the name phrases in print, друг, по́друга, дру́зі, a short passage | 12, 13 | 6 |
| 8 Words from this lesson | to use, to recognise | 14 | 4 |
| 9 A short check | seven questions | 15 | 3 |

59 minutes together. This is an estimate; nobody has timed a learner. The letter videos on the cards are extra.

## Exercises

| Exercise | Type | Practises | Items |
| --- | --- | --- | ---: |
| 1 The odd one out | Quiz | the shapes of the six letters in words | 6 |
| 2 With Anna | WatchAndRepeat | saying the five letters that have a sound | 5 |
| 3 Is it true? | TrueFalse | reading a sentence against a picture; це and це не | 6 |
| 4 A forest or an elk? | Quiz | hearing hard and soft consonants | 4 |
| 5 With ь or without? | FillIn | spelling the soft sign by ear | 6 |
| 6 The last sound | GroupSort | voiced and voiceless at the end | 8 |
| 7 Which one is it? | Quiz | the pairs by ear, each word once | 4 |
| 8 Letters and words by hand | Handwriting | the six letters, joins, two words without help | 12 |
| 9 Your turn in the shop | DialogueBox | saying one’s own lines | 6 |
| 10 Phrases and meanings | MatchUp | five phrases | 5 |
| 11 On the street | Quiz | understanding the main text | 3 |
| 12 Andrii, Mariia and the bread | Quiz | understanding the short passage | 3 |
| 13 Sentences | Unjumble | word order | 5 |
| 14 Spelling | TypeWords | spelling by ear on Ukrainian keys | 6 |
| 15 Seven questions | Quiz | a look back at every part, handwriting included | 7 |

Fifteen exercises, ten types, 86 items. All types are the site’s own.
TrueFalse and Unjumble are not in lessons 1 and 2. Lesson 3 keeps Anagram, CountSyllables, PracticeStress, Order and ImageToLetter.
`scripts/a1_course/exercises.py` has a rule for both.
Exercise 13 gives the English sentence with each item, because Де сік і хліб? is as correct as Де хліб і сік?

## Words

All words that `words.tsv` gives lesson 4 are in the text, with добре and справа as PR #14267 moves them.
Back from earlier lessons: Ольга, це, не, а, там, тут, сік, кіт, рис, мама, тато, Дякую!, Будь ласка!, Привіт!, Як вас звати?, and from lesson 3 де, він, ти, Мене звати … and Як тебе звати?
To recognise only, because the letters or the pairs need them: син and суп (lessons 18 and 29 teach them for use), банк, готель, музей, йогурт, сіль, зуб, рис, голуб, ліс, лось, пан, кінь, голод, холод, плід, пліт, подруга, друзі, Бувай! (lesson 10 teaches it for use).
Printed Ukrainian uses only the letters of lessons 1 to 4. The two exceptions are Дякую! (ю) and До побачення! (ч), which the learner hears; the text says so.
магазин is a shop here; журнал comes in lesson 5. The text doesn’t say that магазин can never be anything else, because ULIF has a second noun.

Agreed with the writers of lessons 2 and 3: the people (Андрій and Марія here; Ніна, Олена and Оксана in lesson 2; Олена, Віра, Павло, Іван and Дмитро in lesson 3), the exercise types, and that lesson 4 is the first to mention the soft sign. Lesson 5 has no branch yet. It gets from here: я, день, друг, і, хліб, добрий, до побачення.

## Handwriting

The way of each letter follows І. А. Гусельнікова, «Мій перший зошит. Прописи. 1 клас» (to the primer of К. І. Пономарьова), part 1, Kharkiv: Ранок, 2019, ISBN 978-617-09-4687-4: з and З pp. 51–52, й and Й pp. 53–54, б and Б pp. 55–56, joins pp. 62–63.
Г, Я and Ь are not in part 1, and part 2 was not found. They follow the same author’s «Зошит-шаблон з письма. 1 клас», Ранок, 2018, ISBN 978-617-09-0135-4, which uses the same model letters.
The usual mistakes are the writer’s own.
Books print the same shapes in italics, so part 4 says how italic г and й look before it teaches the pen.

The drawings in `site/src/components/letterStrokes.ts` follow the copybook. Small **б** has its stroke from the bottom of the oval to the next letter, and **я** is written in one stroke.

## Language checks

Forms: VESUM, every word found. Stress: ULIF for every word of two or more syllables.
Meanings: ULIF. ліс is a forest, лось an elk, пан a gentleman, кінь a horse, плід a fruit, пліт a raft.
The dash in “Андрій і Марія — друзі”: Правопис 2019, § 161. A voiced consonant stays voiced at the end of a word: Вашуленко and Дубовик, grade 2, part 1, 2019, p. 10; Авраменко, grade 5, 2022, p. 101. The pair г and х: Кравцова, grade 4, part 1, 2021, p. 5.
The soft sign through pairs of words: Захарійчук, primer, part 1, 2025, p. 102. The two jobs of Я: the same, part 2, p. 40. Bread and salt: Біленко, Технології, grade 7, 2024, p. 163.
The talk in the shop is built on the source pack (PR #14276). The talk on the street is ours.

## Sound

Anna Ohoiko’s files continue `https://e786f826.delivery.rocketcdn.me/wp-content/uploads/`. All are linked from free pages of ukrainianlessons.com. “Uk-…” is a Shtooka file on Wikimedia Commons (CC BY 3.0 US), “Tohaomg” a Lingua Libre file there (CC BY-SA 4.0).

| Word | Voice | File |
| --- | --- | --- |
| Добрий день!, Привіт! | Anna Ohoiko | lesson 1 |
| Добрий день! (the shop assistant), Бувай! | Svitlana Churak | lesson 1, `Uk-бувай.ogg` |
| будь ласка (please), Дякую!, До побачення! | Anna Ohoiko | `2022/04/8_bud_laska.mp3`, `9_diakuiu.mp3`, `23_do_pobachennia.mp3` |
| Будь ласка. (here you are), До побачення! (the shop assistant), Як тебе звати? | Zhenia Muzyka | `Uk-будь ласка.ogg`, `Uk-до побачення.ogg`, `Uk-Як тебе звати?.ogg` |
| Як справи?, А ти як? | Anna Ohoiko | podcast episode 1-01, 248.74 to 249.48 s and 263.67 to 264.42 s |
| Мене звати Анна. | Anna Ohoiko | podcast episode 1-03, one take, cut from `anna-hello` of lesson 1 |
| магазин | Anna Ohoiko | `2022/05/76_komisiinyi_mahazyn.mp3`, the second word |
| друг, подруга, друзі | Anna Ohoiko | `2022/05/70_druh_podruha_druzi.mp3`, cut into three |
| голуб, рис, хліб, йогурт, зуб | Anna Ohoiko | `2020/09/47.holub_.mp3`, `2022/05/38_rys.mp3`, `22_khlib.mp3`, `45_yohurt.mp3`, `58_zub.mp3` |
| там, це, він | Anna Ohoiko | her pages on places and on language, `2022/04/50_vin.mp3` |
| я, день, син, де, банк, готель, музей, суп, сік, кіт, мама, тато, тут, Андрій, Ольга, Як вас звати?, а, о, і | as in lesson 1 | lesson 1 |
| ліс, лось, пан, кінь, голод, холод, плід, пліт | Halia Raptova | `Uk-ліс.ogg` and so on; every pair has one voice |
| добрий, добре, літера, звук | Halia Raptova | `Uk-добрий.ogg` and so on |
| Марія, сіль | Zhenia Muzyka | `Uk-Марія.ogg`, `Uk-сіль.ogg` |
| Наталя | Tohaomg | `LL-Q8798 (ukr)-Tohaomg-Наталя.wav` |
| Letter videos | Anna Ohoiko | YouTube: Б `V1hxBE_JbGg`, З `BhASNxitC1A`, Г `gVnclpSI0DU`, Й `aq0cjB90s3w`, Я `yhSAf41LX8I`, Ь `cJlal8XKBxo` |

Four sentences are joined from single recordings, each time of one speaker: “Хліб, будь ласка.” and “Дякую! До побачення!” (Anna Ohoiko), “Де хліб і сік?” and “Це магазин, а не банк.” (Halia Raptova).
No recording of the talk on the street exists, so each word or set phrase of it is a button of its own. A computer voice reads nothing.

Pairs that were tried and left out: рис and рись (two speakers), булка and булька (two speakers), гриб and грип, коза and коса (the sound check doubts коса), мол and моль (VESUM has моль only as the unit of chemistry), бар and пар, день and пень (the recording of пень sounds like «пинь»).
Two sound models heard every new file. Each word was heard as itself, each pair differs in its consonant, and no word stops before its sound has faded.

## Drawings

All from `site/src/trail-post/art/register.json`. Lessons 1 to 3 use none of them.

| Place | Drawing | Source |
| --- | --- | --- |
| Cover | `apples-and-jug`, a loaf and apples beside a jug | [Jug, early 20th century, KN-21707](https://honchar.org.ua/collections/detail/1128), Malyi Rozhyn |
| 3 Voiced and voiceless | `twin-pots`, two pots with one handle, for the pairs | [Twin pots by Vasyl Shostopalets, 1872, KN-8060](https://honchar.org.ua/collections/detail/519), Sokal |
| 6 A friend on the street | `market-tram`, a tram, a tower and a stall | [Decorated egg “Fish”, 1950–1980, NDF-3189](https://honchar.org.ua/collections/detail/1357), Ivano-Frankivsk region |

The pictures of the exercises (forest, elk, gentleman, horse, pigeon, bread, tooth) and the five signs are drawn for this lesson, in [`pictures.ts`](../../../../site/src/data/a1/lessons/lesson-04/pictures.ts).

## Open

- Exercise 1 is a quiz, not OddOneOut. That component takes the language of its buttons from the site, and a lesson needs them in English.
- The stress model hears «дяку́ю» in Anna Ohoiko’s Дя́кую!, in this lesson and in lesson 2. ULIF has дя́кую, and a person has to listen once.
- Anna Ohoiko’s six letter videos open in the page. YouTube asked the test browser to prove that it isn’t a robot, so nobody has seen them play there.
