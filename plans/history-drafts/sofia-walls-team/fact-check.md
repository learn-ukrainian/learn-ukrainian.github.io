# Fact check · Saint Sophia, team version

Checker: gemini-4-neon-high, independent of both authors and not told who wrote the text. It received the lesson and verbatim extracts of every source, and could open the corpus. Astra's own fact check of the first version stays with PR 14231.

## Round 1 · every sentence

Text read: SHA-256 `4aa4d0bc4df0eeff03d43a014bfc8d00c29894057249a5337401cb234aa74290`. The checker counted 255 sentences: 240 supported, 15 not (5 wrong, 5 overstated, 5 unsupported). All its arithmetic agreed with the lesson.

| Finding | Decision |
| --- | --- |
| **Wrong.** The lesson said the chronicler himself names the widow of Vsevolod Yaroslavych. | Accepted, the most serious error, made by the second author. The Old East Slavic text of 1111 has only «княгыни Всеволожая» (corpus chunk `c2aea196_c0353`). The passage is rewritten: the chronicle, like the wall, names her by her husband, and Anna is the translator's and historians' name. |
| **Wrong.** «гъін» at the start of row 12 lost its last letter. | Accepted. The drawing shows «гъіни». |
| **Wrong.** Note 33 said the inscriptions give no place for the peace. | Accepted. Record 84 names Zhelian, which lies outside the cathedral. |
| **Wrong.** Note 1 gave rows 4–10. | Accepted: rows 3–10, and the note now shows the form on the wall, «Всеволожаа». |
| **Wrong.** Note 13 prints {міститься} where the catalogue has {міс- титься}. | Declined. The catalogue's hyphen is a line break left over from the printed page, not part of the word. |
| **Overstated.** The timeline range 1094–1111 omitted the condition «as a widow». | Accepted. |
| **Overstated.** The three princes were identified without saying that scholars do so. | Accepted. |
| **Overstated.** The timeline said that Princess Anna died in 1111. | Accepted: «Всеволодова княгиня, яку історики звуть Анною». |
| **Overstated.** The subtitle's centuries left out Aleks. | Accepted: «і один пізніший голос». |
| **Unsupported.** The museum page does not define graffiti. | Accepted. The note cites Korniienko's article instead. |
| **Unsupported.** The map file was not among the inputs. | The map went into round 2. |

## Round 2 · the corrected passages and the map

Text read: SHA-256 `b753f05e8282fb1e55218549d9f7b06ed2f15af8acde7a8971e2fd7e09467087`. The checker received the map and the drawing of inscription 88 as images. It checked 13 groups of changed passages against the sources, then read the whole lesson for contradictions. All 13 supported, no problems.

## Round 3 · the last corrections

Text read: SHA-256 `8d550a319ed415ef6fe95d4c3b74dec17d8675efc18f275da834a0ec93256846`, with the outlined duck, the drawing of inscription 899, the map and a page capture as images. Nine items, facts and Ukrainian together. Seven had no problem. The checker confirmed that the outlines hold the three lines and the bird, and that the Glagolitic letters stand on the line.

| Finding | Decision |
| --- | --- |
| The witness quotation is cut at both ends without ellipses and has no full stop. | Accepted. |
| The gloss of «подьяк» cites an English translation that was not in the evidence packet. | Declined then, because the live record does read "the servant of God, the deacon Petro". Reversed after the formal review below. |

After round 3 only those ellipses and the full stop changed, until the formal review.

## Formal review, round 1

Reviewer: gemini-4-neon-high, recorded on PR 14255 at commit `e9b3c012b5a`. Verdict: changes requested. We checked each finding against its source before editing. Corrected text (`render/lesson.md`): SHA-256 `d5e7fb0268d89e6181c4ab095362f7abaa314355793c0504004735ba3bebf8d3`.

| Finding | Decision |
| --- | --- |
| F1. «дійшли до напису, в якому» breaks the rule for the preposition after a comma. | Accepted: «у якому» (Правопис 2019, § 23, 1.6). A scan of the whole text for у/в, і/й and з/із found no other case. |
| F2. The gloss of «подьяк» repeats the catalogue's English "deacon", a higher rank. | Accepted, with a correction. The proposed text gives «іподиякон» as a fact, and no source we found says so of this Petro. Korniienko calls him a cleric (part III, p. 344). The gloss now says that, marks «іподиякон» as our reading, and cites a glossary of ranks for its place below the deacon. |
| F3. The myth never says that Church Slavonic was a bookish language, so its argument has a gap. | Accepted. Two sentences after Pivtorak supply the missing step, and one clause after the encyclopedia explains the second point. Both are quoted in note 35. |
| F4a. The sentence on the Old East Slavic text describes our checking. | Accepted, with «тексті літопису» instead of the proposed «оригіналі літопису»: we have later copies, not the original. |
| F4b. The price and Boian stand under «Дві вдови». | Accepted. They have their own heading, «Ціна й співець». |
| F4c. Sviatopolk's part is softened, and the metropolitan's name varies. | Accepted. The chronicle says that Sviatopolk invited Vasylko and that he was seized at Sviatopolk's court. The text has «Миколая», as in Makhnovets and record 84, and note 21 shows both forms. |
| F4d. «Приставився» and «подьяк» are not explained where they appear. | Accepted. Note 27 explains the first and points to the word list for the second. |
| F4e. The reader is told to reread words not quoted before. | Accepted. The task now says these words stand before the familiar «кꙋпи землю». |
| F4f. The order of adjectives in the gallery names shifts. | Accepted: «колишній внутрішній північній галереї», as in the map list. |
| F4f. «Чого стіна не каже» repeats limits stated earlier. | Declined. The four short entries let a reader check in one place what stays unknown. The section also adds a point of its own, on the prince's speech, which the reviewer finds useful. |

## Round 1 ledger, as the checker wrote it

Line numbers (L) are those of the text read in round 1.

| note or section | sentences checked (S1..Sn) | evidence (which extract) | SUPPORTED / WRONG / OVERSTATED / UNSUPPORTED | exact fix in Ukrainian if not supported |
| --- | --- | --- | --- | --- |
| Заголовок і підзаголовок (L1, L3) | S1–S2 | Загальний корпус уроку: Records 88, 926, 84, 899 (XI–XIII ст.), але також Record 2781 (1501–1625, XVI–XVII ст.) і документування 2024–2025 рр. | OVERSTATED (S2) | `*Софійський собор у Києві · Київська Русь, XI–XIII століття (і пізніший напис XVI–XVII століття)*` |
| Вступ, абз. 1 (L5) | S1–S5 | Record 88 (`transcription`, `translation_ukr`: 14 імен, зокрема Яким, Степко, Данило, Марко; покупниця лише «княгиня Всеволодова» без особового імені) | SUPPORTED | — |
| Примітка [1] (L7) | S1 | Record 88 (`transcription` р. 3 `всеволожаапередъст͠ оюсофиѥю`, р. 4 `передъпопъіатꙋбъілъпо`, р. 5–10 імена свідків; `translation_ukr`: «Всеволодова») | WRONG | `> [1 · Напис 88, рядки 3–10][r88] · Імена свідків (рядки 5–10) і слово «Всеволодова» в перекладі (у написі — «Всеволожаа», рядок 3) замість імені покупниці.` |
| Вступ, абз. 2 (L9) | S1–S4 | Record 88 (`translation_ukr` р. 1: «Місяця січня 30-го, {на} святого Іполита»; року немає; `comments_ukr`: суперечки щодо датування) | SUPPORTED | — |
| Примітка [2] (L11) | S1–S2 | Record 88 (`transcription` р. 1, `translation_ukr`: точний збіг «Місяця січня 30-го, {на} святого Іполита»; року немає) | SUPPORTED | — |
| Alt `i88p.jpg` (L15) | S1–S2 | Зображення за посиланням `[i88p]` (`Korniienko_v8_224_1_photo_25.png`, переглянуто) | SUPPORTED | — |
| Alt `i88d.jpg` (L17) | S1–S2 | Record 88 (`transcription`: 14 рядків; р. 11 кінчається `землюкнѧ` — 3 літери `кнѧ` слова `кнѧгъіни`) і `[i88d]` (`Korniienko_v8_225_1_drawing_25.png`) | SUPPORTED | — |
| Примітка [3] (L19) | S1–S3 | Record 88 (`images`: plate 224 Photograph, plate 225 Drawing, 2018, CC BY-NC); API `inscription/88/` (`title: "25"`, бібліографія Корнієнка 2018); огляд `[i88p]` і `[i88d]` (оригінали повернуті на 90°) | SUPPORTED | — |
| Де кінчається рядок, абз. 1 (L21) | S1–S6 | Record 88 (`transcription` р. 11 `...землюкнѧ`, р. 12 `гъін\ue01fбоꙗнювьсю`, де `\ue01f` — `и`; `interpretative_edition`: `кꙋпи землю кнѧгъіни Боꙗню вьсю`; `translation_ukr`: `купила землю княгині Боянової всю`); `[i88d]` показує `ГЪІНИ` (5 літер). Арифметика: 14−4+1 = 11 | WRONG (S5: «гъін» губить кінцеву літеру `и`) | `Там літерами «гъіни» продовжується слово, яке почалося в попередньому рядку.` |
| Примітка [4] (L23) | S1 | Record 88 (`transcription` р. 11–12, `interpretative_edition`, `translation_ukr`) | SUPPORTED | — |
| Де кінчається рядок, абз. 2 + цитата (L25, L27) | S1–S6 | Record 88 (`transcription` р. 1 `ип--ита`, `interpretative_edition`: точний збіг «Ип[ол]ита» — 2 відновлені літери; `translation_ukr`: цитата в L27 точно збігається з підрядком витягу перед `{та} Тудор Борзятич`) | SUPPORTED | — |
| Примітка [5] (L29) | S1 | Record 88 (`transcription` р. 1 і р. 7–10: `михал`…`ловичь`; `translation_ukr`) | SUPPORTED | — |
| Де кінчається рядок, абз. 3 (L31) | S1–S7 | Record 88 (`transcription` р. 8–9 `иванъꙗнъчинъ`, `ильꙗ`; `translation_ukr`: «з боку покупця» та «з боку продавця» у фігурних дужках — вставка перекладача, відсутня в тексті напису) | SUPPORTED | — |
| Примітка [6] (L33) | S1 | Record 88 (`transcription` р. 8–10, `translation_ukr`) | SUPPORTED | — |
| Де кінчається рядок, абз. 4 (L35) | S1–S4 | Record 88 (`comments_ukr`: «уповання до Бога та святих бути свідками у непорушності цієї угоди», «надійно захищені його сакральним простором»; точний збіг цитати «найдавнішим збереженим середньовічним українським актом купівлі-продажу землі») | SUPPORTED | — |
| Примітка [7] (L37) | S1 | Record 88 (`comments_ukr`: точний збіг «були надійно захищені його сакральним простором») | SUPPORTED | — |
| Дві вдови, абз. 1 (L41) | S1–S3 | Record 88 (`translation_ukr`: «княгиня Всеволодова», «землю княгині Боянової» — обидві без особових імен) | SUPPORTED | — |
| Примітка [8] (L43) | S1 | Record 88 (`translation_ukr`: точний збіг «княгиня Всеволодова» і «землю княгині Боянової») | SUPPORTED | — |
| Дві вдови, абз. 2 (L45) | S1–S4 | Record 88 (`comments_ukr`: Висоцький — друга половина XII ст., вдова Всеволода Ольговича; Рибаков/Корнієнко — вдова Всеволода Ярославича; заголовок і API: 1075–1115) | SUPPORTED | — |
| Примітка [9] (L47) | S1 | Record 88 (`comments_ukr`, заголовок `dates 1075-1115`) | SUPPORTED | — |
| Дві вдови, абз. 3 (L49) | S1–S5 | Chronicle 1179 (`преставилася [Марія, удова] Всеволодова`); Chronicle 1111 (Махновець: точний збіг «преставилася княгиня Анна, [удова] Всеволодова»), АЛЕ оригінал Іпатіївського літопису (`c2aea196_c0353`: `преставися княгыни Всеволожая`) та різночитання Хлєбниковського/Погодінського (`0137eadd_c1528`, ст. 273: `Всеволожа мати Мономахова`) і переклад Яременка (`c2aea196_c0355`) імені **Анна не містять** | WRONG (S4; S1 уводить в оману) | S1: `І тут імена з’являються вже в перекладах та історичних працях, а не на стіні.` S4–S5: `Ім’я вдови Ярославича в давньоруському оригіналі Іпатіївського літопису під 1111 роком також не вказано («княгыни Всеволожая»); проте в перекладі Махновця без дужок читаємо: «преставилася княгиня Анна, [удова] Всеволодова».` |
| Примітка [10] (L51) | S1–S3 | Chronicle 1179 (точний збіг «преставилася [Марія, удова] Всеволодова»), Chronicle 1111, Yaremenko (`c2aea196_c0355`: без імені). Усі три твердження буквально правдиві, хоч після виправлення L49 варто додати, що імені немає і в оригіналі | SUPPORTED | — |
| Дві вдови, абз. 4 (L53) | S1–S6 | Chronicle 1093 (смерть Всеволода 13 квітня, похорон у Святій Софії 14 квітня; битва з половцями і загибель Ростислава в Стугні 26 травня; пошуки, перенесення до Києва, похорон у Святій Софії коло батька; точний збіг «І плакала за ним мати його») | SUPPORTED | — |
| Примітка [11] (L55) | S1–S2 | Chronicle 1093 (13 квітня, 26 травня, похорон; `[княгиня Анна]` у квадратних дужках Махновця) | SUPPORTED | — |
| Дві вдови, абз. 5 (L57) | S1–S5 | Chronicle 1093 (13.04.1093), 1111 (7.10.1111), Record 88 (30 січня; 1075–1115; про вдівство мовчить). Арифметика: `1115 − 1075 + 1 = 41`; `1111 − 1094 + 1 = 18`. Умовність («Якщо», «Як удова», «І тоді») позначено | SUPPORTED | — |
| Примітка [12] (L59) | S1–S2 | Chronicle 1093, 1111, Record 88; розрахунок і його умову чесно позначено | SUPPORTED | — |
| Дві вдови, абз. 6 (L61) | S1–S6 | Record 88 (`translation_ukr`: 70 гривень соболиних, `{міс- титься}` 700 гривень «драничних»); Vysotskyi (700 гривень соболевих за землю, 1/10 = 70 гривень як десятина соборові). Арифметика: `700 / 10 = 70` | SUPPORTED | — |
| Примітка [13] (L63) | S1–S2 | Record 88 (`translation_ukr` р. 12–14), Vysotskyi. **Розбіжність у цитаті в «»**: урок дає `{міститься}`, а у витягу й на порталі стоїть `{міс- титься}` (перенос із друкованого макета) | WRONG (S1 — неточна цитата за посимвольним правилом) | `> [13 · Напис 88, рядки 12–14][r88] · «А за неї віддала сімдесят гривень соболиних, а у них {міс- титься} сімсот гривень “драничних”» (дефіс переносу з макета каталогу). [Тлумачення Висоцького][vys].` |
| Дві вдови, абз. 7 (L65) | S1–S3 | Vysotskyi («Можливо, власником землі був славетний співець — Боян, згадуваний у "Слові о полку Ігоревім"»); Record 88 (14 рядків, про співця не згадано) | SUPPORTED | — |
| Примітка [14] (L67) | S1 | Vysotskyi, Record 88 | SUPPORTED | — |
| Alt `i926.jpg` (L71) | S1 | Record 926 (`comments_ukr`: зображення качки, трохи вище ліворуч трирядковий запис) та IIIF-фото `e789c843-...` із порталу (переглянуто) | SUPPORTED | — |
| Примітка [15] (L73) | S1–S2 | Record 926 (`comments_ukr`: південні хори); API `panel/444/` (проєкт заповідника «Софія Київська» та Гетеборзького університету) | SUPPORTED | — |
| Качка на фресці, абз. 1 (L75) | S1–S5 | Record 926 (`comments_ukr`: «трохи вище ліворуч тим же автором виконаний трирядковий запис»; `transcription`: точний збіг «ѱхъ \| петро \| ꙅⱇⱁⰲ»; `translation_ukr`: точний збіг «Писав Петро {року} 6583 (1075/1076)») | SUPPORTED | — |
| Примітка [16] (L77) | S1 | Record 926 (`transcription`, `translation_ukr`, `comments_ukr`) | SUPPORTED | — |
| Качка на фресці, абз. 2 (L79) | S1–S5 | Record 926 (`translation_ukr`: точний збіг «Писав»; `comments_ukr`: «Кирилично-глаголичне графіті», змішування кирилиці й глаголиці; API `writing_system`: Змішане письмо; крім імені та року, відомостей про Петра немає) | SUPPORTED | — |
| Примітка [17] (L81) | S1–S2 | Record 926 (`6583 (1075/1076)`); арифметика візантійської ери від створення світу (березневий стиль): `6583 − 5508 = 1075` (березень 1075 — лютий 1076) | SUPPORTED | — |
| Alt `i84p.jpg` (L85) | S1–S2 | Record 84 (`transcription`: 5 рядків, р. 4–5 — імена князів) та `[i84p]` (`Korniienko_v8_057_1_photo_5.png`, переглянуто) | SUPPORTED | — |
| Примітка [18] (L87) | S1–S2 | Record 84 (`comments_ukr`: фреска з образами свв. Лазаря і Стефана; `images`: plate 57, 2018, Photograph, CC BY-NC; API `author`: Корнієнко) | SUPPORTED | — |
| Де помирилися князі, абз. 1 (L89) | S1–S3 | Record 84 (`interpretative_edition`: точний збіг «сътворишѧ миръ на Желѧни»; `translation_ukr`: точний збіг «створили мир на Желяні»; 4 грудня, року немає) | SUPPORTED | — |
| Примітка [19] (L91) | S1 | Record 84 (`transcription` 5 рядків; `translation_ukr`: точний збіг «Місяця грудня в 4-те створили мир на Желяні Святополк, Володимир та Олег») | SUPPORTED | — |
| Де помирилися князі, абз. 2 (L93) | S1–S6 | Record 84 (`comments_ukr`: Висоцький ототожнив князів із Святополком Ізяславичем київським, Володимиром Мономахом переяславським та Олегом Святославичем чернігівським, інші дослідники підтримали; Желянь — на північний захід від Києва); Vysotskyi (`в уроч. Желянь поблизу Києва`); Chronicle 1054 (`Ізяслав, Святослав, Всеволод` — сини Ярослава). У S6 ототожнення імен із напису подано без вказівки на те, що це наукова атрибуція (позначено лише в Примітці [20]) | OVERSTATED (S6 — не позначено, що ототожнення князів належить дослідникам, а не тексту напису) | `Дослідники ототожнюють їх із трьома онуками Ярослава Мудрого — Святополком, князем київським, Володимиром Мономахом із Переяслава та Олегом, князем чернігівським.` |
| Примітка [20] (L95) | S1–S2 | Record 84 (`comments_ukr`), Vysotskyi, Chronicle 1054 (`lit08`) | SUPPORTED | — |
| Де помирилися князі, абз. 3 (L97) | S1–S7 | Record 84 (`comments_ukr`: 1097 р. за Висоцьким; Василько, Давид Святославич); Chronicle 1097 (`l12` + `45f18a4c_c0775`: осліплення Василька Теребовельського за підмовою Давида Ігоревича, Святополк хотів утекти, кияни послали Всеволодову княгиню й митрополита Миколая/Николу; у S7 форма «Миколу» є осучасненням «Николу» з Яременка) | SUPPORTED | — |
| Примітка [21] (L99) | S1–S2 | Yaremenko (`c2aea196_c0316`: точний збіг підрядка перед словом `сказати`); `45f18a4c_c0775` (підбурював Давид Ігоревич, на Святополка йшов Давид Святославич — два Давиди чітко розрізнені) | SUPPORTED | — |
| Де помирилися князі, абз. 4 (L101) | S1–S6 | Chronicle 1097 (Всеволодова княгиня, примітка 9 про мачуху; благання берегти Руську землю; Володимир розплакався; точний збіг цитати «Воістину отці наші і діди наші оберегли Руськую землю, а ми її хочем погубити»; послухався як матері; повернулася до Києва й сповістила Святополкові й киянам, що мир буде) | SUPPORTED | — |
| Примітка [22] (L103) | S1–S3 | Chronicle 1097 (прим. 9), Polonska-Vasylenko (`47fdfd34_c0245`, кн. с. 145 = PDF `#page=148`: «княгиню Ганну, мачуху Володимира») | SUPPORTED | — |
| Де помирилися князі, абз. 5 (L105) | S1–S6 | Record 84 (`comments_ukr`: заперечення Рибакова, які Корнієнко визнає слушними — Городець по інший бік Києва від Желяні, відсутність Давида Святославича в написі; 1104–1107 рр. «найбільш прийнятною») | SUPPORTED | — |
| Примітка [23] (L107) | S1 | Record 84 (`comments_ukr`: найвірогідніше 1104 р. перед походом на Мінськ — теза Рибакова, схвалена Корнієнком) | SUPPORTED | — |
| Князеві — мармур…, абз. 1 (L111) | S1–S5 | Chronicle 1037 (писці, книги в Софії), Chronicle 1054 (Всеволод, улюблений син, везе тіло на санях до Києва, мармурова рака в Софії), Chronicle 1093 (Всеволод Ярославич похований у Софії). Арифметика: `1093 − 1054 = 39` років (лютий 1054 — квітень 1093) | SUPPORTED | — |
| Примітка [24] (L113) | S1–S2 | Chronicle 1037, 1054 (точний збіг цитати «Всеволод тоді опрятав тіло отця свойого, положив на сани, і повезли [його] до Києва»), 1093 | SUPPORTED | — |
| Князеві — мармур…, абз. 2 (L115) | S1–S6 | Reserve audio guide (різьблений мармуровий саркофаг у соборі; Візантія VI–VII ст. або виготовлення на місці на замовлення князя); Record 899 (2 рядки про Петра, автор невідомий; два Петри розрізнені) | SUPPORTED | — |
| Примітка [25] (L117) | S1–S2 | Reserve audio guide (версія трофея X–XI ст.), Record 899 (точну назву треку «Саркофаг Ярослава Мудрого» на сторінці аудіогіда не вдалося перевірити — див. п. 3) | SUPPORTED | — |
| Alt `i899p.jpg` (L119) | S1–S2 | Record 899 (`transcription`: 2 рядки, нижній коротший і закінчується `петр-`) та `[i899p]` (`Korniienko_v3_155_2_photo_49.png`, переглянуто) | SUPPORTED | — |
| Примітка [26] (L121) | S1 | Record 899 (`images`: plate 155, 2011, Photograph, CC BY-NC; API `author`: Корнієнко) | SUPPORTED | — |
| Князеві — мармур…, абз. 3 (L123) | S1–S6 | Record 899 (`interpretative_edition`: точний збіг «подьꙗкъ Петр[ъ]»; `translation_ukr`: точний збіг «приставився раб Божий подьяк Петро»; 1221 р.); Record 926 (1075/1076). Арифметика: `1221 − 1075 = 146`, `1221 − 1076 = 145` (обидва > 140) | SUPPORTED | — |
| Примітка [27] (L125) | S1–S2 | Record 899 (`translation_ukr`: точний збіг «Літа 6729-го (1221 р.)»; `6729 − 5508 = 1221`), Record 926 | SUPPORTED | — |
| Alt `i88now.jpg` (L129) | S1 | Кольорове IIIF-фото напису 88 (`b42e1e97-...`, переглянуто): зелене тло фрески з довгими рядками напису | SUPPORTED | — |
| Примітка [28] (L131) | S1–S2 | API порталу `panel/635/?depth=3` (ділянка `118-02`: «Документація та обробка поверхні були проведені у 2024 та 2025 роках міжнародною командою» Гетеборзького університету, заповідника «Софія Київська» та Чехії), Record 88 | SUPPORTED | — |
| Що лишається від руки, абз. 1 (L133) | S1–S6 | Record 88, IIIF-фото `118-02`, Record 2781 (звернення Алекса до читача) | SUPPORTED | — |
| Примітка [29] (L135) | S1 | Record 88, Record 2781 | SUPPORTED | — |
| Alt `i2781p.jpg` (L137) | S1 | Record 2781 (`transcription`: 11 вірменських рядків; `comments_ukr`: тиньк), Korniienko in Local History (північні хори), `[i2781p]` (`Korniienko_v101_140_1_photo_320.png`, переглянуто) | SUPPORTED | — |
| Примітка [30] (L139) | S1–S2 | Record 2781 (`images`: plate 140, 2020, Photograph, CC BY-NC; API `author`: Корнієнко), Korniienko in Local History (північні хори) | SUPPORTED | — |
| Що лишається від руки, абз. 2 (L141) | S1–S4 | Record 2781 (`dates 1501-1625`, без року в тексті, вірменська; точний збіг цитати «На жаль, рука моя піде, але праця (написане мною) тут міцно залишиться. Хто написане прочитає – скаже: Господи помилуй цього раба. Амінь»); Korniienko in Local History (північні хори). Арифметика: `1501 − 1221 = 280`, `1625 − 1221 = 404` (кілька століть) | SUPPORTED | — |
| Примітка [31] (L143) | S1 | Record 2781 (`translation_ukr`: збережено тире `–` і відсутність коми після `Господи`) | SUPPORTED | — |
| Що лишається від руки, абз. 3 (L145) | S1–S3 | Record 88, Record 2781 (`Хто написане прочитає – скаже...`) | SUPPORTED | — |
| Примітка [32] (L147) | S1 | Record 2781 (`transcription` р. 7–11 — останні рядки) | SUPPORTED | — |
| Alt `map.svg` (L151) | S1–S2 | Файл `map.svg` не змонтовано в `the input folder` — візуальний зміст схеми (орієнтація на північ, 5 пронумерованих міток) не перевірено | UNSUPPORTED (S1–S2 неможливо перевірити без файлу `map.svg`) | Додати `map.svg` до пакета перевірки або звірити схему перед публікацією (сам текст alt коректний, якщо відповідає зображенню) |
| Примітка [33] (L153) | S1–S3 | S1–S2: `map.svg` не змонтовано (не перевірено). S3: Record 88 справді не вказує меж землі, **але Record 84 прямо вказує місце миру («на Желяні»)** — воно відсутнє на плані собору тому, що лежить поза храмом, а не тому, що напис його не вказує | WRONG (S3; S1–S2 UNSUPPORTED без `map.svg`) | `Меж купленої землі тут немає, бо напис їх не вказує, а Желянь, де помирилися князі, лежить поза собором.` |
| Карта написів, список 1–5 (L155–L159) | S1–S5 | Records 88 (`118-02`), 926 (`208-23`, південні хори), 84 (`115-11`), 899 (`112-30`), 2781 (`205-03`, північні хори); API `bibliography` і GeoJSON координати підтверджують: `112-30` — центральна нава (Ч. III), `118-02` — зовнішня південна галерея (південніше, шир. 50.45272), `115-11` — внутрішня південна галерея (шир. 50.45284, Ч. VIII) | SUPPORTED | — |
| Стрічка часу, 11 пунктів (L163–L173) | S1–S12 | Chronicle 1037, 1054, 1093, 1097, 1111; Records 926, 88, 84, 899, 2781; API `panel/635` (2024–2025). S5 (L167) опускає умову вдівства («як удова»), без якої нижня межа 1094 не діє (пор. 1086–1107 у Рибакова). S9 (L170) без застереження пише «Померла княгиня Анна», хоч у літописному оригіналі 1111 р. імені немає | OVERSTATED (S5, S9) | L167: `- **1094–1111** · Коли купити землю могла Анна як удова, якщо покупниця — вона. У каталозі — 1075–1115, у Висоцького — друга половина XII століття. [Напис 88][r88]`<br>L170: `- **1111** · Померла княгиня Всеволодова (у перекладі Махновця — Анна). [Літопис][l13]` |
| Чого стіна не каже, 4 пункти (L177–L180) | S1–S7 | Records 926, 2781, 88, 84, 899 (`comments_ukr` 88: точний збіг «Боянова земля»); Chronicle 1097 | SUPPORTED | — |
| Словник, 5 пунктів (L184–L188) | S1–S6 | ULIF (`55246` `графі́ті`, `234536` `тиньк` «розчин вапна», `253004` `хо́ри`, `181433` `по́слух` «свідок на суді — у давній Русі», `185071` `преста́витися` «померти»); ВТС (`хо́ри`, `тиньк`); Record 899 (точний збіг «приставився»). У S1 (L184) наведене посилання `[Заповідник][museum]` (`sofiia-kyivska.ua/mus/1/`) згадує лише «написи-графіті», але **не** визначає їх як «малюнки, видряпані на стінах» (це підтверджує стаття Корнієнка `[alexphoto]` і СУМ-20) | UNSUPPORTED за вказаним джерелом (S1) | `- **графі́ті** — тут написи й малюнки, видряпані на стінах. [В’ячеслав Корнієнко][alexphoto], [Словники України][ulif]` |
| Словник, вправа (L190) | S1–S2 | Record 88 (`interpretative_edition`: точний збіг «передъ тими послꙋхъ кꙋпи землю»; перші три слова — «передъ тими послꙋхъ») | SUPPORTED | — |
| Примітка [34] (L192) | S1 | Record 88 (`transcription` р. 10–11: `пере-` у кінці р. 10, `дътимипослꙋхъкꙋпиземлю` у р. 11) | SUPPORTED | — |
| Міф про одну мову для всіх (L194) | S1–S5 | Record 88 (`language: Церковнослов'янська`); стаття ЕСУ `esu.com.ua/article-23350` («Давньоруської мови концепція»: розрізнення писемної церковнослов’янської й усної діалектної мови східних слов’ян періоду Київської Русі) | SUPPORTED | — |
| Примітка [35] (L196) | S1 | Record 88, ЕСУ `article-23350` | SUPPORTED | — |
| Куди піти сьогодні, 3 пункти (L200–L202) | S1–S6 | Reserve audio guide (саркофаг Ярослава в колишній північній внутрішній галереї); Reserve, St Cyril (Всеволод Ольгович заснував Кирилівську церкву 1140 р., у притворі похована дружина Марія Мстиславівна; за Висоцьким покупниця — вона); портал `saintsophia.dh.gu.se` | SUPPORTED | — |
| Після розповіді, 4 пункти (L206–L209) | S1–S8 | Усі засновки запитань підтверджені: Record 88 (запис купівлі без року, імені покупниці, меж землі й розподілу свідків у самому тексті), Chronicle 1093 + Record 88 (гіпотеза про Анну), Record 926 (біля качки є не тільки ім’я, а й дієслово та дата), Record 2781 (Алекс звертається до читача з проханням про молитву) | SUPPORTED | — |
