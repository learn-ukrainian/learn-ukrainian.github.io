# Богдан Хмельницький: what the second editor changed, and why

GPT-6.3 Astra wrote the first text ([draft.md at commit 4dbf3c2](https://github.com/learn-ukrainian/learn-ukrainian.github.io/blob/4dbf3c2c4cf6f7afce1d353c4804a227dff184a2/plans/bio-drafts/bohdan-khmelnytskyi/draft.md)). Claude Opus 5.6 edited it and built the page. The thirteen chapters, their titles and their order are Astra's. So are the opening with the captain's horse, the return of the old teacher at Lviv and the ending in the church of Subotiv.

`fact-check.md` and `scenes.md` are Astra's and keep the paragraph numbers of the first text. Every paragraph of the present text has its own note in `draft.md`, with excerpts from the [source pack](https://github.com/learn-ukrainian/learn-ukrainian.github.io/blob/2689b2fd5fdcd80e28ea9738f0a773e7aace9201/plans/bio-drafts/bohdan-khmelnytskyi-sources/sources.md), whose claims are numbered. `additions.md` sets every added or changed sentence, and every line of the page outside the story, beside the exact words of its source. Paragraph numbers below are those of the present text.

## The weak places

**The speech of February 1649 (54–62, claims 74–80).** The copies differ, and Hrushevskyi rearranged some of the sentences himself. The text therefore does not present one speech. It gives short answers from separate meetings, each with its occasion: Dzhalalii breaks in, the hetman is drunk, the third meeting, the bargaining over the register. The reader is told that Miaskovskyi wrote this down and that he did not like the Cossacks. Note 62 and the disputes quote Hrushevskyi, who calls his wording of the answer about the register hypothetical.

**Motrona (70–73, claims 89–92).** There is no verdict. The king's supper story, Radziwiłł and Yerlych, the captured Cossacks and the prisoner Martyn each keep their own version and their own name. What Hrushevskyi supposes about an order to Tymish is told as his supposition. The text then says that we do not know whether she was guilty, and that no one of these accounts has her voice.

**The council of 1654 (95–104, claims 118–128).** The speech is given as the Moscow envoy Buturlin reported it, and the text says so before the first quotation. His refusal to swear for the tsar, and the refusal of a signed charter, are shown as scenes. Horobets's count of who was present follows in 103, so the crowd's «Всі однодушно!» does not stand unanswered. Rozenfeld and Yakovliv disagree about the treaty in one paragraph.

## Voices

These words now stand as speech: Dzhalalii to Kysil (55–56), the answer about the register (62), the hetman at Liubar (77), the talk with Khmeletskyi at Pavoloch (79–80), Katorzhnyi and Pototskyi at dinner (83–85), the council and the colonels (97–101), the meeting with the patriarch (106), the Cossacks to their osavuls (118). All of it is quoted from the pack or from the same page of the same source.

## Scenes and details that came in

| Where | What | Why |
| --- | --- | --- |
| 2–3 | Whose land it was, and who stood behind Chaplynskyi | a reader who knows nothing about the Commonwealth is lost without it |
| 9–10 | His own words about captivity, and «Господь бог» as the one who freed him | his voice comes before the historians' two versions |
| 16 | Riding «поруч із панами» when he was struck | his own argument against the excuse |
| 27 | The alliance with the Crimean khanate and its price | later chapters depend on it: the ransom of Lviv, Zboriv, Batih |
| 37–39 | Why Jews were killed, the uncertain numbers, the days of mourning | the first text gave numbers without the reason |
| 47 | The demand that Lviv hand over its Jews | it was a short clause before; now the reader sees demand, refusal and what historians suppose |
| 82 | «Всім се дуже смішно» about the third wedding | the camp laughs shortly after Motrona's death |
| 93 | Roksanda rides with the body from Subotiv | the bride of 1652 returns as a widow |
| 105–109 | The plain coat, the coffee beans, the hetman pouring for his guests, the silver in the officers' chests | an eyewitness who saw him with his own eyes |
| 116–117 | «Трудно селити на чужих ґрунтах» and the answer about Subotiv | the first injury of the story returns in his last summer |
| 126 | The end of Shevchenko's poem | the text closed on the coffin; the poem does not |

## What moved out of the story

These are now in «Де розходяться свідчення» or in the notes, because they stopped the story: Pastorii's fifty złoty, the father's other office, the guide of the Korsun legend and the prisoner But, the Barabash letters, the oak at Zboriv, the uncertain day of the entry into Kyiv, the question of why he did not march on Warsaw, the invented meeting with his son's body. Dzhedzhalii's tears at Pavoloch were dropped.

## Corrections made by the check

- The boy beaten by Chaplynskyi's men died «невдовзі», not «незадовго».
- «Як її звали, невідомо» about his mother went out: the pack only says that the sources read there do not name her.
- «Його тримали, бо сам він стояти не міг» gave a cause the report does not give. It now follows the report: he ordered them to hold him, and after drinking could stand no longer.
- The dispute about France no longer says that historians «support» his service there. They do not rule it out.
- The picture by Ivasiuk is named alone; the text no longer speaks of «картини й романи».
- The king's life at Zboriv: the page says that he was surrounded and could have been taken, not that he almost was.

## The page

- The story has about 3,400 words, a little over the suggested 3,300. The spoken scenes take the room.
- Twelve map stops on two maps. Subotiv and Chyhyryn share one point because they lie too close together at this scale. The places of the Sich, Korsun and the meeting near Bohuslav are marked as approximate.
- The relatives are a list, not a tree.
- The cover is Hondius's engraving. The caption says when it was made and does not call it a likeness.
- The page is hidden: `published` is false and it is not in `series.json`.

## Language

All word forms went through VESUM. It lacks only names, words inside old quotations and abbreviations. Stress marks are from ULIF. The source of each meaning is on its card. The check for calques gave no finding that fits the context. Old quotations keep the spelling of their editions.

## Before the source comparison and the first full teacher reading, 28 December 2026

Order #14751. Claude Opus 5.6 repaired only what a script, a dictionary or an opened source shows. Another model compares the page next.

**Links.** All 60 addresses were opened. None was dead.

**«й» after й, я, ю, є, ї** became «і» (Правопис 2019, § 24, item 4) in 11 places: «українською, польською й латинською»; «повстанці розійшлися й видали свого»; «бо не готувався й не сповідався.»; «Джалалій розгнівався й пішов»; «польського короля й московського»; «дні, з музикою й гарматами. Та»; «Держак із кулькою й китицею з»; «Південна Італія й»; «Слова про шаблю й козацьку матір.»; «подібні оповідання й вважав їх»; «голеною головою й вусами тримає». No «у» or «в» beside them had to change (§ 23). Left as they were: «— Тобою... й іншими з» (quotation); «с. 109: «Тобою… й іншими з» (quotation); «загальне розгрішеннє й» (quotation); ««нарештї загнївав ся й пішов» (quotation).

**Teacher reading of 25 December.** Neither the drafts nor the tickets hold an open point for this page.

**`additions.md`** was renewed: its rows had been written before the last corrections of the page. While the rows were written, these places turned out to say more than their source, and were corrected:

| Place | Was | Is now | Reason |
| --- | --- | --- | --- |
| 113b | 1656 року Москва замирилася з Річчю Посполитою під Вільном. | 1656 року Москва уклала з Річчю Посполитою Віленське перемир’я. | Сказане правдиве, крім місця: усі відкриті джерела пишуть «у Вільно» чи «Віленське перемир’я»; «під Вільном» не стоїть у жодному. ЕІУ, «Хмельницький Богдан», стаття без сторінок. Якщо «під Вільном» лишити, у примітку 113 треба додати джерело, яке так каже. |
| years.40 | Москва замирилася з Річчю Посполитою під Вільном. | Москва уклала з Річчю Посполитою Віленське перемир’я. | Сказане правдиве, крім місця: усі відкриті джерела пишуть «у Вільно» чи «Віленське перемир’я»; «під Вільном» не стоїть у жодному. ЕІУ, «Хмельницький Богдан», стаття без сторінок. Те саме місце, що в 113b. |
| world.6 | Москва й Річ Посполита уклали перемир’я під Вільном. | Москва й Річ Посполита уклали Віленське перемир’я. | Сказане правдиве, крім місця: усі відкриті джерела пишуть «у Вільно» чи «Віленське перемир’я»; «під Вільном» не стоїть у жодному. Примітка до цього рядка теж цитує «у Вільно» (ЕІУ, «Хмельницький Богдан»). Те саме місце, що в 113b. |
