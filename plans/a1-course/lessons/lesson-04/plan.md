# A1 lesson 4: Good day!

The title is the one in `plans/a1-course/lessons.tsv`. “Six letters, bread and juice” stands under it.

Page and text: [`lesson.ts`](../../../../site/src/data/a1/lessons/lesson-04/lesson.ts), on the template of lesson 1. As in lesson 1 there is no second copy of the text. [`edit-notes.md`](edit-notes.md) keeps the changes and their reasons.
Afterwards the learner reads six more letters, knows what Ь does, hears a voiced from a voiceless consonant, buys bread and juice politely, answers Як справи?, and understands where someone is.

## Situation

Two small scenes; the owner decided the new conversations, and no word of them changes without the owner.

In the shop, at noon. Андрій asks for bread, the shop assistant asks if that is all, and he remembers the juice.

| Who | Line |
| --- | --- |
| Shop assistant | До́брий день! |
| Андрій | До́брий день! Хліб, будь ла́ска. |
| Shop assistant | Це все? |
| Андрій | І сік. |
| Shop assistant | Ось хліб, а ось сік. |
| Андрій | Дя́кую! До поба́чення! |
| Shop assistant | До поба́чення! |

On the street, away from the shop. Марія is looking for their friend Віра, whom the learner knows from lesson 3; Андрій saw her a minute ago.

| Who | Line |
| --- | --- |
| Марія | Приві́т! Як спра́ви? |
| Андрій | Приві́т! До́бре. А ти як? |
| Марія | До́бре! А де Ві́ра? |
| Андрій | Вона там, де банк. |
| Марія | Дя́кую! |

The two talks set the polite and the friendly side of Ukrainian next to each other: До́брий день! and До поба́чення! in the shop, Приві́т! on the street.
До́брий день! has been known by ear since lesson 1. Here it becomes readable, and the last words copied by hand are those two. The page translates it as “Hello!”, as lesson 1 does; the literal meaning, “good day”, stands once, in part 5. The title of the lesson keeps “Good day!”.
The short passage in part 8 goes on from there, on the same street: Андрій still stands there with the bread and the juice, and Марія has just joined Віра by the bank. So тут and там are true. It has no new word.

**First the pieces, then the whole.** Each line stands in the story with its own button and its English meaning; after that the whole conversation is played as a normal conversation. This holds for the shop and for the street. “Як справи?” and “Добре!” are explained as two phrases before the street. До́брий день! and the second До поба́чення! need only their buttons. The table of a whole conversation has the lines and what people do, not the English again. The unit test checks this order.

The talk on the street is the main text of the lesson (17 Ukrainian words).

## Order

| Part | What the learner gets | Exercises | Minutes |
| --- | --- | --- | ---: |
| 1 Six letters | Б З Г Й Я Ь, each with print, handwriting, words and a video; Й and И; the two jobs of Я; five signs | 1 to 3 | 11 |
| 2 The soft sign | лі́тера and звук; what Ь does; ліс and лось, пан and кінь | 4, 5 | 6 |
| 3 Voiced and voiceless | what voiced and voiceless mean, four pairs of consonants, two pairs of words (го́луб and хо́лодно for the first letter, плід and пліт), the voiced end of a word | 6, 7 | 6 |
| 4 By hand | the shapes in italics, the six letters explained one by one, then traced; words with joins | 8 | 11 |
| 5 In the shop | the lines one by one with до́брий, і, ось and а; the whole conversation; bread and salt | 9 | 7 |
| 6 A friend on the street | як, Як спра́ви? with its reply; the lines of the street one by one | 10 | 6 |
| 7 The whole conversation | the main text | 11 | 3 |
| 8 Names and friends | the name phrases in print, друг, по́друга, дру́зі, the dash between two nouns, a short passage, а не | 12, 13 | 6 |
| 9 Words from this lesson | to use, to recognise | 14 | 4 |
| 10 A short check | eight questions | 15 | 3 |

63 minutes together. This is an estimate; nobody has timed a learner. The letter videos on the cards are extra.

## Exercises

| Exercise | Type | Practises | Items |
| --- | --- | --- | ---: |
| 1 The odd one out | Quiz | the shapes of the six letters in words | 6 |
| 2 With Anna | WatchAndRepeat | saying the five letters that have a sound | 5 |
| 3 Is it true? | TrueFalse | reading a sentence against a picture; це and це не | 6 |
| 4 A forest or an elk? | Quiz | hearing hard and soft consonants | 4 |
| 5 With ь or without? | FillIn | spelling the soft sign by ear | 6 |
| 6 The last sound | GroupSort | voiced and voiceless at the end | 8 |
| 7 Which one is it? | Quiz | Г or Х at the start of го́луб and хо́лодно; плід or пліт; each word once | 4 |
| 8 Letters and words by hand | Handwriting | the six letters, joins, two words without help | 12 |
| 9 Your turn in the shop | DialogueBox | saying one’s own lines | 8 |
| 10 Phrases and meanings | MatchUp | five phrases of the two scenes | 5 |
| 11 On the street | Quiz | understanding the main text: who looks for whom, where Віра is, and how one says thanks | 3 |
| 12 Who is where? | Quiz | understanding the short passage | 3 |
| 13 Sentences | Unjumble | word order | 5 |
| 14 Spelling | TypeWords | spelling by ear on Ukrainian keys | 6 |
| 15 Eight questions | Quiz | a look back at every part, handwriting included | 8 |

Fifteen exercises, ten types, 90 items. All types are the site’s own.
TrueFalse and Unjumble are not in lessons 1 and 2. Lesson 3 keeps Anagram, CountSyllables, PracticeStress, Order and ImageToLetter.
`scripts/a1_course/exercises.py` has a rule for both.
Exercise 13 gives the English sentence with each item, because Ось сік, а ось хліб. is as correct as Ось хліб, а ось сік.

## Words

All words that `words.tsv` gives lesson 4 are in the text, with добре and справа as PR #14267 moves them.
Back from earlier lessons: Віра, Ольга (only as an example for ь), це, не, а, там, тут, сік, кіт, рис, мама, тато, Дякую!, Будь ласка!, Привіт!, Як вас звати?, and from lesson 3 де, він, ти, Мене звати … and Як тебе звати?
To recognise only, because the letters or the pairs need them: син and суп (lessons 18 and 29 teach them for use), банк, готель, музей, йогурт, сіль, зуб, рис, голуб, ліс, лось, пан, кінь, холодно (lesson 68 teaches it for use), плід, пліт, подруга, друзі, ось (lesson 25 teaches it for use), як (lesson 7 teaches it for use) and the question Це все? (lesson 32 teaches весь).
Printed Ukrainian uses only the letters of lessons 1 to 4. The two exceptions are Дякую! (ю) and До побачення! (ч), which the learner hears; the text says so.
магазин is a shop here; журнал comes in lesson 5. The text doesn’t say that магазин can never be anything else, because ULIF has a second noun.

Agreed with the writers of lessons 2 and 3: the people (Андрій, Марія and Віра here; Ніна, Олена and Оксана in lesson 2; Олена, Віра, Павло, Іван and Дмитро in lesson 3), the exercise types, and that lesson 4 is the first to mention the soft sign. Lesson 5 has no branch yet. It gets from here: я, день, друг, і, хліб, добрий, до побачення.

## Handwriting

The way of each letter follows І. А. Гусельнікова, «Мій перший зошит. Прописи. 1 клас» (to the primer of К. І. Пономарьова), part 1, Kharkiv: Ранок, 2019, ISBN 978-617-09-4687-4: з and З pp. 51–52, й and Й pp. 53–54, б and Б pp. 55–56, joins pp. 62–63.
Г, Я and Ь are not in part 1, and part 2 was not found. They follow the same author’s «Зошит-шаблон з письма. 1 клас», Ранок, 2018, ISBN 978-617-09-0135-4, which uses the same model letters.
The usual mistakes are the writer’s own.
Books print the same shapes in italics, so part 4 says how italic г and й look before it teaches the pen.

The drawings in `site/src/components/letterStrokes.ts` follow the copybook. Small **б** has its stroke from the bottom of the oval to the next letter, and **я** is written in one stroke.

## Language checks

Forms: VESUM, every word found. Stress: ULIF for every word of two or more syllables.
Meanings: ULIF. ліс is a forest, лось an elk, пан a gentleman, кінь a horse, плід a fruit, пліт a raft, голуб a pigeon, холодно “it’s cold”.
The dash in “Андрій і Марія — друзі”: Правопис 2019, § 161. A voiced consonant stays voiced at the end of a word: Вашуленко and Дубовик, grade 2, part 1, 2019, p. 10; Авраменко, grade 5, 2022, p. 101. The pair г and х: Кравцова, grade 4, part 1, 2021, p. 5.
The soft sign through pairs of words: Захарійчук, primer, part 1, 2025, p. 102. The two jobs of Я: the same, part 2, p. 40. Bread and salt: Біленко, Технології, grade 7, 2024, p. 163.
ось points to something near, mostly with a gesture: ULIF, synonyms of ОСЬ, third group.
The course owner decided the new conversations.

## Sound

Two kinds of recordings: Anna Ohoiko’s, and the computer voices Achernar, Leda and Puck. Recordings by other people are no longer used.
Anna Ohoiko’s files continue `https://e786f826.delivery.rocketcdn.me/wp-content/uploads/`. All are linked from free pages of ukrainianlessons.com.

| Word | Voice | File |
| --- | --- | --- |
| Дякую!, До побачення! | Anna Ohoiko | `2022/04/9_diakuiu.mp3`, `23_do_pobachennia.mp3` |
| Як справи?, А ти як? | Anna Ohoiko | podcast episode 1-01, 248.74 to 249.48 s and 263.67 to 264.42 s |
| як | Anna Ohoiko | `2022/04/40_yak.mp3`, the file of lesson 8 |
| Мене звати Анна., Як тебе звати? | Anna Ohoiko | podcast episode 1-03 |
| друг, подруга, друзі | Anna Ohoiko | `2022/05/70_druh_podruha_druzi.mp3`, cut into three |
| голуб, рис, хліб, йогурт, зуб | Anna Ohoiko | `2020/09/47.holub_.mp3`, `2022/05/38_rys.mp3`, `22_khlib.mp3`, `45_yohurt.mp3`, `58_zub.mp3` |
| там, це | Anna Ohoiko | her pages on places and on language |
| ось | Anna Ohoiko | `2022/04/39_os.mp3`, from her page on basic needs; the quiet at both ends is shorter and the level is that of her other words |
| я, день, син, банк, готель, музей, сік, кіт, тут, Добрий день!, Привіт!, Як вас звати? | Anna Ohoiko | lesson 1 |
| суп | Anna Ohoiko | `2022/05/42_sup.mp3`, from her page on food |
| добрий, добре, холодно | Anna Ohoiko | `2018/09/3_dobryj.mp3`, `4_dobre.mp3`, `2_kholodno.mp3`, from her page on adjectives and adverbs |
| магазин | Anna Ohoiko | `2016/10/5_magazyn.mp3`, from her page on the town; the quiet before the word is shorter |
| Будь ласка! | Anna Ohoiko | the file `you-are-welcome.mp3` of lesson 2, kept here too |
| Андрій, Віра, Ольга, вас, не, і | Leda | files of this lesson, so that it can go online before lessons 1 and 2 |
| the shop | Leda and Puck | one take of the whole conversation; every line is cut from it |
| the street | Achernar, who is Mariia, and Puck | one take of the whole conversation; every line is cut from it |
| the other words and sentences | Leda | [`voices.tsv`](voices.tsv) gives the reason for each single word |
| Letter videos | Anna Ohoiko | YouTube: Б `V1hxBE_JbGg`, З `BhASNxitC1A`, Г `gVnclpSI0DU`, Й `aq0cjB90s3w`, Я `yhSAf41LX8I`, Ь `cJlal8XKBxo` |

The two words of a pair (ліс and лось, пан and кінь, голуб and холодно, плід and пліт) have one voice, because an exercise tells them apart by ear. голуб and холодно differ after the first three sounds too, so the exercise asks only for the first letter.
[`recordings.tsv`](recordings.tsv) names the model and the take of each computer recording.

Pairs that were tried and left out: рис and рись, булка and булька, гриб and грип, коза and коса, мол and моль (VESUM has моль only as the unit of chemistry), бар and пар, день and пень.
Lesson 5 plays “Андрій і Марія — друзі.”, lesson 6 літера and звук, and both play Марія from this folder, so these files keep their names.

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
- The lesson goes online before the new editions of lessons 1 and 2. From lesson 1 it plays only recordings by Anna Ohoiko that are public already.
- Anna Ohoiko’s six letter videos open in the page. YouTube asked the test browser to prove that it isn’t a robot, so nobody has seen them play there.
