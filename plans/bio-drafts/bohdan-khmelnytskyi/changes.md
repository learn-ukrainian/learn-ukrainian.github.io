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

## 29 December 2026: the whole source comparison

GPT-6.2 Sol compared every sentence of the page with its source. Claude Opus 5.6 opened the source of each finding and settled it here. The number is the finding in the comparison record (check 8). Findings that are not in this table were mistaken, or the page already says what the source says; the record gives the words of the source for each of them.

| Finding | Was | Is now | Words of the source, and why |
| --- | --- | --- | --- |
| 8.1 | московські посли, а він любив каву й подавав гостям рибу в череп’яних мисках. | московські посли. Він любив каву, а гостям за його столом подавали рибу в череп’яних мисках. | «бо він любить каву» · «було подано до столу розмальовані череп’яні вагани з рибою» (Халебський, с. 107) Рибу гостям подали; сам гетьман частував горілкою. |
| 8.2 | came to talk to him, and he, who loved coffee, served his guests fish in clay bowls. | came to talk to him. He loved coffee, and at his table guests were served fish in clay bowls. | «бо він любить каву» · «було подано до столу розмальовані череп’яні вагани з рибою» (Халебський, с. 107) The same correction as in the Ukrainian line. |
| 8.3 8.37 8.35 | «ніщо не дає нам права відкидати його заяву» | «нїщо не дає нам права відкидати його заяву» | «нїщо не дає нам права відкидати його заяву» [Грушевський, т. VIII, ч. II, с. 156] Правопис видання, на яке веде посилання. |
| 8.4 | у щирість цієї кари не повірив. | у щирості цієї кари засумнівався. | «викликало в Киселя цілком слушні сумніви» (Смолій, Степанков, с. 148) Джерело каже про сумніви, а не про невіру. |
| 8.5 | ніби при людях він нічого не сказав. | ніби при людях він нічого з ним не говорив. | «przy pospolstwie nic z nim nie mówil» [Грушевський, т. VIII, ч. II, с. 154] Він не говорив із Мокрським; що мовчав узагалі, новина не каже. |
| 8.5 | «nisko za nogi obłapił y za cwiczenie dziękował». Новини | «przy pospolstwie nic z nim nie mówil», «nisko za nogi obłapił y za cwiczenie dziękował». Новини | До примітки додано слова джерела. |
| 8.6 | Перед самим Різдвом, увечері, він під’їхав до Києва. Місто вийшло назустріч. Академія, записав польський комісар Мясковський, називала гетьмана Мойсеєм, визволителем | Перед самим Різдвом, як записав польський комісар Мясковський, гетьман увечері під’їхав до Києва. Місто вийшло назустріч. Академія, за тим самим записом, називала його Мойсеєм, визволителем | «Перед самим святом руського різдва» · «День вїзду зістаєть ся непевним» [Грушевський, т. VIII, ч. III, с. 124] День в’їзду непевний, тому сказано, хто його так подає. |
| 8.7 | «День візду зістаєть ся непевним» | «День вїзду зістаєть ся непевним» | «День вїзду зістаєть ся непевним» [Грушевський, т. VIII, ч. III, с. 124] Правопис видання. |
| 8.8 8.9 | — Скільки нас стане, стільки й буде!» | — Скільки нас стане, стільки й буде!» Копії щоденника Мясковського передають ці слова по-різному. | «значно ріжнить ся в копях, реставрую його гіпотетично» [Грушевський, т. VIII, ч. III, с. 147] Грушевський відновив відповідь гіпотетично; читач має це знати. |
| 8.10 | Кримський хан тим часом домовлявся з королем сам. Діставши відповідь, він звелів спинити наступ, | Кримський хан і король тим часом обмінялися листами. Діставши відповідь, хан звелів спинити наступ, | «Одержавши відповідь короля, хан розпорядився припинити наступ» (Смолій, Степанков, с. 234) Хан і король листувалися; переговори вели візир і канцлер. |
| 8.11 | «повісивши мачуху з батьківского наказу» | «повісивши мачуху з батьківського наказу» | «повісивши мачуху з батьківського наказу» [Грушевський, т. IX, кн. 1, с. 254] Правопис видання. |
| 8.13 | Утекли ми з табору. | Утікли ми з табору. | «утікли ми з табору» [Грушевський, т. IX, кн. 1, с. 309] Слово джерела; форма є у ВЕСУМ. |
| 8.16 | Так переказав цей лист один поляк зі слів утікачів. | Так переказав цей лист кореспондент, імені якого не знаємо. Він чув про нього від уцілілих із табору Калиновського. | «невідомий на імя кореспондент» · «чув від недобитків з обозу Каліновского» [Грушевський, т. IX, кн. 1, с. 436] Хто він був родом, джерело не каже; «недобитки» — уцілілі, а не втікачі. |
| 8.17 | Грушевський назвав убивство ділом «холоднокровної стратегії»: обтяженої здобиччю орди гетьман не міг би втримати. | Грушевський припускав, що полонених справді могли перебирати: покалічених і малоцінних відпускали або вбивали, цінніших лишали. Це він назвав ділом «холоднокровної стратегії». | «При сім справді міг робитися „розбір полону: покалічених і малоцінних пускали або побивали, а цінніших лишали» · «Було се діло „холоднокровної стратеґії“» [Грушевський, т. IX, кн. 1, с. 442] Слова Грушевського стосуються можливого розбору полону, а не всього вбивства. |
| 8.17 | «Було се діло „холоднокровної стратеґії“, а ніякої кровожерности» | «справді міг робитися», «покалічених і малоцінних пускали або побивали, а цінніших лишали», «Було се діло „холоднокровної стратеґії“, а ніякої кровожерности» | До примітки додано слова джерела. |
| 8.22 | «неможливість затримати орду обвантажену здобичею». | «неможливість затримати орду обвантажену здобичею». Хто прийшов з ордою: «післав цар Б. Хмельницькому і козакам в поміч на Ляхів нуреддіна-царевича з кримськими і татарськими людьми» (там само). | Сторінка має рацію: Грушевський називає того, хто прийшов з ордою; до примітки додано слова джерела. |
| 8.19 | На ньому був білий дощовик». | На ньому був білий дощовик» | Після «дощовик» у книжці стоїть знак примітки; крапка належить нам. |
| 8.21 | джерело слова «коронний гетьман»: УМІФ · ВТС (slovnyk.me) | УМІФ · СУМ-20 (копія slovnyk.me) | «Головнокомандувач збройних сил Польсько-Литовської держави» [СУМ-20, копія slovnyk.me, «гетьман»] Обидві частини пояснення стоять у СУМ-20. |
| 8.21 8.50 | Слова «коронний гетьман», «гумно» | Слова «гумно» | Джерело цього слова тепер СУМ-20. |
| 8.23 8.39 | Березень–квітень 1647 | Близько березня–квітня 1647 | «десь у березні — квітні 1647 р.» (Смолій, Степанков, с. 77) Джерело каже «десь». |
| 8.24 8.40 | Грудень 1647 | Імовірно, грудень 1647 | «очевидно, в середині грудня» (Смолій, Степанков, с. 83) Джерело каже «очевидно». |
| 8.25 | Гетьманові принесли недобру вість про Мотрону. | За словами одного грека, гетьманові принесли недобру вість про Мотрону. | «як датує се оден з Греків, принесено йому не добру вість про його жінку» [Грушевський, т. IX, кн. 1, с. 254] Те саме застереження, що в абзаці 70. |
| 8.26 8.27 | Найменший хлопчик. Імені не знаємо. Смолій і Степанков пишуть, що він був, вочевидь, наймолодшою дитиною. | Ще один хлопчик. Смолій і Степанков пишуть, що він був, вочевидь, наймолодшою дитиною. Імені вони не називають. | «ще одним хлопчиком, котрий став, вочевидь, наймолодшою» (Смолій, Степанков, с. 69) Що він наймолодший, історики кажуть з «вочевидь»; імені немає в них. |
| 8.26 8.42 | Найменший хлопчик. | Ще один хлопчик. | «ще одним хлопчиком, котрий став, вочевидь, наймолодшою» [Смолій, Степанков, с. 69] Те саме в списку джерел. |
| 8.28 | Проти іспанської влади повстали Південна Італія і Сицилія. | У Південній Італії та Сицилії розгорнулася боротьба проти іспанської влади. | «в 1647 р. розгорнулася антиіспанська боротьба в Південній Італії та Сицилії» [Смолій, Степанков, с. 84] Про ці краї автори кажуть «боротьба». |
| 8.29 8.30 8.31 | Самого Богдана чути найкраще в листах. На радах, обідах і зустрічах його слова хтось почув, запам’ятав і записав. Часто то був чужий або ворог. | У листах Богдан говорить сам. Слова, сказані на радах, обідах і зустрічах, дійшли до нас у чужих записах. Дехто з тих, хто записував, був йому неприхильний. | «неприхильній закрасці сього оповідача» [Грушевський, т. IX, кн. 1, с. 309] · «дуже злобно настроєного до Хмельницького, козаччини» [Грушевський, т. VIII, ч. III, с. 124, прим. 4] Хто як запам’ятав слова, джерела не кажуть; «часто» й «ворог» — більше, ніж у них. |
| 8.32 | «Завтра буде справа і розправа, бо тепер я пяний». | «Завтра буде справа і розправа, бо тепер я пяний». Про Мясковського — Грушевський, т. VIII, ч. III, с. 124, прим. 4: «дуже злобно настроєного до Хмельницького, козаччини». | Сторінка має рацію; до примітки додано слова джерела. |
| 8.33 | разом із батьком-патріархом, і гетьман зустрів їх зі сльозами. | разом із батьком-патріархом, і гетьман повів патріарха до фортеці зі сльозами на очах. | «рушив з ним зі сльозами в очах» (Халебський, с. 101) Зі сльозами гетьман вів патріарха; про зустріч із Павлом він так не пише. |
| 8.34 | взято з літопису, щоденників і листів того часу, | взято з літопису й щоденників того часу, | абзац 35 — літопис Гунашевського; 56 — щоденник Мясковського; 79–80, 84–85 — польські щоденники Листа серед джерел цих реплік немає. |
| 8.38 | Оповідь про козака-провідника, який завів поляків у пастку, —  | Оповідь про козака-провідника, який завів поляків у пастку, історики схильні вважати легендою.  | «ми схиляємося до висновку» · «лише гарною легендою, котра виникла в другій половині XVII ст» [Смолій, Степанков, с. 107] Історики схиляються до цього висновку, а не твердять. |
| 8.41 | Корсунь-Шевченківський ; 26 | Корсунь-Шевченківський; 26 | Зайвий пробіл. |
| 8.44 8.45 | Для міст узято центр теперішнього міста. Січ і поля битв показано приблизно. | Координати — з Вікіданих, для міст це центр теперішнього міста. Січ, Корсунь і місце зустрічі біля Богуслава показано приблизно. | «Координати — з Вікіданих» [Збірка джерел, «Місця»] Названо джерело координат; приблизні позначки на карті саме ці три. |
| 8.53 |  За життя Хмельницького водосховищ на Дніпрі не було. | (прибрано) | Джерела цього речення на сторінці немає; його прибрано. |
| 8.57 | А потім битва спинилася. | А потім надійшов наказ спинити наступ. | «Одержавши відповідь короля, хан розпорядився припинити наступ» (Смолій, Степанков, с. 234) Частина війська штурмувала ще до пізнього вечора. |
| 8.58 | Про раду 1654 року найбільше розповів московський посол Бутурлін. | Про раду 1654 року докладно розповів у звіті московський посол Бутурлін. | звіт Бутурліна [Грушевський, т. IX, кн. 2, с. 736–740] Що він розповів «найбільше», джерело не каже. |

## Повторна звірка 29 грудня 2026 року

| Було | Стало | Підстава |
| --- | --- | --- |
| Козацький літописець, якого називають Самовидцем | Літописець, якого називають Самовидцем | [Передмова до видання 1971 року](http://litopys.org.ua/samovyd/sam01.htm). «Майже кожен з дослідників пропонував щодо цього свою гіпотезу». |
| Павло Халебський приїхав у гості разом із батьком-патріархом, і гетьман повів патріарха до фортеці зі сльозами на очах. | Павло Халебський їхав разом із батьком, антіохійським патріархом Макарієм. Патріарх вирушив у дорогу, щоб зібрати пожертви на сплату боргів. Павло пише, як гетьман зі сльозами на очах повів патріарха до фортеці. | [Халебський, с. 18–19, 101](https://archive.org/details/terra_cosaccorum). «чим міг би він сплатити свої борги», «рушив з ним зі сльозами в очах». |
| Самовидець був козацьким літописцем і сучасником подій. | Самовидець був сучасником подій. Про те, хто саме написав літопис, дослідники сперечаються. | [Передмова до видання 1971 року](http://litopys.org.ua/samovyd/sam01.htm). «Майже кожен з дослідників пропонував щодо цього свою гіпотезу». |
| Літописець Самовидець (козак) | Літописець Самовидець (сучасник подій) | [Передмова до видання 1971 року](http://litopys.org.ua/samovyd/sam01.htm). «Майже кожен з дослідників пропонував щодо цього свою гіпотезу». |
| Координати — з Вікіданих, для міст це центр теперішнього міста. | Координати звірили за статтями української Вікіпедії «Зборів», «Микитинська Січ» і «Корсунська битва». Координати Корсунської битви звірили також за Вікіданими. | [Зборів](https://uk.wikipedia.org/wiki/Зборів) 49.66167, 25.14528 · [Микитинська Січ](https://uk.wikipedia.org/wiki/Микитинська_Січ) 47.55167, 34.40750 · [Корсунська битва](https://uk.wikipedia.org/wiki/Корсунська_битва) 49.43611111, 31.17027778. [Вікідані, Q2443770, P625](https://www.wikidata.org/wiki/Q2443770#P625) 49°26′10″, 31°10′13″. |
