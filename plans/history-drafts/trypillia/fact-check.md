# Fact check · E01

This is an editorial record for [the Ukrainian draft](draft.md). The [source key](sources.md) follows the numbers printed beside the text. Gemini 4 Neon High checked the factual sentences independently of the writer and the dossier researcher. These checks are distinct from the reader responses and from PR review.

## Second edit

Draft SHA-256 `64eda721cbfd3ccd405a2d862a3486c671d12d710f4672df2c2d9798501459c6`. This is the second editor's own check (Claude Opus 5.6). It is not an independent review. The independent Ukrainian review came afterwards. Its findings are answered at the end of [changes.md](changes.md), and the checksum is that of the text after the answers.

| What | Result |
| --- | --- |
| Quotations | Every quotation from a named speaker or book was compared with the saved text of its record. All match. The scan of the 2007 book misreads one letter in the sentence about the small pot, and the lesson prints the correct word. One quotation of Dudkin and Videiko is divided by the words that name them. |
| Notes and links | 54 notes in order. Every reference key is used, and every word link opens a card. |
| Printed pages of vol. 1 | A PDF page is the printed page plus 2. Three locators were one page off in a working copy and were corrected. |
| Barley | Vol. 1, pp. 177–179, excludes it from the crops. The first text had it as a crop. Corrected. |
| Varna | The Smithsonian article does not call the gold the oldest. The timeline speaks only of graves with gold ornaments. |
| Word forms | About 1,780 forms were looked up in VESUM. The misses are proper names, abbreviations and compounds whose parts VESUM has. |
| Stress | ULIF confirms every headword. *Радіовуглець* and two word pairs follow their parts. |
| Page | At 390 and 1440 px: 12 of 12 pictures load, no sideways scroll, no overlap or cut text, 32 of 32 word links open a card inside the window, 12 of 12 stops answer, scrolling picks stops 1 to 12 in order, no map labels collide, no request leaves the page. |

### Where the evidence is thin

- Whether the living room of the 1984 house was upstairs. The lesson gives both readings.
- Whether the skull pit records a feast, and whether the dark rows in the painting are the older settlement on the plan. The first is the excavators' suggestion. The second is our comparison of two pictures, and notes 12 and 51 now say so.
- Where Zinkovskyi burnt his model in 1976. The source names two places for his tests of the 1970s.

The four rounds below checked Astra's first version. Their passage numbers belong to that version and its source list, both at commit `2d0a71ded95`.

## Round 1

Draft SHA-256 `6756c4268e3708231020c598fc9cd5ac29c9f55ac86dd3451c866a27dd712b80`. The checker inspected all 26 numbered passages, the headings, four images and their captions, three timeline entries, the table, three glossary items and three closing questions. It opened the 17 cited records A–Q and four image links, consulted the Sources book scans by chunk and checked the two long PDFs by page. It confirmed the quotations in 2 and 23, the archaeological name in 8 and the reserve name in 24. It requested corrections.

| Passage | Sentence-level result and action |
| --- | --- |
| 1–2 | A and B support the setting, date, survey and tentative wording about 1,575 anomalies. The evening is explicitly imaginary. |
| 3–4 | A and B support the soil contrast, ploughing, dates and survey. Added U for the instrument. |
| 5–6 | F figs. 1–2 support the neighbouring sites and rows. The coordinate error in the original caption was not transcribed. Expanded both credits. |
| 7 | E supports both phases of the work. The original page range stopped before fig. 7. Corrected to pp. 12, 14–15. D supports the name. |
| 8 and timeline | D, L and G support the range and the chronology. The revised text links H fig. 2 for the international name, S for the memorial and R for the much later Kyivan Rus’ comparison. |
| 9–12 | B and G support the revised count and the three population estimates. The example is hypothetical. The revision distinguishes the assumption of five residents, the modeled overlap of houses and the full plan. The graph now links to printed p. 354, PDF p. 356. |
| 13 | D uses *proto-city*. H compares seasonal and permanent occupation at Nebelivka. No population from that site is assigned to Maidanetske. |
| 14–17 | F supports the foods and the isotope results. Plants occur in the text before table 1. Fixed that locator, removed a duplicated pronoun, added T and kept arrangements between families hypothetical. |
| 18–19 | I records seven kilns but does not individually caption the pictured kiln’s site. Added the published Taljanky east view and figure list, separated the lower channels from the firing chamber and aligned the kiln wording with the neuter glossary headword. |
| 20–21 | J, image 07, supports the place and find year. Revised the shape description because the view does not establish closed bottoms. Added D for the pottery techniques. |
| 22–23 | C pp. 323–324 support the compilation and inversion of motifs. J after image 05 rejects the identification it quotes. E and D document the modern naming context. |
| 24–26 | I supports the replica houses. The museum introduction is on C p. 41, but its model and student builders are on p. 42, Sources `9eb0a759_c0075`. Corrected the notes, dossier and source key. The closing evening is a thought experiment. |
| Glossary and discussion | ULIF entries 228475, 154782 and 54436 support the three printed stresses. Labelled the linked copies as mirrors. The three discussion prompts make no additional historical assertions. |

## Round 2

Draft SHA-256 `a1071d92243fbbb64282e8f1d7ae106d5db969683aaba7dacc0ca25315b95fd4`. Neon compared both versions, the source extracts and four original images, checked the book passage on the model again and obtained 27 of 28 linked records. This was also the version sent to both [readers](readers.md).

| Passages | Check and action |
| --- | --- |
| 1–6 | The recollection, cautious quotation, photographs, magnetic survey, map and site plan held up. The revision now explains why fired clay can be detected and translates the main plan symbols in the caption. |
| 7–8 and timeline | E opened at printed p. 14. Narrowed the locator to pp. 14–15. Specified H fig. 2 to distinguish the map of the wider complex from the regional map on the page. All four timeline entries were supported. |
| 9–13 | The checker confirmed the estimates and their assumptions. After the readers’ responses, added the survey breakdown, one column derived from the three estimates and a comparison with the full plan. |
| 14–17 | F supports open pasture. The previous word for meadows risked suggesting river floodplains. Changed the term and added table 3 to the figure reference for the two groups. |
| 18–19 | The proposed east-view page returned HTTP 403. The book preview showed a figure list only. Neither established a match with the plate on the exhibition page, which credits multiple archives. Dropped both comparison links and the site attribution from the image and alt text. The seven excavated kilns remain a separate claim from I. |
| 20–21 | The image, caption and material description were supported. Added a comparison record for the name and hypotheses about use. |
| 22–23 | C establishes that the compiler gathered images from separate vessels, inverting or mirroring some. Replaced an inference about choosing their order with the documented actions. The interview quotation and its critical context held up. |
| 24–26, glossary and questions | The archive and book support the replicas, model and builders. The three definitions, stresses and prompts checked out. Added a fourth definition and the plural of the opening word. |

The letters V and W now refer to the open survey monograph and a museum catalogue entry. The first two rounds used earlier versions of the reference list.

## Round 3

Draft SHA-256 `0961b1c6c0aeadf136c1236a5a0e20398a3d2868e759964609bedd4fb23334bd`. Neon compared the complete revision with round 2. All 29 linked records returned HTTP 200. It checked the text sentence by sentence, including headings, captions, alt text, timeline, table, glossary and questions. It found no unsupported assertions or quotation errors. The label of the dating reference in 23 still described the name of the culture.

| Passages | Evidence and revision |
| --- | --- |
| 1–8 and timeline | A describes the rolls as the plan itself and the iron-bearing minerals in fired clay. Made both points more precise. E opens at printed p. 14. H fig. 2 and the memorial reference were confirmed. |
| 9–13 | V, table 7, separates the 2,254 observed buildings from the 545 and 133 estimates. Removed the restriction to soil erosion because the eastern losses include a reservoir. The revised text gives the sum, 2,932. The table header now asks how long a house lasted. |
| 12, table | G p. 351 gives population estimates. The caption of X fig. 43 mentions houses, but the plotted series are labelled in persons. The text and the axis support using 3,580, 7,200 and 10,750 people. Dividing by five yields 716, 1,440 and 2,150 houses. |
| 14–19 | F supports the isotope explanation and the different grazing interpretations. The seven kilns come from the exhibition text. The photograph makes no site claim. |
| 20–23 | J supports the identity of the pictured object and the exact words in 23. W describes several possible ritual uses for a comparable object. Clarified the uncertainty and followed W to its canonical address. Changed the D label in 23 to identify the chronology. C supports the revised description of the compilation. |
| 24–26, glossary and prompts | C, I and K support the museum account. The five stressed forms and all four senses checked out. Specified that the organic remains decay. The questions add no factual claims. |

## Round 4

Draft SHA-256 `fdb5823d379d0b9b2c5e0e87affc95b3aed6221e910968f6abf5e61c9d12ac21`. Neon compared the two files, found 124 lines unchanged and checked all nine changed lines against the records. The other sentences retain the round 3 checks.

| Draft lines | Result |
| --- | --- |
| 3, 11 | A §§1.1 and 1.3 confirm the plan on rolls of paper and iron-bearing minerals in the clay. |
| 36, 42, 48 | V pp. 61 and 64 and G p. 351 support 2,932 buildings. G and X confirm the three house lifetimes. The central estimate gives 1,440 ÷ 2,932, about 49%. |
| 74, 131 | W’s canonical page confirms several possible ritual uses. J image 07 remains the record of the pictured find. |
| 80 | D gives the dates. R supplies the ninth-century comparison. The label now matches the evidence. |
| 93 | Y and ULIF 156652 support the revised definition and the accent. |

The checker found all nine changes supported and identified no remaining factual correction.
