# The first true line

A plan for the operator and the council, with a working demo. Card: agentic-machinery/machinery#3178.
Author: Claude Opus 5.6, 2026-12-22.

## What the learner sees

At the end of A1 lesson 4, after the last exercise, one sentence appears in large type:

> **А Дніпро — це наш батько.**
> Богдан Лепкий · «З-під Полтави до Бендер»

Under it: *Ти знаєш тут кожне слово.* (You know every word here.) It is true. The learner taps a word and sees its stress, its dictionary form and the lesson that taught it. They press «Перевір себе» (Check yourself) to compare their understanding with a short English version. One more button sends the words to practice.

Nobody shortened or simplified the sentence. A Ukrainian writer wrote it for Ukrainian readers, and a person in their fourth lesson can read it.

The lines grow with the course:

- **A1, lesson 19:** «Наша пісня ще живе!» (Franko)
- **A1, lesson 45:** «Щастя, а де ти живеш?» (Skovoroda)
- **A2, lesson 69:** «Можна все на світі вибирати, сину, / Вибрати не можна тільки Батьківщину.» (Symonenko)
- **B2, lesson 93:** four lines of Zhadan
- **C1, lesson 133:** the same Symonenko poem again, now a harder couplet

**What the learner can do afterwards:** open a page called «Що я вже можу читати?» (What can I read now?) and read real lines by writers they can name, without a dictionary and without a translation. By the end of A1 the demo set gives them 17 lines by 17 writers.

Open the demo: [`opus-first-true-line-prototype/index.html`](opus-first-true-line-prototype/index.html). It works from the file, on a phone and on a desktop. Move the lesson slider to see lines unlock.

## What I recommend

Approve the idea, and start with the smallest piece that a visitor can use:

1. **First: «Читай самостійно» (Read it yourself) on the biographies that are already published**, plus the page «Що я вже можу читати?». No lesson has to change, and it helps visitors who come for the writer and not for the course.
2. **Second: one line at the end of each A1 lesson**, when the new A1 edition is built.
3. **Then A2 and up**, one level at a time, each after an editor has chosen its lines.

One rule must hold everywhere: **the computer proposes, a person chooses.** I explain below why this is not optional.

## Does Ukrainian literature have enough lines? Yes

I searched the whole literature corpus, not a sample: 1,364,663 sentences. 129 author entries have at least one readable line. A line counts as readable only when the course has already taught **every word and every ending** in it.

| Level | Lines with no unknown word | With one unknown word | Lessons that unlock at least one new line |
|---|---:|---:|---:|
| A1 | 25,947 | 25,843 | 42 of 55 |
| A2 | 63,741 | 77,244 | 67 of 69 |
| B1 | 49,268 | 60,582 | 86 of 94 |
| B2 | 24,360 | 32,692 | 82 of 93 |
| C1 | 4,790 | 7,835 | 110 of 133 |
| C2 | 243 | 9,838 | 4 of 110 (no unknown word) |

Each line is counted once, at the lesson that unlocks it. Together 168,349 lines have no unknown word. 590 are open by A1 lesson 8 and 9,258 by A1 lesson 40.

Two cautions about these numbers:

- **They are a supply, not a result.** I read a random sample of 80 (40 from A1, 40 from A2–B1). About one in six was worth showing. That is my judgement alone, on a small sample.
- **Many lines bunch up at the last lesson of a level** (6,682 of the A1 lines). Words from the PULS level lists that no lesson plan names are counted as known only at the end of the level. The real lesson can be earlier, never later.

### Lines by writer and level

These are the writers in the demo. All 129 entries are in [`counts.tsv`](opus-first-true-line-prototype/counts.tsv).

| Writer | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---:|---:|---:|---:|---:|---:|
| Іван Франко | 1,875 | 4,574 | 3,133 | 1,292 | 247 | 79 |
| Богдан Лепкий | 1,225 | 3,480 | 2,457 | 1,625 | 201 | 34 |
| Ольга Кобилянська | 1,261 | 2,934 | 2,148 | 893 | 148 | 10 |
| Олександр Довженко | 1,346 | 2,632 | 1,994 | 910 | 145 | 0 |
| Борис Грінченко | 1,017 | 2,175 | 1,651 | 813 | 129 | 2 |
| Юрій Яновський | 406 | 1,396 | 1,346 | 550 | 90 | 0 |
| Валер'ян Підмогильний | 539 | 1,360 | 1,154 | 402 | 59 | 1 |
| Михайло Коцюбинський | 544 | 1,156 | 952 | 383 | 72 | 2 |
| Микола Вінграновський | 351 | 778 | 527 | 164 | 28 | 0 |
| Леся Українка | 268 | 663 | 565 | 267 | 61 | 2 |
| Ліна Костенко | 283 | 652 | 537 | 278 | 51 | 3 |
| Ігор Калинець | 228 | 593 | 537 | 155 | 38 | 0 |
| Тарас Шевченко | 207 | 469 | 407 | 398 | 42 | 5 |
| Володимир Сосюра | 219 | 505 | 342 | 228 | 37 | 0 |
| Олександр Олесь | 192 | 389 | 411 | 204 | 99 | 1 |
| Григорій Сковорода | 92 | 326 | 316 | 171 | 28 | 1 |
| Сергій Жадан | 190 | 383 | 251 | 69 | 9 | 0 |
| Євген Плужник | 129 | 292 | 283 | 77 | 22 | 3 |
| Павло Тичина | 125 | 263 | 192 | 133 | 30 | 0 |
| Григір Тютюнник | 87 | 187 | 134 | 47 | 7 | 0 |
| Василь Стус | 70 | 126 | 128 | 85 | 17 | 0 |
| Богдан-Ігор Антонич | 48 | 109 | 121 | 52 | 10 | 0 |
| Василь Симоненко | 39 | 123 | 72 | 44 | 9 | 0 |
| Нестор Літописець | 15 | 67 | 58 | 46 | 8 | 0 |
| Михайль Семенко | 5 | 11 | 15 | 11 | 1 | 0 |
| Василь Голобородько | 2 | 7 | 9 | 1 | 0 | 0 |

The corpus also holds modern scholars and foreign authors in translation. `counts.tsv` includes them, but they are not candidates for "a line by a Ukrainian writer". An editor's list of eligible authors is part of step 1.

## The 30 lines

Each is copied exactly from the corpus. "Passage" is the corpus chunk ID, which is the source locator. Stress marks and the word cards are in the demo.

| # | Lesson | Line | Writer, work | Passage | Why this one |
|---:|---|---|---|---|---|
| 1 | A1 3 | І я — це ти. | Микола Вінграновський, «Вогненна людина» | `75d77808_c0000` | Four tiny words from the first lessons already make a love poem. |
| 2 | A1 4 | А Дніпро — це наш батько. | Богдан Лепкий, «З-під Полтави до Бендер» | `396a00d2_c0038` | A river as a father: the learner meets the Dnipro as Ukrainians speak of it. |
| 3 | A1 9 | Чудова українська ніч. | Валер'ян Підмогильний, «Місто» | `71789f46_c0231` | Three words, one whole picture, from a novel about Kyiv. |
| 4 | A1 19 | Мабуть, мій дім не тут. | Богдан-Ігор Антонич, «Дім за зорею» | `773d379b_c0000` | Quiet doubt about where home is. Anyone living abroad will feel it. |
| 5 | A1 19 | Наша пісня ще живе! | Іван Франко, «Великі роковини» | `1332af12_c0002` | Defiance in four words. It still sounds true today. |
| 6 | A1 23 | Я люблю осінь. | Ольга Кобилянська, «Через кладку» | `ae614740_c0114` | The simplest full sentence in the set, and the learner can use it the same day. |
| 7 | A1 38 | Я вперше в житті люблю. | Ліна Костенко, «Любов Нансена» | `2f3535b8_c0000` | A plain confession from Kostenko, a poet the learner will meet again at B1. |
| 8 | A1 38 | Ціле море у небі і ціле небо у морі. | Михайло Коцюбинський, «Сон» | `8c148ca1_c0006` | A mirror sentence: the word order itself shows sea and sky changing places. |
| 9 | A1 40 | Земля — мати, вона нас любить... | Борис Грінченко, «Під тихими вербами» | `c2ba3eab_c0038` | A farmer's view of the land in words a child knows. |
| 10 | A1 45 | Щастя, а де ти живеш? | Григорій Сковорода, «Сад божественних пісень» (переклад сучасною мовою) | `23f53bc3_c0000` | A philosopher asks happiness for its address. Friendly, and deep enough for any age. |
| 11 | A1 45 | Щасливий, хто сни має милі! | Леся Українка, «Досвітні огні» | `7f56d441_c0000` | A quiet night line. The poem then turns to people who rise before dawn to work. |
| 12 | A1 52 | І буде правда на землі. | Тарас Шевченко, «І тут, і всюди — скрізь погано» | `d1b5c8a6_c0227` | Shevchenko's hope in five words. «Правда» is both truth and justice. |
| 13 | A1 53 | Я Ваші очі пам'ятаю,<br>Як музику, як спів. | Павло Тичина, «О, панно Інно…» | `a6a9997d_c0002` | Music and love in one comparison. |
| 14 | A1 55 | Моє старе пальто, скажи про все. | Василь Стус, «Моє перелицьоване пальто» | `f763697a_c0000` | Stus talks to an old coat: warm, odd and human. |
| 15 | A1 55 | І були три брати. | Нестор Літописець, «Повість врем'яних літ» (переклад Василя Яременка) | `de8d22c3_c0002` | The start of the story of Kyiv's founders, from a chronicle about nine hundred years old. |
| 16 | A1 55 | Сиджу і слухаю, як народжується вітер. | Григір Тютюнник, «Комета» | `6a7ff648_c0000` | One sentence that teaches how to be quiet. My favourite at A1. |
| 17 | A1 55 | Як мало треба, як багато можна... | Євген Плужник, «Порожній берег моря…» | `d1356456_c0008` | A thought to argue with, built from everyday words. |
| 18 | A2 17 | «Їж, грушко, мед, а нам дай груш!» | Василь Голобородько, «Грушка» | `ce72d49e_c0000` | A child's bargain with a pear tree. Playful, and full of commands. |
| 19 | A2 34 | З дітьми я дитина, з дорослими — доросла. | Ігор Калинець, «Пан Ніхто» | `3c7eba96_c0021` | A small riddle about who we are with other people. |
| 20 | A2 69 | Весна пливла до нас з Десни. | Олександр Довженко, «Зачарована Десна» | `f43f27ab_c0026` | Spring arrives by river. Dovzhenko's childhood in six words. |
| 21 | A2 69 | Яке прекрасне рідне слово!<br>Воно — не світ, а всі світи... | Володимир Сосюра, «До брата» | `10c47063_c0000` | Love of one's own language, with pride and without anger. |
| 22 | A2 69 | Можна все на світі вибирати, сину,<br>Вибрати не можна тільки Батьківщину. | Василь Симоненко, «Лебеді материнства» | `14ae3f8d_c0000` | A famous couplet about home. The learner now shares it with Ukrainians. |
| 23 | A2 69 | Тому я й люблю море, що на ньому кожна дорога нова і кожне місце — дорога. | Юрій Яновський, «Майстер корабля» | `f48a7d09_c0024` | The sea as freedom: every place on it is a road. |
| 24 | B1 76 | Початок книги, наче початок дощу. | Сергій Жадан, «Були слова, якими я говорив про людей та їхні історії...» | `7240a202_c0000` | A book begins the way rain does. The last line of a poem about words. |
| 25 | B1 94 | І хоч на світі сторони чотири,<br>я тут живу, бо я цей край люблю. | Ліна Костенко, «Майже переклад з провансальської» | `f26f1ccc_c0000` | The clearest answer to "why do you stay?" |
| 26 | B2 74 | Кохання не любить щирості —<br>Кохання любить гру. | Михайль Семенко, «Зорі реклам» | `ad65ea7c_c0000` | A cool, modern voice that disagrees with all the love lines before it. |
| 27 | B2 93 | А де нема любові і страждання,<br>Там не живе, не б'ється і життя… | Олександр Олесь, «Не нам, не нам, осміяним, сміятись» | `cae9ec6e_c0000` | A large idea about love and pain, in words that are mostly from A1. |
| 28 | B2 93 | Маєш тепер бачити за тих, хто не бачить,<br>Маєш тепер любити за тих, хто не любить,<br>Цієї зими навіть дерева стоять, неначе<br>вони теж втомилися, вони теж, як люди. | Сергій Жадан, «Тепер я буду твоїми очима» | `2f023290_c0000` | A living poet asks us to see for others, and to love for them. |
| 29 | C1 133 | Можна вибрать друга і по духу брата,<br>Та не можна рідну матір вибирати. | Василь Симоненко, «Лебеді материнства» | `14ae3f8d_c0000` | The return to the poem from A2: friend, brother, mother. |
| 30 | C2 85 | Попливла б я на схід сонця,<br>А від сходу до заходу,<br>Тим шляхом, що проложило<br>Ясне сонце через воду. | Леся Українка, «Тиша морська» | `fcfa03c6_c0000` | A golden path of sunlight on water. One new word opens a whole stanza. |

Two things in this list are deliberate:

- **Symonenko appears twice, from one poem.** The learner reads the first couplet at the end of A2 and returns for the second at the end of C1. Coming back to a known poem and understanding more is the best proof of progress we can offer.
- **The last line has one unknown word,** «проложити». This shows how lines work from B1 upwards.

The set leans towards A1 because that is where the idea is new. Kostenko, Ukrainka, Symonenko and Zhadan have two lines each; the 30 lines come from 26 writers.

## How a line is found

One script does it, in about a minute: [`find_lines.py`](opus-first-true-line-prototype/find_lines.py).

1. **Every word gets a lesson.** First the A1 vocabulary ledger, then the word lists in the A2–C2 lesson plans, then the PULS level lists.
2. **Every ending gets a lesson.** VESUM says which form a word is in. The course plans say which lesson teaches that form: «море» is known in A1 lesson 10, but «у морі» only in lesson 38.
3. **A line opens at its latest word or ending.** Long sentences and subordinate clauses wait for later lessons too.
4. **Unsafe text is dropped.** A line goes out if VESUM does not accept a form in it, or if its passage fails the language check (Russian letters, or too many unknown forms). Texts *about* an author are left out.

There is no language model in the search, so the same input always gives the same result.

### How the rule changes by level

| Level | What counts as readable | Size of the piece |
|---|---|---|
| A1–A2 | Every word and every ending taught | One sentence or a couplet |
| B1–B2 | Every ending taught, at most one new word | A stanza, or two or three sentences |
| C1–C2 | At most one new word per piece; older spelling and forms from C2 | A stanza or a paragraph |

I first planned "whole passages at 98% known words" for C1–C2. **The data shows that this is impossible.** A learner who knows every word in our course through C2 knows a median of 78% of the running words in a prose passage. Of 89,972 modern passages, 6 reach 95% and none reaches 98%.

Stanza-sized pieces do work. This is the number of verse pieces of 12 or more words, with no new word or exactly one:

| | A1 | A2 | B1 | B2 | C1 | C2 |
|---|---:|---:|---:|---:|---:|---:|
| Verse, no new word | 6 | 276 | 587 | 412 | 92 | 5 |
| Verse, one new word | 13 | 609 | 1,314 | 1,164 | 315 | 167 |

So C2 has enough for the course's 110 lessons, but only with one new word allowed, and with little room to be choosy. Prose adds 12 and 424.

This also tells us something about the whole course: finishing C2 does not yet mean reading a novel comfortably. Reading real lines from the first weeks is one honest way to work on that gap.

## How a line is chosen

The computer cannot do this part. My own first set of 30 shows it:

- **15 of the 30 needed a person to say what a word means there.** «Брати» is "brothers" in the Chronicle and "to take" in the dictionary's first entry.
- **7 of the first 36 lines I chose had good Ukrainian and the wrong context.** The independent checker found most of these problems, not me. One came from an editor's preface quoting someone else. One refrain returns in the same poem as Soviet propaganda. One was said by a character who is manipulating another.

So the editor follows five questions, in this order:

1. **Who is speaking?** Read the whole passage and the ones around it. Reject prefaces, quotations from others, propaganda, and words that mean something ugly in the scene.
2. **Does it stand alone?** A stranger must understand it without the plot.
3. **Is it worth remembering?** An image, a thought or a voice. "He did not answer" is readable and worthless.
4. **Does it sound like this writer?** Prefer lines that a Ukrainian reader would recognise or be glad to meet.
5. **Which reading is meant?** Record it for each word with more than one.

A second reader, from a different model family or a person, repeats question 1 for each line. Final approval stays with a human editor.

**Work per lesson.** At one good line in six, an editor reads roughly 330 candidates to fill 55 A1 lessons, and more if we want variety of authors. A model can prepare a shortlist, but not approve it.

## Where the lines appear

| Place | What the learner gets | Needs |
|---|---|---|
| Biography page, «Читай самостійно» | This person's lines that are open at the learner's level, and the lesson that opens the next one | An editor's lines for that person |
| «Що я вже можу читати?» | All open lines, by level and by writer | The same data |
| End of a lesson | One line, never graded, after the last exercise | The new A1 edition; later the other levels |
| History lessons | A line from a chronicle beside the event | Lines from Nestor, Velychko and Hrabianka |

The learner sets their level and lesson once. We store it in the browser only, like Practice Hub does now. Nobody needs an account.

### Biographies: how far this goes

The course lists 457 biographies. I checked who has their own words in our corpus:

- **70 people do.** 67 of them have at least one readable line by the end of A1, 69 by the end of A2, and all 70 by the end of B2. 53 have ten or more by the end of A1, so an editor has a real choice.
- **Thin cases** are Orlyk, Zerov, Drai-Khmara, Holoborodko, Lypynskyi, Shevelov, Kostomarov, Smotrytskyi, Voronyi and Voloshyn. Some may have no line good enough.
- **387 people have no text of their own in the corpus.** Many were painters, scientists, soldiers or singers. For them the block stays off the page until somebody finds a letter, diary or speech of theirs. We should not fill the gap with a weak line or an invented one.

A search for lines *about* those 387 people by surname gives at most 97 names, and it is unreliable: «Мороз» is a surname and also "frost". I do not recommend it.

### History

| Chronicle | A1 | A2 | B1 | B2 | C1 |
|---|---:|---:|---:|---:|---:|
| Nestor | 15 | 67 | 58 | 46 | 8 |
| Velychko | 15 | 88 | 75 | 45 | 17 |
| Hrabianka | 7 | 13 | 19 | 20 | 4 |

These are modern Ukrainian translations, and the page says so. At C2 the original can stand beside the translation.

## How it connects to what we already have

- **Word Atlas.** Each word on a card links to its Atlas page. Later an Atlas page can show "a line you can read with this word".
- **Practice Hub.** The button writes a normal custom deck, in the format Practice Hub already reads. Practice Hub cannot yet open one deck from a link, so the learner would have to pick it from the list. A direct link is a small addition there. I have not opened a demo deck in the live Practice Hub.
- **Text X-Ray** (Neon's proposal). X-Ray explains any text a learner pastes. If each word form also carries its lesson number, X-Ray can answer a new question: "From which lesson can I read this?" It is one extra field in data that X-Ray needs anyway.
- **The readings page.** Issue #14078 plans to turn it into an anthology. "What can I read now?" can be its front door, so we do not build two pages for one purpose.

## The smallest build

1. **One file of approved lines**, like [`chosen.json`](opus-first-true-line-prototype/chosen.json): passage, author, work, the line with stress, the chosen readings.
2. **One script** that checks each line against its source and computes its lesson. This exists.
3. **One page component**, used on biographies, on the "What can I read now?" page and in lessons.

It needs no server, no account, no database and no model at run time. When a lesson plan changes, we run the script again and the lessons update themselves.

## Independent check

Gemini 4 Neon High, a model from another family, checked every chosen line in three read-only rounds. It worked with the Sources tools: passage, speaker, language, every form in VESUM and ULIF, stress, title and English.

| Round | What it checked | Result |
|---|---|---|
| 1 | The first 30 lines: 257 words, 175 different forms | 0 forms missing in VESUM. 16 findings. |
| 2 | 6 replacements, 7 corrected lines, the page's Ukrainian text | 0 forms missing in VESUM. 8 findings. |
| 3 | 1 more replacement, 2 corrections, the changed page text | 0 forms missing in VESUM. 5 findings. |

**What I changed because of it:**

- **Seven lines replaced for context.** Ohiienko (the passage was an editor's preface), Malyshko (the refrain returns as Soviet propaganda), Dovzhenko's «Поема про море» (the scene celebrates flooding the Velykyi Luh), Kobylianska's «Земля» (a manipulative speaker), Sosiura's «Розстріляне безсмертя» (Soviet setting), a dull postscript by Skovoroda, and Olzhych's «Пророк» (cruel lines around a good image).
- **Stress corrected.** «Три бра́ти», not брати́: the stress moves after два, три and чотири. Also one stress mark, chosen by the verse rhythm, where ULIF allows two: захо́ду, шляхо́м, я́сне; and мабу́ть.
- **Titles corrected** for Tychyna, Pluzhnyk, Shevchenko, Ukrainka, Skovoroda and the Chronicle, and two English versions improved.
- **Page text made more natural.** «Твій останній рядок» sounded like "your last line ever"; it is now «Твій найновіший рядок».

**Where I did not follow it:**

- In round 3 it asked for «три брати́», against its own round 2. ULIF lists words alone, so it cannot show this shift. Avramenko's grade 10 textbook in our corpus gives the rule with this very word («брати — два брати»), and the Ohoiko lesson notes print «три бра́ти». I kept бра́ти.
- It suggested the plural «Постаті» for a menu label. The menu picks one person, so I kept «Постать».
- It asked for an English version of the Zhadan line. That line opens at B1, where the course gives no English.
- It noted harsh or foreign text near three lines that are clean themselves: Franko (ethnic stereotypes elsewhere in the passage), Shevchenko (Russian dates in the next poem) and Dovzhenko (a Russian song in the passage before). The lines stay. The page must never show the surrounding raw passage automatically.

**ULIF gaps.** Its local copy has no tables for personal pronouns, so вона, вони, воно, нас, нам, вас, хто, ньому could be checked only in VESUM. «Вибрать» and «нічого» were also missing as forms; «вибрать» is a literary short form of «вибрати».

Titles come from our corpus records. Neon could not confirm three of them inside the passages: «Через кладку», «До брата», «Пророк» (no longer used).

## Risks

- **A wrong context slips through.** This is the main risk. The answer is the two-reader rule above, and no automatic publishing.
- **The course order changes and a line opens too early.** The script recomputes the lesson at each build.
- **Repetition of the same few writers.** Samchuk and Honchar alone supply about a fifth of all lines. The editor needs a limit per writer and a list of writers who must appear.
- **Beginners find a line flat.** At A1 many readable lines are plain. If a lesson has no good line, it shows none. 13 of the 55 A1 lessons open no line of their own, so an earlier unused one can go there.
- **Missing public links.** The corpus stores no web address for these 30 passages. The page can name the author and work; a link for the reader has to be added by hand.

## Decisions I ask for

| Question | My recommendation |
|---|---|
| Where to start? | Published biographies and the "What can I read now?" page. Lessons follow with the new A1 edition. |
| Who approves lines? | One named human editor, after a second reader from another model family. Never automatic. |
| How strict? | A1–A2: no unknown word. From B1: at most one, explained by the Atlas. |
| English translation? | A1 only, hidden until the learner asks. From A2 there is none, as the course's language rules require. |
| Modern translations of old texts? | Yes, always labelled. Without them Skovoroda and Nestor are lost until C2. |
| People with no text of their own? | Show no block. Look for their letters and diaries as separate work. |

## How we will know it works

Ask ten beginners who have finished A1 lesson 19 to read five lines they have not seen. It works if at least eight of them can say what four of the five mean, without help. If they cannot, "you know every word" is not true in practice, and we must change the rule before adding more lines.

## What I did not check

- No learner has tried it.
- The lesson for each ending comes from my reading of the A1–B2 course plans. A course author should confirm it. C1 and C2 have no such plan, so few endings are placed there.
- The one-in-six rate and the choice of the 30 lines are one model's taste.
- The stress of «ньому» (Yanovskyi) is unmarked, because ULIF's local copy has no pronoun tables. For «воду» (Ukrainka) the ULIF table gives воду́; I kept во́ду because the verse rhythm needs it and ULIF itself has «лізти у во́ду».
- Skovoroda's modern text names no translator in our corpus. We need that name before publishing.
- The demo is not connected to the site. It has no automated tests of its own.
