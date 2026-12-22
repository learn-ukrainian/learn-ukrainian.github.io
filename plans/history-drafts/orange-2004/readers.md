# Друга позначка · Reading record

## First reading

The two readers received the same text in separate runs. Markdown SHA-256 `64a418ea07af803d3c80c50a72058f6ee99fd8f9b586be40fd77ab36fcea6478`. Standalone page SHA-256 `09ac5dc46f35732401172c1bf594234a73f81bb0985775568b6e544d40f4557f`.

- **gemini-4-neon-high, Ukrainian Tutor.** Read the Markdown and HTML, both full-page captures (390 × 11,165 and 1440 × 9,673), enlarged portions and both map details. Used Sources for forms, register, spelling, meaning and stress. This reader assessed link labels and placement. Live link verification belongs to the [factual review](fact-check.md).
- **claude-opus-5-6, second reader.** The first attempt could not open the files and yielded no reading. The next run received the browser’s full visible text and the page markup with source URLs in place of embedded image bytes. It reviewed the narrative, references and language. It did not inspect the photographs or screenshots. Only the Tutor’s reading counts as independent visual inspection.

| Where | Reader finding | Revision |
| --- | --- | --- |
| Notes 1–5 | Both readers caught the comma before the subject at precinct 17. The Tutor wanted to know why people gathered before the official result. | Removed the comma and repetition, named the candidates’ roles, and separated preliminary counts, the allegation of fraud and the CEC announcement. |
| Notes 6–9 | The academy reference was distant. One camp disappeared from view. The small fundraising notice was hard to read among the cartoons. | Repeated the academy’s name and described an evening in each camp. The text gives the first two lines of the notice and identifies the larger images around it. The standalone page embeds the archive photo. Markdown links to the original page and transcribes the lines for readers without an image viewer. |
| Notes 10–12 | Two spellings seemed to mean two cities. The congress and the voices in the square were easy to confuse. Labels touched the map outline or leader lines. | Paired both names in the narrative, identified the delegates and left the response of both camps open. Repositioned labels and leader lines, retained the full border and added a text key. |
| Notes 13–16 | The fifth request seemed to be the entire complaint. Two resolutions appeared without explanation. | Named both resolutions before the ruling and compared the requested and actual remedies. The CEC’s scheduling decision now has its own date and citation. |
| Notes 17–18 | Both readers needed the former appointment rule and the reason the bills appeared together. Opus independently caught the commencement ambiguity. | Set out the negotiated package, replacement of the CEC, old appointment rule, coalition or majority faction, presidential submission, parliamentary appointment and delayed commencement. |
| Notes 19–23 | The image description omitted the crowd. The December result referred to an invisible table. Kharkiv totals used unequal units. The jump to 2010 was abrupt. | Described the crowd, brought the witness back at the repeat vote, returned to the altered ballot, paired both percentages with vote counts and followed the losing candidate into the next election. |
| Notes 24–25 and calendar | The closing memory needed scale. The calendar followed two later anniversaries. | Gave the approximate size of the reunion, specified 2004 in the calendar and linked the additional 4 December entry. Kept the museum’s punctuation in its exhibition title. |
| Glossary and questions | Both readers wanted the expression of will in context. The Tutor saw displaced accents. The first question was overloaded. | Added the court’s exact phrase, changed the glossary font, consolidated dictionary attribution, put each excerpt on its own line and shortened the first and last prompts. |

Each paragraph retains its evidence note. Shorter labels reduce interruptions. The observer report and archive links preserve page references. The constitutional texts link to readable reproductions, with edition and article numbers in the source register.

## Final reading and browser checks

The Ukrainian Tutor reader (gemini-4-neon-high) read the revised text and inspected the 390 × 11,746 and 1440 × 10,316 captures in seven strips each, plus both glossary details and the phone map. The reader could follow the return to the ballot, the two myths and the prompts. The photos displayed at both widths. All four map labels were legible. I retained the long city name at full size for phone readers.

| Reader’s observation | Disposition in the final page |
| --- | --- |
| Vote counts split between lines. A percentage sign and a page number were stranded. | Used nonbreaking spaces in numbers, percentages, page and document labels. Kept short page ranges together in the preview. Measured each group in the browser. |
| The archival photograph was visible only in the preview. | Made the reference in the story explicitly point to the photograph on p. 13. The Markdown links to the museum PDF. The self-contained HTML also shows the original photograph at that point. The excerpt is deliberately limited to the opening words. |
| The dash introduced a direct quotation after a reporting verb. | Integrated the quotation into the sentence. Its wording and link to the court record are unchanged. |
| The dictionary credit appeared to apply only to the last entry. | Gave the shared credit its own paragraph after the list. Checked its position in the rendered document. |

The author rechecked the following final render after the last factual and typographic revisions. The reader reports above concern their identified versions.

| Viewport width | Page height | Text groups on one line | Horizontal overflow | Browser errors | axe violations |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 390 | 12,124 | 31/31 | 0 | 0 | 0 |
| 1440 | 10,545 | 31/31 | 0 | 0 | 0 |

The visible text matched byte for byte. Both views contained 25 numbered notes, 82 links resolving to 35 reference keys, one map with four markers and three decoded photographs. The check compares link targets with the Markdown. The [fact checks](fact-check.md) distinguish live records from extracts.

- Standalone HTML SHA-256 `c4af0e5938de493008133ad34053096df9314473682939137036d23fc5fa00d3`.
- Phone capture SHA-256 `6f45e419e0ab306eb0eaae909914f57095bf02962a0553da8a26c0c1f0d6fe68`.
- Desktop capture SHA-256 `c06427ee41594e5197eba9ae1e32589b2859acd068547ef3f91ef5470c7e7914`.

## Language checks

The author checked the final page, including captions, image descriptions, map labels and prompts. ВЕСУМ returned analyses for 787 of 787 distinct normalized Ukrainian forms. Lookup keys standardize apostrophes, remove stress marks and preserve proper names. The 14 matches from the Russian shadow check were names, geographical forms or institutional abbreviations in context. None establishes a Russianism. The evidence package retains the form-by-form analyses and shadow results.

| Displayed form | ULIF entry | Stress check | Meaning in this lesson | Level lookup |
| --- | ---: | --- | --- | --- |
| бюлете́нь | 30560 | matched | ballot paper | no PULS match |
| протоко́л | 193566 | matched | written record of totals | no PULS match |
| волеви́явлення | 46169 | matched | expression of the voter’s will | no PULS match |

The [dictionary register](sources.md#reading-the-words) distinguishes stress evidence from meaning. The lookup gaps leave the levels unknown. This adult reading has no assigned CEFR band.

## Held reading copy

Open [the standalone page](render/draft.html) in a browser after downloading the render directory. Keep the three JPEGs beside the HTML. The map is inline. The record links need a connection. [The Markdown](render/lesson.md) is a byte-for-byte copy of the revised [lesson](draft.md). The [phone](render/390.webp) and [desktop](render/1440.webp) captures include every section.

The reading pattern follows [Danylo Romanovych](../../../site/src/data/bio/entries/danylo-romanovych/entry.json). Here the connecting thread is a marked ballot. The four city links and nine dates return to the relevant passages. Links beside the dates lead to the records. The numbered notes sit beside the text on a wide screen and follow each passage on a phone. The highlighted vocabulary links lead to the three entries. All three closing questions start from linked words in the records.

The two Commons photographs retain their separate credits and licence links. The third image is the unaltered archival document on page 13 of the museum guide. Its note states the limit of the published credit. The orange ribbon and year mark in the heading are illustrations for this edition.

### Checks on the held copy

| Width | Full height | Unbroken number groups | Horizontal overflow | Overlapping columns | Browser errors | axe violations |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 390 | 13,033 | 31/31 | 0 | 0 | 0 | 0 |
| 1440 | 9,393 | 31/31 | 0 | 0 | 0 | 0 |

Chromium also passed at 320 and 768 px. The two captured widths had identical visible text. The check compared the paragraphs, notes, calendar, dictionary and prompts against the Markdown, matched 85 external links to the 35 reference URLs, resolved internal targets and followed the map navigation, a date, a note and the return link by keyboard. All three JPEGs decoded and matched the original bytes. The browser’s text export initially dropped quotation marks generated by CSS. The final HTML contains the punctuation itself.

ВЕСУМ returned analyses for all 794 normalized forms in the revised page including image descriptions and navigation. The 14 shadow matches were proper names, place names and abbreviations. The three ULIF stress checks matched the table above. The three PULS lookups remained empty. The meanings use the identified СУМ-20 mirror because the corresponding ULIF glosses were empty.

| File in `render/` | SHA-256 |
| --- | --- |
| `draft.html` | `9ba879e45dc22fc4a8cf241eb47e475b1b57118c6b1454a19a6652b5b4ebd54c` |
| `1440.webp` | `4b74292c0964e69eb955570df98a83ef5c56783fe01a407b58938255a436e277` |
| `390.webp` | `b63974646e41e75d91f52ce0c36b61ba92aa07c22d704844a05267e01815f5df` |
| `lesson.md` | `d1485eab6c7fb310b8154bc3bdabe4a48fda1fada9ab480a1d7bd250371f70ba` |
| `khreshchatyk.jpg` | `19091691c86e56ac20aa5c562b8a0eae6f97f21897d9c70d2495538ab28f106b` |
| `notice.jpg` | `a7e7af93c100e4de245b47f63252ba5c1d00467dfdb6d6797153c602130015d4` |
| `maidan.jpg` | `2ca3b437d7d619fa3b4f6eb7b075de0f553c1b21740dfd8cd3c990ea3ad67d82` |

### Independent reading of these captures

**gemini-4-neon-high** on AGY inspected the revised desktop capture in seven overlapping strips and two enlarged details, the phone capture in nine strips and three details, and compared the page text with both formats. The reader found all three pictures uncropped, the map legible, and the legal and regional distinctions clear. All 1,652 text tokens matched after accounting for the uppercase heading style. The reader requested no mandatory changes. This reading used the Danylo entry and Sources. The separate Ukrainian Tutor skill was unavailable for this round.

| Observation | Decision for this edition |
| --- | --- |
| The reference to page 13 is less obvious beside the embedded photo. The legal note could identify the adjacent exception. | Kept identical wording in both formats. Note 9 names the guide and page. Note 17 identifies the applicable domestic rule. The register gives the overseas exception. |
| Two leader lines stop short of their labels. The accent in the first dictionary entry sits slightly to the right in bold type. | Retained the inspected rendering. The labels stay clear of the strokes, the text key repeats every place, and the acute remains legible on the verified vowel. |
| A reassurance before the questions might help. The third dictionary link occurs in a note. | Kept the direct opening with the student’s words. The glossary link remains on the court’s own phrase. |
| The Kharkiv account appeared the day after the gathering. | Kept the attribution and quotation together. The date of the account and that of the gathering are distinguished in the register. |

The initial capture reading did not return a usable report. Only the reading of the revised files above counts here. The separate native Claude Ukrainian edit remains outstanding. This is a held reading copy.

The reader saw the original full-page PNGs. The repository copies preserve the dimensions. The phone WebP is lossless. The desktop WebP uses quality 95 to meet the file size limit. Original desktop PNG SHA-256 `805c2f135899b715d0bf5561fd93fd9983ab8226c019d09299076508c5a03f67`, phone PNG SHA-256 `1e77ba44ee8e68db651f828a39d58b054ef5109b9d490a6ab746b4931013180b`.

The reviewed HTML contained the JPEGs as data URLs. Storing those same bytes as adjacent files keeps the offline reading intact. Both full-page PNGs and both plain-text exports compared byte for byte equal before and after the packaging change.
