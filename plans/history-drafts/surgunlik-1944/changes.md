# What changed: the second edition of the lesson «Сюрґюнлік: травень 1944 року»

Base: the first text by GPT-6.3 Astra on PR #14616, commit `6006ddc20e81`, with the source pack corrected in commit `23b0a6893eac` (119 claims, 394 excerpts). Second editor and maker of the page: Gemini 4 Neon (High) via AGY (`agy/cto-text2-surgunlik`). [scenes.md](scenes.md) and [fact-check.md](fact-check.md) belong to the first text. Every factual sentence of this edition, along with all captions, map stops, timeline rows, myths, open questions, places, word cards and the proposed news note, stands in [additions.md](additions.md) beside the exact words of its source.

The narrative has 2,747 Ukrainian words (49 paragraphs, averaging 16.25 words per sentence — preserving and enriching the first writer's rhythm without shortening sentences). Source notes, the orientation box «Хто говорить у цій історії», map, timeline, myths, limits, places, word cards and questions are not counted.

## What stayed from Astra's text

- The opening and closing frame: seven-year-old Dyliaver Menlimurzaiev sent back home on 18 May 1944 to grab a comb, scissors and the Quran because soldiers told his mother they would soon return, closing with the same Quran still hanging in his home in 2010.
- All twelve chapter titles and their chronological and human arc — from «На який час» and «Рано вранці я вас наздожену» through «Скрипаль із Палапана», «Станція біля моря», «Кому доїти корів», «Сукня Найме», «Синку, це я веліла», «По зошити в інший район», «Вечеря в Сараймені», «У парку Чирчика», «Поживемо-побачимо» and «Додому».
- The restrained, dignified voice that lets witnesses speak in their own words without melodrama or graphic descriptions of deaths (keeping to `plans/history-drafts/dignity-2014/rules.md`).
- The careful separation of disputed statistics and unverified dates (Chyrchyk 1968 vs 1971, transit mortality 191 vs 7,889 / 7–7.9 thousand, exile mortality 20–25% vs 46.2% vs 110,000).

## What was changed, and why

| Change | Why |
| --- | --- |
| Added an orientation box «Хто говорить у цій історії» right after the opening | Six recurring child witnesses appear across multiple chapters; a reader new to the topic needs to place them quickly and know that their testimonies were recorded decades later alongside 1944 archival documents. |
| Replaced inline bracketed claim numbers `[14, 50]` with 63 numbered source notes with author, work, page and direct link | Required for the second edition and page parity; historians and archive details now stand cleanly in the notes rather than cluttering the story. |
| Combined overly short one-sentence transitions into 2–4 sentence paragraphs | Improves natural Ukrainian rhythm and avoids choppy staccato while keeping short sentences intact where something falls. |
| Normalized straight apostrophes (`'`), straight quotes (`"..."`) and figure-dashes (`‒`) to Ukrainian typographic `’`, `«…»`, `—` | Required by the site's shared typography checks (`trail-post-history-series.test.ts`); noted transparently in `additions.md` where quotes from web articles used `'` or `‒`. |
| Restructured «Міфи й помилки» into the three-part format («Як розповідають. / Звідки це. / Що проти.») | Matches the history-lesson layout (`kind: "myth"`), letting the reader see both the claim, its origin and the documentary refutation at a glance. |
| Replaced eight basic A1–A2 word cards (`відро`, `вагон`, `сережка`, `наказ`, `обіцянка`, `майно`, `арешт`, `розписка`) with domain-relevant B2–C1 terms (`анексія`, `землянка`, `джугара`, `барак`, `лісоповал`, `каторга`, `тамга`, `геноцид`), keeping 30 cards total | Better serves adult B2–C1 learners; every card is verified in VESUM, ULIF (`verify_stress` ok) and СУМ-20/ВТС and linked directly from the text or captions. |
| Replaced unlocated vanished villages on the map with 13 Wikidata-verified places and oblast/district centers (explicitly labeled) | `fact-check.md` warned not to place village dots at district centers without marking precision. Every pin now uses verified coordinates from `sources.md`, with oblast/district precision stated openly in the stop cards and map note. |
| Expanded «Куди піти» with the safety warning on occupied Crimea and all four Kyiv institutions/memorials from the source pack | Gives adult readers practical, safe, up-to-date guidance grounded in `sources.md` § Places to visit today. |

## Scenes and facts brought in

1. **Secret preparation and scale of the operation** (claims 36, 38): officials sent into districts under the cover of counting wartime agricultural losses with ~100,000 pre-printed forms; 23,000 NKVD soldiers/officers, 9,000 NKVD–NKGB operatives and 67 trains mobilized.
2. **Six-year-old Rasim Yunusov** (claim 16): his severely wounded father barely walked on crutches; in the rush his mother handed him a bag of nuts and a Quran, and a soldier ripped them out of his hands — directly contrasting with the compassionate soldier in Baryn (claim 12).
3. **Transport details** (claims 43, 46, 51): American Studebaker trucks (40–50 people per truck), about 100 people packed into Dyliaver's car that had carried cement or sand, and Tamara Isliamova's 20-day journey.
4. **Sudak's 86% share, household inventory, looting and Crimea's collapse** (claims 78, 79, 80, 83, 85, 86, 87): 14,700 of 17,000 in Sudak district; 6,975 sewing machines, 4,242 carpets and 410 pianos alongside 25,561 homes and 723 bicycles; looting by passing soldiers and the order to select paintings/museum items; 38,455 Greeks, Armenians and Bulgarians deported in June; Crimea's population falling from 1.126 million (1939) to 379,000 (summer 1944), grain sales falling almost fivefold, nearly 60% of first-wave settlers leaving by 1948, and over 80% of original place names erased within two years of June 1946 — directly anchoring the 1951 resettlement flyer photograph.
5. **Northern exile** (claims 55, 59, 62): over 10,000 sent to Molotov Oblast and 8,300 to the Mari ASSR; Rasim Yunusov's frosts of 50–55 °C; Tair Khalilov's blackened wooden barracks after prisoners in Kostroma Oblast («Але ув’язнених хоч якось годували, а нас ні»); Mustafa Kadyrov's 30 rubles vs 100 rubles pay on Ural timber works.
6. **Front-line veterans sent into exile** (claims 28, 76): 8,995 Crimean Tatar Red Army servicemen dispatched to exile/labor camps (with the 1944 vs 1945–1946 source difference cited in the note); Rasim Akkiiev's father finding his family in Uzbekistan in 1946 while his small son ran away from the stranger; twice Hero of the Soviet Union Amet-Khan Sultan barred from living in Crimea.
7. **Aishe Seitmuratova's later voice** (claim 95): reaching the United States in January 1979 and working with Radio Liberty and Voice of America.
8. **Dyliaver's return details** (claim 117): working on the North Crimean Canal in Kherson Oblast for over two years and paying 600 rubles in state duty with a people's court receipt.
9. **Mustafa Dzhemiliev's record** (claim 96): 15 years of imprisonment and chairing the Mejlis from 1991 to 2013.
10. **The Arabat Spit legend and the absence of 18 May photographs** in «Чого ми не знаємо» (claims 42, 110): stating openly why no photograph of the 18 May roundup exists and why the Arabat Spit barge account remains unverified in open NASU/SBU document collections.

## What stayed out, and why

- **Musa Mamut (claim 98)** stays out of the main narrative, keeping the first writer's decision under `plans/history-drafts/dignity-2014/rules.md` rule 5: the source pack excerpts give almost nothing about his life before his self-immolation on 23 June 1978.
- **Zekeriia's days in the morgue (claim 66)** and **the infant's death in the railway car (claim 51)** stay out, following `dignity-2014/rules.md` rule 6 (never describe a body or last minutes for dramatic effect).
- **Photograph № 8 (Amet-Khan Sultan)** stays out because it was uploaded to Wikimedia Commons from the Russian site `warheroes.ru` (as flagged in `sources.md` § Weak spots).

## How the three uncertainties were decided

1. **Chyrchyk date (claims 97 and 114).** Kept strictly separate: archival documents (KGB report and Crimean Tatar representatives' letter) date the park dispersal to 21 April 1968 (up to 1,500 participants; 111 detained per KGB vs ~300 arrested per the letter). Zekeriia Asanov's testimony remembers 1971; the text states plainly that it cannot be established from these sources whether he is describing the same day.
2. **Deaths in transit (claims 53 and 106).** Presented in full in «Чого ми не знаємо» without smoothing over the gap: the NKVD report on 151,720 deportees to Uzbekistan records 191 deaths; O. Lysenko cites researchers attributing low transit mortality to the higher paper ration norm (which does not prove what passengers actually received in each car); A. Naberukhin estimated 7,889 deaths and hypothesized that 191 was artificially calculated as 0.1%; ESU cites 7,000–7,900.
3. **Photographs № 4 and № 5.** Both are included inside the northern-exile chapter with explicit attribution in their notes stating that the name («бабуся Ісмі»), place (Krasnovyshersk / Molotov Oblast) and years (1946 / 1944) come from Wikimedia Commons descriptions and that the old UINP link for № 5 could not be opened.

## Pack notes for `claude-cto`

- No factual contradictions were found between the opened passages checked (`ua.krymr.com`, `localhistory.org.ua`, `istpravda.com.ua`, `uinp.gov.ua`, `esu.com.ua`) and `sources.md` (`23b0a6893eac`).
- `suspilne.media` returned HTTP 403 from this environment; rows citing `Шабанова 2020`, `Аккієв / Суспільне` and `Абдуллаєв 2024` use the exact words quoted in `sources.md` and state this explicitly in `additions.md`.
- Note on quote typography: several Krymr excerpts in `sources.md` contain ASCII apostrophes (`'`) or figure-dashes (`‒`, U+2012). On the page these are normalized to `’` and `—` to pass `trail-post-history-series.test.ts`; the exact wording is unchanged.

## The page

- 13 map stops across 3 views (Уся карта, Крим, Узбекистан), 15 timeline rows (with 5 world-context entries), 30 word cards (all verified in VESUM and ULIF), 8 pictures (cover monument in Sudak + 7 in-story photographs, all under free licences with credit), 5 myths, 6 open questions of history, 5 places/resources to visit, 6 discussion prompts for the reader.
- The page stays hidden: `"published": false`, no `whats_new` in `lesson.json`, not in any public list.

## Proposed news note

For `whats_new`, when the editor in charge publishes the lesson. Its row is at the end of [additions.md](additions.md).

- `en_title`: Sürgünlik: May 1944
- `uk`: Уранці 18 травня 1944 року семирічний Дилявер повернувся до хати по гребінець, ножиці й Коран. Дорога додому тривала десятиліття.
- `en`: On the morning of 18 May 1944, seven-year-old Dyliaver ran back inside for a comb, scissors, and a Quran. The road back home took decades.
