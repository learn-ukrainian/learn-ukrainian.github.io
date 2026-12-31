# Fact check · Chornobyl 1986 · E10

## Second edition · 23 December 2026 · the editor's own check

Claude Opus 5.6, who wrote this edition, checked it. No independent reader has seen it yet. Numbers are the notes in the current [reading](draft.md). The two rounds further down were made on GPT-6.3 Astra's first text and keep its numbers.

| Checked | Result |
| --- | --- |
| Quotations | Every passage in guillemets compared by script with the saved text of its source. All found except titles and headings. The KGB paper on the costumes was compared with the textbook, p. 215. The announcement was compared with the Ukrainian subtitles of the recording, and the subtitles with a machine transcript of the sound. |
| Facts new in this edition | Each opened at the record named in its note. The list is in [sources.md](sources.md). |
| Facts kept from the first text | They rest on the rounds below. The plant chronology, the profiles, the evacuation, the party letter and the commemoration of 2020 were opened again. |
| Forms | All in VESUM except proper names, the abbreviations КГБ and ЦДКФФА, the title «Врємя», «сорок-останнього» (Anna Shynkarenko's joke), «організаційно-партійної» (both parts attested), «мілірентген», and «головотяпство», which is quoted from 1986 and stands in ULIF, entry 53740. |
| Stress | 25 word cards and «дозиметр»: all match ULIF forms. |
| Russianisms | The whole text screened with `check_text` (Russian shadow, 72 Антоненко-Давидович patterns, UA-GEC). The shadow signals are capitalised names, titles and «головотяпство». 29 forms had been corrected in some other text. Each was read in its sentence here. None is an error in this text. |
| Links | 50 addresses. 46 answered, the two added after the first review among them. Kyiv City Administration, Suspilne, Natural Earth and Zenodo refuse automatic requests. |
| Page | Opened as one file at 390 and 1440 px in Chrome, and again after the first review. All 11 pictures load and enlarge, all 25 word cards open inside the window, all 12 stops answer, the map changes with the text. Nothing runs over the edge, no names overlap, no request leaves the page. |

### The 13 stress readings left open by the first text

None of them is printed, so none had to be guessed. The lesson marks stress only on the word cards.

- Eight names: Перевозченко, Ходемчук, Шашенок, Кубланов, Набока and their case forms. Spelling follows the plant's profiles, the archive credit and «Історична правда». No stress is shown.
- Юсов, Гейко, Укрінформ: no stress is shown.
- корпуси, листі: settled. The text speaks of buildings and of the casings of a turbine, so ULIF entry 102427 applies: корпуси́, корпусі́в. The letter is ULIF entry 109866: листі́.

### Where the sources disagree

| Question | Sources | In the text |
| --- | --- | --- |
| Minute of the explosions | Plant: 01:23. Institute: 01:25. | Both, note 5 |
| The fire commander's name | Institute: Кібенок. Ministry and museum: Кибенок. | Кібенок, the other in note 2 |
| Order about «базіки» | ZMINA: 27 April. Institute: 29 April. | Both, note 25 |
| When the wind turned to Kyiv | Institute: evening of 1 May. KGB readings: 07:00 on 1 May. Ukraїner: evening of 30 April. | Open question |
| How many people marched | «Вечірній Київ», quoted by Ukraїner and the Institute: over 120,000. The Institute: two thousand from each of ten districts. | Open question |
| Who insisted on the parade | Halyna Menzheres names Gorbachev from hearsay | Open question |
| Early deaths | «Слово і діло»: 31. Institute: 30. | Both, in the count |
| When and of what Володимир Шашенок died | Institute, historical note: «Удень 26 квітня від опромінення помер наладник Володимир Шашенок.» Director, document 1: «Один (прізвище не встановлено) о 06:00 помер у медсанчастині». Людмила Ігнатенко: «О десятій рано помер оператор Шишенок». Plant: wounds and burns. | «того ж ранку», «від травм», note 48. The disagreement is not decided here. |
| «Three days» | Not in the recording. The Institute writes that people were told so, and Anna Shynkarenko remembers it. Neither says that it was on the radio. | Open question |
| How many people lived in Prypiat | The Institute: 44,500 taken out and 5,000 who stayed, together 49,500. The plant: 47,500 before the accident. | Both, note 19 |
| Date of the Khreshchatyk photograph | The agency's catalogue: 1 May 1986. The street is almost empty. | Doubted in the caption |

### Not checked

- Whether anything else was read out on the radio of Prypiat. The one recording was transcribed by a speech model (faster-whisper, small) from its first to its last second. No person has listened to it for this lesson.
- Honchar's diary, the 1996 collection of documents and Shcherbak's book were read in the passages that the Institute and the historians print, not in the volumes.
- Whether the museum in Kyiv is open to visitors now. The page tells the reader to ask.

## Two sentences in the count · 30 and 31 December 2026

Section «Скільки людей постраждало?», second point. The words of both sentences are a Ukrainian specialist's. Claude Opus 5.6 put them in, wrote note 48 and opened the sources on 30 December 2026. On 31 December 2026 the specialist's last words went in: «серед яких» instead of three closed groups, «Ці числа подає» instead of «Так підсумовує», and «прізвище («Шишенок»)» instead of «ім’я» in notes 44 and 48. An independent reader compared exactly these words with the sources (hist25-src2-chorno) and found no fault.

| Source | Exact words |
| --- | --- |
| [«Слово і діло»](https://www.slovoidilo.ua/2026/04/24/infografika/suspilstvo/kilkist-postrazhdalyx-vnaslidok-avariyi-chaes-40-rokiv-zmenshylasya-2-miljony) | «безпосередньо під час вибуху й пожежі на станції загинув один її працівник, один – у результаті численних травм від обвалу перекриття» · «Ще 29 ліквідаторів, серед яких працівники АЕС, пожежники та військовослужбовці, померли в лікарнях від опіків та гострої променевої хвороби протягом двох тижнів після аварії.» |
| [Institute][uinp], director's record, document 1 | «Один (прізвище не встановлено) о 06:00 помер у медсанчастині» |
| [Institute][uinp], memories of Людмила Ігнатенко | «О десятій рано помер оператор Шишенок» (the surname is spelled so there, and there is no first name) |
| [Plant's profile of Шашенок][heroes] | «В результаті руйнування будівельних конструкцій під час вибуху він отримав чисельні поранення та опіки, від яких помер.» |
| [Institute][uinp], historical note | «Під завалами загинув старший оператор реакторного цеху Валерій Ходемчук. Удень 26 квітня від опромінення помер наладник Володимир Шашенок.» |
| [Institute][uinp], figures and dates | «30 співробітників АЕС загинули внаслідок вибуху або гострої променевої хвороби протягом кількох місяців з моменту аварії.» |

- **The sources disagree about the second death.** The Institute's note says by day and from radiation. The director's record says 06:00, Людмила Ігнатенко says ten in the morning, and the plant's profile and «Слово і діло» name injuries. This check does not decide between them.
- **«Слово і діло» gives no time of day.** The next sentence therefore says «Ці числа подає «Слово і діло»»: the source is credited with the numbers only. Its text gives 1, 1 and 29; the sum of 31 is ours.

# Checks of the first text

The unit of reference is the numbered source note in Astra's draft, which is in this branch's first commit. Its number covers the paragraph immediately above it. The [dossier](dossier.md) came from gpt-6.2-sol. The author independently checked the sample recorded at its end.

## Round 1 · 23 December 2026

**Checker** · gemini-4-neon-high via AGY, read-only. Draft SHA-256 `988d452c6d0db7807c66e84539998fbdf9e4da9a7d758589db0e6c607f0cc882`. The checker had the text, source extracts, the four actual images and the public links. It consulted the cited pages directly for passages beyond the extracts. The author recounted the individual verdicts to reconcile a preliminary arithmetic error in the report.

| Evidence class | Checked | Verified | Corrections |
| --- | ---: | ---: | ---: |
| Prose sentences | 113 | 105 | 8 |
| Marginal notes | 31 | 29 | 2 |
| Photographs and alt text | 4 | 3 | 1 |
| Map with its two links | 1 | 0 | 1 |
| Timeline | 8 | 8 | 0 |
| Word cards in context | 3 | 3 | 0 |
| Question premises | 4 | 3 | 1 |
| **Total** | **164** | **151** | **13** |

Neon classified one contradiction, three overstatements and nine imprecisions. It reported zero unavailable items. An additional check of text in guillemets found 11 exact matches in 11 spans, including titles and captions. This count overlaps the table.

### Sentence coverage

The ranges below retain the original sentence numbers. Each row includes the note itself. The exception column points to the specific verdicts in the next table. All other items in each range were verified in round 1.

| Note and sentences | Evidence checked | Exceptions |
| --- | --- | --- |
| 1.1–4 | Shcherbak excerpt, paramedic’s call, bag, gate | 1.4 |
| 2.1–4 | Same excerpt, answer, clothing and exchange about burns | 2.4 |
| 3.1–3 | Plant test sequence and Institute overview, generator and pumps | None |
| 4.1–4 | Plant chronology, shutdown button, power rise, destruction, fire and release | None |
| 5.1–3 | Three individual plant profiles, work and search | None |
| 6.1–4 | Museum account of the crews from the plant and two towns | 6.N |
| 7.1–4 | 1983 photograph, plant album and regional history of Prypiat | Image 1, 7.1 |
| 8.1–3 | Plant finding by 15:00 and Institute account of communication restrictions | None |
| 9.1–3 | Shynkarenko on the shift and water treatment | None |
| 10.1–4 | Local announcement and telephone call to the workshop | None |
| 11.1–4 | Institute account of home visits, utilities, belongings and toys | None |
| 12.1–4 | Evacuation timing and dated overflight, including image 2 | None |
| 13.1–4 | Evacuation figures and Shynkarenko’s account of departure | 13.1, 13.2 |
| 14.1–3 | Time elapsed, evening bulletin and sentence count | None |
| 15.1–4 | All five sentences checked for information and omissions | 15.N |
| 16.1–2 | Ukrainian broadcast opening and account of the search in Sweden | None |
| 17.1–5 | Historians’ account of the 30 April letter and preparations for the march | None |
| 18.1–4 | Wreaths, hand, flag, background, location and date, including image 3 | 18.2 |
| 19.1–4 | Figures, clothing and balloon in Kublanov’s frame, including image 4 | None |
| 20.1–4 | Limits of the two sources, photograph and letter | None |
| 21.1–3 | Menzheres interview, cancellation proposals and shop entrance | None |
| 22.1–4 | Square names, march and club demonstration two years later | None |
| 23.1–4 | Heiko and Naboka on preparations, detentions and the stand | None |
| 24.1–4 | Crossing, platforms, inference and decision to continue | 24.1 |
| 25.1–4 | Placards, passersby and recollected slogan | None |
| 26.1–5 | Personnel profiles and plaque account, outcomes for both workers | None |
| 27.1–4 | Slavutych, candles, memorial, flowers and wall plaque | 27.4 |
| 28.M and legend | OpenStreetMap regional and Kyiv views, relative positions | 28.M |
| 29.1–5 | Two plant photographs and Ukrinform reporting from both towns in 2021 | None |
| 30.1–4 | Content of the bulletin and chronology of public information | None |
| 31.1–2 | Restart dates and final key turn in the plant’s operating history | None |
| T1–8 | Event dates checked independently against the record linked on each row | None |
| G1–3 | Physical platform, openness in context, work of liquidators | None |
| Q1–4 | Factual premises only. Interpretations belong to readers. | Q3 |

### Author’s disposition of all 13 findings

| Item | Finding and revision | Record |
| --- | --- | --- |
| 1.4 | The guard addressed the arrivals in the plural. Keep the doctor’s answer singular. | [Gate passage][uinp] |
| 2.4 | Remove the inferred number of men. Restore the negative answer about burns and the qualification about nausea. | [Following exchange][uinp] |
| 6.N | Attribute the sequence of arrivals to the museum materials. The quoted researcher discusses a different point. | [First exhibit][log] |
| Image 1 | Describe both stacks in the alt text. | [1983 frame][view83] |
| 7.1 | Direct attention to the left and central stacks separately. | [1983 frame][view83] |
| 13.1 | The Institute reports the figure. The publication does not claim an original calculation. | [Evacuation account][uinp] |
| 13.2 | Replace an indefinite description with the reported 5,000 remaining for urgent work. | [Same paragraph][uinp] |
| 15.N | Identify the Institute’s Ukrainian text, which appears in quotation marks on the page. | [First information bulletin][uinp] |
| 18.2 | The flowering branch reaches the edge of the frame. The flag is well inside it. | [Cover photograph][wreath] |
| 24.1 | Drop the inferred group accompanying Naboka across the street. The meeting with other club members occurred later. | [Account of the crossing][club] |
| 27.4 | Identify the people who brought flowers as station workers. The source distinguishes the groups at the memorial and the plaque. | [Commemoration account][plaque] |
| 28.M | Move Slavutych north of Prypiat in the schematic. The diagram does not claim scale. | [Regional map][map] |
| Q3 | Leave the intended users of the platforms an open inference. | [Naboka’s qualification][club] |

## Round 2 · 23 December 2026

**Checker** · gemini-4-neon-high via AGY, read-only. Revised draft SHA-256 `87e05b4cc2be3ad12b4f0765d2a1971019a2020065cb7e47c80793e288d96df1`. The checker compared each revision in the table above with the relevant passages, the two affected photographs and the coordinate readings. The recheck covered both sentences where a revision split the original sentence.

**Result** · 13 of 13 findings resolved. Zero contradictions and zero unresolved factual findings. The checker also verified three details introduced in the changed lines, namely the positions of the stacks in the 1983 photograph, the flowering branch at the edge of the May Day photograph and the station workers bringing fresh flowers to the wall plaque at night. These details belong to items 7.1, 18.2 and 27.4. The checker found no further new factual claims.

After this check the author added invisible editorial comments. The resulting draft, in this branch's first commit, has SHA-256 `e1c1ea598c5b23c233492bc5a3a51e993141947ac3e31b36ab84326139800a20`. A comparison of the two Markdown renderings found identical reader text, link destinations, image URLs and image descriptions.

## Ukrainian checks on the revised reading text

The author ran the verify-ukrainian procedure across the entire visible draft, including headings, image descriptions, map, timeline, notes, glossary and prompts. Links and Markdown syntax were excluded. The unit is a distinct lookup form, with sentence-initial capitals normalized and proper names preserved.

| Facet | Evidence | Result |
| --- | --- | --- |
| Form | VESUM, `verify_words`, then name lookups and Ukrainian Orthography 2019 §142 | 1,034 checked. 1,027 have a dictionary match, but one is the wrong surname. 1,026 contextual matches and 8 name forms left to the editor. |
| Stress | `verify_stress`, ULIF paradigms and sense labels, then tagged retries | Of 1,034 keys, 101 have no multisyllabic stress question. Of the other 933, the first pass returned 831 clear, 90 ambiguous and 12 pending. After contextual checks, 13 remain marked. |
| Shadow | `check_russian_shadow` on all 1,034 forms | All 20 signals concern names or abbreviations. No claim of a Russianism, calque, surzhyk or paronym error follows from those signals. |
| Glossary | ULIF form records 3048664, 820161, 1846121 | All three displayed accents match their exact forms. PULS returned no level for these headwords. No CEFR level is inferred. |

**Editorial marks.** An invisible `VERIFY` comment identifies each affected passage. The spellings come from the cited records. No accent is supplied for any of the following items.

- The eight unresolved name forms are Перевозченко, Перевозченка, Ходемчук, Ходемчуку, Шашенок, Кубланов, Набока and Набоки. The VESUM hit for Набока is a masculine oblique form of a different surname. The testimony identifies the speaker as Інна Набока. See [the profiles][heroes], [the plaque][plaque], [the photograph credit][questions] and [the broadcast][club]. <!-- VERIFY -->
- The same eight forms, plus Юсов, Гейко and Укрінформ, lack a secure stress reading. The further dictionary search, including ВТС, did not establish the proper names’ stress. <!-- VERIFY -->
- Two ordinary forms retain more than one reading in the stress tool after tagged retries. ULIF entry 102427 distinguishes buildings from bodies for корпуси, and entry 109866 distinguishes a written message from foliage for листі. The relevant senses are clear. Keep these two flags for a reading aloud. <!-- VERIFY -->

For pronouns with missing ULIF tables, the СУМ-20 mirror supplied the prepositional form in the entry for він. The ВТС entry for вона was used only as fallback for the pronoun reading. These are secondary checks. The Institute’s published excerpt establishes the wording of the doctor’s recollection, without identifying the edition or the interview date. The draft uses neither as a premise.

The three passes produced 3,001 form, shadow and stress records. The eight form gaps overlap the 13 stress gaps. No dictionary transport failure was counted as a pass. The second editor owns the remaining 13 distinct readings.

[uinp]: https://uinp.gov.ua/informaciyni-materialy/zhurnalistam/informaciyni-materialy-do-rokovyn-avariyi-na-chornobylskiy-aes
[heroes]: https://chnpp.gov.ua/ua/about/labour-glory/heroi-likvidatory
[log]: https://mvs.gov.ua/news/pamiat-shho-govorit-cerez-reci-unikalni-eksponati-nacionalnogo-muzeiu-cornobil
[view83]: https://chnpp.gov.ua/images/phocagallery/history/thumbs/phoca_thumb_l_1983_view_to_chnpp_prip.jpg
[questions]: https://www.istpravda.com.ua/articles/60910e9d4fe3c/
[wreath]: https://www.ukrainer.net/wp-content/uploads/2023/04/0-23.jpg
[club]: https://www.radiosvoboda.org/a/943855.html
[plaque]: https://chnpp.gov.ua/ua/infotsentr/novyny/5495-vshanuvannya-pam-yati-gerojiv-likvidatoriv-chornobilskoji-katastrofi
[map]: https://www.openstreetmap.org/#map=8/50.98/30.50
