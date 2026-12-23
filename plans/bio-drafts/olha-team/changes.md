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
