# Ukrainian form receipts · v5

**1892 distinct keys in the plan, source transcription and two stress decisions. 365 further dictionary headwords checked. 2257 rows in all.** All checks used Sources MCP. No web dictionary substitution. No tool transport gaps in the final row set. These are form receipts for the editors. They leave sentence-level judgement, idiom and recorded pronunciation to independent review.

| Scope | Rows still requiring a decision |
|---|---:|
| Lesson models, banks and cues | 3 |
| Other Standard transcription only | 72 |
| Other desk material | 0 |
| Additional dictionary keys only | 31 |
| Total | 106 |

### Reading the evidence

- The left key is the query to `verify_words`, `verify_stress` and `check_russian_shadow`. Strip punctuation and teaching accents from unaccented source keys, unify apostrophes as ASCII and fold sentence capitals. Preserve personal and geographic keys. Holiday forms use the lower dictionary index and §52 for printed capitals. L gives first specification, S identifies the Standard, P the plan or progression, M media and key a headword reached while checking another word.
- **V** lists every VESUM lemma and tag, including alternative analyses. **U** gives `query_ulif_records` compact headword, entry number and matched surface from the forms or visible paradigm. A returned headword alone cannot settle an inflection. Parse gaps in personal pronouns are cross-checked against the explicit §108 table and interrogatives against §112. The section evidence is a separate authority. An isolated symbol, ending or broken transcription in line 579 has no word-level reading. The corresponding whole words are checked separately.
- **Stress** gives the oracle response. After an arrow are retry keys, tags and output. A context selection uses the identified ULIF homonym and its sense or paradigm after an ambiguous return. A retry in the source-text or headword inventory tests one candidate only. Use the context of the model to select a homograph. A monosyllable or unaccentable sign returned invalid_input and takes no teaching accent. Compare the returned spelling itself. An unresolved reading stays marked even if the spelling is attested.
- **Spelling** is the result of `query_pravopys(topic=section number)` for the authorised 2019 edition. Left of the slash are applicable sections for the shape or paradigm. Right of it are up to four exact spelling occurrences in the returned sections after removal of layout hyphenation, stress and case. A dash means rule evidence alone. A citation to a general rule does not imply the word is a printed example. The spelling of signs and initials also follows §§45, 49–50, 52 and 155–158. See the page key below.
- **Level** lists exact headword hits from `query_cefr_level` with PULS IDs. A dash is unresolved membership. Among lexical lesson keys 761 have an A1 candidate, 250 have only other listed levels and 107 have no match. Check higher entries against the specific mandatory task and teach narrowly in frames. Do not equate PULS membership with a learner's knowledge.
- **Shadow** reports the morphology screen alone. Proper names and attested words are not adverse findings. **Decision** gives form evidence or marks VESUM miss, absent ULIF form, accent gap, unresolved choice or comparison needed. A flag applies to every occurrence of that key. Resolve before learner release. Unchanged Standard text remains quoted even where the form should never become a model.

### Two stress decisions

The explicit queries `почува́єтеся` and `почу́ваєтеся` both returned **почу́ваєтеся**, ULIF 183854, form 3183860. The explicit queries `одина́дцяти` and `одинадцяти́` both returned **одинадцяти́**, ULIF 144458, forms 2460342, 2460344 and 2460350. Use the returned readings if marked. The lesson text stays in normal unaccented spelling until annotation. In both cases the accented input from the feedback disagrees with the inflected form. The numeral investigation belongs to the desk, outside the productive count.

### Usage triage

The paired searches used `search_style_guide` and `search_text` scoped to `antonenko-davydovych-yak-my-hovorymo`, plus `search_ua_gec_errors` and `search_heritage` with a two-hit display limit. The book pages below are search returns, not rulings.

| Query | Structured / book pages | UA-GEC / heritage | Action |
|---|---|---|---|
| як справи | 0 / 56, 95 | 0 / 2 | L08 only with an acquaintance or friend |
| добрий день | 0 / 50, 32 | 0 / 2 | L07 polite opening |
| будь ласка | 180 concerns a different verb / 95, 58 | 0 / 2 | Keep the request formula |
| столові прибори | 0 / 0 | 0 / 0 | Source text only. Teach individual utensils. |

**Russianism.** No adverse verdict. The shadow screen is insufficient and no Russian-language evidence was used.

**Calque.** Avoid an automatic welfare question at first contact. The searches do not establish an error in the familiar question itself.

**Mixed usage.** No mixed-language form is proposed for learner production. Quoted misses remain separate.

**Paronym.** No substitution from a similar-looking lemma. The vehicle in L02 takes the indeclinable neuter reading. Competing homographs remain visible.

**Fallbacks.** The СУМ-20 mirror returned спеко́тно, with no official record supplied. For гроші entry 55840 has no accent. The oracle retry remained ambiguous, the СУМ-20 mirror was missing and ВТС gives гро́ші for money. Confirm before marking. For продавчиня the ULIF lookup, the mirror and restricted ВТС via `search_slovnyk_me` did not settle stress. Keep the accent open. The role itself occurs in Standard 448.

## Form ledger

| Key | Scope | V · count and analyses | U · query, entry and reading | Stress | Spelling §§ rule / examples | Level | Shadow | Decision |
|---|---|---|---|---|---|---|---|---|
| а | L01 S | 3 · а conj:coord, а intj, а part | а 13612 а, 13613 а, 13614 а | invalid_input | 43,44 / 4,6,7,9 | а A1#5937,B2#5938 | clear | recorded |
| або | S | 1 · або conj:coord | або 13739 А́бо, 13740 або́, 13741 або́, 13742 або́ | ok або́ | 43 / 9,10,11,23 | або A1#5932 | clear | recorded |
| авдиторія | S | 1 · авдиторія noun:inanim:f:v_naz | авдиторія 13992 авдито́рія | ok авдито́рія | 4,68 / 131 | авдиторія — | clear | recorded |
| Австралія | L42 | 1 · Австралія noun:inanim:f:v_naz:prop:geo | Австралія 1831 Австра́лія | ok Австра́лія | 4,50,68,152 / — | Австралія A1#5924 | clear | recorded |
| автобус | L39 S | 2 · автобус noun:inanim:m:v_naz, автобус noun:inanim:m:v_zna | автобус 14263 авто́бус | ok авто́бус | 68 / — | автобус A1#5920 | clear | recorded |
| автовокзал | L41 S | 2 · автовокзал noun:inanim:m:v_naz, автовокзал noun:inanim:m:v_zna | автовокзал 14284 автовокза́л | ok автовокза́л | 68 / 35,54 | автовокзал A1#5918 | clear | recorded |
| адаптовані | S | 6 · адаптований adj:p:v_naz:adjp:pasv:imperf, адаптований adj:p:v_zna:rinanim:adjp:pasv:imperf, адаптований adj:p:v_kly:adjp:pasv:imperf, адаптований adj:p:v_naz:adjp:pasv:perf:compb, адаптований adj:p:v_zna:rinanim:adjp:pasv:perf:compb, адаптований adj:p:v_kly:adjp:pasv:perf:compb | адаптований 15107 адапто́вані | ok адапто́вані | 103 / — | адаптований — | clear | recorded |
| адекватно | S | 1 · адекватно adv:compb | адекватно 15154 адеква́тно | ok адеква́тно | 41 / — | адекватно — | clear | recorded |
| адреса | L35 S | 1 · адреса noun:inanim:f:v_naz | адреса 15281 адре́са | ok адре́са | 68 / — | адреса A1#5904 | clear | recorded |
| адресат | L35 S | 1 · адресат noun:anim:m:v_naz | адресат 15284 адреса́т | ok адреса́т | 68 / — | адресат B1#5903 | clear | recorded |
| адресу | L62 S | 4 · адрес noun:inanim:m:v_rod:arch, адрес noun:inanim:m:v_dav:arch, адрес noun:inanim:m:v_mis:arch, адреса noun:inanim:f:v_zna | адрес 15280 а́дресу • адреса 15281 адре́су | ambiguous а́дресу адре́су → а́дресу адрес Case=Dat,Gender=Masc,Number=Sing,upos=NOUN ok а́дресу | 68 / — | адрес — • адреса A1#5904 | clear | recorded |
| аеропорт | L41 S | 2 · аеропорт noun:inanim:m:v_naz, аеропорт noun:inanim:m:v_zna | аеропорт 15432 аеропо́рт | ok аеропо́рт | 68 / — | аеропорт A1#5901 | clear | recorded |
| Азія | L42 | 1 · Азія noun:inanim:f:v_naz:prop:geo | Азія 2083 А́зія | ok А́зія | 4,50,68,152 / 50 | Азія A1#5899 | clear | recorded |
| активної | S | 1 · активний adj:f:v_rod:compb | активний 15982 акти́вної | ok акти́вної | 3,103 / — | активний A1#5892 | clear | recorded |
| але | L58 S | 3 · але conj:coord, але intj, але part | але 16215 але́, 16216 але́, 16217 але́ | ok але́ | 43,44 / 7,9,10,11 | але B1#5879,A1#5880,A2#5881 | clear | recorded |
| Алжиру | S | 6 · Алжир noun:inanim:m:v_rod:prop:geo:up19:xp1, Алжир noun:inanim:m:v_dav:prop:geo:xp1, Алжир noun:inanim:m:v_mis:prop:geo:xp1, Алжир noun:inanim:m:v_rod:prop:geo:xp2, Алжир noun:inanim:m:v_dav:prop:geo:xp2, Алжир noun:inanim:m:v_mis:prop:geo:xp2 | Алжир 2266 Алжи́ру, 16300 Алжи́ру | ok Алжи́ру | 50,68,152 / 82 | Алжир — | hit | recorded |
| алфавіт | S | 2 · алфавіт noun:inanim:m:v_naz, алфавіт noun:inanim:m:v_zna | алфавіт 16504 алфа́ві́т | ok алфа́ві́т | 68 / — | алфавіт A1#5873 | clear | recorded |
| Америка | L42 | 1 · Америка noun:inanim:f:v_naz:prop:geo | Америка 2521 Аме́рика | ok Аме́рика | 50,68,152 / 129,151 | Америка A1#5867 | hit | recorded |
| англійський | L14 | 3 · англійський adj:m:v_naz, англійський adj:m:v_zna:rinanim, англійський adj:m:v_kly | англійський 17331 англі́йський | ok англі́йський | 5,26,103 / 134,135 | англійський — | clear | recorded |
| англійською | L14 | 2 · англійська noun:inanim:f:v_oru, англійський adj:f:v_oru | англійська not_found • англійський 17331 англі́йською | ok англі́йською | 4,5,26,68,103 / — | англійська — • англійський — | clear | recorded |
| анкета | L17 S | 1 · анкета noun:inanim:f:v_naz | анкета 17634 анке́та | ok анке́та | 68 / — | анкета A2#5858 | clear | recorded |
| анкети | S | 4 · анкета noun:inanim:f:v_rod, анкета noun:inanim:p:v_naz, анкета noun:inanim:p:v_zna, анкета noun:inanim:p:v_kly | анкета 17634 анке́ти | ok анке́ти | 68 / — | анкета A2#5858 | clear | recorded |
| Антарктида | L42 | 1 · Антарктида noun:inanim:f:v_naz:prop:geo | Антарктида 2873 Антаркти́да | ok Антаркти́да | 50,68,152 / 50,129 | Антарктида A1#5856 | hit | recorded |
| апостроф | S | 2 · апостроф noun:inanim:m:v_naz, апостроф noun:inanim:m:v_zna | апостроф 13596 апо́стро́ф | ok апо́стро́ф | 68 / 7,63,138,144 | апостроф A1#5844 | clear | recorded |
| аптека | L51 S | 1 · аптека noun:inanim:f:v_naz | аптека 18671 апте́ка | ok апте́ка | 68 / 123 | аптека A1#5843 | clear | recorded |
| Африка | L42 | 1 · Африка noun:inanim:f:v_naz:prop:geo | Африка 3485 А́фрика | ok А́фрика | 50,68,152 / 129,152 | Африка A1#5811 | hit | recorded |
| афіша | L46 | 1 · афіша noun:inanim:f:v_naz | афіша 20084 афі́ша | ok афі́ша | 68 / — | афіша — | clear | recorded |
| б | L03 S | 1 · б part | б 20302 б | invalid_input | 44,45 / 7,9,18,23 | б — | clear | symbol or fragment |
| бабусю | L43 S | 2 · бабуся noun:anim:f:v_zna, бабуся noun:anim:f:v_kly | бабуся 3705 Бабу́сю, 20444 бабу́сю | ok бабу́сю | 4,68 / 74 | бабуся A2#5807 | clear | recorded |
| бабуся | L11 S | 1 · бабуся noun:anim:f:v_naz | бабуся 3705 Бабу́ся, 20444 бабу́ся | ok бабу́ся | 4,68 / 25 | бабуся A2#5807 | clear | recorded |
| бабусі | L43 S | 6 · бабуся noun:anim:f:v_rod, бабуся noun:anim:f:v_dav, бабуся noun:anim:f:v_mis, бабуся noun:anim:p:v_naz, бабуся noun:anim:p:v_zna:rare, бабуся noun:anim:p:v_kly | бабуся 3705 Бабу́сі, 20444 бабу́сі | ok бабу́сі | 68 / — | бабуся A2#5807 | clear | recorded |
| багаж | L41 | 2 · багаж noun:inanim:m:v_naz, багаж noun:inanim:m:v_zna | багаж 20505 бага́ж | ok бага́ж | 5,68 / 5,163 | багаж — | clear | recorded |
| бажати | L60 | 1 · бажати verb:imperf:inf | бажати 21125 бажа́ти | ok бажа́ти | 118 / — | бажати A1#5789 | clear | recorded |
| бажаю | L61 S | 1 · бажати verb:imperf:pres:s:1 | бажати 21125 бажа́ю | ok бажа́ю | 4,115 / 161 | бажати A1#5789 | clear | recorded |
| базових | S | 3 · базовий adj:p:v_rod:compb, базовий adj:p:v_zna:ranim:compb, базовий adj:p:v_mis:compb | базовий 21216 ба́зових | ok ба́зових | 103 / — | базовий — | clear | recorded |
| базуються | S | 1 · базуватися verb:rev:imperf:pres:p:3 | базуватися 21223 базу́ються | ok базу́ються | 4,26,115 / — | базуватися — | clear | recorded |
| банк | L37 S | 2 · банк noun:inanim:m:v_naz, банк noun:inanim:m:v_zna | банк 4121 Банк, 21977 банк | invalid_input | 68 / 54 | банк A1#5778 | clear | recorded |
| басейн | L30 S | 2 · басейн noun:inanim:m:v_naz, басейн noun:inanim:m:v_zna | басейн 22490 басе́йн | ok басе́йн | 68 / — | басейн A1#5767 | clear | recorded |
| батьки | L11 | 6 · батьки noun:anim:p:v_naz:ns, батьки noun:anim:p:v_zna:ns:rare, батьки noun:anim:p:v_kly:ns, батько noun:anim:p:v_naz, батько noun:anim:p:v_zna:rare, батько noun:anim:p:v_kly | батьки 22687 Батьки́, 22688 батьки́ • батько 22698 батьки́ | ok батьки́ | 26,68 / 24,35,88 | батьки A1#5764 • батько A1#5762 | clear | recorded |
| батько | L11 | 1 · батько noun:anim:m:v_naz | батько 22698 ба́тько | ok ба́тько | 26,68 / 23,33,41,66 | батько A1#5762 | clear | recorded |
| батьків | S | 7 · батьки noun:anim:p:v_rod:ns, батьки noun:anim:p:v_zna:ns, батьків adj:m:v_naz, батьків adj:m:v_zna:rinanim, батьків adj:m:v_kly, батько noun:anim:p:v_rod, батько noun:anim:p:v_zna | батьки 22687 Батькі́в, 22688 батькі́в • батьків 4390 Ба́тьків, 22689 ба́тьків • батько 22698 батькі́в | ambiguous батькі́в ба́тьків | 26,68,103 / 9,89,101 | батьки A1#5764 • батьків — • батько A1#5762 | clear | choice <!-- VERIFY --> |
| бачити | L43 | 1 · бачити verb:imperf:inf | бачити 22798 ба́чити | ok ба́чити | 118 / 44 | бачити A1#5760 | clear | recorded |
| бачиш | L43 | 1 · бачити verb:imperf:pres:s:2:insert | бачити 22798 ба́чиш | ok ба́чиш | 115 / 158 | бачити A1#5760 | clear | recorded |
| бачу | L43 | 1 · бачити verb:imperf:pres:s:1:insert | бачити 22798 ба́чу | ok ба́чу | 115 / 158,159,161 | бачити A1#5760 | clear | recorded |
| без | S | 1 · без prep | без 22991 без, 22992 без | invalid_input | 42 / 7,9,31,35 | без A1#5757 | clear | recorded |
| безпосередньо | S | 1 · безпосередньо adv:compb | безпосередньо 23967 безпосере́дньо | ok безпосере́дньо | 26,41 / 158,163 | безпосередньо — | clear | recorded |
| берег | L55 | 2 · берег noun:inanim:m:v_naz, берег noun:inanim:m:v_zna | берег 4852 Бе́рег, 24818 Бе́рег, 24819 бе́рег | ok бе́рег | 5,68 / 9,40,158 | берег A2#5742 | clear | recorded |
| березень | L28 | 2 · березень noun:inanim:m:v_naz, березень noun:inanim:m:v_zna | березень 24867 бе́резень | ok бе́резень | 26,68 / — | березень A1#5740 | clear | recorded |
| березня | L60 | 1 · березень noun:inanim:m:v_rod | березень 24867 бе́резня | ok бе́резня | 4,68 / 106 | березень A1#5740 | clear | recorded |
| березні | L28 | 4 · березень noun:inanim:m:v_mis, березень noun:inanim:p:v_naz, березень noun:inanim:p:v_zna, березень noun:inanim:p:v_kly | березень 24867 бе́резні | ok бе́резні | 68 / — | березень A1#5740 | clear | recorded |
| березі | L55 | 3 · берег noun:inanim:m:v_mis, береза noun:inanim:f:v_dav, береза noun:inanim:f:v_mis | берег 4852 Бе́резі, 24818 Бе́резі, 24819 бе́резі • береза 4889 Бере́зі, 24860 Бере́зі, 24861 Бере́зі, 24862 бере́зі, 24863 бере́зі | ambiguous бе́резі бере́зі → бе́резі берег Case=Loc,Gender=Masc,Number=Sing,upos=NOUN ok бе́резі | 68 / 86 | берег A2#5742 • береза — | clear | recorded |
| блакитний | L18 | 3 · блакитний adj:m:v_naz:compb, блакитний adj:m:v_zna:rinanim:compb, блакитний adj:m:v_kly:compb | блакитний 26719 Блаки́тний, 26720 блаки́тний | ok блаки́тний | 103 / — | блакитний A1#5702 | clear | recorded |
| блакитні | L18 | 3 · блакитний adj:p:v_naz:compb, блакитний adj:p:v_zna:rinanim:compb, блакитний adj:p:v_kly:compb | блакитний 26719 no form, 26720 блаки́тні | ok блаки́тні | 103 / — | блакитний A1#5702 | clear | recorded |
| бланк | L36 | 2 · бланк noun:inanim:m:v_naz, бланк noun:inanim:m:v_zna | бланк 26734 бланк | invalid_input | 68 / — | бланк B1#5701 | clear | recorded |
| бланку | S | 3 · бланк noun:inanim:m:v_dav, бланк noun:inanim:m:v_mis, бланк noun:inanim:m:v_kly | бланк 26734 бла́нку | ok бла́нку | 68 / — | бланк B1#5701 | clear | recorded |
| близьких | S | 6 · близький adj:p:v_rod:compb, близький adj:p:v_zna:ranim:compb, близький adj:p:v_mis:compb, близькі noun:anim:p:v_rod:ns, близькі noun:anim:p:v_zna:ns, близькі noun:anim:p:v_mis:ns | близький 26832 близьки́х • близькі not_found | ok близьки́х | 26,68,103 / 35 | близький A2#5698 • близькі — | clear | recorded |
| близько | L37 S | 2 · близько adv:compb, близько prep | близько 26835 бли́зько, 26836 бли́зько | ok бли́зько | 26,41,42 / 26,44 | близько A2#5696,A1#5697 | clear | recorded |
| бо | L59 S | 2 · бо conj:subord, бо part | бо 27135 бо, 27136 бо | invalid_input | 43,44 / 1,9,27,32 | бо B2#5687,A1#5688 | clear | recorded |
| болить | L52 S | 1 · боліти verb:imperf:pres:s:3:xp2 | боліти 27664 боли́ть, 27665 no form, 27666 no form | ok боли́ть | 26,115 / — | боліти A1#5676 | clear | recorded |
| болять | L52 | 1 · боліти verb:imperf:pres:p:3:xp2 | боліти 27664 боля́ть, 27665 no form, 27666 no form | ok боля́ть | 4,26,115 / — | боліти A1#5676 | clear | recorded |
| боліти | L52 | 2 · боліти verb:imperf:inf:xp1, боліти verb:imperf:inf:xp2 | боліти 27664 болі́ти, 27665 болі́ти, 27666 болі́ти | ok болі́ти | 118 / — | боліти A1#5676 | clear | recorded |
| борщ | L24 | 2 · борщ noun:inanim:m:v_naz, борщ noun:inanim:m:v_zna | борщ 5967 Борщ, 28176 борщ | invalid_input | 68 / — | борщ A1#5669 | clear | recorded |
| брат | L11 | 1 · брат noun:anim:m:v_naz | брат 28520 брат | invalid_input | 68 / 19,88,161,164 | брат A1#5658 | clear | recorded |
| брати | S | 4 · брат noun:anim:p:v_naz, брат noun:anim:p:v_zna:rare, брат noun:anim:p:v_kly, брати verb:imperf:inf | брат 28520 брати́ • брати 28535 бра́ти | ambiguous брати́ бра́ти | 68,118 / 11,88,94,159 | брат A1#5658 • брати A2#5657 | clear | choice <!-- VERIFY --> |
| був | L32 S | 1 · бути verb:imperf:past:m | бути 30317 no form, 30318 був | invalid_input | 115 / 23,25,43,44 | бути A1#5622 | clear | recorded |
| бувай | L08 S | 1 · бувати verb:imperf:impr:s:2 | бувати 29339 бува́й | ok бува́й | 116 / — | бувати A2#5645 | clear | recorded |
| буде | L54 S | 1 · бути verb:imperf:futr:s:3 | бути 30317 no form, 30318 бу́де | ok бу́де | 115 / 41,115,158 | бути A1#5622 | clear | recorded |
| будемо | L54 S | 1 · бути verb:imperf:futr:p:1 | бути 30317 no form, 30318 бу́демо | ok бу́демо | 115 / 115 | бути A1#5622 | clear | recorded |
| будете | L54 S | 1 · бути verb:imperf:futr:p:2 | бути 30317 no form, 30318 бу́дете | ok бу́дете | 115 / 115 | бути A1#5622 | clear | recorded |
| будеш | L54 S | 1 · бути verb:imperf:futr:s:2 | бути 30317 no form, 30318 бу́деш | ok бу́деш | 115 / 115 | бути A1#5622 | clear | recorded |
| будинки | L20 S | 3 · будинок noun:inanim:p:v_naz, будинок noun:inanim:p:v_zna, будинок noun:inanim:p:v_kly | будинок 29420 буди́нки | ok буди́нки | 68 / — | будинок A1#5641 | clear | recorded |
| будинку | S | 4 · будинок noun:inanim:m:v_rod, будинок noun:inanim:m:v_dav, будинок noun:inanim:m:v_mis, будинок noun:inanim:m:v_kly | будинок 29420 буди́нку | ok буди́нку | 68 / 23,82,83,86 | будинок A1#5641 | clear | recorded |
| будинок | L19 S | 2 · будинок noun:inanim:m:v_naz, будинок noun:inanim:m:v_zna | будинок 29420 буди́нок | ok буди́нок | 68 / 35,44,54,62 | будинок A1#5641 | clear | recorded |
| буду | L54 S | 2 · буда noun:inanim:f:v_zna, бути verb:imperf:futr:s:1 | буда 6547 Бу́ду, 29384 бу́ду, 29385 бу́ду • бути 30317 no form, 30318 бу́ду | ok бу́ду | 68,115 / 115 | буда — • бути A1#5622 | clear | recorded |
| будуть | L54 S | 1 · бути verb:imperf:futr:p:3 | бути 30317 no form, 30318 бу́дуть | ok бу́дуть | 26,115 / 32,115 | бути A1#5622 | clear | recorded |
| будь | L09 S | 1 · бути verb:imperf:impr:s:2 | бути 30317 no form, 30318 будь | invalid_input | 26,116 / 26,39,41,44 | бути A1#5622 | clear | recorded |
| буква | L34 | 1 · буква noun:inanim:f:v_naz | буква 29629 бу́ква | ok бу́ква | 68 / 5,6,7,16 | буква A1#5631 | clear | recorded |
| була | L32 S | 3 · булий adj:f:v_naz:arch, булий adj:f:v_kly:arch, бути verb:imperf:past:f | булий 29761 бу́ла • бути 30317 no form, 30318 була́ | ambiguous бу́ла була́ → була́ бути Aspect=Imp,Gender=Fem,Number=Sing,Tense=Past,VerbForm=Fin,upos=VERB ok була́ | 103,115 / 44,115,158,161 | булий — • бути A1#5622 | clear | recorded |
| були | L32 S | 1 · бути verb:imperf:past:p | бути 30317 no form, 30318 були́ | ok були́ | 115 / 115,157,158,163 | бути A1#5622 | clear | recorded |
| було | L32 S | 1 · бути verb:imperf:past:n:insert | бути 30317 no form, 30318 було́ | ok було́ | 115 / 23,41,155,156 | бути A1#5622 | clear | recorded |
| бути | L32 S | 1 · бути verb:imperf:inf | бути 30317 Бу́ти, 30318 бу́ти | ok бу́ти | 118 / 25,48,62,115 | бути A1#5622 | clear | recorded |
| бібліотека | L32 S | 1 · бібліотека noun:inanim:f:v_naz | бібліотека 25425 бібліоте́ка | ok бібліоте́ка | 68 / 54,123 | бібліотека A1#5735 | clear | recorded |
| бібліотеці | L32 | 2 · бібліотека noun:inanim:f:v_dav, бібліотека noun:inanim:f:v_mis | бібліотека 25425 бібліоте́ці | ok бібліоте́ці | 68 / — | бібліотека A1#5735 | clear | recorded |
| бігати | L30 | 1 · бігати verb:imperf:inf | бігати 25474 бі́гати | ok бі́гати | 5,118 / — | бігати A1#5731 | clear | recorded |
| білий | L18 | 3 · білий adj:m:v_naz:compb, білий adj:m:v_zna:rinanim:compb, білий adj:m:v_kly:compb | білий 7264 Бі́лий, 25712 бі́лий | ok бі́лий | 103 / — | білий A1#5714 | clear | recorded |
| в | L03 S | 1 · в prep | в 30592 в | invalid_input | 23,42 / 2,3,5,6 | в — | clear | recorded |
| ваги | S | 7 · вага noun:inanim:f:v_rod, вага noun:inanim:p:v_naz, вага noun:inanim:p:v_zna, вага noun:inanim:p:v_kly, ваги noun:inanim:p:v_naz:ns, ваги noun:inanim:p:v_zna:ns, ваги noun:inanim:p:v_kly:ns | вага 30633 Ва́ги, 30634 Ваги́, 30635 ва́ги/ваги́ • ваги 30650 ва́ги | ambiguous ва́ги ваги́ → вага Case=Gen,Gender=Fem,Number=Sing,upos=NOUN ok ваги́ | 5,68 / 155,158 | вага A2#5616 • ваги — | clear | choice <!-- VERIFY --> |
| вагон | L40 | 2 · вагон noun:inanim:m:v_naz, вагон noun:inanim:m:v_zna | вагон 30678 ваго́н | ok ваго́н | 5,68 / — | вагон A2#5614 | clear | recorded |
| вагона | L40 S | 2 · вагон noun:inanim:m:v_rod, вагон noun:inanim:m:v_zna:var | вагон 30678 ваго́на | ok ваго́на | 5,68 / 82 | вагон A2#5614 | clear | recorded |
| важливих | S | 3 · важливий adj:p:v_rod:compb, важливий adj:p:v_zna:ranim:compb, важливий adj:p:v_mis:compb | важливий 30829 важли́вих | ok важли́вих | 103 / — | важливий A1#5610 | clear | recorded |
| валют | L37 S | 1 · валюта noun:inanim:p:v_rod | валюта 31172 валю́т | ok валю́т | 4,68 / — | валюта A2#5597 | clear | recorded |
| валюта | L37 | 1 · валюта noun:inanim:f:v_naz | валюта 31172 валю́та | ok валю́та | 4,68 / — | валюта A2#5597 | clear | recorded |
| вам | L17 S | 1 · ви noun:anim:p:v_dav:pron:pers:2 | ви 34024 parse_error • §108 | invalid_input | 108 / 41,48,60,108 | ви A1#5488 | clear | recorded |
| ванна | L19 | 5 · ванна noun:inanim:f:v_naz:xp1, ванна noun:inanim:f:v_naz:xp2, ванна noun:inanim:f:v_kly:xp2, ванний adj:f:v_naz, ванний adj:f:v_kly | ванна 31251 ва́нна, 31252 ва́нна • ванний 31254 ва́нна | ok ва́нна | 68,103 / 76,128 | ванна A1#5595 • ванний A1#5594 | clear | recorded |
| варіантів | S | 1 · варіант noun:inanim:p:v_rod | варіант 31409 варіа́нтів | ok варіа́нтів | 68 / 25,163 | варіант A1#5588 | clear | recorded |
| вас | L07 S | 3 · ви noun:anim:p:v_rod:pron:pers:2, ви noun:anim:p:v_zna:pron:pers:2, ви noun:anim:p:v_mis:pron:pers:2 | ви 34024 parse_error • §108 | invalid_input | 108 / 60,108,157,158 | ви A1#5488 | clear | recorded |
| Василеві | S | 7 · Василів adj:p:v_naz, Василів adj:p:v_zna:rinanim, Василів adj:p:v_kly, Василів noun:anim:m:v_mis:prop:lname, Василів noun:inanim:m:v_mis:prop:geo, Василь noun:anim:m:v_dav:prop:fname, Василь noun:anim:m:v_mis:prop:fname | Василів 8084 Васи́леві, 31523 Васи́леві, 31524 Васи́леві • Василь 8056 Василе́ві | ambiguous Василе́ві Васи́леві | 49,50,68,103,152 / — | Василів — • Василь — | hit | choice <!-- VERIFY --> |
| Василь | S | 1 · Василь noun:anim:m:v_naz:prop:fname | Василь 8056 Васи́ль | ok Васи́ль | 26,49,68 / 23,24,143,158 | Василь — | hit | recorded |
| Василю | S | 3 · Василь noun:anim:m:v_dav:prop:fname, Василь noun:anim:m:v_mis:prop:fname, Василь noun:anim:m:v_kly:prop:fname | Василь 8056 Василю́/Васи́лю | ambiguous Василю́ Васи́лю → Василь Animacy=Anim,Case=Voc,Gender=Masc,Number=Sing,upos=PROPN ok Васи́лю | 4,49,68 / — | Василь — | hit | choice <!-- VERIFY --> |
| Василя | S | 2 · Василь noun:anim:m:v_rod:prop:fname, Василь noun:anim:m:v_zna:prop:fname | Василь 8056 Василя́ | ok Василя́ | 4,49,68 / 82,142 | Василь — | hit | recorded |
| Василі | S | 3 · Василь noun:anim:m:v_mis:prop:fname, Василь noun:anim:p:v_naz:prop:fname, Василь noun:anim:p:v_kly:prop:fname | Василь 8056 Василі́ | ok Василі́ | 49,68 / — | Василь — | hit | recorded |
| ваш | L12 S | 3 · ваш adj:m:v_naz:pron:pos, ваш adj:m:v_zna:rinanim:pron:pos, ваш adj:m:v_kly:pron:pos | ваш 31666 Ваш, 31667 ваш | invalid_input | 110 / 60,110 | ваш A1#5583 | clear | recorded |
| ваша | L12 S | 2 · ваш adj:f:v_naz:pron:pos, ваш adj:f:v_kly:pron:pos | ваш 31666 no form, 31667 ва́ша | ok ва́ша | 110 / 156 | ваш A1#5583 | clear | recorded |
| ваше | L09 S | 3 · ваш adj:n:v_naz:pron:pos, ваш adj:n:v_zna:pron:pos, ваш adj:n:v_kly:pron:pos | ваш 31666 no form, 31667 ва́ше | ok ва́ше | 110 / — | ваш A1#5583 | clear | recorded |
| ваші | L12 S | 3 · ваш adj:p:v_naz:pron:pos, ваш adj:p:v_zna:rinanim:pron:pos, ваш adj:p:v_kly:pron:pos | ваш 31666 Ва́ші, 31667 ва́ші | ok ва́ші | 110 / — | ваш A1#5583 | clear | recorded |
| ввечері | L29 | 1 · ввечері adv | ввечері 31891 вве́чері | ok вве́чері | 41 / 41 | ввечері — | clear | recorded |
| вдома | L29 | 1 · вдома adv | вдома 32393 вдо́ма | ok вдо́ма | 41 / 43 | вдома — | clear | recorded |
| вдячності | S | 6 · вдячність noun:inanim:f:v_rod, вдячність noun:inanim:f:v_dav, вдячність noun:inanim:f:v_mis, вдячність noun:inanim:p:v_naz, вдячність noun:inanim:p:v_zna, вдячність noun:inanim:p:v_kly | вдячність 32466 вдя́чності | ok вдя́чності | 4,68 / — | вдячність — | clear | recorded |
| велика | L19 S | 2 · великий adj:f:v_naz:compb, великий adj:f:v_kly:compb | великий 32645 no form, 32646 вели́ка | ambiguous вели́ка → вели́ка великий Case=Nom,Gender=Fem,Number=Sing,upos=ADJ ok вели́ка | 103 / 45,46,47,48 | великий A1#5549 | clear | recorded |
| великдень | L61 | 2 · великдень noun:inanim:m:v_naz, великдень noun:inanim:m:v_zna | великдень 32643 Вели́кдень | ok вели́кдень | 26,52,68 / 53 | великдень A1#5550 | clear | recorded |
| велике | L19 S | 3 · великий adj:n:v_naz:compb, великий adj:n:v_zna:compb, великий adj:n:v_kly:compb | великий 32645 no form, 32646 вели́ке | ok вели́ке | 103 / 23,49 | великий A1#5549 | clear | recorded |
| великий | L18 S | 3 · великий adj:m:v_naz:compb, великий adj:m:v_zna:rinanim:compb, великий adj:m:v_kly:compb | великий 32645 Вели́кий, 32646 вели́кий | ok вели́кий | 103 / 1,49,51,53 | великий A1#5549 | clear | recorded |
| великому | L45 | 4 · великий adj:m:v_dav:compb, великий adj:m:v_mis:compb, великий adj:n:v_dav:compb, великий adj:n:v_mis:compb | великий 32645 Вели́кому, 32646 вели́кому | ok вели́кому | 103 / 9,55 | великий A1#5549 | clear | recorded |
| великі | S | 3 · великий adj:p:v_naz:compb, великий adj:p:v_zna:rinanim:compb, великий adj:p:v_kly:compb | великий 32645 no form, 32646 вели́кі | ok вели́кі | 103 / 44,53,61,152 | великий A1#5549 | clear | recorded |
| великій | S | 2 · великий adj:f:v_dav:compb, великий adj:f:v_mis:compb | великий 32645 no form, 32646 вели́кій | ok вели́кій | 103 / 29 | великий A1#5549 | clear | recorded |
| велосипед | L39 | 2 · велосипед noun:inanim:m:v_naz, велосипед noun:inanim:m:v_zna | велосипед 32860 велосипе́д | ok велосипе́д | 68 / 121 | велосипед A1#5544 | clear | recorded |
| верба | L55 | 1 · верба noun:inanim:f:v_naz | верба 8408 Ве́рба, 33012 Верба́, 33013 верба́ | ok верба́ | 68 / — | верба — | clear | recorded |
| вересень | L28 | 2 · вересень noun:inanim:m:v_naz, вересень noun:inanim:m:v_zna | вересень 33157 ве́ресень | ok ве́ресень | 26,68 / — | вересень A1#5538 | clear | recorded |
| вересні | L28 S | 4 · вересень noun:inanim:m:v_mis, вересень noun:inanim:p:v_naz, вересень noun:inanim:p:v_zna, вересень noun:inanim:p:v_kly | вересень 33157 ве́ресні | ok ве́ресні | 68 / — | вересень A1#5538 | clear | recorded |
| веселий | L32 | 3 · веселий adj:m:v_naz:compb, веселий adj:m:v_zna:rinanim:compb, веселий adj:m:v_kly:compb | веселий 33562 весе́лий | ok весе́лий | 103 / 101,156 | веселий A1#5526 | clear | recorded |
| весна | L28 | 1 · весна noun:inanim:f:v_naz | весна 33625 весна́ | ok весна́ | 68 / 25,157,158 | весна A1#5518 | clear | recorded |
| весілля | L60 S | 7 · весілля noun:inanim:n:v_naz, весілля noun:inanim:n:v_rod, весілля noun:inanim:n:v_zna, весілля noun:inanim:n:v_kly, весілля noun:inanim:p:v_naz, весілля noun:inanim:p:v_zna, весілля noun:inanim:p:v_kly | весілля 33606 весі́лля, 33607 весі́лля | ok весі́лля | 4,68 / 66,158 | весілля A2#5521 | clear | recorded |
| вечеря | L29 | 1 · вечеря noun:inanim:f:v_naz | вечеря 33720 вече́ря | ok вече́ря | 4,68 / 10 | вечеря A1#5510 | clear | recorded |
| вечора | S | 2 · вечір noun:inanim:m:v_rod, вечір noun:inanim:m:v_zna:var | вечір 33722 ве́чора | ok ве́чора | 68 / 10,41 | вечір A1#5508 | clear | recorded |
| вечір | L08 S | 2 · вечір noun:inanim:m:v_naz, вечір noun:inanim:m:v_zna | вечір 33722 ве́чір | ok ве́чір | 68 / 82,158,159,161 | вечір A1#5508 | clear | recorded |
| вечірка | L58 | 1 · вечірка noun:inanim:f:v_naz | вечірка 33723 вечі́рка | ok вечі́рка | 68 / — | вечірка A2#5507 | clear | recorded |
| вечірку | L58 S | 1 · вечірка noun:inanim:f:v_zna | вечірка 33723 вечі́рку | ok вечі́рку | 68 / — | вечірка A2#5507 | clear | recorded |
| вживання | S | 7 · вживання noun:inanim:n:v_naz, вживання noun:inanim:n:v_rod, вживання noun:inanim:n:v_zna, вживання noun:inanim:n:v_kly, вживання noun:inanim:p:v_naz, вживання noun:inanim:p:v_zna, вживання noun:inanim:p:v_kly | вживання 33775 вжива́ння | ok вжива́ння | 4,68 / 26,37,155,158 | вживання — | clear | recorded |
| вживати | S | 1 · вживати verb:imperf:inf | вживати 33776 вжива́ти | ok вжива́ти | 118 / 23,31,159,164 | вживати — | clear | recorded |
| вжитку | S | 4 · вжиток noun:inanim:m:v_rod, вжиток noun:inanim:m:v_dav, вжиток noun:inanim:m:v_mis, вжиток noun:inanim:m:v_kly | вжиток 33794 вжи́тку | ok вжи́тку | 68 / 129 | вжиток — | clear | recorded |
| взаємно | L07 | 1 · взаємно adv | взаємно 33802 взає́мно | ok взає́мно | 4,41 / — | взаємно B1#5497 | clear | recorded |
| взимку | L54 | 1 · взимку adv | взимку 33977 взи́мку | ok взи́мку | 41 / 41 | взимку — | clear | recorded |
| взяти | L47 | 1 · взяти verb:perf:inf | взяти 34018 взя́ти | ok взя́ти | 4,118 / 117 | взяти A2#5490 | clear | recorded |
| ви | L07 S | 2 · ви noun:anim:p:v_naz:pron:pers:2, ви noun:anim:p:v_kly:pron:pers:2 | ви 34024 parse_error • §108 | invalid_input | 108 / 25,41,43,46 | ви A1#5488 | clear | recorded |
| вибачення | S | 7 · вибачення noun:inanim:n:v_naz, вибачення noun:inanim:n:v_rod, вибачення noun:inanim:n:v_zna, вибачення noun:inanim:n:v_kly, вибачення noun:inanim:p:v_naz, вибачення noun:inanim:p:v_zna, вибачення noun:inanim:p:v_kly | вибачення 34061 ви́бачення | ok ви́бачення | 4,68 / — | вибачення — | clear | recorded |
| вибачити | L09 | 1 · вибачити verb:perf:inf | вибачити 34062 ви́бачити | ok ви́бачити | 118 / — | вибачити A2#5482 | clear | recorded |
| вибачте | L09 S | 1 · вибачити verb:perf:impr:p:2 | вибачити 34062 ви́бачте | ok ви́бачте | 116 / — | вибачити A2#5482 | clear | recorded |
| вибирати | S | 1 · вибирати verb:imperf:inf | вибирати 34085 вибира́ти | ok вибира́ти | 118 / 11 | вибирати A2#5479 | clear | recorded |
| вибору | S | 3 · вибір noun:inanim:m:v_rod, вибір noun:inanim:m:v_dav, вибір noun:inanim:m:v_mis | вибір 34127 ви́бору | ok ви́бору | 68 / 157,162 | вибір B1#5478 | clear | recorded |
| вивчають | S | 1 · вивчати verb:imperf:pres:p:3 | вивчати 34567 вивча́ють | ok вивча́ють | 4,26,115 / — | вивчати A2#5474 | clear | recorded |
| вивіска | L50 | 1 · вивіска noun:inanim:f:v_naz | вивіска 34492 ви́віска | ok ви́віска | 68 / — | вивіска B2#5475 | clear | recorded |
| вивіски | S | 4 · вивіска noun:inanim:f:v_rod, вивіска noun:inanim:p:v_naz, вивіска noun:inanim:p:v_zna, вивіска noun:inanim:p:v_kly | вивіска 34492 ви́віски | ok ви́віски | 68 / — | вивіска B2#5475 | clear | recorded |
| виделка | L24 | 1 · виделка noun:inanim:f:v_naz | виделка 34989 виде́лка | ok виде́лка | 68 / — | виделка A1#5455 | clear | recorded |
| виделку | L24 | 1 · виделка noun:inanim:f:v_zna | виделка 34989 виде́лку | ok виде́лку | 68 / — | виделка A1#5455 | clear | recorded |
| види | S | 3 · вид noun:inanim:p:v_naz, вид noun:inanim:p:v_zna, вид noun:inanim:p:v_kly | вид 34938 ви́ди, 34939 ви́ди | ok ви́ди | 68 / — | вид A2#5463 | clear | recorded |
| виду | S | 3 · вид noun:inanim:m:v_rod, вид noun:inanim:m:v_dav, вид noun:inanim:m:v_mis | вид 34938 ви́ду, 34939 ви́ду/виду́ | ambiguous ви́ду виду́ → вид Case=Loc,Gender=Masc,Number=Sing,upos=NOUN ok виду́ | 68 / 11,14,15,16 | вид A2#5463 | clear | choice <!-- VERIFY --> |
| виділяє | S | 1 · виділяти verb:imperf:pres:s:3 | виділяти 35067 виділя́є | ok виділя́є | 4,115 / — | виділяти B2#5452 | clear | recorded |
| визначати | S | 1 · визначати verb:imperf:inf | визначати 35415 визнача́ти | ok визнача́ти | 118 / — | визначати B1#5443 | clear | recorded |
| визначає | S | 1 · визначати verb:imperf:pres:s:3 | визначати 35415 визнача́є | ok визнача́є | 4,115 / 35,36 | визначати B1#5443 | clear | recorded |
| визначеної | S | 1 · визначений adj:f:v_rod:adjp:pasv:perf:compb | визначений 35417 ви́значеної | ok ви́значеної | 3,103 / — | визначений — | clear | recorded |
| вийти | L40 S | 1 · вийти verb:perf:inf | вийти 35494 ви́йти | ok ви́йти | 118 / 158,160 | вийти A2#5434 | clear | recorded |
| викликати | L51 | 2 · викликати verb:imperf:inf, викликати verb:perf:inf | викликати 35622 ви́кликати, 35623 виклика́ти | ambiguous ви́кликати виклика́ти → ви́кликати викликати Aspect=Perf,upos=VERB ok ви́кликати | 118 / — | викликати A2#5427,B1#5428 | clear | recorded |
| використати | S | 1 · використати verb:perf:inf | використати 35755 ви́користати | ok ви́користати | 118 / — | використати B1#5419 | clear | recorded |
| використовувати | S | 1 · використовувати verb:imperf:inf | використовувати 35760 використо́вувати | ok використо́вувати | 118 / 83,164,168 | використовувати A2#5418 | clear | recorded |
| використовуючи | S | 1 · використовуючи advp:imperf | використовуючи not_found | ok використо́вуючи | 4,41,120 / — | використовуючи C1#5416 | clear | U <!-- VERIFY --> |
| вимова | S | 1 · вимова noun:inanim:f:v_naz | вимова 36368 вимо́ва | ok вимо́ва | 68 / — | вимова B2#5403 | clear | recorded |
| виноград | L47 | 2 · виноград noun:inanim:m:v_naz, виноград noun:inanim:m:v_zna | виноград 8787 Виногра́д, 36606 виногра́д | ok виногра́д | 5,68 / 158 | виноград A1#5396 | clear | recorded |
| виражаючи | S | 1 · виражаючи advp:imperf | виражаючи not_found | ok виража́ючи | 4,41,120 / — | виражаючи — | clear | U <!-- VERIFY --> |
| вираження | S | 7 · вираження noun:inanim:n:v_naz, вираження noun:inanim:n:v_rod, вираження noun:inanim:n:v_zna, вираження noun:inanim:n:v_kly, вираження noun:inanim:p:v_naz, вираження noun:inanim:p:v_zna, вираження noun:inanim:p:v_kly | вираження 37246 ви́раження | ok ви́раження | 4,68 / 31,33,156,157 | вираження B1#5381 | clear | recorded |
| виражені | S | 3 · виражений adj:p:v_naz:adjp:pasv:perf:compb, виражений adj:p:v_zna:rinanim:adjp:pasv:perf:compb, виражений adj:p:v_kly:adjp:pasv:perf:compb | виражений 37244 ви́ражені | ok ви́ражені | 103 / 161 | виражений — | clear | recorded |
| виразити | S | 1 · виразити verb:perf:inf | виразити 37251 ви́разити | ok ви́разити | 118 / — | виразити B2#5379 | clear | recorded |
| вислови | S | 4 · вислів noun:inanim:p:v_naz, вислів noun:inanim:p:v_zna, вислів noun:inanim:p:v_kly, висловити verb:perf:impr:s:2 | вислів 37761 ви́слови • висловити 37769 ви́слови | ok ви́слови | 68,116 / 164 | вислів A2#5366 • висловити B1#5365 | clear | recorded |
| висловити | S | 1 · висловити verb:perf:inf | висловити 37769 ви́словити | ok ви́словити | 118 / — | висловити B1#5365 | clear | recorded |
| висловлення | S | 7 · висловлення noun:inanim:n:v_naz, висловлення noun:inanim:n:v_rod, висловлення noun:inanim:n:v_zna, висловлення noun:inanim:n:v_kly, висловлення noun:inanim:p:v_naz, висловлення noun:inanim:p:v_zna, висловлення noun:inanim:p:v_kly | висловлення 37772 ви́словлення | ok ви́словлення | 4,68 / 155,157,158,161 | висловлення B2#5364 | clear | recorded |
| висловлювання | S | 7 · висловлювання noun:inanim:n:v_naz, висловлювання noun:inanim:n:v_rod, висловлювання noun:inanim:n:v_zna, висловлювання noun:inanim:n:v_kly, висловлювання noun:inanim:p:v_naz, висловлювання noun:inanim:p:v_zna, висловлювання noun:inanim:p:v_kly | висловлювання 37774 висло́влювання | ok висло́влювання | 4,68 / 164 | висловлювання B2#5363 | clear | recorded |
| висловлюваннях | S | 1 · висловлювання noun:inanim:p:v_mis | висловлювання 37774 висло́влюваннях | ok висло́влюваннях | 4,68 / — | висловлювання B2#5363 | clear | recorded |
| висловлюватися | S | 1 · висловлюватися verb:rev:imperf:inf | висловлюватися 37776 висло́влюватися | ok висло́влюватися | 4,118 / — | висловлюватися — | clear | recorded |
| висловлюється | S | 1 · висловлюватися verb:rev:imperf:pres:s:3 | висловлюватися 37776 висло́влюється | ok висло́влюється | 4,26,115 / 162 | висловлюватися — | clear | recorded |
| висока | L52 S | 2 · високий adj:f:v_naz:compb, високий adj:f:v_kly:compb | високий 37881 no form, 37882 висо́ка | ok висо́ка | 103 / 24,158 | високий A1#5360 | clear | recorded |
| високий | L18 S | 3 · високий adj:m:v_naz:compb, високий adj:m:v_zna:rinanim:compb, високий adj:m:v_kly:compb | високий 37881 Висо́кий, 37882 висо́кий | ok висо́кий | 103 / 20,35,40,163 | високий A1#5360 | clear | recorded |
| вистава | L46 | 1 · вистава noun:inanim:f:v_naz | вистава 38150 виста́ва, 38151 виста́ва | ok виста́ва | 68 / 35 | вистава A1#5356 | clear | recorded |
| вихідний | L27 S | 6 · вихідний adj:m:v_naz, вихідний adj:m:v_zna:rinanim, вихідний adj:m:v_kly, вихідний noun:inanim:m:v_naz, вихідний noun:inanim:m:v_zna, вихідний noun:inanim:m:v_kly | вихідний 38868 вихідни́й, 38869 вихідни́й | ok вихідни́й | 68,103 / — | вихідний A1#5342,A1#5343 | clear | recorded |
| виїзд | L41 | 2 · виїзд noun:inanim:m:v_naz, виїзд noun:inanim:m:v_zna | виїзд 35474 ви́їзд | ok ви́їзд | 3,68 / — | виїзд B1#5436 | clear | recorded |
| вказівки | S | 4 · вказівка noun:inanim:f:v_rod, вказівка noun:inanim:p:v_naz, вказівка noun:inanim:p:v_zna, вказівка noun:inanim:p:v_kly | вказівка 44547 вказівки́/вказі́вки | ambiguous вказівки́ вказі́вки → вказівка Case=Gen,Gender=Fem,Number=Sing,upos=NOUN ok вказі́вки | 68 / 155,167 | вказівка B2#5191 | clear | choice <!-- VERIFY --> |
| вказівних | S | 3 · вказівний adj:p:v_rod, вказівний adj:p:v_zna:ranim, вказівний adj:p:v_mis | вказівний 44548 вказівни́х | ok вказівни́х | 103 / 111 | вказівний B1#5190 | clear | recorded |
| власне | S | 4 · власне part:insert, власний adj:n:v_naz, власний adj:n:v_zna, власний adj:n:v_kly | власне 44925 вла́сне, 44926 вла́сне • власний 44932 вла́сне | ok вла́сне | 44,103 / 87,156,158 | власне — • власний A2#5183 | clear | recorded |
| власних | S | 3 · власний adj:p:v_rod, власний adj:p:v_zna:ranim, власний adj:p:v_mis | власний 44932 вла́сних | ok вла́сних | 103 / 2,5,6,9 | власний A2#5183 | clear | recorded |
| влітку | L54 | 1 · влітку adv | влітку 45016 влі́тку | ok влі́тку | 41 / 41 | влітку — | clear | recorded |
| вміє | S | 1 · вміти verb:imperf:pres:s:3 | вміти 45177 вмі́є | ok вмі́є | 4,115 / — | вміти — | clear | recorded |
| вода | L03 | 1 · вода noun:inanim:f:v_naz | вода 45656 вода́ | ok вода́ | 68 / 25,58,158,161 | вода A1#5158 | clear | recorded |
| води | L48 | 5 · вода noun:inanim:f:v_rod, вода noun:inanim:p:v_naz, вода noun:inanim:p:v_zna, вода noun:inanim:p:v_kly, водити verb:imperf:impr:s:2 | вода 45656 во́ди/води́ • водити 45666 води́ | ambiguous во́ди води́ → води́ вода Case=Gen,Gender=Fem,Number=Sing,upos=NOUN ok води́ | 68,116 / 45,152,158 | вода A1#5158 • водити A2#5157 | clear | recorded |
| воду | L23 S | 1 · вода noun:inanim:f:v_zna | вода 45656 воду́ | ok воду́ | 68 / 23,48 | вода A1#5158 | clear | recorded |
| водій | L39 | 1 · водій noun:anim:m:v_naz | водій 45673 воді́й | ok воді́й | 68 / — | водій A1#5156 | clear | recorded |
| вокзал | L40 S | 2 · вокзал noun:inanim:m:v_naz, вокзал noun:inanim:m:v_zna | вокзал 9203 Вокза́л, 46143 вокза́л | ok вокза́л | 68 / 50 | вокзал A1#5149 | clear | recorded |
| волосся | L18 S | 4 · волосся noun:inanim:n:v_naz, волосся noun:inanim:n:v_rod, волосся noun:inanim:n:v_zna, волосся noun:inanim:n:v_kly | волосся 46383 воло́сся | ok воло́сся | 4,68 / 27 | волосся A1#5141 | clear | recorded |
| вона | L11 S | 1 · вона noun:unanim:f:v_naz:pron:pers:3 | вона 46527 parse_error • §108 | ok вона́ | 108 / 23,24,25,40 | вона A1#5139 | clear | recorded |
| вони | L12 S | 1 · вони noun:unanim:p:v_naz:pron:pers:3 | вони 46529 parse_error • §108 | ok вони́ | 108 / 23,24,25,26 | вони A1#5138 | clear | recorded |
| восьмий | L26 | 3 · восьмий adj:m:v_naz:numr, восьмий adj:m:v_zna:rinanim:numr, восьмий adj:m:v_kly:numr | восьмий 46791 во́сьмий | ok во́сьмий | 26,106 / 26,38,106 | восьмий A1#5129 | clear | recorded |
| вподобання | S | 7 · вподобання noun:inanim:n:v_naz, вподобання noun:inanim:n:v_rod, вподобання noun:inanim:n:v_zna, вподобання noun:inanim:n:v_kly, вподобання noun:inanim:p:v_naz, вподобання noun:inanim:p:v_zna, вподобання noun:inanim:p:v_kly | вподобання 47147 вподо́бання | ok вподо́бання | 4,68 / — | вподобання — | clear | recorded |
| вранці | L29 | 1 · вранці adv | вранці 47384 вра́нці | ok вра́нці | 41 / 41,158 | вранці — | clear | recorded |
| вулицю | S | 1 · вулиця noun:inanim:f:v_zna | вулиця 48728 ву́лицю | ok ву́лицю | 4,68 / — | вулиця A1#5072 | clear | recorded |
| вулиця | L35 S | 1 · вулиця noun:inanim:f:v_naz | вулиця 48728 ву́лиця | ok ву́лиця | 4,68 / 50,62,159 | вулиця A1#5072 | clear | recorded |
| вулиці | L35 | 6 · вулиця noun:inanim:f:v_rod, вулиця noun:inanim:f:v_dav, вулиця noun:inanim:f:v_mis, вулиця noun:inanim:p:v_naz, вулиця noun:inanim:p:v_zna, вулиця noun:inanim:p:v_kly | вулиця 48728 ву́лиці | ok ву́лиці | 68 / 78 | вулиця A1#5072 | clear | recorded |
| вхід | S | 2 · вхід noun:inanim:m:v_naz, вхід noun:inanim:m:v_zna | вхід 48863 вхід | invalid_input | 68 / — | вхід A2#5066 | clear | recorded |
| вчителеві | L43 | 5 · вчителів adj:p:v_naz, вчителів adj:p:v_zna:rinanim, вчителів adj:p:v_kly, вчитель noun:anim:m:v_dav, вчитель noun:anim:m:v_mis | вчителів 48944 вчи́телеві • вчитель 48945 вчи́телеві | ok вчи́телеві | 68,103 / 86 | вчителів — • вчитель — | clear | recorded |
| вчора | L32 S | 1 · вчора adv | вчора 48959 вчо́ра | ok вчо́ра | 41 / — | вчора — | clear | recorded |
| вівторок | L27 | 2 · вівторок noun:inanim:m:v_naz, вівторок noun:inanim:m:v_zna | вівторок 39618 вівто́рок | ok вівто́рок | 68 / — | вівторок A1#5323 | clear | recorded |
| відмінка | S | 1 · відмінок noun:inanim:m:v_rod | відмінок 41248 відмі́нка | ok відмі́нка | 68 / 9,27,30,35 | відмінок A1#5287 | clear | recorded |
| відмінкових | S | 3 · відмінковий adj:p:v_rod, відмінковий adj:p:v_zna:ranim, відмінковий adj:p:v_mis | відмінковий 41242 відмінко́вих | ok відмінко́вих | 103 / 10,30,66,67 | відмінковий B1#5289 | clear | recorded |
| відмінку | S | 3 · відмінок noun:inanim:m:v_dav, відмінок noun:inanim:m:v_mis, відмінок noun:inanim:m:v_kly | відмінок 41248 відмі́нку | ok відмі́нку | 68 / 9,12,14,26 | відмінок A1#5287 | clear | recorded |
| відмінків | S | 1 · відмінок noun:inanim:p:v_rod | відмінок 41248 відмі́нків | ok відмі́нків | 68 / 10,44,66,67 | відмінок A1#5287 | clear | recorded |
| відмінок | S | 2 · відмінок noun:inanim:m:v_naz, відмінок noun:inanim:m:v_zna | відмінок 41248 відмі́нок | ok відмі́нок | 68 / 69,70,71,72 | відмінок A1#5287 | clear | recorded |
| відмінювання | S | 7 · відмінювання noun:inanim:n:v_naz, відмінювання noun:inanim:n:v_rod, відмінювання noun:inanim:n:v_zna, відмінювання noun:inanim:n:v_kly, відмінювання noun:inanim:p:v_naz, відмінювання noun:inanim:p:v_zna, відмінювання noun:inanim:p:v_kly | відмінювання 41253 відмі́нювання | ok відмі́нювання | 4,68 / 66,68,97,100 | відмінювання B2#5286 | clear | recorded |
| відомих | S | 3 · відомий adj:p:v_rod:compb, відомий adj:p:v_zna:ranim:compb, відомий adj:p:v_mis:compb | відомий 41492 відо́мих | ok відо́мих | 103 / 146,162 | відомий A1#5278 | clear | recorded |
| відомі | S | 4 · відом noun:inanim:m:v_mis:rare, відомий adj:p:v_naz:compb, відомий adj:p:v_zna:rinanim:compb, відомий adj:p:v_kly:compb | відом 41490 no form • відомий 41492 відо́мі | ok відо́мі | 68,103 / 158 | відом — • відомий A1#5278 | clear | recorded |
| відповів | S | 1 · відповісти verb:perf:past:m | відповісти 41728 відпові́в | ok відпові́в | 115 / — | відповісти A2#5270 | clear | recorded |
| відповідати | L57 S | 1 · відповідати verb:imperf:inf | відповідати 41717 відповіда́ти | ok відповіда́ти | 118 / — | відповідати A1#5276 | clear | recorded |
| відповідає | S | 1 · відповідати verb:imperf:pres:s:3 | відповідати 41717 відповіда́є | ok відповіда́є | 4,115 / 134,144,149 | відповідати A1#5276 | clear | recorded |
| відповідаємо | L39 | 1 · відповідати verb:imperf:pres:p:1 | відповідати 41717 відповіда́ємо | ok відповіда́ємо | 4,115 / — | відповідати A1#5276 | clear | recorded |
| відповідно | S | 2 · відповідно adv:compb:insert, відповідно prep | відповідно 41725 відпові́дно, 41726 відпові́дно | ok відпові́дно | 41,42 / 2,9,10,32 | відповідно B1#5273 | clear | recorded |
| відповідь | L22 | 2 · відповідь noun:inanim:f:v_naz, відповідь noun:inanim:f:v_zna | відповідь 41727 ві́дповідь | ok ві́дповідь | 26,68 / 60,115,158 | відповідь A1#5271 | clear | recorded |
| відповіді | S | 6 · відповідь noun:inanim:f:v_rod, відповідь noun:inanim:f:v_dav, відповідь noun:inanim:f:v_mis, відповідь noun:inanim:p:v_naz, відповідь noun:inanim:p:v_zna, відповідь noun:inanim:p:v_kly | відповідь 41727 ві́дповіді | ok ві́дповіді | 68 / 96 | відповідь A1#5271 | clear | recorded |
| відповісти | L57 | 1 · відповісти verb:perf:inf | відповісти 41728 відпові́сти́ | ok відпові́сти́ | 118 / 115 | відповісти A2#5270 | clear | recorded |
| відпочивати | L56 S | 1 · відпочивати verb:imperf:inf | відпочивати 41781 відпочива́ти | ok відпочива́ти | 118 / — | відпочивати A1#5269 | clear | recorded |
| відпочинок | L56 S | 2 · відпочинок noun:inanim:m:v_naz, відпочинок noun:inanim:m:v_zna | відпочинок 41788 відпочи́нок | ok відпочи́нок | 68 / — | відпочинок A2#5268 | clear | recorded |
| відправник | L35 | 1 · відправник noun:anim:m:v_naz | відправник 41803 відпра́вник | ok відпра́вник | 68 / — | відправник — | clear | recorded |
| відпустка | L58 | 1 · відпустка noun:inanim:f:v_naz | відпустка 41877 відпу́стка | ok відпу́стка | 68 / — | відпустка A1#5257 | clear | recorded |
| відрекомендувати | S | 1 · відрекомендувати verb:perf:inf | відрекомендувати 41943 відрекомендува́ти | ok відрекомендува́ти | 118 / — | відрекомендувати B2#5254 | clear | recorded |
| відтворенні | S | 1 · відтворення noun:inanim:n:v_mis | відтворення 42503 відтво́ренні | ok відтво́ренні | 68 / 156 | відтворення C1#5244 | clear | recorded |
| відтворювати | S | 1 · відтворювати verb:imperf:inf | відтворювати 42514 відтво́рювати | ok відтво́рювати | 4,118 / — | відтворювати — | clear | recorded |
| відчинено | L27 S | 1 · відчинити verb:perf:impers | відчинити 42927 відчи́нено | ok відчи́нено | 115 / — | відчинити A2#5239 | clear | recorded |
| візит | L53 | 2 · візит noun:inanim:m:v_naz, візит noun:inanim:m:v_zna | візит 43230 візи́т | ok візи́т | 68 / — | візит B1#5231 | clear | recorded |
| візуальними | S | 1 · візуальний adj:p:v_oru:compb | візуальний 43277 візуа́льними | ok візуа́льними | 26,103 / — | візуальний — | clear | recorded |
| візуальні | S | 3 · візуальний adj:p:v_naz:compb, візуальний adj:p:v_zna:rinanim:compb, візуальний adj:p:v_kly:compb | візуальний 43277 візуа́льні | ok візуа́льні | 26,103 / — | візуальний — | clear | recorded |
| візьми | L44 | 2 · взяти verb:perf:impr:s:2, узяти verb:perf:impr:s:2 | взяти 34018 візьми́ • узяти 241624 візьми́ | ok візьми́ | 26,116 / — | взяти A2#5490 • узяти — | clear | recorded |
| візьміть | L47 S | 2 · взяти verb:perf:impr:p:2, узяти verb:perf:impr:p:2 | взяти 34018 візьмі́ть • узяти 241624 візьмі́ть | ok візьмі́ть | 26,116 / — | взяти A2#5490 • узяти — | clear | recorded |
| вік | L17 S | 3 · вік noun:inanim:m:v_naz, вік noun:inanim:m:v_zna, віко noun:inanim:p:v_rod | вік 43373 вік, 43374 вік • віко 43407 вік | invalid_input | 68 / 21 | вік A1#5227 • віко — | clear | recorded |
| вікна | L20 S | 4 · вікно noun:inanim:n:v_rod, вікно noun:inanim:p:v_naz, вікно noun:inanim:p:v_zna, вікно noun:inanim:p:v_kly | вікно 9796 Вікна́, 43403 ві́кна/вікна́ | ambiguous ві́кна вікна́ → ві́кна вікно Case=Nom,Gender=Neut,Number=Plur,upos=NOUN ok ві́кна | 68 / 158 | вікно A1#5226 | clear | recorded |
| вікно | L19 S | 3 · вікно noun:inanim:n:v_naz, вікно noun:inanim:n:v_zna, вікно noun:inanim:n:v_kly | вікно 9796 Вікно́, 43403 вікно́ | ok вікно́ | 68 / 9,41 | вікно A1#5226 | clear | recorded |
| Віктор | S | 1 · Віктор noun:anim:m:v_naz:prop:fname | Віктор 9801 Ві́ктор | ok Ві́ктор | 49,68 / 143 | Віктор — | clear | recorded |
| Вікторові | S | 7 · Віктор noun:anim:m:v_dav:prop:fname, Віктор noun:anim:m:v_mis:prop:fname, Вікторів adj:p:v_naz, Вікторів adj:p:v_zna:rinanim, Вікторів adj:p:v_kly, Вікторів noun:inanim:m:v_mis:prop:geo, Вікторов noun:anim:m:v_mis:prop:lname | Віктор 9801 Ві́кторові • Вікторів 9813 Ві́кторові • Вікторов 9807 Ві́кторові | ok Ві́кторові | 49,50,68,103,152 / — | Віктор — • Вікторів — • Вікторов — | hit | recorded |
| вільний | L30 | 3 · вільний adj:m:v_naz:compb, вільний adj:m:v_zna:rinanim:compb, вільний adj:m:v_kly:compb | вільний 43534 Ві́льний, 43535 ві́льний | ok ві́льний | 26,103 / 9 | вільний A2#5225 | clear | recorded |
| він | L11 S | 1 · він noun:unanim:m:v_naz:pron:pers:3 | він 43617 parse_error • §108 | invalid_input | 108 / 23,24,25,32 | він A1#5223 | clear | recorded |
| Віра | S | 1 · Віра noun:anim:f:v_naz:prop:fname | Віра 10020 Ві́ра, 43777 ві́ра, 43778 ві́ра, 43779 ві́ра | ok Ві́ра | 49,68 / 144 | Віра B1#5220 | clear | recorded |
| вісім | L16 | 2 · вісім numr:p:v_naz, вісім numr:p:v_zna | вісім 43986 ві́сім | ok ві́сім | 105 / 38,105,161 | вісім A1#5216 | clear | recorded |
| вісімдесят | L49 | 2 · вісімдесят numr:p:v_naz, вісімдесят numr:p:v_zna | вісімдесят 43987 вісімдеся́т | ok вісімдеся́т | 4,105 / 38,105,106 | вісімдесят A1#5215 | clear | recorded |
| вісімнадцять | L17 | 2 · вісімнадцять numr:p:v_naz, вісімнадцять numr:p:v_zna | вісімнадцять 44004 вісімна́дцять | ok вісімна́дцять | 4,26,105 / 105 | вісімнадцять A1#5212 | clear | recorded |
| вітальня | L19 | 1 · вітальня noun:inanim:f:v_naz | вітальня 44120 віта́льня | ok віта́льня | 4,26,68 / — | вітальня A1#5209 | clear | recorded |
| вітання | L61 S | 7 · вітання noun:inanim:n:v_naz, вітання noun:inanim:n:v_rod, вітання noun:inanim:n:v_zna, вітання noun:inanim:n:v_kly, вітання noun:inanim:p:v_naz, вітання noun:inanim:p:v_zna, вітання noun:inanim:p:v_kly | вітання 44147 віта́ння | ok віта́ння | 4,68 / — | вітання A2#5207 | clear | recorded |
| вітати | L60 | 1 · вітати verb:imperf:inf | вітати 44152 віта́ти | ok віта́ти | 118 / — | вітати A1#5206 | clear | recorded |
| вітаю | L61 S | 1 · вітати verb:imperf:pres:s:1 | вітати 44152 віта́ю | ok віта́ю | 4,115 / — | вітати A1#5206 | clear | recorded |
| вітер | L54 | 2 · вітер noun:inanim:m:v_naz, вітер noun:inanim:m:v_zna | вітер 10114 ві́тер | ok ві́тер | 68 / 9,66,158,159 | вітер A1#5204 | clear | recorded |
| г | L04 | 12 · г noun:inanim:m:v_naz:nv:abbr, г noun:inanim:m:v_rod:nv:abbr, г noun:inanim:m:v_dav:nv:abbr, г noun:inanim:m:v_zna:nv:abbr, г noun:inanim:m:v_oru:nv:abbr, г noun:inanim:m:v_mis:nv:abbr, г noun:inanim:p:v_naz:nv:abbr, г noun:inanim:p:v_rod:nv:abbr, г noun:inanim:p:v_dav:nv:abbr, г noun:inanim:p:v_zna:nv:abbr, г noun:inanim:p:v_oru:nv:abbr, г noun:inanim:p:v_mis:nv:abbr | г not_found | invalid_input | 5,45,68 / 5,9,12,14 | г — | clear | symbol or fragment |
| Галю | S | 5 · Галь noun:anim:m:v_dav:prop:lname, Галь noun:anim:m:v_mis:prop:lname, Галь noun:anim:m:v_kly:prop:lname, Галя noun:anim:f:v_zna:prop:fname, Галя noun:anim:f:v_kly:prop:fname | Галь 10562 not_found • Галя 10582 га́лю | pending | 4,49,68 / 74 | Галь — • Галя — | hit | accent <!-- VERIFY --> |
| Галя | S | 3 · Галь noun:anim:m:v_rod:prop:lname, Галь noun:anim:m:v_zna:prop:lname, Галя noun:anim:f:v_naz:prop:fname | Галь 10562 not_found • Галя 10582 га́ля | ok Га́ля | 4,49,68 / — | Галь — • Галя — | hit | recorded |
| Галі | S | 10 · Гала noun:anim:f:v_dav:prop:fname, Гала noun:anim:f:v_mis:prop:fname, Гала noun:inanim:f:v_dav:prop:geo, Гала noun:inanim:f:v_mis:prop:geo, Галь noun:anim:m:v_mis:prop:lname, Галя noun:anim:f:v_rod:prop:fname, Галя noun:anim:f:v_dav:prop:fname, Галя noun:anim:f:v_mis:prop:fname, Галя noun:anim:p:v_naz:prop:fname, Галя noun:anim:p:v_kly:prop:fname | Гала 10466 Га́лі, 49730 га́лі, 49731 no form, 49732 no form, 49733 no form • Галь 10562 not_found • Галя 10582 га́лі | ok Га́лі | 49,50,68,152 / — | Гала — • Галь — • Галя — | clear | recorded |
| гарний | L18 | 3 · гарний adj:m:v_naz:compb, гарний adj:m:v_zna:rinanim:compb, гарний adj:m:v_kly:compb | гарний 50430 га́рний | ok га́рний | 5,103 / 104 | гарний A1#5031 | clear | recorded |
| гарячий | L23 | 3 · гарячий adj:m:v_naz:compb, гарячий adj:m:v_zna:rinanim:compb, гарячий adj:m:v_kly:compb | гарячий 50509 гаря́чий | ok гаря́чий | 4,5,103 / — | гарячий A1#5026 | clear | recorded |
| глухі | S | 6 · глухий adj:p:v_naz:compb, глухий adj:p:v_zna:rinanim:compb, глухий adj:p:v_kly:compb, глухий noun:anim:p:v_naz, глухий noun:anim:p:v_zna:rare, глухий noun:anim:p:v_kly | глухий 11572 глухі́ | ok глухі́ | 5,68,103 / — | глухий B1#4984 | clear | recorded |
| говорите | L14 | 1 · говорити verb:imperf:pres:p:2 | говорити 53440 гово́рите | ok гово́рите | 5,115 / — | говорити A1#4977 | clear | recorded |
| говорити | L14 S | 1 · говорити verb:imperf:inf | говорити 53440 говори́ти | ok говори́ти | 5,118 / 158,161 | говорити A1#4977 | clear | recorded |
| говорю | L14 | 1 · говорити verb:imperf:pres:s:1 | говорити 53440 говорю́ | ok говорю́ | 4,5,115 / — | говорити A1#4977 | clear | recorded |
| говоріння | S | 7 · говоріння noun:inanim:n:v_naz, говоріння noun:inanim:n:v_rod, говоріння noun:inanim:n:v_zna, говоріння noun:inanim:n:v_kly, говоріння noun:inanim:p:v_naz, говоріння noun:inanim:p:v_zna, говоріння noun:inanim:p:v_kly | говоріння 53443 говорі́ння | ok говорі́ння | 4,5,68 / — | говоріння — | clear | recorded |
| година | L26 S | 1 · година noun:inanim:f:v_naz | година 53483 годи́на, 53484 годи́на | ok годи́на | 5,68 / 62,155 | година A1#4975 | clear | recorded |
| години | S | 4 · година noun:inanim:f:v_rod, година noun:inanim:p:v_naz, година noun:inanim:p:v_zna, година noun:inanim:p:v_kly | година 53483 годи́ни, 53484 годи́ни | ok годи́ни | 5,68 / 25,36,41,106 | година A1#4975 | clear | recorded |
| годинник | L43 | 2 · годинник noun:inanim:m:v_naz, годинник noun:inanim:m:v_zna | годинник 53490 годи́нник | ok годи́нник | 5,68 / 29 | годинник A1#4974 | clear | recorded |
| годині | L26 | 2 · година noun:inanim:f:v_dav, година noun:inanim:f:v_mis | година 53483 годи́ні, 53484 годи́ні | ok годи́ні | 5,68 / 158 | година A1#4975 | clear | recorded |
| голова | L52 | 3 · голова noun:anim:m:v_naz, голова noun:anim:f:v_naz, голова noun:inanim:f:v_naz | голова 53657 голова́, 53658 голова́ | ok голова́ | 5,68 / 9,56,158,164 | голова A1#4968,A1#4969 | clear | recorded |
| голодна | L23 | 2 · голодний adj:f:v_naz:compb, голодний adj:f:v_kly:compb | голодний 53770 голо́дна | ok голо́дна | 5,103 / — | голодний A2#4964 | clear | recorded |
| голодний | L23 S | 3 · голодний adj:m:v_naz:compb, голодний adj:m:v_zna:rinanim:compb, голодний adj:m:v_kly:compb | голодний 53770 голо́дний | ok голо́дний | 5,103 / 158 | голодний A2#4964 | clear | recorded |
| голос | L31 | 2 · голос noun:inanim:m:v_naz, голос noun:inanim:m:v_zna | голос 53814 го́лос | ok го́лос | 5,68 / 157,158,167 | голос A2#4963 | clear | recorded |
| голосних | S | 5 · голосний adj:p:v_rod:compb, голосний adj:p:v_zna:ranim:compb, голосний adj:p:v_mis:compb, голосний noun:inanim:p:v_rod, голосний noun:inanim:p:v_mis | голосний 53841 голосни́х | ok голосни́х | 5,68,103 / 23,24,32,33 | голосний A2#4960,A2#4961,B1#4962 | clear | recorded |
| голосно | L33 | 1 · голосно adv:compb | голосно 53847 го́лосно | ok го́лосно | 5,41 / — | голосно A2#4957 | clear | recorded |
| голосні | S | 6 · голосний adj:p:v_naz:compb, голосний adj:p:v_zna:rinanim:compb, голосний adj:p:v_kly:compb, голосний noun:inanim:p:v_naz, голосний noun:inanim:p:v_zna, голосний noun:inanim:p:v_kly | голосний 53841 голосні́ | ok голосні́ | 5,68,103 / 1,23,24,33 | голосний A2#4960,A2#4961,B1#4962 | clear | recorded |
| гора | L55 | 1 · гора noun:inanim:f:v_naz | гора 12108 Го́ра, 54186 гора́ | ok гора́ | 5,68 / 9,37,50,55 | гора A1#4945 | clear | recorded |
| гори | L55 S | 5 · гора noun:inanim:f:v_rod, гора noun:inanim:p:v_naz, гора noun:inanim:p:v_zna, гора noun:inanim:p:v_kly, горіти verb:imperf:impr:s:2 | гора 12108 Го́ри, 54186 го́ри/гори́ • горіти 54360 гори́ | ambiguous го́ри гори́ → го́ри гора Case=Nom,Gender=Fem,Number=Plur,upos=NOUN ok го́ри | 5,68,116 / 23,24,45,154 | гора A1#4945 • горіти — | clear | recorded |
| горло | L52 | 3 · горло noun:inanim:n:v_naz, горло noun:inanim:n:v_zna, горло noun:inanim:n:v_kly | горло 54403 го́рло | ok го́рло | 5,68 / — | горло A1#4933 | clear | recorded |
| гостя | S | 3 · гість noun:anim:m:v_rod, гість noun:anim:m:v_zna, гостя noun:anim:f:v_naz | гість 52631 го́стя • гостя 54823 го́стя | ok го́стя | 4,5,68 / — | гість A1#4991 • гостя A1#4918 | clear | recorded |
| готель | L36 S | 2 · готель noun:inanim:m:v_naz, готель noun:inanim:m:v_zna | готель 54831 готе́ль | ok готе́ль | 5,26,68 / 54,133 | готель A1#4917 | clear | recorded |
| готелі | L43 S | 4 · готель noun:inanim:m:v_mis, готель noun:inanim:p:v_naz, готель noun:inanim:p:v_zna, готель noun:inanim:p:v_kly | готель 54831 готе́лі | ok готе́лі | 5,68 / — | готель A1#4917 | clear | recorded |
| готових | S | 3 · готовий adj:p:v_rod, готовий adj:p:v_zna:ranim, готовий adj:p:v_mis | готовий 54852 гото́вих | ok гото́вих | 5,103 / — | готовий A1#4914 | clear | recorded |
| готувати | L29 | 1 · готувати verb:imperf:inf | готувати 54863 готува́ти | ok готува́ти | 5,118 / — | готувати A1#4912 | clear | recorded |
| готівка | L49 | 1 · готівка noun:inanim:f:v_naz | готівка 54845 готі́вка | ok готі́вка | 5,68 / — | готівка A2#4915 | clear | recorded |
| грам | L48 | 2 · грам noun:inanim:m:v_naz, грам noun:inanim:m:v_zna | грам 55077 грам | invalid_input | 5,68 / 62,155 | грам A2#4905 | clear | recorded |
| граматики | S | 7 · граматик noun:anim:p:v_naz, граматик noun:anim:p:v_zna:rare, граматик noun:anim:p:v_kly, граматика noun:inanim:f:v_rod, граматика noun:inanim:p:v_naz, граматика noun:inanim:p:v_zna, граматика noun:inanim:p:v_kly | граматик 55078 грама́тики • граматика 55079 грама́тики, 55080 грама́тики | ok грама́тики | 5,68 / — | граматик — • граматика A1#4904 | clear | recorded |
| граматично | S | 1 · граматично adv | граматично 55086 грамати́чно | ok грамати́чно | 5,41 / — | граматично — | clear | recorded |
| граматичні | S | 3 · граматичний adj:p:v_naz, граматичний adj:p:v_zna:rinanim, граматичний adj:p:v_kly | граматичний 55084 грамати́чні | ok грамати́чні | 5,103 / 64,158 | граматичний B1#4903 | clear | recorded |
| грамів | L48 | 1 · грам noun:inanim:p:v_rod | грам 55077 гра́мів | ok гра́мів | 5,68 / 89 | грам A2#4905 | clear | recorded |
| графіка | S | 4 · графік noun:anim:m:v_rod, графік noun:anim:m:v_zna, графік noun:inanim:m:v_rod, графіка noun:inanim:f:v_naz | графік 55240 гра́фіка, 55241 гра́фіка • графіка 55242 гра́фіка | ok гра́фіка | 5,68 / — | графік — • графіка — | clear | recorded |
| гривень | L47 | 1 · гривня noun:inanim:p:v_rod | гривня 55477 гри́вень | ok гри́вень | 5,26,68 / 26,76,105,161 | гривня A1#4895 | clear | recorded |
| гривня | L49 | 1 · гривня noun:inanim:f:v_naz | гривня 55477 гри́вня | ok гри́вня | 4,5,68 / 62,66,69,155 | гривня A1#4895 | clear | recorded |
| гривні | L49 | 8 · гривна noun:inanim:f:v_dav, гривна noun:inanim:f:v_mis, гривня noun:inanim:f:v_rod, гривня noun:inanim:f:v_dav, гривня noun:inanim:f:v_mis, гривня noun:inanim:p:v_naz, гривня noun:inanim:p:v_zna, гривня noun:inanim:p:v_kly | гривна 55475 гри́вні • гривня 55477 гри́вні | ok гри́вні | 5,68 / 69,70,73,78 | гривна — • гривня A1#4895 | clear | recorded |
| громадський | S | 3 · громадський adj:m:v_naz, громадський adj:m:v_zna:rinanim, громадський adj:m:v_kly | громадський 12847 грома́дський, 55754 громадськи́й | ambiguous грома́дський громадськи́й | 5,26,103 / 158 | громадський B1#4887 | clear | choice <!-- VERIFY --> |
| громадські | S | 3 · громадський adj:p:v_naz, громадський adj:p:v_zna:rinanim, громадський adj:p:v_kly | громадський 12847 грома́дські, 55754 громадські́ | ambiguous грома́дські громадські́ | 5,26,103 / — | громадський B1#4887 | clear | choice <!-- VERIFY --> |
| громадянство | L36 | 3 · громадянство noun:inanim:n:v_naz, громадянство noun:inanim:n:v_zna, громадянство noun:inanim:n:v_kly | громадянство 55760 громадя́нство | ok громадя́нство | 4,5,68 / — | громадянство A2#4884 | clear | recorded |
| гроші | L49 S | 7 · гріш noun:inanim:m:v_mis, гріш noun:inanim:p:v_naz, гріш noun:inanim:p:v_zna, гріш noun:inanim:p:v_kly, гроші noun:inanim:p:v_naz:ns, гроші noun:inanim:p:v_zna:ns, гроші noun:inanim:p:v_kly:ns | гріш 55674 гроші́, 55675 гроші́ • гроші 55840 гроші | ambiguous гроші́ гро́ші → гроші гроші Case=Nom,Number=Plur ambiguous гроші́/гро́ші · ВТС гро́ші, confirm | 5,68 / 161 | гріш — • гроші A1#4883 | clear | choice <!-- VERIFY --> |
| грудень | L28 | 2 · грудень noun:inanim:m:v_naz, грудень noun:inanim:m:v_zna | грудень 55905 гру́день | ok гру́день | 5,26,68 / — | грудень A1#4881 | clear | recorded |
| грудні | L28 | 7 · грудень noun:inanim:m:v_mis, грудень noun:inanim:p:v_naz, грудень noun:inanim:p:v_zna, грудень noun:inanim:p:v_kly, грудний adj:p:v_naz, грудний adj:p:v_zna:rinanim, грудний adj:p:v_kly | грудень 55905 гру́дні • грудний 55922 грудні́ | ambiguous гру́дні грудні́ → гру́дні грудень Case=Nom,Gender=Masc,Number=Plur,upos=NOUN ok гру́дні | 5,68,103 / — | грудень A1#4881 • грудний — | clear | recorded |
| гуляти | L30 S | 1 · гуляти verb:imperf:inf | гуляти 56338 гуля́ти | ok гуля́ти | 4,5,118 / 32 | гуляти A1#4871 | clear | recorded |
| гуляємо | L59 S | 1 · гуляти verb:imperf:pres:p:1 | гуляти 56338 гуля́ємо | ok гуля́ємо | 4,5,115 / — | гуляти A1#4871 | clear | recorded |
| гігієна | L50 | 1 · гігієна noun:inanim:f:v_naz | гігієна 51759 гігіє́на | ok гігіє́на | 4,5,68 / — | гігієна — | clear | recorded |
| гігієни | L50 S | 1 · гігієна noun:inanim:f:v_rod | гігієна 51759 гігіє́ни | ok гігіє́ни | 4,5,68 / — | гігієна — | clear | recorded |
| гість | L04 S | 1 · гість noun:anim:m:v_naz | гість 52631 гість | invalid_input | 5,26,68 / — | гість A1#4991 | clear | recorded |
| д | L03 S | 0 · 0 | д not_found | invalid_input | 45 / 9,15,23,24 | д — | hit | symbol or fragment |
| дай | L34 S | 1 · дати verb:perf:impr:s:2 | дати 57465 дай | invalid_input | 116 / 158 | дати A1#4839 | clear | recorded |
| дайте | L23 S | 1 · дати verb:perf:impr:p:2 | дати 57465 да́йте | ok да́йте | 116 / — | дати A1#4839 | clear | recorded |
| далеко | L37 S | 1 · далеко adv:compb:predic | далеко 57158 дале́ко | ok дале́ко | 41 / 1,155,158,167 | далеко A1#4847 | clear | recorded |
| далі | L38 S | 7 · далі adv:compc:predic, даль noun:inanim:f:v_rod, даль noun:inanim:f:v_dav, даль noun:inanim:f:v_mis, даль noun:inanim:p:v_naz, даль noun:inanim:p:v_zna, даль noun:inanim:p:v_kly | далі 57204 да́лі • даль 57220 Да́лі, 57221 да́лі | ok да́лі | 41,68 / 44,62,156,158 | далі A2#4846 • даль C1#4845 | clear | recorded |
| даними | S | 2 · даний adj:p:v_oru:adjp:pasv:perf, дані noun:inanim:p:v_oru:ns | даний 57277 да́ними • дані 57309 да́ними | ok да́ними | 68,103 / — | даний — • дані — | clear | recorded |
| даних | S | 5 · даний adj:p:v_rod:adjp:pasv:perf, даний adj:p:v_zna:ranim:adjp:pasv:perf, даний adj:p:v_mis:adjp:pasv:perf, дані noun:inanim:p:v_rod:ns, дані noun:inanim:p:v_mis:ns | даний 57277 да́них • дані 57309 да́них | ok да́них | 68,103 / 156 | даний — • дані — | clear | recorded |
| дата | L36 S | 1 · дата noun:inanim:f:v_naz | дата 57464 да́та | ok да́та | 68 / — | дата A1#4840 | clear | recorded |
| дати | L23 S | 5 · дата noun:inanim:f:v_rod, дата noun:inanim:p:v_naz, дата noun:inanim:p:v_zna, дата noun:inanim:p:v_kly, дати verb:perf:inf | дата 57464 да́ти • дати 57465 да́ти | ok да́ти | 68,118 / 115 | дата A1#4840 • дати A1#4839 | clear | recorded |
| два | L12 S | 2 · два numr:p:v_naz, два numr:p:v_zna | два 57577 два | invalid_input | 105 / 25,30,35,66 | два A1#4836 | clear | recorded |
| двадцять | L17 | 2 · двадцять numr:p:v_naz, двадцять numr:p:v_zna | двадцять 57616 два́дцять | ok два́дцять | 4,26,105 / 105 | двадцять A1#4834 | clear | recorded |
| дванадцять | L17 | 2 · дванадцять numr:p:v_naz, дванадцять numr:p:v_zna | дванадцять 57641 двана́дцять | ok двана́дцять | 4,26,105 / 105 | дванадцять A1#4832 | clear | recorded |
| двері | L19 S | 3 · двері noun:inanim:p:v_naz:ns, двері noun:inanim:p:v_zna:ns, двері noun:inanim:p:v_kly:ns | двері 57642 две́рі | ok две́рі | 68 / 23,100,158,160 | двері A1#4831 | clear | recorded |
| дві | L49 | 2 · два numr:p:v_naz, два numr:p:v_zna | два 57577 дві | invalid_input | 105 / 25,31,35,36 | два A1#4836 | clear | recorded |
| де | L13 S | 3 · де adv:pron:int:rel, де part:pers, де part | де 58096 де, 58097 де, 58098 де | invalid_input | 41,44,112 / 9,10,11,37 | де A1#4818,B2#4819 | clear | recorded |
| дев'яносто | L49 | 2 · дев'яносто numr:p:v_naz, дев'яносто numr:p:v_zna | дев'яносто 58209 дев'яно́сто | ok дев'яно́сто | 4,7,105 / 36,105,106 | дев'яносто — | clear | recorded |
| дев'ятнадцять | L17 | 2 · дев'ятнадцять numr:p:v_naz, дев'ятнадцять numr:p:v_zna | дев'ятнадцять 58258 дев'ятна́дцять | ok дев'ятна́дцять | 4,7,26,105 / 105 | дев'ятнадцять — | clear | recorded |
| дев'ять | L16 S | 2 · дев'ять numr:p:v_naz, дев'ять numr:p:v_zna | дев'ять 58261 де́в'ять | ok де́в'ять | 4,7,26,105 / 105,107 | дев'ять — | clear | recorded |
| делка | S | 0 · 0 | делка not_found | pending | 63 / — | делка — | hit | symbol or fragment |
| день | L04 S | 2 · день noun:inanim:m:v_naz, день noun:inanim:m:v_zna | день 13600 день | invalid_input | 26,68 / 9,29,41,46 | день A1#4799 | clear | recorded |
| дерево | L55 S | 3 · дерево noun:inanim:n:v_naz, дерево noun:inanim:n:v_zna, дерево noun:inanim:n:v_kly | дерево 59280 де́рево | ok де́рево | 68 / 9,23 | дерево A1#4793 | clear | recorded |
| державний | L61 | 3 · державний adj:m:v_naz, державний adj:m:v_zna:rinanim, державний adj:m:v_kly | державний 59379 держа́вний | ok держа́вний | 103 / 54,61 | державний A2#4789 | clear | recorded |
| державні | S | 3 · державний adj:p:v_naz, державний adj:p:v_zna:rinanim, державний adj:p:v_kly | державний 59379 держа́вні | ok держа́вні | 103 / — | державний A2#4789 | clear | recorded |
| десяток | L48 | 3 · десятка noun:inanim:p:v_rod, десяток noun:inanim:m:v_naz, десяток noun:inanim:m:v_zna | десятка 59804 деся́ток • десяток 59809 деся́ток | ok деся́ток | 4,68 / — | десятка — • десяток — | clear | recorded |
| десять | L16 S | 2 · десять numr:p:v_naz, десять numr:p:v_zna | десять 59814 де́сять | ok де́сять | 4,26,105 / 23,105,159,161 | десять A1#4782 | clear | recorded |
| детальне | S | 3 · детальний adj:n:v_naz:compb, детальний adj:n:v_zna:compb, детальний adj:n:v_kly:compb | детальний 59824 дета́льне | ok дета́льне | 26,103 / — | детальний B1#4780 | clear | recorded |
| деталі | S | 6 · деталь noun:inanim:f:v_rod, деталь noun:inanim:f:v_dav, деталь noun:inanim:f:v_mis, деталь noun:inanim:p:v_naz, деталь noun:inanim:p:v_zna, деталь noun:inanim:p:v_kly | деталь 59823 дета́лі | ok дета́лі | 68 / — | деталь B1#4781 | clear | recorded |
| дешевий | L45 | 3 · дешевий adj:m:v_naz:compb, дешевий adj:m:v_zna:rinanim:compb, дешевий adj:m:v_kly:compb | дешевий 59999 деше́вий | ok деше́вий | 103 / — | дешевий A2#4777 | clear | recorded |
| деяких | S | 3 · деякий adj:p:v_rod:pron:ind, деякий adj:p:v_zna:ranim:pron:ind, деякий adj:p:v_mis:pron:ind | деякий 60023 де́яких | ok де́яких | 4,39 / 2,9,10,23 | деякий B1#4773 | clear | recorded |
| деякі | S | 2 · деякий adj:p:v_naz:pron:ind, деякий adj:p:v_zna:rinanim:pron:ind | деякий 60023 де́які | ok де́які | 4,39 / 2,19,23,25 | деякий B1#4773 | clear | recorded |
| дж | S | 0 · 0 | дж not_found | invalid_input | 63 / 10,15,63,87 | дж — | hit | symbol or fragment |
| джинси | L20 S | 4 · джинса noun:inanim:f:v_rod:slang, джинси noun:inanim:p:v_naz:ns, джинси noun:inanim:p:v_zna:ns, джинси noun:inanim:p:v_kly:ns | джинса not_found • джинси 60204 джи́нси | ok джи́нси | 68 / 100,129 | джинса — • джинси A1#4766 | clear | recorded |
| Джон | S | 1 · Джон noun:anim:m:v_naz:prop:fname | Джон 60230 Джон | invalid_input | 49,68 / — | Джон — | hit | recorded |
| дз | L06 S | 0 · 0 | дз not_found | invalid_input | 63 / 26,63,115,129 | дз — | hit | symbol or fragment |
| дзвінкі | S | 3 · дзвінкий adj:p:v_naz:compb, дзвінкий adj:p:v_zna:rinanim:compb, дзвінкий adj:p:v_kly:compb | дзвінкий 60331 дзвінкі́ | ok дзвінкі́ | 103 / — | дзвінкий B1#4765 | clear | recorded |
| дзвінок | L53 | 3 · дзвінка noun:inanim:p:v_rod, дзвінок noun:inanim:m:v_naz, дзвінок noun:inanim:m:v_zna | дзвінка 60329 дзві́нок • дзвінок 60340 дзвіно́к | ambiguous дзві́нок дзвіно́к → дзвіно́к дзвінок Gender=Masc,Number=Sing,upos=NOUN ok дзвіно́к | 68 / 9 | дзвінка — • дзвінок B1#4764 | clear | recorded |
| дзеркало | L20 S | 3 · дзеркало noun:inanim:n:v_naz, дзеркало noun:inanim:n:v_zna, дзеркало noun:inanim:n:v_kly | дзеркало 60408 дзе́ркало | ok дзе́ркало | 68 / — | дзеркало A2#4761 | clear | recorded |
| див | S | 1 · диво noun:inanim:p:v_rod | диво 60597 див | invalid_input | 68 / 3,5,7,9 | диво B1#4753 | clear | recorded |
| дивимося | L29 S | 1 · дивитися verb:rev:imperf:pres:p:1 | дивитися 60573 ди́вимося | ok ди́вимося | 4,115 / — | дивитися A1#4757 | clear | recorded |
| дивитеся | L29 S | 1 · дивитися verb:rev:imperf:pres:p:2 | дивитися 60573 ди́витеся | ok ди́витеся | 4,115 / — | дивитися A1#4757 | clear | recorded |
| дивитися | L29 S | 1 · дивитися verb:rev:imperf:inf | дивитися 60573 диви́тися | ok диви́тися | 4,118 / 44 | дивитися A1#4757 | clear | recorded |
| дивиться | L29 S | 2 · дивитися verb:rev:imperf:inf:short, дивитися verb:rev:imperf:pres:s:3 | дивитися 60573 ди́виться | ok ди́виться | 4,26,115,118 / 23,158 | дивитися A1#4757 | clear | recorded |
| дивишся | L29 S | 1 · дивитися verb:rev:imperf:pres:s:2 | дивитися 60573 ди́вишся | ok ди́вишся | 4,115 / 158 | дивитися A1#4757 | clear | recorded |
| дивлюся | L29 S | 1 · дивитися verb:rev:imperf:pres:s:1 | дивитися 60573 дивлю́ся | ok дивлю́ся | 4,115 / 161 | дивитися A1#4757 | clear | recorded |
| дивляться | L29 S | 1 · дивитися verb:rev:imperf:pres:p:3 | дивитися 60573 ди́вляться | ok ди́вляться | 4,26,115 / 158 | дивитися A1#4757 | clear | recorded |
| дитина | L12 | 1 · дитина noun:anim:f:v_naz | дитина 61243 дити́на | ok дити́на | 68 / 23,100,158 | дитина A1#4732 | clear | recorded |
| дитя | L32 | 3 · дитя noun:anim:n:v_naz, дитя noun:anim:n:v_zna, дитя noun:anim:n:v_kly | дитя 61272 дитя́ | ok дитя́ | 4,68 / 98 | дитя B1#4730 | clear | recorded |
| для | S | 1 · для prep | для 61925 для | invalid_input | 4,42 / 4,8,23,24 | для A1#4695 | clear | recorded |
| дня | L60 S | 1 · день noun:inanim:m:v_rod | день 13600 дня | invalid_input | 4,68 / 9,41,82,158 | день A1#4799 | clear | recorded |
| дні | S | 5 · день noun:inanim:m:v_mis, день noun:inanim:p:v_naz, день noun:inanim:p:v_zna, день noun:inanim:p:v_kly, дно noun:inanim:n:v_mis | день 13600 дні • дно 62034 Дні, 62035 дні, 62036 дні, 62037 дні | invalid_input | 68 / 24,35,86,156 | день A1#4799 • дно B1#4694 | clear | recorded |
| до | L07 S | 15 · до noun:inanim:n:v_naz:nv, до noun:inanim:n:v_rod:nv, до noun:inanim:n:v_dav:nv, до noun:inanim:n:v_zna:nv, до noun:inanim:n:v_oru:nv, до noun:inanim:n:v_mis:nv, до noun:inanim:n:v_kly:nv, до noun:inanim:p:v_naz:nv, до noun:inanim:p:v_rod:nv, до noun:inanim:p:v_dav:nv, до noun:inanim:p:v_zna:nv, до noun:inanim:p:v_oru:nv, до noun:inanim:p:v_mis:nv, до noun:inanim:p:v_kly:nv, до prep | до 62047 до, 62048 до | invalid_input | 42,68 / 2,7,9,10 | до A1#4693 | clear | recorded |
| добраніч | L08 S | 1 · добраніч intj | добраніч 62121 добра́ніч | ok добра́ніч | 45 / 41 | добраніч — | clear | recorded |
| добре | L08 S | 4 · добре adv:compb:predic, добрий adj:n:v_naz:compb, добрий adj:n:v_zna:compb, добрий adj:n:v_kly:compb | добре 62125 До́бре, 62126 до́бре • добрий 10 до́бре | ok до́бре | 41,103 / 155,157,158 | добре A1#4688,A1#4689,A1#4690 • добрий A1#4686 | clear | recorded |
| добрий | L07 S | 4 · добрий adj:m:v_naz:compb, добрий adj:m:v_zna:rinanim:compb, добрий adj:m:v_kly:compb, добрити verb:perf:impr:s:2 | добрий 10 до́брий • добрити 62171 добри́й, 62172 no form | ambiguous до́брий добри́й → до́брий добрий upos=ADJ ok до́брий | 103,116 / 50 | добрий A1#4686 • добрити — | clear | recorded |
| доброго | L08 S | 3 · добрий adj:m:v_rod:compb, добрий adj:m:v_zna:ranim:compb, добрий adj:n:v_rod:compb | добрий 10 до́брого | ok до́брого | 5,103 / 158 | добрий A1#4686 | clear | recorded |
| дозвілля | S | 7 · дозвілля noun:inanim:n:v_naz, дозвілля noun:inanim:n:v_rod, дозвілля noun:inanim:n:v_zna, дозвілля noun:inanim:n:v_kly, дозвілля noun:inanim:p:v_naz, дозвілля noun:inanim:p:v_zna, дозвілля noun:inanim:p:v_kly | дозвілля 63059 дозві́лля | ok дозві́лля | 4,68 / — | дозвілля — | clear | recorded |
| доконаного | S | 3 · доконаний adj:m:v_rod:adjp:pasv:perf, доконаний adj:m:v_zna:ranim:adjp:pasv:perf, доконаний adj:n:v_rod:adjp:pasv:perf | доконаний 63251 доко́наного | ok доко́наного | 5,103 / 11,14,15,16 | доконаний B1#4646 | clear | recorded |
| документ | L36 | 2 · документ noun:inanim:m:v_naz, документ noun:inanim:m:v_zna | документ 63345 докуме́нт | ok докуме́нт | 68 / 82 | документ A1#4644 | clear | recorded |
| домашньому | L46 | 4 · домашній adj:m:v_dav, домашній adj:m:v_mis, домашній adj:n:v_dav, домашній adj:n:v_mis | домашній 63622 дома́шньому | ok дома́шньому | 26,103 / — | домашній A1#4638 | clear | recorded |
| домашня | S | 2 · домашній adj:f:v_naz, домашній adj:f:v_kly | домашній 63622 дома́шня | ok дома́шня | 4,103 / — | домашній A1#4638 | clear | recorded |
| домашнє | L46 S | 3 · домашній adj:n:v_naz, домашній adj:n:v_zna, домашній adj:n:v_kly | домашній 63622 дома́шнє | ok дома́шнє | 4,103 / — | домашній A1#4638 | clear | recorded |
| домашні | S | 6 · домашні noun:anim:p:v_naz:ns, домашні noun:anim:p:v_zna:ns:rare, домашні noun:anim:p:v_kly:ns, домашній adj:p:v_naz, домашній adj:p:v_zna:rinanim, домашній adj:p:v_kly | домашні not_found • домашній 63622 дома́шні | ok дома́шні | 68,103 / — | домашні — • домашній A1#4638 | clear | recorded |
| домашній | L21 S | 5 · домашній adj:m:v_naz, домашній adj:m:v_zna:rinanim, домашній adj:m:v_kly, домашній adj:f:v_dav, домашній adj:f:v_mis | домашній 63622 дома́шній | ok дома́шній | 103 / 33,102 | домашній A1#4638 | clear | recorded |
| донька | L11 | 1 · донька noun:anim:f:v_naz | донька 63971 до́нька | ok до́нька | 26,68 / 27,66 | донька A1#4632 | clear | recorded |
| доню | L43 S | 2 · доня noun:anim:f:v_zna, доня noun:anim:f:v_kly | доня 63978 до́ню | ok до́ню | 4,68 / 74 | доня B1#4631 | clear | recorded |
| доня | L43 S | 1 · доня noun:anim:f:v_naz | доня 63978 до́ня | ok до́ня | 4,68 / — | доня B1#4631 | clear | recorded |
| доні | L43 S | 7 · дон noun:anim:m:v_mis, доня noun:anim:f:v_rod, доня noun:anim:f:v_dav, доня noun:anim:f:v_mis, доня noun:anim:p:v_naz, доня noun:anim:p:v_zna:rare, доня noun:anim:p:v_kly | дон 63865 no form, 63866 до́ні • доня 63978 до́ні | ok до́ні | 68 / — | дон — • доня B1#4631 | clear | recorded |
| допомагають | S | 1 · допомагати verb:imperf:pres:p:3 | допомагати 64212 допомага́ють | ok допомага́ють | 4,5,26,115 / — | допомагати A1#4626 | clear | recorded |
| допомога | L51 S | 1 · допомога noun:inanim:f:v_naz | допомога 64216 допомо́га, 64217 допомо́га | ok допомо́га | 5,68 / — | допомога A1#4625 | clear | recorded |
| допомогти | L45 | 1 · допомогти verb:perf:inf | допомогти 64219 допомогти́ | ok допомогти́ | 5,118 / 11 | допомогти A1#4624 | clear | recorded |
| допомогу | L51 S | 1 · допомога noun:inanim:f:v_zna | допомога 64216 допомо́гу, 64217 допомо́гу | ok допомо́гу | 5,68 / 158 | допомога A1#4625 | clear | recorded |
| допоможіть | L51 S | 1 · допомогти verb:perf:impr:p:2 | допомогти 64219 допоможі́ть | ok допоможі́ть | 26,116 / — | допомогти A1#4624 | clear | recorded |
| дорога | L38 | 3 · дорога noun:inanim:f:v_naz, дорогий adj:f:v_naz:compb, дорогий adj:f:v_kly:compb | дорога 64389 доро́га • дорогий 64400 дорога́ | ambiguous доро́га дорога́ → доро́га дорога Gender=Fem,Number=Sing,upos=NOUN ok доро́га | 5,68,103 / 21,156 | дорога A2#4620 • дорогий A1#4618,A1#4619 | clear | recorded |
| дорогий | L45 | 3 · дорогий adj:m:v_naz:compb, дорогий adj:m:v_zna:rinanim:compb, дорогий adj:m:v_kly:compb | дорогий 64400 дороги́й | ok дороги́й | 5,103 / 5,20 | дорогий A1#4618,A1#4619 | clear | recorded |
| досить | L54 S | 1 · досить adv:predic | досить 64585 до́сить | ok до́сить | 26,41 / 44,157,158,159 | досить A2#4611 | clear | recorded |
| дощ | L54 | 2 · дощ noun:inanim:m:v_naz, дощ noun:inanim:m:v_zna | дощ 65172 дощ | invalid_input | 68 / 67,158,161 | дощ A1#4595 | clear | recorded |
| друг | L15 S | 1 · друг noun:anim:m:v_naz | друг 65806 друг | invalid_input | 5,68 / 14,22 | друг A1#4587 | clear | recorded |
| друга | L26 S | 5 · друг noun:anim:m:v_rod, друг noun:anim:m:v_zna, друг noun:anim:p:v_naz:var, другий adj:f:v_naz:numr, другий adj:f:v_kly:numr | друг 65806 дру́га • другий 65807 дру́га | ok дру́га | 5,68,106 / 25,36,40,44 | друг A1#4587 • другий A1#4585 | clear | recorded |
| друге | L26 S | 6 · друге noun:inanim:n:v_naz, друге noun:inanim:n:v_zna, друге noun:inanim:n:v_kly, другий adj:n:v_naz:numr, другий adj:n:v_zna:numr, другий adj:n:v_kly:numr | друге not_found • другий 65807 дру́ге | ok дру́ге | 5,68,106 / 146,154,158 | друге A2#4586 • другий A1#4585 | clear | recorded |
| другий | L26 S | 3 · другий adj:m:v_naz:numr, другий adj:m:v_zna:rinanim:numr, другий adj:m:v_kly:numr | другий 65807 дру́гий | ok дру́гий | 5,106 / 35,36,37,46 | другий A1#4585 | clear | recorded |
| другого | L60 | 4 · друге noun:inanim:n:v_rod, другий adj:m:v_rod:numr, другий adj:m:v_zna:ranim:numr, другий adj:n:v_rod:numr | друге not_found • другий 65807 дру́гого | ok дру́гого | 5,68,106 / 25,41,154,158 | друге A2#4586 • другий A1#4585 | clear | recorded |
| дружина | L11 | 2 · дружина noun:anim:f:v_naz, дружина noun:inanim:f:v_naz | дружина 65844 дружи́на, 65845 дружи́на, 65846 дружи́на | ok дружи́на | 68 / — | дружина A1#4582 | clear | recorded |
| друзів | S | 2 · друг noun:anim:p:v_rod, друг noun:anim:p:v_zna | друг 65806 дру́зів | ok дру́зів | 68 / 89 | друг A1#4587 | clear | recorded |
| друкованого | S | 3 · друкований adj:m:v_rod:adjp:pasv:imperf, друкований adj:m:v_zna:ranim:adjp:pasv:imperf, друкований adj:n:v_rod:adjp:pasv:imperf | друкований 65889 друко́ваного | ok друко́ваного | 5,103 / — | друкований B2#4578 | clear | recorded |
| друковані | S | 3 · друкований adj:p:v_naz:adjp:pasv:imperf, друкований adj:p:v_zna:rinanim:adjp:pasv:imperf, друкований adj:p:v_kly:adjp:pasv:imperf | друкований 65889 друко́вані | ok друко́вані | 103 / — | друкований B2#4578 | clear | recorded |
| дуже | L07 S | 4 · дуже adv:compb, дужий adj:n:v_naz:compb, дужий adj:n:v_zna:compb, дужий adj:n:v_kly:compb | дуже 7 ду́же • дужий 66222 ду́же | ok ду́же | 41,103 / 2,25,29,35 | дуже A1#4577 • дужий B2#4575 | clear | recorded |
| думати | L58 S | 1 · думати verb:imperf:inf | думати 66272 ду́мати | ok ду́мати | 118 / 118,158 | думати A1#4573 | clear | recorded |
| думаю | L58 | 1 · думати verb:imperf:pres:s:1:insert | думати 66272 ду́маю | ok ду́маю | 4,115 / 158 | думати A1#4573 | clear | recorded |
| думку | S | 1 · думка noun:inanim:f:v_zna | думка 66291 Ду́мку, 66292 ду́мку | ok ду́мку | 68 / 41,157,158,161 | думка A2#4572 | clear | recorded |
| дякувати | L61 | 1 · дякувати verb:imperf:inf | дякувати 66678 дя́кувати, 66679 дякува́ти | ambiguous дя́кувати дякува́ти → дя́кувати дякувати Aspect=Imp,upos=VERB ambiguous дя́кувати/дякува́ти · select дя́кувати (66678, thank someone) | 4,118 / — | дякувати A1#4563 | clear | recorded |
| дякую | L08 S | 1 · дякувати verb:imperf:pres:s:1 | дякувати 66678 дя́кую, 66679 дяку́ю | ambiguous дя́кую дяку́ю → дя́кую дякувати Aspect=Imp,Number=Sing,Person=1,Tense=Pres,VerbForm=Fin,upos=VERB ambiguous дя́кую/дяку́ю · select дя́кую (66678, first person thanks) | 4,115 / — | дякувати A1#4563 | clear | recorded |
| діалог | S | 2 · діалог noun:inanim:m:v_naz, діалог noun:inanim:m:v_zna | діалог 61440 діало́г | ok діало́г | 5,68 / — | діалог A1#4725 | clear | recorded |
| діалогу | S | 4 · діалог noun:inanim:m:v_rod, діалог noun:inanim:m:v_dav, діалог noun:inanim:m:v_mis, діалог noun:inanim:m:v_kly | діалог 61440 діало́гу | ok діало́гу | 5,68 / 156 | діалог A1#4725 | clear | recorded |
| діалогічне | S | 3 · діалогічний adj:n:v_naz, діалогічний adj:n:v_zna, діалогічний adj:n:v_kly | діалогічний 61442 діалогі́чне | ok діалогі́чне | 5,103 / — | діалогічний — | clear | recorded |
| діалозі | S | 1 · діалог noun:inanim:m:v_mis | діалог 61440 діало́зі | ok діало́зі | 68 / 167 | діалог A1#4725 | clear | recorded |
| дівчина | S | 1 · дівчина noun:anim:f:v_naz | дівчина 61590 ді́вчи́на | ok ді́вчи́на | 68 / 158 | дівчина A1#4721 | clear | recorded |
| дівчино | S | 1 · дівчина noun:anim:f:v_kly | дівчина 61590 ді́вчи́но | ok ді́вчи́но | 68 / 158 | дівчина A1#4721 | clear | recorded |
| дідусь | L11 | 1 · дідусь noun:anim:m:v_naz | дідусь 61659 діду́сь | ok діду́сь | 26,68 / — | дідусь A2#4716 | clear | recorded |
| дій | S | 2 · дія noun:inanim:p:v_rod, діяти verb:imperf:impr:s:2 | дія 61906 дій • діяти 61915 дій | invalid_input | 68,116 / — | дія B1#4699 • діяти B2#4697 | clear | recorded |
| дійсний | S | 3 · дійсний adj:m:v_naz, дійсний adj:m:v_zna:rinanim, дійсний adj:m:v_kly | дійсний 61748 ді́йсний | ok ді́йсний | 103 / 115 | дійсний B2#4706 | clear | recorded |
| діло | L52 S | 4 · діло noun:inanim:n:v_naz, діло noun:inanim:n:v_zna, діло noun:inanim:n:v_kly, діти verb:perf:past:n | діло 9 ді́ло • діти 61866 no form, 61867 ді́ло | ok ді́ло | 68,115 / 155 | діло B2#4702 • діти — | clear | recorded |
| дім | L03 S | 2 · дім noun:inanim:m:v_naz, дім noun:inanim:m:v_zna | дім 61799 дім | invalid_input | 68 / 54,158,161 | дім A1#4701 | clear | recorded |
| діти | L12 | 4 · дитина noun:anim:p:v_naz, дитина noun:anim:p:v_zna:rare, дитина noun:anim:p:v_kly, діти verb:perf:inf | дитина 61243 ді́ти • діти 61866 ді́ти, 61867 ді́ти | ok ді́ти | 68,118 / 23,24,41,100 | дитина A1#4732 • діти — | clear | recorded |
| дія | L34 | 1 · дія noun:inanim:f:v_naz | дія 61906 ді́я | ok ді́я | 4,68 / 82 | дія B1#4699 | clear | recorded |
| діяльності | S | 6 · діяльність noun:inanim:f:v_rod, діяльність noun:inanim:f:v_dav, діяльність noun:inanim:f:v_mis, діяльність noun:inanim:p:v_naz, діяльність noun:inanim:p:v_zna, діяльність noun:inanim:p:v_kly | діяльність 61909 дія́льності | ok дія́льності | 4,26,68 / 67,158,168 | діяльність B1#4698 | clear | recorded |
| діяльність | S | 2 · діяльність noun:inanim:f:v_naz, діяльність noun:inanim:f:v_zna | діяльність 61909 дія́льність | ok дія́льність | 4,26,68 / — | діяльність B1#4698 | clear | recorded |
| дієвідмінювання | S | 4 · дієвідмінювання noun:inanim:n:v_naz, дієвідмінювання noun:inanim:n:v_rod, дієвідмінювання noun:inanim:n:v_zna, дієвідмінювання noun:inanim:n:v_kly | дієвідмінювання 61677 дієвідмі́нювання | ok дієвідмі́нювання | 4,68 / 115 | дієвідмінювання B2#4714 | clear | recorded |
| дієслова | S | 4 · дієслово noun:inanim:n:v_rod, дієслово noun:inanim:p:v_naz, дієслово noun:inanim:p:v_zna, дієслово noun:inanim:p:v_kly | дієслово 61693 дієслова́/дієсло́ва | ambiguous дієслова́ дієсло́ва → дієслово Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok дієсло́ва | 4,68 / 2,11,29,34 | дієслово A2#4710 | clear | choice <!-- VERIFY --> |
| дієсловами | S | 1 · дієслово noun:inanim:p:v_oru | дієслово 61693 дієслова́ми | ok дієслова́ми | 4,68 / 44,115 | дієслово A2#4710 | clear | recorded |
| дієслів | S | 1 · дієслово noun:inanim:p:v_rod | дієслово 61693 дієслі́в | ok дієслі́в | 4,68 / 11,14,15,16 | дієслово A2#4710 | clear | recorded |
| дії | S | 6 · дія noun:inanim:f:v_rod, дія noun:inanim:f:v_dav, дія noun:inanim:f:v_mis, дія noun:inanim:p:v_naz, дія noun:inanim:p:v_zna, дія noun:inanim:p:v_kly | дія 61906 ді́ї | ok ді́ї | 3,68 / 29,31,44,115 | дія B1#4699 | clear | recorded |
| е | L03 S | 1 · е intj | е 66703 е | invalid_input | 45 / 1,4,7,9 | е — | clear | symbol or fragment |
| еи | S | 0 · 0 | еи not_found | pending | 63 / — | еи — | hit | symbol or fragment |
| екскурсія | L32 S | 1 · екскурсія noun:inanim:f:v_naz | екскурсія 67305 екску́рсія | ok екску́рсія | 4,68 / — | екскурсія A1#4546 | clear | recorded |
| електронний | L63 | 3 · електронний adj:m:v_naz, електронний adj:m:v_zna:rinanim, електронний adj:m:v_kly | електронний 67934 електро́нний | ok електро́нний | 103 / — | електронний A1#4530 | clear | recorded |
| електронні | S | 3 · електронний adj:p:v_naz, електронний adj:p:v_zna:rinanim, електронний adj:p:v_kly | електронний 67934 електро́нні | ok електро́нні | 103 / — | електронний A1#4530 | clear | recorded |
| елементарний | S | 3 · елементарний adj:m:v_naz:compb, елементарний adj:m:v_zna:rinanim:compb, елементарний adj:m:v_kly:compb | елементарний 68162 елемента́рний | ok елемента́рний | 103 / — | елементарний — | clear | recorded |
| елементарних | S | 3 · елементарний adj:p:v_rod:compb, елементарний adj:p:v_zna:ranim:compb, елементарний adj:p:v_mis:compb | елементарний 68162 елемента́рних | ok елемента́рних | 103 / — | елементарний — | clear | recorded |
| елементарні | S | 3 · елементарний adj:p:v_naz:compb, елементарний adj:p:v_zna:rinanim:compb, елементарний adj:p:v_kly:compb | елементарний 68162 елемента́рні | ok елемента́рні | 103 / — | елементарний — | clear | recorded |
| Емір | S | 1 · Емір noun:anim:m:v_naz:prop:fname | Емір 68375 емі́р | ok Емі́р | 49,68 / — | Емір — | clear | recorded |
| етикету | S | 3 · етикет noun:inanim:m:v_rod, етикет noun:inanim:m:v_dav, етикет noun:inanim:m:v_mis | етикет 69280 етике́ту | ok етике́ту | 68 / — | етикет B1#4516 | clear | recorded |
| ж | L05 | 2 · ж conj:coord, ж part | ж 69912 ж | invalid_input | 43,44,45 / 10,14,16,19 | ж B1#4506 | clear | symbol or fragment |
| живете | L13 | 1 · жити verb:imperf:pres:p:2 | жити 70870 живете́ | ok живете́ | 115 / 167 | жити A1#4482 | clear | recorded |
| живу | L13 | 2 · живий adj:f:v_zna:compb, жити verb:imperf:pres:s:1 | живий 70593 живу́ • жити 70870 живу́ | ok живу́ | 103,115 / 161 | живий A2#4489 • жити A1#4482 | clear | recorded |
| живіт | L52 | 2 · живіт noun:inanim:m:v_naz, живіт noun:inanim:m:v_zna | живіт 70606 живі́т | ok живі́т | 68 / — | живіт A1#4488 | clear | recorded |
| жила | S | 4 · жила noun:inanim:f:v_naz, жилий adj:f:v_naz, жилий adj:f:v_kly, жити verb:imperf:past:f | жила 70727 Жи́ла, 70728 жи́ла, 70729 жи́ла • жилий 70739 жила́ • жити 70870 жила́ | ambiguous жи́ла жила́ → жила Gender=Fem,Number=Sing,upos=NOUN ok жи́ла | 68,103,115 / — | жила — • жилий — • жити A1#4482 | clear | choice <!-- VERIFY --> |
| жити | L13 | 1 · жити verb:imperf:inf | жити 70870 жи́ти | ok жи́ти | 118 / 118,158,161 | жити A1#4482 | clear | recorded |
| житла | S | 4 · житло noun:inanim:n:v_rod, житло noun:inanim:p:v_naz, житло noun:inanim:p:v_zna, житло noun:inanim:p:v_kly | житло 70883 жи́тла/житла́ | ambiguous жи́тла житла́ → житло Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok житла́ | 68 / — | житло B1#4479 | clear | choice <!-- VERIFY --> |
| життя | S | 7 · життя noun:inanim:n:v_naz, життя noun:inanim:n:v_rod, життя noun:inanim:n:v_zna, життя noun:inanim:n:v_kly, життя noun:inanim:p:v_naz, життя noun:inanim:p:v_zna, життя noun:inanim:p:v_kly | життя 70971 життя́ | ok життя́ | 4,68 / 27,30,57,61 | життя A1#4474 | clear | recorded |
| жовтень | L28 | 2 · жовтень noun:inanim:m:v_naz, жовтень noun:inanim:m:v_zna | жовтень 71108 Жо́втень, 71109 жо́втень | ok жо́втень | 26,68 / — | жовтень A1#4471 | clear | recorded |
| жовтий | L21 | 3 · жовтий adj:m:v_naz:compb, жовтий adj:m:v_zna:rinanim:compb, жовтий adj:m:v_kly:compb | жовтий 71118 жо́втий | ok жо́втий | 103 / — | жовтий A1#4470 | clear | recorded |
| жовтні | L28 | 4 · жовтень noun:inanim:m:v_mis, жовтень noun:inanim:p:v_naz, жовтень noun:inanim:p:v_zna, жовтень noun:inanim:p:v_kly | жовтень 71108 Жо́втні, 71109 жо́втні | ok жо́втні | 68 / — | жовтень A1#4471 | clear | recorded |
| жінка | S | 1 · жінка noun:anim:f:v_naz | жінка 70988 жі́нка | ok жі́нка | 68 / 67,158 | жінка A1#4473 | clear | recorded |
| жіночий | L36 S | 3 · жіночий adj:m:v_naz, жіночий adj:m:v_zna:rinanim, жіночий adj:m:v_kly | жіночий 71000 жіно́чий | ok жіно́чий | 103 / — | жіночий A1#4472 | clear | recorded |
| жіночого | S | 3 · жіночий adj:m:v_rod, жіночий adj:m:v_zna:ranim, жіночий adj:n:v_rod | жіночий 71000 жіно́чого | ok жіно́чого | 5,103 / 9,10,12,13 | жіночий A1#4472 | clear | recorded |
| з | L04 S | 1 · з prep | з 71535 з | invalid_input | 25,42,45 / 2,9,10,11 | з — | clear | symbol or fragment |
| за | S | 3 · за adv:predic, за part, за prep | за 71536 за, 71537 за, 71538 за | invalid_input | 41,42,44 / 1,9,19,23 | за A1#4453 | clear | recorded |
| заадресувати | S | 1 · заадресувати verb:perf:inf | заадресувати 71549 заадресува́ти | ok заадресува́ти | 118 / — | заадресувати — | clear | recorded |
| заборонити | S | 1 · заборонити verb:perf:inf | заборонити 71970 заборони́ти, 71971 заборони́ти | ok заборони́ти | 118 / — | заборонити B1#4446 | clear | recorded |
| завдання | L31 | 7 · завдання noun:inanim:n:v_naz, завдання noun:inanim:n:v_rod, завдання noun:inanim:n:v_zna, завдання noun:inanim:n:v_kly, завдання noun:inanim:p:v_naz, завдання noun:inanim:p:v_zna, завдання noun:inanim:p:v_kly | завдання 72347 завда́ння | ok завда́ння | 4,68 / 35,43,47,67 | завдання A1#4439 | clear | recorded |
| завданні | L46 | 1 · завдання noun:inanim:n:v_mis | завдання 72347 завда́нні | ok завда́нні | 68 / — | завдання A1#4439 | clear | recorded |
| завжди | L29 | 1 · завжди adv:pron:gen | завжди 72437 за́вжди́ | ok за́вжди · select за́вжди (72437, oracle choice within dual reading) | 39,41 / 25,32,43,146 | завжди A1#4433 | clear | recorded |
| завтра | L25 S | 1 · завтра adv | завтра 72842 за́втра | ok за́втра | 41 / 41,158,164 | завтра A1#4431 | clear | recorded |
| завчені | S | 3 · завчений adj:p:v_naz:adjp:pasv:perf, завчений adj:p:v_zna:rinanim:adjp:pasv:perf, завчений adj:p:v_kly:adjp:pasv:perf | завчений 72878 за́вчені | ok за́вчені | 103 / — | завчений — | clear | recorded |
| загальне | S | 3 · загальний adj:n:v_naz:compb, загальний adj:n:v_zna:compb, загальний adj:n:v_kly:compb | загальний 72969 зага́льне | ok зага́льне | 5,26,103 / — | загальний B1#4425 | clear | recorded |
| загальний | S | 3 · загальний adj:m:v_naz:compb, загальний adj:m:v_zna:rinanim:compb, загальний adj:m:v_kly:compb | загальний 72969 зага́льний | ok зага́льний | 5,26,103 / 40 | загальний B1#4425 | clear | recorded |
| загальні | S | 3 · загальний adj:p:v_naz:compb, загальний adj:p:v_zna:rinanim:compb, загальний adj:p:v_kly:compb | загальний 72969 зага́льні | ok зага́льні | 5,26,103 / 23,35,49,60 | загальний B1#4425 | clear | recorded |
| зазначених | S | 3 · зазначений adj:p:v_rod:adjp:pasv:perf, зазначений adj:p:v_zna:ranim:adjp:pasv:perf, зазначений adj:p:v_mis:adjp:pasv:perf | зазначений 74564 зазна́чених | ok зазна́чених | 103 / 82,83 | зазначений — | clear | recorded |
| зазначеної | S | 1 · зазначений adj:f:v_rod:adjp:pasv:perf | зазначений 74564 зазна́ченої | ok зазна́ченої | 3,103 / — | зазначений — | clear | recorded |
| займенник | S | 2 · займенник noun:inanim:m:v_naz, займенник noun:inanim:m:v_zna | займенник 74715 займе́нник | ok займе́нник | 68 / 43,44,109,110 | займенник A2#4399 | clear | recorded |
| займенників | S | 1 · займенник noun:inanim:p:v_rod | займенник 74715 займе́нників | ok займе́нників | 68 / 10,39,41,43 | займенник A2#4399 | clear | recorded |
| зайнятий | L53 | 3 · зайнятий adj:m:v_naz:adjp:pasv:perf:compb, зайнятий adj:m:v_zna:rinanim:adjp:pasv:perf:compb, зайнятий adj:m:v_kly:adjp:pasv:perf:compb | зайнятий 74725 за́йнятий | ok за́йнятий | 4,103 / — | зайнятий A2#4397 | clear | recorded |
| заклад | L37 | 2 · заклад noun:inanim:m:v_naz, заклад noun:inanim:m:v_zna | заклад 75019 Закла́д, 75020 за́клад, 75021 закла́д | ambiguous за́клад закла́д → за́клад заклад Gender=Masc,Number=Sing,upos=NOUN ambiguous за́клад/закла́д · select за́клад (75020, institution) | 68 / — | заклад B1#4385 | clear | recorded |
| заклади | S | 4 · заклад noun:inanim:p:v_naz, заклад noun:inanim:p:v_zna, заклад noun:inanim:p:v_kly, закласти verb:perf:impr:s:2 | заклад 75019 no form, 75020 за́клади, 75021 закла́ди • закласти 75040 заклади́ | ambiguous за́клади закла́ди заклади́ | 68,116 / — | заклад B1#4385 • закласти — | clear | choice <!-- VERIFY --> |
| закупи | S | 4 · закуп noun:inanim:p:v_naz, закуп noun:inanim:p:v_zna, закуп noun:inanim:p:v_kly, закупити verb:perf:impr:s:2 | закуп 75695 за́купи • закупити 75702 закупи́ | ambiguous закупи́ за́купи → закуп Number=Plur,Case=Voc,upos=NOUN,Gender=Masc ok за́купи | 68,116 / — | закуп — • закупити — | clear | choice <!-- VERIFY --> |
| закінчення | S | 7 · закінчення noun:inanim:n:v_naz, закінчення noun:inanim:n:v_rod, закінчення noun:inanim:n:v_zna, закінчення noun:inanim:n:v_kly, закінчення noun:inanim:p:v_naz, закінчення noun:inanim:p:v_zna, закінчення noun:inanim:p:v_kly | закінчення 74999 закі́нчення | ok закі́нчення | 4,68 / 25,33,36,40 | закінчення A2#4390 | clear | recorded |
| закінченням | S | 2 · закінчення noun:inanim:n:v_oru, закінчення noun:inanim:p:v_dav | закінчення 74999 закі́нченням | ok закі́нченням | 4,68 / 14,35,40,66 | закінчення A2#4390 | clear | recorded |
| закінченнями | S | 1 · закінчення noun:inanim:p:v_oru | закінчення 74999 закі́нченнями | ok закі́нченнями | 4,68 / 35,66,68,86 | закінчення A2#4390 | clear | recorded |
| закінчити | L57 | 1 · закінчити verb:perf:inf | закінчити 75001 закі́нчи́ти | ok закі́нчи́ти | 118 / 57 | закінчити A1#4389 | clear | recorded |
| замовити | L39 S | 1 · замовити verb:perf:inf | замовити 76748 замо́вити | ok замо́вити | 118 / — | замовити A1#4344 | clear | recorded |
| замок | L42 | 5 · замок noun:inanim:m:v_naz:xp1, замок noun:inanim:m:v_zna:xp1, замок noun:inanim:m:v_naz:xp2, замок noun:inanim:m:v_zna:xp2, замокти verb:perf:past:m | замок 76791 За́мок, 76792 за́мок, 76793 замо́к • замокти 76803 замо́к | ambiguous за́мок замо́к → за́мок замок Gender=Masc,Number=Sing,upos=NOUN ambiguous за́мок/замо́к · select за́мок (76792, castle) | 68,115 / 55 | замок A2#4340 • замокти — | clear | recorded |
| заняття | L22 S | 7 · заняття noun:inanim:n:v_naz, заняття noun:inanim:n:v_rod, заняття noun:inanim:n:v_zna, заняття noun:inanim:n:v_kly, заняття noun:inanim:p:v_naz, заняття noun:inanim:p:v_zna, заняття noun:inanim:p:v_kly | заняття 77247 заня́ття, 77248 заняття́ | ambiguous заня́ття заняття́ → заня́ття заняття Gender=Neut,Number=Sing,upos=NOUN ambiguous заня́ття/заняття́ · select заняття́ (77248, a scheduled class or exercise) | 4,68 / 158 | заняття A1#4338 | clear | recorded |
| занять | S | 1 · заняття noun:inanim:p:v_rod | заняття 77247 заня́ть, 77248 заня́ть | ok заня́ть | 4,26,68 / 9 | заняття A1#4338 | clear | recorded |
| заперечити | S | 1 · заперечити verb:perf:inf | заперечити 77582 запере́чити | ok запере́чити | 118 / — | заперечити B1#4330 | clear | recorded |
| заперечні | S | 3 · заперечний adj:p:v_naz, заперечний adj:p:v_zna:rinanim, заперечний adj:p:v_kly | заперечний 77586 запере́чні | ok запере́чні | 103 / 114 | заперечний B2#4329 | clear | recorded |
| записатися | L53 | 1 · записатися verb:rev:perf:inf | записатися 77675 записа́тися | ok записа́тися | 4,118 / — | записатися B1#4324 | clear | recorded |
| запитання | L22 S | 7 · запитання noun:inanim:n:v_naz, запитання noun:inanim:n:v_rod, запитання noun:inanim:n:v_zna, запитання noun:inanim:n:v_kly, запитання noun:inanim:p:v_naz, запитання noun:inanim:p:v_zna, запитання noun:inanim:p:v_kly | запитання 77696 запита́ння | ok запита́ння | 4,68 / 25,41,156,158 | запитання A1#4318 | clear | recorded |
| запитати | L09 S | 1 · запитати verb:perf:inf | запитати 77698 запита́ти | ok запита́ти | 118 / — | запитати A1#4317 | clear | recorded |
| заповнити | S | 1 · заповнити verb:perf:inf | заповнити 77987 запо́внити | ok запо́внити | 118 / — | заповнити A2#4304 | clear | recorded |
| запропонованої | S | 1 · запропонований adj:f:v_rod:adjp:pasv:perf | запропонований 78266 запропоно́ваної | ok запропоно́ваної | 3,103 / — | запропонований B2#4301 | clear | recorded |
| запрошення | L58 | 7 · запрошення noun:inanim:n:v_naz, запрошення noun:inanim:n:v_rod, запрошення noun:inanim:n:v_zna, запрошення noun:inanim:n:v_kly, запрошення noun:inanim:p:v_naz, запрошення noun:inanim:p:v_zna, запрошення noun:inanim:p:v_kly | запрошення 78292 запро́шення | ok запро́шення | 4,68 / — | запрошення A2#4298 | clear | recorded |
| запрошувати | L60 | 1 · запрошувати verb:imperf:inf | запрошувати 78296 запро́шувати | ok запро́шувати | 118 / — | запрошувати A1#4297 | clear | recorded |
| запізнилися | S | 1 · запізнитися verb:rev:perf:past:p | запізнитися 77749 запізни́лися | ok запізни́лися | 4,115 / — | запізнитися A2#4315 | clear | recorded |
| запізнитися | L62 | 1 · запізнитися verb:rev:perf:inf | запізнитися 77749 запізни́тися | ok запізни́тися | 4,118 / — | запізнитися A2#4315 | clear | recorded |
| зараз | L13 | 2 · зараз adv:pron:dem, зараза noun:inanim:p:v_rod | зараз 78425 за́раз • зараза 78426 зара́з | ambiguous за́раз зара́з → за́раз зараз upos=ADV ok за́раз | 41,68,111 / 41,158,161,167 | зараз A1#4294 • зараза — | clear | recorded |
| зарядка | L44 | 1 · зарядка noun:inanim:f:v_naz | зарядка 78846 заря́дка | ok заря́дка | 4,68 / — | зарядка — | clear | recorded |
| засвідчує | S | 1 · засвідчувати verb:imperf:pres:s:3 | засвідчувати 78927 засві́дчує | ok засві́дчує | 4,115 / — | засвідчувати — | clear | recorded |
| засоби | L50 S | 3 · засіб noun:inanim:p:v_naz, засіб noun:inanim:p:v_zna, засіб noun:inanim:p:v_kly | засіб 79054 за́соби | ok за́соби | 68 / 47 | засіб B1#4284 | clear | recorded |
| застосування | S | 7 · застосування noun:inanim:n:v_naz, застосування noun:inanim:n:v_rod, застосування noun:inanim:n:v_zna, застосування noun:inanim:n:v_kly, застосування noun:inanim:p:v_naz, застосування noun:inanim:p:v_zna, застосування noun:inanim:p:v_kly | застосування 79718 застосува́ння | ok застосува́ння | 4,68 / — | застосування — | clear | recorded |
| зателефонувала | S | 1 · зателефонувати verb:perf:past:f | зателефонувати 80057 зателефонува́ла | ok зателефонува́ла | 115 / — | зателефонувати A2#4266 | clear | recorded |
| затримка | L40 | 1 · затримка noun:inanim:f:v_naz | затримка 80416 за́три́мка | ok за́три́мка | 68 / — | затримка — | clear | recorded |
| заходити | L62 | 2 · заходити verb:imperf:inf, заходити verb:perf:inf | заходити 81081 захо́дити, 81082 заходи́ти | ambiguous захо́дити заходи́ти → захо́дити заходити Aspect=Imp,upos=VERB ok захо́дити | 118 / — | заходити A2#4256 | clear | recorded |
| заходить | S | 4 · заходити verb:imperf:inf:short, заходити verb:imperf:pres:s:3, заходити verb:perf:inf:short, заходити verb:perf:futr:s:3 | заходити 81081 захо́дить, 81082 захо́дить | ok захо́дить | 26,115,118 / 158 | заходити A2#4256 | clear | recorded |
| зачинено | L27 S | 1 · зачинити verb:perf:impers | зачинити 81444 зачи́нено | ok зачи́нено | 115 / — | зачинити A2#4240 | clear | recorded |
| зачинити | L50 S | 1 · зачинити verb:perf:inf | зачинити 81444 зачини́ти | ok зачини́ти | 118 / — | зачинити A2#4240 | clear | recorded |
| зачинятися | L40 | 1 · зачинятися verb:rev:imperf:inf | зачинятися 81449 зачиня́тися | ok зачиня́тися | 4,118 / — | зачинятися B1#4237 | clear | recorded |
| зачиняються | L40 S | 1 · зачинятися verb:rev:imperf:pres:p:3 | зачинятися 81449 зачиня́ються | ok зачиня́ються | 4,26,115 / — | зачинятися B1#4237 | clear | recorded |
| звати | L07 S | 1 · звати verb:imperf:inf | звати 82753 зва́ти | ok зва́ти | 118 / — | звати A1#4208 | clear | recorded |
| звертаємо | S | 1 · звертати verb:imperf:pres:p:1 | звертати 82817 зверта́ємо | ok зверта́ємо | 4,115 / — | звертати B1#4203 | clear | recorded |
| звичаї | S | 4 · звичай noun:inanim:m:v_mis, звичай noun:inanim:p:v_naz, звичай noun:inanim:p:v_zna, звичай noun:inanim:p:v_kly | звичай 82971 зви́чаї | ok зви́чаї | 3,68 / 24 | звичай B1#4199 | clear | recorded |
| звуки | S | 6 · звук noun:inanim:p:v_naz:xp1, звук noun:inanim:p:v_zna:xp1, звук noun:inanim:p:v_kly:xp1, звук noun:inanim:p:v_naz:xp2, звук noun:inanim:p:v_zna:xp2, звук noun:inanim:p:v_kly:xp2 | звук 83386 зву́ки, 83387 зву́ки, 83388 no form | ok зву́ки | 68 / 3,9,21,23 | звук A2#4186 | clear | recorded |
| звуків | S | 2 · звук noun:inanim:p:v_rod:xp1, звук noun:inanim:p:v_rod:xp2 | звук 83386 зву́ків, 83387 зву́ків, 83388 no form | ok зву́ків | 68 / 23,25,26,29 | звук A2#4186 | clear | recorded |
| звідки | L13 S | 1 · звідки adv:pron:int:rel | звідки 83007 зві́дки | ok зві́дки | 41,112 / 158,161 | звідки A1#4194 | clear | recorded |
| здатність | S | 2 · здатність noun:inanim:f:v_naz, здатність noun:inanim:f:v_zna | здатність 84081 зда́тність | ok зда́тність | 26,68 / 32 | здатність — | clear | recorded |
| здебільшого | S | 1 · здебільшого adv | здебільшого 84118 здебі́льшого | ok здебі́льшого | 5,26,41 / 32,40,76,135 | здебільшого — | clear | recorded |
| здоров'я | L52 S | 4 · здоров'я noun:inanim:n:v_naz, здоров'я noun:inanim:n:v_rod, здоров'я noun:inanim:n:v_zna, здоров'я noun:inanim:n:v_kly | здоров'я 84445 здоро́в'я | ok здоро́в'я | 4,7,68 / 67,168 | здоров'я — | clear | recorded |
| зелена | L18 S | 2 · зелений adj:f:v_naz:compb, зелений adj:f:v_kly:compb | зелений 84682 зеле́на | ambiguous зеле́на → зеле́на зелений Case=Nom,Gender=Fem,Number=Sing,upos=ADJ ok зеле́на | 103 / 150,154,158 | зелений A1#4158 | clear | recorded |
| зелене | L18 S | 4 · зелений adj:n:v_naz:compb, зелений adj:n:v_zna:compb, зелений adj:n:v_kly:compb, зелень noun:inanim:f:v_kly | зелений 84682 зеле́не • зелень 84773 no form, 84774 зе́лене | ambiguous зеле́не зе́лене → зеле́не зелений Case=Nom,Gender=Neut,Number=Sing,upos=ADJ ok зеле́не | 68,103 / — | зелений A1#4158 • зелень B1#4156 | clear | recorded |
| зелений | L18 S | 3 · зелений adj:m:v_naz:compb, зелений adj:m:v_zna:rinanim:compb, зелений adj:m:v_kly:compb | зелений 84682 зеле́ний | ok зеле́ний | 103 / 9,24,44 | зелений A1#4158 | clear | recorded |
| зелену | L45 | 1 · зелений adj:f:v_zna:compb | зелений 84682 зеле́ну | ok зеле́ну | 103 / — | зелений A1#4158 | clear | recorded |
| зелені | L18 S | 9 · зелений adj:p:v_naz:compb, зелений adj:p:v_zna:rinanim:compb, зелений adj:p:v_kly:compb, зелені noun:anim:p:v_naz:ns, зелені noun:anim:p:v_zna:ns:rare, зелені noun:anim:p:v_kly:ns, зелень noun:inanim:f:v_rod, зелень noun:inanim:f:v_dav, зелень noun:inanim:f:v_mis | зелений 84682 зеле́ні • зелені not_found • зелень 84773 Зе́лені, 84774 зе́лені | ambiguous зеле́ні зе́лені → зеле́ні зелений Case=Nom,Number=Plur,upos=ADJ ok зеле́ні | 68,103 / 161 | зелений A1#4158 • зелені — • зелень B1#4156 | clear | recorded |
| зеленій | L45 | 3 · зелений adj:f:v_dav:compb, зелений adj:f:v_mis:compb, зеленіти verb:imperf:impr:s:2 | зелений 84682 зеле́ній • зеленіти 84702 зелені́й | ambiguous зеле́ній зелені́й → зеле́ній зелений Case=Dat,Gender=Fem,Number=Sing,upos=ADJ ok зеле́ній | 103,116 / — | зелений A1#4158 • зеленіти B2#4157 | clear | recorded |
| зима | L04 | 1 · зима noun:inanim:f:v_naz | зима 85224 Зима́, 85225 зима́ | ok зима́ | 68 / 155,167 | зима A1#4145 | clear | recorded |
| змогти | L57 | 1 · змогти verb:perf:inf | змогти 86532 змогти́, 86533 змогти́ | ok змогти́ | 5,118 / 44 | змогти A2#4103 | clear | recorded |
| зможу | L57 S | 1 · змогти verb:perf:futr:s:1 | змогти 86532 змо́жу, 86533 змо́жу | ok змо́жу | 115 / 158 | змогти A2#4103 | clear | recorded |
| зміст | S | 2 · зміст noun:inanim:m:v_naz, зміст noun:inanim:m:v_zna | зміст 86443 зміст | invalid_input | 68 / 40,44,82,158 | зміст B1#4107 | clear | recorded |
| змісту | S | 3 · зміст noun:inanim:m:v_rod, зміст noun:inanim:m:v_dav, зміст noun:inanim:m:v_mis | зміст 86443 змі́сту | ok змі́сту | 68 / 161,163,164 | зміст B1#4107 | clear | recorded |
| знайома | S | 4 · знайома noun:anim:f:v_naz, знайома noun:anim:f:v_kly, знайомий adj:f:v_naz:compb, знайомий adj:f:v_kly:compb | знайома not_found • знайомий 86708 знайо́ма | ok знайо́ма | 68,103 / — | знайома — • знайомий A2#4098,A2#4099 | clear | recorded |
| знайомий | L62 S | 5 · знайомий adj:m:v_naz:compb, знайомий adj:m:v_zna:rinanim:compb, знайомий adj:m:v_kly:compb, знайомий noun:anim:m:v_naz, знайомий noun:anim:m:v_kly | знайомий 86708 знайо́мий | ok знайо́мий | 68,103 / 164 | знайомий A2#4098,A2#4099 | clear | recorded |
| знайомих | S | 6 · знайомий adj:p:v_rod:compb, знайомий adj:p:v_zna:ranim:compb, знайомий adj:p:v_mis:compb, знайомий noun:anim:p:v_rod, знайомий noun:anim:p:v_zna, знайомий noun:anim:p:v_mis | знайомий 86708 знайо́мих | ok знайо́мих | 68,103 / — | знайомий A2#4098,A2#4099 | clear | recorded |
| знайомі | S | 6 · знайомий adj:p:v_naz:compb, знайомий adj:p:v_zna:rinanim:compb, знайомий adj:p:v_kly:compb, знайомий noun:anim:p:v_naz, знайомий noun:anim:p:v_zna:rare, знайомий noun:anim:p:v_kly | знайомий 86708 знайо́мі | ok знайо́мі | 68,103 / 164 | знайомий A2#4098,A2#4099 | clear | recorded |
| знайти | L45 | 1 · знайти verb:perf:inf | знайти 86717 знайти́ | ok знайти́ | 118 / — | знайти A1#4094 | clear | recorded |
| знак | S | 4 · знак noun:inanim:m:v_naz:xp1, знак noun:inanim:m:v_zna:xp1, знак noun:inanim:m:v_naz:xp2, знак noun:inanim:m:v_zna:xp2 | знак 86719 знак, 86720 знак | invalid_input | 68 / 45,53,57,63 | знак A2#4093 | clear | recorded |
| знання | S | 7 · знання noun:inanim:n:v_naz, знання noun:inanim:n:v_rod, знання noun:inanim:n:v_zna, знання noun:inanim:n:v_kly, знання noun:inanim:p:v_naz, знання noun:inanim:p:v_zna, знання noun:inanim:p:v_kly | знання 86759 знання́ | ok знання́ | 4,68 / 30 | знання B1#4091 | clear | recorded |
| знаходити | S | 1 · знаходити verb:imperf:inf | знаходити 86796 знахо́дити | ok знахо́дити | 118 / — | знаходити A2#4088 | clear | recorded |
| знахідний | S | 3 · знахідний adj:m:v_naz, знахідний adj:m:v_zna:rinanim, знахідний adj:m:v_kly | знахідний 86794 знахі́дний | ok знахі́дний | 103 / 71,78,84,91 | знахідний A2#4089 | clear | recorded |
| знахідного | S | 3 · знахідний adj:m:v_rod, знахідний adj:m:v_zna:ranim, знахідний adj:n:v_rod | знахідний 86794 знахі́дного | ok знахі́дного | 5,103 / 95 | знахідний A2#4089 | clear | recorded |
| значення | S | 7 · значення noun:inanim:n:v_naz, значення noun:inanim:n:v_rod, значення noun:inanim:n:v_zna, значення noun:inanim:n:v_kly, значення noun:inanim:p:v_naz, значення noun:inanim:p:v_zna, значення noun:inanim:p:v_kly | значення 86808 зна́чення, 86809 зна́чення | ok зна́чення | 4,68 / 9,11,23,34 | значення B1#4087 | clear | recorded |
| зображення | S | 7 · зображення noun:inanim:n:v_naz, зображення noun:inanim:n:v_rod, зображення noun:inanim:n:v_zna, зображення noun:inanim:n:v_kly, зображення noun:inanim:p:v_naz, зображення noun:inanim:p:v_zna, зображення noun:inanim:p:v_kly | зображення 87303 зобра́ження | ok зобра́ження | 4,68 / — | зображення B1#4071 | clear | recorded |
| зовнішність | S | 2 · зовнішність noun:inanim:f:v_naz, зовнішність noun:inanim:f:v_zna | зовнішність 87321 зо́внішність | ok зо́внішність | 26,68 / — | зовнішність B1#4069 | clear | recorded |
| зокрема | S | 1 · зокрема adv | зокрема 87439 зокре́ма́ | ok зокре́ма́ | 41 / 23,35,44,47 | зокрема B1#4067 | clear | recorded |
| зошит | L10 S | 2 · зошит noun:inanim:m:v_naz, зошит noun:inanim:m:v_zna | зошит 87918 зо́шит | ok зо́шит | 68 / 158 | зошит A1#4059 | clear | recorded |
| зразка | S | 1 · зразок noun:inanim:m:v_rod | зразок 87977 зразка́ | ok зразка́ | 68 / 40,41,86 | зразок A2#4055 | clear | recorded |
| зразок | L31 | 2 · зразок noun:inanim:m:v_naz, зразок noun:inanim:m:v_zna | зразок 87977 зразо́к | ok зразо́к | 68 / 9,32,41,53 | зразок A2#4055 | clear | recorded |
| зробити | S | 1 · зробити verb:perf:inf | зробити 88166 зроби́ти | ok зроби́ти | 118 / 158,160 | зробити A1#4049 | clear | recorded |
| зрозуміти | S | 1 · зрозуміти verb:perf:inf | зрозуміти 88190 зрозумі́ти | ok зрозумі́ти | 118 / — | зрозуміти A1#4045 | clear | recorded |
| зручний | L45 | 3 · зручний adj:m:v_naz:compb, зручний adj:m:v_zna:rinanim:compb, зручний adj:m:v_kly:compb | зручний 88269 зру́чний | ok зру́чний | 103 / 104 | зручний A2#4041 | clear | recorded |
| зручно | L53 | 1 · зручно adv:compb:predic | зручно 88272 зру́чно | ok зру́чно | 41 / — | зручно A2#4038 | clear | recorded |
| зрідка | L29 | 1 · зрідка adv | зрідка 88130 зрі́дка | ok зрі́дка | 41 / 9,31,32,34 | зрідка B2#4052 | clear | recorded |
| зубна | L50 S | 2 · зубний adj:f:v_naz, зубний adj:f:v_kly | зубний 88473 зубна́ | ok зубна́ | 103 / — | зубний A2#4036 | clear | recorded |
| зубний | L50 | 3 · зубний adj:m:v_naz, зубний adj:m:v_zna:rinanim, зубний adj:m:v_kly | зубний 88473 зубни́й | ok зубни́й | 103 / — | зубний A2#4036 | clear | recorded |
| зупинено | L40 S | 1 · зупинити verb:perf:impers | зупинити 88620 зупи́нено | ok зупи́нено | 115 / — | зупинити B1#4034 | clear | recorded |
| зупинити | L40 | 1 · зупинити verb:perf:inf | зупинити 88620 зупини́ти | ok зупини́ти | 118 / — | зупинити B1#4034 | clear | recorded |
| зупинка | L38 | 1 · зупинка noun:inanim:f:v_naz | зупинка 88622 зупи́нка | ok зупи́нка | 68 / — | зупинка A1#4032 | clear | recorded |
| зустріч | L27 | 2 · зустріч noun:inanim:f:v_naz, зустріч noun:inanim:f:v_zna | зустріч 88648 зу́стріч | ok зу́стріч | 68 / 167 | зустріч A1#4025 | clear | recorded |
| зустрічати | L62 | 1 · зустрічати verb:imperf:inf | зустрічати 88651 зустріча́ти | ok зустріча́ти | 118 / — | зустрічати A2#4024 | clear | recorded |
| зустрічатися | L62 | 1 · зустрічатися verb:rev:imperf:inf | зустрічатися 88652 зустріча́тися | ok зустріча́тися | 4,118 / — | зустрічатися A2#4023 | clear | recorded |
| зустрічаємося | L62 | 1 · зустрічатися verb:rev:imperf:pres:p:1 | зустрічатися 88652 зустріча́ємося | ok зустріча́ємося | 4,115 / — | зустрічатися A2#4023 | clear | recorded |
| зустрічі | L27 S | 6 · зустріч noun:inanim:f:v_rod, зустріч noun:inanim:f:v_dav, зустріч noun:inanim:f:v_mis, зустріч noun:inanim:p:v_naz, зустріч noun:inanim:p:v_zna, зустріч noun:inanim:p:v_kly | зустріч 88648 зу́стрічі | ok зу́стрічі | 68 / — | зустріч A1#4025 | clear | recorded |
| зі | L13 S | 1 · зі prep | зі 85307 зі | invalid_input | 25,42 / 9,14,25,27 | зі — | clear | recorded |
| и | L02 S | 0 · 0 | и not_found | invalid_input | 45 / 1,2,10,11 | и — | hit | symbol or fragment |
| ие | S | 0 · 0 | ие not_found | pending | 63 / — | ие — | hit | symbol or fragment |
| ий | S | 0 · 0 | ий not_found | invalid_input | 63 / 19,26,27,29 | ий — | hit | symbol or fragment |
| й | L04 S | 2 · й conj:coord, й part | й 91425 й, 91426 й | invalid_input | 24,43,44 / 1,3,4,8 | й — | clear | recorded |
| йдемо | L38 S | 1 · йти verb:imperf:pres:p:1 | йти 91582 йдемо́ | ok йдемо́ | 115 / — | йти — | clear | recorded |
| його | L11 S | 31 · він noun:unanim:m:v_rod:pron:pers:3, він noun:unanim:m:v_zna:pron:pers:3, воно noun:unanim:n:v_rod:pron:pers:3, воно noun:unanim:n:v_zna:pron:pers:3, йога noun:inanim:f:v_kly, його adj:m:v_naz:nv:pron:pos, його adj:m:v_rod:nv:pron:pos, його adj:m:v_dav:nv:pron:pos, його adj:m:v_zna:ranim:nv:pron:pos, його adj:m:v_zna:rinanim:nv:pron:pos, його adj:m:v_oru:nv:pron:pos, його adj:m:v_mis:nv:pron:pos, його adj:f:v_naz:nv:pron:pos, його adj:f:v_rod:nv:pron:pos, його adj:f:v_dav:nv:pron:pos, його adj:f:v_zna:nv:pron:pos, його adj:f:v_oru:nv:pron:pos, його adj:f:v_mis:nv:pron:pos, його adj:n:v_naz:nv:pron:pos, його adj:n:v_rod:nv:pron:pos, його adj:n:v_dav:nv:pron:pos, його adj:n:v_zna:nv:pron:pos, його adj:n:v_oru:nv:pron:pos, його adj:n:v_mis:nv:pron:pos, його adj:p:v_naz:nv:pron:pos, його adj:p:v_rod:nv:pron:pos, його adj:p:v_dav:nv:pron:pos, його adj:p:v_zna:ranim:nv:pron:pos, його adj:p:v_zna:rinanim:nv:pron:pos, його adj:p:v_oru:nv:pron:pos, його adj:p:v_mis:nv:pron:pos | він 43617 parse_error • воно 46532 parse_error • йога 91453 йо́го • його 245217 його | ambiguous його́ йо́го → його він Case=Acc,Number=Sing,Person=3 ok його́ · select його́ (§108, third person in a name frame) | 5,68,108,110 / 4,8,25,27 | він A1#5223 • воно A1#5137 • йога A2#3939 • його A1#3938 | clear | recorded |
| йти | L38 S | 1 · йти verb:imperf:inf | йти 91582 йти | invalid_input | 118 / 41 | йти — | clear | recorded |
| к | L01 | 0 · 0 | к not_found | invalid_input | 45 / 7,9,12,14 | к — | hit | symbol or fragment |
| кава | L23 | 1 · кава noun:inanim:f:v_naz | кава 91699 ка́ва, 91700 ка́ва, 91701 ка́ва | ok ка́ва | 68 / — | кава A1#3931 | clear | recorded |
| каву | L23 S | 1 · кава noun:inanim:f:v_zna | кава 91699 ка́ву, 91700 ка́ву, 91701 ка́ву | ok ка́ву | 68 / — | кава A1#3931 | clear | recorded |
| какао | L23 | 10 · какао noun:inanim:n:v_naz:alt, какао noun:inanim:n:v_zna:alt, какао noun:inanim:n:v_kly:alt, какао noun:inanim:n:v_naz:nv, какао noun:inanim:n:v_rod:nv, какао noun:inanim:n:v_dav:nv, какао noun:inanim:n:v_zna:nv, какао noun:inanim:n:v_oru:nv, какао noun:inanim:n:v_mis:nv, какао noun:inanim:n:v_kly:nv | какао 92136 кака́о | ok кака́о | 68 / 140 | какао A1#3918 | clear | recorded |
| календар | L27 | 2 · календар noun:inanim:m:v_naz, календар noun:inanim:m:v_zna | календар 92281 календа́р | ok календа́р | 68 / 62,67 | календар A2#3916 | clear | recorded |
| канадець | L14 | 1 · канадець noun:anim:m:v_naz | канадець 92926 кана́дець | ok кана́дець | 26,68 / — | канадець — | clear | recorded |
| канадка | L14 | 1 · канадка noun:anim:f:v_naz | канадка 92930 кана́дка | ok кана́дка | 68 / — | канадка — | clear | recorded |
| канцелярські | S | 3 · канцелярський adj:p:v_naz, канцелярський adj:p:v_zna:rinanim, канцелярський adj:p:v_kly | канцелярський 93182 канцеля́рські | ok канцеля́рські | 4,26,103 / — | канцелярський — | clear | recorded |
| канцтовари | L50 | 3 · канцтовари noun:inanim:p:v_naz:ns, канцтовари noun:inanim:p:v_zna:ns, канцтовари noun:inanim:p:v_kly:ns | канцтовари 93198 канцтова́ри | ok канцтова́ри | 68 / — | канцтовари A2#3895 | clear | recorded |
| капелюх | L43 | 2 · капелюх noun:inanim:m:v_naz, капелюх noun:inanim:m:v_zna | капелюх 93264 Капелю́х, 93265 капелю́х | ok капелю́х | 4,68 / — | капелюх A2#3893 | clear | recorded |
| картина | L20 | 1 · картина noun:inanim:f:v_naz | картина 94284 карти́на | ok карти́на | 68 / 55,158 | картина A1#3878 | clear | recorded |
| картини | L20 | 4 · картина noun:inanim:f:v_rod, картина noun:inanim:p:v_naz, картина noun:inanim:p:v_zna, картина noun:inanim:p:v_kly | картина 94284 карти́ни | ok карти́ни | 68 / — | картина A1#3878 | clear | recorded |
| картка | L49 | 1 · картка noun:inanim:f:v_naz | картка 94293 ка́ртка | ok ка́ртка | 68 / — | картка A1#3876 | clear | recorded |
| карткою | L49 | 1 · картка noun:inanim:f:v_oru | картка 94293 ка́рткою | ok ка́рткою | 4,68 / — | картка A1#3876 | clear | recorded |
| картопля | L47 | 1 · картопля noun:inanim:f:v_naz | картопля 94346 карто́пля | ok карто́пля | 4,68 / 59,159 | картопля A1#3874 | clear | recorded |
| каса | L49 | 1 · каса noun:inanim:f:v_naz | каса 94429 ка́са | ok ка́са | 68 / — | каса A1#3871 | clear | recorded |
| каталог | S | 2 · каталог noun:inanim:m:v_naz, каталог noun:inanim:m:v_zna | каталог 94590 катало́г | ok катало́г | 5,68 / — | каталог — | clear | recorded |
| каталогу | S | 4 · каталог noun:inanim:m:v_rod, каталог noun:inanim:m:v_dav, каталог noun:inanim:m:v_mis, каталог noun:inanim:m:v_kly | каталог 94590 катало́гу | ok катало́гу | 5,68 / — | каталог — | clear | recorded |
| каталозі | S | 1 · каталог noun:inanim:m:v_mis | каталог 94590 катало́зі | ok катало́зі | 68 / — | каталог — | clear | recorded |
| кафе | L23 S | 14 · кафе noun:inanim:n:v_naz:nv, кафе noun:inanim:n:v_rod:nv, кафе noun:inanim:n:v_dav:nv, кафе noun:inanim:n:v_zna:nv, кафе noun:inanim:n:v_oru:nv, кафе noun:inanim:n:v_mis:nv, кафе noun:inanim:n:v_kly:nv, кафе noun:inanim:p:v_naz:nv, кафе noun:inanim:p:v_rod:nv, кафе noun:inanim:p:v_dav:nv, кафе noun:inanim:p:v_zna:nv, кафе noun:inanim:p:v_oru:nv, кафе noun:inanim:p:v_mis:nv, кафе noun:inanim:p:v_kly:nv | кафе 94844 кафе́ | ok кафе́ | 68 / 140 | кафе A1#3864 | clear | recorded |
| каша | L24 | 1 · каша noun:inanim:f:v_naz | каша 94994 ка́ша | ok ка́ша | 68 / 67 | каша A2#3859 | clear | recorded |
| кашу | L24 | 1 · каша noun:inanim:f:v_zna | каша 94994 ка́шу | ok ка́шу | 68 / — | каша A2#3859 | clear | recorded |
| квартира | L19 S | 1 · квартира noun:inanim:f:v_naz | квартира 95253 кварти́ра | ok кварти́ра | 68 / 62 | квартира A1#3849 | clear | recorded |
| квартири | S | 4 · квартира noun:inanim:f:v_rod, квартира noun:inanim:p:v_naz, квартира noun:inanim:p:v_zna, квартира noun:inanim:p:v_kly | квартира 95253 кварти́ри | ok кварти́ри | 68 / — | квартира A1#3849 | clear | recorded |
| квитки | L40 S | 3 · квиток noun:inanim:p:v_naz, квиток noun:inanim:p:v_zna, квиток noun:inanim:p:v_kly | квиток 95386 квитки́ | ok квитки́ | 68 / — | квиток A1#3843 | clear | recorded |
| квитку | S | 3 · квиток noun:inanim:m:v_dav, квиток noun:inanim:m:v_mis, квиток noun:inanim:m:v_kly | квиток 95386 квитку́ | ok квитку́ | 68 / — | квиток A1#3843 | clear | recorded |
| квиток | L40 | 2 · квиток noun:inanim:m:v_naz, квиток noun:inanim:m:v_zna | квиток 95386 квито́к | ok квито́к | 68 / — | квиток A1#3843 | clear | recorded |
| квітень | L28 | 2 · квітень noun:inanim:m:v_naz, квітень noun:inanim:m:v_zna | квітень 95420 кві́тень | ok кві́тень | 26,68 / — | квітень A1#3842 | clear | recorded |
| квітка | L55 S | 1 · квітка noun:inanim:f:v_naz | квітка 95430 Кві́тка, 95431 кві́тка | ok кві́тка | 68 / 12,158 | квітка A2#3840 | clear | recorded |
| квітні | L28 | 7 · квітень noun:inanim:m:v_mis, квітень noun:inanim:p:v_naz, квітень noun:inanim:p:v_zna, квітень noun:inanim:p:v_kly, квітний adj:p:v_naz, квітний adj:p:v_zna:rinanim, квітний adj:p:v_kly | квітень 95420 кві́тні • квітний 95452 квітні́ | ambiguous кві́тні квітні́ → кві́тні квітень Case=Nom,Gender=Masc,Number=Plur,upos=NOUN ok кві́тні | 68,103 / 161 | квітень A1#3842 • квітний — | clear | recorded |
| Києва | L13 S | 1 · Київ noun:inanim:m:v_rod:prop:geo | Київ 13603 Ки́єва | ok Ки́єва | 4,50,68,152 / 9,36,54,82 | Київ — | clear | recorded |
| Києві | L13 S | 3 · Київ noun:inanim:m:v_mis:prop:geo, Кий noun:anim:m:v_dav:prop:fname, Кий noun:anim:m:v_mis:prop:fname | Київ 13603 Ки́єві • Кий 96047 Ки́єві, 96048 ки́єві | ok Ки́єві | 4,49,50,68,152 / 23,54,152 | Київ — • Кий — | clear | recorded |
| Київ | L13 S | 2 · Київ noun:inanim:m:v_naz:prop:geo, Київ noun:inanim:m:v_zna:prop:geo | Київ 13603 Ки́їв | ambiguous Ки́їв Киї́в → Ки́їв київ Gender=Masc,Number=Sing,upos=PROPN ok Ки́їв | 3,50,68,152 / 9,25,35,37 | Київ — | clear | recorded |
| київський | S | 3 · київський adj:m:v_naz, київський adj:m:v_zna:rinanim, київський adj:m:v_kly | київський 96043 ки́ївський | ok ки́ївський | 3,26,103 / 53,54 | київський — | clear | recorded |
| кладеш | L44 | 1 · класти verb:imperf:pres:s:2 | класти 97406 кладе́ш | ok кладе́ш | 115 / — | класти A2#3780 | clear | recorded |
| кладу | S | 2 · клада noun:inanim:f:v_zna, класти verb:imperf:pres:s:1 | клада not_found • класти 97406 кладу́ | ambiguous кладу́ → класти Aspect=Imp,Number=Sing,Person=1,Tense=Pres,VerbForm=Fin,upos=VERB ok кладу́ | 68,115 / — | клада — • класти A2#3780 | clear | recorded |
| клас | L20 | 2 · клас noun:inanim:m:v_naz, клас noun:inanim:m:v_zna | клас 97373 клас | invalid_input | 68 / 35,121 | клас A1#3785 | clear | recorded |
| класти | L44 | 1 · класти verb:imperf:inf | класти 97406 кла́сти | ok кла́сти | 118 / — | класти A2#3780 | clear | recorded |
| кличний | S | 3 · кличний adj:m:v_naz, кличний adj:m:v_zna:rinanim, кличний adj:m:v_kly | кличний 97696 кли́чний | ok кли́чний | 103 / 74,81,87,94 | кличний A2#3775 | clear | recorded |
| кличного | S | 3 · кличний adj:m:v_rod, кличний adj:m:v_zna:ranim, кличний adj:n:v_rod | кличний 97696 кли́чного | ok кли́чного | 5,103 / 74,87 | кличний A2#3775 | clear | recorded |
| ключ | L44 | 2 · ключ noun:inanim:m:v_naz, ключ noun:inanim:m:v_zna | ключ 3 ключ, 98008 ключ | invalid_input | 4,68 / — | ключ A2#3768 | clear | recorded |
| клієнт | S | 1 · клієнт noun:anim:m:v_naz | клієнт 97717 кліє́нт | ok кліє́нт | 4,68 / 129,130 | клієнт A1#3774 | clear | recorded |
| клієнтка | S | 1 · клієнтка noun:anim:f:v_naz | клієнтка 97720 кліє́нтка | ok кліє́нтка | 4,68 / — | клієнтка A1#3773 | clear | recorded |
| книга | L10 S | 1 · книга noun:inanim:f:v_naz | книга 85317 кни́га | ok кни́га | 5,68 / 62,161 | книга A2#3767 | clear | recorded |
| книжка | L44 | 1 · книжка noun:inanim:f:v_naz | книжка 98158 кни́жка | ok кни́жка | 68 / — | книжка A1#3764 | clear | recorded |
| книжку | L44 S | 1 · книжка noun:inanim:f:v_zna | книжка 98158 кни́жку | ok кни́жку | 68 / 25,41,71 | книжка A1#3764 | clear | recorded |
| Коваль | L09 | 8 · Коваль noun:anim:m:v_naz:prop:lname, Коваль noun:anim:f:v_naz:nv:prop:lname, Коваль noun:anim:f:v_rod:nv:prop:lname, Коваль noun:anim:f:v_dav:nv:prop:lname, Коваль noun:anim:f:v_zna:nv:prop:lname, Коваль noun:anim:f:v_oru:nv:prop:lname, Коваль noun:anim:f:v_mis:nv:prop:lname, Коваль noun:anim:f:v_kly:nv:prop:lname | Коваль 98433 Кова́ль, 98434 кова́ль | ok Кова́ль | 26,49,68 / 23,32,87 | Коваль C1#3754 | clear | recorded |
| кого | L43 | 2 · хто noun:anim:m:v_rod:pron:int:rel, хто noun:anim:m:v_zna:pron:int:rel | хто 13597 parse_error • §112 | ok кого́ | 5,112 / 39,44,45,112 | хто A1#312 | clear | recorded |
| код | L16 | 3 · код noun:inanim:m:v_naz, код noun:inanim:m:v_zna, кода noun:inanim:p:v_rod | код 98673 код • кода 98674 код | invalid_input | 68 / 35 | код B1#3748 • кода — | clear | recorded |
| колега | L15 S | 2 · колега noun:anim:m:v_naz, колега noun:anim:f:v_naz | колега 99236 коле́га | ok коле́га | 5,68 / — | колега A1#3738 | clear | recorded |
| коли | L25 S | 7 · кіл noun:inanim:p:v_naz, кіл noun:inanim:p:v_zna, кіл noun:inanim:p:v_kly, кола noun:inanim:f:v_rod, коли adv:pron:int:rel, коли conj:subord, колоти verb:imperf:impr:s:2 | кіл 96620 коли́ • кола 99185 Ко́ли, 99186 ко́ли • коли 99308 коли́, 99309 коли́ • колоти 99693 коли́ | ambiguous коли́ ко́ли → коли́ кіл Case=Nom,Gender=Masc,Number=Plur,upos=NOUN ok коли́ | 41,43,68,112,116 / 7,9,11,26 | кіл — • кола — • коли A1#3730,A1#3731 • колоти — | clear | recorded |
| колір | L18 | 2 · колір noun:inanim:m:v_naz, колір noun:inanim:m:v_zna | колір 99420 ко́лір | ok ко́лір | 68 / 9 | колір A1#3723 | clear | recorded |
| колія | L40 | 3 · колій noun:anim:m:v_rod:arch, колій noun:anim:m:v_zna:arch, колія noun:inanim:f:v_naz | колій 99383 колія́, 99384 колія́ • колія 99445 ко́лія | ambiguous колія́ ко́лія → ко́лія колія Gender=Fem,Number=Sing,upos=NOUN ok ко́лія | 4,68 / 162 | колій — • колія A2#3722 | clear | recorded |
| комп'ютер | L44 | 2 · комп'ютер noun:inanim:m:v_naz, комп'ютер noun:inanim:m:v_zna | комп'ютер 100382 комп'ю́тер | ok комп'ю́тер | 4,7,68 / 138,168 | комп'ютер — | clear | recorded |
| компетентності | S | 6 · компетентність noun:inanim:f:v_rod, компетентність noun:inanim:f:v_dav, компетентність noun:inanim:f:v_mis, компетентність noun:inanim:p:v_naz, компетентність noun:inanim:p:v_zna, компетентність noun:inanim:p:v_kly | компетентність 100272 компете́нтності | ok компете́нтності | 68 / — | компетентність — | clear | recorded |
| комунікативних | S | 3 · комунікативний adj:p:v_rod, комунікативний adj:p:v_zna:ranim, комунікативний adj:p:v_mis | комунікативний 100435 комунікати́вних | ok комунікати́вних | 103 / — | комунікативний B2#3691 | clear | recorded |
| комунікативно | S | 1 · комунікативно adv | комунікативно 100436 комунікати́вно | ok комунікати́вно | 41 / — | комунікативно — | clear | recorded |
| комунікативні | S | 3 · комунікативний adj:p:v_naz, комунікативний adj:p:v_zna:rinanim, комунікативний adj:p:v_kly | комунікативний 100435 комунікати́вні | ok комунікати́вні | 103 / — | комунікативний B2#3691 | clear | recorded |
| конверт | L35 S | 2 · конверт noun:inanim:m:v_naz, конверт noun:inanim:m:v_zna | конверт 100513 конве́рт | ok конве́рт | 68 / — | конверт A2#3685 | clear | recorded |
| конкретними | S | 1 · конкретний adj:p:v_oru:compb | конкретний 100702 конкре́тними | ok конкре́тними | 103 / — | конкретний B1#3679 | clear | recorded |
| контакт | L16 S | 2 · контакт noun:inanim:m:v_naz, контакт noun:inanim:m:v_zna | контакт 101021 конта́кт | ok конта́кт | 68 / — | контакт A2#3667 | clear | recorded |
| контроль | L41 S | 2 · контроль noun:inanim:m:v_naz, контроль noun:inanim:m:v_zna | контроль 101184 контро́ль | ok контро́ль | 26,68 / — | контроль — | clear | recorded |
| кордон | L41 | 2 · кордон noun:inanim:m:v_naz, кордон noun:inanim:m:v_zna | кордон 101777 Кордо́н, 101778 Кордо́н, 101779 кордо́н | ok кордо́н | 68 / 41 | кордон A2#3648 | clear | recorded |
| кордону | S | 3 · кордон noun:inanim:m:v_rod, кордон noun:inanim:m:v_dav, кордон noun:inanim:m:v_mis | кордон 101777 Кордо́ну, 101778 Кордо́ну, 101779 кордо́ну | ok кордо́ну | 68 / 41 | кордон A2#3648 | clear | recorded |
| коричневий | L21 | 3 · коричневий adj:m:v_naz, коричневий adj:m:v_zna:rinanim, коричневий adj:m:v_kly | коричневий 101985 кори́чневий | ok кори́чневий | 103 / — | коричневий A1#3638 | clear | recorded |
| коротка | S | 2 · короткий adj:f:v_naz:compb, короткий adj:f:v_kly:compb | короткий 102342 коро́тка | ok коро́тка | 103 / — | короткий A1#3627 | clear | recorded |
| короткий | L33 | 3 · короткий adj:m:v_naz:compb, короткий adj:m:v_zna:rinanim:compb, короткий adj:m:v_kly:compb | короткий 102342 коро́ткий | ok коро́ткий | 103 / — | короткий A1#3627 | clear | recorded |
| короткими | S | 1 · короткий adj:p:v_oru:compb | короткий 102342 коро́ткими | ok коро́ткими | 103 / — | короткий A1#3627 | clear | recorded |
| коротких | S | 3 · короткий adj:p:v_rod:compb, короткий adj:p:v_zna:ranim:compb, короткий adj:p:v_mis:compb | короткий 102342 коро́тких | ok коро́тких | 103 / 23 | короткий A1#3627 | clear | recorded |
| коротко | S | 1 · коротко adv:compb | коротко 102345 ко́ротко | ok ко́ротко | 41 / 158 | коротко A2#3626 | clear | recorded |
| короткого | S | 3 · короткий adj:m:v_rod:compb, короткий adj:m:v_zna:ranim:compb, короткий adj:n:v_rod:compb | короткий 102342 коро́ткого | ok коро́ткого | 5,103 / 41 | короткий A1#3627 | clear | recorded |
| короткі | S | 3 · короткий adj:p:v_naz:compb, короткий adj:p:v_zna:rinanim:compb, короткий adj:p:v_kly:compb | короткий 102342 коро́ткі | ok коро́ткі | 103 / 101 | короткий A1#3627 | clear | recorded |
| корпус | L35 | 4 · корпус noun:inanim:m:v_naz:xp1, корпус noun:inanim:m:v_zna:xp1, корпус noun:inanim:m:v_naz:xp2, корпус noun:inanim:m:v_zna:xp2 | корпус 102426 ко́рпус, 102427 ко́рпус, 102428 ко́рпус | ok ко́рпус | 68 / 35 | корпус — | clear | recorded |
| корпусу | S | 5 · корпус noun:inanim:m:v_dav:xp1, корпус noun:inanim:m:v_mis:xp1, корпус noun:inanim:m:v_rod:xp2, корпус noun:inanim:m:v_dav:xp2, корпус noun:inanim:m:v_mis:xp2 | корпус 102426 ко́рпусу, 102427 ко́рпусу, 102428 ко́рпусу | ok ко́рпусу | 68 / 82 | корпус — | clear | recorded |
| костюм | L45 S | 2 · костюм noun:inanim:m:v_naz, костюм noun:inanim:m:v_zna | костюм 102954 костю́м | ok костю́м | 4,68 / — | костюм A1#3617 | clear | recorded |
| котра | L26 S | 1 · котрий adj:f:v_naz:pron:int:rel | котрий 103161 котра́ | ok котра́ | 112 / — | котрий A1#3613 | clear | recorded |
| котрий | L26 | 2 · котрий adj:m:v_naz:pron:int:rel, котрий adj:m:v_zna:rinanim:pron:int:rel | котрий 103161 котри́й | ok котри́й | 112 / 112,155 | котрий A1#3613 | clear | recorded |
| котрій | L26 | 2 · котрий adj:f:v_dav:pron:int:rel, котрий adj:f:v_mis:pron:int:rel | котрий 103161 котрі́й | ok котрі́й | 112 / — | котрий A1#3613 | clear | recorded |
| коштувати | L49 | 1 · коштувати verb:imperf:inf | коштувати 103450 ко́штува́ти | ok ко́штува́ти | 118 / — | коштувати A1#3603 | clear | recorded |
| коштують | L48 | 1 · коштувати verb:imperf:pres:p:3 | коштувати 103450 ко́шту́ють | ok ко́шту́ють | 4,26,115 / — | коштувати A1#3603 | clear | recorded |
| коштує | L47 | 1 · коштувати verb:imperf:pres:s:3 | коштувати 103450 ко́шту́є | ok ко́шту́є | 4,115 / 161 | коштувати A1#3603 | clear | recorded |
| край | L43 S | 4 · край noun:inanim:m:v_naz:predic, край noun:inanim:m:v_zna, край prep, краяти verb:imperf:impr:s:2 | край 103541 край, 103542 край, 103543 край • краяти 103955 край | invalid_input | 42,68,116 / 41,50,66,67 | край B1#3594 • краяти — | clear | recorded |
| краще | L47 S | 7 · краще adv:compc:predic, краще noun:inanim:n:v_naz, краще noun:inanim:n:v_zna, краще noun:inanim:n:v_kly, кращий adj:n:v_naz:compc, кращий adj:n:v_zna:compc, кращий adj:n:v_kly:compc | краще 103947 кра́ще • кращий 103950 кра́ще | ok кра́ще | 41,68,103 / 43,159 | краще A2#3585 • кращий A2#3584 | clear | recorded |
| краю | S | 5 · край noun:inanim:m:v_rod, край noun:inanim:m:v_dav, край noun:inanim:m:v_mis, край noun:inanim:m:v_kly, краяти verb:imperf:pres:s:1 | край 103541 кра́ю/краю́, 103542 кра́ю, 103543 no form • краяти 103955 кра́ю | ambiguous кра́ю краю́ → край Case=Loc,Gender=Masc,Number=Sing,upos=NOUN ok краю́ | 4,68,115 / 41,82,83,86 | край B1#3594 • краяти — | clear | choice <!-- VERIFY --> |
| краї | S | 4 · край noun:inanim:m:v_mis, край noun:inanim:p:v_naz, край noun:inanim:p:v_zna, край noun:inanim:p:v_kly | край 103541 краї́/кра́ї, 103542 краї́/кра́ї, 103543 no form | ambiguous краї́ кра́ї → край Case=Loc,Gender=Masc,Number=Sing,upos=NOUN ok кра́ї | 3,68 / 86 | край B1#3594 | clear | choice <!-- VERIFY --> |
| країна | L13 S | 1 · країна noun:inanim:f:v_naz | країна 103536 краї́на | ok краї́на | 3,68 / 3,82,161 | країна A1#3596 | clear | recorded |
| країну | S | 1 · країна noun:inanim:f:v_zna | країна 103536 краї́ну | ok краї́ну | 3,68 / — | країна A1#3596 | clear | recorded |
| крок | L38 | 2 · крок noun:inanim:m:v_naz, крок noun:inanim:m:v_zna | крок 104966 крок | invalid_input | 68 / 158 | крок B1#3566 | clear | recorded |
| куди | L39 S | 1 · куди adv:pron:int:rel | куди 105749 куди́ | ok куди́ | 41,112 / 24,158 | куди A1#3556 | clear | recorded |
| культові | S | 5 · культ noun:inanim:m:v_dav, культ noun:inanim:m:v_mis, культовий adj:p:v_naz:compb, культовий adj:p:v_zna:rinanim:compb, культовий adj:p:v_kly:compb | культ 106177 ку́льтові • культовий 106191 ку́льтові | ok ку́льтові | 26,68,103 / — | культ — • культовий — | clear | recorded |
| культури | S | 4 · культура noun:inanim:f:v_rod, культура noun:inanim:p:v_naz, культура noun:inanim:p:v_zna, культура noun:inanim:p:v_kly | культура 106202 Культу́ри, 106203 культу́ри | ok культу́ри | 26,68 / 23,54,55,144 | культура A1#3549 | clear | recorded |
| купити | L47 S | 1 · купити verb:perf:inf | купити 106533 купи́ти | ok купи́ти | 118 / 167 | купити A1#3538 | clear | recorded |
| купівля | S | 1 · купівля noun:inanim:f:v_naz | купівля 106541 купі́вля | ok купі́вля | 4,68 / 165 | купівля B2#3537 | clear | recorded |
| курити | L50 S | 1 · курити verb:imperf:inf | курити 106768 кури́ти, 106769 кури́ти | ok кури́ти | 118 / — | курити A1#3531 | clear | recorded |
| курс | L22 | 2 · курс noun:inanim:m:v_naz, курс noun:inanim:m:v_zna | курс 106898 курс | invalid_input | 68 / — | курс A1#3526 | clear | recorded |
| курсах | S | 1 · курс noun:inanim:p:v_mis | курс 106898 ку́рсах | ok ку́рсах | 68 / 161 | курс A1#3526 | clear | recorded |
| куртка | L43 | 1 · куртка noun:inanim:f:v_naz | куртка 106933 ку́ртка | ok ку́ртка | 68 / — | куртка A1#3525 | clear | recorded |
| кухня | L19 | 1 · кухня noun:inanim:f:v_naz | кухня 107175 ку́хня | ok ку́хня | 4,68 / 76 | кухня A1#3516 | clear | recorded |
| кущ | L55 S | 2 · кущ noun:inanim:m:v_naz, кущ noun:inanim:m:v_zna | кущ 107333 кущ | invalid_input | 68 / — | кущ B1#3512 | clear | recorded |
| кілограм | L48 | 2 · кілограм noun:inanim:m:v_naz, кілограм noun:inanim:m:v_zna | кілограм 96649 кілогра́м | ok кілогра́м | 5,68 / 5,62,129,155 | кілограм A1#3808 | clear | recorded |
| кімната | L19 S | 1 · кімната noun:inanim:f:v_naz | кімната 96770 кімна́та | ok кімна́та | 68 / 49 | кімната A1#3799 | clear | recorded |
| кімнати | S | 4 · кімната noun:inanim:f:v_rod, кімната noun:inanim:p:v_naz, кімната noun:inanim:p:v_zna, кімната noun:inanim:p:v_kly | кімната 96770 кімна́ти | ok кімна́ти | 68 / 158 | кімната A1#3799 | clear | recorded |
| кімнату | L44 S | 1 · кімната noun:inanim:f:v_zna | кімната 96770 кімна́ту | ok кімна́ту | 68 / 23 | кімната A1#3799 | clear | recorded |
| кімнаті | L44 | 2 · кімната noun:inanim:f:v_dav, кімната noun:inanim:f:v_mis | кімната 96770 кімна́ті | ok кімна́ті | 68 / — | кімната A1#3799 | clear | recorded |
| кінець | L25 S | 3 · кінець noun:inanim:m:v_naz, кінець noun:inanim:m:v_zna, кінець prep:arch | кінець 96850 кіне́ць, 96851 кіне́ць | ok кіне́ць | 26,42,68 / 9,35,42 | кінець A1#3798 | clear | recorded |
| кінотеатр | L37 S | 2 · кінотеатр noun:inanim:m:v_naz, кінотеатр noun:inanim:m:v_zna | кінотеатр 97038 кінотеа́тр | ok кінотеа́тр | 68 / 54,165 | кінотеатр A1#3794 | clear | recorded |
| кінцевий | S | 3 · кінцевий adj:m:v_naz, кінцевий adj:m:v_zna:rinanim, кінцевий adj:m:v_kly | кінцевий 97072 кінце́вий | ok кінце́вий | 103 / 31,35,116,144 | кінцевий B1#3792 | clear | recorded |
| кіт | L55 S | 1 · кіт noun:anim:m:v_naz | кіт 97224 Кіт, 97225 кіт | invalid_input | 68 / — | кіт A1#3788 | clear | recorded |
| л | L02 | 12 · л noun:inanim:m:v_naz:nv:abbr, л noun:inanim:m:v_rod:nv:abbr, л noun:inanim:m:v_dav:nv:abbr, л noun:inanim:m:v_zna:nv:abbr, л noun:inanim:m:v_oru:nv:abbr, л noun:inanim:m:v_mis:nv:abbr, л noun:inanim:p:v_naz:nv:abbr, л noun:inanim:p:v_rod:nv:abbr, л noun:inanim:p:v_dav:nv:abbr, л noun:inanim:p:v_zna:nv:abbr, л noun:inanim:p:v_oru:nv:abbr, л noun:inanim:p:v_mis:nv:abbr | л not_found | invalid_input | 45,68 / 11,23,24,25 | л — | clear | symbol or fragment |
| лабораторії | S | 6 · лабораторія noun:inanim:f:v_rod, лабораторія noun:inanim:f:v_dav, лабораторія noun:inanim:f:v_mis, лабораторія noun:inanim:p:v_naz, лабораторія noun:inanim:p:v_zna, лабораторія noun:inanim:p:v_kly | лабораторія 107454 лаборато́рії | ok лаборато́рії | 3,68 / — | лабораторія B1#3510 | clear | recorded |
| лампа | L19 | 1 · лампа noun:inanim:f:v_naz | лампа 107933 ла́мпа | ok ла́мпа | 68 / — | лампа A1#3501 | clear | recorded |
| ласка | L09 S | 2 · ласка noun:anim:f:v_naz, ласка noun:inanim:f:v_naz | ласка 108232 ла́ска, 108233 ла́ска | ok ла́ска | 68 / — | ласка B1#3498 | clear | recorded |
| ласкаво | L62 S | 1 · ласкаво adv:compb | ласкаво 108243 ласка́во | ok ласка́во | 41 / — | ласкаво B1#3496 | clear | recorded |
| лежати | L44 | 1 · лежати verb:imperf:inf | лежати 108931 лежа́ти | ok лежа́ти | 118 / — | лежати A1#3484 | clear | recorded |
| лежать | S | 2 · лежати verb:imperf:inf:short, лежати verb:imperf:pres:p:3 | лежати 108931 лежа́ть | ok лежа́ть | 26,115,118 / — | лежати A1#3484 | clear | recorded |
| лексично | S | 1 · лексично adv | лексично 109052 лекси́чно | ok лекси́чно | 41 / — | лексично — | clear | recorded |
| летите | L41 | 1 · летіти verb:imperf:pres:p:2 | летіти 109404 летите́ | ok летите́ | 115 / — | летіти A2#3478 | clear | recorded |
| летовище | L41 S | 3 · летовище noun:inanim:n:v_naz, летовище noun:inanim:n:v_zna, летовище noun:inanim:n:v_kly | летовище 109412 лето́вище | ok лето́вище | 68 / — | летовище — | clear | recorded |
| летіти | L41 | 1 · летіти verb:imperf:inf | летіти 109404 леті́ти | ok леті́ти | 118 / 16,158 | летіти A2#3478 | clear | recorded |
| липень | L28 | 2 · липень noun:inanim:m:v_naz, липень noun:inanim:m:v_zna | липень 109691 ли́пень | ok ли́пень | 26,68 / — | липень A1#3472 | clear | recorded |
| липні | L28 | 4 · липень noun:inanim:m:v_mis, липень noun:inanim:p:v_naz, липень noun:inanim:p:v_zna, липень noun:inanim:p:v_kly | липень 109691 ли́пні | ok ли́пні | 68 / — | липень A1#3472 | clear | recorded |
| лист | L02 S | 2 · лист noun:inanim:m:v_naz, лист noun:inanim:m:v_zna | лист 109866 лист, 109867 лист | invalid_input | 68 / 25,44,49,84 | лист A1#3468 | clear | recorded |
| листи | S | 3 · лист noun:inanim:p:v_naz, лист noun:inanim:p:v_zna, лист noun:inanim:p:v_kly | лист 109866 листи́, 109867 no form | ok листи́ | 68 / — | лист A1#3468 | clear | recorded |
| листопад | L28 | 4 · листопад noun:inanim:m:v_naz:xp1, листопад noun:inanim:m:v_zna:xp1, листопад noun:inanim:m:v_naz:xp2, листопад noun:inanim:m:v_zna:xp2 | листопад 109919 листопа́д, 109920 листопа́д | ok листопа́д | 68 / — | листопад A1#3464 | clear | recorded |
| листопаді | L28 | 2 · листопад noun:inanim:m:v_mis:xp1, листопад noun:inanim:m:v_mis:xp2 | листопад 109919 листопа́ді, 109920 листопа́ді | ok листопа́ді | 68 / — | листопад A1#3464 | clear | recorded |
| листівка | L33 | 1 · листівка noun:inanim:f:v_naz | листівка 109889 Листі́вка, 109890 Листі́вка, 109891 листі́вка | ok листі́вка | 68 / — | листівка A1#3467 | clear | recorded |
| листівках | S | 1 · листівка noun:inanim:p:v_mis | листівка 109889 no form, 109890 no form, 109891 листі́вках | ok листі́вках | 68 / — | листівка A1#3467 | clear | recorded |
| листівки | S | 4 · листівка noun:inanim:f:v_rod, листівка noun:inanim:p:v_naz, листівка noun:inanim:p:v_zna, листівка noun:inanim:p:v_kly | листівка 109889 Листі́вки, 109890 Листі́вки, 109891 листі́вки | ok листі́вки | 68 / — | листівка A1#3467 | clear | recorded |
| листівці | S | 2 · листівка noun:inanim:f:v_dav, листівка noun:inanim:f:v_mis | листівка 109889 Листі́вці, 109890 Листі́вці, 109891 листі́вці | ok листі́вці | 68 / — | листівка A1#3467 | clear | recorded |
| ложка | L24 | 1 · ложка noun:inanim:f:v_naz | ложка 111525 ло́жка | ok ло́жка | 68 / 159 | ложка A1#3403 | clear | recorded |
| ложку | L24 | 1 · ложка noun:inanim:f:v_zna | ложка 111525 ло́жку | ok ло́жку | 68 / — | ложка A1#3403 | clear | recorded |
| Луїджі | S | 7 · Луїджі noun:anim:m:v_naz:nv:prop:fname, Луїджі noun:anim:m:v_rod:nv:prop:fname, Луїджі noun:anim:m:v_dav:nv:prop:fname, Луїджі noun:anim:m:v_zna:nv:prop:fname, Луїджі noun:anim:m:v_oru:nv:prop:fname, Луїджі noun:anim:m:v_mis:nv:prop:fname, Луїджі noun:anim:m:v_kly:nv:prop:fname | Луїджі not_found | pending | 3,49,68 / — | Луїджі — | hit | U, accent <!-- VERIFY --> |
| Львова | L13 | 1 · Львів noun:inanim:m:v_rod:prop:geo | Львів 112657 Льво́ва | ok Льво́ва | 26,50,68,152 / 25,82,152 | Львів — | hit | recorded |
| Львові | L32 S | 3 · Лев noun:anim:m:v_dav:prop:fname, Лев noun:anim:m:v_mis:prop:fname, Львів noun:inanim:m:v_mis:prop:geo | Лев 108590 Льво́ві, 108591 no form, 108592 no form, 108593 no form • Львів 112657 Льво́ві | ok Льво́ві | 26,49,50,68,152 / 23,143,152,158 | Лев B2#3492,A2#3493 • Львів — | hit | recorded |
| Львів | L13 S | 2 · Львів noun:inanim:m:v_naz:prop:geo, Львів noun:inanim:m:v_zna:prop:geo | Львів 112657 Львів | invalid_input | 26,50,68,152 / 83,148,152,153 | Львів — | clear | recorded |
| любити | L30 | 1 · любити verb:imperf:inf | любити 112894 люби́ти | ok люби́ти | 4,118 / 18,161 | любити A1#3387 | clear | recorded |
| любиш | L30 | 1 · любити verb:imperf:pres:s:2 | любити 112894 лю́биш | ok лю́биш | 4,115 / — | любити A1#3387 | clear | recorded |
| люблю | L30 S | 1 · любити verb:imperf:pres:s:1 | любити 112894 люблю́ | ok люблю́ | 4,115 / 18,115,158 | любити A1#3387 | clear | recorded |
| людей | S | 2 · людина noun:anim:p:v_rod, людина noun:anim:p:v_zna | людина 113040 люде́й | ok люде́й | 4,68 / 9,49,67,99 | людина A1#3382 | clear | recorded |
| люди | L06 | 3 · людина noun:anim:p:v_naz, людина noun:anim:p:v_zna:rare, людина noun:anim:p:v_kly | людина 113040 лю́ди | ok лю́ди | 4,68 / 4,100,156,158 | людина A1#3382 | clear | recorded |
| людина | L43 S | 1 · людина noun:anim:f:v_naz | людина 113040 люди́на | ok люди́на | 4,68 / 2,44,60,82 | людина A1#3382 | clear | recorded |
| лютий | L28 | 6 · лютий adj:m:v_naz:compb, лютий adj:m:v_zna:rinanim:compb, лютий adj:m:v_kly:compb, лютий noun:inanim:m:v_naz, лютий noun:inanim:m:v_zna, лютий noun:inanim:m:v_kly | лютий 113231 лю́тий, 113232 лю́тий | ok лю́тий | 4,68,103 / 103 | лютий A1#3376,B1#3377 | clear | recorded |
| лютому | L28 | 6 · лютий adj:m:v_dav:compb, лютий adj:m:v_mis:compb, лютий adj:n:v_dav:compb, лютий adj:n:v_mis:compb, лютий noun:inanim:m:v_dav, лютий noun:inanim:m:v_mis | лютий 113231 лю́тому, 113232 лю́тому | ok лю́тому | 4,68,103 / 103 | лютий A1#3376,B1#3377 | clear | recorded |
| ліворуч | L38 | 1 · ліворуч adv | ліворуч 110308 ліво́руч | ok ліво́руч | 41 / 41 | ліворуч A2#3451 | clear | recorded |
| ліжка | L20 | 4 · ліжко noun:inanim:n:v_rod, ліжко noun:inanim:p:v_naz, ліжко noun:inanim:p:v_zna, ліжко noun:inanim:p:v_kly | ліжко 110380 лі́жка | ok лі́жка | 68 / — | ліжко A1#3447 | clear | recorded |
| ліжко | L19 | 3 · ліжко noun:inanim:n:v_naz, ліжко noun:inanim:n:v_zna, ліжко noun:inanim:n:v_kly | ліжко 110380 лі́жко | ok лі́жко | 68 / 9 | ліжко A1#3447 | clear | recorded |
| лікар | L15 S | 1 · лікар noun:anim:m:v_naz | лікар 110423 лі́кар | ok лі́кар | 68 / 23,27,67,161 | лікар A1#3445 | clear | recorded |
| лікарка | L15 | 1 · лікарка noun:anim:f:v_naz | лікарка 110431 лі́карка | ok лі́карка | 68 / — | лікарка A1#3443 | clear | recorded |
| лікарня | L37 S | 1 · лікарня noun:inanim:f:v_naz | лікарня 110432 ліка́рня | ok ліка́рня | 4,68 / — | лікарня A1#3442 | clear | recorded |
| лікаря | L51 S | 2 · лікар noun:anim:m:v_rod, лікар noun:anim:m:v_zna | лікар 110423 лі́каря | ok лі́каря | 4,68 / 67 | лікар A1#3445 | clear | recorded |
| лікарі | L20 S | 4 · лікар noun:anim:m:v_mis, лікар noun:anim:p:v_naz, лікар noun:anim:p:v_zna:rare, лікар noun:anim:p:v_kly | лікар 110423 лікарі́/лі́карі | ambiguous лікарі́ лі́карі → лікарі́ лікар Animacy=Anim,Case=Nom,Gender=Masc,Number=Plur,upos=NOUN ok лікарі́ | 68 / 88,94 | лікар A1#3445 | clear | recorded |
| ліки | L51 S | 3 · ліки noun:inanim:p:v_naz:ns, ліки noun:inanim:p:v_zna:ns, ліки noun:inanim:p:v_kly:ns | ліки 110469 лі́ки | ok лі́ки | 68 / — | ліки A1#3439 | clear | recorded |
| лінію | L42 S | 1 · лінія noun:inanim:f:v_zna | лінія 110670 Лі́нію, 110671 лі́нію | ok лі́нію | 4,68 / — | лінія A2#3427 | clear | recorded |
| лінія | L42 S | 1 · лінія noun:inanim:f:v_naz | лінія 110670 Лі́нія, 110671 лі́нія | ok лі́нія | 4,68 / — | лінія A2#3427 | clear | recorded |
| лінії | L42 S | 6 · лінія noun:inanim:f:v_rod, лінія noun:inanim:f:v_dav, лінія noun:inanim:f:v_mis, лінія noun:inanim:p:v_naz, лінія noun:inanim:p:v_zna, лінія noun:inanim:p:v_kly | лінія 110670 Лі́нії, 110671 лі́нії | ok лі́нії | 3,68 / — | лінія A2#3427 | clear | recorded |
| ліс | L02 S | 3 · ліс noun:inanim:m:v_naz, ліс noun:inanim:m:v_zna, ліса noun:inanim:p:v_rod | ліс 110806 Ліс, 110807 ліс • ліса 110808 ліс | invalid_input | 68 / 44,50,154,155 | ліс A1#3424 • ліса — | clear | recorded |
| Лісова | L35 | 4 · Лісова noun:anim:f:v_naz:prop:lname, Лісова noun:anim:f:v_kly:prop:lname, Лісова noun:inanim:f:v_naz:prop:geo, Лісова noun:inanim:f:v_kly:prop:geo | Лісова 110879 Лісова́, 110880 Лісова́ | ok Лісова́ | 49,50,68,152 / 54 | Лісова — | clear | recorded |
| літак | L41 | 2 · літак noun:inanim:m:v_naz, літак noun:inanim:m:v_zna | літак 111033 літа́к | ok літа́к | 68 / 58,162 | літак A1#3422 | clear | recorded |
| літературною | S | 1 · літературний adj:f:v_oru:compb | літературний 111072 літерату́рною | ok літерату́рною | 4,103 / — | літературний B1#3418 | clear | recorded |
| літери | S | 4 · літера noun:inanim:f:v_rod, літера noun:inanim:p:v_naz, літера noun:inanim:p:v_zna, літера noun:inanim:p:v_kly | літера 111059 лі́тери | ok лі́тери | 68 / 63,156,157,167 | літера A2#3420 | clear | recorded |
| літньому | L46 | 4 · літній adj:m:v_dav, літній adj:m:v_mis, літній adj:n:v_dav, літній adj:n:v_mis | літній 111114 лі́тньому, 111115 лі́тньому | ok лі́тньому | 26,103 / — | літній A2#3417 | clear | recorded |
| літню | L46 | 1 · літній adj:f:v_zna | літній 111114 лі́тню, 111115 лі́тню | ok лі́тню | 4,103 / — | літній A2#3417 | clear | recorded |
| літня | S | 2 · літній adj:f:v_naz, літній adj:f:v_kly | літній 111114 лі́тня, 111115 лі́тня | ok лі́тня | 4,103 / 158 | літній A2#3417 | clear | recorded |
| літнє | S | 3 · літній adj:n:v_naz, літній adj:n:v_zna, літній adj:n:v_kly | літній 111114 лі́тнє, 111115 лі́тнє | ok лі́тнє | 4,103 / — | літній A2#3417 | clear | recorded |
| літні | L21 | 6 · літний adj:p:v_naz, літний adj:p:v_zna:rinanim, літний adj:p:v_kly, літній adj:p:v_naz, літній adj:p:v_zna:rinanim, літній adj:p:v_kly | літний 111111 літні́ • літній 111114 лі́тні, 111115 лі́тні | ambiguous літні́ лі́тні → лі́тні літній Case=Nom,Number=Plur,upos=ADJ ok лі́тні | 103 / — | літний — • літній A2#3417 | clear | recorded |
| літній | L21 S | 7 · літний adj:f:v_dav, літний adj:f:v_mis, літній adj:m:v_naz, літній adj:m:v_zna:rinanim, літній adj:m:v_kly, літній adj:f:v_dav, літній adj:f:v_mis | літний 111111 літні́й • літній 111114 лі́тній, 111115 лі́тній | ambiguous літні́й лі́тній → лі́тній літній upos=ADJ ok лі́тній | 103 / 33,102 | літний — • літній A2#3417 | clear | recorded |
| літо | L28 | 3 · літо noun:inanim:n:v_naz, літо noun:inanim:n:v_zna, літо noun:inanim:n:v_kly | літо 111119 лі́то | ok лі́то | 68 / 159,163 | літо A1#3416 | clear | recorded |
| літр | L48 | 2 · літр noun:inanim:m:v_naz, літр noun:inanim:m:v_zna | літр 111176 літр | invalid_input | 68 / 62,155 | літр A1#3415 | clear | recorded |
| м | L01 | 12 · м noun:inanim:m:v_naz:nv:abbr, м noun:inanim:m:v_rod:nv:abbr, м noun:inanim:m:v_dav:nv:abbr, м noun:inanim:m:v_zna:nv:abbr, м noun:inanim:m:v_oru:nv:abbr, м noun:inanim:m:v_mis:nv:abbr, м noun:inanim:p:v_naz:nv:abbr, м noun:inanim:p:v_rod:nv:abbr, м noun:inanim:p:v_dav:nv:abbr, м noun:inanim:p:v_zna:nv:abbr, м noun:inanim:p:v_oru:nv:abbr, м noun:inanim:p:v_mis:nv:abbr | м not_found | invalid_input | 45,68 / 7,18,23,24 | м — | clear | symbol or fragment |
| м'який | S | 3 · м'який adj:m:v_naz:compb, м'який adj:m:v_zna:rinanim:compb, м'який adj:m:v_kly:compb | м'який 123065 м'яки́й | ok м'яки́й | 4,7,103 / 19,21,30,40 | м'який — | clear | recorded |
| м'які | S | 3 · м'який adj:p:v_naz:compb, м'який adj:p:v_zna:rinanim:compb, м'який adj:p:v_kly:compb | м'який 123065 м'які́ | ok м'які́ | 4,7,103 / 27 | м'який — | clear | recorded |
| м'яса | L48 | 4 · м'ясо noun:inanim:n:v_rod, м'ясо noun:inanim:p:v_naz, м'ясо noun:inanim:p:v_zna, м'ясо noun:inanim:p:v_kly | м'ясо 123128 м'я́са | ok м'я́са | 4,7,68 / — | м'ясо — | clear | recorded |
| м'ясо | L48 S | 3 · м'ясо noun:inanim:n:v_naz, м'ясо noun:inanim:n:v_zna, м'ясо noun:inanim:n:v_kly | м'ясо 123128 м'я́со | ok м'я́со | 4,7,68 / 7,44,158 | м'ясо — | clear | recorded |
| м'яч | L06 S | 2 · м'яч noun:inanim:m:v_naz, м'яч noun:inanim:m:v_zna | м'яч 123166 м'яч | invalid_input | 4,7,68 / — | м'яч — | clear | recorded |
| ма | L01 S | 2 · мама noun:anim:f:v_kly:short, мати verb:imperf:pres:s:3:short | мама 17 no form, 114963 no form • мати 116337 no form, 116338 no form | invalid_input | 63,68,115 / 35 | мама A1#3332 • мати A1#3300,A1#3301 | clear | symbol or fragment |
| мабуть | S | 1 · мабуть adv:insert | мабуть 113498 ма́бу́ть | ok ма́бу́ть | 26,41 / 158,159 | мабуть A2#3371 | clear | recorded |
| магазин | L47 | 4 · магазин noun:inanim:m:v_naz:xp1, магазин noun:inanim:m:v_zna:xp1, магазин noun:inanim:m:v_naz:xp2, магазин noun:inanim:m:v_zna:xp2 | магазин 113545 магази́н, 113546 магази́н | ok магази́н | 5,68 / 5,54 | магазин A1#3368 | clear | recorded |
| магазини | S | 6 · магазин noun:inanim:p:v_naz:xp1, магазин noun:inanim:p:v_zna:xp1, магазин noun:inanim:p:v_kly:xp1, магазин noun:inanim:p:v_naz:xp2, магазин noun:inanim:p:v_zna:xp2, магазин noun:inanim:p:v_kly:xp2 | магазин 113545 магази́ни, 113546 магази́ни | ok магази́ни | 5,68 / — | магазин A1#3368 | clear | recorded |
| магазинів | S | 2 · магазин noun:inanim:p:v_rod:xp1, магазин noun:inanim:p:v_rod:xp2 | магазин 113545 магази́нів, 113546 магази́нів | ok магази́нів | 5,68 / — | магазин A1#3368 | clear | recorded |
| майбутнього | S | 4 · майбутнє noun:inanim:n:v_rod, майбутній adj:m:v_rod, майбутній adj:m:v_zna:ranim, майбутній adj:n:v_rod | майбутнє 113927 Майбу́тнього • майбутній 113928 майбу́тнього | ok майбу́тнього | 5,26,68,103 / 14,15,16,17 | майбутнє B1#3363 • майбутній A2#3362 | clear | recorded |
| майбутньому | S | 6 · майбутнє noun:inanim:n:v_dav, майбутнє noun:inanim:n:v_mis, майбутній adj:m:v_dav, майбутній adj:m:v_mis, майбутній adj:n:v_dav, майбутній adj:n:v_mis | майбутнє 113927 Майбу́тньому • майбутній 113928 майбу́тньому | ok майбу́тньому | 26,68,103 / 115 | майбутнє B1#3363 • майбутній A2#3362 | clear | recorded |
| майданчик | L46 | 2 · майданчик noun:inanim:m:v_naz, майданчик noun:inanim:m:v_zna | майданчик 113952 майда́нчик | ok майда́нчик | 68 / — | майданчик B1#3359 | clear | recorded |
| малий | L18 | 3 · малий adj:m:v_naz:compb, малий adj:m:v_zna:rinanim:compb, малий adj:m:v_kly:compb | малий 114461 Ма́лий, 114462 мали́й | ok мали́й | 103 / 104,158 | малий A1#3342 | clear | recorded |
| малюнки | S | 6 · малюнок noun:inanim:p:v_naz:xp1, малюнок noun:inanim:p:v_zna:xp1, малюнок noun:inanim:p:v_kly:xp1, малюнок noun:inanim:p:v_naz:xp2, малюнок noun:inanim:p:v_zna:xp2, малюнок noun:inanim:p:v_kly:xp2 | малюнок 114934 малю́нки, 114935 малю́нки | ok малю́нки | 4,68 / — | малюнок A1#3335 | clear | recorded |
| малі | S | 6 · малий adj:p:v_naz:compb, малий adj:p:v_zna:rinanim:compb, малий adj:p:v_kly:compb, малі noun:anim:p:v_naz:ns, малі noun:anim:p:v_zna:ns:rare, малі noun:anim:p:v_kly:ns | малий 114461 no form, 114462 малі́ • малі 114509 Малі́ | ok малі́ | 68,103 / 163,168 | малий A1#3342 • малі — | clear | recorded |
| мама | L01 S | 1 · мама noun:anim:f:v_naz | мама 17 Ма́ма, 114963 ма́ма | ok ма́ма | 68 / 23,33 | мама A1#3332 | clear | recorded |
| маму | L41 S | 1 · мама noun:anim:f:v_zna | мама 17 Ма́му, 114963 ма́му | ok ма́му | 68 / — | мама A1#3332 | clear | recorded |
| мамі | L41 S | 2 · мама noun:anim:f:v_dav, мама noun:anim:f:v_mis | мама 17 Ма́мі, 114963 ма́мі | ok ма́мі | 68 / — | мама A1#3332 | clear | recorded |
| маршрут | L39 | 2 · маршрут noun:inanim:m:v_naz, маршрут noun:inanim:m:v_zna | маршрут 115971 маршру́т | ok маршру́т | 68 / — | маршрут A2#3312 | clear | recorded |
| Марія | S | 2 · Марія noun:anim:f:v_naz:prop:fname, Марія noun:inanim:f:v_naz:prop:geo | Марія 115573 Марі́я | ok Марі́я | 4,49,50,68,152 / 33,49 | Марія — | clear | recorded |
| масла | L48 | 4 · масло noun:inanim:n:v_rod, масло noun:inanim:p:v_naz, масло noun:inanim:p:v_zna, масло noun:inanim:p:v_kly | масло 116093 масла́/ма́сла | ambiguous масла́ ма́сла → ма́сла масло Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok ма́сла | 68 / — | масло A1#3306 | clear | recorded |
| масло | L48 | 3 · масло noun:inanim:n:v_naz, масло noun:inanim:n:v_zna, масло noun:inanim:n:v_kly | масло 116093 ма́сло | ok ма́сло | 68 / 28 | масло A1#3306 | clear | recorded |
| матеріалами | S | 1 · матеріал noun:inanim:p:v_oru | матеріал 116304 матеріа́лами | ok матеріа́лами | 68 / — | матеріал A2#3302 | clear | recorded |
| матеріали | S | 3 · матеріал noun:inanim:p:v_naz, матеріал noun:inanim:p:v_zna, матеріал noun:inanim:p:v_kly | матеріал 116304 матеріа́ли | ok матеріа́ли | 68 / — | матеріал A2#3302 | clear | recorded |
| мати | L11 | 11 · мат noun:inanim:p:v_naz, мат noun:inanim:p:v_zna, мат noun:inanim:p:v_kly, мата noun:inanim:f:v_rod, мата noun:inanim:p:v_naz, мата noun:inanim:p:v_zna, мата noun:inanim:p:v_kly, мати noun:anim:f:v_naz, мати noun:anim:f:v_zna:rare, мати noun:anim:f:v_kly, мати verb:imperf:inf | мат 116244 ма́ти, 116245 no form, 116246 no form • мата 116247 ма́ти • мати 116337 ма́ти, 116338 ма́ти | ok ма́ти | 68,118 / 23,45,53,60 | мат — • мата — • мати A1#3300,A1#3301 | clear | recorded |
| машина | L39 | 1 · машина noun:inanim:f:v_naz | машина 116655 Маши́на, 116656 маши́на | ok маши́на | 68 / 66,67,161 | машина A1#3295 | clear | recorded |
| мають | S | 2 · мати verb:imperf:pres:p:3, маяти verb:imperf:pres:p:3 | мати 116337 no form, 116338 ма́ють • маяти 116734 ма́ють | ok ма́ють | 4,26,115 / 2,9,29,32 | мати A1#3300,A1#3301 • маяти — | clear | recorded |
| меблі | S | 6 · меблі noun:inanim:p:v_naz:ns, меблі noun:inanim:p:v_zna:ns, меблі noun:inanim:p:v_kly:ns, мебля noun:inanim:f:v_rod:arch, мебля noun:inanim:f:v_dav:arch, мебля noun:inanim:f:v_mis:arch | меблі 116785 ме́блі • мебля not_found | ok ме́блі | 68 / — | меблі A1#3293 • мебля — | clear | recorded |
| медичний | L51 | 3 · медичний adj:m:v_naz, медичний adj:m:v_zna:rinanim, медичний adj:m:v_kly | медичний 116973 меди́чний | ok меди́чний | 103 / — | медичний A2#3283 | clear | recorded |
| межах | S | 1 · межа noun:inanim:p:v_mis | межа 117083 no form, 117084 ме́жах | ok ме́жах | 68 / 80,155,157,159 | межа B2#3280 | clear | recorded |
| мене | L07 S | 2 · я noun:anim:s:v_rod:pron:pers:1, я noun:anim:s:v_zna:pron:pers:1 | я 247362 мене́ | ok мене́ | 108 / 23,108,113,155 | я A1#37 | clear | recorded |
| меню | L24 S | 14 · меню noun:inanim:n:v_naz:nv, меню noun:inanim:n:v_rod:nv, меню noun:inanim:n:v_dav:nv, меню noun:inanim:n:v_zna:nv, меню noun:inanim:n:v_oru:nv, меню noun:inanim:n:v_mis:nv, меню noun:inanim:n:v_kly:nv, меню noun:inanim:p:v_naz:nv, меню noun:inanim:p:v_rod:nv, меню noun:inanim:p:v_dav:nv, меню noun:inanim:p:v_zna:nv, меню noun:inanim:p:v_oru:nv, меню noun:inanim:p:v_mis:nv, меню noun:inanim:p:v_kly:nv | меню 117540 меню́ | ok меню́ | 4,68 / 140 | меню A1#3266 | clear | recorded |
| мені | L09 S | 2 · я noun:anim:s:v_dav:pron:pers:1, я noun:anim:s:v_mis:pron:pers:1 | я 247362 мені́ | ok мені́ | 108 / 41,108,156,158 | я A1#37 | clear | recorded |
| метро | L39 | 14 · метро noun:inanim:n:v_naz:nv, метро noun:inanim:n:v_rod:nv, метро noun:inanim:n:v_dav:nv, метро noun:inanim:n:v_zna:nv, метро noun:inanim:n:v_oru:nv, метро noun:inanim:n:v_mis:nv, метро noun:inanim:n:v_kly:nv, метро noun:inanim:p:v_naz:nv, метро noun:inanim:p:v_rod:nv, метро noun:inanim:p:v_dav:nv, метро noun:inanim:p:v_zna:nv, метро noun:inanim:p:v_oru:nv, метро noun:inanim:p:v_mis:nv, метро noun:inanim:p:v_kly:nv | метро 118119 метро́ | ok метро́ | 68 / 50,140 | метро A1#3255 | clear | recorded |
| мечеть | L37 S | 2 · мечеть noun:inanim:f:v_naz, мечеть noun:inanim:f:v_zna | мечеть 118231 ме́четь, 118232 мече́ть | ambiguous ме́четь мече́ть → мече́ть мечеть Gender=Fem,Number=Sing,upos=NOUN ambiguous ме́четь/мече́ть · select мече́ть (118232, place of worship) | 26,68 / — | мечеть — | clear | recorded |
| ми | L12 S | 1 · ми noun:anim:p:v_naz:pron:pers:1 | ми 118283 parse_error • §108 | invalid_input | 108 / 41,65,79,92 | ми A1#3250 | clear | recorded |
| мило | L50 S | 5 · мило adv:compb:predic, мило noun:inanim:n:v_naz, мило noun:inanim:n:v_zna, мило noun:inanim:n:v_kly, мити verb:imperf:past:n | мило 118471 ми́ло, 118472 ми́ло • мити 118833 ми́ло | ok ми́ло | 41,68,115 / — | мило A2#3246 • мити A1#3236 | clear | recorded |
| милозвучності | S | 3 · милозвучність noun:inanim:f:v_rod, милозвучність noun:inanim:f:v_dav, милозвучність noun:inanim:f:v_mis | милозвучність 118490 милозву́чності | ok милозву́чності | 68 / 23,24,25 | милозвучність — | clear | recorded |
| минулого | S | 4 · минуле noun:inanim:n:v_rod, минулий adj:m:v_rod:adjp:actv:perf, минулий adj:m:v_zna:ranim:adjp:actv:perf, минулий adj:n:v_rod:adjp:actv:perf | минуле not_found • минулий 118610 мину́лого | ok мину́лого | 5,68,103 / 9,29,54,115 | минуле B1#3244 • минулий A2#3243 | clear | recorded |
| митний | L41 S | 3 · митний adj:m:v_naz, митний adj:m:v_zna:rinanim, митний adj:m:v_kly | митний 118847 ми́тний | ok ми́тний | 103 / — | митний — | clear | recorded |
| множини | S | 4 · множина noun:inanim:f:v_rod, множина noun:inanim:p:v_naz, множина noun:inanim:p:v_zna, множина noun:inanim:p:v_kly | множина 120508 множи́ни/множини́ | ambiguous множи́ни множини́ → множина Case=Gen,Gender=Fem,Number=Sing,upos=NOUN ok множини́ | 68 / 9,18,26,30 | множина A1#3186 | clear | choice <!-- VERIFY --> |
| множині | S | 2 · множина noun:inanim:f:v_dav, множина noun:inanim:f:v_mis | множина 120508 множині́ | ok множині́ | 68 / 54,67,88,89 | множина A1#3186 | clear | recorded |
| мова | L14 S | 1 · мова noun:inanim:f:v_naz | мова 45166 мо́ва | ok мо́ва | 68 / 40,146,163,167 | мова A1#3181 | clear | recorded |
| мови | S | 4 · мова noun:inanim:f:v_rod, мова noun:inanim:p:v_naz, мова noun:inanim:p:v_zna, мова noun:inanim:p:v_kly | мова 45166 мо́ви | ok мо́ви | 68 / 9,23,25,32 | мова A1#3181 | clear | recorded |
| мовлення | S | 7 · мовлення noun:inanim:n:v_naz, мовлення noun:inanim:n:v_rod, мовлення noun:inanim:n:v_zna, мовлення noun:inanim:n:v_kly, мовлення noun:inanim:p:v_naz, мовлення noun:inanim:p:v_zna, мовлення noun:inanim:p:v_kly | мовлення 120557 мо́влення | ok мо́влення | 4,68 / 162 | мовлення B2#3180 | clear | recorded |
| мовленнєвих | S | 3 · мовленнєвий adj:p:v_rod, мовленнєвий adj:p:v_zna:ranim, мовленнєвий adj:p:v_mis | мовленнєвий 120554 мовленнє́вих | ok мовленнє́вих | 4,103 / — | мовленнєвий — | clear | recorded |
| мовленнєвого | S | 3 · мовленнєвий adj:m:v_rod, мовленнєвий adj:m:v_zna:ranim, мовленнєвий adj:n:v_rod | мовленнєвий 120554 мовленнє́вого | ok мовленнє́вого | 4,5,103 / — | мовленнєвий — | clear | recorded |
| мовленнєвої | S | 1 · мовленнєвий adj:f:v_rod | мовленнєвий 120554 мовленнє́вої | ok мовленнє́вої | 3,4,103 / — | мовленнєвий — | clear | recorded |
| мовних | S | 3 · мовний adj:p:v_rod, мовний adj:p:v_zna:ranim, мовний adj:p:v_mis | мовний 120561 мо́вних | ok мо́вних | 103 / 165 | мовний — | clear | recorded |
| мовної | S | 1 · мовний adj:f:v_rod | мовний 120561 мо́вної | ok мо́вної | 3,103 / 129 | мовний — | clear | recorded |
| мовні | S | 3 · мовний adj:p:v_naz, мовний adj:p:v_zna:rinanim, мовний adj:p:v_kly | мовний 120561 мо́вні | ok мо́вні | 103 / — | мовний — | clear | recorded |
| мовою | S | 1 · мова noun:inanim:f:v_oru | мова 45166 мо́вою | ok мо́вою | 4,68 / 129,135,136,144 | мова A1#3181 | clear | recorded |
| мову | S | 1 · мова noun:inanim:f:v_zna | мова 45166 мо́ву | ok мо́ву | 68 / 48,50,133,155 | мова A1#3181 | clear | recorded |
| мові | S | 2 · мова noun:inanim:f:v_dav, мова noun:inanim:f:v_mis | мова 45166 мо́ві | ok мо́ві | 68 / 9,23,32,34 | мова A1#3181 | clear | recorded |
| могти | L25 S | 1 · могти verb:imperf:inf | могти 120675 могти́ | ok могти́ | 5,118 / 9,115 | могти A1#3175 | clear | recorded |
| моделей | S | 3 · модель noun:anim:p:v_rod, модель noun:anim:p:v_zna, модель noun:inanim:p:v_rod | модель 120698 моде́лей | ok моде́лей | 68 / — | модель A2#3171,A2#3172 | clear | recorded |
| може | L25 S | 1 · могти verb:imperf:pres:s:3:insert | могти 120675 мо́же | ok мо́же | 115 / 29,44,48,62 | могти A1#3175 | clear | recorded |
| можемо | L25 S | 1 · могти verb:imperf:pres:p:1 | могти 120675 мо́жемо | ok мо́жемо | 115 / 158,159,161,164 | могти A1#3175 | clear | recorded |
| можете | L25 S | 1 · могти verb:imperf:pres:p:2 | могти 120675 мо́жете | ok мо́жете | 115 / — | могти A1#3175 | clear | recorded |
| можеш | L25 S | 1 · могти verb:imperf:pres:s:2 | могти 120675 мо́жеш | ok мо́жеш | 115 / 115 | могти A1#3175 | clear | recorded |
| можливість | S | 2 · можливість noun:inanim:f:v_naz, можливість noun:inanim:f:v_zna | можливість 120788 можли́вість | ok можли́вість | 26,68 / 29,158 | можливість B1#3164 | clear | recorded |
| можна | L08 S | 3 · можна noninfl:predic, можний adj:f:v_naz:arch, можний adj:f:v_kly:arch | можна 120790 мо́жна • можний 120791 мо́жна | ok мо́жна | 103 / 23,31,35,40 | можна A1#3162 • можний — | clear | recorded |
| можу | L25 S | 1 · могти verb:imperf:pres:s:1 | могти 120675 мо́жу | ok мо́жу | 115 / 9,115 | могти A1#3175 | clear | recorded |
| можуть | L25 S | 1 · могти verb:imperf:pres:p:3 | могти 120675 мо́жуть | ok мо́жуть | 26,115 / 25,35,37,66 | могти A1#3175 | clear | recorded |
| молока | L48 | 1 · молоко noun:inanim:n:v_rod | молоко 121107 молока́ | ok молока́ | 68 / — | молоко A1#3149 | clear | recorded |
| молоко | L48 | 3 · молоко noun:inanim:n:v_naz, молоко noun:inanim:n:v_zna, молоко noun:inanim:n:v_kly | молоко 121107 молоко́ | ok молоко́ | 68 / 160 | молоко A1#3149 | clear | recorded |
| молочний | L48 | 3 · молочний adj:m:v_naz:compb, молочний adj:m:v_zna:rinanim:compb, молочний adj:m:v_kly:compb | молочний 121181 моло́чний | ok моло́чний | 103 / — | молочний A2#3146 | clear | recorded |
| молочні | L48 S | 6 · молочний adj:p:v_naz:compb, молочний adj:p:v_zna:rinanim:compb, молочний adj:p:v_kly:compb, молочня noun:inanim:f:v_rod, молочня noun:inanim:f:v_dav, молочня noun:inanim:f:v_mis | молочний 121181 моло́чні • молочня not_found | ok моло́чні | 68,103 / — | молочний A2#3146 • молочня — | clear | recorded |
| моменту | S | 3 · момент noun:inanim:m:v_rod, момент noun:inanim:m:v_dav, момент noun:inanim:m:v_mis | момент 121226 моме́нту | ok моме́нту | 68 / — | момент A1#3144 | clear | recorded |
| монологу | S | 4 · монолог noun:inanim:m:v_rod, монолог noun:inanim:m:v_dav, монолог noun:inanim:m:v_mis, монолог noun:inanim:m:v_kly | монолог 121374 моноло́гу | ok моноло́гу | 5,68 / — | монолог — | clear | recorded |
| монологічне | S | 3 · монологічний adj:n:v_naz, монологічний adj:n:v_zna, монологічний adj:n:v_kly | монологічний 121375 монологі́чне | ok монологі́чне | 5,103 / — | монологічний — | clear | recorded |
| монологічні | S | 3 · монологічний adj:p:v_naz, монологічний adj:p:v_zna:rinanim, монологічний adj:p:v_kly | монологічний 121375 монологі́чні | ok монологі́чні | 5,103 / — | монологічний — | clear | recorded |
| море | L20 S | 4 · мор noun:inanim:m:v_kly, море noun:inanim:n:v_naz, море noun:inanim:n:v_zna, море noun:inanim:n:v_kly | мор 121536 Мо́ре, 121537 мо́ре • море 121632 мо́ре | ok мо́ре | 68 / 50,66,67,84 | мор — • море A1#3139 | clear | recorded |
| морква | L47 | 1 · морква noun:inanim:f:v_naz | морква 121697 мо́рква | ok мо́рква | 68 / — | морква A1#3137 | clear | recorded |
| мороз | L54 | 2 · мороз noun:inanim:m:v_naz, мороз noun:inanim:m:v_zna | мороз 121722 Моро́з, 121723 моро́з | ok моро́з | 68 / 9,49,66,142 | мороз A1#3135 | clear | recorded |
| морозиво | L44 S | 3 · морозиво noun:inanim:n:v_naz, морозиво noun:inanim:n:v_zna, морозиво noun:inanim:n:v_kly | морозиво 121730 моро́зиво | ok моро́зиво | 68 / 32 | морозиво A1#3134 | clear | recorded |
| морозиві | L44 S | 1 · морозиво noun:inanim:n:v_mis | морозиво 121730 моро́зиві | ok моро́зиві | 68 / — | морозиво A1#3134 | clear | recorded |
| морфологія | S | 1 · морфологія noun:inanim:f:v_naz | морфологія 121825 морфоло́гія | ok морфоло́гія | 4,5,68 / — | морфологія — | clear | recorded |
| моря | L55 | 4 · море noun:inanim:n:v_rod, море noun:inanim:p:v_naz, море noun:inanim:p:v_zna, море noun:inanim:p:v_kly | море 121632 моря́/мо́ря | ambiguous моря́ мо́ря → моря́ море Case=Nom,Gender=Neut,Number=Plur,upos=NOUN ok моря́ | 4,68 / 82,88,91,94 | море A1#3139 | clear | recorded |
| моя | L11 S | 2 · мій adj:f:v_naz:pron:pos, мій adj:f:v_kly:pron:pos | мій 119340 моя́ | ok моя́ | 4,110 / 4,24,63,110 | мій A1#3226 | clear | recorded |
| моє | L05 S | 3 · мій adj:n:v_naz:pron:pos, мій adj:n:v_zna:pron:pos, мій adj:n:v_kly:pron:pos | мій 119340 моє́ | ok моє́ | 4,110 / 48,110,158,159 | мій A1#3226 | clear | recorded |
| мої | L11 S | 3 · мій adj:p:v_naz:pron:pos, мій adj:p:v_zna:rinanim:pron:pos, мій adj:p:v_kly:pron:pos | мій 119340 мої́ | ok мої́ | 3,110 / 3,110,161 | мій A1#3226 | clear | recorded |
| мрію | S | 3 · мріти verb:imperf:pres:s:1, мрія noun:inanim:f:v_zna, мріяти verb:imperf:pres:s:1 | мріти 122302 мрі́ю, 122303 мрі́ю • мрія 122306 Мрі́ю, 122307 мрі́ю • мріяти 122310 мрі́ю | ok мрі́ю | 4,68,115 / — | мріти — • мрія A2#3126 • мріяти B1#3125 | clear | recorded |
| мрія | L58 S | 1 · мрія noun:inanim:f:v_naz | мрія 122306 Мрі́я, 122307 мрі́я | ok мрі́я | 4,68 / 58 | мрія A2#3126 | clear | recorded |
| мріяти | L58 S | 1 · мріяти verb:imperf:inf | мріяти 122310 мрі́яти | ok мрі́яти | 4,118 / — | мріяти B1#3125 | clear | recorded |
| мрієш | L58 | 2 · мріти verb:imperf:pres:s:2, мріяти verb:imperf:pres:s:2 | мріти 122302 мрі́єш, 122303 мрі́єш • мріяти 122310 мрі́єш | ok мрі́єш | 4,115 / — | мріти — • мріяти B1#3125 | clear | recorded |
| мрії | S | 6 · мрія noun:inanim:f:v_rod, мрія noun:inanim:f:v_dav, мрія noun:inanim:f:v_mis, мрія noun:inanim:p:v_naz, мрія noun:inanim:p:v_zna, мрія noun:inanim:p:v_kly | мрія 122306 Мрі́ї, 122307 мрі́ї | ok мрі́ї | 3,68 / 24,69,78 | мрія A2#3126 | clear | recorded |
| музей | L20 S | 2 · музей noun:inanim:m:v_naz, музей noun:inanim:m:v_zna | музей 122444 музе́й | ok музе́й | 68 / 54 | музей A1#3119 | clear | recorded |
| музею | L38 | 4 · музей noun:inanim:m:v_rod, музей noun:inanim:m:v_dav, музей noun:inanim:m:v_mis, музей noun:inanim:m:v_kly | музей 122444 музе́ю | ok музе́ю | 4,68 / 82 | музей A1#3119 | clear | recorded |
| музеї | L20 S | 4 · музей noun:inanim:m:v_mis, музей noun:inanim:p:v_naz, музей noun:inanim:p:v_zna, музей noun:inanim:p:v_kly | музей 122444 музе́ї | ok музе́ї | 3,68 / — | музей A1#3119 | clear | recorded |
| музика | L30 | 2 · музика noun:anim:m:v_naz, музика noun:inanim:f:v_naz | музика 122450 Музи́ка, 122451 му́зика, 122452 музи́ка | ambiguous му́зика музи́ка → му́зика музика Gender=Fem,Number=Sing,upos=NOUN ok му́зика | 68 / — | музика C1#3117,A1#3118 | clear | recorded |
| між | S | 1 · між prep | між 119116 між | invalid_input | 42 / 9,23,24,25 | між A2#3228 | clear | recorded |
| мій | L11 S | 3 · мій adj:m:v_naz:pron:pos, мій adj:m:v_zna:rinanim:pron:pos, мій adj:m:v_kly:pron:pos | мій 119340 мій | invalid_input | 110 / 9,43,53,110 | мій A1#3226 | clear | recorded |
| мінімального | S | 3 · мінімальний adj:m:v_rod:compb, мінімальний adj:m:v_zna:ranim:compb, мінімальний adj:n:v_rod:compb | мінімальний 119848 мініма́льного | ok мініма́льного | 5,26,103 / — | мінімальний — | clear | recorded |
| міст | L38 | 3 · міст noun:inanim:m:v_naz, міст noun:inanim:m:v_zna, місто noun:inanim:p:v_rod | міст 120072 міст • місто 120107 міст, 120108 no form | invalid_input | 68 / 9,50,84 | міст A1#3203 • місто A1#3200 | clear | recorded |
| міста | L37 | 4 · місто noun:inanim:n:v_rod, місто noun:inanim:p:v_naz, місто noun:inanim:p:v_zna, місто noun:inanim:p:v_kly | місто 120107 міста́/мі́ста, 120108 no form | ambiguous міста́ мі́ста → мі́ста місто Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok мі́ста | 68 / 36,41,50,54 | місто A1#3200 | clear | recorded |
| міститься | S | 2 · міститися verb:rev:imperf:inf:short, міститися verb:rev:imperf:pres:s:3 | міститися 120089 мі́ститься | ok мі́ститься | 4,26,115,118 / — | міститися — | clear | recorded |
| місто | L13 S | 3 · місто noun:inanim:n:v_naz, місто noun:inanim:n:v_zna, місто noun:inanim:n:v_kly | місто 120107 мі́сто, 120108 мі́сто | ok мі́сто | 68 / 37,50,62,66 | місто A1#3200 | clear | recorded |
| містять | S | 1 · містити verb:imperf:pres:p:3 | містити 120088 мі́стять | ok мі́стять | 4,26,115 / — | містити B1#3201 | clear | recorded |
| місті | L13 S | 1 · місто noun:inanim:n:v_mis | місто 120107 мі́сті, 120108 no form | ok мі́сті | 68 / 23,54,86 | місто A1#3200 | clear | recorded |
| місце | L31 S | 3 · місце noun:inanim:n:v_naz, місце noun:inanim:n:v_zna, місце noun:inanim:n:v_kly | місце 120124 мі́сце | ok мі́сце | 68 / 23,67,84,158 | місце A1#3199 | clear | recorded |
| місцевий | L56 S | 3 · місцевий adj:m:v_naz, місцевий adj:m:v_zna:rinanim, місцевий adj:m:v_kly | місцевий 120126 місце́вий | ok місце́вий | 103 / 73,80,86,93 | місцевий A2#3198 | clear | recorded |
| місцевого | S | 3 · місцевий adj:m:v_rod, місцевий adj:m:v_zna:ranim, місцевий adj:n:v_rod | місцевий 120126 місце́вого | ok місце́вого | 5,103 / 41,66 | місцевий A2#3198 | clear | recorded |
| місць | S | 1 · місце noun:inanim:p:v_rod | місце 120124 місць | invalid_input | 26,68 / 26,89 | місце A1#3199 | clear | recorded |
| місця | S | 4 · місце noun:inanim:n:v_rod, місце noun:inanim:p:v_naz, місце noun:inanim:p:v_zna, місце noun:inanim:p:v_kly | місце 120124 місця́/мі́сця | ambiguous місця́ мі́сця → місце Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok мі́сця | 4,68 / 86,155,158,161 | місце A1#3199 | clear | choice <!-- VERIFY --> |
| місці | L44 S | 1 · місце noun:inanim:n:v_mis | місце 120124 мі́сці | ok мі́сці | 68 / 5,44,144,161 | місце A1#3199 | clear | recorded |
| міського | S | 3 · міський adj:m:v_rod, міський adj:m:v_zna:ranim, міський adj:n:v_rod | міський 120150 місько́го | ok місько́го | 5,26,103 / 50,62 | міський A2#3195 | clear | recorded |
| місяць | L28 | 2 · місяць noun:inanim:m:v_naz, місяць noun:inanim:m:v_zna | місяць 120168 Мі́сяць, 120169 мі́сяць | ok мі́сяць | 4,26,68 / 21,51,82,103 | місяць A1#3194 | clear | recorded |
| місяці | S | 4 · місяць noun:inanim:m:v_mis, місяць noun:inanim:p:v_naz, місяць noun:inanim:p:v_zna, місяць noun:inanim:p:v_kly | місяць 120168 Мі́сяці, 120169 місяці́/мі́сяці | ambiguous місяці́ мі́сяці → місяць Case=Loc,Gender=Masc,Number=Sing,upos=NOUN ok мі́сяці | 4,68 / 86 | місяць A1#3194 | clear | choice <!-- VERIFY --> |
| місяців | S | 4 · місяців adj:m:v_naz, місяців adj:m:v_zna:rinanim, місяців adj:m:v_kly, місяць noun:inanim:p:v_rod | місяців not_found • місяць 120168 no form, 120169 місяці́в | ok місяці́в | 4,68,103 / 82,168 | місяців — • місяць A1#3194 | clear | recorded |
| н | L02 | 0 · 0 | н not_found | invalid_input | 45 / 21,26,27,29 | н — | hit | symbol or fragment |
| на | L08 S | 3 · на intj, на part, на prep | на 123168 на, 123169 на, 123170 на, 123171 на | invalid_input | 42,44 / 2,3,4,5 | на A1#3094 | clear | recorded |
| набору | S | 3 · набір noun:inanim:m:v_rod, набір noun:inanim:m:v_dav, набір noun:inanim:m:v_mis | набір 123302 no form, 123303 набо́ру | ok набо́ру | 68 / — | набір — | clear | recorded |
| навантаження | S | 7 · навантаження noun:inanim:n:v_naz, навантаження noun:inanim:n:v_rod, навантаження noun:inanim:n:v_zna, навантаження noun:inanim:n:v_kly, навантаження noun:inanim:p:v_naz, навантаження noun:inanim:p:v_zna, навантаження noun:inanim:p:v_kly | навантаження 123509 наванта́ження | ok наванта́ження | 4,68 / 158 | навантаження B1#3092 | clear | recorded |
| навчального | S | 3 · навчальний adj:m:v_rod, навчальний adj:m:v_zna:ranim, навчальний adj:n:v_rod | навчальний 124028 навча́льного | ok навча́льного | 5,26,103 / — | навчальний B1#3079 | clear | recorded |
| навчання | L63 S | 7 · навчання noun:inanim:n:v_naz, навчання noun:inanim:n:v_rod, навчання noun:inanim:n:v_zna, навчання noun:inanim:n:v_kly, навчання noun:inanim:p:v_naz, навчання noun:inanim:p:v_zna, навчання noun:inanim:p:v_kly | навчання 124039 навча́ння | ok навча́ння | 4,68 / 161 | навчання B1#3078 | clear | recorded |
| навчатися | L22 | 1 · навчатися verb:rev:imperf:inf | навчатися 124041 навча́тися | ok навча́тися | 4,118 / — | навчатися B1#3076 | clear | recorded |
| навчаюся | L22 | 1 · навчатися verb:rev:imperf:pres:s:1 | навчатися 124041 навча́юся | ok навча́юся | 4,115 / — | навчатися B1#3076 | clear | recorded |
| наголос | S | 3 · наголос adv:arch, наголос noun:inanim:m:v_naz, наголос noun:inanim:m:v_zna | наголос 124304 на́голос, 124305 наго́лос | ambiguous на́голос наго́лос → наголос upos=ADV ok наго́лос | 5,41,68 / 9,11,29,32 | наголос B1#3071 | clear | choice <!-- VERIFY --> |
| наголошеній | S | 2 · наголошений adj:f:v_dav:adjp:pasv:perf, наголошений adj:f:v_mis:adjp:pasv:perf | наголошений 124309 наголо́шеній | ok наголо́шеній | 5,103 / — | наголошений B2#3070 | clear | recorded |
| надати | S | 1 · надати verb:perf:inf | надати 124531 нада́ти, 124532 нада́ти | ok нада́ти | 118 / — | надати — | clear | recorded |
| Надія | S | 2 · Надія noun:anim:f:v_naz:prop:fname, Надія noun:inanim:f:v_naz:prop:geo | Надія 124901 Наді́я, 124902 наді́я | ok Наді́я | 4,49,50,68,152 / 67,143 | Надія B1#3058 | clear | recorded |
| Надіє | S | 2 · Надія noun:anim:f:v_kly:prop:fname, Надія noun:inanim:f:v_kly:prop:geo | Надія 124901 Наді́є, 124902 наді́є | ok Наді́є | 4,49,50,68,152 / — | Надія B1#3058 | clear | recorded |
| Надії | S | 8 · Надія noun:anim:f:v_rod:prop:fname, Надія noun:anim:f:v_dav:prop:fname, Надія noun:anim:f:v_mis:prop:fname, Надія noun:anim:p:v_naz:prop:fname, Надія noun:anim:p:v_kly:prop:fname, Надія noun:inanim:f:v_rod:prop:geo, Надія noun:inanim:f:v_dav:prop:geo, Надія noun:inanim:f:v_mis:prop:geo | Надія 124901 Наді́ї, 124902 наді́ї | ok Наді́ї | 3,49,50,68,152 / 69,70,73,75 | Надія B1#3058 | clear | recorded |
| назвами | S | 1 · назва noun:inanim:p:v_oru | назва 125667 на́звами | ok на́звами | 68 / 35,44,49,61 | назва A1#3050 | clear | recorded |
| назвати | S | 1 · назвати verb:perf:inf | назвати 125670 назва́ти | ok назва́ти | 118 / — | назвати A2#3049 | clear | recorded |
| назви | S | 5 · назва noun:inanim:f:v_rod, назва noun:inanim:p:v_naz, назва noun:inanim:p:v_zna, назва noun:inanim:p:v_kly, назвати verb:perf:impr:s:2 | назва 125667 на́зви • назвати 125670 назви́ | ambiguous на́зви назви́ | 68,116 / 23,35,37,49 | назва A1#3050 • назвати A2#3049 | clear | choice <!-- VERIFY --> |
| називати | S | 1 · називати verb:imperf:inf | називати 125705 назива́ти | ok назива́ти | 118 / — | називати A2#3047 | clear | recorded |
| називається | S | 1 · називатися verb:rev:imperf:pres:s:3 | називатися 125706 назива́ється | ok назива́ється | 4,26,115 / 158,161 | називатися A1#3046 | clear | recorded |
| називний | S | 3 · називний adj:m:v_naz, називний adj:m:v_zna:rinanim, називний adj:m:v_kly | називний 125708 називни́й | ok називни́й | 103 / 75,88 | називний A2#3045 | clear | recorded |
| називного | S | 3 · називний adj:m:v_rod, називний adj:m:v_zna:ranim, називний adj:n:v_rod | називний 125708 називно́го | ok називно́го | 5,103 / 9,27,35,36 | називний A2#3045 | clear | recorded |
| називному | S | 4 · називний adj:m:v_dav, називний adj:m:v_mis, називний adj:n:v_dav, називний adj:n:v_mis | називний 125708 називно́му | ok називно́му | 103 / 27,30,66,67 | називний A2#3045 | clear | recorded |
| найближчого | S | 3 · найближчий adj:m:v_rod:comps, найближчий adj:m:v_zna:ranim:comps, найближчий adj:n:v_rod:comps | найближчий 125873 найбли́жчого | ok найбли́жчого | 5,103 / — | найближчий A2#3037 | clear | recorded |
| найпоширеніші | S | 3 · найпоширеніший adj:p:v_naz:comps, найпоширеніший adj:p:v_zna:rinanim:comps, найпоширеніший adj:p:v_kly:comps | найпоширеніший 126332 найпоши́реніші | ok найпоши́реніші | 103 / — | найпоширеніший — | clear | recorded |
| наказ | S | 2 · наказ noun:inanim:m:v_naz, наказ noun:inanim:m:v_zna | наказ 126635 нака́з | ok нака́з | 68 / — | наказ B2#2983 | clear | recorded |
| наказовий | S | 3 · наказовий adj:m:v_naz, наказовий adj:m:v_zna:rinanim, наказовий adj:m:v_kly | наказовий 126641 наказо́вий | ok наказо́вий | 103 / 116 | наказовий B1#2981 | clear | recorded |
| наказового | S | 3 · наказовий adj:m:v_rod, наказовий adj:m:v_zna:ranim, наказовий adj:n:v_rod | наказовий 126641 наказо́вого | ok наказо́вого | 5,103 / 14,26,36,115 | наказовий B1#2981 | clear | recorded |
| нам | L53 S | 1 · ми noun:anim:p:v_dav:pron:pers:1 | ми 118283 parse_error • §108 | invalid_input | 108 / 108,156,157,158 | ми A1#3250 | clear | recorded |
| наміри | S | 3 · намір noun:inanim:p:v_naz, намір noun:inanim:p:v_zna, намір noun:inanim:p:v_kly | намір 127469 на́міри | ok на́міри | 68 / — | намір — | clear | recorded |
| намірів | S | 1 · намір noun:inanim:p:v_rod | намір 127469 на́мірів | ok на́мірів | 68 / — | намір — | clear | recorded |
| написаних | S | 3 · написаний adj:p:v_rod:adjp:pasv:perf, написаний adj:p:v_zna:ranim:adjp:pasv:perf, написаний adj:p:v_mis:adjp:pasv:perf | написаний 128017 напи́саних | ok напи́саних | 103 / — | написаний B1#2961 | clear | recorded |
| написати | L34 S | 1 · написати verb:perf:inf | написати 128019 написа́ти | ok написа́ти | 118 / — | написати A1#2960 | clear | recorded |
| написи | S | 3 · напис noun:inanim:p:v_naz, напис noun:inanim:p:v_zna, напис noun:inanim:p:v_kly | напис 128016 на́писи | ok на́писи | 68 / — | напис — | clear | recorded |
| напиши | L34 S | 1 · написати verb:perf:impr:s:2 | написати 128019 напиши́ | ok напиши́ | 116 / — | написати A1#2960 | clear | recorded |
| напишіть | L34 S | 1 · написати verb:perf:impr:p:2 | написати 128019 напиші́ть | ok напиші́ть | 26,116 / — | написати A1#2960 | clear | recorded |
| напої | S | 4 · напій noun:inanim:m:v_mis, напій noun:inanim:p:v_naz, напій noun:inanim:p:v_zna, напій noun:inanim:p:v_kly | напій 128435 напо́ї | ok напо́ї | 3,68 / — | напій A1#2957 | clear | recorded |
| направо | L38 | 2 · направа noun:inanim:f:v_kly, направо adv | направа 128637 напра́во • направо 128651 напра́во | ok напра́во | 41,68 / — | направа — • направо A1#2952 | clear | recorded |
| наприклад | S | 1 · наприклад adv:insert | наприклад 128684 напри́клад | ok напри́клад | 41 / 41,43,44,62 | наприклад A1#2951 | clear | recorded |
| напрямку | S | 4 · напрямок noun:inanim:m:v_rod, напрямок noun:inanim:m:v_dav, напрямок noun:inanim:m:v_mis, напрямок noun:inanim:m:v_kly | напрямок 128763 на́прямку | ok на́прямку | 4,68 / — | напрямок B1#2948 | clear | recorded |
| напрямок | L38 S | 2 · напрямок noun:inanim:m:v_naz, напрямок noun:inanim:m:v_zna | напрямок 128763 на́прямок | ok на́прямок | 4,68 / — | напрямок B1#2948 | clear | recorded |
| напій | L23 | 2 · напій noun:inanim:m:v_naz, напій noun:inanim:m:v_zna | напій 128435 напі́й | ok напі́й | 68 / 50,58 | напій A1#2957 | clear | recorded |
| народження | L28 S | 7 · народження noun:inanim:n:v_naz, народження noun:inanim:n:v_rod, народження noun:inanim:n:v_zna, народження noun:inanim:n:v_kly, народження noun:inanim:p:v_naz, народження noun:inanim:p:v_zna, народження noun:inanim:p:v_kly | народження 129082 наро́дження | ok наро́дження | 4,68 / 62 | народження — | clear | recorded |
| народилася | S | 1 · народитися verb:rev:perf:past:f | народитися 129090 народи́лася | ok народи́лася | 4,115 / — | народитися A2#2936 | clear | recorded |
| народилися | L36 | 1 · народитися verb:rev:perf:past:p | народитися 129090 народи́лися | ok народи́лися | 4,115 / — | народитися A2#2936 | clear | recorded |
| народитися | L36 | 1 · народитися verb:rev:perf:inf | народитися 129090 народи́тися | ok народи́тися | 4,118 / — | народитися A2#2936 | clear | recorded |
| нас | L12 S | 3 · ми noun:anim:p:v_rod:pron:pers:1, ми noun:anim:p:v_zna:pron:pers:1, ми noun:anim:p:v_mis:pron:pers:1 | ми 118283 parse_error • §108 | invalid_input | 108 / 46,108,157,163 | ми A1#3250 | clear | recorded |
| настановою | S | 1 · настанова noun:inanim:f:v_oru | настанова 129708 настано́вою | ok настано́вою | 4,68 / — | настанова — | clear | recorded |
| настрій | L59 | 2 · настрій noun:inanim:m:v_naz, настрій noun:inanim:m:v_zna | настрій 129897 на́стрій | ok на́стрій | 68 / — | настрій A2#2927 | clear | recorded |
| наступна | L40 S | 2 · наступний adj:f:v_naz, наступний adj:f:v_kly | наступний 129965 насту́пна | ok насту́пна | 103 / 160 | наступний A1#2926 | clear | recorded |
| наступний | L40 | 3 · наступний adj:m:v_naz, наступний adj:m:v_zna:rinanim, наступний adj:m:v_kly | наступний 129965 насту́пний | ok насту́пний | 103 / 63,64 | наступний A1#2926 | clear | recorded |
| національність | L14 S | 2 · національність noun:inanim:f:v_naz, національність noun:inanim:f:v_zna | національність 130861 націона́льність | ok націона́льність | 26,68 / — | національність A1#2918 | clear | recorded |
| наш | L12 S | 3 · наш adj:m:v_naz:pron:pos, наш adj:m:v_zna:rinanim:pron:pos, наш adj:m:v_kly:pron:pos | наш 131070 наш | invalid_input | 110 / 23,54,110,161 | наш A1#2916 | clear | recorded |
| наша | L12 S | 2 · наш adj:f:v_naz:pron:pos, наш adj:f:v_kly:pron:pos | наш 131070 на́ша | ok на́ша | 110 / 155,161,167 | наш A1#2916 | clear | recorded |
| наше | L12 S | 3 · наш adj:n:v_naz:pron:pos, наш adj:n:v_zna:pron:pos, наш adj:n:v_kly:pron:pos | наш 131070 на́ше | ok на́ше | 110 / 158,161,167 | наш A1#2916 | clear | recorded |
| наші | L12 S | 5 · наш adj:p:v_naz:pron:pos, наш adj:p:v_zna:rinanim:pron:pos, наш adj:p:v_kly:pron:pos, наші noun:anim:p:v_naz:ns:pron:pos, наші noun:anim:p:v_kly:ns:pron:pos | наш 131070 на́ші • наші not_found | ok на́ші | 110 / 158,161 | наш A1#2916 • наші — | clear | recorded |
| не | L10 S | 1 · не part | не 131284 не | invalid_input | 44 / 7,9,10,11 | не A1#2914 | clear | recorded |
| небо | L03 | 3 · небо noun:inanim:n:v_naz, небо noun:inanim:n:v_zna, небо noun:inanim:n:v_kly | небо 131511 не́бо | ok не́бо | 68 / 158,159,160,161 | небо A1#2908 | clear | recorded |
| недоконаного | S | 3 · недоконаний adj:m:v_rod, недоконаний adj:m:v_zna:ranim, недоконаний adj:n:v_rod | недоконаний 133003 недоко́наного | ok недоко́наного | 5,103 / 11,115 | недоконаний B1#2883 | clear | recorded |
| неділю | L27 | 1 · неділя noun:inanim:f:v_zna | неділя 132739 неді́лю | ok неді́лю | 4,68 / — | неділя A1#2887 | clear | recorded |
| неділя | L27 S | 1 · неділя noun:inanim:f:v_naz | неділя 132739 неді́ля | ok неді́ля | 4,68 / — | неділя A1#2887 | clear | recorded |
| незалежності | L61 | 6 · незалежність noun:inanim:f:v_rod, незалежність noun:inanim:f:v_dav, незалежність noun:inanim:f:v_mis, незалежність noun:inanim:p:v_naz, незалежність noun:inanim:p:v_zna, незалежність noun:inanim:p:v_kly | незалежність 133549 незале́жності | ok незале́жності | 52,68 / 50,52,55,95 | незалежність A2#2873 | clear | recorded |
| незалежність | L61 | 2 · незалежність noun:inanim:f:v_naz, незалежність noun:inanim:f:v_zna | незалежність 133549 незале́жність | ok незале́жність | 26,68 / 66 | незалежність A2#2873 | clear | recorded |
| незнайомець | S | 1 · незнайомець noun:anim:m:v_naz | незнайомець 133917 незнайо́мець | ok незнайо́мець | 26,68 / — | незнайомець — | clear | recorded |
| незнайомка | S | 1 · незнайомка noun:anim:f:v_naz | незнайомка 133920 незнайо́мка | ok незнайо́мка | 68 / — | незнайомка — | clear | recorded |
| немає | L12 | 1 · немає noninfl:predic | немає 134463 нема́є | ok нема́є | 4 / 9,23,27,29 | немає A1#2859 | clear | recorded |
| ненаголошених | S | 3 · ненаголошений adj:p:v_rod, ненаголошений adj:p:v_zna:ranim, ненаголошений adj:p:v_mis | ненаголошений 134664 ненаголо́шених | ok ненаголо́шених | 5,103 / — | ненаголошений — | clear | recorded |
| ненаголошеній | S | 2 · ненаголошений adj:f:v_dav, ненаголошений adj:f:v_mis | ненаголошений 134664 ненаголо́шеній | ok ненаголо́шеній | 5,103 / — | ненаголошений — | clear | recorded |
| непогано | L08 | 1 · непогано adv:predic | непогано 135406 непога́но | ok непога́но | 5,41 / — | непогано A1#2839 | clear | recorded |
| нова | S | 2 · новий adj:f:v_naz:compb, новий adj:f:v_kly:compb | новий 8 no form, 138231 нова́ | ok нова́ | 103 / 50,155 | новий A1#2765 | clear | recorded |
| новий | L18 S | 3 · новий adj:m:v_naz:compb, новий adj:m:v_zna:rinanim:compb, новий adj:m:v_kly:compb | новий 8 Но́вий, 138231 нови́й | ok нови́й | 103 / 25,52,53,101 | новий A1#2765 | clear | recorded |
| нового | L45 | 4 · нове noun:inanim:n:v_rod, новий adj:m:v_rod:compb, новий adj:m:v_zna:ranim:compb, новий adj:n:v_rod:compb | нове 138218 Ново́го • новий 8 Но́вого, 138231 ново́го | ok ново́го | 5,68,103 / 167 | нове B2#2766 • новий A1#2765 | clear | recorded |
| новому | L45 | 6 · нове noun:inanim:n:v_dav, нове noun:inanim:n:v_mis, новий adj:m:v_dav:compb, новий adj:m:v_mis:compb, новий adj:n:v_dav:compb, новий adj:n:v_mis:compb | нове 138218 Ново́му • новий 8 Но́вому, 138231 ново́му | ok ново́му | 68,103 / — | нове B2#2766 • новий A1#2765 | clear | recorded |
| нові | L21 | 3 · новий adj:p:v_naz:compb, новий adj:p:v_zna:rinanim:compb, новий adj:p:v_kly:compb | новий 8 no form, 138231 нові́ | ok нові́ | 103 / 49 | новий A1#2765 | clear | recorded |
| новій | S | 2 · новий adj:f:v_dav:compb, новий adj:f:v_mis:compb | новий 8 no form, 138231 нові́й | ok нові́й | 103 / 161 | новий A1#2765 | clear | recorded |
| нога | L52 | 1 · нога noun:inanim:f:v_naz | нога 138997 нога́ | ok нога́ | 5,68 / 9,14,66,73 | нога A1#2761 | clear | recorded |
| ноги | L52 | 4 · нога noun:inanim:f:v_rod, нога noun:inanim:p:v_naz, нога noun:inanim:p:v_zna, нога noun:inanim:p:v_kly | нога 138997 но́ги/ноги́ | ambiguous но́ги ноги́ → но́ги нога Case=Nom,Gender=Fem,Number=Plur,upos=NOUN ok но́ги | 5,68 / 25,41,158 | нога A1#2761 | clear | recorded |
| ножі | L20 S | 4 · ніж noun:inanim:m:v_mis, ніж noun:inanim:p:v_naz, ніж noun:inanim:p:v_zna, ніж noun:inanim:p:v_kly | ніж 137796 ножі́, 137797 no form | ok ножі́ | 68 / 88 | ніж A1#2785,A1#2786 | clear | recorded |
| номер | L16 S | 2 · номер noun:inanim:m:v_naz, номер noun:inanim:m:v_zna | номер 139071 но́мер | ok но́мер | 68 / — | номер A1#2759 | clear | recorded |
| норм | S | 1 · норма noun:inanim:p:v_rod | норма 139160 норм | invalid_input | 68 / — | норма B1#2758 | clear | recorded |
| нуль | L16 | 2 · нуль noun:inanim:m:v_naz, нуль noun:inanim:m:v_zna | нуль 139504 нуль | invalid_input | 26,68 / — | нуль A1#2741 | clear | recorded |
| нього | L18 | 4 · він noun:unanim:m:v_rod:pron:pers:3, він noun:unanim:m:v_zna:pron:pers:3, воно noun:unanim:n:v_rod:pron:pers:3, воно noun:unanim:n:v_zna:pron:pers:3 | він 43617 parse_error • воно 46532 parse_error • §108 | pending → §108 ньо́го | 5,26,108 / 2,7,23,40 | він A1#5223 • воно A1#5137 | clear | recorded |
| ні | L10 S | 1 · ні part | ні 137723 ні | invalid_input | 44 / 41,44,114,157 | ні A1#2791 | clear | recorded |
| ніж | L20 S | 3 · ніж conj:subord, ніж noun:inanim:m:v_naz, ніж noun:inanim:m:v_zna | ніж 137796 ніж, 137797 ніж | invalid_input | 43,68 / 43,84,146,158 | ніж A1#2785,A1#2786 | clear | recorded |
| Ніколь | S | 17 · Ніколь noun:anim:f:v_naz:prop:fname:up92, Ніколь noun:anim:f:v_zna:prop:fname:up92, Ніколь noun:anim:m:v_naz:prop:lname, Ніколь noun:anim:f:v_naz:nv:prop:fname:up92, Ніколь noun:anim:f:v_rod:nv:prop:fname:up92, Ніколь noun:anim:f:v_dav:nv:prop:fname:up92, Ніколь noun:anim:f:v_zna:nv:prop:fname:up92, Ніколь noun:anim:f:v_oru:nv:prop:fname:up92, Ніколь noun:anim:f:v_mis:nv:prop:fname:up92, Ніколь noun:anim:f:v_kly:nv:prop:fname:up92, Ніколь noun:anim:f:v_naz:nv:prop:lname, Ніколь noun:anim:f:v_rod:nv:prop:lname, Ніколь noun:anim:f:v_dav:nv:prop:lname, Ніколь noun:anim:f:v_zna:nv:prop:lname, Ніколь noun:anim:f:v_oru:nv:prop:lname, Ніколь noun:anim:f:v_mis:nv:prop:lname, Ніколь noun:anim:f:v_kly:nv:prop:lname | Ніколь 137899 ніко́ль | ok Ніко́ль | 26,49,68 / 66,140 | Ніколь — | clear | recorded |
| о | L01 S | 2 · о intj, о prep | о 139709 о, 139710 о | invalid_input | 42,45 / 8,9,10,11 | о A1#2737,A1#2738 | clear | symbol or fragment |
| об'єкт | S | 2 · об'єкт noun:inanim:m:v_naz, об'єкт noun:inanim:m:v_zna | об'єкт 140540 об'є́кт | ok об'є́кт | 4,7,68 / — | об'єкт — | clear | recorded |
| об'єкти | S | 3 · об'єкт noun:inanim:p:v_naz, об'єкт noun:inanim:p:v_zna, об'єкт noun:inanim:p:v_kly | об'єкт 140540 об'є́кти | ok об'є́кти | 4,7,68 / — | об'єкт — | clear | recorded |
| об'єму | S | 3 · об'єм noun:inanim:m:v_rod, об'єм noun:inanim:m:v_dav, об'єм noun:inanim:m:v_mis | об'єм 140560 об'є́му | ok об'є́му | 4,7,68 / — | об'єм — | clear | recorded |
| обережно | L40 S | 1 · обережно adv:compb | обережно 140472 обере́жно | ok обере́жно | 41 / — | обережно A2#2732 | clear | recorded |
| обираємо | L36 | 1 · обирати verb:imperf:pres:p:1 | обирати 140667 обира́ємо | ok обира́ємо | 4,115 / — | обирати B1#2724 | clear | recorded |
| обмеженим | S | 3 · обмежений adj:m:v_oru:adjp:pasv:perf:compb, обмежений adj:n:v_oru:adjp:pasv:perf:compb, обмежений adj:p:v_dav:adjp:pasv:perf:compb | обмежений 141569 обме́женим, 141570 обме́женим, 141571 обме́женим | ok обме́женим | 103 / — | обмежений — | clear | recorded |
| обмеженого | S | 3 · обмежений adj:m:v_rod:adjp:pasv:perf:compb, обмежений adj:m:v_zna:ranim:adjp:pasv:perf:compb, обмежений adj:n:v_rod:adjp:pasv:perf:compb | обмежений 141569 обме́женого, 141570 обме́женого, 141571 обме́женого | ok обме́женого | 5,103 / — | обмежений — | clear | recorded |
| обмін | L37 | 2 · обмін noun:inanim:m:v_naz, обмін noun:inanim:m:v_zna | обмін 141670 о́бмін | ok о́бмін | 68 / 41 | обмін B1#2710 | clear | recorded |
| обміну | L37 S | 3 · обмін noun:inanim:m:v_rod, обмін noun:inanim:m:v_dav, обмін noun:inanim:m:v_mis | обмін 141670 о́бміну | ok о́бміну | 68 / 54 | обмін B1#2710 | clear | recorded |
| обід | L25 | 4 · обід noun:inanim:m:v_naz:xp1, обід noun:inanim:m:v_zna:xp1, обід noun:inanim:m:v_naz:xp2, обід noun:inanim:m:v_zna:xp2 | обід 140714 о́бід, 140715 обі́д | ambiguous о́бід обі́д → обі́д обід Gender=Masc,Number=Sing,upos=NOUN ambiguous о́бід/обі́д · select обі́д (140715, meal) | 68 / — | обід A1#2723 | clear | recorded |
| обідати | L25 | 1 · обідати verb:imperf:inf | обідати 140718 обі́дати | ok обі́дати | 118 / — | обідати A1#2722 | clear | recorded |
| обідня | L25 S | 3 · обідній adj:f:v_naz, обідній adj:f:v_kly, обідня noun:inanim:f:v_naz | обідній 140726 обі́дня • обідня 140729 обі́дня | ok обі́дня | 4,68,103 / — | обідній A2#2721 • обідня — | clear | recorded |
| обідній | L25 | 6 · обідній adj:m:v_naz, обідній adj:m:v_zna:rinanim, обідній adj:m:v_kly, обідній adj:f:v_dav, обідній adj:f:v_mis, обідніти verb:perf:impr:s:2 | обідній 140726 обі́дній • обідніти 140728 обідні́й | ambiguous обі́дній обідні́й → обі́дній обідній upos=ADJ ok обі́дній | 103,116 / 102 | обідній A2#2721 • обідніти — | clear | recorded |
| овочі | L47 S | 4 · овоч noun:inanim:m:v_mis, овоч noun:inanim:p:v_naz, овоч noun:inanim:p:v_zna, овоч noun:inanim:p:v_kly | овоч 143655 о́вочі | ok о́вочі | 68 / — | овоч A1#2691 | clear | recorded |
| оголошення | L46 S | 7 · оголошення noun:inanim:n:v_naz, оголошення noun:inanim:n:v_rod, оголошення noun:inanim:n:v_zna, оголошення noun:inanim:n:v_kly, оголошення noun:inanim:p:v_naz, оголошення noun:inanim:p:v_zna, оголошення noun:inanim:p:v_kly | оголошення 143893 оголо́шення | ok оголо́шення | 4,5,68 / — | оголошення A2#2685 | clear | recorded |
| огірки | L47 | 3 · огірок noun:inanim:p:v_naz, огірок noun:inanim:p:v_zna, огірок noun:inanim:p:v_kly | огірок 143772 огірки́ | ok огірки́ | 5,68 / — | огірок A1#2689 | clear | recorded |
| огірок | L47 | 2 · огірок noun:inanim:m:v_naz, огірок noun:inanim:m:v_zna | огірок 143772 огіро́к | ok огіро́к | 5,68 / 59 | огірок A1#2689 | clear | recorded |
| один | L12 | 2 · один numr:m:v_naz, один numr:m:v_zna:rinanim | один 144448 оди́н | ok оди́н | 105 / 25,30,33,35 | один A1#2682 | clear | recorded |
| одинадцяти | stress | 3 · одинадцять numr:p:v_rod, одинадцять numr:p:v_dav, одинадцять numr:p:v_mis | одинадцять 144458 одинадцяти́ | ok одинадцяти́ | 4,105 / — | одинадцять A1#2680 | clear | recorded |
| одинадцять | L17 | 2 · одинадцять numr:p:v_naz, одинадцять numr:p:v_zna | одинадцять 144458 одина́дцять | ok одина́дцять | 4,26,105 / 38,105 | одинадцять A1#2680 | clear | recorded |
| одиниці | S | 6 · одиниця noun:inanim:f:v_rod, одиниця noun:inanim:f:v_dav, одиниця noun:inanim:f:v_mis, одиниця noun:inanim:p:v_naz, одиниця noun:inanim:p:v_zna, одиниця noun:inanim:p:v_kly | одиниця 144468 одини́ці | ok одини́ці | 68 / 36,50,158 | одиниця — | clear | recorded |
| одна | L49 | 1 · один numr:f:v_naz | один 144448 одна́ | ok одна́ | 105 / 35,47,105,107 | один A1#2682 | clear | recorded |
| однини | S | 1 · однина noun:inanim:f:v_rod | однина 144917 однини́ | ok однини́ | 68 / 9,10,12,13 | однина A1#2674 | clear | recorded |
| однині | S | 2 · однина noun:inanim:f:v_dav, однина noun:inanim:f:v_mis | однина 144917 однині́ | ok однині́ | 68 / 67 | однина A1#2674 | clear | recorded |
| одяг | L21 S | 3 · одяг noun:inanim:m:v_naz, одяг noun:inanim:m:v_zna, одягти verb:perf:past:m | одяг 146074 о́дяг • одягти 146090 одя́г | ambiguous о́дяг одя́г → о́дяг одяг Gender=Masc,Number=Sing,upos=NOUN ok о́дяг | 4,5,68,115 / — | одяг A1#2655 • одягти — | clear | recorded |
| озеро | L55 S | 3 · озеро noun:inanim:n:v_naz, озеро noun:inanim:n:v_zna, озеро noun:inanim:n:v_kly | озеро 146286 О́зеро, 146287 О́зеро, 146288 о́зеро | ok о́зеро | 68 / 50,55,62,149 | озеро A2#2649 | clear | recorded |
| ознайомлення | S | 7 · ознайомлення noun:inanim:n:v_naz, ознайомлення noun:inanim:n:v_rod, ознайомлення noun:inanim:n:v_zna, ознайомлення noun:inanim:n:v_kly, ознайомлення noun:inanim:p:v_naz, ознайомлення noun:inanim:p:v_zna, ознайомлення noun:inanim:p:v_kly | ознайомлення 146356 ознайо́млення | ok ознайо́млення | 4,68 / — | ознайомлення — | clear | recorded |
| ознак | S | 1 · ознака noun:inanim:p:v_rod | ознака 146362 озна́к | ok озна́к | 68 / — | ознака B2#2644 | clear | recorded |
| ознаки | S | 4 · ознака noun:inanim:f:v_rod, ознака noun:inanim:p:v_naz, ознака noun:inanim:p:v_zna, ознака noun:inanim:p:v_kly | ознака 146362 озна́ки | ok озна́ки | 68 / 31,33,35,44 | ознака B2#2644 | clear | recorded |
| ознаку | S | 1 · ознака noun:inanim:f:v_zna | ознака 146362 озна́ку | ok озна́ку | 68 / 44 | ознака B2#2644 | clear | recorded |
| Океанія | L42 | 1 · Океанія noun:inanim:f:v_naz:prop:geo | Океанія 146539 Океа́нія | ok Океа́нія | 4,50,68,152 / — | Океанія — | clear | recorded |
| оклична | S | 2 · окличний adj:f:v_naz, окличний adj:f:v_kly | окличний 146656 окли́чна | ok окли́чна | 103 / — | окличний — | clear | recorded |
| око | L18 | 3 · око noun:inanim:n:v_naz, око noun:inanim:n:v_zna, око noun:inanim:n:v_kly | око 146673 о́ко, 146674 о́ко | ok о́ко | 68 / 40,41,63,92 | око A1#2639 | clear | recorded |
| окремі | S | 3 · окремий adj:p:v_naz, окремий adj:p:v_zna:rinanim, окремий adj:p:v_kly | окремий 146799 окре́мі | ok окре́мі | 103 / 22,40,41,67 | окремий B1#2638 | clear | recorded |
| окреслення | S | 7 · окреслення noun:inanim:n:v_naz, окреслення noun:inanim:n:v_rod, окреслення noun:inanim:n:v_zna, окреслення noun:inanim:n:v_kly, окреслення noun:inanim:p:v_naz, окреслення noun:inanim:p:v_zna, окреслення noun:inanim:p:v_kly | окреслення 146807 окре́слення | ok окре́слення | 4,68 / — | окреслення — | clear | recorded |
| Оксана | S | 1 · Оксана noun:anim:f:v_naz:prop:fname | Оксана 146930 Окса́на | ok Окса́на | 49,68 / 143,163 | Оксана — | hit | recorded |
| Оксану | S | 1 · Оксана noun:anim:f:v_zna:prop:fname | Оксана 146930 Окса́ну | ok Окса́ну | 49,68 / — | Оксана — | hit | recorded |
| Оксані | S | 2 · Оксана noun:anim:f:v_dav:prop:fname, Оксана noun:anim:f:v_mis:prop:fname | Оксана 146930 Окса́ні | ok Окса́ні | 49,68 / — | Оксана — | hit | recorded |
| Олена | S | 2 · Олена noun:anim:f:v_naz:prop:fname, Олена noun:inanim:f:v_naz:prop:geo | Олена 147206 Оле́на, 147207 Оле́на | ok Оле́на | 49,50,68,152 / 161 | Олена — | clear | recorded |
| Олено | S | 2 · Олена noun:anim:f:v_kly:prop:fname, Олена noun:inanim:f:v_kly:prop:geo | Олена 147206 Оле́но, 147207 Оле́но | ok Оле́но | 49,50,68,152 / — | Олена — | hit | recorded |
| олівець | L10 S | 2 · олівець noun:inanim:m:v_naz, олівець noun:inanim:m:v_zna | олівець 147317 оліве́ць | ok оліве́ць | 26,68 / 9,84 | олівець A1#2628 | clear | recorded |
| он | L12 | 1 · он part | он 147723 он | invalid_input | 44 / 23,45,144,149 | он B1#2622 | clear | recorded |
| опис | S | 2 · опис noun:inanim:m:v_naz, опис noun:inanim:m:v_zna | опис 148207 о́пис | ok о́пис | 68 / 155 | опис A2#2608 | clear | recorded |
| описати | S | 1 · описати verb:perf:inf | описати 148210 описа́ти | ok описа́ти | 118 / — | описати B1#2607 | clear | recorded |
| описувати | S | 1 · описувати verb:imperf:inf | описувати 148220 опи́сувати | ok опи́сувати | 118 / — | описувати A2#2606 | clear | recorded |
| описів | S | 1 · опис noun:inanim:p:v_rod | опис 148207 о́писів | ok о́писів | 68 / — | опис A2#2608 | clear | recorded |
| опорою | S | 1 · опора noun:inanim:f:v_oru | опора 148523 опо́рою | ok опо́рою | 4,68 / — | опора — | clear | recorded |
| організація | S | 1 · організація noun:inanim:f:v_naz | організація 148994 організа́ція | ok організа́ція | 4,5,68 / 47,54,66 | організація B1#2592 | clear | recorded |
| оригінальних | S | 3 · оригінальний adj:p:v_rod:compb, оригінальний adj:p:v_zna:ranim:compb, оригінальний adj:p:v_mis:compb | оригінальний 149194 оригіна́льних | ok оригіна́льних | 5,26,103 / 46,163 | оригінальний B1#2582 | clear | recorded |
| орфоепія | S | 1 · орфоепія noun:inanim:f:v_naz | орфоепія 149525 орфое́пія | ok орфое́пія | 4,68 / — | орфоепія — | clear | recorded |
| освіта | L22 | 1 · освіта noun:inanim:f:v_naz | освіта 149664 осві́та, 149665 осві́та | ok осві́та | 68 / 40,155 | освіта B1#2574 | clear | recorded |
| освітні | S | 3 · освітній adj:p:v_naz, освітній adj:p:v_zna:rinanim, освітній adj:p:v_kly | освітній 149685 осві́тні | ok осві́тні | 103 / — | освітній — | clear | recorded |
| освіту | S | 1 · освіта noun:inanim:f:v_zna | освіта 149664 осві́ту, 149665 осві́ту | ok осві́ту | 68 / — | освіта B1#2574 | clear | recorded |
| основних | S | 3 · основний adj:p:v_rod:compb, основний adj:p:v_zna:ranim:compb, основний adj:p:v_mis:compb | основний 150260 осно́вних, 150261 основни́х | ambiguous осно́вних основни́х | 103 / 33,47 | основний A2#2568 | clear | choice <!-- VERIFY --> |
| основну | S | 1 · основний adj:f:v_zna:compb | основний 150260 осно́вну, 150261 основну́ | ambiguous осно́вну основну́ → основний Case=Acc,Gender=Fem,Number=Sing,upos=ADJ ambiguous осно́вну/основну́ | 103 / — | основний A2#2568 | clear | choice <!-- VERIFY --> |
| основні | S | 3 · основний adj:p:v_naz:compb, основний adj:p:v_zna:rinanim:compb, основний adj:p:v_kly:compb | основний 150260 осно́вні, 150261 основні́ | ambiguous осно́вні основні́ | 103 / 47,144 | основний A2#2568 | clear | choice <!-- VERIFY --> |
| основою | S | 1 · основа noun:inanim:f:v_oru | основа 150255 Осно́вою, 150256 осно́вою | ok осно́вою | 4,68 / 9,40,41,67 | основа B1#2569 | clear | recorded |
| особа | S | 2 · особа noun:anim:f:v_naz, особа noun:inanim:f:v_naz | особа 150281 осо́ба | ok осо́ба | 68 / 9,35,82 | особа A2#2566,A2#2567 | clear | recorded |
| особи | S | 8 · особа noun:anim:f:v_rod, особа noun:anim:p:v_naz, особа noun:anim:p:v_zna:rare, особа noun:anim:p:v_kly, особа noun:inanim:f:v_rod, особа noun:inanim:p:v_naz, особа noun:inanim:p:v_zna, особа noun:inanim:p:v_kly | особа 150281 осо́би | ok осо́би | 68 / 17,36,46,60 | особа A2#2566,A2#2567 | clear | recorded |
| особистими | S | 1 · особистий adj:p:v_oru:compb | особистий 150286 особи́стими | ok особи́стими | 103 / — | особистий — | clear | recorded |
| особистих | S | 3 · особистий adj:p:v_rod:compb, особистий adj:p:v_zna:ranim:compb, особистий adj:p:v_mis:compb | особистий 150286 особи́стих | ok особи́стих | 103 / — | особистий — | clear | recorded |
| особливо | S | 1 · особливо adv:compb | особливо 150296 особли́во | ok особли́во | 41 / 41,158,159,161 | особливо A2#2561 | clear | recorded |
| особливостей | S | 1 · особливість noun:inanim:p:v_rod | особливість 150294 особли́востей | ok особли́востей | 68 / 129,158 | особливість B2#2562 | clear | recorded |
| особових | S | 3 · особовий adj:p:v_rod, особовий adj:p:v_zna:ranim, особовий adj:p:v_mis | особовий 150300 особо́вих | ok особо́вих | 103 / 14,22,32,49 | особовий B1#2559 | clear | recorded |
| особові | S | 3 · особовий adj:p:v_naz, особовий adj:p:v_zna:rinanim, особовий adj:p:v_kly | особовий 150300 особо́ві | ok особо́ві | 103 / 66,67,108,115 | особовий B1#2559 | clear | recorded |
| особу | S | 2 · особа noun:anim:f:v_zna, особа noun:inanim:f:v_zna | особа 150281 осо́бу | ok осо́бу | 68 / — | особа A2#2566,A2#2567 | clear | recorded |
| останнє | S | 6 · останнє noun:inanim:n:v_naz, останнє noun:inanim:n:v_zna, останнє noun:inanim:n:v_kly, останній adj:n:v_naz:compb, останній adj:n:v_zna:compb, останній adj:n:v_kly:compb | останнє not_found • останній 150426 оста́ннє | ok оста́ннє | 4,68,103 / 4,41,155 | останнє B2#2558 • останній A2#2557 | clear | recorded |
| останні | S | 3 · останній adj:p:v_naz:compb, останній adj:p:v_zna:rinanim:compb, останній adj:p:v_kly:compb | останній 150426 оста́нні | ok оста́нні | 103 / 161 | останній A2#2557 | clear | recorded |
| останній | L21 | 5 · останній adj:m:v_naz:compb, останній adj:m:v_zna:rinanim:compb, останній adj:m:v_kly:compb, останній adj:f:v_dav:compb, останній adj:f:v_mis:compb | останній 150426 оста́нній | ok оста́нній | 103 / 35,40,102,158 | останній A2#2557 | clear | recorded |
| Остап | L07 S | 1 · Остап noun:anim:m:v_naz:prop:fname | Остап 150428 Оста́п | ok Оста́п | 49,68 / 23,158,162 | Остап — | hit | recorded |
| Остапе | L34 S | 1 · Остап noun:anim:m:v_kly:prop:fname | Остап 150428 Оста́пе | ok Оста́пе | 49,68 / 45,156 | Остап — | hit | recorded |
| ось | L10 S | 1 · ось part | ось 150797 ось | invalid_input | 26,44 / 41,46,158,161 | ось A1#2555 | clear | recorded |
| осінь | L28 | 2 · осінь noun:inanim:f:v_naz, осінь noun:inanim:f:v_zna | осінь 149928 о́сінь | ok о́сінь | 26,68 / 9,29,95,158 | осінь A1#2570 | clear | recorded |
| оточення | S | 7 · оточення noun:inanim:n:v_naz, оточення noun:inanim:n:v_rod, оточення noun:inanim:n:v_zna, оточення noun:inanim:n:v_kly, оточення noun:inanim:p:v_naz, оточення noun:inanim:p:v_zna, оточення noun:inanim:p:v_kly | оточення 151085 ото́чення | ok ото́чення | 4,68 / 50 | оточення — | clear | recorded |
| отримати | S | 1 · отримати verb:perf:inf | отримати 151099 отри́мати | ok отри́мати | 118 / — | отримати A1#2547 | clear | recorded |
| офіс | L25 S | 2 · офіс noun:inanim:m:v_naz, офіс noun:inanim:m:v_zna | офіс 151322 о́фіс | ok о́фіс | 68 / — | офіс A1#2544 | clear | recorded |
| офіціант | S | 1 · офіціант noun:anim:m:v_naz | офіціант 151344 офіціа́нт | ok офіціа́нт | 68 / — | офіціант A1#2541 | clear | recorded |
| охоплення | S | 7 · охоплення noun:inanim:n:v_naz, охоплення noun:inanim:n:v_rod, охоплення noun:inanim:n:v_zna, охоплення noun:inanim:n:v_kly, охоплення noun:inanim:p:v_naz, охоплення noun:inanim:p:v_zna, охоплення noun:inanim:p:v_kly | охоплення 151522 охо́плення | ok охо́плення | 4,68 / — | охоплення — | clear | recorded |
| очі | L18 S | 3 · око noun:inanim:p:v_naz, око noun:inanim:p:v_zna, око noun:inanim:p:v_kly | око 146673 о́чі, 146674 no form | ok о́чі | 68 / 23,24,45,88 | око A1#2639 | clear | recorded |
| п | L03 | 0 · 0 | п not_found | invalid_input | 45 / 7,9,18,23 | п — | hit | symbol or fragment |
| п'ятдесят | L49 | 2 · п'ятдесят numr:p:v_naz, п'ятдесят numr:p:v_zna | п'ятдесят 196024 п'ятдеся́т | ok п'ятдеся́т | 4,7,105 / 38,105,161 | п'ятдесят — | clear | recorded |
| п'ятий | L26 | 3 · п'ятий adj:m:v_naz:numr, п'ятий adj:m:v_zna:rinanim:numr, п'ятий adj:m:v_kly:numr | п'ятий 196098 п'я́тий | ok п'я́тий | 4,7,106 / 106 | п'ятий — | clear | recorded |
| п'ятнадцять | L17 | 2 · п'ятнадцять numr:p:v_naz, п'ятнадцять numr:p:v_zna | п'ятнадцять 196222 п'ятна́дцять | ok п'ятна́дцять | 4,7,26,105 / 105 | п'ятнадцять — | clear | recorded |
| п'ятницю | L27 | 1 · п'ятниця noun:inanim:f:v_zna | п'ятниця 196226 П'я́тницю, 196227 п'я́тницю | ok п'я́тницю | 4,7,68 / — | п'ятниця — | clear | recorded |
| п'ятниця | L27 | 1 · п'ятниця noun:inanim:f:v_naz | п'ятниця 196226 П'я́тниця, 196227 п'я́тниця | ok п'я́тниця | 4,7,68 / 53 | п'ятниця — | clear | recorded |
| п'ять | L16 S | 2 · п'ять numr:p:v_naz, п'ять numr:p:v_zna | п'ять 196249 п'ять | invalid_input | 4,7,26,105 / 4,7,105,107 | п'ять — | clear | recorded |
| пакет | L45 | 2 · пакет noun:inanim:m:v_naz, пакет noun:inanim:m:v_zna | пакет 152525 паке́т | ok паке́т | 68 / — | пакет A2#2526 | clear | recorded |
| палац | L42 S | 2 · палац noun:inanim:m:v_naz, палац noun:inanim:m:v_zna | палац 152680 пала́ц | ok пала́ц | 68 / 27,55,67 | палац B1#2522 | clear | recorded |
| палець | L20 S | 2 · палець noun:inanim:m:v_naz, палець noun:inanim:m:v_zna | палець 152839 па́лець | ok па́лець | 26,68 / 26 | палець A2#2521 | clear | recorded |
| палити | L50 S | 1 · палити verb:imperf:inf | палити 152881 пали́ти, 152882 пали́ти | ok пали́ти | 118 / — | палити B1#2520 | clear | recorded |
| пальто | L43 | 3 · пальто noun:inanim:n:v_naz, пальто noun:inanim:n:v_zna, пальто noun:inanim:n:v_kly | пальто 153032 пальто́ | ok пальто́ | 26,68 / 140 | пальто A1#2516 | clear | recorded |
| пальці | L20 S | 4 · палець noun:inanim:m:v_mis, палець noun:inanim:p:v_naz, палець noun:inanim:p:v_zna, палець noun:inanim:p:v_kly | палець 152839 па́льці | ok па́льці | 26,68 / 26 | палець A2#2521 | clear | recorded |
| пам'ятка | L42 | 3 · пам'ятка noun:inanim:f:v_naz, пам'яткий adj:f:v_naz, пам'яткий adj:f:v_kly | пам'ятка 153132 па́м'ятка • пам'яткий 153133 пам'ятка́ | ambiguous па́м'ятка пам'ятка́ → па́м'ятка пам'ятка Gender=Fem,Number=Sing,upos=NOUN ok па́м'ятка | 4,7,68,103 / — | пам'ятка — • пам'яткий — | clear | recorded |
| пан | L62 | 1 · пан noun:anim:m:v_naz | пан 153158 пан | invalid_input | 68 / 35,49,62,146 | пан A1#2510 | clear | recorded |
| пане | L62 S | 2 · пан noun:anim:m:v_kly, паня noun:anim:f:v_kly:xp2 | пан 153158 па́не • паня 153567 па́не, 153568 no form | ok па́не | 68 / 87 | пан A1#2510 • паня — | clear | recorded |
| пані | L62 S | 21 · пан noun:anim:m:v_mis, пані noun:anim:f:v_naz:nv, пані noun:anim:f:v_rod:nv, пані noun:anim:f:v_dav:nv, пані noun:anim:f:v_zna:nv, пані noun:anim:f:v_oru:nv, пані noun:anim:f:v_mis:nv, пані noun:anim:f:v_kly:nv, пані noun:anim:p:v_naz:nv, пані noun:anim:p:v_rod:nv, пані noun:anim:p:v_dav:nv, пані noun:anim:p:v_zna:nv, пані noun:anim:p:v_oru:nv, пані noun:anim:p:v_mis:nv, пані noun:anim:p:v_kly:nv, паня noun:anim:f:v_rod:xp2, паня noun:anim:f:v_dav:xp2, паня noun:anim:f:v_mis:xp2, паня noun:anim:p:v_naz:xp2, паня noun:anim:p:v_zna:rare:xp2, паня noun:anim:p:v_kly:xp2 | пан 153158 no form • пані 153267 па́ні • паня 153567 па́ні, 153568 no form | ok па́ні | 68 / 74,155,158 | пан A1#2510 • пані A1#2509 • паня — | clear | recorded |
| папір | L50 | 4 · папір noun:inanim:m:v_naz:xp1, папір noun:inanim:m:v_zna:xp1, папір noun:inanim:m:v_naz:xp2, папір noun:inanim:m:v_zna:xp2 | папір 153614 папі́р, 153615 папі́р | ok папі́р | 68 / 9,23,67 | папір A1#2502 | clear | recorded |
| пара | L21 | 2 · пара noun:inanim:f:v_naz:xp1, пара noun:inanim:f:v_naz:predic:xp2 | пара 153704 Пара́, 153705 Пара́, 153706 па́ра, 153707 parse_error, 153708 па́ра | ok па́ра | 68 / 35 | пара A2#2499 | clear | recorded |
| парк | L32 S | 2 · парк noun:inanim:m:v_naz, парк noun:inanim:m:v_zna | парк 154099 парк | invalid_input | 68 / 50 | парк A1#2491 | clear | recorded |
| парку | L32 S | 6 · парк noun:inanim:m:v_rod, парк noun:inanim:m:v_dav, парк noun:inanim:m:v_mis, парк noun:inanim:m:v_kly, парка noun:inanim:f:v_zna, паркий adj:f:v_zna:compb | парк 154099 па́рку • парка 154100 па́рку, 154101 па́рку, 154102 па́рку • паркий 154121 парку́ | ambiguous па́рку парку́ → па́рку парк Case=Gen,Gender=Masc,Number=Sing,upos=NOUN ok па́рку | 68,103 / — | парк A1#2491 • парка — • паркий — | clear | recorded |
| парта | L10 | 1 · парта noun:inanim:f:v_naz | парта 154379 па́рта | ok па́рта | 68 / — | парта A2#2486 | clear | recorded |
| пасажир | L39 S | 1 · пасажир noun:anim:m:v_naz | пасажир 154627 пасажи́р | ok пасажи́р | 68 / 67,68 | пасажир A1#2480 | clear | recorded |
| пасажирка | S | 1 · пасажирка noun:anim:f:v_naz | пасажирка 154628 пасажи́рка | ok пасажи́рка | 68 / — | пасажирка A1#2479 | clear | recorded |
| паспорт | L36 | 2 · паспорт noun:inanim:m:v_naz, паспорт noun:inanim:m:v_zna | паспорт 154794 па́спорт | ok па́спорт | 68 / — | паспорт A1#2476 | clear | recorded |
| паста | L50 S | 1 · паста noun:inanim:f:v_naz | паста 154804 па́ста | ok па́ста | 68 / — | паста A1#2475 | clear | recorded |
| пацієнт | L53 S | 1 · пацієнт noun:anim:m:v_naz | пацієнт 155253 паціє́нт | ok паціє́нт | 4,68 / 130 | пацієнт A1#2467 | clear | recorded |
| пацієнтка | S | 1 · пацієнтка noun:anim:f:v_naz | пацієнтка 155254 паціє́нтка | ok паціє́нтка | 4,68 / — | пацієнтка A1#2466 | clear | recorded |
| пачка | L48 | 1 · пачка noun:inanim:f:v_naz | пачка 155283 па́чка | ok па́чка | 68 / — | пачка A2#2465 | clear | recorded |
| пачку | L48 | 1 · пачка noun:inanim:f:v_zna | пачка 155283 па́чку | ok па́чку | 68 / — | пачка A2#2465 | clear | recorded |
| певне | S | 4 · певне adv:insert:predic, певний adj:n:v_naz:compb, певний adj:n:v_zna:compb, певний adj:n:v_kly:compb | певне 155384 пе́вне • певний 155385 no form, 155386 пе́вне | ok пе́вне | 41,103 / — | певне — • певний B1#2463 | clear | recorded |
| перебування | S | 7 · перебування noun:inanim:n:v_naz, перебування noun:inanim:n:v_rod, перебування noun:inanim:n:v_zna, перебування noun:inanim:n:v_kly, перебування noun:inanim:p:v_naz, перебування noun:inanim:p:v_zna, перебування noun:inanim:p:v_kly | перебування 156125 перебува́ння, 156126 перебува́ння | ok перебува́ння | 4,68 / 161 | перебування B1#2445 | clear | recorded |
| переважно | S | 1 · переважно adv | переважно 156180 перева́жно | ok перева́жно | 41 / 8,9,23,25 | переважно B2#2442 | clear | recorded |
| перевіряємо | L38 | 1 · перевіряти verb:imperf:pres:p:1 | перевіряти 156425 перевіря́ємо | ok перевіря́ємо | 4,115 / 1 | перевіряти A2#2437 | clear | recorded |
| перед | S | 3 · перед noun:inanim:m:v_naz, перед noun:inanim:m:v_zna, перед prep | перед 156826 пе́ре́д, 156827 пе́ред | ambiguous пе́ре́д пе́ред → перед upos=ADP ok пе́ред | 42,68 / 7,8,9,10 | перед B1#2431,A2#2432 | clear | choice <!-- VERIFY --> |
| перелік | S | 2 · перелік noun:inanim:m:v_naz, перелік noun:inanim:m:v_zna | перелік 158120 пере́лік | ok пере́лік | 68 / 161,168 | перелік — | clear | recorded |
| переліку | S | 4 · перелік noun:inanim:m:v_rod, перелік noun:inanim:m:v_dav, перелік noun:inanim:m:v_mis, перелік noun:inanim:m:v_kly | перелік 158120 пере́ліку | ok пере́ліку | 68 / 144,146,158,159 | перелік — | clear | recorded |
| переміщення | S | 7 · переміщення noun:inanim:n:v_naz, переміщення noun:inanim:n:v_rod, переміщення noun:inanim:n:v_zna, переміщення noun:inanim:n:v_kly, переміщення noun:inanim:p:v_naz, переміщення noun:inanim:p:v_zna, переміщення noun:inanim:p:v_kly | переміщення 158453 перемі́щення | ok перемі́щення | 4,68 / — | переміщення — | clear | recorded |
| перенос | S | 2 · перенос noun:inanim:m:v_naz, перенос noun:inanim:m:v_zna | перенос 158732 перено́с | ok перено́с | 68 / 63 | перенос — | clear | recorded |
| переписати | S | 1 · переписати verb:perf:inf | переписати 159103 переписа́ти | ok переписа́ти | 118 / — | переписати A2#2402 | clear | recorded |
| перепитати | L09 | 1 · перепитати verb:perf:inf | перепитати 159117 перепита́ти | ok перепита́ти | 118 / — | перепитати — | clear | recorded |
| перерва | L25 S | 1 · перерва noun:inanim:f:v_naz | перерва 159532 пере́рва | ok пере́рва | 68 / — | перерва A1#2395 | clear | recorded |
| перетин | S | 2 · перетин noun:inanim:m:v_naz, перетин noun:inanim:m:v_zna | перетин 160353 пере́тин | ok пере́тин | 68 / — | перетин — | clear | recorded |
| перефразовує | S | 1 · перефразовувати verb:imperf:pres:s:3 | перефразовувати 160663 перефразо́вує | ok перефразо́вує | 4,115 / — | перефразовувати — | clear | recorded |
| перехрестя | L38 | 7 · перехрестя noun:inanim:n:v_naz, перехрестя noun:inanim:n:v_rod, перехрестя noun:inanim:n:v_zna, перехрестя noun:inanim:n:v_kly, перехрестя noun:inanim:p:v_naz, перехрестя noun:inanim:p:v_zna, перехрестя noun:inanim:p:v_kly | перехрестя 160780 Перехре́стя, 160781 перехре́стя | ok перехре́стя | 4,68 / — | перехрестя A2#2382 | clear | recorded |
| перукарня | L37 S | 1 · перукарня noun:inanim:f:v_naz | перукарня 161313 перука́рня | ok перука́рня | 4,68 / — | перукарня B1#2367 | clear | recorded |
| перша | L26 S | 2 · перший adj:f:v_naz:numr, перший adj:f:v_kly:numr | перший 161386 пе́рша | ok пе́рша | 106 / 25,35,40,106 | перший A1#2364 | clear | recorded |
| перше | L60 S | 7 · перше adv:compb, перше noun:inanim:n:v_naz, перше noun:inanim:n:v_zna, перше noun:inanim:n:v_kly, перший adj:n:v_naz:numr, перший adj:n:v_zna:numr, перший adj:n:v_kly:numr | перше 161378 пе́рше • перший 161386 пе́рше | ok пе́рше | 41,68,106 / 35,41,45,46 | перше A2#2365,B1#2366 • перший A1#2364 | clear | recorded |
| перший | L26 S | 3 · перший adj:m:v_naz:numr, перший adj:m:v_zna:rinanim:numr, перший adj:m:v_kly:numr | перший 161386 пе́рший | ok пе́рший | 106 / 31,34,36,106 | перший A1#2364 | clear | recorded |
| першого | L60 S | 4 · перше noun:inanim:n:v_rod, перший adj:m:v_rod:numr, перший adj:m:v_zna:ranim:numr, перший adj:n:v_rod:numr | перше 161378 no form • перший 161386 пе́ршого | ok пе́ршого | 5,68,106 / 35,37,62,106 | перше A2#2365,B1#2366 • перший A1#2364 | clear | recorded |
| першої | L60 S | 1 · перший adj:f:v_rod:numr | перший 161386 пе́ршої | ok пе́ршої | 3,106 / 7,10,12,13 | перший A1#2364 | clear | recorded |
| першу | S | 1 · перший adj:f:v_zna:numr | перший 161386 пе́ршу | ok пе́ршу | 106 / 35,36,38,61 | перший A1#2364 | clear | recorded |
| Петрович | S | 9 · Петрович noun:anim:m:v_naz:prop:lname, Петрович noun:anim:f:v_naz:nv:prop:lname, Петрович noun:anim:f:v_rod:nv:prop:lname, Петрович noun:anim:f:v_dav:nv:prop:lname, Петрович noun:anim:f:v_zna:nv:prop:lname, Петрович noun:anim:f:v_oru:nv:prop:lname, Петрович noun:anim:f:v_mis:nv:prop:lname, Петрович noun:anim:f:v_kly:nv:prop:lname, Петрович noun:anim:m:v_naz:prop:pname | Петрович 161664 Пе́трович, 161665 Петро́вич | ambiguous Пе́трович Петро́вич | 49,68 / 32,49 | Петрович — | hit | choice <!-- VERIFY --> |
| писані | S | 3 · писаний adj:p:v_naz:adjp:pasv:imperf, писаний adj:p:v_zna:rinanim:adjp:pasv:imperf, писаний adj:p:v_kly:adjp:pasv:imperf | писаний 162206 пи́сані | ok пи́сані | 103 / — | писаний B2#2349 | clear | recorded |
| писати | L09 S | 1 · писати verb:imperf:inf | писати 162252 писа́ти | ok писа́ти | 118 / 44,45,56,115 | писати A1#2346 | clear | recorded |
| писатися | L09 | 1 · писатися verb:rev:imperf:inf | писатися 162253 писа́тися | ok писа́тися | 4,118 / — | писатися B2#2345 | clear | recorded |
| письмо | S | 3 · письмо noun:inanim:n:v_naz, письмо noun:inanim:n:v_zna, письмо noun:inanim:n:v_kly | письмо 162317 письмо́ | ok письмо́ | 26,68 / 27,53 | письмо A2#2342 | clear | recorded |
| письмові | S | 3 · письмовий adj:p:v_naz, письмовий adj:p:v_zna:rinanim, письмовий adj:p:v_kly | письмовий 162319 письмо́ві | ok письмо́ві | 26,103 / — | письмовий B1#2341 | clear | recorded |
| питальна | S | 2 · питальний adj:f:v_naz, питальний adj:f:v_kly | питальний 162328 пита́льна | ok пита́льна | 26,103 / — | питальний B1#2339 | clear | recorded |
| питальне | S | 3 · питальний adj:n:v_naz, питальний adj:n:v_zna, питальний adj:n:v_kly | питальний 162328 пита́льне | ok пита́льне | 26,103 / — | питальний B1#2339 | clear | recorded |
| пити | L23 S | 1 · пити verb:imperf:inf | пити 162341 пи́ти | ok пи́ти | 118 / 44,115,158 | пити A1#2335 | clear | recorded |
| пише | L33 | 1 · писати verb:imperf:pres:s:3 | писати 162252 пи́ше | ok пи́ше | 115 / — | писати A1#2346 | clear | recorded |
| пишемо | L31 | 1 · писати verb:imperf:pres:p:1 | писати 162252 пи́шемо | ok пи́шемо | 115 / 2,3,4,7 | писати A1#2346 | clear | recorded |
| пишеться | L09 | 1 · писатися verb:rev:imperf:pres:s:3 | писатися 162253 пи́шеться | ok пи́шеться | 4,26,115 / 167 | писатися B2#2345 | clear | recorded |
| пиши | L34 S | 1 · писати verb:imperf:impr:s:2 | писати 162252 пиши́ | ok пиши́ | 116 / 116 | писати A1#2346 | clear | recorded |
| пишіть | L34 S | 1 · писати verb:imperf:impr:p:2 | писати 162252 пиші́ть | ok пиші́ть | 26,116 / 116 | писати A1#2346 | clear | recorded |
| плавати | L30 | 1 · плавати verb:imperf:inf | плавати 167128 пла́вати | ok пла́вати | 118 / — | плавати A1#2248 | clear | recorded |
| плакати | S | 4 · плакат noun:inanim:p:v_naz, плакат noun:inanim:p:v_zna, плакат noun:inanim:p:v_kly, плакати verb:imperf:inf | плакат 167266 плака́ти • плакати 167267 пла́кати | ambiguous плака́ти пла́кати | 68,118 / — | плакат B2#2245 • плакати A2#2244 | clear | choice <!-- VERIFY --> |
| план | L27 | 2 · план noun:inanim:m:v_naz, план noun:inanim:m:v_zna | план 167308 план | invalid_input | 68 / 121 | план A1#2243 | clear | recorded |
| платити | L49 | 1 · платити verb:imperf:inf | платити 167518 плати́ти | ok плати́ти | 118 / — | платити A1#2234 | clear | recorded |
| платформа | L40 | 1 · платформа noun:inanim:f:v_naz | платформа 167562 платфо́рма | ok платфо́рма | 68 / — | платформа A2#2233 | clear | recorded |
| площа | L35 S | 1 · площа noun:inanim:f:v_naz | площа 168176 пло́ща | ok пло́ща | 68 / 44,50,62,67 | площа A1#2221 | clear | recorded |
| пляшка | L48 | 1 · пляшка noun:inanim:f:v_naz | пляшка 168403 пля́шка | ok пля́шка | 4,68 / 36 | пляшка A2#2217 | clear | recorded |
| побажання | S | 7 · побажання noun:inanim:n:v_naz, побажання noun:inanim:n:v_rod, побажання noun:inanim:n:v_zna, побажання noun:inanim:n:v_kly, побажання noun:inanim:p:v_naz, побажання noun:inanim:p:v_zna, побажання noun:inanim:p:v_kly | побажання 168595 побажа́ння | ok побажа́ння | 4,68 / — | побажання B1#2214 | clear | recorded |
| побажати | S | 1 · побажати verb:perf:inf | побажати 168596 побажа́ти | ok побажа́ти | 118 / — | побажати A2#2213 | clear | recorded |
| побачення | L07 S | 7 · побачення noun:inanim:n:v_naz, побачення noun:inanim:n:v_rod, побачення noun:inanim:n:v_zna, побачення noun:inanim:n:v_kly, побачення noun:inanim:p:v_naz, побачення noun:inanim:p:v_zna, побачення noun:inanim:p:v_kly | побачення 168639 поба́чення | ok поба́чення | 4,68 / 41 | побачення B1#2212 | clear | recorded |
| побут | S | 2 · побут noun:inanim:m:v_naz, побут noun:inanim:m:v_zna | побут 169092 по́бут | ok по́бут | 68 / — | побут — | clear | recorded |
| побутових | S | 3 · побутовий adj:p:v_rod, побутовий adj:p:v_zna:ranim, побутовий adj:p:v_mis | побутовий 169096 побуто́вих | ok побуто́вих | 103 / 84 | побутовий B1#2203 | clear | recorded |
| пов'язані | S | 3 · пов'язаний adj:p:v_naz:adjp:pasv:perf, пов'язаний adj:p:v_zna:rinanim:adjp:pasv:perf, пов'язаний adj:p:v_kly:adjp:pasv:perf | пов'язаний 170524 пов'я́зані | ok пов'я́зані | 4,7,103 / 49,53,158 | пов'язаний — | clear | recorded |
| повернути | L38 | 1 · повернути verb:perf:inf | повернути 169289 поверну́ти | ok поверну́ти | 118 / — | повернути A2#2197 | clear | recorded |
| поверніть | L38 | 1 · повернути verb:perf:impr:p:2 | повернути 169289 поверні́ть | ok поверні́ть | 26,116 / — | повернути A2#2197 | clear | recorded |
| повсякденних | S | 3 · повсякденний adj:p:v_rod, повсякденний adj:p:v_zna:ranim, повсякденний adj:p:v_mis | повсякденний 170440 повсякде́нних | ok повсякде́нних | 4,103 / — | повсякденний — | clear | recorded |
| повсякденного | S | 3 · повсякденний adj:m:v_rod, повсякденний adj:m:v_zna:ranim, повсякденний adj:n:v_rod | повсякденний 170440 повсякде́нного | ok повсякде́нного | 4,5,103 / — | повсякденний — | clear | recorded |
| повторити | L09 | 1 · повторити verb:perf:inf | повторити 170470 повтори́ти | ok повтори́ти | 118 / — | повторити A1#2166 | clear | recorded |
| повторює | S | 1 · повторювати verb:imperf:pres:s:3 | повторювати 170482 повто́рює | ok повто́рює | 4,115 / — | повторювати A2#2165 | clear | recorded |
| повторюємо | L35 | 1 · повторювати verb:imperf:pres:p:1 | повторювати 170482 повто́рюємо | ok повто́рюємо | 4,115 / — | повторювати A2#2165 | clear | recorded |
| повторіть | L09 | 1 · повторити verb:perf:impr:p:2 | повторити 170470 повторі́ть | ok повторі́ть | 26,116 / — | повторити A1#2166 | clear | recorded |
| повідомлення | L33 S | 7 · повідомлення noun:inanim:n:v_naz, повідомлення noun:inanim:n:v_rod, повідомлення noun:inanim:n:v_zna, повідомлення noun:inanim:n:v_kly, повідомлення noun:inanim:p:v_naz, повідомлення noun:inanim:p:v_zna, повідомлення noun:inanim:p:v_kly | повідомлення 169925 повідо́млення | ok повідо́млення | 4,68 / 35,158 | повідомлення A2#2184 | clear | recorded |
| повільно | L09 S | 1 · повільно adv:compb | повільно 170030 пові́льно | ok пові́льно | 26,41 / — | повільно A2#2179 | clear | recorded |
| повільній | S | 2 · повільний adj:f:v_dav:compb, повільний adj:f:v_mis:compb | повільний 170024 пові́льній | ok пові́льній | 26,103 / — | повільний A2#2182 | clear | recorded |
| погано | L52 | 1 · погано adv:compb:predic | погано 170598 пога́но | ok пога́но | 5,41 / 155,158 | погано A1#2159 | clear | recorded |
| погода | L54 S | 1 · погода noun:inanim:f:v_naz | погода 170802 пого́да | ok пого́да | 5,68 / 156,158,163 | погода A1#2147 | clear | recorded |
| погоду | S | 1 · погода noun:inanim:f:v_zna | погода 170802 пого́ду | ok пого́ду | 5,68 / — | погода A1#2147 | clear | recorded |
| подану | S | 1 · поданий adj:f:v_zna:adjp:pasv:perf | поданий 171165 по́дану | ok по́дану | 103 / — | поданий B2#2140 | clear | recorded |
| подарунки | S | 3 · подарунок noun:inanim:p:v_naz, подарунок noun:inanim:p:v_zna, подарунок noun:inanim:p:v_kly | подарунок 171180 подару́нки | ok подару́нки | 68 / — | подарунок A1#2138 | clear | recorded |
| подарунок | L60 | 2 · подарунок noun:inanim:m:v_naz, подарунок noun:inanim:m:v_zna | подарунок 171180 подару́нок | ok подару́нок | 68 / — | подарунок A1#2138 | clear | recorded |
| подобатися | L30 | 1 · подобатися verb:rev:imperf:inf | подобатися 171515 подо́батися | ok подо́батися | 4,118 / — | подобатися A1#2123 | clear | recorded |
| подобається | L30 S | 1 · подобатися verb:rev:imperf:pres:s:3 | подобатися 171515 подо́бається | ok подо́бається | 4,26,115 / — | подобатися A1#2123 | clear | recorded |
| подорож | L42 | 2 · подорож noun:inanim:f:v_naz, подорож noun:inanim:f:v_zna | подорож 171688 по́дорож | ok по́дорож | 68 / 9,30,68 | подорож A1#2121 | clear | recorded |
| подорожі | S | 9 · подоріж noun:inanim:f:v_rod, подоріж noun:inanim:f:v_dav, подоріж noun:inanim:f:v_mis, подорож noun:inanim:f:v_rod, подорож noun:inanim:f:v_dav, подорож noun:inanim:f:v_mis, подорож noun:inanim:p:v_naz, подорож noun:inanim:p:v_zna, подорож noun:inanim:p:v_kly | подоріж 171683 по́дорожі • подорож 171688 по́дорожі | ok по́дорожі | 68 / 95,96 | подоріж — • подорож A1#2121 | clear | recorded |
| подруга | L15 S | 1 · подруга noun:anim:f:v_naz | подруга 171818 по́друга | ok по́друга | 5,68 / — | подруга A1#2118 | clear | recorded |
| подяки | S | 4 · подяка noun:inanim:f:v_rod, подяка noun:inanim:p:v_naz, подяка noun:inanim:p:v_zna, подяка noun:inanim:p:v_kly | подяка 171907 подя́ки | ok подя́ки | 4,68 / — | подяка B2#2112 | clear | recorded |
| подякувати | S | 1 · подякувати verb:perf:inf | подякувати 171909 подя́кувати | ok подя́кувати | 4,118 / — | подякувати A2#2111 | clear | recorded |
| подія | L32 | 1 · подія noun:inanim:f:v_naz | подія 171484 поді́я | ok поді́я | 4,68 / 23 | подія B1#2125 | clear | recorded |
| позиціях | S | 1 · позиція noun:inanim:p:v_mis | позиція 173282 пози́ціях | ok пози́ціях | 4,68 / 144,149,155,156 | позиція B1#2083 | clear | recorded |
| позначення | S | 7 · позначення noun:inanim:n:v_naz, позначення noun:inanim:n:v_rod, позначення noun:inanim:n:v_zna, позначення noun:inanim:n:v_kly, позначення noun:inanim:p:v_naz, позначення noun:inanim:p:v_zna, позначення noun:inanim:p:v_kly | позначення 173438 позна́чення | ok позна́чення | 4,68 / 3,4,7,8 | позначення B2#2076 | clear | recorded |
| покажіть | L37 S | 1 · показати verb:perf:impr:p:2 | показати 173687 покажі́ть | ok покажі́ть | 26,116 / — | показати A1#2066 | clear | recorded |
| показати | L34 | 1 · показати verb:perf:inf | показати 173687 показа́ти | ok показа́ти | 118 / — | показати A1#2066 | clear | recorded |
| показує | S | 1 · показувати verb:imperf:pres:s:3 | показувати 173707 пока́зує | ok пока́зує | 4,115 / — | показувати A1#2064 | clear | recorded |
| поле | L03 | 5 · піл noun:inanim:m:v_kly, поле noun:inanim:n:v_naz, поле noun:inanim:n:v_zna, поле noun:inanim:n:v_kly, полоти verb:imperf:pres:s:3 | піл 166409 по́ле • поле 174668 По́ле, 174669 по́ле • полоти 175624 по́ле | ok по́ле | 68,115 / 66,67,148,158 | піл — • поле A2#2043 • полоти — | clear | recorded |
| полиця | L20 | 1 · полиця noun:inanim:f:v_naz | полиця 174833 поли́ця | ok поли́ця | 4,68 / — | полиця A2#2040 | clear | recorded |
| польською | L14 | 2 · польська noun:inanim:f:v_oru, польський adj:f:v_oru:compb | польська not_found • польський 175827 по́льською | ok по́льською | 4,26,68,103 / — | польська — • польський — | clear | recorded |
| поліція | L51 S | 1 · поліція noun:inanim:f:v_naz | поліція 175370 полі́ція | ok полі́ція | 4,68 / — | поліція A2#2029 | clear | recorded |
| поліції | L51 S | 6 · поліція noun:inanim:f:v_rod, поліція noun:inanim:f:v_dav, поліція noun:inanim:f:v_mis, поліція noun:inanim:p:v_naz, поліція noun:inanim:p:v_zna, поліція noun:inanim:p:v_kly | поліція 175370 полі́ції | ok полі́ції | 3,68 / — | поліція A2#2029 | clear | recorded |
| помешкання | S | 7 · помешкання noun:inanim:n:v_naz, помешкання noun:inanim:n:v_rod, помешкання noun:inanim:n:v_zna, помешкання noun:inanim:n:v_kly, помешкання noun:inanim:p:v_naz, помешкання noun:inanim:p:v_zna, помешкання noun:inanim:p:v_kly | помешкання 176174 поме́шкання | ok поме́шкання | 4,68 / — | помешкання B1#2014 | clear | recorded |
| помідор | L47 | 2 · помідор noun:inanim:m:v_naz, помідор noun:inanim:m:v_zna | помідор 176238 помідо́р | ok помідо́р | 68 / — | помідор A1#2004 | clear | recorded |
| понеділок | L27 S | 2 · понеділок noun:inanim:m:v_naz, понеділок noun:inanim:m:v_zna | понеділок 177236 понеді́лок | ok понеді́лок | 68 / — | понеділок A1#1989 | clear | recorded |
| поняття | S | 7 · поняття noun:inanim:n:v_naz, поняття noun:inanim:n:v_rod, поняття noun:inanim:n:v_zna, поняття noun:inanim:n:v_kly, поняття noun:inanim:p:v_naz, поняття noun:inanim:p:v_zna, поняття noun:inanim:p:v_kly | поняття 177485 поня́ття | ok поня́ття | 4,68 / 24,32,35,36 | поняття B2#1986 | clear | recorded |
| понять | S | 1 · поняття noun:inanim:p:v_rod | поняття 177485 поня́ть | ok поня́ть | 4,26,68 / 36,82,160 | поняття B2#1986 | clear | recorded |
| поодинокі | S | 3 · поодинокий adj:p:v_naz, поодинокий adj:p:v_zna:rinanim, поодинокий adj:p:v_kly | поодинокий 177839 поодино́кі | ok поодино́кі | 103 / 79 | поодинокий — | clear | recorded |
| попросити | S | 1 · попросити verb:perf:inf | попросити 179454 попроси́ти | ok попроси́ти | 118 / — | попросити A1#1966 | clear | recorded |
| попрощатися | S | 1 · попрощатися verb:rev:perf:inf | попрощатися 179492 попроща́тися | ok попроща́тися | 4,118 / — | попрощатися B1#1965 | clear | recorded |
| пора | L30 | 2 · пора noun:inanim:f:v_naz:xp1, пора noun:inanim:f:v_naz:predic:xp2 | пора 179602 по́ра, 179603 пора́ | ambiguous по́ра пора́ → пора́ пора Gender=Fem,Number=Sing,upos=NOUN ambiguous по́ра/пора́ · select пора́ (179603, time or season) | 68 / 23 | пора A1#1959 | clear | recorded |
| пори | S | 9 · пора noun:inanim:f:v_rod:xp1, пора noun:inanim:p:v_naz:xp1, пора noun:inanim:p:v_zna:xp1, пора noun:inanim:p:v_kly:xp1, пора noun:inanim:f:v_rod:xp2, пора noun:inanim:p:v_naz:xp2, пора noun:inanim:p:v_zna:xp2, пора noun:inanim:p:v_kly:xp2, пороти verb:imperf:impr:s:2 | пора 179602 по́ри, 179603 по́ри/пори́ • пороти 180467 пори́, 180468 пори́ | ambiguous по́ри пори́ | 68,116 / 41,161 | пора A1#1959 • пороти — | clear | choice <!-- VERIFY --> |
| портфель | L10 | 2 · портфель noun:inanim:m:v_naz, портфель noun:inanim:m:v_zna | портфель 180649 портфе́ль | ok портфе́ль | 26,68 / — | портфель B1#1940 | clear | recorded |
| поруч | L31 | 3 · поруч adv, поруч prep, поруччя noun:inanim:p:v_rod | поруч 180714 по́руч, 180715 по́руч • поруччя 180742 no form | ok по́руч | 41,42,68 / 41,159 | поруч A2#1938,B1#1939 • поруччя — | clear | recorded |
| порядкових | S | 3 · порядковий adj:p:v_rod, порядковий adj:p:v_zna:ranim, порядковий adj:p:v_mis | порядковий 180819 порядко́вих | ok порядко́вих | 4,103 / 30,35,41,51 | порядковий B1#1933 | clear | recorded |
| посуд | L24 S | 2 · посуд noun:inanim:m:v_naz, посуд noun:inanim:m:v_zna | посуд 182229 по́суд | ok по́суд | 68 / — | посуд A1#1895 | clear | recorded |
| потенційний | S | 3 · потенційний adj:m:v_naz:compb, потенційний adj:m:v_zna:rinanim:compb, потенційний adj:m:v_kly:compb | потенційний 182498 потенці́йний | ok потенці́йний | 103 / — | потенційний — | clear | recorded |
| потоці | S | 1 · потік noun:inanim:m:v_mis | потік 182605 no form, 182606 no form, 182607 пото́ці | ok пото́ці | 68 / — | потік — | clear | recorded |
| потреб | S | 1 · потреба noun:inanim:p:v_rod | потреба 182809 потре́б | ok потре́б | 68 / 9 | потреба B1#1886 | clear | recorded |
| потрібну | S | 1 · потрібний adj:f:v_zna:compb | потрібний 182826 потрі́бну | ok потрі́бну | 103 / — | потрібний — | clear | recorded |
| потім | L25 | 1 · потім adv:pron:dem | потім 182610 по́тім | ok по́тім | 41,111 / 41,155,157,167 | потім A1#1889 | clear | recorded |
| походження | S | 7 · походження noun:inanim:n:v_naz, походження noun:inanim:n:v_rod, походження noun:inanim:n:v_zna, походження noun:inanim:n:v_kly, походження noun:inanim:p:v_naz, походження noun:inanim:p:v_zna, походження noun:inanim:p:v_kly | походження 183400 похо́дження | ok похо́дження | 4,68 / 5,7,9,26 | походження B1#1873 | clear | recorded |
| початковий | S | 3 · початковий adj:m:v_naz, початковий adj:m:v_zna:rinanim, початковий adj:m:v_kly | початковий 183649 початко́вий | ok початко́вий | 103 / 23,62 | початковий B1#1867 | clear | recorded |
| початковій | S | 2 · початковий adj:f:v_dav, початковий adj:f:v_mis | початковий 183649 початко́вій | ok початко́вій | 103 / — | початковий B1#1867 | clear | recorded |
| початок | L25 S | 4 · початок noun:inanim:m:v_naz:xp1, початок noun:inanim:m:v_zna:xp1, початок noun:inanim:m:v_naz:xp2, початок noun:inanim:m:v_zna:xp2 | початок 183655 поча́ток, 183656 поча́ток | ok поча́ток | 68 / 48,62,164 | початок A1#1866 | clear | recorded |
| починатися | L26 | 1 · починатися verb:rev:imperf:inf | починатися 183777 почина́тися | ok почина́тися | 4,118 / — | починатися A2#1859 | clear | recorded |
| почуватися | L52 | 1 · почуватися verb:rev:imperf:inf | почуватися 183854 почува́тися | ok почува́тися | 4,118 / 158 | почуватися A2#1854 | clear | recorded |
| почуваєтеся | L52 | 1 · почуватися verb:rev:imperf:pres:p:2 | почуватися 183854 почу́ваєтеся | ok почу́ваєтеся | 4,115 / — | почуватися A2#1854 | clear | recorded |
| пошта | L35 S | 1 · пошта noun:inanim:f:v_naz | пошта 184109 по́шта | ok по́шта | 68 / — | пошта A1#1850 | clear | recorded |
| поштовий | L61 | 3 · поштовий adj:m:v_naz, поштовий adj:m:v_zna:rinanim, поштовий adj:m:v_kly | поштовий 184131 пошто́вий | ok пошто́вий | 103 / — | поштовий B1#1848 | clear | recorded |
| поштових | S | 3 · поштовий adj:p:v_rod, поштовий adj:p:v_zna:ranim, поштовий adj:p:v_mis | поштовий 184131 пошто́вих | ok пошто́вих | 103 / 35 | поштовий B1#1848 | clear | recorded |
| пошту | L39 | 1 · пошта noun:inanim:f:v_zna | пошта 184109 по́шту | ok по́шту | 68 / — | пошта A1#1850 | clear | recorded |
| поєднанні | S | 4 · поєднанний adj:p:v_naz, поєднанний adj:p:v_zna:rinanim, поєднанний adj:p:v_kly, поєднання noun:inanim:n:v_mis | поєднанний not_found • поєднання 171981 поєдна́нні | ok поєдна́нні | 4,68,103 / 156,161 | поєднанний — • поєднання B2#2105 | clear | recorded |
| поїзд | L40 S | 2 · поїзд noun:inanim:m:v_naz, поїзд noun:inanim:m:v_zna | поїзд 13602 по́їзд | ok по́їзд | 3,68 / 58,82 | поїзд A1#2074 | clear | recorded |
| поїздка | L58 | 1 · поїздка noun:inanim:f:v_naz | поїздка 173633 пої́здка | ok пої́здка | 3,68 / — | поїздка A2#2072 | clear | recorded |
| поїздів | L40 S | 1 · поїзд noun:inanim:p:v_rod | поїзд 13602 поїзді́в | ok поїзді́в | 3,68 / 58 | поїзд A1#2074 | clear | recorded |
| правильно | L16 | 1 · правильно adv:compb | правильно 184363 пра́вильно | ok пра́вильно | 26,41 / — | правильно A1#1834 | clear | recorded |
| правильні | S | 3 · правильний adj:p:v_naz:compb, правильний adj:p:v_zna:rinanim:compb, правильний adj:p:v_kly:compb | правильний 184357 пра́вильні, 184358 прави́льні | ambiguous пра́вильні прави́льні | 26,103 / — | правильний A2#1835 | clear | choice <!-- VERIFY --> |
| праворуч | L38 | 1 · праворуч adv | праворуч 184475 право́руч | ok право́руч | 41 / 41,161 | праворуч A2#1830 | clear | recorded |
| працювати | L15 S | 1 · працювати verb:imperf:inf | працювати 184692 працюва́ти | ok працюва́ти | 4,118 / 158,161 | працювати A1#1813 | clear | recorded |
| працюю | L15 S | 1 · працювати verb:imperf:pres:s:1 | працювати 184692 працю́ю | ok працю́ю | 4,115 / — | працювати A1#1813 | clear | recorded |
| працюють | L15 S | 1 · працювати verb:imperf:pres:p:3 | працювати 184692 працю́ють | ok працю́ють | 4,26,115 / 23 | працювати A1#1813 | clear | recorded |
| працює | L15 S | 1 · працювати verb:imperf:pres:s:3 | працювати 184692 працю́є | ok працю́є | 4,115 / 25 | працювати A1#1813 | clear | recorded |
| працюємо | L15 S | 1 · працювати verb:imperf:pres:p:1 | працювати 184692 працю́ємо | ok працю́ємо | 4,115 / — | працювати A1#1813 | clear | recorded |
| працюєте | L15 S | 1 · працювати verb:imperf:pres:p:2 | працювати 184692 працю́єте | ok працю́єте | 4,115 / 158 | працювати A1#1813 | clear | recorded |
| працюєш | L15 S | 1 · працювати verb:imperf:pres:s:2 | працювати 184692 працю́єш | ok працю́єш | 4,115 / — | працювати A1#1813 | clear | recorded |
| предмет | S | 2 · предмет noun:inanim:m:v_naz, предмет noun:inanim:m:v_zna | предмет 184775 предме́т | ok предме́т | 68 / 82,158 | предмет B1#1810 | clear | recorded |
| предмета | S | 2 · предмет noun:inanim:m:v_rod, предмет noun:inanim:m:v_zna:var | предмет 184775 предме́та | ok предме́та | 68 / 36,44,158 | предмет B1#1810 | clear | recorded |
| предмети | S | 3 · предмет noun:inanim:p:v_naz, предмет noun:inanim:p:v_zna, предмет noun:inanim:p:v_kly | предмет 184775 предме́ти | ok предме́ти | 68 / 9,82 | предмет B1#1810 | clear | recorded |
| предметів | S | 1 · предмет noun:inanim:p:v_rod | предмет 184775 предме́тів | ok предме́тів | 68 / 55,82,84,158 | предмет B1#1810 | clear | recorded |
| прибори | S | 0 · 0 | прибори 185351 прибо́ри, 185352 прибо́ри | ok прибо́ри | 88 / — | прибори A2#1788 | hit | V <!-- VERIFY --> |
| прибувати | L41 | 1 · прибувати verb:imperf:inf | прибувати 185376 прибува́ти | ok прибува́ти | 118 / — | прибувати A2#1786 | clear | recorded |
| прибуття | L41 | 7 · прибуття noun:inanim:n:v_naz, прибуття noun:inanim:n:v_rod, прибуття noun:inanim:n:v_zna, прибуття noun:inanim:n:v_kly, прибуття noun:inanim:p:v_naz, прибуття noun:inanim:p:v_zna, прибуття noun:inanim:p:v_kly | прибуття 185408 прибуття́ | ok прибуття́ | 4,68 / — | прибуття — | clear | recorded |
| приватний | L19 S | 3 · приватний adj:m:v_naz:compb, приватний adj:m:v_zna:rinanim:compb, приватний adj:m:v_kly:compb | приватний 185463 прива́тний | ok прива́тний | 103 / — | приватний A2#1783 | clear | recorded |
| привернути | S | 1 · привернути verb:perf:inf | привернути 185488 приверну́ти | ok приверну́ти | 118 / 157,158 | привернути B2#1780 | clear | recorded |
| привіт | L08 S | 2 · привіт noun:inanim:m:v_naz, привіт noun:inanim:m:v_zna | привіт 185548 приві́т | ok приві́т | 68 / — | привіт — | clear | recorded |
| привітання | S | 7 · привітання noun:inanim:n:v_naz, привітання noun:inanim:n:v_rod, привітання noun:inanim:n:v_zna, привітання noun:inanim:n:v_kly, привітання noun:inanim:p:v_naz, привітання noun:inanim:p:v_zna, привітання noun:inanim:p:v_kly | привітання 185551 привіта́ння | ok привіта́ння | 4,68 / — | привітання B1#1777 | clear | recorded |
| привітати | S | 1 · привітати verb:perf:inf | привітати 185552 привіта́ти | ok привіта́ти | 118 / — | привітати A2#1776 | clear | recorded |
| привітатися | S | 1 · привітатися verb:rev:perf:inf | привітатися 185553 привіта́тися | ok привіта́тися | 4,118 / — | привітатися B1#1775 | clear | recorded |
| приголосний | S | 6 · приголосний adj:m:v_naz, приголосний adj:m:v_zna:rinanim, приголосний adj:m:v_kly, приголосний noun:inanim:m:v_naz, приголосний noun:inanim:m:v_zna, приголосний noun:inanim:m:v_kly | приголосний 185873 при́голосний | ok при́голосний | 5,68,103 / 5,6,7,21 | приголосний A2#1767,A2#1768 | clear | recorded |
| приголосних | S | 5 · приголосний adj:p:v_rod, приголосний adj:p:v_zna:ranim, приголосний adj:p:v_mis, приголосний noun:inanim:p:v_rod, приголосний noun:inanim:p:v_mis | приголосний 185873 при́голосних | ok при́голосних | 5,68,103 / 7,19,20,21 | приголосний A2#1767,A2#1768 | clear | recorded |
| приголосні | S | 6 · приголосний adj:p:v_naz, приголосний adj:p:v_zna:rinanim, приголосний adj:p:v_kly, приголосний noun:inanim:p:v_naz, приголосний noun:inanim:p:v_zna, приголосний noun:inanim:p:v_kly | приголосний 185873 при́голосні | ok при́голосні | 5,68,103 / 19,21,22,23 | приголосний A2#1767,A2#1768 | clear | recorded |
| призначенням | S | 2 · призначення noun:inanim:n:v_oru, призначення noun:inanim:p:v_dav | призначення 186237 призна́ченням | ok призна́ченням | 4,68 / — | призначення B2#1752 | clear | recorded |
| прийменника | S | 1 · прийменник noun:inanim:m:v_rod | прийменник 186289 прийме́нника | ok прийме́нника | 68 / 25,41,108,152 | прийменник B1#1747 | clear | recorded |
| прийменниками | S | 1 · прийменник noun:inanim:p:v_oru | прийменник 186289 прийме́нниками | ok прийме́нниками | 68 / 43,44,86,154 | прийменник B1#1747 | clear | recorded |
| прийменників | S | 1 · прийменник noun:inanim:p:v_rod | прийменник 186289 прийме́нників | ok прийме́нників | 68 / 23,41,42,108 | прийменник B1#1747 | clear | recorded |
| прийти | L59 | 1 · прийти verb:perf:inf | прийти 186310 прийти́ | ok прийти́ | 118 / — | прийти A2#1744 | clear | recorded |
| приклад | L31 | 4 · приклад noun:inanim:m:v_naz:xp1, приклад noun:inanim:m:v_zna:xp1, приклад noun:inanim:m:v_naz:xp2, приклад noun:inanim:m:v_zna:xp2 | приклад 186373 при́клад, 186374 при́клад, 186375 прикла́д | ambiguous при́клад прикла́д → при́клад приклад Gender=Masc,Number=Sing,upos=NOUN ambiguous при́клад/прикла́д · select при́клад (186373, example) | 68 / — | приклад A1#1741 | clear | recorded |
| прикметник | S | 2 · прикметник noun:inanim:m:v_naz, прикметник noun:inanim:m:v_zna | прикметник 186428 прикме́тник | ok прикме́тник | 68 / 29,35,40,102 | прикметник A2#1740 | clear | recorded |
| прикметників | S | 1 · прикметник noun:inanim:p:v_rod | прикметник 186428 прикме́тників | ok прикме́тників | 68 / 10,19,20,29 | прикметник A2#1740 | clear | recorded |
| приміряти | L45 | 2 · приміряти verb:imperf:inf, приміряти verb:perf:inf | приміряти 186928 примі́ряти, 186929 приміря́ти | ambiguous примі́ряти приміря́ти → приміря́ти приміряти Aspect=Imp,upos=VERB ok приміря́ти | 4,118 / — | приміряти — | clear | recorded |
| приміщення | S | 7 · приміщення noun:inanim:n:v_naz, приміщення noun:inanim:n:v_rod, приміщення noun:inanim:n:v_zna, приміщення noun:inanim:n:v_kly, приміщення noun:inanim:p:v_naz, приміщення noun:inanim:p:v_zna, приміщення noun:inanim:p:v_kly | приміщення 186975 примі́щення | ok примі́щення | 4,68 / — | приміщення B2#1732 | clear | recorded |
| принади | S | 4 · принада noun:inanim:f:v_rod, принада noun:inanim:p:v_naz, принада noun:inanim:p:v_zna, принада noun:inanim:p:v_kly | принада 187111 Прина́ди, 187112 прина́ди | ok прина́ди | 68 / — | принада — | clear | recorded |
| приніс | S | 1 · принести verb:perf:past:m | принести 187153 прині́с | ok прині́с | 115 / 120 | принести A2#1729 | clear | recorded |
| природне | S | 3 · природний adj:n:v_naz:compb, природний adj:n:v_zna:compb, природний adj:n:v_kly:compb | природний 187715 приро́дне | ok приро́дне | 103 / — | природний B1#1718 | clear | recorded |
| природні | S | 3 · природний adj:p:v_naz:compb, природний adj:p:v_zna:rinanim:compb, природний adj:p:v_kly:compb | природний 187715 приро́дні | ok приро́дні | 103 / — | природний B1#1718 | clear | recorded |
| присвійних | S | 3 · присвійний adj:p:v_rod, присвійний adj:p:v_zna:ranim, присвійний adj:p:v_mis | присвійний 187843 присві́йних | ok присві́йних | 103 / 22,33,110 | присвійний B1#1717 | clear | recorded |
| причина | L59 | 1 · причина noun:inanim:f:v_naz | причина 189097 причи́на | ok причи́на | 68 / — | причина B1#1708 | clear | recorded |
| причини | S | 5 · причина noun:inanim:f:v_rod, причина noun:inanim:p:v_naz, причина noun:inanim:p:v_zna, причина noun:inanim:p:v_kly, причинити verb:perf:impr:s:2 | причина 189097 причи́ни • причинити 189100 причини́, 189101 причини́, 189102 причини́ | ambiguous причи́ни причини́ | 68,116 / 158,160 | причина B1#1708 • причинити — | clear | choice <!-- VERIFY --> |
| приємно | L07 | 1 · приємно adv:compb:predic | приємно 186104 приє́мно | ok приє́мно | 4,41 / — | приємно A1#1754 | clear | recorded |
| про | L58 S | 1 · про prep | про 189435 про | invalid_input | 42 / 7,19,24,26 | про A1#1704 | clear | recorded |
| пробачити | L09 | 1 · пробачити verb:perf:inf | пробачити 189478 проба́чити | ok проба́чити | 118 / — | пробачити — | clear | recorded |
| пробачте | L09 S | 1 · пробачити verb:perf:impr:p:2 | пробачити 189478 проба́чте | ok проба́чте | 116 / 158 | пробачити — | clear | recorded |
| проводити | S | 1 · проводити verb:imperf:inf | проводити 189942 прово́дити, 189943 проводи́ти | ok прово́дити | 118 / — | проводити A2#1697 | clear | recorded |
| прогулянка | L56 | 1 · прогулянка noun:inanim:f:v_naz | прогулянка 190346 прогу́лянка | ok прогу́лянка | 4,5,68 / — | прогулянка A2#1687 | clear | recorded |
| продавець | L15 S | 1 · продавець noun:anim:m:v_naz | продавець 190376 продаве́ць | ok продаве́ць | 26,68 / — | продавець A1#1685 | clear | recorded |
| продавчиня | L15 S | 1 · продавчиня noun:anim:f:v_naz | продавчиня not_found | pending → mirror and VTS miss | 4,68 / 32 | продавчиня — | clear | U, accent <!-- VERIFY --> |
| продукт | L48 | 2 · продукт noun:inanim:m:v_naz, продукт noun:inanim:m:v_zna | продукт 190596 проду́кт | ok проду́кт | 68 / 32 | продукт A1#1677 | clear | recorded |
| продукти | L48 S | 3 · продукт noun:inanim:p:v_naz, продукт noun:inanim:p:v_zna, продукт noun:inanim:p:v_kly | продукт 190596 проду́кти | ok проду́кти | 68 / — | продукт A1#1677 | clear | recorded |
| проживання | S | 7 · проживання noun:inanim:n:v_naz, проживання noun:inanim:n:v_rod, проживання noun:inanim:n:v_zna, проживання noun:inanim:n:v_kly, проживання noun:inanim:p:v_naz, проживання noun:inanim:p:v_zna, проживання noun:inanim:p:v_kly | проживання 190706 прожива́ння | ok прожива́ння | 4,68 / 49,85 | проживання B1#1668 | clear | recorded |
| прокидатися | L29 | 1 · прокидатися verb:rev:imperf:inf | прокидатися 191028 проки́датися, 191029 прокида́тися | ok прокида́тися | 4,118 / — | прокидатися A2#1658 | clear | recorded |
| прокидається | L29 | 1 · прокидатися verb:rev:imperf:pres:s:3 | прокидатися 191028 проки́дається, 191029 прокида́ється | ok прокида́ється | 4,26,115 / — | прокидатися A2#1658 | clear | recorded |
| прокидаєшся | L29 | 1 · прокидатися verb:rev:imperf:pres:s:2 | прокидатися 191028 no form, 191029 прокида́єшся | ok прокида́єшся | 4,115 / — | прокидатися A2#1658 | clear | recorded |
| просимо | L62 S | 1 · просити verb:imperf:pres:p:1 | просити 192583 про́симо, 192584 про́симо | ok про́симо | 115 / — | просити A1#1643 | clear | recorded |
| просити | L62 S | 1 · просити verb:imperf:inf | просити 192583 проси́ти, 192584 проси́ти | ok проси́ти | 118 / — | просити A1#1643 | clear | recorded |
| проспект | L35 S | 2 · проспект noun:inanim:m:v_naz, проспект noun:inanim:m:v_zna | проспект 192796 проспе́кт | ok проспе́кт | 68 / — | проспект A1#1641 | clear | recorded |
| проста | S | 2 · простий adj:f:v_naz:compb, простий adj:f:v_kly:compb | простий 192868 про́ста́ | ok про́ста́ | 103 / — | простий A2#1639 | clear | recorded |
| просте | S | 3 · простий adj:n:v_naz:compb, простий adj:n:v_zna:compb, простий adj:n:v_kly:compb | простий 192868 про́сте́ | ok про́сте́ | 103 / 24 | простий A2#1639 | clear | recorded |
| простий | S | 3 · простий adj:m:v_naz:compb, простий adj:m:v_zna:rinanim:compb, простий adj:m:v_kly:compb | простий 192868 про́сти́й | ok про́сти́й | 103 / 158 | простий A2#1639 | clear | recorded |
| простих | S | 3 · простий adj:p:v_rod:compb, простий adj:p:v_zna:ranim:compb, простий adj:p:v_mis:compb | простий 192868 про́сти́х | ok про́сти́х | 103 / 42 | простий A2#1639 | clear | recorded |
| простому | S | 4 · простий adj:m:v_dav:compb, простий adj:m:v_mis:compb, простий adj:n:v_dav:compb, простий adj:n:v_mis:compb | простий 192868 про́сто́му | ok про́сто́му | 103 / 158,159,160,161 | простий A2#1639 | clear | recorded |
| просторові | S | 5 · простір noun:inanim:m:v_dav, простір noun:inanim:m:v_mis, просторовий adj:p:v_naz, просторовий adj:p:v_zna:rinanim, просторовий adj:p:v_kly | простір 192897 про́сторові • просторовий 192955 просторо́ві | ambiguous про́сторові просторо́ві → простір Case=Dat,Gender=Masc,Number=Sing,upos=NOUN ok про́сторові | 68,103 / — | простір B1#1637 • просторовий — | clear | choice <!-- VERIFY --> |
| простору | S | 4 · простір noun:inanim:m:v_rod, простір noun:inanim:m:v_dav, простір noun:inanim:m:v_mis, просторий adj:f:v_zna:compb | простір 192897 про́стору • просторий 192935 просто́ру | ambiguous про́стору просто́ру | 68,103 / 95 | простір B1#1637 • просторий — | clear | choice <!-- VERIFY --> |
| просту | S | 1 · простий adj:f:v_zna:compb | простий 192868 про́сту́ | ok про́сту́ | 103 / 158 | простий A2#1639 | clear | recorded |
| прості | S | 3 · простий adj:p:v_naz:compb, простий adj:p:v_zna:rinanim:compb, простий adj:p:v_kly:compb | простий 192868 про́сті́ | ok про́сті́ | 103 / — | простий A2#1639 | clear | recorded |
| професія | L15 S | 1 · професія noun:inanim:f:v_naz | професія 193831 профе́сія | ok профе́сія | 4,68 / — | професія A1#1625 | clear | recorded |
| професії | S | 6 · професія noun:inanim:f:v_rod, професія noun:inanim:f:v_dav, професія noun:inanim:f:v_mis, професія noun:inanim:p:v_naz, професія noun:inanim:p:v_zna, професія noun:inanim:p:v_kly | професія 193831 профе́сії | ok профе́сії | 3,68 / — | професія A1#1625 | clear | recorded |
| прохання | L34 S | 7 · прохання noun:inanim:n:v_naz, прохання noun:inanim:n:v_rod, прохання noun:inanim:n:v_zna, прохання noun:inanim:n:v_kly, прохання noun:inanim:p:v_naz, прохання noun:inanim:p:v_zna, прохання noun:inanim:p:v_kly | прохання 193917 проха́ння | ok проха́ння | 4,68 / — | прохання A2#1622 | clear | recorded |
| процесу | S | 3 · процес noun:inanim:m:v_rod, процес noun:inanim:m:v_dav, процес noun:inanim:m:v_mis | процес 194053 проце́су | ok проце́су | 68 / — | процес A2#1616 | clear | recorded |
| прочитай | L34 S | 1 · прочитати verb:perf:impr:s:2 | прочитати 194117 прочита́й | ok прочита́й | 116 / 41 | прочитати A1#1613 | clear | recorded |
| прочитайте | L34 S | 1 · прочитати verb:perf:impr:p:2 | прочитати 194117 прочита́йте | ok прочита́йте | 116 / — | прочитати A1#1613 | clear | recorded |
| прочитати | L34 S | 1 · прочитати verb:perf:inf | прочитати 194117 прочита́ти | ok прочита́ти | 118 / — | прочитати A1#1613 | clear | recorded |
| прочитаю | L57 | 1 · прочитати verb:perf:futr:s:1 | прочитати 194117 прочита́ю | ok прочита́ю | 4,115 / 48 | прочитати A1#1613 | clear | recorded |
| прочитають | L57 S | 1 · прочитати verb:perf:futr:p:3 | прочитати 194117 прочита́ють | ok прочита́ють | 4,26,115 / — | прочитати A1#1613 | clear | recorded |
| прошу | L40 S | 1 · просити verb:imperf:pres:s:1 | просити 192583 прошу́, 192584 про́шу | ambiguous прошу́ про́шу → прошу́ просити Aspect=Imp,Number=Sing,Person=1,Tense=Pres,VerbForm=Fin,upos=VERB ambiguous прошу́/про́шу · select прошу́ (192583, request to leave a carriage) | 115 / — | просити A1#1643 | clear | recorded |
| прощання | S | 7 · прощання noun:inanim:n:v_naz, прощання noun:inanim:n:v_rod, прощання noun:inanim:n:v_zna, прощання noun:inanim:n:v_kly, прощання noun:inanim:p:v_naz, прощання noun:inanim:p:v_zna, прощання noun:inanim:p:v_kly | прощання 194287 проща́ння | ok проща́ння | 4,68 / 41,161 | прощання B1#1609 | clear | recorded |
| прямо | L38 S | 1 · прямо adv:compb | прямо 194528 пря́мо | ok пря́мо | 4,41 / — | прямо A1#1605 | clear | recorded |
| прізвища | S | 4 · прізвище noun:inanim:n:v_rod, прізвище noun:inanim:p:v_naz, прізвище noun:inanim:p:v_zna, прізвище noun:inanim:p:v_kly | прізвище 189393 прі́звища | ok прі́звища | 68 / 32,36,49,61 | прізвище A1#1705 | clear | recorded |
| прізвище | L09 S | 3 · прізвище noun:inanim:n:v_naz, прізвище noun:inanim:n:v_zna, прізвище noun:inanim:n:v_kly | прізвище 189393 прі́звище | ok прі́звище | 68 / 13,31,66,67 | прізвище A1#1705 | clear | recorded |
| пункт | L37 S | 2 · пункт noun:inanim:m:v_naz, пункт noun:inanim:m:v_zna | пункт 195380 пункт | invalid_input | 68 / 62 | пункт B2#1588 | clear | recorded |
| під | S | 3 · під noun:inanim:m:v_naz, під noun:inanim:m:v_zna, під prep | під 162852 під, 162853 під | invalid_input | 42,68 / 1,9,19,20 | під A2#2319 | clear | recorded |
| підлога | L19 | 1 · підлога noun:inanim:f:v_naz | підлога 44704 підло́га | ok підло́га | 5,68 / 44 | підлога A2#2290 | clear | recorded |
| підпис | L36 | 2 · підпис noun:inanim:m:v_naz, підпис noun:inanim:m:v_zna | підпис 164812 пі́дпис | ok пі́дпис | 68 / — | підпис A1#2281 | clear | recorded |
| підписи | S | 3 · підпис noun:inanim:p:v_naz, підпис noun:inanim:p:v_zna, підпис noun:inanim:p:v_kly | підпис 164812 пі́дписи | ok пі́дписи | 68 / — | підпис A1#2281 | clear | recorded |
| підручник | L10 S | 2 · підручник noun:inanim:m:v_naz, підручник noun:inanim:m:v_zna | підручник 165153 підру́чник | ok підру́чник | 68 / 55 | підручник A1#2277 | clear | recorded |
| підрядною | S | 1 · підрядний adj:f:v_oru | підрядний 165166 підря́дною, 165167 підря́дною | ok підря́дною | 4,103 / — | підрядний B2#2276 | clear | recorded |
| підтвердити | S | 1 · підтвердити verb:perf:inf | підтвердити 165771 підтве́рдити | ok підтве́рдити | 118 / — | підтвердити — | clear | recorded |
| пізно | L59 | 1 · пізно adv:compb:predic | пізно 166290 пі́зно | ok пі́зно | 41 / — | пізно A2#2269 | clear | recorded |
| р | L02 | 0 · 0 | р not_found | invalid_input | 45 / 7,11,23,26 | р — | hit | symbol or fragment |
| рагу | L24 | 14 · рагу noun:inanim:n:v_naz:nv, рагу noun:inanim:n:v_rod:nv, рагу noun:inanim:n:v_dav:nv, рагу noun:inanim:n:v_zna:nv, рагу noun:inanim:n:v_oru:nv, рагу noun:inanim:n:v_mis:nv, рагу noun:inanim:n:v_kly:nv, рагу noun:inanim:p:v_naz:nv, рагу noun:inanim:p:v_rod:nv, рагу noun:inanim:p:v_dav:nv, рагу noun:inanim:p:v_zna:nv, рагу noun:inanim:p:v_oru:nv, рагу noun:inanim:p:v_mis:nv, рагу noun:inanim:p:v_kly:nv | рагу 196315 рагу́ | ok рагу́ | 5,68 / 140 | рагу — | clear | recorded |
| раджу | L47 S | 2 · раджа noun:anim:m:v_zna, радити verb:imperf:pres:s:1 | раджа 196368 ра́джу • радити 196431 ра́джу | ok ра́джу | 68,115 / 15 | раджа — • радити B1#1564 | clear | recorded |
| радити | L47 | 1 · радити verb:imperf:inf | радити 196431 ра́дити | ok ра́дити | 118 / 15 | радити B1#1564 | clear | recorded |
| радість | L61 | 2 · радість noun:inanim:f:v_naz, радість noun:inanim:f:v_zna | радість 196910 ра́дість | ok ра́дість | 26,68 / 9,27,41,159 | радість A2#1558 | clear | recorded |
| радіти | L33 | 1 · радіти verb:imperf:inf | радіти 196911 раді́ти | ok раді́ти | 118 / — | радіти B1#1557 | clear | recorded |
| раз | L09 | 5 · раз adv, раз conj:subord, раз noun:inanim:m:v_naz, раз noun:inanim:m:v_zna, раз noun:inanim:p:v_rod | раз 197058 раз, 197059 раз | invalid_input | 41,43,68 / 41,89,158,161 | раз A1#1555 | clear | recorded |
| разом | L25 | 2 · раз noun:inanim:m:v_oru, разом adv | раз 197058 ра́зом, 197059 no form • разом 12 ра́зом | ok ра́зом | 41,68 / 25,35,36,40 | раз A1#1555 • разом A1#1553 | clear | recorded |
| район | L35 | 2 · район noun:inanim:m:v_naz, район noun:inanim:m:v_zna | район 197165 райо́н | ok райо́н | 68 / 8,50,62 | район A1#1552 | clear | recorded |
| ранку | L08 S | 5 · ранка noun:inanim:f:v_zna, ранок noun:inanim:m:v_rod, ранок noun:inanim:m:v_dav, ранок noun:inanim:m:v_mis, ранок noun:inanim:m:v_kly | ранка 197400 ра́нку • ранок 197443 ра́нку | ok ра́нку | 68 / 41,160 | ранка — • ранок A1#1541 | clear | recorded |
| ранок | L08 S | 3 · ранка noun:inanim:p:v_rod, ранок noun:inanim:m:v_naz, ранок noun:inanim:m:v_zna | ранка 197400 ра́нок • ранок 197443 ра́нок | ok ра́нок | 68 / 54,161 | ранка — • ранок A1#1541 | clear | recorded |
| реагувати | S | 1 · реагувати verb:imperf:inf | реагувати 197815 реагува́ти | ok реагува́ти | 5,118 / — | реагувати — | clear | recorded |
| реалізації | S | 6 · реалізація noun:inanim:f:v_rod, реалізація noun:inanim:f:v_dav, реалізація noun:inanim:f:v_mis, реалізація noun:inanim:p:v_naz, реалізація noun:inanim:p:v_zna, реалізація noun:inanim:p:v_kly | реалізація 197848 реаліза́ції | ok реаліза́ції | 3,68 / — | реалізація — | clear | recorded |
| результат | L57 | 2 · результат noun:inanim:m:v_naz, результат noun:inanim:m:v_zna | результат 198393 результа́т | ok результа́т | 26,68 / 31 | результат A1#1517 | clear | recorded |
| рейс | L41 | 4 · рейс noun:inanim:m:v_naz:xp1, рейс noun:inanim:m:v_zna:xp1, рейс noun:inanim:m:v_naz:xp2, рейс noun:inanim:m:v_zna:xp2 | рейс 198484 Рейс, 198485 рейс, 198486 рейс | invalid_input | 68 / — | рейс — | clear | recorded |
| реклама | L47 | 1 · реклама noun:inanim:f:v_naz | реклама 198532 рекла́ма, 198533 рекла́ма | ok рекла́ма | 68 / — | реклама A2#1514 | clear | recorded |
| реклами | S | 4 · реклама noun:inanim:f:v_rod, реклама noun:inanim:p:v_naz, реклама noun:inanim:p:v_zna, реклама noun:inanim:p:v_kly | реклама 198532 рекла́ми, 198533 рекла́ми | ok рекла́ми | 68 / — | реклама A2#1514 | clear | recorded |
| рекламні | S | 3 · рекламний adj:p:v_naz, рекламний adj:p:v_zna:rinanim, рекламний adj:p:v_kly | рекламний 198538 рекла́мні | ok рекла́мні | 103 / — | рекламний — | clear | recorded |
| рекомендувати | L47 | 2 · рекомендувати verb:imperf:inf, рекомендувати verb:perf:inf | рекомендувати 198572 рекомендува́ти | ok рекомендува́ти | 118 / — | рекомендувати A2#1512 | clear | recorded |
| рекомендую | L47 S | 2 · рекомендувати verb:imperf:pres:s:1, рекомендувати verb:perf:futr:s:1 | рекомендувати 198572 рекоменду́ю | ok рекоменду́ю | 4,115 / — | рекомендувати A2#1512 | clear | recorded |
| релігійний | L61 | 3 · релігійний adj:m:v_naz:compb, релігійний adj:m:v_zna:rinanim:compb, релігійний adj:m:v_kly:compb | релігійний 198677 релігі́йний | ok релігі́йний | 5,103 / — | релігійний B1#1508 | clear | recorded |
| релігійні | S | 3 · релігійний adj:p:v_naz:compb, релігійний adj:p:v_zna:rinanim:compb, релігійний adj:p:v_kly:compb | релігійний 198677 релігі́йні | ok релігі́йні | 5,103 / — | релігійний B1#1508 | clear | recorded |
| реплік | S | 1 · репліка noun:inanim:p:v_rod | репліка 199033 ре́плік | ok ре́плік | 68 / 156,167 | репліка B2#1500 | clear | recorded |
| репліки | S | 4 · репліка noun:inanim:f:v_rod, репліка noun:inanim:p:v_naz, репліка noun:inanim:p:v_zna, репліка noun:inanim:p:v_kly | репліка 199033 ре́пліки | ok ре́пліки | 68 / 167 | репліка B2#1500 | clear | recorded |
| ресторан | L23 S | 2 · ресторан noun:inanim:m:v_naz, ресторан noun:inanim:m:v_zna | ресторан 199174 рестора́н | ok рестора́н | 68 / 54 | ресторан A1#1496 | clear | recorded |
| речення | S | 7 · речення noun:inanim:n:v_naz, речення noun:inanim:n:v_rod, речення noun:inanim:n:v_zna, речення noun:inanim:n:v_kly, речення noun:inanim:p:v_naz, речення noun:inanim:p:v_zna, речення noun:inanim:p:v_kly | речення 199443 ре́чення, 199444 рече́ння | ambiguous ре́чення рече́ння | 4,68 / 23,24,25,44 | речення A1#1492 | clear | choice <!-- VERIFY --> |
| речі | L20 S | 6 · річ noun:inanim:f:v_rod, річ noun:inanim:f:v_dav, річ noun:inanim:f:v_mis, річ noun:inanim:p:v_naz, річ noun:inanim:p:v_zna, річ noun:inanim:p:v_kly | річ 200845 no form, 200846 ре́чі, 200847 ре́чі | ok ре́чі | 68 / 41,95,158,161 | річ A1#1456 | clear | recorded |
| решта | L49 | 1 · решта noun:inanim:f:v_naz | решта 199500 ре́шта | ok ре́шта | 68 / — | решта A2#1491 | clear | recorded |
| Рим | S | 4 · Рим noun:inanim:m:v_naz:prop:geo:xp1, Рим noun:inanim:m:v_zna:prop:geo:xp1, Рим noun:inanim:m:v_naz:prop:geo:xp2, Рим noun:inanim:m:v_zna:prop:geo:xp2 | Рим 199902 Рим, 199903 Рим, 199904 рим | invalid_input | 50,68,152 / 50 | Рим — | clear | recorded |
| ринки | S | 7 · ринка noun:inanim:f:v_rod, ринка noun:inanim:p:v_naz, ринка noun:inanim:p:v_zna, ринка noun:inanim:p:v_kly, ринок noun:inanim:p:v_naz, ринок noun:inanim:p:v_zna, ринок noun:inanim:p:v_kly | ринка 199961 ринки́/ри́нки • ринок 199968 ри́нки | ambiguous ринки́ ри́нки | 68 / — | ринка — • ринок A2#1482 | clear | choice <!-- VERIFY --> |
| ринок | L37 S | 3 · ринка noun:inanim:p:v_rod, ринок noun:inanim:m:v_naz, ринок noun:inanim:m:v_zna | ринка 199961 рино́к • ринок 199968 ри́нок | ambiguous рино́к ри́нок → ри́нок ринок Gender=Masc,Number=Sing,upos=NOUN ok ри́нок | 68 / 47 | ринка — • ринок A2#1482 | clear | recorded |
| риси | S | 4 · риса noun:inanim:f:v_rod, риса noun:inanim:p:v_naz, риса noun:inanim:p:v_zna, риса noun:inanim:p:v_kly | риса 200011 ри́си | ok ри́си | 68 / — | риса B1#1480 | clear | recorded |
| робите | L29 | 1 · робити verb:imperf:pres:p:2 | робити 200920 ро́бите | ok ро́бите | 115 / — | робити A1#1452 | clear | recorded |
| робити | L29 S | 1 · робити verb:imperf:inf | робити 200920 роби́ти | ok роби́ти | 118 / 44,62,156,158 | робити A1#1452 | clear | recorded |
| робиш | L29 | 1 · робити verb:imperf:pres:s:2 | робити 200920 ро́биш | ok ро́биш | 115 / — | робити A1#1452 | clear | recorded |
| робота | L15 S | 3 · робот noun:anim:m:v_rod, робот noun:anim:m:v_zna, робота noun:inanim:f:v_naz | робот 200950 ро́бота • робота 2 робо́та | ambiguous робо́та ро́бота → робо́та робота Gender=Fem,Number=Sing,upos=NOUN ok робо́та | 68 / 9,25 | робот B1#1449 • робота A1#1448 | clear | recorded |
| роботи | L25 | 7 · робот noun:anim:p:v_naz, робот noun:anim:p:v_zna:rare, робот noun:anim:p:v_kly, робота noun:inanim:f:v_rod, робота noun:inanim:p:v_naz, робота noun:inanim:p:v_zna, робота noun:inanim:p:v_kly | робот 200950 ро́боти • робота 2 no form | ambiguous ро́боти робо́ти → роботи робота Case=Gen,Number=Sing,Gender=Fem ok робо́ти · select робо́ти (2, genitive singular of work, visible paradigm) | 68 / 55,158 | робот B1#1449 • робота A1#1448 | clear | recorded |
| роботу | S | 3 · робот noun:anim:m:v_dav, робот noun:anim:m:v_mis, робота noun:inanim:f:v_zna | робот 200950 ро́боту • робота 2 no form | ambiguous робо́ту ро́боту → робот Animacy=Anim,Case=Dat,Gender=Masc,Number=Sing,upos=NOUN ok ро́боту | 68 / 44 | робот B1#1449 • робота A1#1448 | clear | choice <!-- VERIFY --> |
| робочий | L25 S | 5 · робочий adj:m:v_naz, робочий adj:m:v_zna:rinanim, робочий adj:m:v_kly, робочий noun:anim:m:v_naz, робочий noun:anim:m:v_kly | робочий 200978 робо́чий | ok робо́чий | 68,103 / — | робочий A2#1447 | clear | recorded |
| робочого | S | 5 · робочий adj:m:v_rod, робочий adj:m:v_zna:ranim, робочий adj:n:v_rod, робочий noun:anim:m:v_rod, робочий noun:anim:m:v_zna | робочий 200978 робо́чого | ok робо́чого | 5,68,103 / — | робочий A2#1447 | clear | recorded |
| родина | L11 | 1 · родина noun:inanim:f:v_naz | родина 201164 роди́на | ok роди́на | 68 / 25 | родина A2#1444 | clear | recorded |
| родич | S | 1 · родич noun:anim:m:v_naz | родич 201180 ро́дич | ok ро́дич | 68 / — | родич A2#1441 | clear | recorded |
| родичка | S | 1 · родичка noun:anim:f:v_naz | родичка 201186 ро́дичка | ok ро́дичка | 68 / — | родичка — | clear | recorded |
| родичі | S | 4 · родич noun:anim:m:v_mis, родич noun:anim:p:v_naz, родич noun:anim:p:v_zna:rare, родич noun:anim:p:v_kly | родич 201180 ро́дичі | ok ро́дичі | 68 / — | родич A2#1441 | clear | recorded |
| родових | S | 3 · родовий adj:p:v_rod, родовий adj:p:v_zna:ranim, родовий adj:p:v_mis | родовий 201211 родо́ви́х, 201212 родови́х | ambiguous родо́ви́х родови́х | 103 / 50,51,53,57 | родовий A2#1440 | clear | choice <!-- VERIFY --> |
| родові | S | 5 · рід noun:inanim:m:v_dav, рід noun:inanim:m:v_mis, родовий adj:p:v_naz, родовий adj:p:v_zna:rinanim, родовий adj:p:v_kly | рід 200390 ро́дові • родовий 201211 родо́ві́, 201212 родові́ | ambiguous ро́дові родо́ві́ родові́ → рід Case=Dat,Gender=Masc,Number=Sing,upos=NOUN ok ро́дові | 68,103 / 49,50,55 | рід A1#1470 • родовий A2#1440 | clear | choice <!-- VERIFY --> |
| роду | S | 3 · рід noun:inanim:m:v_rod, рід noun:inanim:m:v_dav, рід noun:inanim:m:v_mis | рід 200390 ро́ду/роду́ | ambiguous ро́ду роду́ → рід Case=Loc,Gender=Masc,Number=Sing,upos=NOUN ok роду́ | 68 / 9,10,12,13 | рід A1#1470 | clear | choice <!-- VERIFY --> |
| роді | S | 1 · рід noun:inanim:m:v_mis | рід 200390 ро́ді | ok ро́ді | 68 / 86,115,150 | рід A1#1470 | clear | recorded |
| розділ | L57 | 2 · розділ noun:inanim:m:v_naz, розділ noun:inanim:m:v_zna | розділ 202613 ро́зділ | ok ро́зділ | 68 / 145 | розділ B1#1419 | clear | recorded |
| розклад | L40 S | 2 · розклад noun:inanim:m:v_naz, розклад noun:inanim:m:v_zna | розклад 203483 ро́зклад | ok ро́зклад | 68 / — | розклад A1#1410 | clear | recorded |
| розмовного | S | 3 · розмовний adj:m:v_rod, розмовний adj:m:v_zna:ranim, розмовний adj:n:v_rod | розмовний 204682 розмо́вного | ok розмо́вного | 5,103 / 53 | розмовний B1#1393 | clear | recorded |
| розмір | L45 | 2 · розмір noun:inanim:m:v_naz, розмір noun:inanim:m:v_zna | розмір 204596 ро́змір, 204597 розмі́р | ambiguous ро́змір розмі́р → ро́змір розмір Gender=Masc,Number=Sing,upos=NOUN ambiguous ро́змір/розмі́р · select ро́змір (204596, size) | 68 / — | розмір A1#1399 | clear | recorded |
| розповідати | L63 | 1 · розповідати verb:imperf:inf | розповідати 205375 розповіда́ти | ok розповіда́ти | 118 / 116 | розповідати B1#1391 | clear | recorded |
| розповідна | S | 2 · розповідний adj:f:v_naz, розповідний adj:f:v_kly | розповідний 205380 розповідна́ | ok розповідна́ | 103 / — | розповідний B2#1390 | clear | recorded |
| розповідне | S | 3 · розповідний adj:n:v_naz, розповідний adj:n:v_zna, розповідний adj:n:v_kly | розповідний 205380 розповідне́ | ok розповідне́ | 103 / — | розповідний B2#1390 | clear | recorded |
| розповідь | S | 2 · розповідь noun:inanim:f:v_naz, розповідь noun:inanim:f:v_zna | розповідь 205382 ро́зповідь | ok ро́зповідь | 26,68 / — | розповідь A2#1389 | clear | recorded |
| розповісти | S | 1 · розповісти verb:perf:inf | розповісти 205383 розпові́сти́ | ok розпові́сти́ | 118 / 115,116 | розповісти A2#1388 | clear | recorded |
| розпочинаються | S | 1 · розпочинатися verb:rev:imperf:pres:p:3 | розпочинатися 205507 розпочина́ються | ok розпочина́ються | 4,26,115 / — | розпочинатися — | clear | recorded |
| розпізнавати | S | 1 · розпізнавати verb:imperf:inf | розпізнавати 205201 розпізнава́ти | ok розпізнава́ти | 118 / — | розпізнавати — | clear | recorded |
| розпізнає | S | 2 · розпізнавати verb:imperf:pres:s:3, розпізнати verb:perf:futr:s:3 | розпізнавати 205201 розпізнає́ • розпізнати 205206 розпізна́є | ambiguous розпізнає́ розпізна́є → розпізнавати Aspect=Imp,Number=Sing,Person=3,Tense=Pres,VerbForm=Fin,upos=VERB ok розпізнає́ | 4,115 / — | розпізнавати — • розпізнати — | clear | choice <!-- VERIFY --> |
| розроблені | S | 3 · розроблений adj:p:v_naz:adjp:pasv:perf, розроблений adj:p:v_zna:rinanim:adjp:pasv:perf, розроблений adj:p:v_kly:adjp:pasv:perf | розроблений 205880 розро́блені | ok розро́блені | 103 / — | розроблений — | clear | recorded |
| розуміння | S | 7 · розуміння noun:inanim:n:v_naz, розуміння noun:inanim:n:v_rod, розуміння noun:inanim:n:v_zna, розуміння noun:inanim:n:v_kly, розуміння noun:inanim:p:v_naz, розуміння noun:inanim:p:v_zna, розуміння noun:inanim:p:v_kly | розуміння 207000 розумі́ння | ok розумі́ння | 4,68 / 163 | розуміння B1#1375 | clear | recorded |
| розуміє | S | 1 · розуміти verb:imperf:pres:s:3 | розуміти 207001 розумі́є | ok розумі́є | 4,115 / — | розуміти A1#1374 | clear | recorded |
| роки | L17 S | 3 · рік noun:inanim:p:v_naz, рік noun:inanim:p:v_zna, рік noun:inanim:p:v_kly | рік 200759 ро́ки́ | ok ро́ки́ | 68 / 23,35,62,155 | рік — | clear | recorded |
| року | L30 S | 7 · рік noun:inanim:m:v_rod, рік noun:inanim:m:v_dav, рік noun:inanim:m:v_mis, рок noun:inanim:m:v_rod, рок noun:inanim:m:v_dav, рок noun:inanim:m:v_mis, рок noun:inanim:m:v_kly | рік 200759 ро́ку • рок 207831 ро́ку | ok ро́ку | 68 / 24,82,103,106 | рік — • рок A2#1368 | clear | recorded |
| років | L17 | 1 · рік noun:inanim:p:v_rod | рік 200759 ро́кі́в | ok ро́кі́в | 68 / 23,41,55,168 | рік — | clear | recorded |
| ролі | S | 11 · рол noun:inanim:m:v_mis:xp1, рол noun:inanim:m:v_mis:xp2, роль noun:inanim:f:v_rod, роль noun:inanim:f:v_dav, роль noun:inanim:f:v_mis, роль noun:inanim:p:v_naz, роль noun:inanim:p:v_zna, роль noun:inanim:p:v_kly, роля noun:inanim:f:v_rod:alt, роля noun:inanim:f:v_dav:alt, роля noun:inanim:f:v_mis:alt | рол 207906 ро́лі, 207907 ро́лі • роль 207936 ро́лі • роля 207946 Ролі́, 207947 ро́лі, 207948 ролі́ | ambiguous ро́лі ролі́ | 68 / 41,44,158,161 | рол B1#1362 • роль A2#1360 • роля — | clear | choice <!-- VERIFY --> |
| рослини | S | 4 · рослина noun:inanim:f:v_rod, рослина noun:inanim:p:v_naz, рослина noun:inanim:p:v_zna, рослина noun:inanim:p:v_kly | рослина 208199 росли́ни | ok росли́ни | 68 / 36 | рослина A2#1352 | clear | recorded |
| рука | L52 | 1 · рука noun:inanim:f:v_naz | рука 208806 рука́ | ok рука́ | 68 / 14,45,73 | рука A1#1343 | clear | recorded |
| рух | L40 | 2 · рух noun:inanim:m:v_naz, рух noun:inanim:m:v_zna | рух 209158 Рух, 209159 рух | invalid_input | 68 / — | рух A2#1338 | clear | recorded |
| руху | L40 S | 4 · рух noun:inanim:m:v_rod, рух noun:inanim:m:v_dav, рух noun:inanim:m:v_mis, рух noun:inanim:m:v_kly | рух 209158 Ру́ху, 209159 ру́ху | ok ру́ху | 68 / 82 | рух A2#1338 | clear | recorded |
| ручка | L10 S | 1 · ручка noun:inanim:f:v_naz | ручка 209221 Ру́чка, 209222 ру́чка, 209223 ру́чка | ok ру́чка | 68 / 14 | ручка A1#1336 | clear | recorded |
| рушник | L50 | 2 · рушник noun:inanim:m:v_naz, рушник noun:inanim:m:v_zna | рушник 44702 рушни́к | ok рушни́к | 68 / 21 | рушник A1#1335 | clear | recorded |
| рюкзак | L10 | 2 · рюкзак noun:inanim:m:v_naz, рюкзак noun:inanim:m:v_zna | рюкзак 209256 рюкза́к | ok рюкза́к | 4,68 / 4,138 | рюкзак A2#1333 | clear | recorded |
| рядок | L31 | 2 · рядок noun:inanim:m:v_naz, рядок noun:inanim:m:v_zna | рядок 209373 рядо́к | ok рядо́к | 4,68 / 35,63,64,155 | рядок B1#1331 | clear | recorded |
| рівень | S | 2 · рівень noun:inanim:m:v_naz, рівень noun:inanim:m:v_zna | рівень 200236 рі́вень | ok рі́вень | 26,68 / 9 | рівень A2#1476 | clear | recorded |
| Рівне | S | 4 · Рівне noun:inanim:n:v_naz:prop:geo, Рівне noun:inanim:n:v_zna:prop:geo, Рівне noun:inanim:n:v_kly:prop:geo, Рівня noun:inanim:f:v_kly:prop:geo | Рівне 200245 Рі́вне, 200246 Рі́вне • Рівня 200370 Рі́вне, 200371 рі́вне, 200372 рі́вне | ok Рі́вне | 50,68,152 / 148,152 | Рівне — • Рівня — | clear | recorded |
| рівня | S | 3 · рівень noun:inanim:m:v_rod, рівень noun:inanim:m:v_zna:var, рівня noun:anim:f:v_naz | рівень 200236 рі́вня • рівня 200370 Рі́вня, 200371 рі́вня, 200372 рі́вня | ok рі́вня | 4,68 / 9 | рівень A2#1476 • рівня — | clear | recorded |
| рід | S | 2 · рід noun:inanim:m:v_naz, рід noun:inanim:m:v_zna | рід 200390 рід | invalid_input | 68 / 66,67,68,103 | рід A1#1470 | clear | recorded |
| рідна | L14 S | 2 · рідний adj:f:v_naz:compb, рідний adj:f:v_kly:compb | рідний 200458 рі́дна | ok рі́дна | 103 / 158,163 | рідний A2#1468 | clear | recorded |
| рідне | L13 | 4 · рідний adj:n:v_naz:compb, рідний adj:n:v_zna:compb, рідний adj:n:v_kly:compb, рідня noun:inanim:f:v_kly | рідний 200458 рі́дне • рідня 200468 рідне́ | ambiguous рі́дне рідне́ → рі́дне рідний Case=Nom,Gender=Neut,Number=Sing,upos=ADJ ok рі́дне | 68,103 / 158 | рідний A2#1468 • рідня — | clear | recorded |
| рідний | L13 | 3 · рідний adj:m:v_naz:compb, рідний adj:m:v_zna:rinanim:compb, рідний adj:m:v_kly:compb | рідний 200458 рі́дний | ok рі́дний | 103 / 23,101,157,158 | рідний A2#1468 | clear | recorded |
| рідну | S | 1 · рідний adj:f:v_zna:compb | рідний 200458 рі́дну | ok рі́дну | 103 / 158 | рідний A2#1468 | clear | recorded |
| різдво | L61 | 3 · різдво noun:inanim:n:v_naz, різдво noun:inanim:n:v_zna, різдво noun:inanim:n:v_kly | різдво 200512 Різдво́ | ok різдво́ | 52,68 / 53,62 | різдво A1#1465 | clear | recorded |
| різдвом | L61 | 1 · різдво noun:inanim:n:v_oru | різдво 200512 Різдво́м | ok різдво́м | 52,68 / — | різдво A1#1465 | clear | recorded |
| рік | L17 S | 4 · ректи verb:imperf:past:m, рік noun:inanim:m:v_naz, рік noun:inanim:m:v_zna, ріка noun:inanim:p:v_rod | ректи 198623 рік • рік 200759 рік • ріка 200760 рік | invalid_input | 68,115 / 21,23,41,50 | ректи — • рік — • ріка B1#1458 | clear | recorded |
| річ | L20 S | 2 · річ noun:inanim:f:v_naz, річ noun:inanim:f:v_zna | річ 200845 Річ, 200846 річ, 200847 річ | invalid_input | 68 / 66,158,161,164 | річ A1#1456 | clear | recorded |
| річка | L55 S | 1 · річка noun:inanim:f:v_naz | річка 200862 рі́чка | ok рі́чка | 68 / 44,50,62,149 | річка A1#1455 | clear | recorded |
| с | L02 S | 12 · с noun:inanim:f:v_naz:nv:abbr, с noun:inanim:f:v_rod:nv:abbr, с noun:inanim:f:v_dav:nv:abbr, с noun:inanim:f:v_zna:nv:abbr, с noun:inanim:f:v_oru:nv:abbr, с noun:inanim:f:v_mis:nv:abbr, с noun:inanim:p:v_naz:nv:abbr, с noun:inanim:p:v_rod:nv:abbr, с noun:inanim:p:v_dav:nv:abbr, с noun:inanim:p:v_zna:nv:abbr, с noun:inanim:p:v_oru:nv:abbr, с noun:inanim:p:v_mis:nv:abbr | с not_found | invalid_input | 45,68 / 12,16,19,20 | с — | clear | symbol or fragment |
| самопочуття | S | 4 · самопочуття noun:inanim:n:v_naz, самопочуття noun:inanim:n:v_rod, самопочуття noun:inanim:n:v_zna, самопочуття noun:inanim:n:v_kly | самопочуття 210832 самопочуття́ | ok самопочуття́ | 4,68 / — | самопочуття B2#1312 | clear | recorded |
| самої | S | 2 · сам adj:f:v_rod:pron:def, самий adj:f:v_rod:pron:def | сам 210131 само́ї • самий 15 са́мої, 210201 само́ї | ambiguous са́мої само́ї → самий Case=Gen,Gender=Fem,Number=Sing,upos=PRON ambiguous са́мої/само́ї | 3,39 / — | сам A2#1318 • самий B1#1314 | clear | choice <!-- VERIFY --> |
| светр | L21 | 2 · светр noun:inanim:m:v_naz, светр noun:inanim:m:v_zna | светр 211995 светр | invalid_input | 68 / — | светр A1#1297 | clear | recorded |
| свою | L62 S | 1 · свій adj:f:v_zna:pron:pos | свій 212305 свою́ | ok свою́ | 4,110 / 24,44,158 | свій B1#1290 | clear | recorded |
| своє | S | 2 · свій adj:n:v_naz:pron:pos, свій adj:n:v_zna:pron:pos | свій 212305 своє́ | ok своє́ | 4,110 / 37,65,158,159 | свій B1#1290 | clear | recorded |
| свої | S | 2 · свій adj:p:v_naz:pron:pos, свій adj:p:v_zna:rinanim:pron:pos | свій 212305 свої́ | ok свої́ | 3,110 / 23,24,41,158 | свій B1#1290 | clear | recorded |
| своїх | S | 3 · свій adj:p:v_rod:pron:pos, свій adj:p:v_zna:ranim:pron:pos, свій adj:p:v_mis:pron:pos | свій 212305 свої́х | ok свої́х | 3,110 / 44,158 | свій B1#1290 | clear | recorded |
| свята | S | 8 · свята noun:anim:f:v_naz, свята noun:anim:f:v_kly, святий adj:f:v_naz:compb, святий adj:f:v_kly:compb, свято noun:inanim:n:v_rod, свято noun:inanim:p:v_naz, свято noun:inanim:p:v_zna, свято noun:inanim:p:v_kly | свята 212725 Свята́ • святий 212743 свята́ • свято 13599 свя́та́/свя́та, 212765 no form | ambiguous свя́та́ свя́та свята́ | 4,68,103 / 53 | свята — • святий A2#1274 • свято A1#1268 | clear | choice <!-- VERIFY --> |
| свято | L60 | 4 · свято adv:compb, свято noun:inanim:n:v_naz, свято noun:inanim:n:v_zna, свято noun:inanim:n:v_kly | свято 13599 свя́то, 212765 свя́то | ok свя́то | 4,41,68 / 7,27 | свято A1#1268 | clear | recorded |
| святом | S | 1 · свято noun:inanim:n:v_oru | свято 13599 свя́том, 212765 no form | ok свя́том | 4,68 / — | свято A1#1268 | clear | recorded |
| свій | S | 2 · свій adj:m:v_naz:pron:pos, свій adj:m:v_zna:rinanim:pron:pos | свій 212305 свій | invalid_input | 110 / 25,110,161,163 | свій B1#1290 | clear | recorded |
| світ | L42 | 2 · світ noun:inanim:m:v_naz, світ noun:inanim:m:v_zna | світ 212332 світ, 212333 світ | invalid_input | 68 / 27,50,52,55 | світ A1#1288 | clear | recorded |
| світлий | L18 | 3 · світлий adj:m:v_naz:compb, світлий adj:m:v_zna:rinanim:compb, світлий adj:m:v_kly:compb | світлий 212391 Сві́тлий, 212392 сві́тлий | ok сві́тлий | 103 / — | світлий A1#1285 | clear | recorded |
| світу | S | 4 · світ noun:inanim:m:v_rod, світ noun:inanim:m:v_dav, світ noun:inanim:m:v_mis, світа noun:inanim:f:v_zna | світ 212332 сві́ту, 212333 сві́ту • світа 212334 сві́ту | ok сві́ту | 68 / 36,40,50,82 | світ A1#1288 • світа — | clear | recorded |
| себе | S | 2 · себе noun:unanim:s:v_rod:pron:refl, себе noun:unanim:s:v_zna:pron:refl | себе 212855 себе́/се́бе | ambiguous себе́ се́бе → себе Case=Acc,upos=PRON ambiguous себе́/се́бе | 39 / 24,43,109,113 | себе A2#1266 | clear | choice <!-- VERIFY --> |
| сезон | L28 | 2 · сезон noun:inanim:m:v_naz, сезон noun:inanim:m:v_zna | сезон 212987 Сезо́н, 212988 сезо́н | ok сезо́н | 68 / — | сезон — | clear | recorded |
| село | L13 | 3 · село noun:inanim:n:v_naz, село noun:inanim:n:v_zna, село noun:inanim:n:v_kly | село 213323 Село́, 213324 село́ | ok село́ | 68 / 1,9,24,37 | село A1#1257 | clear | recorded |
| семантичне | S | 3 · семантичний adj:n:v_naz, семантичний adj:n:v_zna, семантичний adj:n:v_kly | семантичний 213400 семанти́чне | ok семанти́чне | 103 / — | семантичний C1#1254 | clear | recorded |
| середа | L27 | 1 · середа noun:inanim:f:v_naz | середа 214081 Середа́, 214082 середа́ | ok середа́ | 68 / — | середа A1#1241 | clear | recorded |
| середнього | S | 3 · середній adj:m:v_rod, середній adj:m:v_zna:ranim, середній adj:n:v_rod | середній 214122 сере́днього | ok сере́днього | 5,26,103 / 9,12,26,30 | середній A1#1239 | clear | recorded |
| середній | S | 5 · середній adj:m:v_naz, середній adj:m:v_zna:rinanim, середній adj:m:v_kly, середній adj:f:v_dav, середній adj:f:v_mis | середній 214122 сере́дній | ok сере́дній | 103 / 67,102 | середній A1#1239 | clear | recorded |
| середовище | S | 3 · середовище noun:inanim:n:v_naz, середовище noun:inanim:n:v_zna, середовище noun:inanim:n:v_kly | середовище 214207 середо́вище | ok середо́вище | 68 / — | середовище B2#1236 | clear | recorded |
| середу | L27 S | 1 · середа noun:inanim:f:v_zna | середа 214081 Середу́, 214082 се́реду | ok се́реду | 68 / — | середа A1#1241 | clear | recorded |
| серпень | L28 | 2 · серпень noun:inanim:m:v_naz, серпень noun:inanim:m:v_zna | серпень 214311 се́рпень | ok се́рпень | 26,68 / — | серпень A1#1231 | clear | recorded |
| серпні | L28 | 4 · серпень noun:inanim:m:v_mis, серпень noun:inanim:p:v_naz, серпень noun:inanim:p:v_zna, серпень noun:inanim:p:v_kly | серпень 214311 се́рпні | ok се́рпні | 68 / — | серпень A1#1231 | clear | recorded |
| серце | L44 S | 3 · серце noun:inanim:n:v_naz, серце noun:inanim:n:v_zna, серце noun:inanim:n:v_kly | серце 214353 се́рце | ok се́рце | 68 / 23,24,48,49 | серце A1#1229 | clear | recorded |
| серці | S | 1 · серце noun:inanim:n:v_mis | серце 214353 се́рці | ok се́рці | 68 / 158 | серце A1#1229 | clear | recorded |
| сестра | L11 S | 1 · сестра noun:anim:f:v_naz | сестра 214378 Сестра́, 214379 сестра́ | ok сестра́ | 68 / 161,163 | сестра A1#1226 | clear | recorded |
| сестру | S | 1 · сестра noun:anim:f:v_zna | сестра 214378 Сестру́, 214379 сестру́ | ok сестру́ | 68 / — | сестра A1#1226 | clear | recorded |
| сестрі | S | 2 · сестра noun:anim:f:v_dav, сестра noun:anim:f:v_mis | сестра 214378 Сестрі́, 214379 сестрі́ | ok сестрі́ | 68 / — | сестра A1#1226 | clear | recorded |
| сиджу | L31 S | 1 · сидіти verb:imperf:pres:s:1 | сидіти 214706 сиджу́ | ok сиджу́ | 115 / — | сидіти A1#1220 | clear | recorded |
| сиди | L34 S | 1 · сидіти verb:imperf:impr:s:2 | сидіти 214706 сиди́ | ok сиди́ | 116 / — | сидіти A1#1220 | clear | recorded |
| сидимо | L31 S | 1 · сидіти verb:imperf:pres:p:1 | сидіти 214706 сидимо́ | ok сидимо́ | 115 / 23 | сидіти A1#1220 | clear | recorded |
| сидите | L31 S | 1 · сидіти verb:imperf:pres:p:2 | сидіти 214706 сидите́ | ok сидите́ | 115 / — | сидіти A1#1220 | clear | recorded |
| сидить | L31 S | 1 · сидіти verb:imperf:pres:s:3 | сидіти 214706 сиди́ть | ok сиди́ть | 26,115 / 161 | сидіти A1#1220 | clear | recorded |
| сидиш | L31 S | 1 · сидіти verb:imperf:pres:s:2 | сидіти 214706 сиди́ш | ok сиди́ш | 115 / — | сидіти A1#1220 | clear | recorded |
| сидять | L31 S | 1 · сидіти verb:imperf:pres:p:3 | сидіти 214706 сидя́ть | ok сидя́ть | 4,26,115 / 120,161 | сидіти A1#1220 | clear | recorded |
| сидіти | L31 S | 1 · сидіти verb:imperf:inf | сидіти 214706 сиді́ти | ok сиді́ти | 118 / — | сидіти A1#1220 | clear | recorded |
| сидіть | L34 S | 2 · сидіти verb:imperf:inf:short, сидіти verb:imperf:impr:p:2 | сидіти 214706 сиді́ть | ok сиді́ть | 26,116,118 / — | сидіти A1#1220 | clear | recorded |
| син | L02 S | 1 · син noun:anim:m:v_naz | син 215137 син | invalid_input | 68 / 41,53,146,158 | син A1#1208 | clear | recorded |
| сина | L43 S | 2 · син noun:anim:m:v_rod, син noun:anim:m:v_zna | син 215137 си́на | ok си́на | 68 / 23,158,160 | син A1#1208 | clear | recorded |
| синагога | L37 S | 1 · синагога noun:inanim:f:v_naz | синагога 215139 синаго́га | ok синаго́га | 5,68 / 122 | синагога — | clear | recorded |
| синові | L43 S | 5 · син noun:anim:m:v_dav, син noun:anim:m:v_mis, синів adj:p:v_naz, синів adj:p:v_zna:rinanim, синів adj:p:v_kly | син 215137 си́нові • синів 215290 no form, 215291 си́нові | ambiguous си́нові → си́нові син Animacy=Anim,Case=Dat,Gender=Masc,Number=Sing,upos=NOUN ok си́нові | 68,103 / 83 | син A1#1208 • синів — | clear | recorded |
| синтаксис | S | 2 · синтаксис noun:inanim:m:v_naz, синтаксис noun:inanim:m:v_zna | синтаксис 215373 си́нтаксис | ok си́нтаксис | 68 / 158 | синтаксис — | clear | recorded |
| синя | L18 | 2 · синій adj:f:v_naz:compb, синій adj:f:v_kly:compb | синій 215298 си́ня | ok си́ня | 4,103 / — | синій A1#1206 | clear | recorded |
| синє | L18 | 3 · синій adj:n:v_naz:compb, синій adj:n:v_zna:compb, синій adj:n:v_kly:compb | синій 215298 си́нє | ok си́нє | 4,103 / 158,159 | синій A1#1206 | clear | recorded |
| сині | L18 | 7 · син noun:anim:m:v_mis, синій adj:p:v_naz:compb, синій adj:p:v_zna:rinanim:compb, синій adj:p:v_kly:compb, синь noun:inanim:f:v_rod, синь noun:inanim:f:v_dav, синь noun:inanim:f:v_mis | син 215137 си́ні • синій 215298 си́ні • синь 215456 си́ні | ok си́ні | 68,103 / 23,158 | син A1#1208 • синій A1#1206 • синь — | clear | recorded |
| синій | L18 | 6 · синій adj:m:v_naz:compb, синій adj:m:v_zna:rinanim:compb, синій adj:m:v_kly:compb, синій adj:f:v_dav:compb, синій adj:f:v_mis:compb, синіти verb:imperf:impr:s:2 | синій 215298 си́ній • синіти 215303 сині́й | ambiguous си́ній сині́й → си́ній синій upos=ADJ ok си́ній | 103,116 / 102 | синій A1#1206 • синіти — | clear | recorded |
| сир | L48 | 2 · сир noun:inanim:m:v_naz, сир noun:inanim:m:v_zna | сир 215605 сир | invalid_input | 68 / 58,67,82 | сир A1#1198 | clear | recorded |
| сиру | L48 | 4 · сир noun:inanim:m:v_rod, сир noun:inanim:m:v_dav, сир noun:inanim:m:v_mis, сирий adj:f:v_zna:compb | сир 215605 си́ру • сирий 215633 сиру́ | ambiguous си́ру сиру́ → си́ру сир Case=Gen,Gender=Masc,Number=Sing,upos=NOUN ok си́ру | 68,103 / — | сир A1#1198 • сирий B1#1197 | clear | recorded |
| Сирії | S | 3 · Сирія noun:inanim:f:v_rod:prop:geo, Сирія noun:inanim:f:v_dav:prop:geo, Сирія noun:inanim:f:v_mis:prop:geo | Сирія 215668 Си́рії | ok Си́рії | 3,50,68,152 / — | Сирія — | clear | recorded |
| системою | S | 1 · система noun:inanim:f:v_oru | система 215803 систе́мою | ok систе́мою | 4,68 / — | система A2#1194 | clear | recorded |
| ситуацій | S | 1 · ситуація noun:inanim:p:v_rod | ситуація 215919 ситуа́цій | ok ситуа́цій | 68 / — | ситуація A1#1191 | clear | recorded |
| ситуаціями | S | 1 · ситуація noun:inanim:p:v_oru | ситуація 215919 ситуа́ціями | ok ситуа́ціями | 4,68 / — | ситуація A1#1191 | clear | recorded |
| ситуаціях | S | 1 · ситуація noun:inanim:p:v_mis | ситуація 215919 ситуа́ціях | ok ситуа́ціях | 4,68 / — | ситуація A1#1191 | clear | recorded |
| скажете | L57 S | 1 · сказати verb:perf:futr:p:2 | сказати 216731 ска́жете | ok ска́жете | 115 / — | сказати A1#1172 | clear | recorded |
| скажи | L34 S | 1 · сказати verb:perf:impr:s:2 | сказати 216731 скажи́ | ok скажи́ | 116 / — | сказати A1#1172 | clear | recorded |
| скажу | L57 | 2 · сказати verb:perf:futr:s:1, сказити verb:perf:futr:s:1 | сказати 216731 скажу́ • сказити 216735 no form, 216736 скажу́ | ok скажу́ | 115 / — | сказати A1#1172 • сказити — | clear | recorded |
| скажіть | L09 S | 1 · сказати verb:perf:impr:p:2 | сказати 216731 скажі́ть | ok скажі́ть | 26,116 / — | сказати A1#1172 | clear | recorded |
| сказав | S | 1 · сказати verb:perf:past:m | сказати 216731 сказа́в | ok сказа́в | 115 / 43,117,158,164 | сказати A1#1172 | clear | recorded |
| сказати | L09 S | 1 · сказати verb:perf:inf | сказати 216731 сказа́ти | ok сказа́ти | 118 / 31,158 | сказати A1#1172 | clear | recorded |
| склад | S | 2 · склад noun:inanim:m:v_naz, склад noun:inanim:m:v_zna | склад 217395 склад, 217396 склад | invalid_input | 68 / 31,33,153 | склад B1#1157 | clear | recorded |
| складеної | S | 1 · складений adj:f:v_rod:adjp:pasv:perf | складений 217414 скла́деної | ok скла́деної | 3,103 / — | складений B2#1154 | clear | recorded |
| складне | S | 3 · складний adj:n:v_naz:compb, складний adj:n:v_zna:compb, складний adj:n:v_kly:compb | складний 217421 скла́дне, 217422 складне́ | ambiguous скла́дне складне́ | 103 / 24 | складний B1#1153 | clear | choice <!-- VERIFY --> |
| складнопідрядні | S | 3 · складнопідрядний adj:p:v_naz, складнопідрядний adj:p:v_zna:rinanim, складнопідрядний adj:p:v_kly | складнопідрядний 217432 складнопідря́дні | ok складнопідря́дні | 4,103 / — | складнопідрядний B2#1152 | clear | recorded |
| складносурядні | S | 3 · складносурядний adj:p:v_naz, складносурядний adj:p:v_zna:rinanim, складносурядний adj:p:v_kly | складносурядний 217435 складносуря́дні | ok складносуря́дні | 4,103 / 158 | складносурядний — | clear | recorded |
| складні | S | 3 · складний adj:p:v_naz:compb, складний adj:p:v_zna:rinanim:compb, складний adj:p:v_kly:compb | складний 217421 скла́дні, 217422 складні́ | ambiguous скла́дні складні́ | 103 / 35,36,38,39 | складний B1#1153 | clear | choice <!-- VERIFY --> |
| склянка | L24 | 1 · склянка noun:inanim:f:v_naz | склянка 217691 скля́нка, 217692 скля́нка | ok скля́нка | 4,68 / — | склянка A1#1147 | clear | recorded |
| скільки | L17 | 3 · скільки adv:pron:dem, скільки numr:p:v_naz:pron:int, скільки numr:p:v_zna:pron:int | скільки 217319 скі́льки | ok скі́льки | 26,41,111,112 / 44,114,156,157 | скільки A1#1158,A1#1159 | clear | recorded |
| слова | S | 4 · слово noun:inanim:n:v_rod, слово noun:inanim:p:v_naz, слово noun:inanim:p:v_zna, слово noun:inanim:p:v_kly | слово 219425 слова́/сло́ва | ambiguous слова́ сло́ва → слово Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok сло́ва | 68 / 2,3,4,8 | слово A1#1117 | clear | choice <!-- VERIFY --> |
| словами | S | 1 · слово noun:inanim:p:v_oru | слово 219425 слова́ми | ok слова́ми | 68 / 23,41,44,48 | слово A1#1117 | clear | recorded |
| словах | S | 1 · слово noun:inanim:p:v_mis | слово 219425 слова́х | ok слова́х | 68 / 1,3,5,6 | слово A1#1117 | clear | recorded |
| слово | L31 | 3 · слово noun:inanim:n:v_naz, слово noun:inanim:n:v_zna, слово noun:inanim:n:v_kly | слово 219425 сло́во | ok сло́во | 68 / 9,25,35,36 | слово A1#1117 | clear | recorded |
| словосполучення | S | 7 · словосполучення noun:inanim:n:v_naz, словосполучення noun:inanim:n:v_rod, словосполучення noun:inanim:n:v_zna, словосполучення noun:inanim:n:v_kly, словосполучення noun:inanim:p:v_naz, словосполучення noun:inanim:p:v_zna, словосполучення noun:inanim:p:v_kly | словосполучення 219453 словосполу́чення | ok словосполу́чення | 4,68 / 41,49,156,158 | словосполучення B1#1116 | clear | recorded |
| слухання | S | 7 · слухання noun:inanim:n:v_naz, слухання noun:inanim:n:v_rod, слухання noun:inanim:n:v_zna, слухання noun:inanim:n:v_kly, слухання noun:inanim:p:v_naz, слухання noun:inanim:p:v_zna, слухання noun:inanim:p:v_kly | слухання 219582 слу́хання | ok слу́хання | 4,68 / — | слухання — | clear | recorded |
| слухати | L31 | 1 · слухати verb:imperf:inf | слухати 219583 слу́хати | ok слу́хати | 118 / 158 | слухати A1#1107 | clear | recorded |
| слухає | L58 | 1 · слухати verb:imperf:pres:s:3 | слухати 219583 слу́хає | ok слу́хає | 4,115 / — | слухати A1#1107 | clear | recorded |
| слухаємо | L31 | 1 · слухати verb:imperf:pres:p:1 | слухати 219583 слу́хаємо | ok слу́хаємо | 4,115 / — | слухати A1#1107 | clear | recorded |
| слів | S | 1 · слово noun:inanim:p:v_rod | слово 219425 слів | invalid_input | 68 / 7,9,19,23 | слово A1#1117 | clear | recorded |
| смачна | L24 | 2 · смачний adj:f:v_naz:compb, смачний adj:f:v_kly:compb | смачний 219760 смачна́ | ok смачна́ | 103 / — | смачний A1#1095 | clear | recorded |
| смачне | L24 | 6 · смачне noun:inanim:n:v_naz, смачне noun:inanim:n:v_zna, смачне noun:inanim:n:v_kly, смачний adj:n:v_naz:compb, смачний adj:n:v_zna:compb, смачний adj:n:v_kly:compb | смачне not_found • смачний 219760 смачне́ | ok смачне́ | 68,103 / — | смачне B1#1096 • смачний A1#1095 | clear | recorded |
| смачний | L24 | 3 · смачний adj:m:v_naz:compb, смачний adj:m:v_zna:rinanim:compb, смачний adj:m:v_kly:compb | смачний 219760 смачни́й | ok смачни́й | 103 / — | смачний A1#1095 | clear | recorded |
| смс-повідомлення | S | 0 · 0 | смс-повідомлення not_found | pending | 4,35,36 / 35 | смс-повідомлення — | hit | V, U, accent <!-- VERIFY --> |
| смс-повідомленні | S | 0 · 0 | смс-повідомленні not_found | pending | 35,36 / — | смс-повідомленні — | hit | V, U, accent <!-- VERIFY --> |
| смішний | L33 | 3 · смішний adj:m:v_naz:compb, смішний adj:m:v_zna:rinanim:compb, смішний adj:m:v_kly:compb | смішний 220042 смішни́й | ok смішни́й | 103 / — | смішний A2#1082 | clear | recorded |
| сміявся | L33 S | 1 · сміятися verb:rev:imperf:past:m | сміятися 220054 смія́вся | ok смія́вся | 4,115 / — | сміятися A1#1079 | clear | recorded |
| сміялася | L33 S | 1 · сміятися verb:rev:imperf:past:f | сміятися 220054 смія́лася | ok смія́лася | 4,115 / — | сміятися A1#1079 | clear | recorded |
| сміялися | L33 S | 1 · сміятися verb:rev:imperf:past:p | сміятися 220054 смія́лися | ok смія́лися | 4,115 / — | сміятися A1#1079 | clear | recorded |
| сміялося | L33 S | 1 · сміятися verb:rev:imperf:past:n | сміятися 220054 смія́лося | ok смія́лося | 4,115 / — | сміятися A1#1079 | clear | recorded |
| сміятися | L33 S | 1 · сміятися verb:rev:imperf:inf | сміятися 220054 смія́тися | ok смія́тися | 4,118 / — | сміятися A1#1079 | clear | recorded |
| сніг | L54 | 2 · сніг noun:inanim:m:v_naz, сніг noun:inanim:m:v_zna | сніг 220335 сніг | invalid_input | 5,68 / 27,155,158,159 | сніг A1#1078 | clear | recorded |
| сніданок | L56 | 2 · сніданок noun:inanim:m:v_naz, сніданок noun:inanim:m:v_zna | сніданок 220413 сніда́нок | ok сніда́нок | 68 / — | сніданок A1#1074 | clear | recorded |
| снідати | L29 | 1 · снідати verb:imperf:inf | снідати 220415 сні́дати | ok сні́дати | 118 / — | снідати A1#1073 | clear | recorded |
| снідаю | L29 | 1 · снідати verb:imperf:pres:s:1 | снідати 220415 сні́даю | ok сні́даю | 4,115 / — | снідати A1#1073 | clear | recorded |
| сніжно | L54 | 1 · сніжно adv:compb | сніжно 220447 сні́жно | ok сні́жно | 41 / — | сніжно — | clear | recorded |
| собака | L55 S | 2 · собака noun:anim:m:v_naz, собака noun:anim:f:v_naz | собака 5490 соба́ка, 220560 соба́ка | ok соба́ка | 68 / 49,158 | собака A1#1069 | clear | recorded |
| собою | S | 1 · себе noun:unanim:s:v_oru:pron:refl | себе 212855 собо́ю | ok собо́ю | 4,39 / 45,109,156,158 | себе A2#1266 | clear | recorded |
| Соломія | L07 | 2 · Соломія noun:anim:f:v_naz:prop:fname, Соломія noun:inanim:f:v_naz:prop:geo | Соломія 221218 Соломі́я | ok Соломі́я | 4,49,50,68,152 / 33 | Соломія — | clear | recorded |
| Соломіє | L62 | 2 · Соломія noun:anim:f:v_kly:prop:fname, Соломія noun:inanim:f:v_kly:prop:geo | Соломія 221218 Соломі́є | ok Соломі́є | 4,49,50,68,152 / 74 | Соломія — | hit | recorded |
| сонячна | S | 2 · сонячний adj:f:v_naz:compb, сонячний adj:f:v_kly:compb | сонячний 221569 no form, 221570 со́нячна | ok со́нячна | 4,103 / — | сонячний A2#1048 | clear | recorded |
| сонячний | L54 | 3 · сонячний adj:m:v_naz:compb, сонячний adj:m:v_zna:rinanim:compb, сонячний adj:m:v_kly:compb | сонячний 221569 Со́нячний, 221570 со́нячний | ok со́нячний | 4,103 / 21 | сонячний A2#1048 | clear | recorded |
| сонячно | L54 | 1 · сонячно adv:compb:predic | сонячно 221572 со́нячно | ok со́нячно | 4,41 / — | сонячно A2#1047 | clear | recorded |
| сорок | L17 | 4 · сорок numr:p:v_naz, сорок numr:p:v_zna, сорока noun:anim:p:v_rod, сорока noun:anim:p:v_zna | сорок 221678 со́рок, 221679 со́рок • сорока 221680 Соро́к, 221681 no form, 221682 соро́к, 221683 соро́к | ambiguous со́рок соро́к → со́рок сорок upos=NUM ok со́рок | 68,105 / 9,105 | сорок A1#1043 • сорока B1#1042 | clear | recorded |
| сорочка | L21 S | 1 · сорочка noun:inanim:f:v_naz | сорочка 221802 соро́чка | ok соро́чка | 68 / — | сорочка A1#1038 | clear | recorded |
| сорочки | L21 | 4 · сорочка noun:inanim:f:v_rod, сорочка noun:inanim:p:v_naz, сорочка noun:inanim:p:v_zna, сорочка noun:inanim:p:v_kly | сорочка 221802 сорочки́/соро́чки | ambiguous сорочки́ соро́чки → сорочки́ сорочка Case=Nom,Gender=Fem,Number=Plur,upos=NOUN ok сорочки́ | 68 / 160 | сорочка A1#1038 | clear | recorded |
| спальня | L19 | 1 · спальня noun:inanim:f:v_naz | спальня 222335 спа́льня | ok спа́льня | 4,26,68 / — | спальня A1#1020 | clear | recorded |
| спати | L29 | 1 · спати verb:imperf:inf | спати 222469 спа́ти | ok спа́ти | 118 / 158 | спати A1#1019 | clear | recorded |
| спекотно | L54 | 1 · спекотно adv:compb | спекотно not_found | pending → mirror спеко́тно | 41 / — | спекотно B1#1016 | clear | U, accent <!-- VERIFY --> |
| спеціальними | S | 1 · спеціальний adj:p:v_oru | спеціальний 222645 спеціа́льними | ok спеціа́льними | 26,103 / — | спеціальний A2#1008 | clear | recorded |
| спеціально | S | 1 · спеціально adv | спеціально 222647 спеціа́льно | ok спеціа́льно | 26,41 / — | спеціально — | clear | recorded |
| спина | L52 | 1 · спина noun:inanim:f:v_naz | спина 222730 спи́на | ok спи́на | 68 / — | спина A1#1005 | clear | recorded |
| сповільнює | S | 1 · сповільнювати verb:imperf:pres:s:3 | сповільнювати 223481 спові́льнює | ok спові́льнює | 4,26,115 / — | сповільнювати — | clear | recorded |
| спогад | L33 | 2 · спогад noun:inanim:m:v_naz, спогад noun:inanim:m:v_zna | спогад 223515 спо́гад | ok спо́гад | 5,68 / — | спогад B1#985 | clear | recorded |
| споживчі | S | 3 · споживчий adj:p:v_naz, споживчий adj:p:v_zna:rinanim, споживчий adj:p:v_kly | споживчий 223598 спожи́вчі | ok спожи́вчі | 103 / — | споживчий — | clear | recorded |
| спокійно | L34 | 1 · спокійно adv:compb:predic | спокійно 223630 спокі́йно | ok спокі́йно | 41 / — | спокійно A2#979 | clear | recorded |
| сполучниками | S | 1 · сполучник noun:inanim:p:v_oru | сполучник 223726 сполу́чниками | ok сполу́чниками | 68 / 44,154,158,159 | сполучник B1#977 | clear | recorded |
| сполучники | S | 3 · сполучник noun:inanim:p:v_naz, сполучник noun:inanim:p:v_zna, сполучник noun:inanim:p:v_kly | сполучник 223726 сполу́чники | ok сполу́чники | 68 / 24,43,158,160 | сполучник B1#977 | clear | recorded |
| сполучників | S | 1 · сполучник noun:inanim:p:v_rod | сполучник 223726 сполу́чників | ok сполу́чників | 68 / 24,43,44,158 | сполучник B1#977 | clear | recorded |
| спонукальне | S | 3 · спонукальний adj:n:v_naz, спонукальний adj:n:v_zna, спонукальний adj:n:v_kly | спонукальний 223792 спонука́льне | ok спонука́льне | 26,103 / — | спонукальний — | clear | recorded |
| спорадичний | S | 3 · спорадичний adj:m:v_naz, спорадичний adj:m:v_zna:rinanim, спорадичний adj:m:v_kly | спорадичний 223817 споради́чний | ok споради́чний | 103 / — | спорадичний — | clear | recorded |
| спорт | L30 | 2 · спорт noun:inanim:m:v_naz, спорт noun:inanim:m:v_zna | спорт 223887 спорт | invalid_input | 68 / — | спорт A1#976 | clear | recorded |
| спортзал | L30 S | 2 · спортзал noun:inanim:m:v_naz, спортзал noun:inanim:m:v_zna | спортзал 223893 спортза́л | ok спортза́л | 68 / — | спортзал A1#975 | clear | recorded |
| спортивний | L45 S | 3 · спортивний adj:m:v_naz:compb, спортивний adj:m:v_zna:rinanim:compb, спортивний adj:m:v_kly:compb | спортивний 223895 спорти́вний | ok спорти́вний | 103 / 54 | спортивний A1#974 | clear | recorded |
| спортивних | S | 3 · спортивний adj:p:v_rod:compb, спортивний adj:p:v_zna:ranim:compb, спортивний adj:p:v_mis:compb | спортивний 223895 спорти́вних | ok спорти́вних | 103 / 52,57,82 | спортивний A1#974 | clear | recorded |
| спорту | S | 3 · спорт noun:inanim:m:v_rod, спорт noun:inanim:m:v_dav, спорт noun:inanim:m:v_mis | спорт 223887 спо́рту | ok спо́рту | 68 / — | спорт A1#976 | clear | recorded |
| споруд | S | 1 · споруда noun:inanim:p:v_rod | споруда 223929 спору́д | ok спору́д | 68 / 82 | споруда B1#970 | clear | recorded |
| споруди | S | 5 · споруда noun:inanim:f:v_rod, споруда noun:inanim:p:v_naz, споруда noun:inanim:p:v_zna, споруда noun:inanim:p:v_kly, спорудити verb:perf:impr:s:2 | споруда 223929 спору́ди • спорудити 223941 споруди́ | ambiguous спору́ди споруди́ | 68,116 / 82 | споруда B1#970 • спорудити — | clear | choice <!-- VERIFY --> |
| способу | S | 3 · спосіб noun:inanim:m:v_rod, спосіб noun:inanim:m:v_dav, спосіб noun:inanim:m:v_mis | спосіб 223956 спо́собу | ok спо́собу | 68 / 14,26,36,44 | спосіб B1#969 | clear | recorded |
| спосіб | S | 2 · спосіб noun:inanim:m:v_naz, спосіб noun:inanim:m:v_zna | спосіб 223956 спо́сіб | ok спо́сіб | 68 / 115,116,117,158 | спосіб B1#969 | clear | recorded |
| спочатку | L32 | 1 · спочатку adv | спочатку 224024 споча́тку | ok споча́тку | 41 / 41,83,158 | спочатку A1#968 | clear | recorded |
| справи | L08 | 4 · справа noun:inanim:f:v_rod, справа noun:inanim:p:v_naz, справа noun:inanim:p:v_zna, справа noun:inanim:p:v_kly | справа 224054 спра́ви, 224055 no form | ok спра́ви | 68 / — | справа A2#966,A2#967 | clear | recorded |
| спроба | L34 | 1 · спроба noun:inanim:f:v_naz | спроба 224224 спро́ба | ok спро́ба | 68 / — | спроба — | clear | recorded |
| спрощено | S | 2 · спростити verb:perf:impers, спрощено adv | спростити 224274 спро́щено • спрощено 224300 спро́щено | ok спро́щено | 41,115 / — | спростити — • спрощено — | clear | recorded |
| спрощеної | S | 1 · спрощений adj:f:v_rod:adjp:pasv:perf | спрощений 224296 спро́щеної | ok спро́щеної | 3,103 / — | спрощений — | clear | recorded |
| співрозмовник | S | 1 · співрозмовник noun:anim:m:v_naz | співрозмовник 222987 співрозмо́вник | ok співрозмо́вник | 68 / — | співрозмовник B2#993 | clear | recorded |
| співрозмовника | S | 2 · співрозмовник noun:anim:m:v_rod, співрозмовник noun:anim:m:v_zna | співрозмовник 222987 співрозмо́вника | ok співрозмо́вника | 68 / 158 | співрозмовник B2#993 | clear | recorded |
| спілкування | S | 7 · спілкування noun:inanim:n:v_naz, спілкування noun:inanim:n:v_rod, спілкування noun:inanim:n:v_zna, спілкування noun:inanim:n:v_kly, спілкування noun:inanim:p:v_naz, спілкування noun:inanim:p:v_zna, спілкування noun:inanim:p:v_kly | спілкування 223117 спілкува́ння | ok спілкува́ння | 4,68 / 53 | спілкування B1#990 | clear | recorded |
| ставити | S | 1 · ставити verb:imperf:inf | ставити 224623 ста́вити | ok ста́вити | 118 / 158,159,160,161 | ставити A2#954 | clear | recorded |
| стадіон | L30 S | 2 · стадіон noun:inanim:m:v_naz, стадіон noun:inanim:m:v_zna | стадіон 224705 стадіо́н | ok стадіо́н | 68 / — | стадіон A1#950 | clear | recorded |
| стан | L52 | 4 · стан noun:inanim:m:v_naz:xp1, стан noun:inanim:m:v_zna:xp1, стан noun:inanim:m:v_naz:xp2, стан noun:inanim:m:v_zna:xp2 | стан 224857 стан, 224858 стан, 224859 стан, 224860 стан, 224861 стан | invalid_input | 68 / 82,156 | стан B1#946 | clear | recorded |
| стандартні | S | 3 · стандартний adj:p:v_naz:compb, стандартний adj:p:v_zna:rinanim:compb, стандартний adj:p:v_kly:compb | стандартний 224874 станда́ртні | ok станда́ртні | 103 / — | стандартний B1#944 | clear | recorded |
| стани | S | 6 · стан noun:inanim:p:v_naz:xp1, стан noun:inanim:p:v_zna:xp1, стан noun:inanim:p:v_kly:xp1, стан noun:inanim:p:v_naz:xp2, стан noun:inanim:p:v_zna:xp2, стан noun:inanim:p:v_kly:xp2 | стан 224857 ста́ни, 224858 ста́ни, 224859 no form, 224860 ста́ни, 224861 ста́ни | ok ста́ни | 68 / — | стан B1#946 | clear | recorded |
| станція | L39 S | 1 · станція noun:inanim:f:v_naz | станція 224985 ста́нція | ok ста́нція | 4,68 / 50,62 | станція A1#941 | clear | recorded |
| старий | L21 | 5 · старий adj:m:v_naz:compb, старий adj:m:v_zna:rinanim:compb, старий adj:m:v_kly:compb, старий noun:anim:m:v_naz, старий noun:anim:m:v_kly | старий 225025 стари́й | ok стари́й | 68,103 / 44,53,156,161 | старий A1#935 | clear | recorded |
| статус | S | 2 · статус noun:inanim:m:v_naz, статус noun:inanim:m:v_zna | статус 225425 ста́тус | ok ста́тус | 68 / — | статус — | clear | recorded |
| стать | L36 S | 3 · стати verb:perf:inf:short, стать noun:inanim:f:v_naz, стать noun:inanim:f:v_zna | стати 225377 no form • стать 225432 стать | invalid_input | 26,68,118 / 161 | стати A1#930 • стать A2#924 | clear | recorded |
| стверджувальні | S | 3 · стверджувальний adj:p:v_naz, стверджувальний adj:p:v_zna:rinanim, стверджувальний adj:p:v_kly | стверджувальний 225491 стве́рджувальні | ok стве́рджувальні | 26,103 / 158 | стверджувальний B2#922 | clear | recorded |
| Степан | S | 1 · Степан noun:anim:m:v_naz:prop:fname | Степан 225752 Степа́н | ok Степа́н | 49,68 / 146,162 | Степан — | hit | recorded |
| стиль | S | 4 · стиль noun:inanim:m:v_naz:xp1, стиль noun:inanim:m:v_zna:xp1, стиль noun:inanim:m:v_naz:xp2, стиль noun:inanim:m:v_zna:xp2 | стиль 226156 стиль, 226157 стиль, 226158 стиль | invalid_input | 26,68 / 40,49,52,84 | стиль A2#910 | clear | recorded |
| стилю | S | 7 · стиль noun:inanim:m:v_dav:xp1, стиль noun:inanim:m:v_mis:xp1, стиль noun:inanim:m:v_kly:xp1, стиль noun:inanim:m:v_rod:xp2, стиль noun:inanim:m:v_dav:xp2, стиль noun:inanim:m:v_mis:xp2, стиль noun:inanim:m:v_kly:xp2 | стиль 226156 сти́лю, 226157 сти́лю, 226158 сти́лю | ok сти́лю | 4,68 / — | стиль A2#910 | clear | recorded |
| стилістично | S | 1 · стилістично adv | стилістично 226146 стилісти́чно | ok стилісти́чно | 41 / — | стилістично — | clear | recorded |
| стислого | S | 3 · стислий adj:m:v_rod:compb, стислий adj:m:v_zna:ranim:compb, стислий adj:n:v_rod:compb | стислий 226246 сти́слого | ok сти́слого | 5,103 / — | стислий — | clear | recorded |
| стислі | S | 3 · стислий adj:p:v_naz:compb, стислий adj:p:v_zna:rinanim:compb, стислий adj:p:v_kly:compb | стислий 226246 сти́слі | ok сти́слі | 103 / — | стислий — | clear | recorded |
| сто | L48 | 2 · сто numr:p:v_naz, сто numr:p:v_zna | сто 226398 сто | invalid_input | 105 / 36,55,89,105 | сто A1#901 | clear | recorded |
| столи | L20 | 3 · стіл noun:inanim:p:v_naz, стіл noun:inanim:p:v_zna, стіл noun:inanim:p:v_kly | стіл 179748 столи́, 226339 столи́ | ok столи́ | 68 / — | стіл A1#906 | clear | recorded |
| столик | S | 2 · столик noun:inanim:m:v_naz, столик noun:inanim:m:v_zna | столик 226598 сто́лик | ok сто́лик | 68 / — | столик A2#899 | clear | recorded |
| столиця | L13 | 1 · столиця noun:inanim:f:v_naz | столиця 226608 столи́ця | ok столи́ця | 4,68 / 161 | столиця A1#898 | clear | recorded |
| столові | S | 5 · стіл noun:inanim:m:v_dav, стіл noun:inanim:m:v_mis, столовий adj:p:v_naz, столовий adj:p:v_zna:rinanim, столовий adj:p:v_kly | стіл 179748 столо́ві, 226339 столо́ві • столовий 226616 столо́ві | ok столо́ві | 68,103 / — | стіл A1#906 • столовий B1#896 | clear | recorded |
| столі | L19 S | 1 · стіл noun:inanim:m:v_mis | стіл 179748 столі́, 226339 столі́ | ok столі́ | 68 / 86 | стіл A1#906 | clear | recorded |
| сторінка | L34 | 1 · сторінка noun:inanim:f:v_naz | сторінка 226763 сторі́нка | ok сторі́нка | 68 / 9,27,62,106 | сторінка A1#890 | clear | recorded |
| стосуються | S | 1 · стосуватися verb:rev:imperf:pres:p:3 | стосуватися 226865 стосу́ються | ok стосу́ються | 4,26,115 / 49,53,158,163 | стосуватися — | clear | recorded |
| стра | S | 0 · 0 | стра not_found | invalid_input | 63 / — | стра — | hit | symbol or fragment |
| страва | L24 | 1 · страва noun:inanim:f:v_naz | страва 226947 стра́ва | ok стра́ва | 68 / 82 | страва A1#883 | clear | recorded |
| страви | S | 5 · страва noun:inanim:f:v_rod, страва noun:inanim:p:v_naz, страва noun:inanim:p:v_zna, страва noun:inanim:p:v_kly, стравити verb:perf:impr:s:2:xp1 | страва 226947 стра́ви • стравити 226948 страви́ | ambiguous стра́ви страви́ | 68,116 / — | страва A1#883 • стравити — | clear | choice <!-- VERIFY --> |
| структури | S | 4 · структура noun:inanim:f:v_rod, структура noun:inanim:p:v_naz, структура noun:inanim:p:v_zna, структура noun:inanim:p:v_kly | структура 227762 структу́ри | ok структу́ри | 68 / 62 | структура B1#868 | clear | recorded |
| структурно | S | 1 · структурно adv | структурно 227772 структу́рно | ok структу́рно | 41 / — | структурно — | clear | recorded |
| структурою | S | 1 · структура noun:inanim:f:v_oru | структура 227762 структу́рою | ok структу́рою | 4,68 / — | структура B1#868 | clear | recorded |
| студент | L15 S | 1 · студент noun:anim:m:v_naz | студент 227974 студе́нт | ok студе́нт | 68 / 9,19 | студент A1#865 | clear | recorded |
| студента | L45 | 2 · студент noun:anim:m:v_rod, студент noun:anim:m:v_zna | студент 227974 студе́нта | ok студе́нта | 68 / — | студент A1#865 | clear | recorded |
| студенти | L22 S | 3 · студент noun:anim:p:v_naz, студент noun:anim:p:v_zna:rare, студент noun:anim:p:v_kly | студент 227974 студе́нти | ok студе́нти | 68 / 155 | студент A1#865 | clear | recorded |
| студентка | L15 S | 1 · студентка noun:anim:f:v_naz | студентка 227977 студе́нтка | ok студе́нтка | 68 / 32,158 | студентка A1#863 | clear | recorded |
| ступеня | S | 2 · ступінь noun:inanim:m:v_rod:xp1, ступінь noun:inanim:m:v_rod:xp2 | ступінь 228106 сту́пеня, 228107 сту́пеня | ok сту́пеня | 4,68 / 20,31,33,104 | ступінь B1#855 | clear | recorded |
| стіл | L19 S | 2 · стіл noun:inanim:m:v_naz, стіл noun:inanim:m:v_zna | стіл 179748 стіл, 226339 стіл | invalid_input | 68 / 84 | стіл A1#906 | clear | recorded |
| стілець | L20 | 2 · стілець noun:inanim:m:v_naz, стілець noun:inanim:m:v_zna | стілець 226340 стіле́ць | ok стіле́ць | 26,68 / — | стілець A1#905 | clear | recorded |
| стільці | L20 | 4 · стілець noun:inanim:m:v_mis, стілець noun:inanim:p:v_naz, стілець noun:inanim:p:v_zna, стілець noun:inanim:p:v_kly | стілець 226340 стільці́ | ok стільці́ | 26,68 / — | стілець A1#905 | clear | recorded |
| суб'єкт | S | 3 · суб'єкт noun:anim:m:v_naz, суб'єкт noun:inanim:m:v_naz, суб'єкт noun:inanim:m:v_zna | суб'єкт 228281 суб'є́кт, 228282 суб'є́кт | ok суб'є́кт | 4,7,68 / 126 | суб'єкт — | clear | recorded |
| субота | L27 | 1 · субота noun:inanim:f:v_naz | субота 228369 субо́та | ok субо́та | 68 / — | субота A1#851 | clear | recorded |
| суботу | L27 S | 1 · субота noun:inanim:f:v_zna | субота 228369 субо́ту | ok субо́ту | 68 / — | субота A1#851 | clear | recorded |
| сумка | L10 S | 1 · сумка noun:inanim:f:v_naz | сумка 229034 Су́мка, 229035 су́мка | ok су́мка | 68 / — | сумка A1#843 | clear | recorded |
| сумки | S | 4 · сумка noun:inanim:f:v_rod, сумка noun:inanim:p:v_naz, сумка noun:inanim:p:v_zna, сумка noun:inanim:p:v_kly | сумка 229034 Су́мки, 229035 су́мки́/су́мки | ambiguous су́мки́ су́мки → сумка Case=Gen,Gender=Fem,Number=Sing,upos=NOUN ok су́мки | 68 / — | сумка A1#843 | clear | choice <!-- VERIFY --> |
| сумку | L45 | 1 · сумка noun:inanim:f:v_zna | сумка 229034 Су́мку, 229035 су́мку | ok су́мку | 68 / — | сумка A1#843 | clear | recorded |
| сумочка | L20 | 1 · сумочка noun:inanim:f:v_naz | сумочка 229073 су́мочка | ok су́мочка | 68 / — | сумочка — | clear | recorded |
| сумці | L45 S | 6 · сумець noun:anim:m:v_mis, сумець noun:anim:p:v_naz, сумець noun:anim:p:v_zna:rare, сумець noun:anim:p:v_kly, сумка noun:inanim:f:v_dav, сумка noun:inanim:f:v_mis | сумець 228995 Сумці́ • сумка 229034 Су́мці, 229035 су́мці | ok су́мці | 68 / — | сумець — • сумка A1#843 | clear | recorded |
| суп | L24 | 2 · суп noun:inanim:m:v_naz, суп noun:inanim:m:v_zna | суп 229129 суп | invalid_input | 68 / — | суп A1#836 | clear | recorded |
| супроводжувані | S | 3 · супроводжуваний adj:p:v_naz:adjp:pasv:imperf, супроводжуваний adj:p:v_zna:rinanim:adjp:pasv:imperf, супроводжуваний adj:p:v_kly:adjp:pasv:imperf | супроводжуваний 229389 супрово́джувані | ok супрово́джувані | 103 / — | супроводжуваний — | clear | recorded |
| супроводжують | S | 1 · супроводжувати verb:imperf:pres:p:3 | супроводжувати 229391 супрово́джують | ok супрово́джують | 4,26,115 / — | супроводжувати — | clear | recorded |
| сусід | L15 S | 3 · сусід noun:anim:m:v_naz, сусіда noun:anim:p:v_rod, сусіда noun:anim:p:v_zna | сусід 229566 сусі́д • сусіда 229567 сусі́д | ok сусі́д | 68 / 33 | сусід A1#828 • сусіда — | clear | recorded |
| сусідка | L15 S | 1 · сусідка noun:anim:f:v_naz | сусідка 229571 сусі́дка | ok сусі́дка | 68 / — | сусідка A2#827 | clear | recorded |
| сформульовані | S | 3 · сформульований adj:p:v_naz:adjp:pasv:perf, сформульований adj:p:v_zna:rinanim:adjp:pasv:perf, сформульований adj:p:v_kly:adjp:pasv:perf | сформульований 230141 сформульо́вані | ok сформульо́вані | 26,103 / — | сформульований — | clear | recorded |
| сцена | L46 | 1 · сцена noun:inanim:f:v_naz | сцена 230410 сце́на | ok сце́на | 68 / — | сцена A2#792 | clear | recorded |
| сцену | L46 | 1 · сцена noun:inanim:f:v_zna | сцена 230410 сце́ну | ok сце́ну | 68 / — | сцена A2#792 | clear | recorded |
| сцені | L46 | 2 · сцена noun:inanim:f:v_dav, сцена noun:inanim:f:v_mis | сцена 230410 сце́ні | ok сце́ні | 68 / — | сцена A2#792 | clear | recorded |
| сьогодні | L25 S | 1 · сьогодні adv | сьогодні 230452 сього́дні | ok сього́дні | 5,26,41 / 8,27,41,103 | сьогодні A1#791 | clear | recorded |
| сьомий | L26 | 3 · сьомий adj:m:v_naz:numr, сьомий adj:m:v_zna:rinanim:numr, сьомий adj:m:v_kly:numr | сьомий 230467 сьо́мий | ok сьо́мий | 26,106 / 8,26,106 | сьомий A1#789 | clear | recorded |
| сідай | L34 S | 1 · сідати verb:imperf:impr:s:2 | сідати 216050 сіда́й | ok сіда́й | 116 / — | сідати A1#1189 | clear | recorded |
| сідайте | L34 S | 1 · сідати verb:imperf:impr:p:2 | сідати 216050 сіда́йте | ok сіда́йте | 116 / — | сідати A1#1189 | clear | recorded |
| сідати | L31 S | 1 · сідати verb:imperf:inf | сідати 216050 сіда́ти | ok сіда́ти | 118 / — | сідати A1#1189 | clear | recorded |
| сік | L02 S | 3 · сік noun:inanim:m:v_naz, сік noun:inanim:m:v_zna, сікти verb:imperf:past:m | сік 216110 сік • сікти 216128 сік | invalid_input | 68,115 / — | сік A1#1187 • сікти — | clear | recorded |
| сіли | S | 1 · сісти verb:perf:past:p | сісти 216603 сі́ли | ok сі́ли | 115 / — | сісти A2#1174 | clear | recorded |
| сіль | L04 | 2 · сіль noun:inanim:f:v_naz, сіль noun:inanim:f:v_zna | сіль 216145 Сіль, 216146 сіль | invalid_input | 26,68 / 30,49,66,95 | сіль A1#1186 | clear | recorded |
| сім | L16 | 5 · се noun:inanim:n:v_mis:pron:dem:arch, сей adj:m:v_mis:pron:dem:arch, сей adj:n:v_mis:pron:dem:arch, сім numr:p:v_naz, сім numr:p:v_zna | се 212848 no form • сей 213000 сім • сім 216207 сім | invalid_input | 105,111 / 9,89,105 | се — • сей — • сім A1#1184 | clear | recorded |
| сім'ю | S | 3 · сім'я noun:inanim:f:v_zna:xp1, сім'я noun:inanim:n:v_dav:xp2, сім'я noun:inanim:n:v_mis:xp2 | сім'я 13609 сі́м'ю, 216277 сім'ю́ | ambiguous сі́м'ю сім'ю́ → сім'я Case=Acc,Gender=Fem,Number=Sing,upos=NOUN ok сім'ю́ | 4,7,68 / 71,98 | сім'я — | clear | choice <!-- VERIFY --> |
| сім'я | L11 S | 5 · сім'я noun:inanim:f:v_naz:xp1, сім'я noun:inanim:n:v_naz:xp2, сім'я noun:inanim:n:v_rod:xp2, сім'я noun:inanim:n:v_zna:xp2, сім'я noun:inanim:n:v_kly:xp2 | сім'я 13609 сі́м'я, 216277 сім'я́ | ok сім'я́ | 4,7,68 / 67,98,99 | сім'я — | clear | recorded |
| сім'ї | S | 7 · сім'я noun:inanim:f:v_rod:xp1, сім'я noun:inanim:f:v_dav:xp1, сім'я noun:inanim:f:v_mis:xp1, сім'я noun:inanim:p:v_naz:xp1, сім'я noun:inanim:p:v_zna:xp1, сім'я noun:inanim:p:v_kly:xp1, сім'я noun:inanim:n:v_mis:xp2 | сім'я 13609 сі́м'ї, 216277 сі́м'ї/сім'ї́ | ambiguous сі́м'ї сім'ї́ | 3,7,68 / 69,70,73,75 | сім'я — | clear | choice <!-- VERIFY --> |
| сімдесят | L49 | 2 · сімдесят numr:p:v_naz, сімдесят numr:p:v_zna | сімдесят 216214 сімдеся́т | ok сімдеся́т | 4,105 / 105 | сімдесят A1#1183 | clear | recorded |
| сімнадцять | L17 | 2 · сімнадцять numr:p:v_naz, сімнадцять numr:p:v_zna | сімнадцять 216263 сімна́дцять | ok сімна́дцять | 4,26,105 / 105 | сімнадцять A1#1179 | clear | recorded |
| сірий | L21 | 5 · сірий adj:m:v_naz:compb, сірий adj:m:v_zna:rinanim:compb, сірий adj:m:v_kly:compb, сірий noun:anim:m:v_naz, сірий noun:anim:m:v_kly | сірий 216440 сі́рий | ok сі́рий | 68,103 / 101,149 | сірий A1#1175 | clear | recorded |
| січень | L28 | 2 · січень noun:inanim:m:v_naz, січень noun:inanim:m:v_zna | січень 216642 сі́чень | ok сі́чень | 26,68 / — | січень A1#1173 | clear | recorded |
| січні | L28 S | 10 · січень noun:inanim:m:v_mis, січень noun:inanim:p:v_naz, січень noun:inanim:p:v_zna, січень noun:inanim:p:v_kly, січна noun:inanim:p:v_naz, січна noun:inanim:p:v_zna, січна noun:inanim:p:v_kly, січний adj:p:v_naz, січний adj:p:v_zna:rinanim, січний adj:p:v_kly | січень 216642 сі́чні • січна 216653 січні́ • січний 216657 січні́, 216658 січні́ | ambiguous сі́чні січні́ → сі́чні січень Case=Nom,Gender=Masc,Number=Plur,upos=NOUN ok сі́чні | 68,103 / — | січень A1#1173 • січна — • січний — | clear | recorded |
| т | L01 S | 12 · т noun:inanim:f:v_naz:nv:abbr, т noun:inanim:f:v_rod:nv:abbr, т noun:inanim:f:v_dav:nv:abbr, т noun:inanim:f:v_zna:nv:abbr, т noun:inanim:f:v_oru:nv:abbr, т noun:inanim:f:v_mis:nv:abbr, т noun:inanim:p:v_naz:nv:abbr, т noun:inanim:p:v_rod:nv:abbr, т noun:inanim:p:v_dav:nv:abbr, т noun:inanim:p:v_zna:nv:abbr, т noun:inanim:p:v_oru:nv:abbr, т noun:inanim:p:v_mis:nv:abbr | т not_found | invalid_input | 45,68 / 16,23,24,25 | т — | clear | symbol or fragment |
| та | L01 S | 3 · та conj:coord, та part, той adj:f:v_naz:pron:dem | та 230600 та • той 235593 та | invalid_input | 43,44,111 / 1,2,3,4 | та B1#783,A2#784 • той A1#633 | clear | recorded |
| таборі | L46 | 1 · табір noun:inanim:m:v_mis | табір 230643 та́борі | ok та́борі | 68 / — | табір B1#782 | clear | recorded |
| табір | L46 | 2 · табір noun:inanim:m:v_naz, табір noun:inanim:m:v_zna | табір 230643 та́бір | ok та́бір | 68 / — | табір B1#782 | clear | recorded |
| так | L01 S | 4 · так adv:pron:dem, так conj:coord, так conj:subord, так part | так 230946 так, 230947 так, 230948 так | invalid_input | 41,43,44,111 / 5,9,11,23 | так A1#771,B1#772,A1#773 | clear | recorded |
| також | L18 S | 1 · також adv | також 230984 та́ко́ж, 230985 та́ко́ж | ok та́кож · select та́кож (230984, oracle choice within dual reading) | 41 / 9,10,23,25 | також A1#768 | clear | recorded |
| таксі | L02 S | 18 · такса noun:anim:f:v_dav, такса noun:anim:f:v_mis, такса noun:inanim:f:v_dav, такса noun:inanim:f:v_mis, таксі noun:inanim:n:v_naz:nv, таксі noun:inanim:n:v_rod:nv, таксі noun:inanim:n:v_dav:nv, таксі noun:inanim:n:v_zna:nv, таксі noun:inanim:n:v_oru:nv, таксі noun:inanim:n:v_mis:nv, таксі noun:inanim:n:v_kly:nv, таксі noun:inanim:p:v_naz:nv, таксі noun:inanim:p:v_rod:nv, таксі noun:inanim:p:v_dav:nv, таксі noun:inanim:p:v_zna:nv, таксі noun:inanim:p:v_oru:nv, таксі noun:inanim:p:v_mis:nv, таксі noun:inanim:p:v_kly:nv | такса 230991 та́ксі, 230992 та́ксі • таксі 231007 таксі́ | ambiguous та́ксі таксі́ → таксі́ таксі Gender=Neut,Number=Sing,upos=NOUN ok таксі́ | 68,129 / 129,140,163 | такса — • таксі A1#765 | clear | recorded |
| талон | L53 | 2 · талон noun:inanim:m:v_naz, талон noun:inanim:m:v_zna | талон 231173 тало́н | ok тало́н | 68 / — | талон — | clear | recorded |
| там | L01 S | 2 · там adv:pron:dem, там part | там 231212 там | invalid_input | 41,44,111 / 45,118,155,158 | там A1#760 | clear | recorded |
| тарілка | L24 | 1 · тарілка noun:inanim:f:v_naz | тарілка 231660 тарі́лка | ok тарі́лка | 68 / — | тарілка A1#749 | clear | recorded |
| тата | L43 S | 2 · тато noun:anim:m:v_rod, тато noun:anim:m:v_zna | тато 231843 та́та | ok та́та | 68 / — | тато A1#747 | clear | recorded |
| тато | L01 S | 1 · тато noun:anim:m:v_naz | тато 231843 та́то | ok та́то | 68 / — | тато A1#747 | clear | recorded |
| татові | L43 S | 5 · татів adj:p:v_naz, татів adj:p:v_zna:rinanim, татів adj:p:v_kly, тато noun:anim:m:v_dav, тато noun:anim:m:v_mis | татів 231838 та́тові • тато 231843 та́тові | ok та́тові | 68,103 / 83 | татів — • тато A1#747 | clear | recorded |
| тварина | L55 | 1 · тварина noun:anim:f:v_naz | тварина 232004 твари́на, 232005 тварина́ | ambiguous твари́на тварина́ → твари́на тварина Animacy=Anim,Gender=Fem,Number=Sing,upos=NOUN ambiguous твари́на/тварина́ · select твари́на (232004, one animal) | 68 / — | тварина A1#744 | clear | recorded |
| тварини | S | 4 · тварина noun:anim:f:v_rod, тварина noun:anim:p:v_naz, тварина noun:anim:p:v_zna:rare, тварина noun:anim:p:v_kly | тварина 232004 твари́ни, 232005 тварини́ | ambiguous твари́ни тварини́ → тварина Case=Gen,Gender=Fem,Number=Sing,upos=NOUN ambiguous твари́ни/тварини́ | 68 / — | тварина A1#744 | clear | choice <!-- VERIFY --> |
| тварину | S | 1 · тварина noun:anim:f:v_zna | тварина 232004 твари́ну, 232005 тварину́ | ambiguous твари́ну тварину́ → тварина Animacy=Anim,Case=Acc,Gender=Fem,Number=Sing,upos=NOUN ambiguous твари́ну/тварину́ | 68 / — | тварина A1#744 | clear | choice <!-- VERIFY --> |
| твердий | S | 3 · твердий adj:m:v_naz:compb, твердий adj:m:v_zna:rinanim:compb, твердий adj:m:v_kly:compb | твердий 232030 тверди́й | ok тверди́й | 103 / 7,21,33,101 | твердий A2#741 | clear | recorded |
| тверді | S | 6 · твердий adj:p:v_naz:compb, твердий adj:p:v_zna:rinanim:compb, твердий adj:p:v_kly:compb, твердь noun:inanim:f:v_rod, твердь noun:inanim:f:v_dav, твердь noun:inanim:f:v_mis | твердий 232030 тверді́ • твердь 232085 тве́рді | ambiguous тверді́ тве́рді | 68,103 / — | твердий A2#741 • твердь — | clear | choice <!-- VERIFY --> |
| твердість | S | 2 · твердість noun:inanim:f:v_naz, твердість noun:inanim:f:v_zna | твердість 232040 тве́рдість | ok тве́рдість | 26,68 / — | твердість B1#740 | clear | recorded |
| твоя | L12 S | 2 · твій adj:f:v_naz:pron:pos, твій adj:f:v_kly:pron:pos | твій 232109 твоя́ | ok твоя́ | 4,110 / 24,155,161 | твій A1#738 | clear | recorded |
| твоє | L12 S | 3 · твій adj:n:v_naz:pron:pos, твій adj:n:v_zna:pron:pos, твій adj:n:v_kly:pron:pos | твій 232109 твоє́ | ok твоє́ | 4,110 / 4,53,157,158 | твій A1#738 | clear | recorded |
| твої | L20 S | 3 · твій adj:p:v_naz:pron:pos, твій adj:p:v_zna:rinanim:pron:pos, твій adj:p:v_kly:pron:pos | твій 232109 твої́ | ok твої́ | 3,110 / 3 | твій A1#738 | clear | recorded |
| твій | L12 S | 3 · твій adj:m:v_naz:pron:pos, твій adj:m:v_zna:rinanim:pron:pos, твій adj:m:v_kly:pron:pos | твій 232109 твій | invalid_input | 110 / 110 | твій A1#738 | clear | recorded |
| те | L21 S | 4 · те noun:inanim:n:v_naz:pron:dem, те noun:inanim:n:v_zna:pron:dem, той adj:n:v_naz:pron:dem, той adj:n:v_zna:pron:dem | те 232142 те • той 235593 те | invalid_input | 111 / 41,43,44,111 | те A1#732 • той A1#633 | clear | recorded |
| театр | L37 S | 2 · театр noun:inanim:m:v_naz, театр noun:inanim:m:v_zna | театр 232143 теа́тр | ok теа́тр | 68 / 49,54,123,127 | театр A1#731 | clear | recorded |
| тебе | L08 S | 2 · ти noun:anim:s:v_rod:pron:pers:2, ти noun:anim:s:v_zna:pron:pers:2 | ти 234330 тебе́ | ok тебе́ | 108 / 108,113,157,158 | ти A1#671 | clear | recorded |
| теж | L33 | 1 · теж adv | теж 232197 теж, 232198 теж | invalid_input | 41 / 41,45,158 | теж A1#729 | clear | recorded |
| текст | L22 S | 2 · текст noun:inanim:m:v_naz, текст noun:inanim:m:v_zna | текст 232266 текст | invalid_input | 68 / 44,45,163,167 | текст A1#728 | clear | recorded |
| тексти | S | 3 · текст noun:inanim:p:v_naz, текст noun:inanim:p:v_zna, текст noun:inanim:p:v_kly | текст 232266 те́ксти | ok те́ксти | 68 / — | текст A1#728 | clear | recorded |
| тексту | S | 3 · текст noun:inanim:m:v_rod, текст noun:inanim:m:v_dav, текст noun:inanim:m:v_mis | текст 232266 те́ксту | ok те́ксту | 68 / 47,161,168 | текст A1#728 | clear | recorded |
| текстів | S | 1 · текст noun:inanim:p:v_rod | текст 232266 те́кстів | ok те́кстів | 68 / — | текст A1#728 | clear | recorded |
| телевізор | L44 S | 2 · телевізор noun:inanim:m:v_naz, телевізор noun:inanim:m:v_zna | телевізор 232375 телеві́зор | ok телеві́зор | 68 / — | телевізор A1#720 | clear | recorded |
| телеграфний | S | 3 · телеграфний adj:m:v_naz, телеграфний adj:m:v_zna:rinanim, телеграфний adj:m:v_kly | телеграфний 232398 телегра́фний | ok телегра́фний | 5,103 / — | телеграфний — | clear | recorded |
| телефон | L16 | 2 · телефон noun:inanim:m:v_naz, телефон noun:inanim:m:v_zna | телефон 232709 телефо́н | ok телефо́н | 68 / — | телефон A1#717 | clear | recorded |
| телефону | L16 | 3 · телефон noun:inanim:m:v_rod, телефон noun:inanim:m:v_dav, телефон noun:inanim:m:v_mis | телефон 232709 телефо́ну | ok телефо́ну | 68 / 82 | телефон A1#717 | clear | recorded |
| тем | S | 1 · тема noun:inanim:p:v_rod | тема 232840 no form, 232841 тем | invalid_input | 68 / — | тема A1#710 | clear | recorded |
| тема | S | 1 · тема noun:inanim:f:v_naz | тема 232840 Те́ма, 232841 те́ма | ok те́ма | 68 / — | тема A1#710 | clear | recorded |
| тематики | S | 4 · тематика noun:inanim:f:v_rod, тематика noun:inanim:p:v_naz, тематика noun:inanim:p:v_zna, тематика noun:inanim:p:v_kly | тематика 232845 тема́тики | ok тема́тики | 68 / 130 | тематика — | clear | recorded |
| тематичний | S | 3 · тематичний adj:m:v_naz, тематичний adj:m:v_zna:rinanim, тематичний adj:m:v_kly | тематичний 232846 темати́чний | ok темати́чний | 103 / — | тематичний B1#709 | clear | recorded |
| тематично | S | 1 · тематично adv | тематично 232847 темати́чно | ok темати́чно | 41 / — | тематично — | clear | recorded |
| тематичного | S | 3 · тематичний adj:m:v_rod, тематичний adj:m:v_zna:ranim, тематичний adj:n:v_rod | тематичний 232846 темати́чного | ok темати́чного | 5,103 / — | тематичний B1#709 | clear | recorded |
| тематичні | S | 3 · тематичний adj:p:v_naz, тематичний adj:p:v_zna:rinanim, тематичний adj:p:v_kly | тематичний 232846 темати́чні | ok темати́чні | 103 / — | тематичний B1#709 | clear | recorded |
| теми | S | 4 · тема noun:inanim:f:v_rod, тема noun:inanim:p:v_naz, тема noun:inanim:p:v_zna, тема noun:inanim:p:v_kly | тема 232840 Те́ми, 232841 те́ми | ok те́ми | 68 / 155,157,158,161 | тема A1#710 | clear | recorded |
| температура | L52 S | 1 · температура noun:inanim:f:v_naz | температура 232955 температу́ра | ok температу́ра | 68 / — | температура A1#704 | clear | recorded |
| тему | S | 1 · тема noun:inanim:f:v_zna | тема 232840 Те́му, 232841 те́му | ok те́му | 68 / — | тема A1#710 | clear | recorded |
| теперішньому | S | 4 · теперішній adj:m:v_dav, теперішній adj:m:v_mis, теперішній adj:n:v_dav, теперішній adj:n:v_mis | теперішній 233161 тепе́рішньому | ok тепе́рішньому | 26,103 / 115 | теперішній A2#692 | clear | recorded |
| тепло | L54 | 4 · тепло adv:compb:predic, тепло noun:inanim:n:v_naz, тепло noun:inanim:n:v_zna, тепло noun:inanim:n:v_kly | тепло 233202 те́пло, 233203 тепло́ | ambiguous те́пло тепло́ → тепло́ тепло Gender=Neut,Number=Sing,upos=NOUN ok тепло́ | 41,68 / 36,158 | тепло A1#687,A2#688 | clear | recorded |
| терміново | L51 | 1 · терміново adv:compb | терміново 233627 терміно́во | ok терміно́во | 41 / — | терміново A2#680 | clear | recorded |
| ти | L08 S | 2 · ти noun:anim:s:v_naz:pron:pers:2, ти noun:anim:s:v_kly:pron:pers:2 | ти 234330 ти | invalid_input | 108 / 45,46,108,118 | ти A1#671 | clear | recorded |
| тиждень | L27 | 2 · тиждень noun:inanim:m:v_naz, тиждень noun:inanim:m:v_zna | тиждень 234369 ти́ждень | ok ти́ждень | 26,68 / 28,53 | тиждень A1#669 | clear | recorded |
| тижня | S | 2 · тиждень noun:inanim:m:v_rod, тиждень noun:inanim:m:v_zna:var | тиждень 234369 ти́жня | ok ти́жня | 4,68 / 28,82 | тиждень A1#669 | clear | recorded |
| тип | S | 3 · тип noun:anim:m:v_naz, тип noun:inanim:m:v_naz, тип noun:inanim:m:v_zna | тип 234548 тип, 234549 тип | invalid_input | 68 / 68,129 | тип A2#666 | clear | recorded |
| типи | S | 6 · тип noun:anim:p:v_naz, тип noun:anim:p:v_zna:rare, тип noun:anim:p:v_kly, тип noun:inanim:p:v_naz, тип noun:inanim:p:v_zna, тип noun:inanim:p:v_kly | тип 234548 ти́пи, 234549 ти́пи | ok ти́пи | 68 / — | тип A2#666 | clear | recorded |
| типових | S | 3 · типовий adj:p:v_rod:compb, типовий adj:p:v_zna:ranim:compb, типовий adj:p:v_mis:compb | типовий 234563 типо́вих, 234564 типови́х | ambiguous типо́вих типови́х | 103 / — | типовий A2#665 | clear | choice <!-- VERIFY --> |
| типові | S | 7 · тип noun:anim:m:v_dav, тип noun:anim:m:v_mis, тип noun:inanim:m:v_dav, тип noun:inanim:m:v_mis, типовий adj:p:v_naz:compb, типовий adj:p:v_zna:rinanim:compb, типовий adj:p:v_kly:compb | тип 234548 ти́пові, 234549 ти́пові • типовий 234563 типо́ві, 234564 типові́ | ambiguous типо́ві типові́ ти́пові → тип Number=Sing,Case=Loc,upos=NOUN,Gender=Masc ok ти́пові | 68,103 / — | тип A2#666 • типовий A2#665 | clear | choice <!-- VERIFY --> |
| тихо | L33 | 1 · тихо adv:compb:predic | тихо 234889 ти́хо | ok ти́хо | 41 / 23,45,158,167 | тихо A2#655 | clear | recorded |
| то | L01 | 3 · то conj:coord, то conj:subord, то part | то 235302 то, 235303 то | invalid_input | 43,44 / 7,27,34,35 | то A2#645,A2#646 | clear | recorded |
| тобі | L17 S | 2 · ти noun:anim:s:v_dav:pron:pers:2, ти noun:anim:s:v_mis:pron:pers:2 | ти 234330 тобі́ | ok тобі́ | 108 / 43,108,156 | ти A1#671 | clear | recorded |
| товари | S | 3 · товар noun:inanim:p:v_naz, товар noun:inanim:p:v_zna, товар noun:inanim:p:v_kly | товар 235320 това́ри, 235321 no form | ok това́ри | 68 / — | товар B1#643 | clear | recorded |
| товару | S | 3 · товар noun:inanim:m:v_rod, товар noun:inanim:m:v_dav, товар noun:inanim:m:v_mis | товар 235320 това́ру, 235321 това́ру | ok това́ру | 68 / 82 | товар B1#643 | clear | recorded |
| той | L21 S | 3 · той adj:m:v_naz:pron:dem, той adj:m:v_zna:rinanim:pron:dem, той part | той 235593 той | invalid_input | 44,111 / 25,111,113,153 | той A1#633 | clear | recorded |
| тому | L59 S | 11 · те noun:inanim:n:v_dav:pron:dem, те noun:inanim:n:v_mis:pron:dem, той adj:m:v_dav:pron:dem, той adj:m:v_mis:pron:dem, той adj:n:v_dav:pron:dem, той adj:n:v_mis:pron:dem, том noun:inanim:m:v_rod, том noun:inanim:m:v_dav, том noun:inanim:m:v_mis, тому adv, тому conj:subord | те 232142 no form • той 235593 тому́/то́му • том 235775 no form, 235776 то́му • тому 235866 тому́ | ambiguous тому́ то́му → тому́ те Number=Sing,Case=Dat,Gender=Neut,upos=PRON ok тому́ | 41,43,68,111 / 1,43,45,111 | те A1#732 • той A1#633 • том B1#632 • тому A1#629,A2#630 | clear | recorded |
| тощо | S | 1 · тощо part | тощо 236720 то́що | ok то́що | 44 / 31,48,49,50 | тощо A2#612 | clear | recorded |
| трава | L55 | 1 · трава noun:inanim:f:v_naz | трава 236737 трава́ | ok трава́ | 68 / 37 | трава A2#611 | clear | recorded |
| травень | L28 | 2 · травень noun:inanim:m:v_naz, травень noun:inanim:m:v_zna | травень 236741 тра́вень | ok тра́вень | 26,68 / 9 | травень A1#610 | clear | recorded |
| травма | L52 S | 1 · травма noun:inanim:f:v_naz | травма 236789 тра́вма | ok тра́вма | 68 / — | травма B1#609 | clear | recorded |
| травня | L60 | 1 · травень noun:inanim:m:v_rod | травень 236741 тра́вня | ok тра́вня | 4,68 / 9,52,161 | травень A1#610 | clear | recorded |
| травні | L28 S | 7 · травень noun:inanim:m:v_mis, травень noun:inanim:p:v_naz, травень noun:inanim:p:v_zna, травень noun:inanim:p:v_kly, травний adj:p:v_naz, травний adj:p:v_zna:rinanim, травний adj:p:v_kly | травень 236741 тра́вні • травний 236808 травні́ | ambiguous тра́вні травні́ → тра́вні травень Case=Nom,Gender=Masc,Number=Plur,upos=NOUN ok тра́вні | 68,103 / — | травень A1#610 • травний — | clear | recorded |
| традиції | S | 6 · традиція noun:inanim:f:v_rod, традиція noun:inanim:f:v_dav, традиція noun:inanim:f:v_mis, традиція noun:inanim:p:v_naz, традиція noun:inanim:p:v_zna, традиція noun:inanim:p:v_kly | традиція 236869 тради́ції | ok тради́ції | 3,68 / 49,129 | традиція A1#600 | clear | recorded |
| трамвай | L39 | 2 · трамвай noun:inanim:m:v_naz, трамвай noun:inanim:m:v_zna | трамвай 236955 трамва́й | ok трамва́й | 68 / — | трамвай A1#598 | clear | recorded |
| транспорт | L39 S | 2 · транспорт noun:inanim:m:v_naz, транспорт noun:inanim:m:v_zna | транспорт 237109 тра́нспорт, 237110 тра́нспорт, 237111 транспо́рт | ambiguous тра́нспорт транспо́рт → тра́нспорт транспорт Gender=Masc,Number=Sing,upos=NOUN ambiguous тра́нспорт/транспо́рт · select тра́нспорт (237109, means of travel) | 68 / — | транспорт A1#596 | clear | recorded |
| треба | L23 S | 2 · треба noninfl:predic, треба noun:inanim:f:v_naz | треба 237350 тре́ба, 237351 тре́ба | ok тре́ба | 68 / 29,41,43,44 | треба A1#590 | clear | recorded |
| третього | L60 | 3 · третій adj:m:v_rod:numr, третій adj:m:v_zna:ranim:numr, третій adj:n:v_rod:numr | третій 237504 тре́тього | ok тре́тього | 5,26,106 / — | третій A1#581 | clear | recorded |
| третя | L26 S | 2 · третій adj:f:v_naz:numr, третій adj:f:v_kly:numr | третій 237504 тре́тя | ok тре́тя | 4,106 / 30,82,106,107 | третій A1#581 | clear | recorded |
| третє | L60 S | 3 · третій adj:n:v_naz:numr, третій adj:n:v_zna:numr, третій adj:n:v_kly:numr | третій 237504 тре́тє | ok тре́тє | 4,106 / 30,106,146,158 | третій A1#581 | clear | recorded |
| третій | L26 S | 5 · третій adj:m:v_naz:numr, третій adj:m:v_zna:rinanim:numr, третій adj:m:v_kly:numr, третій adj:f:v_dav:numr, третій adj:f:v_mis:numr | третій 237504 тре́тій | ok тре́тій | 106 / 18,106,115,160 | третій A1#581 | clear | recorded |
| три | L16 | 3 · терти verb:imperf:impr:s:2, три numr:p:v_naz, три numr:p:v_zna | терти 233995 три • три 237536 три | invalid_input | 105,116 / 25,35,38,67 | терти — • три A1#580 | clear | recorded |
| тридцять | L17 | 2 · тридцять numr:p:v_naz, тридцять numr:p:v_zna | тридцять 237699 три́дцять | ok три́дцять | 4,26,105 / 38,105 | тридцять A1#577 | clear | recorded |
| тринадцять | L17 | 2 · тринадцять numr:p:v_naz, тринадцять numr:p:v_zna | тринадцять 237867 трина́дцять | ok трина́дцять | 4,26,105 / 105 | тринадцять A1#570 | clear | recorded |
| турист | S | 1 · турист noun:anim:m:v_naz | турист 239541 тури́ст | ok тури́ст | 68 / — | турист A1#544 | clear | recorded |
| туристичні | S | 3 · туристичний adj:p:v_naz:compb, туристичний adj:p:v_zna:rinanim:compb, туристичний adj:p:v_kly:compb | туристичний 239542 туристи́чні | ok туристи́чні | 103 / — | туристичний A2#543 | clear | recorded |
| туристка | S | 1 · туристка noun:anim:f:v_naz | туристка 239545 тури́стка | ok тури́стка | 68 / — | туристка A1#542 | clear | recorded |
| тут | L01 S | 1 · тут adv:pron:dem | тут 239730 тут, 239731 тут | invalid_input | 41,111 / 24,43,144,154 | тут A1#539 | clear | recorded |
| ті | L21 S | 2 · той adj:p:v_naz:pron:dem, той adj:p:v_zna:rinanim:pron:dem | той 235593 ті | invalid_input | 111 / 35,44,50,89 | той A1#633 | clear | recorded |
| тіла | S | 4 · тіло noun:inanim:n:v_rod, тіло noun:inanim:p:v_naz, тіло noun:inanim:p:v_zna, тіло noun:inanim:p:v_kly | тіло 235039 тіла́/ті́ла | ambiguous тіла́ ті́ла → тіло Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok ті́ла | 68 / 82 | тіло A1#654 | clear | choice <!-- VERIFY --> |
| тіло | L52 S | 3 · тіло noun:inanim:n:v_naz, тіло noun:inanim:n:v_zna, тіло noun:inanim:n:v_kly | тіло 235039 ті́ло | ok ті́ло | 68 / — | тіло A1#654 | clear | recorded |
| у | L01 S | 1 · у prep | у 240176 у, 240177 у | invalid_input | 23,42 / 1,4,6,7 | у — | clear | recorded |
| увага | L40 S | 1 · увага noun:inanim:f:v_naz | увага 240411 ува́га, 240412 ува́га | ok ува́га | 5,68 / 23 | увага A1#530 | clear | recorded |
| увагу | S | 1 · увага noun:inanim:f:v_zna | увага 240411 ува́гу, 240412 ува́гу | ok ува́гу | 5,68 / 157,158 | увага A1#530 | clear | recorded |
| уважно | L31 | 1 · уважно adv:compb | уважно 240426 ува́жно | ok ува́жно | 41 / — | уважно A2#528 | clear | recorded |
| увечері | L29 | 1 · увечері adv | увечері 240504 уве́чері | ok уве́чері | 41 / 10,41,158,161 | увечері — | clear | recorded |
| уживання | S | 7 · уживання noun:inanim:n:v_naz, уживання noun:inanim:n:v_rod, уживання noun:inanim:n:v_zna, уживання noun:inanim:n:v_kly, уживання noun:inanim:p:v_naz, уживання noun:inanim:p:v_zna, уживання noun:inanim:p:v_kly | уживання 241379 ужива́ння | ok ужива́ння | 4,68 / 23,24,25,32 | уживання — | clear | recorded |
| уживаючи | S | 1 · уживаючи advp:imperf | уживаючи not_found | ok ужива́ючи | 4,41,120 / — | уживаючи — | clear | U <!-- VERIFY --> |
| узгодження | S | 7 · узгодження noun:inanim:n:v_naz, узгодження noun:inanim:n:v_rod, узгодження noun:inanim:n:v_zna, узгодження noun:inanim:n:v_kly, узгодження noun:inanim:p:v_naz, узгодження noun:inanim:p:v_zna, узгодження noun:inanim:p:v_kly | узгодження 241506 узго́дження | ok узго́дження | 4,5,68 / — | узгодження B2#524 | clear | recorded |
| указавши | S | 1 · указавши advp:perf | указавши not_found | ok указа́вши | 41,120 / — | указавши — | clear | U <!-- VERIFY --> |
| указівка | S | 1 · указівка noun:inanim:f:v_naz | указівка 241685 указі́вка | ok указі́вка | 68 / 167 | указівка — | clear | recorded |
| Україна | L13 S | 1 · Україна noun:inanim:f:v_naz:prop:geo | Україна 241958 Украї́на, 241959 украї́на | ok Украї́на | 3,50,68,152 / 23,37,40,50 | Україна — | clear | recorded |
| українець | L14 S | 1 · українець noun:anim:m:v_naz | українець 241960 Украї́нець, 241961 украї́нець | ok украї́нець | 3,26,68 / — | українець — | clear | recorded |
| України | L13 | 4 · Україна noun:inanim:f:v_rod:prop:geo, Україна noun:inanim:p:v_naz:prop:geo, Україна noun:inanim:p:v_zna:prop:geo, Україна noun:inanim:p:v_kly:prop:geo | Україна 241958 Украї́ни, 241959 украї́ни | ok Украї́ни | 3,50,68,152 / 6,36,45,47 | Україна — | clear | recorded |
| українка | L14 | 1 · українка noun:anim:f:v_naz | українка 241976 Украї́нка, 241977 украї́нка | ok украї́нка | 3,68 / 23,25,49,146 | українка — | clear | recorded |
| українська | L14 S | 4 · українська noun:inanim:f:v_naz, українська noun:inanim:f:v_kly, український adj:f:v_naz:compb, український adj:f:v_kly:compb | українська not_found • український 242009 Украї́нська, 242010 украї́нська | ok украї́нська | 3,26,68,103 / 53,146,163,167 | українська — • український — | clear | recorded |
| український | L14 S | 3 · український adj:m:v_naz:compb, український adj:m:v_zna:rinanim:compb, український adj:m:v_kly:compb | український 242009 Украї́нський, 242010 украї́нський | ok украї́нський | 3,26,103 / 54,62,160,167 | український — | clear | recorded |
| українською | L14 | 2 · українська noun:inanim:f:v_oru, український adj:f:v_oru:compb | українська not_found • український 242009 Украї́нською, 242010 украї́нською | ok украї́нською | 3,4,26,68,103 / 128,129,132,134 | українська — • український — | clear | recorded |
| української | S | 2 · українська noun:inanim:f:v_rod, український adj:f:v_rod:compb | українська not_found • український 242009 Украї́нської, 242010 украї́нської | ok украї́нської | 3,26,68,103 / 9,23,25,34 | українська — • український — | clear | recorded |
| українську | S | 2 · українська noun:inanim:f:v_zna, український adj:f:v_zna:compb | українська not_found • український 242009 Украї́нську, 242010 украї́нську | ok украї́нську | 3,26,68,103 / 50,130,133 | українська — • український — | clear | recorded |
| українській | S | 4 · українська noun:inanim:f:v_dav, українська noun:inanim:f:v_mis, український adj:f:v_dav:compb, український adj:f:v_mis:compb | українська not_found • український 242009 Украї́нській, 242010 украї́нській | ok украї́нській | 3,26,68,103 / 9,23,32,34 | українська — • український — | clear | recorded |
| Україну | L41 S | 1 · Україна noun:inanim:f:v_zna:prop:geo | Україна 241958 Украї́ну, 241959 украї́ну | ok Украї́ну | 3,50,68,152 / 161 | Україна — | clear | recorded |
| Україні | L13 S | 2 · Україна noun:inanim:f:v_dav:prop:geo, Україна noun:inanim:f:v_mis:prop:geo | Україна 241958 Украї́ні, 241959 украї́ні | ok Украї́ні | 3,50,68,152 / 57,157,159,167 | Україна — | clear | recorded |
| улюблена | L30 | 2 · улюблений adj:f:v_naz:adjp:pasv:perf:compb, улюблений adj:f:v_kly:adjp:pasv:perf:compb | улюблений 242506 улю́блена, 242507 улю́блена | ok улю́блена | 4,103 / — | улюблений A1#520 | clear | recorded |
| улюблений | L30 | 3 · улюблений adj:m:v_naz:adjp:pasv:perf:compb, улюблений adj:m:v_zna:rinanim:adjp:pasv:perf:compb, улюблений adj:m:v_kly:adjp:pasv:perf:compb | улюблений 242506 улю́блений, 242507 улю́блений | ok улю́блений | 4,103 / — | улюблений A1#520 | clear | recorded |
| умовах | S | 1 · умова noun:inanim:p:v_mis | умова 242762 умо́вах | ok умо́вах | 68 / 167 | умова B1#518 | clear | recorded |
| умінь | S | 1 · уміння noun:inanim:p:v_rod | уміння 242710 умі́нь | ok умі́нь | 26,68 / 68,89 | уміння — | clear | recorded |
| університет | L22 S | 2 · університет noun:inanim:m:v_naz, університет noun:inanim:m:v_zna | університет 243012 університе́т | ok університе́т | 68 / 50,54,62,163 | університет A1#514 | clear | recorded |
| університеті | L22 | 1 · університет noun:inanim:m:v_mis | університет 243012 університе́ті | ok університе́ті | 68 / — | університет A1#514 | clear | recorded |
| уподобання | S | 7 · уподобання noun:inanim:n:v_naz, уподобання noun:inanim:n:v_rod, уподобання noun:inanim:n:v_zna, уподобання noun:inanim:n:v_kly, уподобання noun:inanim:p:v_naz, уподобання noun:inanim:p:v_zna, уподобання noun:inanim:p:v_kly | уподобання 243453 уподо́бання | ok уподо́бання | 4,68 / — | уподобання B2#510 | clear | recorded |
| упізнаючи | S | 1 · упізнаючи advp:imperf | упізнаючи not_found | ok упізнаючи́ | 4,41,120 / — | упізнаючи — | clear | U <!-- VERIFY --> |
| урок | L22 | 4 · урка noun:anim:p:v_rod:slang, урка noun:anim:p:v_zna:slang, урок noun:inanim:m:v_naz, урок noun:inanim:m:v_zna | урка 244050 у́рок • урок 5489 уро́к | ambiguous уро́к у́рок → уро́к урок Gender=Masc,Number=Sing,upos=NOUN ok уро́к | 68 / — | урка — • урок A1#507 | clear | recorded |
| усмішка | L33 | 1 · усмішка noun:inanim:f:v_naz | усмішка 244648 у́смі́шка | ok у́смі́шка | 68 / 158 | усмішка B1#503 | clear | recorded |
| усного | S | 3 · усний adj:m:v_rod, усний adj:m:v_zna:ranim, усний adj:n:v_rod | усний 244667 у́сного | ok у́сного | 5,103 / — | усний B1#502 | clear | recorded |
| усній | S | 2 · усний adj:f:v_dav, усний adj:f:v_mis | усний 244667 у́сній | ok у́сній | 103 / — | усний B1#502 | clear | recorded |
| успіх | L60 | 2 · успіх noun:inanim:m:v_naz, успіх noun:inanim:m:v_zna | успіх 244754 у́спіх | ok у́спіх | 68 / 67,156 | успіх A2#500 | clear | recorded |
| успіху | L61 S | 4 · успіх noun:inanim:m:v_rod, успіх noun:inanim:m:v_dav, успіх noun:inanim:m:v_mis, успіх noun:inanim:m:v_kly | успіх 244754 у́спіху | ok у́спіху | 68 / 82 | успіх A2#500 | clear | recorded |
| установити | S | 1 · установити verb:perf:inf | установити 244822 установи́ти | ok установи́ти | 118 / — | установити — | clear | recorded |
| утворення | S | 7 · утворення noun:inanim:n:v_naz, утворення noun:inanim:n:v_rod, утворення noun:inanim:n:v_zna, утворення noun:inanim:n:v_kly, утворення noun:inanim:p:v_naz, утворення noun:inanim:p:v_zna, утворення noun:inanim:p:v_kly | утворення 245110 утво́рення | ok утво́рення | 4,68 / 19,32,61 | утворення B1#494 | clear | recorded |
| участь | S | 2 · участь noun:inanim:f:v_naz, участь noun:inanim:f:v_zna | участь 245771 у́часть | ok у́часть | 26,68 / — | участь B1#488 | clear | recorded |
| учень | L22 | 2 · учення noun:inanim:p:v_rod, учень noun:anim:m:v_naz | учення 245787 уче́нь • учень 245788 у́чень | ambiguous уче́нь у́чень → у́чень учень Animacy=Anim,Gender=Masc,Number=Sing,upos=NOUN ok у́чень | 26,68 / 10,32,167 | учення — • учень A1#486 | clear | recorded |
| учителеві | S | 5 · учителів adj:p:v_naz, учителів adj:p:v_zna:rinanim, учителів adj:p:v_kly, учитель noun:anim:m:v_dav, учитель noun:anim:m:v_mis | учителів 245812 учи́телеві • учитель 245813 учи́телеві | ok учи́телеві | 68,103 / 86 | учителів — • учитель — | clear | recorded |
| учитель | L15 S | 1 · учитель noun:anim:m:v_naz | учитель 245813 учи́тель | ok учи́тель | 26,68 / 23,25,67 | учитель — | clear | recorded |
| учителька | L15 | 1 · учителька noun:anim:f:v_naz | учителька 245814 учи́телька | ok учи́телька | 26,68 / 23,158,161 | учителька — | clear | recorded |
| учителю | S | 3 · учитель noun:anim:m:v_dav, учитель noun:anim:m:v_mis, учитель noun:anim:m:v_kly | учитель 245813 учи́телю | ok учи́телю | 4,68 / 86 | учитель — | clear | recorded |
| учителя | L43 S | 2 · учитель noun:anim:m:v_rod, учитель noun:anim:m:v_zna | учитель 245813 учи́теля | ok учи́теля | 4,68 / 52,54,82 | учитель — | clear | recorded |
| учителі | S | 4 · учитель noun:anim:m:v_mis, учитель noun:anim:p:v_naz, учитель noun:anim:p:v_zna:rare, учитель noun:anim:p:v_kly | учитель 245813 учителі́/учи́телі | ambiguous учителі́ учи́телі → учитель Animacy=Anim,Case=Loc,Gender=Masc,Number=Sing,upos=NOUN ok учи́телі | 68 / 86,94,158 | учитель — | clear | choice <!-- VERIFY --> |
| учора | L32 S | 1 · учора adv | учора 245834 учо́ра | ok учо́ра | 41 / 167 | учора — | clear | recorded |
| ф | L06 | 0 · 0 | ф not_found | invalid_input | 45 / 7,18,23,24 | ф — | hit | symbol or fragment |
| фемінітивних | S | 3 · фемінітивний adj:p:v_rod, фемінітивний adj:p:v_zna:ranim, фемінітивний adj:p:v_mis | фемінітивний 247097 фемініти́вних | ok фемініти́вних | 103 / — | фемінітивний — | clear | recorded |
| фонетика | S | 1 · фонетика noun:inanim:f:v_naz | фонетика 248721 фоне́тика | ok фоне́тика | 68 / — | фонетика B2#427 | clear | recorded |
| форм | S | 1 · форма noun:inanim:p:v_rod | форма 248826 форм | invalid_input | 68 / 9,10,54,88 | форма A1#423 | clear | recorded |
| формах | S | 1 · форма noun:inanim:p:v_mis | форма 248826 фо́рмах | ok фо́рмах | 68 / 9,14,26,30 | форма A1#423 | clear | recorded |
| форми | S | 4 · форма noun:inanim:f:v_rod, форма noun:inanim:p:v_naz, форма noun:inanim:p:v_zna, форма noun:inanim:p:v_kly | форма 248826 фо́рми | ok фо́рми | 68 / 9,30,41,68 | форма A1#423 | clear | recorded |
| формули | S | 4 · формула noun:inanim:f:v_rod, формула noun:inanim:p:v_naz, формула noun:inanim:p:v_zna, формула noun:inanim:p:v_kly | формула 248905 фо́рмули | ok фо́рмули | 68 / — | формула B1#419 | clear | recorded |
| формуляр | S | 2 · формуляр noun:inanim:m:v_naz, формуляр noun:inanim:m:v_zna | формуляр 248912 формуля́р | ok формуля́р | 4,68 / — | формуляр — | clear | recorded |
| формуляри | S | 3 · формуляр noun:inanim:p:v_naz, формуляр noun:inanim:p:v_zna, формуляр noun:inanim:p:v_kly | формуляр 248912 формуля́ри | ok формуля́ри | 4,68 / — | формуляр — | clear | recorded |
| формі | S | 2 · форма noun:inanim:f:v_dav, форма noun:inanim:f:v_mis | форма 248826 фо́рмі | ok фо́рмі | 68 / 17,27,36,78 | форма A1#423 | clear | recorded |
| фото | L06 S | 17 · фото noun:inanim:n:v_naz:alt, фото noun:inanim:n:v_zna:alt, фото noun:inanim:n:v_kly:alt, фото noun:inanim:n:v_naz:nv, фото noun:inanim:n:v_rod:nv, фото noun:inanim:n:v_dav:nv, фото noun:inanim:n:v_zna:nv, фото noun:inanim:n:v_oru:nv, фото noun:inanim:n:v_mis:nv, фото noun:inanim:n:v_kly:nv, фото noun:inanim:p:v_naz:nv, фото noun:inanim:p:v_rod:nv, фото noun:inanim:p:v_dav:nv, фото noun:inanim:p:v_zna:nv, фото noun:inanim:p:v_oru:nv, фото noun:inanim:p:v_mis:nv, фото noun:inanim:p:v_kly:nv | фото 13601 фо́то | ok фо́то | 68 / — | фото A1#416 | clear | recorded |
| фрагменти | S | 3 · фрагмент noun:inanim:p:v_naz, фрагмент noun:inanim:p:v_zna, фрагмент noun:inanim:p:v_kly | фрагмент 249420 фрагме́нти | ok фрагме́нти | 5,68 / — | фрагмент — | clear | recorded |
| фразами | S | 1 · фраза noun:inanim:p:v_oru | фраза 249430 фра́зами | ok фра́зами | 68 / — | фраза A1#406 | clear | recorded |
| фразах | S | 1 · фраза noun:inanim:p:v_mis | фраза 249430 фра́зах | ok фра́зах | 68 / — | фраза A1#406 | clear | recorded |
| фрази | S | 4 · фраза noun:inanim:f:v_rod, фраза noun:inanim:p:v_naz, фраза noun:inanim:p:v_zna, фраза noun:inanim:p:v_kly | фраза 249430 фра́зи | ok фра́зи | 68 / — | фраза A1#406 | clear | recorded |
| фрукти | L47 S | 3 · фрукт noun:inanim:p:v_naz, фрукт noun:inanim:p:v_zna, фрукт noun:inanim:p:v_kly | фрукт 249755 фру́кти | ok фру́кти | 68 / — | фрукт A1#403 | clear | recorded |
| функційним | S | 3 · функційний adj:m:v_oru, функційний adj:n:v_oru, функційний adj:p:v_dav | функційний 249933 функці́йним | ok функці́йним | 103 / — | функційний — | clear | recorded |
| футбол | L30 | 2 · футбол noun:inanim:m:v_naz, футбол noun:inanim:m:v_zna | футбол 250045 футбо́л | ok футбо́л | 68 / 52,121,163 | футбол A1#397 | clear | recorded |
| фільм | L26 | 2 · фільм noun:inanim:m:v_naz, фільм noun:inanim:m:v_zna | фільм 247917 фільм | invalid_input | 26,68 / 139 | фільм A1#442 | clear | recorded |
| х | L05 | 0 · 0 | х not_found | invalid_input | 45 / 12,14,19,21 | х — | hit | symbol or fragment |
| характер | S | 2 · характер noun:inanim:m:v_naz, характер noun:inanim:m:v_zna | характер 250588 хара́ктер | ok хара́ктер | 68 / 158 | характер A1#389 | clear | recorded |
| характерні | S | 3 · характерний adj:p:v_naz:compb, характерний adj:p:v_zna:rinanim:compb, характерний adj:p:v_kly:compb | характерний 250600 хара́ктерні, 250601 характе́рні | ambiguous хара́ктерні характе́рні | 103 / — | характерний B1#386 | clear | choice <!-- VERIFY --> |
| хвилин | L26 S | 1 · хвилина noun:inanim:p:v_rod | хвилина 251038 хвили́н | ok хвили́н | 68 / — | хвилина A1#380 | clear | recorded |
| хвилина | L25 | 1 · хвилина noun:inanim:f:v_naz | хвилина 251038 хвили́на | ok хвили́на | 68 / 62,155 | хвилина A1#380 | clear | recorded |
| хвилини | S | 4 · хвилина noun:inanim:f:v_rod, хвилина noun:inanim:p:v_naz, хвилина noun:inanim:p:v_zna, хвилина noun:inanim:p:v_kly | хвилина 251038 хвили́ни | ok хвили́ни | 68 / — | хвилина A1#380 | clear | recorded |
| хвилинка | L53 | 1 · хвилинка noun:inanim:f:v_naz | хвилинка 251039 хвили́нка | ok хвили́нка | 68 / — | хвилинка A2#379 | clear | recorded |
| хвора | L59 | 4 · хвора noun:anim:f:v_naz, хвора noun:anim:f:v_kly, хворий adj:f:v_naz:compb, хворий adj:f:v_kly:compb | хвора 251123 хво́ра • хворий 251125 хво́ра, 251126 no form | ok хво́ра | 68,103 / — | хвора — • хворий A1#371,A2#372 | clear | recorded |
| хворий | L52 S | 5 · хворий adj:m:v_naz:compb, хворий adj:m:v_zna:rinanim:compb, хворий adj:m:v_kly:compb, хворий noun:anim:m:v_naz, хворий noun:anim:m:v_kly | хворий 251125 хво́рий, 251126 хво́рий | ok хво́рий | 68,103 / — | хворий A1#371,A2#372 | clear | recorded |
| хворобливі | S | 3 · хворобливий adj:p:v_naz:compb, хворобливий adj:p:v_zna:rinanim:compb, хворобливий adj:p:v_kly:compb | хворобливий 251131 хворобли́ві | ok хворобли́ві | 103 / — | хворобливий — | clear | recorded |
| хліб | L05 S | 2 · хліб noun:inanim:m:v_naz, хліб noun:inanim:m:v_zna | хліб 251897 хліб, 251898 хліб | invalid_input | 68 / 49,113,159 | хліб A1#355 | clear | recorded |
| хмара | L54 | 1 · хмара noun:inanim:f:v_naz | хмара 252285 Хма́ра, 252286 хма́ра | ok хма́ра | 68 / 51 | хмара A1#348 | clear | recorded |
| хобі | L30 S | 14 · хобі noun:inanim:n:v_naz:nv, хобі noun:inanim:n:v_rod:nv, хобі noun:inanim:n:v_dav:nv, хобі noun:inanim:n:v_zna:nv, хобі noun:inanim:n:v_oru:nv, хобі noun:inanim:n:v_mis:nv, хобі noun:inanim:n:v_kly:nv, хобі noun:inanim:p:v_naz:nv, хобі noun:inanim:p:v_rod:nv, хобі noun:inanim:p:v_dav:nv, хобі noun:inanim:p:v_zna:nv, хобі noun:inanim:p:v_oru:nv, хобі noun:inanim:p:v_mis:nv, хобі noun:inanim:p:v_kly:nv | хобі 252445 Хо́бі, 252446 хо́бі | ok хо́бі | 68 / 122 | хобі A1#343 | clear | recorded |
| холодна | L54 S | 2 · холодний adj:f:v_naz:compb, холодний adj:f:v_kly:compb | холодний 252732 Холо́дна, 252733 холо́дна | ok холо́дна | 103 / 161 | холодний A1#334 | clear | recorded |
| холодний | L23 S | 3 · холодний adj:m:v_naz:compb, холодний adj:m:v_zna:rinanim:compb, холодний adj:m:v_kly:compb | холодний 252732 Холо́дний, 252733 холо́дний | ok холо́дний | 103 / 33,154 | холодний A1#334 | clear | recorded |
| холодно | L52 S | 1 · холодно adv:compb:predic | холодно 252745 хо́лодно | ok хо́лодно | 41 / 158 | холодно A1#332 | clear | recorded |
| холодну | L23 | 1 · холодний adj:f:v_zna:compb | холодний 252732 Холо́дну, 252733 холо́дну | ok холо́дну | 103 / — | холодний A1#334 | clear | recorded |
| хороших | S | 3 · хороший adj:p:v_rod:compb, хороший adj:p:v_zna:ranim:compb, хороший adj:p:v_mis:compb | хороший 253118 хоро́ших | ok хоро́ших | 103 / — | хороший A2#327 | clear | recorded |
| хотіти | L23 | 1 · хотіти verb:imperf:inf | хотіти 253222 хоті́ти | ok хоті́ти | 118 / 115,118 | хотіти A1#324 | clear | recorded |
| хочемо | L58 | 2 · хотіти verb:imperf:pres:p:1, хтіти verb:imperf:pres:p:1 | хотіти 253222 хо́чемо • хтіти 253992 хо́чемо | ok хо́чемо | 115 / 163 | хотіти A1#324 • хтіти — | clear | recorded |
| хочете | L24 | 2 · хотіти verb:imperf:pres:p:2, хтіти verb:imperf:pres:p:2 | хотіти 253222 хо́чете • хтіти 253992 хо́чете | ok хо́чете | 115 / — | хотіти A1#324 • хтіти — | clear | recorded |
| хочу | L23 S | 2 · хотіти verb:imperf:pres:s:1, хтіти verb:imperf:pres:s:1 | хотіти 253222 хо́чу • хтіти 253992 хо́чу | ok хо́чу | 115 / 115,155,158,161 | хотіти A1#324 • хтіти — | clear | recorded |
| хто | L10 S | 1 · хто noun:anim:m:v_naz:pron:int:rel | хто 13597 parse_error • §112 | invalid_input | 112 / 24,45,48,112 | хто A1#312 | clear | recorded |
| ц | L06 | 12 · ц noun:inanim:m:v_naz:nv:abbr, ц noun:inanim:m:v_rod:nv:abbr, ц noun:inanim:m:v_dav:nv:abbr, ц noun:inanim:m:v_zna:nv:abbr, ц noun:inanim:m:v_oru:nv:abbr, ц noun:inanim:m:v_mis:nv:abbr, ц noun:inanim:p:v_naz:nv:abbr, ц noun:inanim:p:v_rod:nv:abbr, ц noun:inanim:p:v_dav:nv:abbr, ц noun:inanim:p:v_zna:nv:abbr, ц noun:inanim:p:v_oru:nv:abbr, ц noun:inanim:p:v_mis:nv:abbr | ц not_found | invalid_input | 45,68 / 12,19,21,25 | ц — | clear | symbol or fragment |
| це | L10 S | 5 · це noun:inanim:n:v_naz:pron:dem, це noun:inanim:n:v_zna:pron:dem, це part, цей adj:n:v_naz:pron:dem, цей adj:n:v_zna:pron:dem | це 254610 це • цей 247357 це | invalid_input | 44,111 / 11,23,24,40 | це A1#292,A1#293 • цей A1#291 | clear | recorded |
| цей | L21 S | 2 · цей adj:m:v_naz:pron:dem, цей adj:m:v_zna:rinanim:pron:dem | цей 247357 цей | invalid_input | 111 / 44,95,111,113 | цей A1#291 | clear | recorded |
| центр | L37 | 4 · центр noun:inanim:m:v_naz:xp1, центр noun:inanim:m:v_zna:xp1, центр noun:inanim:m:v_naz:xp2, центр noun:inanim:m:v_zna:xp2 | центр 254829 центр, 254830 центр, 254831 центр | invalid_input | 68 / 127 | центр A1#289 | clear | recorded |
| церква | L37 S | 1 · церква noun:inanim:f:v_naz | церква 254982 це́рква | ok це́рква | 68 / 50,53,55,76 | церква A1#286 | clear | recorded |
| цифра | L16 | 1 · цифра noun:inanim:f:v_naz | цифра 255625 ци́фра | ok ци́фра | 68 / 129 | цифра A2#278 | clear | recorded |
| цукор | L06 | 2 · цукор noun:inanim:m:v_naz, цукор noun:inanim:m:v_zna | цукор 256035 цу́кор, 256036 цу́кор | ok цу́кор | 68 / — | цукор A1#263 | clear | recorded |
| ця | L21 S | 1 · цей adj:f:v_naz:pron:dem | цей 247357 ця | invalid_input | 4,111 / 44,111 | цей A1#291 | clear | recorded |
| ці | L21 S | 2 · цей adj:p:v_naz:pron:dem, цей adj:p:v_zna:rinanim:pron:dem | цей 247357 ці | invalid_input | 111 / 9,32,33,41 | цей A1#291 | clear | recorded |
| цікава | S | 2 · цікавий adj:f:v_naz:compb, цікавий adj:f:v_kly:compb | цікавий 255712 ціка́ва | ok ціка́ва | 103 / 44 | цікавий A1#277 | clear | recorded |
| цікавий | L32 | 3 · цікавий adj:m:v_naz:compb:predic, цікавий adj:m:v_zna:rinanim:compb, цікавий adj:m:v_kly:compb | цікавий 255712 ціка́вий | ok ціка́вий | 103 / — | цікавий A1#277 | clear | recorded |
| цікаву | S | 1 · цікавий adj:f:v_zna:compb | цікавий 255712 ціка́ву | ok ціка́ву | 103 / — | цікавий A1#277 | clear | recorded |
| цікаві | S | 3 · цікавий adj:p:v_naz:compb, цікавий adj:p:v_zna:rinanim:compb, цікавий adj:p:v_kly:compb | цікавий 255712 ціка́ві | ok ціка́ві | 103 / — | цікавий A1#277 | clear | recorded |
| ціна | L45 | 1 · ціна noun:inanim:f:v_naz | ціна 255822 ціна́ | ok ціна́ | 68 / — | ціна A1#266 | clear | recorded |
| цінника | S | 1 · цінник noun:inanim:m:v_rod | цінник 255830 цінника́ | ok цінника́ | 68 / — | цінник — | clear | recorded |
| ч | L04 | 0 · 0 | ч not_found | invalid_input | 45 / 10,14,16,19 | ч — | hit | symbol or fragment |
| чай | L04 S | 2 · чай noun:inanim:m:v_naz, чай noun:inanim:m:v_zna | чай 256473 чай | invalid_input | 68 / 158 | чай A1#259 | clear | recorded |
| час | L25 S | 2 · час noun:inanim:m:v_naz:predic, час noun:inanim:m:v_zna | час 14 час | invalid_input | 68 / 9,19,20,22 | час A1#253 | clear | recorded |
| часи | S | 3 · час noun:inanim:p:v_naz, час noun:inanim:p:v_zna, час noun:inanim:p:v_kly | час 14 часи́ | ok часи́ | 68 / — | час A1#253 | clear | recorded |
| часові | S | 5 · час noun:inanim:m:v_dav, час noun:inanim:m:v_mis, часовий adj:p:v_naz, часовий adj:p:v_zna:rinanim, часовий adj:p:v_kly | час 14 ча́сові • часовий 256800 часові́ | ambiguous ча́сові часові́ → час Case=Dat,Gender=Masc,Number=Sing,upos=NOUN ok ча́сові | 68,103 / — | час A1#253 • часовий B1#250 | clear | choice <!-- VERIFY --> |
| частин | S | 1 · частина noun:inanim:p:v_rod | частина 256827 части́н | ok части́н | 68 / 32,40,41,53 | частина A1#249 | clear | recorded |
| частина | L42 | 1 · частина noun:inanim:f:v_naz | частина 256827 части́на | ok части́на | 68 / 35,40,48,61 | частина A1#249 | clear | recorded |
| частини | S | 4 · частина noun:inanim:f:v_rod, частина noun:inanim:p:v_naz, частина noun:inanim:p:v_zna, частина noun:inanim:p:v_kly | частина 256827 части́ни | ok части́ни | 68 / 7,29,35,36 | частина A1#249 | clear | recorded |
| частиною | S | 1 · частина noun:inanim:f:v_oru | частина 256827 части́ною | ok части́ною | 4,68 / 9,35,36,40 | частина A1#249 | clear | recorded |
| часткове | S | 3 · частковий adj:n:v_naz, частковий adj:n:v_zna, частковий adj:n:v_kly | частковий 256848 частко́ве, 256849 часткове́ | ambiguous частко́ве часткове́ | 103 / — | частковий — | clear | choice <!-- VERIFY --> |
| часто | L29 | 1 · часто adv:compb | часто 256853 ча́сто | ok ча́сто | 41 / 35,89,155,156 | часто A1#246 | clear | recorded |
| часу | S | 3 · час noun:inanim:m:v_rod, час noun:inanim:m:v_dav, час noun:inanim:m:v_mis | час 14 ча́су | ok ча́су | 68 / 9,14,15,16 | час A1#253 | clear | recorded |
| часі | S | 1 · час noun:inanim:m:v_mis | час 14 ча́сі | ok ча́сі | 68 / 115 | час A1#253 | clear | recorded |
| чашка | L24 | 1 · чашка noun:inanim:f:v_naz | чашка 256951 ча́шка | ok ча́шка | 68 / — | чашка A1#243 | clear | recorded |
| чек | L49 | 3 · чек noun:inanim:m:v_naz, чек noun:inanim:m:v_zna, чека noun:inanim:p:v_rod | чек 257071 чек, 257072 чек, 257073 чек • чека 257074 чек, 257075 no form | invalid_input | 68 / — | чек A2#241 • чека — | clear | recorded |
| чекайте | L53 S | 1 · чекати verb:imperf:impr:p:2 | чекати 257092 чека́йте | ok чека́йте | 116 / — | чекати A1#240 | clear | recorded |
| чекати | L53 | 1 · чекати verb:imperf:inf | чекати 257092 чека́ти | ok чека́ти | 118 / 11 | чекати A1#240 | clear | recorded |
| чекає | L53 S | 1 · чекати verb:imperf:pres:s:3 | чекати 257092 чека́є | ok чека́є | 4,115 / — | чекати A1#240 | clear | recorded |
| чекаємо | L53 | 1 · чекати verb:imperf:pres:p:1 | чекати 257092 чека́ємо | ok чека́ємо | 4,115 / — | чекати A1#240 | clear | recorded |
| чеку | S | 4 · чек noun:inanim:m:v_dav, чек noun:inanim:m:v_mis, чек noun:inanim:m:v_kly, чека noun:inanim:f:v_zna | чек 257071 че́ку, 257072 че́ку, 257073 че́ку • чека 257074 чеку́, 257075 no form | ambiguous че́ку чеку́ | 68 / — | чек A2#241 • чека — | clear | choice <!-- VERIFY --> |
| чемно | L34 | 1 · чемно adv:compb | чемно 257185 че́мно | ok че́мно | 41 / — | чемно — | clear | recorded |
| червень | L28 | 2 · червень noun:inanim:m:v_naz, червень noun:inanim:m:v_zna | червень 257296 Че́рвень, 257297 че́рвень, 257298 че́рвень | ok че́рвень | 26,68 / — | червень A1#235 | clear | recorded |
| червні | L28 | 4 · червень noun:inanim:m:v_mis, червень noun:inanim:p:v_naz, червень noun:inanim:p:v_zna, червень noun:inanim:p:v_kly | червень 257296 Че́рвні, 257297 че́рвні, 257298 no form | ok че́рвні | 68 / — | червень A1#235 | clear | recorded |
| червоний | L21 | 3 · червоний adj:m:v_naz:compb, червоний adj:m:v_zna:rinanim:compb, червоний adj:m:v_kly:compb | червоний 257341 черво́ний | ok черво́ний | 103 / 50,161,163 | червоний A1#234 | clear | recorded |
| чергування | S | 7 · чергування noun:inanim:n:v_naz, чергування noun:inanim:n:v_rod, чергування noun:inanim:n:v_zna, чергування noun:inanim:n:v_kly, чергування noun:inanim:p:v_naz, чергування noun:inanim:p:v_zna, чергування noun:inanim:p:v_kly | чергування 257515 чергува́ння | ok чергува́ння | 4,5,68 / 9,11,12,18 | чергування B2#232 | clear | recorded |
| черя | S | 0 · 0 | черя not_found | pending | 4,63 / — | черя — | clear | symbol or fragment |
| четвер | L27 | 2 · четвер noun:inanim:m:v_naz, четвер noun:inanim:m:v_zna | четвер 258066 четве́р | ok четве́р | 68 / — | четвер A1#222 | clear | recorded |
| четверта | L26 | 2 · четвертий adj:f:v_naz:numr, четвертий adj:f:v_kly:numr | четвертий 258086 четве́рта | ok четве́рта | 106 / 107 | четвертий A1#220 | clear | recorded |
| четвертий | L26 | 3 · четвертий adj:m:v_naz:numr, четвертий adj:m:v_zna:rinanim:numr, четвертий adj:m:v_kly:numr | четвертий 258086 четве́ртий | ok четве́ртий | 106 / 10,106 | четвертий A1#220 | clear | recorded |
| чи | L12 S | 3 · чи conj:coord, чи conj:subord, чи part | чи 258218 чи, 258219 чи | invalid_input | 43,44 / 23,25,29,35 | чи A1#218,A1#219 | clear | recorded |
| числа | L60 | 4 · число noun:inanim:n:v_rod, число noun:inanim:p:v_naz, число noun:inanim:p:v_zna, число noun:inanim:p:v_kly | число 258522 чи́сла/числа́ | ambiguous чи́сла числа́ → числа́ число Case=Gen,Gender=Neut,Number=Sing,upos=NOUN ok числа́ | 68 / — | число A1#211 | clear | recorded |
| число | L60 | 3 · число noun:inanim:n:v_naz, число noun:inanim:n:v_zna, число noun:inanim:n:v_kly | число 258522 число́ | ok число́ | 68 / — | число A1#211 | clear | recorded |
| числових | S | 3 · числовий adj:p:v_rod, числовий adj:p:v_zna:ranim, числовий adj:p:v_mis | числовий 258523 числови́х | ok числови́х | 103 / 35 | числовий — | clear | recorded |
| числі | S | 1 · число noun:inanim:n:v_mis | число 258522 числі́ | ok числі́ | 68 / 158,167 | число A1#211 | clear | recorded |
| числівник | S | 2 · числівник noun:inanim:m:v_naz, числівник noun:inanim:m:v_zna | числівник 258520 числі́вник | ok числі́вник | 68 / 35,36,40,105 | числівник A2#212 | clear | recorded |
| числівників | S | 1 · числівник noun:inanim:p:v_rod | числівник 258520 числі́вників | ok числі́вників | 68 / 10,35,36,41 | числівник A2#212 | clear | recorded |
| читав | L32 S | 1 · читати verb:imperf:past:m | читати 258655 чита́в | ok чита́в | 115 / — | читати A1#204 | clear | recorded |
| читай | L34 S | 1 · читати verb:imperf:impr:s:2 | читати 258655 чита́й | ok чита́й | 116 / — | читати A1#204 | clear | recorded |
| читайте | L31 S | 1 · читати verb:imperf:impr:p:2 | читати 258655 чита́йте | ok чита́йте | 116 / 158 | читати A1#204 | clear | recorded |
| читала | L32 S | 1 · читати verb:imperf:past:f | читати 258655 чита́ла | ok чита́ла | 115 / — | читати A1#204 | clear | recorded |
| читали | L32 S | 1 · читати verb:imperf:past:p | читати 258655 чита́ли | ok чита́ли | 115 / — | читати A1#204 | clear | recorded |
| читало | L32 S | 1 · читати verb:imperf:past:n | читати 258655 чита́ло | ok чита́ло | 115 / — | читати A1#204 | clear | recorded |
| читання | L30 S | 7 · читання noun:inanim:n:v_naz, читання noun:inanim:n:v_rod, читання noun:inanim:n:v_zna, читання noun:inanim:n:v_kly, читання noun:inanim:p:v_naz, читання noun:inanim:p:v_zna, читання noun:inanim:p:v_kly | читання 258653 чита́ння | ok чита́ння | 4,68 / 49 | читання A2#205 | clear | recorded |
| читати | L22 S | 1 · читати verb:imperf:inf | читати 258655 чита́ти | ok чита́ти | 118 / 158,164 | читати A1#204 | clear | recorded |
| читач | L33 | 1 · читач noun:anim:m:v_naz | читач 258658 чита́ч | ok чита́ч | 68 / 161 | читач B1#202 | clear | recorded |
| читаю | L22 S | 1 · читати verb:imperf:pres:s:1 | читати 258655 чита́ю | ok чита́ю | 4,115 / — | читати A1#204 | clear | recorded |
| читають | L22 S | 1 · читати verb:imperf:pres:p:3 | читати 258655 чита́ють | ok чита́ють | 4,26,115 / — | читати A1#204 | clear | recorded |
| читає | L22 S | 1 · читати verb:imperf:pres:s:3 | читати 258655 чита́є | ok чита́є | 4,115 / — | читати A1#204 | clear | recorded |
| читаємо | L22 S | 1 · читати verb:imperf:pres:p:1 | читати 258655 чита́ємо | ok чита́ємо | 4,115 / 107 | читати A1#204 | clear | recorded |
| читаєте | L22 S | 1 · читати verb:imperf:pres:p:2 | читати 258655 чита́єте | ok чита́єте | 4,115 / — | читати A1#204 | clear | recorded |
| читаєш | L22 S | 1 · читати verb:imperf:pres:s:2 | читати 258655 чита́єш | ok чита́єш | 4,115 / — | читати A1#204 | clear | recorded |
| чиюсь | S | 1 · чийсь adj:f:v_zna:pron:ind | чийсь 258284 чию́сь | ok чию́сь | 4,26,39 / — | чийсь — | clear | recorded |
| член | S | 3 · член noun:anim:m:v_naz, член noun:inanim:m:v_naz, член noun:inanim:m:v_zna | член 258776 член, 258777 член | invalid_input | 68 / 158,161 | член B1#196 | clear | recorded |
| члени | S | 6 · член noun:anim:p:v_naz, член noun:anim:p:v_zna:rare, член noun:anim:p:v_kly, член noun:inanim:p:v_naz, член noun:inanim:p:v_zna, член noun:inanim:p:v_kly | член 258776 чле́ни, 258777 чле́ни | ok чле́ни | 68 / 158,160 | член B1#196 | clear | recorded |
| чоловік | L11 S | 1 · чоловік noun:anim:m:v_naz | чоловік 258973 чолові́к | ok чолові́к | 68 / 10,89,161 | чоловік A1#190 | clear | recorded |
| чоловічий | L36 S | 3 · чоловічий adj:m:v_naz, чоловічий adj:m:v_zna:rinanim, чоловічий adj:m:v_kly | чоловічий 258990 чолові́чий | ok чолові́чий | 103 / 67 | чоловічий A1#189 | clear | recorded |
| чоловічого | S | 3 · чоловічий adj:m:v_rod, чоловічий adj:m:v_zna:ranim, чоловічий adj:n:v_rod | чоловічий 258990 чолові́чого | ok чолові́чого | 5,103 / 9,12,14,27 | чоловічий A1#189 | clear | recorded |
| чому | L59 S | 3 · чому adv:pron:int:rel, що noun:inanim:n:v_dav:pron:int:rel, що noun:inanim:n:v_mis:pron:int:rel | чому 259013 чому́ • що 266050 parse_error, 266051 no form, 266052 no form | ok чому́ | 41,112 / 39,112,113,158 | чому A1#187 • що A1#78,A2#79 | clear | recorded |
| чорне | L18 S | 3 · чорний adj:n:v_naz:compb, чорний adj:n:v_zna:compb, чорний adj:n:v_kly:compb | чорний 259074 чо́рне | ok чо́рне | 103 / 154 | чорний A1#186 | clear | recorded |
| чорний | L18 S | 5 · чорний adj:m:v_naz:compb, чорний adj:m:v_zna:rinanim:compb, чорний adj:m:v_kly:compb, чорний noun:anim:m:v_naz, чорний noun:anim:m:v_kly | чорний 259074 чо́рний | ok чо́рний | 68,103 / 10 | чорний A1#186 | clear | recorded |
| чорні | S | 9 · чорний adj:p:v_naz:compb, чорний adj:p:v_zna:rinanim:compb, чорний adj:p:v_kly:compb, чорний noun:anim:p:v_naz, чорний noun:anim:p:v_zna:rare, чорний noun:anim:p:v_kly, чорні noun:inanim:p:v_naz:ns, чорні noun:inanim:p:v_zna:ns, чорні noun:inanim:p:v_kly:ns | чорний 259074 чо́рні • чорні not_found | ok чо́рні | 68,103 / — | чорний A1#186 • чорні — | clear | recorded |
| чотири | L16 | 2 · чотири numr:p:v_naz, чотири numr:p:v_zna | чотири 259449 чоти́ри | ok чоти́ри | 105 / 10,35,66,88 | чотири A1#180 | clear | recorded |
| чотирнадцять | L17 | 2 · чотирнадцять numr:p:v_naz, чотирнадцять numr:p:v_zna | чотирнадцять 259672 чотирна́дцять | ok чотирна́дцять | 4,26,105 / 105 | чотирнадцять A1#175 | clear | recorded |
| чітко | S | 1 · чітко adv:compb | чітко 258755 чі́тко | ok чі́тко | 41 / 40 | чітко — | clear | recorded |
| чіткій | S | 2 · чіткий adj:f:v_dav:compb, чіткий adj:f:v_mis:compb | чіткий 258749 чіткі́й | ok чіткі́й | 103 / — | чіткий — | clear | recorded |
| ш | L05 | 0 · 0 | ш not_found | invalid_input | 45 / 10,14,16,19 | ш — | hit | symbol or fragment |
| шампунь | L50 S | 2 · шампунь noun:inanim:m:v_naz, шампунь noun:inanim:m:v_zna | шампунь 260594 шампу́нь | ok шампу́нь | 26,68 / 58 | шампунь A2#166 | clear | recorded |
| шарф | L43 | 2 · шарф noun:inanim:m:v_naz, шарф noun:inanim:m:v_zna | шарф 260964 шарф | invalid_input | 68 / — | шарф A1#163 | clear | recorded |
| шафа | L19 | 1 · шафа noun:inanim:f:v_naz | шафа 261058 ша́фа | ok ша́фа | 68 / — | шафа A1#162 | clear | recorded |
| шафи | L20 | 4 · шафа noun:inanim:f:v_rod, шафа noun:inanim:p:v_naz, шафа noun:inanim:p:v_zna, шафа noun:inanim:p:v_kly | шафа 261058 ша́фи | ok ша́фи | 68 / — | шафа A1#162 | clear | recorded |
| швидка | L51 S | 4 · швидка noun:inanim:f:v_naz, швидка noun:inanim:f:v_kly, швидкий adj:f:v_naz:compb, швидкий adj:f:v_kly:compb | швидка 261323 швидка́ • швидкий 261324 Швидка́, 261325 швидка́ | ok швидка́ | 68,103 / — | швидка A2#156 • швидкий A1#155 | clear | recorded |
| швидкий | L51 | 3 · швидкий adj:m:v_naz:compb, швидкий adj:m:v_zna:rinanim:compb, швидкий adj:m:v_kly:compb | швидкий 261324 Швидки́й, 261325 швидки́й | ok швидки́й | 103 / 35 | швидкий A1#155 | clear | recorded |
| швидку | L51 S | 2 · швидка noun:inanim:f:v_zna, швидкий adj:f:v_zna:compb | швидка 261323 швидку́ • швидкий 261324 Швидку́, 261325 швидку́ | ok швидку́ | 68,103 / 161 | швидка A2#156 • швидкий A1#155 | clear | recorded |
| шкода | L59 | 4 · шкода noninfl:predic, шкода noun:anim:m:v_naz, шкода noun:anim:f:v_naz, шкода noun:inanim:f:v_naz | шкода 262969 шко́да, 262970 шко́да, 262971 шко́да́, 262972 шкода́ | ambiguous шко́да шко́да́ шкода́ → шкода́ шкода upos=X ambiguous шко́да́/шкода́ · select шкода́ (262972, predicative regret) | 68 / — | шкода B1#122,A2#123 | clear | recorded |
| школа | L05 S | 1 · школа noun:inanim:f:v_naz | школа 262991 шко́ла | ok шко́ла | 68 / 50,54 | школа A1#120 | clear | recorded |
| школи | S | 4 · школа noun:inanim:f:v_rod, школа noun:inanim:p:v_naz, школа noun:inanim:p:v_zna, школа noun:inanim:p:v_kly | школа 262991 шко́ли | ok шко́ли | 68 / 25,160 | школа A1#120 | clear | recorded |
| школі | L54 | 2 · школа noun:inanim:f:v_dav, школа noun:inanim:f:v_mis | школа 262991 шко́лі | ok шко́лі | 68 / — | школа A1#120 | clear | recorded |
| шостий | L26 | 3 · шостий adj:m:v_naz:numr, шостий adj:m:v_zna:rinanim:numr, шостий adj:m:v_kly:numr | шостий 263932 шо́стий | ok шо́стий | 106 / 10,106 | шостий A1#107 | clear | recorded |
| шукати | L45 | 1 · шукати verb:imperf:inf | шукати 265091 шука́ти | ok шука́ти | 118 / — | шукати A1#96 | clear | recorded |
| шукаєте | L45 | 1 · шукати verb:imperf:pres:p:2 | шукати 265091 шука́єте | ok шука́єте | 4,115 / — | шукати A1#96 | clear | recorded |
| шістдесят | L49 | 2 · шістдесят numr:p:v_naz, шістдесят numr:p:v_zna | шістдесят 262677 шістдеся́т | ok шістдеся́т | 4,105 / 105 | шістдесят A1#136 | clear | recorded |
| шістнадцять | L17 | 2 · шістнадцять numr:p:v_naz, шістнадцять numr:p:v_zna | шістнадцять 262712 шістна́дцять | ok шістна́дцять | 4,26,105 / 28,105 | шістнадцять A1#133 | clear | recorded |
| шість | L16 S | 2 · шість numr:p:v_naz, шість numr:p:v_zna | шість 262716 шість | invalid_input | 26,105 / 105,168 | шість A1#131 | clear | recorded |
| щ | L06 | 0 · 0 | щ not_found | invalid_input | 45 / 10,16,17,20 | щ — | hit | symbol or fragment |
| щасти | L61 S | 1 · щастити verb:imperf:impr:s:2 | щастити 265558 no form, 265559 щасти́ | ok щасти́ | 116 / — | щастити B1#89 | clear | recorded |
| щастити | L61 | 1 · щастити verb:imperf:inf | щастити 265558 щасти́ти, 265559 щасти́ти | ok щасти́ти | 118 / — | щастити B1#89 | clear | recorded |
| щастя | L60 S | 7 · щастя noun:inanim:n:v_naz:predic, щастя noun:inanim:n:v_rod, щастя noun:inanim:n:v_zna, щастя noun:inanim:n:v_kly, щастя noun:inanim:p:v_naz, щастя noun:inanim:p:v_zna, щастя noun:inanim:p:v_kly | щастя 265562 Ща́стя, 265563 ща́стя | ok ща́стя | 4,68 / 27,28,41,158 | щастя A1#88 | clear | recorded |
| ще | L09 | 1 · ще adv | ще 265566 ще | invalid_input | 41 / 3,5,9,26 | ще A1#87 | clear | recorded |
| що | L06 S | 3 · що conj:subord, що noun:inanim:n:v_naz:pron:int:rel, що noun:inanim:n:v_zna:pron:int:rel | що 266050 parse_error, 266051 що, 266052 що | invalid_input | 43,112 / 1,2,3,7 | що A1#78,A2#79 | clear | recorded |
| щоденного | S | 3 · щоденний adj:m:v_rod, щоденний adj:m:v_zna:ranim, щоденний adj:n:v_rod | щоденний 266094 щоде́нного | ok щоде́нного | 5,103 / — | щоденний B1#72 | clear | recorded |
| щоденні | S | 4 · щоденний adj:p:v_naz, щоденний adj:p:v_zna:rinanim, щоденний adj:p:v_kly, щодення noun:inanim:n:v_mis | щоденний 266094 щоде́нні • щодення 266099 no form | ok щоде́нні | 68,103 / — | щоденний B1#72 • щодення — | clear | recorded |
| щодо | S | 1 · щодо prep | щодо 266105 що́до | ok що́до | 42 / 47,156,158,160 | щодо B1#69 | clear | recorded |
| щось | L48 S | 3 · щось adv:insert, щось noun:inanim:n:v_naz:pron:ind, щось noun:inanim:n:v_zna:pron:ind | щось 266757 parse_error, 266758 щось | invalid_input | 26,39,41 / 39,41,44,48 | щось A2#54 | clear | recorded |
| ь | L04 | 0 · 0 | ь not_found | invalid_input | 26,45 / 26,27,32,35 | ь — | hit | symbol or fragment |
| ю | L06 | 0 · 0 | ю not_found | invalid_input | 4,45 / 4,7,24,25 | ю — | hit | symbol or fragment |
| я | L03 S | 1 · я noun:anim:s:v_naz:pron:pers:1 | я 247362 я | invalid_input | 4,108 / 4,7,9,11 | я A1#37 | clear | recorded |
| яблука | L47 | 4 · яблуко noun:inanim:n:v_rod, яблуко noun:inanim:p:v_naz, яблуко noun:inanim:p:v_zna, яблуко noun:inanim:p:v_kly | яблуко 267330 я́блука | ok я́блука | 4,68 / 36 | яблуко A1#36 | clear | recorded |
| яблуко | L03 | 3 · яблуко noun:inanim:n:v_naz, яблуко noun:inanim:n:v_zna, яблуко noun:inanim:n:v_kly | яблуко 267330 я́блуко | ok я́блуко | 4,68 / — | яблуко A1#36 | clear | recorded |
| яйце | L48 | 3 · яйце noun:inanim:n:v_naz, яйце noun:inanim:n:v_zna, яйце noun:inanim:n:v_kly | яйце 267618 яйце́ | ok яйце́ | 4,68 / 21 | яйце A1#28 | clear | recorded |
| яйця | L48 S | 4 · яйце noun:inanim:n:v_rod, яйце noun:inanim:p:v_naz, яйце noun:inanim:p:v_zna, яйце noun:inanim:p:v_kly | яйце 267618 я́йця/яйця́ | ambiguous я́йця яйця́ → я́йця яйце Case=Nom,Gender=Neut,Number=Plur,upos=NOUN ok я́йця | 4,68 / — | яйце A1#28 | clear | recorded |
| як | L07 | 4 · як adv:pron:int:rel, як conj:subord, як noun:anim:m:v_naz, як part | як 267645 як, 267646 як, 267647 як, 267648 як | invalid_input | 4,41,43,44,68,112 / 5,7,9,23 | як B1#25,A1#26,A2#27 | clear | recorded |
| яка | L14 S | 3 · як noun:anim:m:v_rod, як noun:anim:m:v_zna, який adj:f:v_naz:pron:int:rel:def | як 267645 я́ка, 267646 no form, 267647 no form, 267648 no form • який 267655 яка́ | ambiguous я́ка яка́ → яка́ який Case=Nom,Gender=Fem,Number=Sing,upos=PRON ok яка́ | 4,68,112 / 44,146,157,158 | як B1#25,A1#26,A2#27 • який A1#23 | clear | recorded |
| яке | L14 S | 2 · який adj:n:v_naz:pron:int:rel:def, який adj:n:v_zna:pron:int:rel:def | який 267655 яке́ | ok яке́ | 4,112 / 10,23,158,161 | який A1#23 | clear | recorded |
| який | L14 S | 2 · який adj:m:v_naz:pron:int:rel:def, який adj:m:v_zna:rinanim:pron:int:rel:def | який 267655 яки́й | ok яки́й | 4,112 / 2,11,29,112 | який A1#23 | clear | recorded |
| якщо | S | 1 · якщо conj:subord | якщо 268316 якщо́ | ok якщо́ | 4,43 / 9,23,24,25 | якщо A1#12 | clear | recorded |
| які | L14 S | 2 · який adj:p:v_naz:pron:int:rel:def, який adj:p:v_zna:rinanim:pron:int:rel:def | який 267655 які́ | ok які́ | 4,112 / 24,25,32,40 | який A1#23 | clear | recorded |
| яєць | L48 | 1 · яйце noun:inanim:p:v_rod | яйце 267618 яє́ць | ok яє́ць | 4,26,68 / 89 | яйце A1#28 | clear | recorded |
| є | L05 S | 6 · бути verb:imperf:pres:s:1, бути verb:imperf:pres:s:2, бути verb:imperf:pres:s:3, бути verb:imperf:pres:p:1, бути verb:imperf:pres:p:2, бути verb:imperf:pres:p:3 | бути 30317 no form, 30318 є | invalid_input | 4,115 / 4,7,10,23 | бути A1#5622 | clear | recorded |
| Європа | L42 S | 1 · Європа noun:inanim:f:v_naz:prop:geo | Європа 155 Євро́па | ok Євро́па | 50,68,152 / 154 | Європа A1#4509 | hit | recorded |
| Європу | L42 S | 1 · Європа noun:inanim:f:v_zna:prop:geo | Європа 155 Євро́пу | ok Євро́пу | 50,68,152 / — | Європа A1#4509 | hit | recorded |
| Європі | L42 S | 2 · Європа noun:inanim:f:v_dav:prop:geo, Європа noun:inanim:f:v_mis:prop:geo | Європа 155 Євро́пі | ok Євро́пі | 50,68,152 / 23,161 | Європа A1#4509 | hit | recorded |
| і | L02 S | 2 · і conj:coord, і part | і 88937 і, 88938 і, 88939 і | invalid_input | 24,43,44 / 2,3,5,6 | і — | clear | recorded |
| Ігор | S | 1 · Ігор noun:anim:m:v_naz:prop:fname | Ігор 867 І́гор, 89069 І́гор | ok І́гор | 5,49,68 / 32,33,67,68 | Ігор — | clear | recorded |
| іде | L38 S | 1 · іти verb:imperf:pres:s:3 | іти 91287 іде́ | ok іде́ | 115 / 24,158,167 | іти — | clear | recorded |
| ідеальних | S | 3 · ідеальний adj:p:v_rod:compb, ідеальний adj:p:v_zna:ranim:compb, ідеальний adj:p:v_mis:compb | ідеальний 89113 ідеа́льних | ok ідеа́льних | 26,103 / — | ідеальний A2#4015 | clear | recorded |
| ідемо | L38 S | 1 · іти verb:imperf:pres:p:1 | іти 91287 ідемо́ | ok ідемо́ | 115 / — | іти — | clear | recorded |
| ідентифікація | S | 1 · ідентифікація noun:inanim:f:v_naz | ідентифікація 89132 ідентифіка́ція | ok ідентифіка́ція | 4,68 / — | ідентифікація — | clear | recorded |
| ідете | L38 S | 1 · іти verb:imperf:pres:p:2 | іти 91287 ідете́ | ok ідете́ | 115 / — | іти — | clear | recorded |
| ідеш | L38 S | 1 · іти verb:imperf:pres:s:2 | іти 91287 іде́ш | ok іде́ш | 115 / — | іти — | clear | recorded |
| іду | L38 S | 1 · іти verb:imperf:pres:s:1 | іти 91287 іду́ | ok іду́ | 115 / — | іти — | clear | recorded |
| ідуть | L38 S | 1 · іти verb:imperf:pres:p:3 | іти 91287 іду́ть | ok іду́ть | 26,115 / 120,158,160,167 | іти — | clear | recorded |
| ідіть | L38 S | 1 · іти verb:imperf:impr:p:2 | іти 91287 іді́ть | ok іді́ть | 26,116 / 116 | іти — | clear | recorded |
| із | L13 S | 1 · із prep | із 89269 із | invalid_input | 25,42 / 1,2,7,9 | із — | clear | recorded |
| ізольовані | S | 6 · ізольований adj:p:v_naz:adjp:pasv:imperf, ізольований adj:p:v_zna:rinanim:adjp:pasv:imperf, ізольований adj:p:v_kly:adjp:pasv:imperf, ізольований adj:p:v_naz:adjp:pasv:perf:compb, ізольований adj:p:v_zna:rinanim:adjp:pasv:perf:compb, ізольований adj:p:v_kly:adjp:pasv:perf:compb | ізольований 89350 ізольо́вані | ok ізольо́вані | 26,103 / — | ізольований — | clear | recorded |
| ій | S | 0 · 0 | ій not_found | invalid_input | 63 / 33,102,142,144 | ій — | hit | symbol or fragment |
| ілюстраціями | S | 1 · ілюстрація noun:inanim:p:v_oru | ілюстрація 89616 ілюстра́ціями | ok ілюстра́ціями | 4,68 / — | ілюстрація — | clear | recorded |
| ім'я | L09 S | 4 · ім'я noun:inanim:n:v_naz, ім'я noun:inanim:n:v_rod, ім'я noun:inanim:n:v_zna, ім'я noun:inanim:n:v_kly | ім'я 89864 ім'я́ | ok ім'я́ | 4,7,68 / 2,23,53,66 | ім'я — | clear | recorded |
| імена | S | 3 · ім'я noun:inanim:p:v_naz, ім'я noun:inanim:p:v_zna, ім'я noun:inanim:p:v_kly | ім'я 89864 імена́ | ok імена́ | 68 / 32,44,49,53 | ім'я — | clear | recorded |
| іменник | S | 2 · іменник noun:inanim:m:v_naz, іменник noun:inanim:m:v_zna | іменник 89657 іме́нник | ok іме́нник | 68 / 6,36,37,40 | іменник A2#3999 | clear | recorded |
| іменниками | S | 1 · іменник noun:inanim:p:v_oru | іменник 89657 іме́нниками | ok іме́нниками | 68 / 44,158,161 | іменник A2#3999 | clear | recorded |
| іменників | S | 1 · іменник noun:inanim:p:v_rod | іменник 89657 іме́нників | ok іме́нників | 68 / 9,10,12,13 | іменник A2#3999 | clear | recorded |
| іменних | S | 3 · іменний adj:p:v_rod, іменний adj:p:v_zna:ranim, іменний adj:p:v_mis | іменний 89656 іменни́х | ok іменни́х | 103 / — | іменний — | clear | recorded |
| індекс | L35 | 2 · індекс noun:inanim:m:v_naz, індекс noun:inanim:m:v_zna | індекс 90003 і́ндекс | ok і́ндекс | 68 / — | індекс A2#3992 | clear | recorded |
| інженер | L15 | 1 · інженер noun:anim:m:v_naz | інженер 90170 інжене́р | ok інжене́р | 68 / 9,67,161,163 | інженер A1#3987 | clear | recorded |
| інженерка | L15 | 1 · інженерка noun:anim:f:v_naz | інженерка 90175 інжене́рка | ok інжене́рка | 68 / — | інженерка A2#3986 | clear | recorded |
| інколи | L29 | 1 · інколи adv:pron:ind | інколи 90258 і́нколи | ok і́нколи | 39,41 / 115 | інколи A2#3983 | clear | recorded |
| іноземець | L14 | 1 · іноземець noun:anim:m:v_naz | іноземець 90324 інозе́мець | ok інозе́мець | 26,68 / — | іноземець A1#3981 | clear | recorded |
| іноземна | S | 2 · іноземний adj:f:v_naz, іноземний adj:f:v_kly | іноземний 90326 інозе́мна | ok інозе́мна | 103 / — | іноземний A1#3979 | clear | recorded |
| іноземне | S | 3 · іноземний adj:n:v_naz, іноземний adj:n:v_zna, іноземний adj:n:v_kly | іноземний 90326 інозе́мне | ok інозе́мне | 103 / — | іноземний A1#3979 | clear | recorded |
| іноземний | L22 S | 3 · іноземний adj:m:v_naz, іноземний adj:m:v_zna:rinanim, іноземний adj:m:v_kly | іноземний 90326 інозе́мний | ok інозе́мний | 103 / — | іноземний A1#3979 | clear | recorded |
| іноземні | L22 S | 3 · іноземний adj:p:v_naz, іноземний adj:p:v_zna:rinanim, іноземний adj:p:v_kly | іноземний 90326 інозе́мні | ok інозе́мні | 103 / — | іноземний A1#3979 | clear | recorded |
| інститут | L20 S | 2 · інститут noun:inanim:m:v_naz, інститут noun:inanim:m:v_zna | інститут 90411 інститу́т | ok інститу́т | 68 / 61,62,84,129 | інститут A1#3977 | clear | recorded |
| інститути | L20 S | 3 · інститут noun:inanim:p:v_naz, інститут noun:inanim:p:v_zna, інститут noun:inanim:p:v_kly | інститут 90411 інститу́ти | ok інститу́ти | 68 / 54 | інститут A1#3977 | clear | recorded |
| інструкція | L34 | 1 · інструкція noun:inanim:f:v_naz | інструкція 90440 інстру́кція | ok інстру́кція | 4,68 / 129 | інструкція B1#3976 | clear | recorded |
| інструкції | S | 6 · інструкція noun:inanim:f:v_rod, інструкція noun:inanim:f:v_dav, інструкція noun:inanim:f:v_mis, інструкція noun:inanim:p:v_naz, інструкція noun:inanim:p:v_zna, інструкція noun:inanim:p:v_kly | інструкція 90440 інстру́кції | ok інстру́кції | 3,68 / — | інструкція B1#3976 | clear | recorded |
| інтер'єру | S | 5 · інтер'єр noun:inanim:m:v_dav:xp1, інтер'єр noun:inanim:m:v_mis:xp1, інтер'єр noun:inanim:m:v_rod:xp2, інтер'єр noun:inanim:m:v_dav:xp2, інтер'єр noun:inanim:m:v_mis:xp2 | інтер'єр 90571 інтер'є́ру, 90572 інтер'є́ру | ok інтер'є́ру | 4,7,68 / — | інтер'єр — | clear | recorded |
| інтернаціональні | S | 3 · інтернаціональний adj:p:v_naz:compb, інтернаціональний adj:p:v_zna:rinanim:compb, інтернаціональний adj:p:v_kly:compb | інтернаціональний 90615 інтернаціона́льні | ok інтернаціона́льні | 26,103 / — | інтернаціональний C1#3968 | clear | recorded |
| інтонаційно | S | 1 · інтонаційно adv | інтонаційно 90703 інтонаці́йно | ok інтонаці́йно | 41 / 157,158,161 | інтонаційно — | clear | recorded |
| інтонація | S | 1 · інтонація noun:inanim:f:v_naz | інтонація 90706 інтона́ція | ok інтона́ція | 4,68 / 156,165 | інтонація B2#3964 | clear | recorded |
| інформаційні | S | 3 · інформаційний adj:p:v_naz:compb, інформаційний adj:p:v_zna:rinanim:compb, інформаційний adj:p:v_kly:compb | інформаційний 90835 інформаці́йні | ok інформаці́йні | 103 / — | інформаційний — | clear | recorded |
| інформацію | S | 1 · інформація noun:inanim:f:v_zna | інформація 90841 інформа́цію | ok інформа́цію | 4,68 / — | інформація A1#3958 | clear | recorded |
| інформація | S | 1 · інформація noun:inanim:f:v_naz | інформація 90841 інформа́ція | ok інформа́ція | 4,68 / — | інформація A1#3958 | clear | recorded |
| інших | S | 6 · інший adj:p:v_rod:pron:def, інший adj:p:v_zna:ranim:pron:def, інший adj:p:v_mis:pron:def, інші noun:anim:p:v_rod:ns:pron:def, інші noun:anim:p:v_zna:ns:pron:def, інші noun:anim:p:v_mis:ns:pron:def | інший 90872 і́нших • інші not_found | ok і́нших | 39 / 2,27,32,33 | інший A2#3955 • інші — | clear | recorded |
| Ірина | S | 3 · Ірин adj:f:v_naz, Ірин adj:f:v_kly, Ірина noun:anim:f:v_naz:prop:fname | Ірин 1318 not_found • Ірина 1319 Іри́на | ok Іри́на | 49,68,103 / — | Ірин — • Ірина — | clear | recorded |
| Іспанію | L42 S | 1 · Іспанія noun:inanim:f:v_zna:prop:geo | Іспанія 1432 Іспа́нію | ok Іспа́нію | 4,50,68,152 / — | Іспанія — | clear | recorded |
| Іспанія | L42 S | 1 · Іспанія noun:inanim:f:v_naz:prop:geo | Іспанія 1432 Іспа́нія | ok Іспа́нія | 4,50,68,152 / — | Іспанія — | clear | recorded |
| Іспанії | L42 S | 3 · Іспанія noun:inanim:f:v_rod:prop:geo, Іспанія noun:inanim:f:v_dav:prop:geo, Іспанія noun:inanim:f:v_mis:prop:geo | Іспанія 1432 Іспа́нії | ok Іспа́нії | 3,50,68,152 / — | Іспанія — | hit | recorded |
| історія | L33 | 1 · історія noun:inanim:f:v_naz | історія 91248 істо́рія | ok істо́рія | 4,68 / 55 | історія A1#3946 | clear | recorded |
| італієць | S | 1 · італієць noun:anim:m:v_naz | італієць 91268 італі́єць | ok італі́єць | 4,26,68 / 32 | італієць — | clear | recorded |
| іти | L38 S | 1 · іти verb:imperf:inf | іти 91287 іти́ | ok іти́ | 118 / 2 | іти — | clear | recorded |
| ї | L05 S | 0 · 0 | ї not_found | invalid_input | 3,45 / 3,7,9,24 | ї — | hit | symbol or fragment |
| їдальня | L23 S | 1 · їдальня noun:inanim:f:v_naz | їдальня 91358 їда́льня | ok їда́льня | 3,4,26,68 / 26 | їдальня A1#4016 | clear | recorded |
| їде | L39 S | 1 · їхати verb:imperf:pres:s:3 | їхати 91421 ї́де | ok ї́де | 3,115 / — | їхати A1#3942 | clear | recorded |
| їдемо | L39 S | 1 · їхати verb:imperf:pres:p:1 | їхати 91421 ї́демо | ok ї́демо | 3,115 / — | їхати A1#3942 | clear | recorded |
| їдете | L39 S | 1 · їхати verb:imperf:pres:p:2 | їхати 91421 ї́дете | ok ї́дете | 3,115 / — | їхати A1#3942 | clear | recorded |
| їдеш | L39 S | 1 · їхати verb:imperf:pres:s:2 | їхати 91421 ї́деш | ok ї́деш | 3,115 / — | їхати A1#3942 | clear | recorded |
| їду | L39 S | 2 · їда noun:inanim:f:v_zna, їхати verb:imperf:pres:s:1 | їда 91356 їду́ • їхати 91421 ї́ду | ambiguous їду́ ї́ду → ї́ду їхати Aspect=Imp,Number=Sing,Person=1,Tense=Pres,VerbForm=Fin,upos=VERB ok ї́ду | 3,68,115 / 167 | їда — • їхати A1#3942 | clear | recorded |
| їдуть | L39 S | 1 · їхати verb:imperf:pres:p:3 | їхати 91421 ї́дуть | ok ї́дуть | 3,26,115 / — | їхати A1#3942 | clear | recorded |
| їжа | L05 | 1 · їжа noun:inanim:f:v_naz | їжа 91380 ї́жа | ok ї́жа | 3,68 / 3,35,67 | їжа A1#4011 | clear | recorded |
| їжу | S | 1 · їжа noun:inanim:f:v_zna | їжа 91380 ї́жу | ok ї́жу | 3,68 / — | їжа A1#4011 | clear | recorded |
| їсти | L05 S | 1 · їсти verb:imperf:inf | їсти 91412 ї́сти | ok ї́сти | 3,118 / 3,44,115,116 | їсти A1#3950 | clear | recorded |
| їх | S | 2 · вони noun:unanim:p:v_rod:pron:pers:3, вони noun:unanim:p:v_zna:pron:pers:3 | вони 46529 parse_error • §108 | invalid_input | 3,108 / 1,2,3,25 | вони A1#5138 | clear | recorded |
| їхати | L39 S | 1 · їхати verb:imperf:inf | їхати 91421 ї́хати | ok ї́хати | 3,118 / 3 | їхати A1#3942 | clear | recorded |
| їхня | L12 S | 1 · їхній adj:f:v_naz:pron:pos | їхній 91424 ї́хня | ok ї́хня | 3,4,110 / 30 | їхній A1#3941 | clear | recorded |
| їхнє | L12 S | 2 · їхній adj:n:v_naz:pron:pos, їхній adj:n:v_zna:pron:pos | їхній 91424 ї́хнє | ok ї́хнє | 3,4,110 / 133,155 | їхній A1#3941 | clear | recorded |
| їхні | L12 S | 2 · їхній adj:p:v_naz:pron:pos, їхній adj:p:v_zna:rinanim:pron:pos | їхній 91424 ї́хні | ok ї́хні | 3,110 / 11,50,68,82 | їхній A1#3941 | clear | recorded |
| їхній | L12 S | 4 · їхній adj:m:v_naz:pron:pos, їхній adj:m:v_zna:rinanim:pron:pos, їхній adj:f:v_dav:pron:pos, їхній adj:f:v_mis:pron:pos | їхній 91424 ї́хній | ok ї́хній | 3,110 / 110,158,164 | їхній A1#3941 | clear | recorded |
| її | L11 S | 28 · вона noun:unanim:f:v_rod:pron:pers:3, вона noun:unanim:f:v_zna:pron:pers:3, її adj:m:v_naz:nv:pron:pos, її adj:m:v_rod:nv:pron:pos, її adj:m:v_dav:nv:pron:pos, її adj:m:v_zna:ranim:nv:pron:pos, її adj:m:v_zna:rinanim:nv:pron:pos, її adj:m:v_oru:nv:pron:pos, її adj:m:v_mis:nv:pron:pos, її adj:f:v_naz:nv:pron:pos, її adj:f:v_rod:nv:pron:pos, її adj:f:v_dav:nv:pron:pos, її adj:f:v_zna:nv:pron:pos, її adj:f:v_oru:nv:pron:pos, її adj:f:v_mis:nv:pron:pos, її adj:n:v_naz:nv:pron:pos, її adj:n:v_rod:nv:pron:pos, її adj:n:v_dav:nv:pron:pos, її adj:n:v_zna:nv:pron:pos, її adj:n:v_oru:nv:pron:pos, її adj:n:v_mis:nv:pron:pos, її adj:p:v_naz:nv:pron:pos, її adj:p:v_rod:nv:pron:pos, її adj:p:v_dav:nv:pron:pos, її adj:p:v_zna:ranim:nv:pron:pos, її adj:p:v_zna:rinanim:nv:pron:pos, її adj:p:v_oru:nv:pron:pos, її adj:p:v_mis:nv:pron:pos | вона 46527 parse_error • її not_found • §108 | ok її́ | 3,108,110 / 23,25,44,47 | вона A1#5139 • її A1#4008 | clear | recorded |
| ґ | L06 | 0 · 0 | ґ not_found | invalid_input | 6,45 / 6,9,13,35 | ґ — | hit | symbol or fragment |
| ґудзик | L06 | 2 · ґудзик noun:inanim:m:v_naz, ґудзик noun:inanim:m:v_zna | ґудзик 56948 ґу́дзик | ok ґу́дзик | 6,68 / 6,63 | ґудзик B1#4873 | clear | recorded |
| адаптований | key | 6 · адаптований adj:m:v_naz:adjp:pasv:imperf, адаптований adj:m:v_zna:rinanim:adjp:pasv:imperf, адаптований adj:m:v_kly:adjp:pasv:imperf, адаптований adj:m:v_naz:adjp:pasv:perf:compb, адаптований adj:m:v_zna:rinanim:adjp:pasv:perf:compb, адаптований adj:m:v_kly:adjp:pasv:perf:compb | адаптований 15107 адапто́ваний | ok адапто́ваний | 103 / — | адаптований — | clear | recorded |
| адрес | key | 3 · адрес noun:inanim:m:v_naz:arch, адрес noun:inanim:m:v_zna:arch, адреса noun:inanim:p:v_rod | адрес 15280 а́дрес • адреса 15281 адре́с | ambiguous а́дрес адре́с | 68 / — | адрес — • адреса A1#5904 | clear | choice <!-- VERIFY --> |
| активний | key | 3 · активний adj:m:v_naz:compb, активний adj:m:v_zna:rinanim:compb, активний adj:m:v_kly:compb | активний 15982 акти́вний | ok акти́вний | 103 / 40 | активний A1#5892 | clear | recorded |
| Алжир | key | 4 · Алжир noun:inanim:m:v_naz:prop:geo:xp1, Алжир noun:inanim:m:v_zna:prop:geo:xp1, Алжир noun:inanim:m:v_naz:prop:geo:xp2, Алжир noun:inanim:m:v_zna:prop:geo:xp2 | Алжир 2266 Алжи́р, 16300 Алжи́р | ok Алжи́р | 50,68,152 / 129 | Алжир — | hit | recorded |
| англійська | key | 4 · англійська noun:inanim:f:v_naz, англійська noun:inanim:f:v_kly, англійський adj:f:v_naz, англійський adj:f:v_kly | англійська not_found • англійський 17331 англі́йська | ok англі́йська | 5,26,68,103 / 134 | англійська — • англійський — | clear | recorded |
| базовий | key | 3 · базовий adj:m:v_naz:compb, базовий adj:m:v_zna:rinanim:compb, базовий adj:m:v_kly:compb | базовий 21216 ба́зовий | ok ба́зовий | 103 / — | базовий — | clear | recorded |
| базуватися | key | 1 · базуватися verb:rev:imperf:inf | базуватися 21223 базува́тися | ok базува́тися | 4,118 / — | базуватися — | clear | recorded |
| береза | key | 1 · береза noun:inanim:f:v_naz | береза 4889 Бере́за, 24860 Бере́за, 24861 Бере́за, 24862 бере́за, 24863 бере́за | ok бере́за | 68 / — | береза — | clear | recorded |
| близький | key | 3 · близький adj:m:v_naz:compb, близький adj:m:v_zna:rinanim:compb, близький adj:m:v_kly:compb | близький 26832 близьки́й | ok близьки́й | 26,103 / 26 | близький A2#5698 | clear | recorded |
| близькі | key | 6 · близький adj:p:v_naz:compb, близький adj:p:v_zna:rinanim:compb, близький adj:p:v_kly:compb, близькі noun:anim:p:v_naz:ns, близькі noun:anim:p:v_zna:ns:rare, близькі noun:anim:p:v_kly:ns | близький 26832 близькі́ • близькі not_found | ok близькі́ | 26,68,103 / 122,158 | близький A2#5698 • близькі — | clear | recorded |
| бувати | key | 1 · бувати verb:imperf:inf | бувати 29339 бува́ти | ok бува́ти | 118 / — | бувати A2#5645 | clear | recorded |
| буда | key | 1 · буда noun:inanim:f:v_naz | буда 6547 Бу́да, 29384 бу́да, 29385 бу́да | ok бу́да | 68 / — | буда — | clear | recorded |
| булий | key | 3 · булий adj:m:v_naz:arch, булий adj:m:v_zna:rinanim:arch, булий adj:m:v_kly:arch | булий 29761 бу́лий | ok бу́лий | 103 / — | булий — | clear | recorded |
| вага | key | 1 · вага noun:inanim:f:v_naz | вага 30633 Ва́га, 30634 Вага́, 30635 вага́ | ok вага́ | 5,68 / 66 | вага A2#5616 | clear | recorded |
| важливий | key | 3 · важливий adj:m:v_naz:compb, важливий adj:m:v_zna:rinanim:compb, важливий adj:m:v_kly:compb | важливий 30829 важли́вий | ok важли́вий | 103 / — | важливий A1#5610 | clear | recorded |
| ванний | key | 3 · ванний adj:m:v_naz, ванний adj:m:v_zna:rinanim, ванний adj:m:v_kly | ванний 31254 ва́нний | ok ва́нний | 103 / — | ванний A1#5594 | clear | recorded |
| варіант | key | 2 · варіант noun:inanim:m:v_naz, варіант noun:inanim:m:v_zna | варіант 31409 варіа́нт | ok варіа́нт | 68 / 23,25,95,111 | варіант A1#5588 | clear | recorded |
| Василів | key | 15 · Василів adj:m:v_naz, Василів adj:m:v_zna:rinanim, Василів adj:m:v_kly, Василів noun:anim:m:v_naz:prop:lname, Василів noun:anim:f:v_naz:nv:prop:lname, Василів noun:anim:f:v_rod:nv:prop:lname, Василів noun:anim:f:v_dav:nv:prop:lname, Василів noun:anim:f:v_zna:nv:prop:lname, Василів noun:anim:f:v_oru:nv:prop:lname, Василів noun:anim:f:v_mis:nv:prop:lname, Василів noun:anim:f:v_kly:nv:prop:lname, Василів noun:inanim:m:v_naz:prop:geo, Василів noun:inanim:m:v_zna:prop:geo, Василь noun:anim:p:v_rod:prop:fname, Василь noun:anim:p:v_zna:prop:fname | Василів 8084 Васи́лів, 31523 Васи́лів, 31524 Васи́лів • Василь 8056 Василі́в | ambiguous Василі́в Васи́лів | 49,50,68,103,152 / 9,33 | Василів — • Василь — | clear | choice <!-- VERIFY --> |
| вдячність | key | 2 · вдячність noun:inanim:f:v_naz, вдячність noun:inanim:f:v_zna | вдячність 32466 вдя́чність | ok вдя́чність | 4,26,68 / — | вдячність — | clear | recorded |
| вжиток | key | 2 · вжиток noun:inanim:m:v_naz, вжиток noun:inanim:m:v_zna | вжиток 33794 вжи́ток | ok вжи́ток | 68 / — | вжиток — | clear | recorded |
| вибір | key | 2 · вибір noun:inanim:m:v_naz, вибір noun:inanim:m:v_zna | вибір 34127 ви́бір | ok ви́бір | 68 / 41 | вибір B1#5478 | clear | recorded |
| вивчати | key | 1 · вивчати verb:imperf:inf | вивчати 34567 вивча́ти | ok вивча́ти | 118 / — | вивчати A2#5474 | clear | recorded |
| вид | key | 2 · вид noun:inanim:m:v_naz, вид noun:inanim:m:v_zna | вид 34938 вид, 34939 вид | invalid_input | 68 / 62,82 | вид A2#5463 | clear | recorded |
| виділяти | key | 1 · виділяти verb:imperf:inf | виділяти 35067 виділя́ти | ok виділя́ти | 4,118 / — | виділяти B2#5452 | clear | recorded |
| визначений | key | 3 · визначений adj:m:v_naz:adjp:pasv:perf:compb, визначений adj:m:v_zna:rinanim:adjp:pasv:perf:compb, визначений adj:m:v_kly:adjp:pasv:perf:compb | визначений 35417 ви́значений | ok ви́значений | 103 / — | визначений — | clear | recorded |
| виражений | key | 3 · виражений adj:m:v_naz:adjp:pasv:perf:compb, виражений adj:m:v_zna:rinanim:adjp:pasv:perf:compb, виражений adj:m:v_kly:adjp:pasv:perf:compb | виражений 37244 ви́ражений | ok ви́ражений | 103 / 161 | виражений — | clear | recorded |
| вислів | key | 2 · вислів noun:inanim:m:v_naz, вислів noun:inanim:m:v_zna | вислів 37761 ви́слів | ok ви́слів | 68 / 158 | вислів A2#5366 | clear | recorded |
| вказівка | key | 1 · вказівка noun:inanim:f:v_naz | вказівка 44547 вказі́вка | ok вказі́вка | 68 / — | вказівка B2#5191 | clear | recorded |
| вказівний | key | 3 · вказівний adj:m:v_naz, вказівний adj:m:v_zna:rinanim, вказівний adj:m:v_kly | вказівний 44548 вказівни́й | ok вказівни́й | 103 / 43 | вказівний B1#5190 | clear | recorded |
| власний | key | 3 · власний adj:m:v_naz, власний adj:m:v_zna:rinanim, власний adj:m:v_kly | власний 44932 вла́сний | ok вла́сний | 103 / 23 | власний A2#5183 | clear | recorded |
| вміти | key | 1 · вміти verb:imperf:inf | вміти 45177 вмі́ти | ok вмі́ти | 118 / — | вміти — | clear | recorded |
| водити | key | 1 · водити verb:imperf:inf | водити 45666 води́ти | ok води́ти | 118 / 115 | водити A2#5157 | clear | recorded |
| воно | key | 1 · воно noun:unanim:n:v_naz:pron:pers:3 | воно 46532 parse_error • §108 | ok воно́ | 108 / 41,108,149,158 | воно A1#5137 | clear | recorded |
| вчитель | key | 1 · вчитель noun:anim:m:v_naz | вчитель 48945 вчи́тель | ok вчи́тель | 26,68 / — | вчитель — | clear | recorded |
| вчителів | key | 5 · вчителів adj:m:v_naz, вчителів adj:m:v_zna:rinanim, вчителів adj:m:v_kly, вчитель noun:anim:p:v_rod, вчитель noun:anim:p:v_zna | вчителів 48944 вчи́телів • вчитель 48945 вчителі́в | ambiguous вчи́телів вчителі́в | 68,103 / 91 | вчителів — • вчитель — | clear | choice <!-- VERIFY --> |
| відмінковий | key | 3 · відмінковий adj:m:v_naz, відмінковий adj:m:v_zna:rinanim, відмінковий adj:m:v_kly | відмінковий 41242 відмінко́вий | ok відмінко́вий | 103 / — | відмінковий B1#5289 | clear | recorded |
| відом | key | 3 · відом noun:inanim:m:v_naz:rare, відом noun:inanim:m:v_zna:rare, відом noun:inanim:m:v_kly:rare | відом 41490 ві́дом | ok ві́дом | 68 / — | відом — | clear | recorded |
| відомий | key | 3 · відомий adj:m:v_naz:compb, відомий adj:m:v_zna:rinanim:compb, відомий adj:m:v_kly:compb | відомий 41492 відо́мий | ok відо́мий | 103 / 158 | відомий A1#5278 | clear | recorded |
| відтворення | key | 7 · відтворення noun:inanim:n:v_naz, відтворення noun:inanim:n:v_rod, відтворення noun:inanim:n:v_zna, відтворення noun:inanim:n:v_kly, відтворення noun:inanim:p:v_naz, відтворення noun:inanim:p:v_zna, відтворення noun:inanim:p:v_kly | відтворення 42503 відтво́рення | ok відтво́рення | 4,68 / — | відтворення C1#5244 | clear | recorded |
| відчинити | key | 1 · відчинити verb:perf:inf | відчинити 42927 відчини́ти | ok відчини́ти | 118 / — | відчинити A2#5239 | clear | recorded |
| візуальний | key | 3 · візуальний adj:m:v_naz:compb, візуальний adj:m:v_zna:rinanim:compb, візуальний adj:m:v_kly:compb | візуальний 43277 візуа́льний | ok візуа́льний | 26,103 / — | візуальний — | clear | recorded |
| віко | key | 3 · віко noun:inanim:n:v_naz, віко noun:inanim:n:v_zna, віко noun:inanim:n:v_kly | віко 43407 ві́ко | ok ві́ко | 68 / — | віко — | clear | recorded |
| Вікторов | key | 1 · Вікторов noun:anim:m:v_naz:prop:lname | Вікторов 9807 Ві́кторов | ok Ві́кторов | 49,68 / — | Вікторов — | clear | recorded |
| Вікторів | key | 7 · Віктор noun:anim:p:v_rod:prop:fname, Віктор noun:anim:p:v_zna:prop:fname, Вікторів adj:m:v_naz, Вікторів adj:m:v_zna:rinanim, Вікторів adj:m:v_kly, Вікторів noun:inanim:m:v_naz:prop:geo, Вікторів noun:inanim:m:v_zna:prop:geo | Віктор 9801 Ві́кторів • Вікторів 9813 Ві́кторів | ok Ві́кторів | 49,50,68,103,152 / — | Віктор — • Вікторів — | clear | recorded |
| Гала | key | 2 · Гала noun:anim:f:v_naz:prop:fname, Гала noun:inanim:f:v_naz:prop:geo | Гала 10466 Га́ла, 49730 га́ла, 49731 га́ла, 49732 га́ла, 49733 гала́ | ambiguous Гала́ Га́ла → гала upos=INTJ ok Гала́ | 49,50,68,152 / — | Гала — | clear | choice <!-- VERIFY --> |
| Галь | key | 4 · Галь noun:anim:m:v_naz:prop:lname, Галя noun:anim:f:v_kly:prop:fname:short, Галя noun:anim:p:v_rod:prop:fname, Галя noun:anim:p:v_zna:prop:fname | Галь 10562 Галь • Галя 10582 галь | invalid_input | 26,49,68 / — | Галь — • Галя — | clear | recorded |
| глухий | key | 5 · глухий adj:m:v_naz:compb, глухий adj:m:v_zna:rinanim:compb, глухий adj:m:v_kly:compb, глухий noun:anim:m:v_naz, глухий noun:anim:m:v_kly | глухий 11572 глухи́й | ok глухи́й | 5,68,103 / 101 | глухий B1#4984 | clear | recorded |
| голосний | key | 6 · голосний adj:m:v_naz:compb, голосний adj:m:v_zna:rinanim:compb, голосний adj:m:v_kly:compb, голосний noun:inanim:m:v_naz, голосний noun:inanim:m:v_zna, голосний noun:inanim:m:v_kly | голосний 53841 голосни́й | ok голосни́й | 5,68,103 / 3,8,23,24 | голосний A2#4960,A2#4961,B1#4962 | clear | recorded |
| горіти | key | 1 · горіти verb:imperf:inf | горіти 54360 горі́ти | ok горі́ти | 5,118 / 32 | горіти — | clear | recorded |
| готовий | key | 3 · готовий adj:m:v_naz, готовий adj:m:v_zna:rinanim, готовий adj:m:v_kly | готовий 54852 гото́вий | ok гото́вий | 5,103 / — | готовий A1#4914 | clear | recorded |
| граматик | key | 2 · граматик noun:anim:m:v_naz, граматика noun:inanim:p:v_rod | граматик 55078 грама́тик • граматика 55079 no form, 55080 грама́тик | ok грама́тик | 5,68 / — | граматик — • граматика A1#4904 | clear | recorded |
| граматика | key | 3 · граматик noun:anim:m:v_rod, граматик noun:anim:m:v_zna, граматика noun:inanim:f:v_naz | граматик 55078 грама́тика • граматика 55079 грама́тика, 55080 грама́тика | ok грама́тика | 5,68 / — | граматик — • граматика A1#4904 | clear | recorded |
| граматичний | key | 3 · граматичний adj:m:v_naz, граматичний adj:m:v_zna:rinanim, граматичний adj:m:v_kly | граматичний 55084 грамати́чний | ok грамати́чний | 5,103 / — | граматичний B1#4903 | clear | recorded |
| графік | key | 4 · графік noun:anim:m:v_naz, графік noun:inanim:m:v_naz, графік noun:inanim:m:v_zna, графіка noun:inanim:p:v_rod | графік 55240 гра́фік, 55241 гра́фік • графіка 55242 no form | ok гра́фік | 5,68 / 122,129 | графік — • графіка — | clear | recorded |
| гривна | key | 1 · гривна noun:inanim:f:v_naz | гривна 55475 гри́вна | ok гри́вна | 5,68 / — | гривна — | clear | recorded |
| грудний | key | 3 · грудний adj:m:v_naz, грудний adj:m:v_zna:rinanim, грудний adj:m:v_kly | грудний 55922 грудни́й | ok грудни́й | 5,103 / — | грудний — | clear | recorded |
| гріш | key | 2 · гріш noun:inanim:m:v_naz, гріш noun:inanim:m:v_zna | гріш 55674 гріш, 55675 гріш | invalid_input | 5,68 / 41 | гріш — | clear | recorded |
| даль | key | 2 · даль noun:inanim:f:v_naz, даль noun:inanim:f:v_zna | даль 57220 Даль, 57221 даль | invalid_input | 26,68 / — | даль C1#4845 | clear | recorded |
| даний | key | 3 · даний adj:m:v_naz:adjp:pasv:perf, даний adj:m:v_zna:rinanim:adjp:pasv:perf, даний adj:m:v_kly:adjp:pasv:perf | даний 57277 да́ний | ok да́ний | 103 / — | даний — | clear | recorded |
| дані | key | 6 · даний adj:p:v_naz:adjp:pasv:perf, даний adj:p:v_zna:rinanim:adjp:pasv:perf, даний adj:p:v_kly:adjp:pasv:perf, дані noun:inanim:p:v_naz:ns, дані noun:inanim:p:v_zna:ns, дані noun:inanim:p:v_kly:ns | даний 57277 да́ні • дані 57309 да́ні | ok да́ні | 68,103 / — | даний — • дані — | clear | recorded |
| десятка | key | 2 · десятка noun:inanim:f:v_naz, десяток noun:inanim:m:v_rod | десятка 59804 деся́тка • десяток 59809 деся́тка | ok деся́тка | 4,68 / 82 | десятка — • десяток — | clear | recorded |
| деталь | key | 2 · деталь noun:inanim:f:v_naz, деталь noun:inanim:f:v_zna | деталь 59823 дета́ль | ok дета́ль | 26,68 / 82 | деталь B1#4781 | clear | recorded |
| детальний | key | 3 · детальний adj:m:v_naz:compb, детальний adj:m:v_zna:rinanim:compb, детальний adj:m:v_kly:compb | детальний 59824 дета́льний | ok дета́льний | 26,103 / — | детальний B1#4780 | clear | recorded |
| деякий | key | 2 · деякий adj:m:v_naz:pron:ind, деякий adj:m:v_zna:rinanim:pron:ind | деякий 60023 де́який | ok де́який | 4,39 / 114 | деякий B1#4773 | clear | recorded |
| джинса | key | 1 · джинса noun:inanim:f:v_naz:slang | джинса not_found | pending | 68 / — | джинса — | clear | U, accent <!-- VERIFY --> |
| дзвінка | key | 4 · дзвінка noun:inanim:f:v_naz, дзвінкий adj:f:v_naz:compb, дзвінкий adj:f:v_kly:compb, дзвінок noun:inanim:m:v_rod | дзвінка 60329 дзві́нка • дзвінкий 60331 дзвінка́ • дзвінок 60340 дзвінка́ | ambiguous дзві́нка дзвінка́ → дзвінка Gender=Fem,Number=Sing,upos=NOUN ok дзві́нка | 68,103 / 9 | дзвінка — • дзвінкий B1#4765 • дзвінок B1#4764 | clear | choice <!-- VERIFY --> |
| дзвінкий | key | 3 · дзвінкий adj:m:v_naz:compb, дзвінкий adj:m:v_zna:rinanim:compb, дзвінкий adj:m:v_kly:compb | дзвінкий 60331 дзвінки́й | ok дзвінки́й | 103 / 31 | дзвінкий B1#4765 | clear | recorded |
| диво | key | 3 · диво noun:inanim:n:v_naz, диво noun:inanim:n:v_zna, диво noun:inanim:n:v_kly | диво 60597 ди́во | ok ди́во | 68 / 41 | диво B1#4753 | clear | recorded |
| дно | key | 3 · дно noun:inanim:n:v_naz, дно noun:inanim:n:v_zna, дно noun:inanim:n:v_kly | дно 62034 Дно, 62035 дно, 62036 дно, 62037 дно | invalid_input | 68 / 88,89 | дно B1#4694 | clear | recorded |
| добрити | key | 2 · добрити verb:imperf:inf, добрити verb:perf:inf | добрити 62171 добри́ти, 62172 добри́ти | ok добри́ти | 118 / — | добрити — | clear | recorded |
| доконаний | key | 3 · доконаний adj:m:v_naz:adjp:pasv:perf, доконаний adj:m:v_zna:rinanim:adjp:pasv:perf, доконаний adj:m:v_kly:adjp:pasv:perf | доконаний 63251 доко́наний | ok доко́наний | 103 / — | доконаний B1#4646 | clear | recorded |
| дон | key | 1 · дон noun:anim:m:v_naz | дон 63865 Дон, 63866 дон | invalid_input | 68 / 146 | дон — | clear | recorded |
| допомагати | key | 1 · допомагати verb:imperf:inf | допомагати 64212 допомага́ти | ok допомага́ти | 5,118 / 11 | допомагати A1#4626 | clear | recorded |
| друкований | key | 3 · друкований adj:m:v_naz:adjp:pasv:imperf, друкований adj:m:v_zna:rinanim:adjp:pasv:imperf, друкований adj:m:v_kly:adjp:pasv:imperf | друкований 65889 друко́ваний | ok друко́ваний | 103 / 34 | друкований B2#4578 | clear | recorded |
| дужий | key | 3 · дужий adj:m:v_naz:compb, дужий adj:m:v_zna:rinanim:compb, дужий adj:m:v_kly:compb | дужий 66222 ду́жий | ok ду́жий | 103 / 20,157 | дужий B2#4575 | clear | recorded |
| думка | key | 1 · думка noun:inanim:f:v_naz | думка 66291 Ду́мка, 66292 ду́мка | ok ду́мка | 68 / 158 | думка A2#4572 | clear | recorded |
| діалогічний | key | 3 · діалогічний adj:m:v_naz, діалогічний adj:m:v_zna:rinanim, діалогічний adj:m:v_kly | діалогічний 61442 діалогі́чний | ok діалогі́чний | 5,103 / — | діалогічний — | clear | recorded |
| діяти | key | 1 · діяти verb:imperf:inf | діяти 61915 ді́яти | ok ді́яти | 4,118 / 158 | діяти B2#4697 | clear | recorded |
| дієслово | key | 3 · дієслово noun:inanim:n:v_naz, дієслово noun:inanim:n:v_zna, дієслово noun:inanim:n:v_kly | дієслово 61693 дієсло́во | ok дієсло́во | 4,68 / 115 | дієслово A2#4710 | clear | recorded |
| етикет | key | 2 · етикет noun:inanim:m:v_naz, етикет noun:inanim:m:v_zna | етикет 69280 етике́т | ok етике́т | 68 / — | етикет B1#4516 | clear | recorded |
| живий | key | 3 · живий adj:m:v_naz:compb, живий adj:m:v_zna:rinanim:compb, живий adj:m:v_kly:compb | живий 70593 живи́й | ok живи́й | 103 / 44,45,156,158 | живий A2#4489 | clear | recorded |
| жилий | key | 3 · жилий adj:m:v_naz, жилий adj:m:v_zna:rinanim, жилий adj:m:v_kly | жилий 70739 жили́й | ok жили́й | 103 / — | жилий — | clear | recorded |
| житло | key | 3 · житло noun:inanim:n:v_naz, житло noun:inanim:n:v_zna, житло noun:inanim:n:v_kly | житло 70883 житло́ | ok житло́ | 68 / — | житло B1#4479 | clear | recorded |
| завчений | key | 3 · завчений adj:m:v_naz:adjp:pasv:perf, завчений adj:m:v_zna:rinanim:adjp:pasv:perf, завчений adj:m:v_kly:adjp:pasv:perf | завчений 72878 за́вчений | ok за́вчений | 103 / — | завчений — | clear | recorded |
| зазначений | key | 3 · зазначений adj:m:v_naz:adjp:pasv:perf, зазначений adj:m:v_zna:rinanim:adjp:pasv:perf, зазначений adj:m:v_kly:adjp:pasv:perf | зазначений 74564 зазна́чений | ok зазна́чений | 103 / — | зазначений — | clear | recorded |
| закласти | key | 1 · закласти verb:perf:inf | закласти 75040 закла́сти | ok закла́сти | 118 / — | закласти — | clear | recorded |
| закуп | key | 2 · закуп noun:inanim:m:v_naz, закуп noun:inanim:m:v_zna | закуп 75695 за́куп | ok за́куп | 68 / — | закуп — | clear | recorded |
| закупити | key | 1 · закупити verb:perf:inf | закупити 75702 закупи́ти | ok закупи́ти | 118 / — | закупити — | clear | recorded |
| замокти | key | 1 · замокти verb:perf:inf | замокти 76803 замо́кти | ok замо́кти | 118 / — | замокти — | clear | recorded |
| заперечний | key | 3 · заперечний adj:m:v_naz, заперечний adj:m:v_zna:rinanim, заперечний adj:m:v_kly | заперечний 77586 запере́чний | ok запере́чний | 103 / — | заперечний B2#4329 | clear | recorded |
| запропонований | key | 3 · запропонований adj:m:v_naz:adjp:pasv:perf, запропонований adj:m:v_zna:rinanim:adjp:pasv:perf, запропонований adj:m:v_kly:adjp:pasv:perf | запропонований 78266 запропоно́ваний | ok запропоно́ваний | 103 / — | запропонований B2#4301 | clear | recorded |
| зараза | key | 1 · зараза noun:inanim:f:v_naz | зараза 78426 зара́за | ok зара́за | 68 / — | зараза — | clear | recorded |
| засвідчувати | key | 1 · засвідчувати verb:imperf:inf | засвідчувати 78927 засві́дчувати | ok засві́дчувати | 118 / — | засвідчувати — | clear | recorded |
| засіб | key | 2 · засіб noun:inanim:m:v_naz, засіб noun:inanim:m:v_zna | засіб 79054 за́сіб | ok за́сіб | 68 / 161 | засіб B1#4284 | clear | recorded |
| зателефонувати | key | 1 · зателефонувати verb:perf:inf | зателефонувати 80057 зателефонува́ти | ok зателефонува́ти | 118 / — | зателефонувати A2#4266 | clear | recorded |
| звертати | key | 1 · звертати verb:imperf:inf | звертати 82817 зверта́ти | ok зверта́ти | 118 / — | звертати B1#4203 | clear | recorded |
| звичай | key | 2 · звичай noun:inanim:m:v_naz, звичай noun:inanim:m:v_zna | звичай 82971 зви́чай | ok зви́чай | 68 / 67 | звичай B1#4199 | clear | recorded |
| звук | key | 4 · звук noun:inanim:m:v_naz:xp1, звук noun:inanim:m:v_zna:xp1, звук noun:inanim:m:v_naz:xp2, звук noun:inanim:m:v_zna:xp2 | звук 83386 звук, 83387 звук, 83388 звук | invalid_input | 68 / 1,5,24,35 | звук A2#4186 | clear | recorded |
| зелень | key | 2 · зелень noun:inanim:f:v_naz, зелень noun:inanim:f:v_zna | зелень 84773 Зе́лень, 84774 зе́лень | ok зе́лень | 26,68 / 9 | зелень B1#4156 | clear | recorded |
| зеленіти | key | 1 · зеленіти verb:imperf:inf | зеленіти 84702 зелені́ти | ok зелені́ти | 118 / 158 | зеленіти B2#4157 | clear | recorded |
| йог | key | 2 · йог noun:anim:m:v_naz, йога noun:inanim:p:v_rod | йог 91452 йог • йога 91453 no form | invalid_input | 5,68 / — | йог — • йога A2#3939 | clear | recorded |
| йога | key | 3 · йог noun:anim:m:v_rod, йог noun:anim:m:v_zna, йога noun:inanim:f:v_naz | йог 91452 йо́га • йога 91453 йо́га | ok йо́га | 5,68 / — | йог — • йога A2#3939 | clear | recorded |
| канцелярський | key | 3 · канцелярський adj:m:v_naz, канцелярський adj:m:v_zna:rinanim, канцелярський adj:m:v_kly | канцелярський 93182 канцеля́рський | ok канцеля́рський | 4,26,103 / — | канцелярський — | clear | recorded |
| квітний | key | 3 · квітний adj:m:v_naz, квітний adj:m:v_zna:rinanim, квітний adj:m:v_kly | квітний 95452 квітни́й | ok квітни́й | 103 / — | квітний — | clear | recorded |
| Кий | key | 1 · Кий noun:anim:m:v_naz:prop:fname | Кий 96047 Кий, 96048 кий | invalid_input | 49,68 / — | Кий — | clear | recorded |
| клада | key | 1 · клада noun:inanim:f:v_naz | клада not_found | pending | 68 / — | клада — | clear | U, accent <!-- VERIFY --> |
| кода | key | 1 · кода noun:inanim:f:v_naz | кода 98674 ко́да | ok ко́да | 68 / — | кода — | clear | recorded |
| кола | key | 6 · кіл noun:inanim:m:v_rod, кола noun:inanim:f:v_naz, коло noun:inanim:n:v_rod, коло noun:inanim:p:v_naz, коло noun:inanim:p:v_zna, коло noun:inanim:p:v_kly | кіл 96620 кола́ • кола 99185 Ко́ла, 99186 ко́ла • коло 99455 ко́ла, 99456 no form | ambiguous кола́ ко́ла → кіл Case=Gen,Gender=Masc,Number=Sing,upos=NOUN ok кола́ | 68 / 9 | кіл — • кола — • коло A2#3720,A2#3721 | clear | choice <!-- VERIFY --> |
| коло | key | 5 · кола noun:inanim:f:v_kly, коло noun:inanim:n:v_naz, коло noun:inanim:n:v_zna, коло noun:inanim:n:v_kly, коло prep | кола 99185 Ко́ло, 99186 ко́ло • коло 99455 ко́ло, 99456 ко́ло | ok ко́ло | 42,68 / 67,158 | кола — • коло A2#3720,A2#3721 | clear | recorded |
| колоти | key | 2 · колоти verb:imperf:inf, колотити verb:imperf:impr:s:2 | колоти 99693 коло́ти • колотити 99696 no form | ambiguous коло́ти колоти́ → колоти Aspect=Imp,upos=VERB ok коло́ти | 116,118 / 119 | колоти — • колотити — | clear | choice <!-- VERIFY --> |
| колотити | key | 1 · колотити verb:imperf:inf | колотити 99696 колоти́ти | ok колоти́ти | 118 / — | колотити — | clear | recorded |
| колій | key | 2 · колій noun:anim:m:v_naz:arch, колія noun:inanim:p:v_rod | колій 99383 колі́й, 99384 колі́й • колія 99445 ко́лій | ambiguous колі́й ко́лій → колій Animacy=Anim,Gender=Masc,Number=Sing,upos=NOUN ok колі́й | 68 / — | колій — • колія A2#3722 | clear | choice <!-- VERIFY --> |
| компетентність | key | 2 · компетентність noun:inanim:f:v_naz, компетентність noun:inanim:f:v_zna | компетентність 100272 компете́нтність | ok компете́нтність | 26,68 / — | компетентність — | clear | recorded |
| комунікативний | key | 3 · комунікативний adj:m:v_naz, комунікативний adj:m:v_zna:rinanim, комунікативний adj:m:v_kly | комунікативний 100435 комунікати́вний | ok комунікати́вний | 103 / — | комунікативний B2#3691 | clear | recorded |
| конкретний | key | 3 · конкретний adj:m:v_naz:compb, конкретний adj:m:v_zna:rinanim:compb, конкретний adj:m:v_kly:compb | конкретний 100702 конкре́тний | ok конкре́тний | 103 / 82,158 | конкретний B1#3679 | clear | recorded |
| кращий | key | 3 · кращий adj:m:v_naz:compc, кращий adj:m:v_zna:rinanim:compc, кращий adj:m:v_kly:compc | кращий 103950 кра́щий | ok кра́щий | 103 / 104 | кращий A2#3584 | clear | recorded |
| краяти | key | 1 · краяти verb:imperf:inf | краяти 103955 кра́яти | ok кра́яти | 4,118 / 11 | краяти — | clear | recorded |
| культ | key | 2 · культ noun:inanim:m:v_naz, культ noun:inanim:m:v_zna | культ 106177 культ | invalid_input | 26,68 / — | культ — | clear | recorded |
| культовий | key | 3 · культовий adj:m:v_naz:compb, культовий adj:m:v_zna:rinanim:compb, культовий adj:m:v_kly:compb | культовий 106191 ку́льтовий | ok ку́льтовий | 26,103 / — | культовий — | clear | recorded |
| культура | key | 1 · культура noun:inanim:f:v_naz | культура 106202 Культу́ра, 106203 культу́ра | ok культу́ра | 26,68 / 52,61,163 | культура A1#3549 | clear | recorded |
| кіл | key | 3 · кіл noun:inanim:m:v_naz, кіл noun:inanim:m:v_zna, коло noun:inanim:p:v_rod | кіл 96620 кіл • коло 99455 кіл, 99456 no form | invalid_input | 68 / 9,89 | кіл — • коло A2#3720,A2#3721 | clear | recorded |
| лабораторія | key | 1 · лабораторія noun:inanim:f:v_naz | лабораторія 107454 лаборато́рія | ok лаборато́рія | 4,68 / — | лабораторія B1#3510 | clear | recorded |
| Лев | key | 3 · Лев noun:anim:m:v_naz:prop:fname, Лев noun:inanim:m:v_naz:prop, Лев noun:inanim:m:v_zna:prop | Лев 108590 Лев, 108591 Лев, 108592 лев, 108593 лев | invalid_input | 49,68 / 9,66,143 | Лев B2#3492,A2#3493 | clear | recorded |
| ліса | key | 1 · ліса noun:inanim:f:v_naz | ліса 110808 лі́са | ok лі́са | 68 / — | ліса — | clear | recorded |
| літера | key | 1 · літера noun:inanim:f:v_naz | літера 111059 лі́тера | ok лі́тера | 68 / 167 | літера A2#3420 | clear | recorded |
| літературний | key | 3 · літературний adj:m:v_naz:compb, літературний adj:m:v_zna:rinanim:compb, літературний adj:m:v_kly:compb | літературний 111072 літерату́рний | ok літерату́рний | 103 / 54 | літературний B1#3418 | clear | recorded |
| літний | key | 3 · літний adj:m:v_naz, літний adj:m:v_zna:rinanim, літний adj:m:v_kly | літний 111111 літни́й | ok літни́й | 103 / — | літний — | clear | recorded |
| майбутнє | key | 6 · майбутнє noun:inanim:n:v_naz, майбутнє noun:inanim:n:v_zna, майбутнє noun:inanim:n:v_kly, майбутній adj:n:v_naz, майбутній adj:n:v_zna, майбутній adj:n:v_kly | майбутнє 113927 Майбу́тнє • майбутній 113928 майбу́тнє | ok майбу́тнє | 4,68,103 / 158,161 | майбутнє B1#3363 • майбутній A2#3362 | clear | recorded |
| майбутній | key | 5 · майбутній adj:m:v_naz, майбутній adj:m:v_zna:rinanim, майбутній adj:m:v_kly, майбутній adj:f:v_dav, майбутній adj:f:v_mis | майбутній 113928 майбу́тній | ok майбу́тній | 103 / 33,102,115,116 | майбутній A2#3362 | clear | recorded |
| малюнок | key | 4 · малюнок noun:inanim:m:v_naz:xp1, малюнок noun:inanim:m:v_zna:xp1, малюнок noun:inanim:m:v_naz:xp2, малюнок noun:inanim:m:v_zna:xp2 | малюнок 114934 малю́нок, 114935 малю́нок | ok малю́нок | 4,68 / — | малюнок A1#3335 | clear | recorded |
| мат | key | 3 · мат noun:inanim:m:v_naz, мат noun:inanim:m:v_zna, мата noun:inanim:p:v_rod | мат 116244 мат, 116245 мат, 116246 мат • мата 116247 мат | invalid_input | 68 / — | мат — • мата — | clear | recorded |
| мата | key | 1 · мата noun:inanim:f:v_naz | мата 116247 ма́та | ok ма́та | 68 / — | мата — | clear | recorded |
| матеріал | key | 2 · матеріал noun:inanim:m:v_naz, матеріал noun:inanim:m:v_zna | матеріал 116304 матеріа́л | ok матеріа́л | 68 / 32,82,129,158 | матеріал A2#3302 | clear | recorded |
| маяти | key | 1 · маяти verb:imperf:inf | маяти 116734 ма́яти | ok ма́яти | 4,118 / — | маяти — | clear | recorded |
| мебля | key | 1 · мебля noun:inanim:f:v_naz:arch | мебля not_found | pending | 4,68 / — | мебля — | clear | U, accent <!-- VERIFY --> |
| межа | key | 1 · межа noun:inanim:f:v_naz | межа 117083 Межа́, 117084 межа́ | ok межа́ | 68 / 67 | межа B2#3280 | clear | recorded |
| милозвучність | key | 2 · милозвучність noun:inanim:f:v_naz, милозвучність noun:inanim:f:v_zna | милозвучність 118490 милозву́чність | ok милозву́чність | 26,68 / — | милозвучність — | clear | recorded |
| минуле | key | 6 · минуле noun:inanim:n:v_naz, минуле noun:inanim:n:v_zna, минуле noun:inanim:n:v_kly, минулий adj:n:v_naz:adjp:actv:perf, минулий adj:n:v_zna:adjp:actv:perf, минулий adj:n:v_kly:adjp:actv:perf | минуле not_found • минулий 118610 мину́ле | ok мину́ле | 68,103 / — | минуле B1#3244 • минулий A2#3243 | clear | recorded |
| минулий | key | 3 · минулий adj:m:v_naz:adjp:actv:perf, минулий adj:m:v_zna:rinanim:adjp:actv:perf, минулий adj:m:v_kly:adjp:actv:perf | минулий 118610 мину́лий | ok мину́лий | 103 / 1,115 | минулий A2#3243 | clear | recorded |
| мити | key | 1 · мити verb:imperf:inf | мити 118833 ми́ти | ok ми́ти | 118 / — | мити A1#3236 | clear | recorded |
| множина | key | 1 · множина noun:inanim:f:v_naz | множина 120508 множина́ | ok множина́ | 68 / 89,96,99 | множина A1#3186 | clear | recorded |
| мовленнєвий | key | 3 · мовленнєвий adj:m:v_naz, мовленнєвий adj:m:v_zna:rinanim, мовленнєвий adj:m:v_kly | мовленнєвий 120554 мовленнє́вий | ok мовленнє́вий | 4,103 / — | мовленнєвий — | clear | recorded |
| мовний | key | 3 · мовний adj:m:v_naz, мовний adj:m:v_zna:rinanim, мовний adj:m:v_kly | мовний 120561 мо́вний | ok мо́вний | 103 / 40 | мовний — | clear | recorded |
| модель | key | 4 · модель noun:anim:f:v_naz, модель noun:anim:f:v_zna, модель noun:inanim:f:v_naz, модель noun:inanim:f:v_zna | модель 120698 моде́ль | ok моде́ль | 26,68 / — | модель A2#3171,A2#3172 | clear | recorded |
| можний | key | 3 · можний adj:m:v_naz:arch, можний adj:m:v_zna:rinanim:arch, можний adj:m:v_kly:arch | можний 120791 мо́жний | ok мо́жний | 103 / — | можний — | clear | recorded |
| молочня | key | 1 · молочня noun:inanim:f:v_naz | молочня not_found | pending | 4,68 / — | молочня — | clear | U, accent <!-- VERIFY --> |
| момент | key | 2 · момент noun:inanim:m:v_naz, момент noun:inanim:m:v_zna | момент 121226 моме́нт | ok моме́нт | 68 / — | момент A1#3144 | clear | recorded |
| монолог | key | 2 · монолог noun:inanim:m:v_naz, монолог noun:inanim:m:v_zna | монолог 121374 моноло́г | ok моноло́г | 5,68 / — | монолог — | clear | recorded |
| монологічний | key | 3 · монологічний adj:m:v_naz, монологічний adj:m:v_zna:rinanim, монологічний adj:m:v_kly | монологічний 121375 монологі́чний | ok монологі́чний | 5,103 / — | монологічний — | clear | recorded |
| мор | key | 3 · мор noun:inanim:m:v_naz, мор noun:inanim:m:v_zna, мора noun:inanim:p:v_rod | мор 121536 Мор, 121537 мор • мора 121538 мор | invalid_input | 68 / — | мор — • мора — | clear | recorded |
| мора | key | 1 · мора noun:inanim:f:v_naz | мора 121538 мо́ра | ok мо́ра | 68 / — | мора — | clear | recorded |
| мріти | key | 1 · мріти verb:imperf:inf | мріти 122302 мрі́ти, 122303 мрі́ти | ok мрі́ти | 118 / — | мріти — | clear | recorded |
| мінімальний | key | 3 · мінімальний adj:m:v_naz:compb, мінімальний adj:m:v_zna:rinanim:compb, мінімальний adj:m:v_kly:compb | мінімальний 119848 мініма́льний | ok мініма́льний | 26,103 / — | мінімальний — | clear | recorded |
| містити | key | 1 · містити verb:imperf:inf | містити 120088 місти́ти | ok місти́ти | 118 / — | містити B1#3201 | clear | recorded |
| міститися | key | 1 · міститися verb:rev:imperf:inf | міститися 120089 місти́тися | ok місти́тися | 4,118 / — | міститися — | clear | recorded |
| міський | key | 3 · міський adj:m:v_naz, міський adj:m:v_zna:rinanim, міський adj:m:v_kly | міський 120150 міськи́й | ok міськи́й | 26,103 / 29,54 | міський A2#3195 | clear | recorded |
| набір | key | 2 · набір noun:inanim:m:v_naz, набір noun:inanim:m:v_zna | набір 123302 на́бір, 123303 набі́р | ok набі́р | 68 / — | набір — | clear | recorded |
| навчальний | key | 3 · навчальний adj:m:v_naz, навчальний adj:m:v_zna:rinanim, навчальний adj:m:v_kly | навчальний 124028 навча́льний | ok навча́льний | 26,103 / 40,101 | навчальний B1#3079 | clear | recorded |
| наголошений | key | 3 · наголошений adj:m:v_naz:adjp:pasv:perf, наголошений adj:m:v_zna:rinanim:adjp:pasv:perf, наголошений adj:m:v_kly:adjp:pasv:perf | наголошений 124309 наголо́шений | ok наголо́шений | 5,103 / 34 | наголошений B2#3070 | clear | recorded |
| назва | key | 1 · назва noun:inanim:f:v_naz | назва 125667 на́зва | ok на́зва | 68 / 37,50,87,154 | назва A1#3050 | clear | recorded |
| називатися | key | 1 · називатися verb:rev:imperf:inf | називатися 125706 назива́тися | ok назива́тися | 4,118 / — | називатися A1#3046 | clear | recorded |
| найближчий | key | 3 · найближчий adj:m:v_naz:comps, найближчий adj:m:v_zna:rinanim:comps, найближчий adj:m:v_kly:comps | найближчий 125873 найбли́жчий | ok найбли́жчий | 103 / — | найближчий A2#3037 | clear | recorded |
| найпоширеніший | key | 3 · найпоширеніший adj:m:v_naz:comps, найпоширеніший adj:m:v_zna:rinanim:comps, найпоширеніший adj:m:v_kly:comps | найпоширеніший 126332 найпоши́реніший | ok найпоши́реніший | 103 / — | найпоширеніший — | clear | recorded |
| намір | key | 3 · намір noun:inanim:m:v_naz, намір noun:inanim:m:v_zna, намірити verb:perf:impr:s:2 | намір 127469 на́мір • намірити 127472 намі́р | ambiguous на́мір намі́р | 68,116 / 167 | намір — • намірити — | clear | choice <!-- VERIFY --> |
| намірити | key | 1 · намірити verb:perf:inf | намірити 127472 намі́рити | ok намі́рити | 118 / — | намірити — | clear | recorded |
| напис | key | 2 · напис noun:inanim:m:v_naz, напис noun:inanim:m:v_zna | напис 128016 на́пис | ok на́пис | 68 / — | напис — | clear | recorded |
| написаний | key | 3 · написаний adj:m:v_naz:adjp:pasv:perf, написаний adj:m:v_zna:rinanim:adjp:pasv:perf, написаний adj:m:v_kly:adjp:pasv:perf | написаний 128017 напи́саний | ok напи́саний | 103 / 40 | написаний B1#2961 | clear | recorded |
| направа | key | 1 · направа noun:inanim:f:v_naz | направа 128637 напра́ва | ok напра́ва | 68 / — | направа — | clear | recorded |
| настанова | key | 1 · настанова noun:inanim:f:v_naz | настанова 129708 настано́ва | ok настано́ва | 68 / — | настанова — | clear | recorded |
| недоконаний | key | 3 · недоконаний adj:m:v_naz, недоконаний adj:m:v_zna:rinanim, недоконаний adj:m:v_kly | недоконаний 133003 недоко́наний | ok недоко́наний | 103 / — | недоконаний B1#2883 | clear | recorded |
| ненаголошений | key | 3 · ненаголошений adj:m:v_naz, ненаголошений adj:m:v_zna:rinanim, ненаголошений adj:m:v_kly | ненаголошений 134664 ненаголо́шений | ok ненаголо́шений | 5,103 / 115,116 | ненаголошений — | clear | recorded |
| нове | key | 6 · нове noun:inanim:n:v_naz, нове noun:inanim:n:v_zna, нове noun:inanim:n:v_kly, новий adj:n:v_naz:compb, новий adj:n:v_zna:compb, новий adj:n:v_kly:compb | нове 138218 Нове́ • новий 8 no form, 138231 нове́ | ok нове́ | 68,103 / 149,154 | нове B2#2766 • новий A1#2765 | clear | recorded |
| норма | key | 1 · норма noun:inanim:f:v_naz | норма 139160 но́рма | ok но́рма | 68 / 62 | норма B1#2758 | clear | recorded |
| об'єм | key | 2 · об'єм noun:inanim:m:v_naz, об'єм noun:inanim:m:v_zna | об'єм 140560 об'є́м | ok об'є́м | 4,7,68 / 7 | об'єм — | clear | recorded |
| обирати | key | 1 · обирати verb:imperf:inf | обирати 140667 обира́ти | ok обира́ти | 118 / — | обирати B1#2724 | clear | recorded |
| обмежений | key | 3 · обмежений adj:m:v_naz:adjp:pasv:perf:compb, обмежений adj:m:v_zna:rinanim:adjp:pasv:perf:compb, обмежений adj:m:v_kly:adjp:pasv:perf:compb | обмежений 141569 обме́жений, 141570 обме́жений, 141571 обме́жений | ok обме́жений | 103 / — | обмежений — | clear | recorded |
| обідніти | key | 1 · обідніти verb:perf:inf | обідніти 140728 обідні́ти | ok обідні́ти | 118 / — | обідніти — | clear | recorded |
| овоч | key | 2 · овоч noun:inanim:m:v_naz, овоч noun:inanim:m:v_zna | овоч 143655 о́воч | ok о́воч | 68 / — | овоч A1#2691 | clear | recorded |
| одиниця | key | 1 · одиниця noun:inanim:f:v_naz | одиниця 144468 одини́ця | ok одини́ця | 4,68 / 69,76,82 | одиниця — | clear | recorded |
| однина | key | 1 · однина noun:inanim:f:v_naz | однина 144917 однина́ | ok однина́ | 68 / 95,98,149 | однина A1#2674 | clear | recorded |
| одягти | key | 1 · одягти verb:perf:inf | одягти 146090 одягти́ | ok одягти́ | 4,5,118 / — | одягти — | clear | recorded |
| ознака | key | 1 · ознака noun:inanim:f:v_naz | ознака 146362 озна́ка | ok озна́ка | 68 / — | ознака B2#2644 | clear | recorded |
| окличний | key | 3 · окличний adj:m:v_naz, окличний adj:m:v_zna:rinanim, окличний adj:m:v_kly | окличний 146656 окли́чний | ok окли́чний | 103 / — | окличний — | clear | recorded |
| окремий | key | 3 · окремий adj:m:v_naz, окремий adj:m:v_zna:rinanim, окремий adj:m:v_kly | окремий 146799 окре́мий | ok окре́мий | 103 / — | окремий B1#2638 | clear | recorded |
| опора | key | 1 · опора noun:inanim:f:v_naz | опора 148523 опо́ра | ok опо́ра | 68 / — | опора — | clear | recorded |
| оригінальний | key | 3 · оригінальний adj:m:v_naz:compb, оригінальний adj:m:v_zna:rinanim:compb, оригінальний adj:m:v_kly:compb | оригінальний 149194 оригіна́льний | ok оригіна́льний | 5,26,103 / — | оригінальний B1#2582 | clear | recorded |
| освітній | key | 5 · освітній adj:m:v_naz, освітній adj:m:v_zna:rinanim, освітній adj:m:v_kly, освітній adj:f:v_dav, освітній adj:f:v_mis | освітній 149685 осві́тній | ok осві́тній | 103 / 33,102 | освітній — | clear | recorded |
| основа | key | 1 · основа noun:inanim:f:v_naz | основа 150255 Осно́ва, 150256 осно́ва | ok осно́ва | 68 / 30,35,36,40 | основа B1#2569 | clear | recorded |
| основний | key | 3 · основний adj:m:v_naz:compb, основний adj:m:v_zna:rinanim:compb, основний adj:m:v_kly:compb | основний 150260 осно́вний, 150261 основни́й | ambiguous осно́вний основни́й | 103 / 9,33,40 | основний A2#2568 | clear | choice <!-- VERIFY --> |
| особистий | key | 3 · особистий adj:m:v_naz:compb, особистий adj:m:v_zna:rinanim:compb, особистий adj:m:v_kly:compb | особистий 150286 особи́стий | ok особи́стий | 103 / — | особистий — | clear | recorded |
| особливість | key | 2 · особливість noun:inanim:f:v_naz, особливість noun:inanim:f:v_zna | особливість 150294 особли́вість | ok особли́вість | 26,68 / 36 | особливість B2#2562 | clear | recorded |
| особовий | key | 3 · особовий adj:m:v_naz, особовий adj:m:v_zna:rinanim, особовий adj:m:v_kly | особовий 150300 особо́вий | ok особо́вий | 103 / — | особовий B1#2559 | clear | recorded |
| пам'яткий | key | 3 · пам'яткий adj:m:v_naz, пам'яткий adj:m:v_zna:rinanim, пам'яткий adj:m:v_kly | пам'яткий 153133 пам'ятки́й | ok пам'ятки́й | 4,7,103 / — | пам'яткий — | clear | recorded |
| паня | key | 4 · паня noun:anim:n:v_naz:xp1, паня noun:anim:n:v_zna:xp1, паня noun:anim:n:v_kly:xp1, паня noun:anim:f:v_naz:xp2 | паня 153567 па́ня, 153568 паня́ | ambiguous па́ня паня́ → паня Animacy=Anim,Gender=Fem,Number=Sing,upos=NOUN ok па́ня | 4,68 / — | паня — | clear | choice <!-- VERIFY --> |
| парка | key | 3 · парка noun:inanim:f:v_naz, паркий adj:f:v_naz:compb, паркий adj:f:v_kly:compb | парка 154100 па́рка, 154101 па́рка, 154102 па́рка • паркий 154121 парка́ | ambiguous па́рка парка́ → парка Gender=Fem,Number=Sing,upos=NOUN ok па́рка | 68,103 / — | парка — • паркий — | clear | choice <!-- VERIFY --> |
| паркий | key | 3 · паркий adj:m:v_naz:compb, паркий adj:m:v_zna:rinanim:compb, паркий adj:m:v_kly:compb | паркий 154121 парки́й | ok парки́й | 103 / — | паркий — | clear | recorded |
| певний | key | 3 · певний adj:m:v_naz:compb, певний adj:m:v_zna:rinanim:compb, певний adj:m:v_kly:compb | певний 155385 Пе́вний, 155386 пе́вний | ok пе́вний | 103 / 161,163 | певний B1#2463 | clear | recorded |
| перевіряти | key | 1 · перевіряти verb:imperf:inf | перевіряти 156425 перевіря́ти | ok перевіря́ти | 4,118 / — | перевіряти A2#2437 | clear | recorded |
| перефразовувати | key | 1 · перефразовувати verb:imperf:inf | перефразовувати 160663 перефразо́вувати | ok перефразо́вувати | 118 / — | перефразовувати — | clear | recorded |
| писаний | key | 3 · писаний adj:m:v_naz:adjp:pasv:imperf, писаний adj:m:v_zna:rinanim:adjp:pasv:imperf, писаний adj:m:v_kly:adjp:pasv:imperf | писаний 162206 пи́саний | ok пи́саний | 103 / — | писаний B2#2349 | clear | recorded |
| письмовий | key | 3 · письмовий adj:m:v_naz, письмовий adj:m:v_zna:rinanim, письмовий adj:m:v_kly | письмовий 162319 письмо́вий | ok письмо́вий | 26,103 / — | письмовий B1#2341 | clear | recorded |
| питальний | key | 3 · питальний adj:m:v_naz, питальний adj:m:v_zna:rinanim, питальний adj:m:v_kly | питальний 162328 пита́льний | ok пита́льний | 26,103 / — | питальний B1#2339 | clear | recorded |
| плакат | key | 2 · плакат noun:inanim:m:v_naz, плакат noun:inanim:m:v_zna | плакат 167266 плака́т | ok плака́т | 68 / — | плакат B2#2245 | clear | recorded |
| побутовий | key | 3 · побутовий adj:m:v_naz, побутовий adj:m:v_zna:rinanim, побутовий adj:m:v_kly | побутовий 169096 побуто́вий | ok побуто́вий | 103 / — | побутовий B1#2203 | clear | recorded |
| пов'язаний | key | 3 · пов'язаний adj:m:v_naz:adjp:pasv:perf, пов'язаний adj:m:v_zna:rinanim:adjp:pasv:perf, пов'язаний adj:m:v_kly:adjp:pasv:perf | пов'язаний 170524 пов'я́заний | ok пов'я́заний | 4,7,103 / 40 | пов'язаний — | clear | recorded |
| повсякденний | key | 3 · повсякденний adj:m:v_naz, повсякденний adj:m:v_zna:rinanim, повсякденний adj:m:v_kly | повсякденний 170440 повсякде́нний | ok повсякде́нний | 4,103 / — | повсякденний — | clear | recorded |
| повторювати | key | 1 · повторювати verb:imperf:inf | повторювати 170482 повто́рювати | ok повто́рювати | 4,118 / — | повторювати A2#2165 | clear | recorded |
| повільний | key | 3 · повільний adj:m:v_naz:compb, повільний adj:m:v_zna:rinanim:compb, повільний adj:m:v_kly:compb | повільний 170024 пові́льний | ok пові́льний | 26,103 / — | повільний A2#2182 | clear | recorded |
| поданий | key | 3 · поданий adj:m:v_naz:adjp:pasv:perf, поданий adj:m:v_zna:rinanim:adjp:pasv:perf, поданий adj:m:v_kly:adjp:pasv:perf | поданий 171165 по́даний | ok по́даний | 103 / — | поданий B2#2140 | clear | recorded |
| подоріж | key | 3 · подоріж noun:inanim:f:v_naz, подоріж noun:inanim:f:v_zna, подоріжжя noun:inanim:p:v_rod | подоріж 171683 по́доріж • подоріжжя 171684 no form | ambiguous по́доріж подорі́ж | 68 / — | подоріж — • подоріжжя — | clear | choice <!-- VERIFY --> |
| подоріжжя | key | 7 · подоріжжя noun:inanim:n:v_naz, подоріжжя noun:inanim:n:v_rod, подоріжжя noun:inanim:n:v_zna, подоріжжя noun:inanim:n:v_kly, подоріжжя noun:inanim:p:v_naz, подоріжжя noun:inanim:p:v_zna, подоріжжя noun:inanim:p:v_kly | подоріжжя 171684 подорі́жжя | ok подорі́жжя | 4,68 / — | подоріжжя — | clear | recorded |
| подяка | key | 1 · подяка noun:inanim:f:v_naz | подяка 171907 подя́ка | ok подя́ка | 4,68 / — | подяка B2#2112 | clear | recorded |
| позиція | key | 1 · позиція noun:inanim:f:v_naz | позиція 173282 пози́ція | ok пози́ція | 4,68 / 129 | позиція B1#2083 | clear | recorded |
| показувати | key | 1 · показувати verb:imperf:inf | показувати 173707 пока́зувати | ok пока́зувати | 118 / 167 | показувати A1#2064 | clear | recorded |
| пола | key | 1 · пола noun:inanim:f:v_naz | пола 174586 Пола́, 174587 пола́ | ok пола́ | 68 / — | пола — | clear | recorded |
| полоти | key | 1 · полоти verb:imperf:inf | полоти 175624 поло́ти | ok поло́ти | 118 / — | полоти — | clear | recorded |
| польська | key | 4 · польська noun:inanim:f:v_naz, польська noun:inanim:f:v_kly, польський adj:f:v_naz:compb, польський adj:f:v_kly:compb | польська not_found • польський 175827 по́льська | ok по́льська | 26,68,103 / — | польська — • польський — | clear | recorded |
| польський | key | 3 · польський adj:m:v_naz:compb, польський adj:m:v_zna:rinanim:compb, польський adj:m:v_kly:compb | польський 175827 по́льський | ok по́льський | 26,103 / — | польський — | clear | recorded |
| поодинокий | key | 3 · поодинокий adj:m:v_naz, поодинокий adj:m:v_zna:rinanim, поодинокий adj:m:v_kly | поодинокий 177839 поодино́кий | ok поодино́кий | 103 / — | поодинокий — | clear | recorded |
| пороти | key | 1 · пороти verb:imperf:inf | пороти 180467 поро́ти, 180468 поро́ти | ok поро́ти | 118 / 119 | пороти — | clear | recorded |
| поруччя | key | 7 · поруччя noun:inanim:n:v_naz, поруччя noun:inanim:n:v_rod, поруччя noun:inanim:n:v_zna, поруччя noun:inanim:n:v_kly, поруччя noun:inanim:p:v_naz, поруччя noun:inanim:p:v_zna, поруччя noun:inanim:p:v_kly | поруччя 180742 пору́ччя | ok пору́ччя | 4,68 / — | поруччя — | clear | recorded |
| порядковий | key | 3 · порядковий adj:m:v_naz, порядковий adj:m:v_zna:rinanim, порядковий adj:m:v_kly | порядковий 180819 порядко́вий | ok порядко́вий | 4,103 / 106 | порядковий B1#1933 | clear | recorded |
| потекти | key | 1 · потекти verb:perf:inf | потекти 182460 потекти́ | ok потекти́ | 118 / — | потекти — | clear | recorded |
| потреба | key | 1 · потреба noun:inanim:f:v_naz | потреба 182809 потре́ба | ok потре́ба | 68 / 82,161,167 | потреба B1#1886 | clear | recorded |
| потрібний | key | 3 · потрібний adj:m:v_naz:compb, потрібний adj:m:v_zna:rinanim:compb, потрібний adj:m:v_kly:compb | потрібний 182826 потрі́бний | ok потрі́бний | 103 / — | потрібний — | clear | recorded |
| потік | key | 3 · потекти verb:perf:past:m, потік noun:inanim:m:v_naz, потік noun:inanim:m:v_zna | потекти 182460 поті́к • потік 182605 Поті́к, 182606 Поті́к, 182607 поті́к | ok поті́к | 68,115 / 9 | потекти — • потік — | clear | recorded |
| поєднанний | key | 3 · поєднанний adj:m:v_naz, поєднанний adj:m:v_zna:rinanim, поєднанний adj:m:v_kly | поєднанний not_found | pending | 4,103 / — | поєднанний — | clear | U, accent <!-- VERIFY --> |
| поєднання | key | 7 · поєднання noun:inanim:n:v_naz, поєднання noun:inanim:n:v_rod, поєднання noun:inanim:n:v_zna, поєднання noun:inanim:n:v_kly, поєднання noun:inanim:p:v_naz, поєднання noun:inanim:p:v_zna, поєднання noun:inanim:p:v_kly | поєднання 171981 поєдна́ння | ok поєдна́ння | 4,68 / 35,40,43,87 | поєднання B2#2105 | clear | recorded |
| правильний | key | 3 · правильний adj:m:v_naz:compb, правильний adj:m:v_zna:rinanim:compb, правильний adj:m:v_kly:compb | правильний 184357 пра́вильний, 184358 прави́льний | ambiguous пра́вильний прави́льний | 26,103 / — | правильний A2#1835 | clear | choice <!-- VERIFY --> |
| призначення | key | 7 · призначення noun:inanim:n:v_naz, призначення noun:inanim:n:v_rod, призначення noun:inanim:n:v_zna, призначення noun:inanim:n:v_kly, призначення noun:inanim:p:v_naz, призначення noun:inanim:p:v_zna, призначення noun:inanim:p:v_kly | призначення 186237 призна́чення | ok призна́чення | 4,68 / 161,163,167 | призначення B2#1752 | clear | recorded |
| прийменник | key | 2 · прийменник noun:inanim:m:v_naz, прийменник noun:inanim:m:v_zna | прийменник 186289 прийме́нник | ok прийме́нник | 68 / 23,25,39,41 | прийменник B1#1747 | clear | recorded |
| принада | key | 1 · принада noun:inanim:f:v_naz | принада 187111 Прина́да, 187112 прина́да | ok прина́да | 68 / — | принада — | clear | recorded |
| принести | key | 1 · принести verb:perf:inf | принести 187153 принести́ | ok принести́ | 118 / — | принести A2#1729 | clear | recorded |
| природний | key | 3 · природний adj:m:v_naz:compb, природний adj:m:v_zna:rinanim:compb, природний adj:m:v_kly:compb | природний 187715 приро́дний | ok приро́дний | 103 / 33 | природний B1#1718 | clear | recorded |
| присвійний | key | 3 · присвійний adj:m:v_naz, присвійний adj:m:v_zna:rinanim, присвійний adj:m:v_kly | присвійний 187843 присві́йний | ok присві́йний | 103 / — | присвійний B1#1717 | clear | recorded |
| причинити | key | 1 · причинити verb:perf:inf | причинити 189100 причини́ти, 189101 причини́ти, 189102 причини́ти | ok причини́ти | 118 / — | причинити — | clear | recorded |
| просторий | key | 3 · просторий adj:m:v_naz:compb, просторий adj:m:v_zna:rinanim:compb, просторий adj:m:v_kly:compb | просторий 192935 просто́рий | ok просто́рий | 103 / — | просторий — | clear | recorded |
| просторовий | key | 3 · просторовий adj:m:v_naz, просторовий adj:m:v_zna:rinanim, просторовий adj:m:v_kly | просторовий 192955 просторо́вий | ok просторо́вий | 103 / — | просторовий — | clear | recorded |
| простір | key | 2 · простір noun:inanim:m:v_naz, простір noun:inanim:m:v_zna | простір 192897 про́стір | ok про́стір | 68 / — | простір B1#1637 | clear | recorded |
| процес | key | 2 · процес noun:inanim:m:v_naz, процес noun:inanim:m:v_zna | процес 194053 проце́с | ok проце́с | 68 / 9,82 | процес A2#1616 | clear | recorded |
| підрядний | key | 3 · підрядний adj:m:v_naz, підрядний adj:m:v_zna:rinanim, підрядний adj:m:v_kly | підрядний 165166 підря́дний, 165167 підря́дний | ok підря́дний | 4,103 / — | підрядний B2#2276 | clear | recorded |
| піл | key | 3 · піл noun:inanim:m:v_naz, піл noun:inanim:m:v_zna, пола noun:inanim:p:v_rod | піл 166409 піл • пола 174586 no form, 174587 піл | invalid_input | 68 / — | піл — • пола — | clear | recorded |
| раджа | key | 1 · раджа noun:anim:m:v_naz | раджа 196368 ра́джа | ok ра́джа | 68 / — | раджа — | clear | recorded |
| ранка | key | 1 · ранка noun:inanim:f:v_naz | ранка 197400 ра́нка | ok ра́нка | 68 / — | ранка — | clear | recorded |
| реалізація | key | 1 · реалізація noun:inanim:f:v_naz | реалізація 197848 реаліза́ція | ok реаліза́ція | 4,68 / 161 | реалізація — | clear | recorded |
| рекламний | key | 3 · рекламний adj:m:v_naz, рекламний adj:m:v_zna:rinanim, рекламний adj:m:v_kly | рекламний 198538 рекла́мний | ok рекла́мний | 103 / — | рекламний — | clear | recorded |
| ректи | key | 1 · ректи verb:imperf:inf | ректи 198623 ректи́ | ok ректи́ | 118 / — | ректи — | clear | recorded |
| репліка | key | 1 · репліка noun:inanim:f:v_naz | репліка 199033 ре́пліка | ok ре́пліка | 68 / — | репліка B2#1500 | clear | recorded |
| ринка | key | 1 · ринка noun:inanim:f:v_naz | ринка 199961 ри́нка | ok ри́нка | 68 / — | ринка — | clear | recorded |
| риса | key | 1 · риса noun:inanim:f:v_naz | риса 200011 ри́са | ok ри́са | 68 / — | риса B1#1480 | clear | recorded |
| робот | key | 1 · робот noun:anim:m:v_naz | робот 200950 ро́бот | ok ро́бот | 68 / — | робот B1#1449 | clear | recorded |
| родовий | key | 3 · родовий adj:m:v_naz, родовий adj:m:v_zna:rinanim, родовий adj:m:v_kly | родовий 201211 родо́ви́й, 201212 родови́й | ambiguous родо́ви́й родови́й | 103 / 9,69,76,82 | родовий A2#1440 | clear | choice <!-- VERIFY --> |
| розмовний | key | 3 · розмовний adj:m:v_naz, розмовний adj:m:v_zna:rinanim, розмовний adj:m:v_kly | розмовний 204682 розмо́вний | ok розмо́вний | 103 / — | розмовний B1#1393 | clear | recorded |
| розповідний | key | 3 · розповідний adj:m:v_naz, розповідний adj:m:v_zna:rinanim, розповідний adj:m:v_kly | розповідний 205380 розповідни́й | ok розповідни́й | 103 / — | розповідний B2#1390 | clear | recorded |
| розпочинатися | key | 1 · розпочинатися verb:rev:imperf:inf | розпочинатися 205507 розпочина́тися | ok розпочина́тися | 4,118 / — | розпочинатися — | clear | recorded |
| розпізнати | key | 1 · розпізнати verb:perf:inf | розпізнати 205206 розпізна́ти | ok розпізна́ти | 118 / — | розпізнати — | clear | recorded |
| розроблений | key | 3 · розроблений adj:m:v_naz:adjp:pasv:perf, розроблений adj:m:v_zna:rinanim:adjp:pasv:perf, розроблений adj:m:v_kly:adjp:pasv:perf | розроблений 205880 розро́блений | ok розро́блений | 103 / — | розроблений — | clear | recorded |
| розуміти | key | 1 · розуміти verb:imperf:inf | розуміти 207001 розумі́ти | ok розумі́ти | 118 / 118 | розуміти A1#1374 | clear | recorded |
| рок | key | 2 · рок noun:inanim:m:v_naz, рок noun:inanim:m:v_zna | рок 207831 рок | invalid_input | 68 / — | рок A2#1368 | clear | recorded |
| рол | key | 4 · рол noun:inanim:m:v_naz:xp1, рол noun:inanim:m:v_zna:xp1, рол noun:inanim:m:v_naz:xp2, рол noun:inanim:m:v_zna:xp2 | рол 207906 рол, 207907 рол | invalid_input | 68 / — | рол B1#1362 | clear | recorded |
| роль | key | 2 · роль noun:inanim:f:v_naz, роль noun:inanim:f:v_zna | роль 207936 роль | invalid_input | 26,68 / 35,36,37,40 | роль A2#1360 | clear | recorded |
| роля | key | 1 · роля noun:inanim:f:v_naz:alt | роля 207946 Роля́, 207947 ро́ля, 207948 роля́ | ambiguous ро́ля роля́ → роля Gender=Fem,Number=Sing,upos=NOUN ambiguous ро́ля/роля́ | 4,68 / — | роля — | clear | choice <!-- VERIFY --> |
| рослина | key | 1 · рослина noun:inanim:f:v_naz | рослина 208199 росли́на | ok росли́на | 68 / 82 | рослина A2#1352 | clear | recorded |
| Рівня | key | 1 · Рівня noun:inanim:f:v_naz:prop:geo | Рівня 200370 Рі́вня, 200371 рі́вня, 200372 рі́вня | ok Рі́вня | 4,50,68,152 / 9 | Рівня — | clear | recorded |
| рідня | key | 1 · рідня noun:inanim:f:v_naz | рідня 200468 рідня́ | ok рідня́ | 4,68 / — | рідня — | clear | recorded |
| ріка | key | 1 · ріка noun:inanim:f:v_naz | ріка 200760 ріка́ | ok ріка́ | 68 / 37,158,161 | ріка B1#1458 | clear | recorded |
| сам | key | 2 · сам adj:m:v_naz:pron:def, сам adj:m:v_zna:rinanim:pron:def | сам 210131 сам | invalid_input | 39 / 41,113,159,161 | сам A2#1318 | clear | recorded |
| самий | key | 4 · сам adj:m:v_naz:pron:def, сам adj:m:v_zna:rinanim:pron:def, самий adj:m:v_naz:pron:def, самий adj:m:v_zna:rinanim:pron:def | сам 210131 no form • самий 15 са́мий, 210201 сами́й | ambiguous са́мий сами́й → сам Number=Sing,Case=Acc,Gender=Masc,upos=PRON ambiguous са́мий/сами́й | 39 / 113,153,158 | сам A2#1318 • самий B1#1314 | clear | choice <!-- VERIFY --> |
| святий | key | 5 · святий adj:m:v_naz:compb, святий adj:m:v_zna:rinanim:compb, святий adj:m:v_kly:compb, святий noun:anim:m:v_naz, святий noun:anim:m:v_kly | святий 212743 святи́й | ok святи́й | 4,68,103 / 50,53,62 | святий A2#1274 | clear | recorded |
| світа | key | 2 · світ noun:inanim:m:v_rod:rare, світа noun:inanim:f:v_naz | світ 212332 no form, 212333 no form • світа 212334 сві́та | ok сві́та | 68 / — | світ A1#1288 • світа — | clear | recorded |
| се | key | 5 · се noun:inanim:n:v_naz:pron:dem:arch, се noun:inanim:n:v_zna:pron:dem:arch, се part:arch, сей adj:n:v_naz:pron:dem:arch, сей adj:n:v_zna:pron:dem:arch | се 212848 се • сей 213000 се | invalid_input | 44,111 / 23,44,156,157 | се — • сей — | clear | recorded |
| сей | key | 2 · сей adj:m:v_naz:pron:dem:arch, сей adj:m:v_zna:rinanim:pron:dem:arch | сей 213000 сей | invalid_input | 111 / 111 | сей — | clear | recorded |
| семантичний | key | 3 · семантичний adj:m:v_naz, семантичний adj:m:v_zna:rinanim, семантичний adj:m:v_kly | семантичний 213400 семанти́чний | ok семанти́чний | 103 / 128 | семантичний C1#1254 | clear | recorded |
| синь | key | 2 · синь noun:inanim:f:v_naz, синь noun:inanim:f:v_zna | синь 215456 синь | invalid_input | 26,68 / 162 | синь — | clear | recorded |
| синів | key | 6 · син noun:anim:p:v_rod, син noun:anim:p:v_zna, синів adj:m:v_naz, синів adj:m:v_zna:rinanim, синів adj:m:v_kly, синіти verb:imperf:past:m | син 215137 сині́в • синів 215290 Си́нів, 215291 си́нів • синіти 215303 сині́в | ambiguous сині́в си́нів | 68,103,115 / — | син A1#1208 • синів — • синіти — | clear | choice <!-- VERIFY --> |
| синіти | key | 1 · синіти verb:imperf:inf | синіти 215303 сині́ти | ok сині́ти | 118 / — | синіти — | clear | recorded |
| сирий | key | 3 · сирий adj:m:v_naz:compb, сирий adj:m:v_zna:rinanim:compb, сирий adj:m:v_kly:compb | сирий 215633 сири́й | ok сири́й | 103 / — | сирий B1#1197 | clear | recorded |
| Сирія | key | 1 · Сирія noun:inanim:f:v_naz:prop:geo | Сирія 215668 Си́рія | ok Си́рія | 4,50,68,152 / 129 | Сирія — | clear | recorded |
| система | key | 1 · система noun:inanim:f:v_naz | система 215803 систе́ма | ok систе́ма | 68 / 54,82,129,161 | система A2#1194 | clear | recorded |
| ситуація | key | 1 · ситуація noun:inanim:f:v_naz | ситуація 215919 ситуа́ція | ok ситуа́ція | 4,68 / — | ситуація A1#1191 | clear | recorded |
| сказити | key | 1 · сказити verb:perf:inf | сказити 216735 скази́ти, 216736 скази́ти | ok скази́ти | 118 / — | сказити — | clear | recorded |
| складений | key | 3 · складений adj:m:v_naz:adjp:pasv:perf, складений adj:m:v_zna:rinanim:adjp:pasv:perf, складений adj:m:v_kly:adjp:pasv:perf | складений 217414 скла́дений | ok скла́дений | 103 / — | складений B2#1154 | clear | recorded |
| складний | key | 3 · складний adj:m:v_naz:compb, складний adj:m:v_zna:rinanim:compb, складний adj:m:v_kly:compb | складний 217421 скла́дний, 217422 складни́й | ambiguous скла́дний складни́й | 103 / 37,40 | складний B1#1153 | clear | choice <!-- VERIFY --> |
| складнопідрядний | key | 3 · складнопідрядний adj:m:v_naz, складнопідрядний adj:m:v_zna:rinanim, складнопідрядний adj:m:v_kly | складнопідрядний 217432 складнопідря́дний | ok складнопідря́дний | 4,103 / — | складнопідрядний B2#1152 | clear | recorded |
| складносурядний | key | 3 · складносурядний adj:m:v_naz, складносурядний adj:m:v_zna:rinanim, складносурядний adj:m:v_kly | складносурядний 217435 складносуря́дний | ok складносуря́дний | 4,103 / — | складносурядний — | clear | recorded |
| сорока | key | 6 · сорок numr:p:v_rod, сорок numr:p:v_dav, сорок numr:p:v_zna, сорок numr:p:v_oru, сорок numr:p:v_mis, сорока noun:anim:f:v_naz | сорок 221678 сорока́, 221679 со́рока • сорока 221680 Соро́ка, 221681 Соро́ка, 221682 соро́ка, 221683 соро́ка | ambiguous сорока́ соро́ка | 68,105 / 105 | сорок A1#1043 • сорока B1#1042 | clear | choice <!-- VERIFY --> |
| спеціальний | key | 3 · спеціальний adj:m:v_naz, спеціальний adj:m:v_zna:rinanim, спеціальний adj:m:v_kly | спеціальний 222645 спеціа́льний | ok спеціа́льний | 26,103 / 62 | спеціальний A2#1008 | clear | recorded |
| сповільнювати | key | 1 · сповільнювати verb:imperf:inf | сповільнювати 223481 спові́льнювати | ok спові́льнювати | 4,26,118 / — | сповільнювати — | clear | recorded |
| споживчий | key | 3 · споживчий adj:m:v_naz, споживчий adj:m:v_zna:rinanim, споживчий adj:m:v_kly | споживчий 223598 спожи́вчий | ok спожи́вчий | 103 / — | споживчий — | clear | recorded |
| сполучник | key | 2 · сполучник noun:inanim:m:v_naz, сполучник noun:inanim:m:v_zna | сполучник 223726 сполу́чник | ok сполу́чник | 68 / 40,43,61,158 | сполучник B1#977 | clear | recorded |
| спонукальний | key | 3 · спонукальний adj:m:v_naz, спонукальний adj:m:v_zna:rinanim, спонукальний adj:m:v_kly | спонукальний 223792 спонука́льний | ok спонука́льний | 26,103 / — | спонукальний — | clear | recorded |
| споруда | key | 1 · споруда noun:inanim:f:v_naz | споруда 223929 спору́да | ok спору́да | 68 / — | споруда B1#970 | clear | recorded |
| спорудити | key | 1 · спорудити verb:perf:inf | спорудити 223941 споруди́ти | ok споруди́ти | 118 / — | спорудити — | clear | recorded |
| справа | key | 2 · справа adv, справа noun:inanim:f:v_naz | справа 224054 спра́ва, 224055 спра́ва | ok спра́ва | 41,68 / — | справа A2#966,A2#967 | clear | recorded |
| спростити | key | 1 · спростити verb:perf:inf | спростити 224274 спрости́ти | ok спрости́ти | 118 / — | спростити — | clear | recorded |
| спрощений | key | 3 · спрощений adj:m:v_naz:adjp:pasv:perf, спрощений adj:m:v_zna:rinanim:adjp:pasv:perf, спрощений adj:m:v_kly:adjp:pasv:perf | спрощений 224296 спро́щений | ok спро́щений | 103 / — | спрощений — | clear | recorded |
| стандартний | key | 3 · стандартний adj:m:v_naz:compb, стандартний adj:m:v_zna:rinanim:compb, стандартний adj:m:v_kly:compb | стандартний 224874 станда́ртний | ok станда́ртний | 103 / — | стандартний B1#944 | clear | recorded |
| стати | key | 1 · стати verb:perf:inf | стати 225377 ста́ти | ok ста́ти | 118 / 11,158 | стати A1#930 | clear | recorded |
| стверджувальний | key | 3 · стверджувальний adj:m:v_naz, стверджувальний adj:m:v_zna:rinanim, стверджувальний adj:m:v_kly | стверджувальний 225491 стве́рджувальний | ok стве́рджувальний | 26,103 / — | стверджувальний B2#922 | clear | recorded |
| стислий | key | 3 · стислий adj:m:v_naz:compb, стислий adj:m:v_zna:rinanim:compb, стислий adj:m:v_kly:compb | стислий 226246 сти́слий | ok сти́слий | 103 / — | стислий — | clear | recorded |
| столовий | key | 3 · столовий adj:m:v_naz, столовий adj:m:v_zna:rinanim, столовий adj:m:v_kly | столовий 226616 столо́вий | ok столо́вий | 103 / — | столовий B1#896 | clear | recorded |
| стосуватися | key | 1 · стосуватися verb:rev:imperf:inf | стосуватися 226865 стосува́тися | ok стосува́тися | 4,118 / — | стосуватися — | clear | recorded |
| стравити | key | 1 · стравити verb:perf:inf:xp1 | стравити 226948 страви́ти | ok страви́ти | 118 / — | стравити — | clear | recorded |
| структура | key | 1 · структура noun:inanim:f:v_naz | структура 227762 структу́ра | ok структу́ра | 68 / — | структура B1#868 | clear | recorded |
| ступінь | key | 4 · ступінь noun:inanim:m:v_naz:xp1, ступінь noun:inanim:m:v_zna:xp1, ступінь noun:inanim:m:v_naz:xp2, ступінь noun:inanim:m:v_zna:xp2 | ступінь 228106 сту́пінь, 228107 сту́пінь | ok сту́пінь | 26,68 / 35,104,158 | ступінь B1#855 | clear | recorded |
| сумець | key | 1 · сумець noun:anim:m:v_naz | сумець 228995 Суме́ць | ok суме́ць | 26,68 / — | сумець — | clear | recorded |
| супроводжуваний | key | 3 · супроводжуваний adj:m:v_naz:adjp:pasv:imperf, супроводжуваний adj:m:v_zna:rinanim:adjp:pasv:imperf, супроводжуваний adj:m:v_kly:adjp:pasv:imperf | супроводжуваний 229389 супрово́джуваний | ok супрово́джуваний | 103 / — | супроводжуваний — | clear | recorded |
| супроводжувати | key | 1 · супроводжувати verb:imperf:inf | супроводжувати 229391 супрово́джувати | ok супрово́джувати | 118 / — | супроводжувати — | clear | recorded |
| сусіда | key | 4 · сусід noun:anim:m:v_rod, сусід noun:anim:m:v_zna, сусіда noun:anim:m:v_naz, сусіда noun:anim:f:v_naz | сусід 229566 сусі́да • сусіда 229567 сусі́да | ok сусі́да | 68 / — | сусід A1#828 • сусіда — | clear | recorded |
| сформульований | key | 3 · сформульований adj:m:v_naz:adjp:pasv:perf, сформульований adj:m:v_zna:rinanim:adjp:pasv:perf, сформульований adj:m:v_kly:adjp:pasv:perf | сформульований 230141 сформульо́ваний | ok сформульо́ваний | 26,103 / 119 | сформульований — | clear | recorded |
| сікти | key | 1 · сікти verb:imperf:inf | сікти 216128 сі́кти | ok сі́кти | 118 / — | сікти — | clear | recorded |
| сісти | key | 1 · сісти verb:perf:inf | сісти 216603 сі́сти | ok сі́сти | 118 / 158 | сісти A2#1174 | clear | recorded |
| січна | key | 4 · січна noun:inanim:f:v_naz, січна noun:inanim:f:v_kly, січний adj:f:v_naz, січний adj:f:v_kly | січна 216653 січна́ • січний 216657 січна́, 216658 січна́ | ok січна́ | 68,103 / — | січна — • січний — | clear | recorded |
| січний | key | 3 · січний adj:m:v_naz, січний adj:m:v_zna:rinanim, січний adj:m:v_kly | січний 216657 січни́й, 216658 січни́й | ok січни́й | 103 / — | січний — | clear | recorded |
| такса | key | 2 · такса noun:anim:f:v_naz, такса noun:inanim:f:v_naz | такса 230991 та́кса, 230992 та́кса | ok та́кса | 68 / — | такса — | clear | recorded |
| татів | key | 5 · татів adj:m:v_naz, татів adj:m:v_zna:rinanim, татів adj:m:v_kly, тато noun:anim:p:v_rod, тато noun:anim:p:v_zna | татів 231838 та́тів • тато 231843 no form | ok та́тів | 68,103 / 89 | татів — • тато A1#747 | clear | recorded |
| твердити | key | 2 · твердити verb:imperf:inf:xp1, твердити verb:imperf:inf:xp2 | твердити 232033 тве́рдити, 232034 тверди́ти | ambiguous тве́рдити тверди́ти | 118 / — | твердити — | clear | choice <!-- VERIFY --> |
| твердь | key | 3 · твердити verb:imperf:impr:s:2:xp1, твердь noun:inanim:f:v_naz, твердь noun:inanim:f:v_zna | твердити 232033 твердь, 232034 no form • твердь 232085 твердь | invalid_input | 26,68,116 / — | твердити — • твердь — | clear | recorded |
| тематика | key | 1 · тематика noun:inanim:f:v_naz | тематика 232845 тема́тика | ok тема́тика | 68 / — | тематика — | clear | recorded |
| теперішній | key | 5 · теперішній adj:m:v_naz, теперішній adj:m:v_zna:rinanim, теперішній adj:m:v_kly, теперішній adj:f:v_dav, теперішній adj:f:v_mis | теперішній 233161 тепе́рішній | ok тепе́рішній | 103 / 102,115,116,158 | теперішній A2#692 | clear | recorded |
| терти | key | 1 · терти verb:imperf:inf | терти 233995 те́рти | ok те́рти | 118 / — | терти — | clear | recorded |
| типовий | key | 3 · типовий adj:m:v_naz:compb, типовий adj:m:v_zna:rinanim:compb, типовий adj:m:v_kly:compb | типовий 234563 типо́вий, 234564 типови́й | ambiguous типо́вий типови́й | 103 / 33 | типовий A2#665 | clear | choice <!-- VERIFY --> |
| товар | key | 2 · товар noun:inanim:m:v_naz, товар noun:inanim:m:v_zna | товар 235320 това́р, 235321 това́р | ok това́р | 68 / 161,163 | товар B1#643 | clear | recorded |
| том | key | 2 · том noun:inanim:m:v_naz, том noun:inanim:m:v_zna | том 235775 Том, 235776 том | invalid_input | 68 / 9,62 | том B1#632 | clear | recorded |
| травний | key | 3 · травний adj:m:v_naz, травний adj:m:v_zna:rinanim, травний adj:m:v_kly | травний 236808 травни́й | ok травни́й | 103 / — | травний — | clear | recorded |
| традиція | key | 1 · традиція noun:inanim:f:v_naz | традиція 236869 тради́ція | ok тради́ція | 4,68 / — | традиція A1#600 | clear | recorded |
| туристичний | key | 3 · туристичний adj:m:v_naz:compb, туристичний adj:m:v_zna:rinanim:compb, туристичний adj:m:v_kly:compb | туристичний 239542 туристи́чний | ok туристи́чний | 103 / — | туристичний A2#543 | clear | recorded |
| узяти | key | 1 · узяти verb:perf:inf | узяти 241624 узя́ти | ok узя́ти | 4,118 / 117 | узяти — | clear | recorded |
| умова | key | 1 · умова noun:inanim:f:v_naz | умова 242762 умо́ва | ok умо́ва | 68 / 23 | умова B1#518 | clear | recorded |
| уміння | key | 7 · уміння noun:inanim:n:v_naz, уміння noun:inanim:n:v_rod, уміння noun:inanim:n:v_zna, уміння noun:inanim:n:v_kly, уміння noun:inanim:p:v_naz, уміння noun:inanim:p:v_zna, уміння noun:inanim:p:v_kly | уміння 242710 умі́ння | ok умі́ння | 4,68 / 66,82,88 | уміння — | clear | recorded |
| урка | key | 1 · урка noun:anim:m:v_naz:slang | урка 244050 у́рка | ok у́рка | 68 / — | урка — | clear | recorded |
| усний | key | 3 · усний adj:m:v_naz, усний adj:m:v_zna:rinanim, усний adj:m:v_kly | усний 244667 у́сний | ok у́сний | 103 / — | усний B1#502 | clear | recorded |
| учення | key | 7 · учення noun:inanim:n:v_naz, учення noun:inanim:n:v_rod, учення noun:inanim:n:v_zna, учення noun:inanim:n:v_kly, учення noun:inanim:p:v_naz, учення noun:inanim:p:v_zna, учення noun:inanim:p:v_kly | учення 245787 уче́ння | ok уче́ння | 4,68 / — | учення — | clear | recorded |
| учителів | key | 5 · учителів adj:m:v_naz, учителів adj:m:v_zna:rinanim, учителів adj:m:v_kly, учитель noun:anim:p:v_rod, учитель noun:anim:p:v_zna | учителів 245812 учи́телів • учитель 245813 учителі́в | ambiguous учи́телів учителі́в | 68,103 / — | учителів — • учитель — | clear | choice <!-- VERIFY --> |
| фемінітивний | key | 3 · фемінітивний adj:m:v_naz, фемінітивний adj:m:v_zna:rinanim, фемінітивний adj:m:v_kly | фемінітивний 247097 фемініти́вний | ok фемініти́вний | 103 / — | фемінітивний — | clear | recorded |
| форма | key | 1 · форма noun:inanim:f:v_naz | форма 248826 фо́рма | ok фо́рма | 68 / 9,38,105,115 | форма A1#423 | clear | recorded |
| формула | key | 1 · формула noun:inanim:f:v_naz | формула 248905 фо́рмула | ok фо́рмула | 68 / 121,161 | формула B1#419 | clear | recorded |
| фрагмент | key | 2 · фрагмент noun:inanim:m:v_naz, фрагмент noun:inanim:m:v_zna | фрагмент 249420 фрагме́нт | ok фрагме́нт | 5,68 / — | фрагмент — | clear | recorded |
| фраза | key | 1 · фраза noun:inanim:f:v_naz | фраза 249430 фра́за | ok фра́за | 68 / — | фраза A1#406 | clear | recorded |
| фрукт | key | 2 · фрукт noun:inanim:m:v_naz, фрукт noun:inanim:m:v_zna | фрукт 249755 фрукт | invalid_input | 68 / — | фрукт A1#403 | clear | recorded |
| функційний | key | 3 · функційний adj:m:v_naz, функційний adj:m:v_zna:rinanim, функційний adj:m:v_kly | функційний 249933 функці́йний | ok функці́йний | 103 / — | функційний — | clear | recorded |
| характерний | key | 3 · характерний adj:m:v_naz:compb, характерний adj:m:v_zna:rinanim:compb, характерний adj:m:v_kly:compb | характерний 250600 хара́ктерний, 250601 характе́рний | ambiguous хара́ктерний характе́рний | 103 / — | характерний B1#386 | clear | choice <!-- VERIFY --> |
| хворобливий | key | 3 · хворобливий adj:m:v_naz:compb, хворобливий adj:m:v_zna:rinanim:compb, хворобливий adj:m:v_kly:compb | хворобливий 251131 хворобли́вий | ok хворобли́вий | 103 / — | хворобливий — | clear | recorded |
| хороший | key | 3 · хороший adj:m:v_naz:compb, хороший adj:m:v_zna:rinanim:compb, хороший adj:m:v_kly:compb | хороший 253118 хоро́ший | ok хоро́ший | 103 / — | хороший A2#327 | clear | recorded |
| хтіти | key | 1 · хтіти verb:imperf:inf | хтіти 253992 хті́ти | ok хті́ти | 118 / — | хтіти — | clear | recorded |
| цінник | key | 2 · цінник noun:inanim:m:v_naz, цінник noun:inanim:m:v_zna | цінник 255830 цінни́к | ok цінни́к | 68 / — | цінник — | clear | recorded |
| часовий | key | 3 · часовий adj:m:v_naz, часовий adj:m:v_zna:rinanim, часовий adj:m:v_kly | часовий 256800 часови́й | ok часови́й | 103 / — | часовий B1#250 | clear | recorded |
| частковий | key | 3 · частковий adj:m:v_naz, частковий adj:m:v_zna:rinanim, частковий adj:m:v_kly | частковий 256848 частко́вий, 256849 часткови́й | ambiguous частко́вий часткови́й | 103 / — | частковий — | clear | choice <!-- VERIFY --> |
| чека | key | 2 · чек noun:inanim:m:v_rod, чека noun:inanim:f:v_naz | чек 257071 че́ка, 257072 че́ка, 257073 no form • чека 257074 чека́, 257075 чека́ | ambiguous че́ка чека́ → чек Case=Gen,Gender=Masc,Number=Sing,upos=NOUN ok че́ка | 68 / — | чек A2#241 • чека — | clear | choice <!-- VERIFY --> |
| чийсь | key | 2 · чийсь adj:m:v_naz:pron:ind, чийсь adj:m:v_zna:rinanim:pron:ind | чийсь 258284 чийсь | invalid_input | 26,39 / 114 | чийсь — | clear | recorded |
| числовий | key | 3 · числовий adj:m:v_naz, числовий adj:m:v_zna:rinanim, числовий adj:m:v_kly | числовий 258523 числови́й | ok числови́й | 103 / — | числовий — | clear | recorded |
| чіткий | key | 3 · чіткий adj:m:v_naz:compb, чіткий adj:m:v_zna:rinanim:compb, чіткий adj:m:v_kly:compb | чіткий 258749 чітки́й | ok чітки́й | 103 / — | чіткий — | clear | recorded |
| щоденний | key | 3 · щоденний adj:m:v_naz, щоденний adj:m:v_zna:rinanim, щоденний adj:m:v_kly | щоденний 266094 щоде́нний | ok щоде́нний | 103 / — | щоденний B1#72 | clear | recorded |
| щодення | key | 4 · щодення noun:inanim:n:v_naz, щодення noun:inanim:n:v_rod, щодення noun:inanim:n:v_zna, щодення noun:inanim:n:v_kly | щодення 266099 щоде́ння | ok щоде́ння | 4,68 / — | щодення — | clear | recorded |
| ідеальний | key | 3 · ідеальний adj:m:v_naz:compb, ідеальний adj:m:v_zna:rinanim:compb, ідеальний adj:m:v_kly:compb | ідеальний 89113 ідеа́льний | ok ідеа́льний | 26,103 / — | ідеальний A2#4015 | clear | recorded |
| ізольований | key | 6 · ізольований adj:m:v_naz:adjp:pasv:imperf, ізольований adj:m:v_zna:rinanim:adjp:pasv:imperf, ізольований adj:m:v_kly:adjp:pasv:imperf, ізольований adj:m:v_naz:adjp:pasv:perf:compb, ізольований adj:m:v_zna:rinanim:adjp:pasv:perf:compb, ізольований adj:m:v_kly:adjp:pasv:perf:compb | ізольований 89350 ізольо́ваний | ok ізольо́ваний | 26,103 / — | ізольований — | clear | recorded |
| ілюстрація | key | 1 · ілюстрація noun:inanim:f:v_naz | ілюстрація 89616 ілюстра́ція | ok ілюстра́ція | 4,68 / 62 | ілюстрація — | clear | recorded |
| іменний | key | 3 · іменний adj:m:v_naz, іменний adj:m:v_zna:rinanim, іменний adj:m:v_kly | іменний 89656 іменни́й | ok іменни́й | 103 / — | іменний — | clear | recorded |
| інтер'єр | key | 4 · інтер'єр noun:inanim:m:v_naz:xp1, інтер'єр noun:inanim:m:v_zna:xp1, інтер'єр noun:inanim:m:v_naz:xp2, інтер'єр noun:inanim:m:v_zna:xp2 | інтер'єр 90571 інтер'є́р, 90572 інтер'є́р | ok інтер'є́р | 4,7,68 / — | інтер'єр — | clear | recorded |
| інтернаціональний | key | 3 · інтернаціональний adj:m:v_naz:compb, інтернаціональний adj:m:v_zna:rinanim:compb, інтернаціональний adj:m:v_kly:compb | інтернаціональний 90615 інтернаціона́льний | ok інтернаціона́льний | 26,103 / 129 | інтернаціональний C1#3968 | clear | recorded |
| інформаційний | key | 3 · інформаційний adj:m:v_naz:compb, інформаційний adj:m:v_zna:rinanim:compb, інформаційний adj:m:v_kly:compb | інформаційний 90835 інформаці́йний | ok інформаці́йний | 103 / — | інформаційний — | clear | recorded |
| інший | key | 2 · інший adj:m:v_naz:pron:def, інший adj:m:v_zna:rinanim:pron:def | інший 90872 і́нший | ok і́нший | 39 / 29,153,158,161 | інший A2#3955 | clear | recorded |
| інші | key | 4 · інший adj:p:v_naz:pron:def, інший adj:p:v_zna:rinanim:pron:def, інші noun:anim:p:v_naz:ns:pron:def, інші noun:anim:p:v_kly:ns:pron:def | інший 90872 і́нші • інші not_found | ok і́нші | 39 / 19,25,27,46 | інший A2#3955 • інші — | clear | recorded |
| Ірин | key | 5 · Ірин adj:m:v_naz, Ірин adj:m:v_zna:rinanim, Ірин adj:m:v_kly, Ірина noun:anim:p:v_rod:prop:fname, Ірина noun:anim:p:v_zna:prop:fname | Ірин 1318 Ірин • Ірина 1319 Іри́н | ok Іри́н | 49,68,103 / — | Ірин — • Ірина — | clear | recorded |
| їда | key | 1 · їда noun:inanim:f:v_naz | їда 91356 їда́ | ok їда́ | 3,68 / — | їда — | clear | recorded |

## Spelling location key

All 168 numbered requests returned a section. Each pair below gives the official section and page range from its locator.

§1 pp. 11 · §2 pp. 11 · §3 pp. 12 · §4 pp. 12 · §5 pp. 12 · §6 pp. 12–13 · §7 pp. 13–14 · §8 pp. 14 · §9 pp. 14–18 · §10 pp. 18–19 · §11 pp. 19–20 · §12 pp. 21 · §13 pp. 21 · §14 pp. 21–22 · §15 pp. 22 · §16 pp. 22 · §17 pp. 22 · §18 pp. 22–23 · §19 pp. 23 · §20 pp. 24 · §21 pp. 24 · §22 pp. 24–25 · §23 pp. 25–28 · §24 pp. 28–29 · §25 pp. 29–31 · §26 pp. 31–32 · §27 pp. 32–33 · §28 pp. 33–34 · §29 pp. 34–35 · §30 pp. 36–37 · §31 pp. 37–38 · §32 pp. 39–42 · §33 pp. 42–45 · §34 pp. 45–46 · §35 pp. 46–51 · §36 pp. 51–54 · §37 pp. 54–55 · §38 pp. 55 · §39 pp. 55–56 · §40 pp. 56–60 · §41 pp. 60–65 · §42 pp. 65 · §43 pp. 65–66 · §44 pp. 66–70 · §45 pp. 70–71 · §46 pp. 71–72 · §47 pp. 72–73 · §48 pp. 73–74 · §49 pp. 74–77 · §50 pp. 77–80 · §51 pp. 80 · §52 pp. 81 · §53 pp. 81–83 · §54 pp. 83–86 · §55 pp. 86–87 · §56 pp. 87 · §57 pp. 88 · §58 pp. 88–89 · §59 pp. 89 · §60 pp. 89–90 · §61 pp. 90–91 · §62 pp. 91–93 · §63 pp. 93–95 · §64 pp. 95 · §65 pp. 95 · §66 pp. 96–97 · §67 pp. 97–100 · §68 pp. 100–107 · §69 pp. 107–108 · §70 pp. 108 · §71 pp. 108 · §72 pp. 108 · §73 pp. 108–109 · §74 pp. 109 · §75 pp. 109 · §76 pp. 110 · §77 pp. 111 · §78 pp. 111 · §79 pp. 111–112 · §80 pp. 112 · §81 pp. 112 · §82 pp. 112–118 · §83 pp. 118–119 · §84 pp. 119–120 · §85 pp. 120–121 · §86 pp. 121–123 · §87 pp. 123–124 · §88 pp. 124–125 · §89 pp. 125–126 · §90 pp. 126 · §91 pp. 126–127 · §92 pp. 127 · §93 pp. 127–128 · §94 pp. 128 · §95 pp. 128–129 · §96 pp. 129 · §97 pp. 130 · §98 pp. 130–131 · §99 pp. 131 · §100 pp. 132–133 · §101 pp. 133–134 · §102 pp. 134 · §103 pp. 135–136 · §104 pp. 136–137 · §105 pp. 137–139 · §106 pp. 139–140 · §107 pp. 140 · §108 pp. 141 · §109 pp. 141 · §110 pp. 142 · §111 pp. 142 · §112 pp. 143 · §113 pp. 143–144 · §114 pp. 144–145 · §115 pp. 145–151 · §116 pp. 151–153 · §117 pp. 153 · §118 pp. 153 · §119 pp. 153–154 · §120 pp. 154 · §121 pp. 155 · §122 pp. 155–156 · §123 pp. 156 · §124 pp. 156–157 · §125 pp. 157 · §126 pp. 157 · §127 pp. 157 · §128 pp. 157–158 · §129 pp. 159–161 · §130 pp. 161–162 · §131 pp. 162 · §132 pp. 162 · §133 pp. 162 · §134 pp. 162–163 · §135 pp. 163 · §136 pp. 163 · §137 pp. 163 · §138 pp. 164 · §139 pp. 164 · §140 pp. 164–166 · §141 pp. 167 · §142 pp. 167–170 · §143 pp. 170–174 · §144 pp. 175–179 · §145 pp. 179 · §146 pp. 179–182 · §147 pp. 182–183 · §148 pp. 183 · §149 pp. 183–186 · §150 pp. 186–187 · §151 pp. 187–188 · §152 pp. 188–190 · §153 pp. 190–192 · §154 pp. 192–196 · §155 pp. 197–199 · §156 pp. 199–201 · §157 pp. 201–203 · §158 pp. 203–226 · §159 pp. 226–228 · §160 pp. 228–230 · §161 pp. 230–241 · §162 pp. 241–242 · §163 pp. 243–246 · §164 pp. 246–248 · §165 pp. 248–249 · §166 pp. 249 · §167 pp. 249–254 · §168 pp. 255–256
