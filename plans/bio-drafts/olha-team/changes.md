# Olha, team version: what the second author changed

First version: GPT-6.3 Astra (`olha-v2`, PR #14229, head `78976124`). Second author: Claude Opus 5.6.
Version 1 below means the second author's own earlier page (`olha-v1`, PR #14233).

## Share of the first version kept

Measured word by word against Astra's 43 paragraphs, before the review. The review changed 11 more of
Astra's words, so the two word shares below are now about 96 % and 64 %.

| Measure | Result |
| --- | ---: |
| Astra's paragraphs kept, in the same order | 43 of 43 |
| Kept without any change | 25 of 43 |
| Edited | 18 of 43 |
| Astra's words kept | 96.6 % |
| Astra's words as a share of the team story | 64.2 % |
| New paragraphs | 16 |
| Paragraphs in the team story | 59 in 8 parts (was 43 in 6) |

Six of the 18 edits (3, 12, 15, 22, 32, 55) are small repairs from the Ukrainian editor. The rest are described below.

Astra's opening at the grave, the three questions in the part titles, the thread of who may sit and
when, and the ending stay as they were.

## The story, by part

| Part | Kept | Added or changed | Why |
| --- | --- | --- | --- |
| I. Де наші друзі? | 1–3 | nothing, apart from one pronoun made clear (3) | It is the best opening of the two versions. |
| II. Човен на горі | 5–7, 9–13, 15–17 | 4: who the Derevlians were and what they paid. 8: what is known of Olha herself. 14: two opposite scholarly readings of «вже не воскресити». Edits: who Ihor was (5), the Derevlians’ question to him (6), the age of the chronicle and the lack of other witnesses (9), Olha's answer as direct speech (11), the number of dead (17). | The first version never said who the people were or how late the story was written down. 4 and 8 draw on version 1. 14 is new to both: version 1 gave only Chyzhevskyi's reading. |
| III. З кожного двору | 18–23 | Edits: Hrushevskyi's view that the rest is ornament and the saga parallel (18), the elders (23). | The chronicle lists the elders among the dead, and the first version left them out. The saga comes from version 1. |
| IV. Попіл | none, a new part | 24–28: the excavations at Korosten, what the archaeologists are sure of and what they call possible, why the town burns twice, and the travelling tale of the birds. | The only evidence outside the chronicle. Drawn from version 1 and checked again against the 2004 report. The Armenian parallel about Alexander is new to both. |
| V. Сани у Пскові | 29, 30, 32 | 31: «устави і уроки», the dues set by the prince’s power. 33: the seven empty years. Edit: the opening picks up the war after «Попіл» (29). The part has its own title now. | It explains what changed for the people after the war. Both ideas come from version 1. |
| VI. Коли можна було сісти | 34, 36, 38–40, 42, 43 | 35: the book of ceremonies. 37: the throne hall. 41: the five hundred coins. 44: the answer about the Pochaina. 45: Olha's golden plate in St Sophia. Edits: who speaks for the emperor (38), the dialogue of the second wooing (42). | All of it feeds Astra's own thread of rank and waiting. Drawn from version 1 and rewritten to fit. The plate is new to both versions. |
| VII. Олена | 47–51 | 46: the gods of Rus' and the first Christians of Kyiv. Edit: German chroniclers also name Constantinople (47). | 46 draws on version 1 and prepares the baptism. Without the edit, 47 hid evidence against Hrushevskyi's view. |
| VIII. Куди ти хочеш іти? | 52–59 | Edit: Sviatoslav's life on campaign (52). | One detail shows who he was before he says where he wants to live. |

## Around the story

| Section | Change | From |
| --- | --- | --- |
| Source notes | All 59 rewritten: a locator with a link, exact quotations, and the † mark where only the chronicle speaks. The first version gave locators without quotations. | form of the Danylo page; many quotations from version 1 |
| Name of the chronicle | «Повість минулих літ», the title used in the cited edition. | version 1 |
| Maps | Drawn on real coastlines and rivers. 22 stops instead of 10. | version 1, with Constantinople under one name |
| Years | The treaty of 944 added to Astra's nine entries, and 955 moved to the note on 957. | both |
| Dictionary | 19 words instead of 10, each with stress and source. | both |
| Family, world | Notes with roles; three dated events elsewhere. | version 1 |
| Звідки ми це знаємо | Astra's two paragraphs kept, and two added on the two Olhas of the chronicle and on the burnt layer. | both |
| Що залишилося невідомим | Seven open points instead of three. | both |
| Where the evidence disagrees | Astra's section kept in shorter form, with two more disputes. | first version |
| Pictures | Astra's cover, palace miniature and river photograph stay. The siege of Iskorosten, from a 15th-century miniature, is added. | both |
| Після розповіді | Astra's three open questions, word for word, in the card layout of the series. | first version |
| Visits, recordings | Two places and two recordings. | version 1 |

## After the first review

`gemini-4-neon-high` (task `cto-olha-v3-rv1`) asked for changes in eight places. All eight findings were right.
Paragraph numbers are the new ones. Where a number moved, the old one follows in brackets.

| Finding | Repair |
| --- | --- |
| F1. Map dates | The autumn of 945 moved from 4 to 5. A new stop at 9 (10) shows Kyiv in 945 during the revenge. «За літописом» now also stands at 7, 20 (21), 33 (34) and 57. The review named the first two; the last two are the same case. |
| F2. «Третя розмова» | «Ще одна розмова» at 44 (45). The chronicle itself has only one earlier conversation. |
| F3. The scholars interrupt the trap | The envoys return to the boat at the end of 11 (12), and the trap closes without a break. The two readings follow it at 14 (13). 15 (16) names Olha again. |
| F4. Three background paragraphs in a row | The oath and the first Christians moved from 9 to the opening of «Олена», 46, in a shorter form. 8 lost one «А», which would now have met another at the start of 9. |
| F5. An opening that hung in the air | 29 (30) starts from the war and keeps Astra's question as «Скільки?». |
| F6. The golden plate between baptism and name | It closes «Коли можна було сісти», 45 (47). The unexplained tribute is gone, with its quotation in the note. |
| F7. Dictionary links | «Данина» opens at 4 and «літопис» at 6, where the reader first meets them. All 19 words were checked. |
| F8. Notes | The digital texts of Hrushevskyi print «Ольга» and «прикрашенай». Notes 18 and 45 mark both corrections in brackets and say so. Note 26 quotes the silver. † added to note 4 and to Ihor, and for the same reason to note 46 and the year 944. |

## The cover

The owner chose one cover for every version of Olha: the photograph of the white statue on Mykhailivska Square, as in the first version.

| Item | Change |
| --- | --- |
| Cover | Both files, the alternative text, caption and credit come from `olha-v2` unchanged. They replace the portrait cut from the siege miniature. |
| Licence | [The Commons record](https://commons.wikimedia.org/wiki/File:Monument_to_Olga_of_Kyiv.jpg), read on 23 December 2026: photograph and upload by Xsandriel, own work, 5 July 2025, CC BY-SA 4.0. The credit says that the picture is a detail. |
| Siege miniature | It stays in «Що залишилося сьогодні». It is the only picture of the siege on the page. |
| Source section | The sentence about the cut portrait is gone. |

The story, the maps and the notes are the same.

## Made richer with the best of version 4

Version 4 (`olha-team2`, PR #14254, commit `383defb4`) told the life as a chain of scenes with people speaking.
This edition keeps the story of version 3 and its question of what is true, and lets the reader meet those scenes inside it.
The sections above use the numbers of the 59-paragraph text. This one uses the new numbers.

| Measure | Before | Now |
| --- | ---: | ---: |
| Words in the story | 2,182 | 2,455 |
| Reading time shown | 13 min | 15 min |
| Paragraphs, in 8 parts | 59 | 79 |
| Map stops | 22 | 26 |
| Dictionary words | 19 | 27 |

Most of the 20 extra paragraphs are single lines of speech.

### What came in

All of it stands in the main line. A side box would have broken the story, and each piece needs only a few sentences.

| Scene | Where | How it serves the story |
| --- | --- | --- |
| The complaint of Ihor's men | 5 | It gives the reason for the second collection of tribute. |
| Leo the Deacon on the two bent trees | 8 | A second voice on Ihor's death. The next sentence says that the chronicle knows nothing of the trees. |
| The river legend of the first meeting | 11 | It is named as a later legend from books of the 16th century. It shows Olha answering a suitor before the envoys come, and 12 picks up from there. |
| The matchmakers' visit as a conversation | 13–20 | The envoys and Olha speak in the words of the chronicle. |
| The pit, dug while the envoys wait; the call of the Kyivans; the words at the pit | 21–27 | The reader knows about the pit before the envoys do. The scene is told once. |
| Doubts about the tale of revenge | 30, 32 | Few warriors against five thousand dead, and envoys who twice do not return. |
| The call of Svenald and Asmud; Olha's demand for the birds | 33, 35 | Direct speech in place of a summary. |
| The fate of Prince Mal | 38 | The chronicle is silent. Hrushevskyi says only that the old princes vanished. |
| Bishop Adalbert | 64 | It answers what came of the embassy to Otto. |
| Olha and her son on baptism | 65–70 | Their conversation, his anger, her prayer. |
| The reproach of the Kyivans; the son's wish; the mother's last words | 74, 75, 77 | Three voices close the last part. |
| Dictionary | 4, 7, 12, 19, 32, 37, 74, 77 | куниця, єси, сват, річ, сага, старійшина, отчина, погребти: words the new passages need. |
| Map | 7, 11, 39, 64 | Iskorosten in the autumn of 945, a river in the Pskov land, the excavations, Kyiv in 961–962. |

«Що залишилося невідомим» has two new points: how Ihor died, and what became of Mal.

### What stays from version 3

The opening at the grave (1–3), the dig (39–43), the sleigh (46), the day at the court and the question when she may sit (48–55), the dish (59), the birds and the wandering tale (36, 42, 43) and the closing circle of the funeral feast (79). The three questions after the story are the same.

### What was cut

- Old 30 and 31 are one paragraph now, 45. The first only compared Olha's journey with Ihor's.
- The summary of the matchmakers' visit, of the pit and of the talk with Sviatoslav gave way to the conversations.

### What stayed out, and why

| From version 4 | Reason |
| --- | --- |
| Its opening with the matchmakers | The graveside opening stays, and the scene now stands in its own place. |
| Its pictures | Cover and siege are the same files. The other two show the same miniature and the same place as here. |
| The longer talk with the emperor | 56 already tells it. A second telling would repeat the scene. |
| The talk of voivode Pretych with the Pecheneh prince | It leads away from Olha at the moment when she comes out to the boats. |
| The priest Hryhorii in her retinue | It raises a new question about the baptism and answers none. |
| The Varangians, the stone hall, Vyshhorod before the war | They describe the setting and move nothing. |
| Her tomb and later praise | The story ends on the feast she forbade. |
| Its exercises | The three questions here ask for more. |
| Words узвіз, терем, варяги, поганинка, намет, княжич | The text does not use them. |

### Corrected on the way

- Version 4 cited chapter VII of Hrushevskyi for the river legend. It stands in [chapter VIII](http://litopys.org.ua/hrushrus/iur10802.htm).
- The conversation on baptism (66–68) follows Yaremenko's translation of 1990, which is easier to read aloud. Notes 66–68 give Makhnovets beside it.

### Where the old paragraphs are now

| Old | New | Old | New | Old | New |
| --- | --- | --- | --- | --- | --- |
| 1–4 | 1–4 | 14–23 | 28–37 | 49 | 63 |
| 5, 6, 7 | 6, 7, 9 | 24–28 | 39–43 | 50 | 65–67 |
| 8, 9 | 10, 12 | 29 | 44 | 51 | 68, 69 |
| 10 | 13, 17 | 30, 31 | 45 | 52–55 | 71–74 |
| 11 | 18–20 | 32, 33 | 46, 47 | 56 | 75, 76 |
| 12 | 23 | 34–45 | 48–59 | 57, 58 | 77, 78 |
| 13 | 24–27 | 46–48 | 60–62 | 59 | 79 |

New: 5, 8, 11, 14–16, 21, 22, 38, 64, 70.

## After the review of the richer edition

The review asked for changes in six places. Each was checked against the sources before anything changed. Five were accepted, and one was accepted in part.

| Finding | What changed, or why not |
| --- | --- |
| Paragraph 48 stands for 62 in two source notes (the year 959, the name Olena). | Fixed in both. All other references to paragraphs were checked too. The year 945 now points to 7 and 9, because its sources do not include Leo the Deacon. The parents point to 10, because the river legend in 11 is not from the chronicle. |
| «Чи правда про зігнуті дерева, яку переказав…» is a broken sentence. | Two short sentences: Leo tells of the bent trees, and nobody can check whether it was so. |
| The list of sources does not say that Leo the Deacon is known only through others. | Added at Voitovych. The page of Voitovych has the two bent trees as well as the date, so note 8 quotes him now. The same gap was closed at Hrushevskyi: the birds in the sagas and in the Armenian historian, and the suitors burned in the saga, also come through him. |
| Paragraphs 8–12 stall. Remove 11 and its map stop. | **The pace: accepted.** The five paragraphs have 168 words instead of 194. Gone are a second mention of Ihor's death in 8, the order of names in the treaty in 9, and the place and century of the chronicle in 12, which stand in note 12 now. **The removal: refused.** The scene was chosen on purpose. It is the only place where Olha answers a suitor before the envoys come, and 12 starts from it with «інші свати». It is named as a later legend and has its source. |
| The question that gives part VIII its title is missing in 77. | Added: «Куди ти хочеш іти од мене?» The translator's brackets stand in note 77. |
| Ihor's source note covers 8, which is not from the chronicle. Note 68 does not say that two lines were joined. | The note covers 5–7. Note 68 says it, as note 66 does. |

The story has 2,435 words now. Paragraph numbers, map stops and dictionary are the same.

## After the second review of the richer edition

`gpt-6.2-sol` (task `cto-olha-rich-rv2-sol`) read the whole page and reported five findings. Each was checked against the cited pages first.

| Finding | What changed, or why not |
| --- | --- |
| F1. Paragraph 56 puts the proposal before the baptism. | **Refused in the story.** The text says that Olha had asked «завчасу», beforehand, and her reply speaks of the baptism as done. The chronicle has the same order (Makhnovets, pp. 35–36): the emperor admires her, she asks him to baptise her himself, he does, and then he proposes. Note 56 now quotes the words «А по охрещенні призвав її цесар», so the order can be checked. |
| F2. Paragraph 1 calls the guests the men who killed Ihor. | **Refused.** The chronicle itself does so. Olha tells the Derevlians to prepare the mead «коло города, де ото вбили ви мужа мойого» (Makhnovets, p. 33). Note 1 now quotes it. |
| F2. Three sentences outside the story say more than the chronicle. | Fixed. Olha was brought to Ihor from Pskov, and her origin stays open. The chronicle does not say how Ihor was killed, but it does say where and why. «Перша християнка серед князів» is gone: the chronicle calls her the first from Rus' to enter heaven, which is praise and not a date. |
| F3. Guesses told as facts, in 45, 48, 63 and twice about the fire. | Fixed in all five. In 45 the chronicler does not say whether life became easier. In 48 the talks are Hrushevskyi's view. In 63 both of his explanations stand: Otto's own idea, or something the envoys said. The researchers connect the fire with Olha's campaign. The wording is our own in 45, 48 and 63, close to the sources. |
| F4. Notes 4 and 79 send several pages to one file. | Fixed. Every page now has the right link. All quotations from the chronicle in the 79 notes were then looked up in the four files, by script and the rest by eye: no other link is wrong. |
| F5. Notes 8, 65 and 77 talk about how the page was made. | Fixed in all three. |

The same kinds of mistake elsewhere:

- The map card at 48 gave 957 as a plain date. It is Hrushevskyi's dating, as 50 and the list of years say, so the card says so too.
- «З якою пропозицією Ольга приїхала до Костянтина?» took the talks for granted. The question is now «Із чим Ольга приїхала до Костянтина?»
- The lines naming the models that wrote the text are gone from the page and from [sources.md](sources.md), and the section is called «Світлини й карта».

The story has 2,457 words now. Paragraph numbers and dictionary are the same.
