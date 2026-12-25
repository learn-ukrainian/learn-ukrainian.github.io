# A1 lesson 4: Good day!

The title is the one in `plans/a1-course/lessons.tsv`. “Six letters, and a loaf of bread” stands under it.

Text: [`lesson.md`](lesson.md), complete. The page is [`lesson.ts`](../../../../site/src/data/a1/lessons/lesson-04/lesson.ts), on the template of lesson 1. [`edit-notes.md`](edit-notes.md) lists where the two look different.
Afterwards the learner reads six more letters, knows what Ь does, hears a voiced from a voiceless consonant, buys bread politely, and answers Як справи?

## Situation

At noon Андрій buys bread in a small shop and says goodbye. On the street he meets his friend Марія, who smells the bread and asks where the shop is.
The two talks set the polite and the friendly side of Ukrainian next to each other: До́брий день! and До поба́чення! in the shop, Приві́т! and Бува́й! on the street.
До́брий день! has been known by ear since lesson 1. Here it becomes readable, and the last words copied by hand are those two.
The reading in part 6 brings the day back without a new word.

## Order

| Part | What the learner gets | Exercises | Minutes |
| --- | --- | --- | ---: |
| 1 Six letters | Б З Г Й Я Ь, each with print, handwriting, words and a video; Й and И; the two jobs of Я; five signs | 1 to 3 | 12 |
| 2 The soft sign | лі́тера and звук; what Ь does; рис and рись, бу́лка and бу́лька | 4, 5 | 6 |
| 3 Voiced and voiceless | four pairs of consonants, three pairs of words, the voiced end of a word | 6, 7 | 7 |
| 4 By hand | the six letters explained one by one, then traced; words with joins | 8 | 11 |
| 5 In the shop | the talk in the shop, до́брий, і, bread and salt | 9 | 6 |
| 6 A friend on the street | Як спра́ви?, the two ways to say goodbye, the name phrases in print, друг, по́друга, дру́зі, a short reading | 10 to 12 | 10 |
| 7 Words from this lesson | to use, to recognise | 13 | 4 |
| 8 A short check | six questions | 14 | 2 |

58 minutes together. This is an estimate; nobody has timed a learner. The letter videos on the cards are extra.

## Exercises

| Exercise | Type | Practises | Items |
| --- | --- | --- | ---: |
| 1 The missing letter | Quiz | the shapes of the six letters in words | 6 |
| 2 With Anna | WatchAndRepeat | saying the five letters that have a sound | 5 |
| 3 Is it true? | TrueFalse | reading a sentence against a picture; це and це не | 6 |
| 4 Rice or a lynx? | Quiz | hearing hard and soft consonants | 4 |
| 5 With ь or without? | FillIn | spelling the soft sign by ear | 6 |
| 6 The last sound | GroupSort | voiced and voiceless at the end | 8 |
| 7 Which one is it? | Quiz | the pairs by ear | 5 |
| 8 Letters and words by hand | Handwriting | the six letters, joins, two words without help | 12 |
| 9 Your turn in the shop | DialogueBox | saying one’s own lines | 6 |
| 10 Phrases and meanings | MatchUp | five phrases | 5 |
| 11 Sentences | Unjumble | word order | 5 |
| 12 On the street | Quiz | understanding the reading | 3 |
| 13 Spelling | TypeWords | spelling by ear on Ukrainian keys | 6 |
| 14 Six questions | Quiz | a look back | 6 |

Fourteen exercises, ten types, 83 items. All types are the site’s own.
TrueFalse and Unjumble are not in lessons 1 and 2. Lesson 3 keeps Anagram, CountSyllables, PracticeStress, Order and ImageToLetter.
`scripts/a1_course/exercises.py` has a rule for both.
Exercise 11 gives the English sentence with each item, because Де сік і хліб? is as correct as Де хліб і сік?

## Words

All words that `words.tsv` gives lesson 4 are in the text, with добре and справа as PR #14267 moves them.
Back from earlier lessons: Ольга, це, не, а, там, тут, сік, кіт, рис, мама, тато, Дякую!, Будь ласка!, Привіт!, Як вас звати?, and from lesson 3 де, він, ти, Мене звати … and Як тебе звати?
To recognise only, because the letters or the pairs need them: син and суп (lessons 18 and 29 teach them for use), банк, готель, музей, йогурт, сіль, зуб, рис, рись, булка, булька, гриб, грип, коза, коса, голод, холод, подруга, Бувай! (lesson 10 teaches it for use).
Printed Ukrainian uses only the letters of lessons 1 to 4. The two exceptions are Дякую! (ю) and До побачення! (ч), which the learner hears; the text says so.
магазин is a shop here; журнал comes in lesson 5. The text doesn’t say that магазин can never be anything else, because ULIF has a second noun.

Agreed with the writers of lessons 2 and 3: the people (Андрій and Марія here; Ніна, Олена and Оксана in lesson 2; Олена, Віра, Павло, Іван and Дмитро in lesson 3), the exercise types, and that lesson 4 is the first to mention the soft sign. Lesson 5 has no branch yet. It gets from here: я, день, друг, і, хліб, добрий, до побачення.

## Handwriting

The way of each letter follows І. А. Гусельнікова, «Мій перший зошит. Прописи. 1 клас» (to the primer of К. І. Пономарьова), part 1, Kharkiv: Ранок, 2019, ISBN 978-617-09-4687-4: з and З pp. 51–52, й and Й pp. 53–54, б and Б pp. 55–56, joins pp. 62–63.
Г, Я and Ь are not in part 1, and part 2 was not found. They follow the same author’s «Зошит-шаблон з письма. 1 клас», Ранок, 2018, ISBN 978-617-09-0135-4, which uses the same model letters.
The usual mistakes are the writer’s own. A teacher should confirm them.

The drawings in `site/src/components/letterStrokes.ts` follow the copybook. Small **б** has its stroke from the bottom of the oval to the next letter, and **я** is written in one stroke.

## Language checks

Forms: VESUM, every word found. Stress: ULIF for every word of two or more syllables. For коса the noun is коса́; ко́са is the adjective.
Meanings: ULIF; рись is the animal (an animate noun there), булька a bubble.
The dash in “Андрій і Марія — друзі”: Правопис 2019, § 161. A voiced consonant stays voiced at the end of a word: Вашуленко and Дубовик, grade 2, part 1, 2019, p. 10; Авраменко, grade 5, 2022, p. 101. The pair г and х: Кравцова, grade 4, part 1, 2021, p. 5.
The soft sign through pairs, рис and рись among them: Захарійчук, primer, part 1, 2025, p. 102. The two jobs of Я: the same, part 2, p. 40. Bread and salt: Біленко, Технології, grade 7, 2024, p. 163.
The talk in the shop is built on the source pack (PR #14276). The talk on the street is ours.

## Sound

Anna Ohoiko’s files continue `https://e786f826.delivery.rocketcdn.me/wp-content/uploads/`. All are linked from free pages of ukrainianlessons.com. “Uk-…” is a Shtooka file on Wikimedia Commons (CC BY 3.0 US), “Tohaomg” a Lingua Libre file there (CC BY-SA 4.0).

| Word | Voice | File |
| --- | --- | --- |
| Добрий день!, Привіт! | Anna Ohoiko | `2022/04/1_dobryi_den.mp3`, `2_pryvit.mp3` |
| Добрий день! (the shop assistant) | Svitlana Churak | `Uk-добрий день.ogg` |
| будь ласка (please), Будь ласка. (here you are) | Anna Ohoiko, Zhenia Muzyka | `2022/04/8_bud_laska.mp3`, `Uk-будь ласка.ogg` |
| Дякую!, До побачення! | Anna Ohoiko | `2022/04/9_diakuiu.mp3`, `23_do_pobachennia.mp3` |
| До побачення! (the shop assistant) | Zhenia Muzyka | `Uk-до побачення.ogg` |
| Мене звати …, Як вас звати? | Anna Ohoiko | `2022/04/12_mene_zvaty.mp3`, `13_yak_vas_zvaty.mp3` |
| Як тебе звати? | Zhenia Muzyka | `Uk-Як тебе звати?.ogg`, as in lesson 3 |
| я, день, син, де, він | Anna Ohoiko | `2022/04/48_ya.mp3`, `88_den.mp3`, `71_syn.mp3`, `32_de.mp3`, `50_vin.mp3` |
| банк, готель, музей | Anna Ohoiko | `2022/05/45_bank.mp3`, `58_hotel.mp3`, `64_muzei.mp3` |
| хліб, йогурт, суп, сік, зуб | Anna Ohoiko | `2022/05/22_khlib.mp3`, `45_yohurt.mp3`, `42_sup.mp3`, `50_sik.mp3`, `58_zub.mp3` |
| Як справи?, Бувай! | Svitlana Churak | `Uk-як справи.ogg`, `Uk-бувай.ogg` |
| магазин, друг, подруга, друзі, добрий, добре, і, літера, звук | Halia Raptova | `Uk-магазин.ogg` and so on, one file each |
| рис, булька, гриб, грип, коза, коса, голод, холод, кіт | Halia Raptova | `Uk-рис.ogg` and so on; the three pairs of part 3 have one voice |
| Андрій, Марія, Ольга, сіль | Zhenia Muzyka | `Uk-Андрій.ogg`, `Uk-Марія.ogg`, `Uk-Ольга.ogg`, `Uk-сіль.ogg` |
| рись, булка, Наталя | Tohaomg | `LL-Q8798 (ukr)-Tohaomg-рись.wav` and so on |
| Letter videos | Anna Ohoiko | YouTube: Б `V1hxBE_JbGg`, З `BhASNxitC1A`, Г `gVnclpSI0DU`, Й `aq0cjB90s3w`, Я `yhSAf41LX8I`, Ь `cJlal8XKBxo` |

Two recordings behind one button: “Хліб, будь ласка.” is `22_khlib` and `8_bud_laska`, “Мене звати Андрій.” is `12_mene_zvaty` and `Uk-Андрій.ogg`, “Дякую! До побачення!” and “Дякую! Бувай!” likewise. Anna also has друг, подруга and друзі in one file, `2022/05/70_druh_podruha_druzi.mp3`, which the page job can cut.
The words that return in the sentences (це, не, а, там, тут, мама, тато) have the files of lesson 2.

## Drawings

All from `site/src/trail-post/art/register.json`. Lessons 1 to 3 use none of them.

| Place | Drawing | Source |
| --- | --- | --- |
| Cover | `apples-and-jug`, a loaf and apples beside a jug | [Jug, early 20th century, KN-21707](https://honchar.org.ua/collections/detail/1128), Malyi Rozhyn |
| 3 Voiced and voiceless | `twin-pots`, two pots with one handle, for the pairs | [Twin pots by Vasyl Shostopalets, 1872, KN-8060](https://honchar.org.ua/collections/detail/519), Sokal |
| 6 A friend on the street | `market-tram`, a tram, a tower and a stall | [Decorated egg “Fish”, 1950–1980, NDF-3189](https://honchar.org.ua/collections/detail/1357), Ivano-Frankivsk region |

The pictures of the exercises and the five signs are drawn for this lesson, in [`pictures.ts`](../../../../site/src/data/a1/lessons/lesson-04/pictures.ts).

## Open

- Exercise 1 is a quiz, not OddOneOut. That component takes the language of its buttons from the site, and a lesson needs them in English. It needs an `isUkrainian` property first, like the other exercises.
- **No person has listened to the recordings yet.** A speech recogniser heard every file, and [`receipt.json`](receipt.json) keeps what it heard. It doubts nine of this lesson’s own: булка, голод, гриб, грип, рись, сіль, Це, Як тебе звати? and йогурт. Short words often mislead it. Measured, each pair differs as it should: з, г and б have voice, с, х and п have none or less, and рись and булька have the brighter sound beside the consonant that a soft consonant gives.
- The joined sentences come from single words, sometimes in two voices. “Мене звати Андрій.” is one of them. The conversation on the street has a button for each word.
- Anna Ohoiko’s six letter videos open in the page. YouTube asked the test browser to prove that it isn’t a robot, so nobody has seen them play there.
- The usual slips in the handwriting are the writer’s own. A teacher should confirm them.
