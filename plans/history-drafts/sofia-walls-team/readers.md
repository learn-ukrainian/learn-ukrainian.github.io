# Editor and reader · Saint Sophia

**These reports are about the base text, before the merge.** Nobody but the author has read the rich version yet. Its Ukrainian review is ordered separately. What the readers praised was kept: the named witnesses against the unnamed princess, the line-break exercise, Anna's losses in one spring, and Aleks at the end. One of their findings is now solved better: the old alphabets have their own font inside the page, so they no longer depend on the reader's fonts.

Both seats are gemini-4-neon-high, independent of both authors and not told who wrote the text. Astra's reader reports on the first version stay with PR 14231.

## Ukrainian editor

Text read: SHA-256 `4aa4d0bc4df0eeff03d43a014bfc8d00c29894057249a5337401cb234aa74290`. The editor used the verify-ukrainian procedure with 124 Sources calls, none of which failed. It checked 931 word forms. One was wrong.

| Finding | Decision |
| --- | --- |
| Error: «Ігоревич». | Accepted: «Ігорьович» (Правопис 2019, § 32). |
| Error: the title of the «Слово о полку Ігоревім» stood in italics without quotation marks. | Accepted (§ 55). |
| Errors: й after ї or я, and й after a comma before a consonant, three places. | Accepted (§ 24). |
| Error: «втопився» after a comma. | Accepted: «утопився» (§ 23). |
| Errors: «з цих», two places. | Accepted: «із цих» (§ 25). |
| Error: a comma before the list «кирилиці й глаголиці». | Accepted, a dash (§ 161). |
| The same classes elsewhere in the text. | We scanned the whole text and corrected two more: «в храмі», «в праві». |
| 15 style suggestions. | 14 taken in whole or in part, among them a clearer «Олеговим братом Давидом», «священниками» instead of «попами» outside quotations, and glosses for подьяк, нава and притвор. |
| Style: «різновиду» for «виду». | Declined. ULIF gives the sense used here. |
| Style: a different verb for «відніс купівлю до другої половини XII століття». | Declined. The phrase is correct for dating. |

## Reader of the rendered page

Read: `lesson.md` (SHA-256 `b753f05e8282fb1e55218549d9f7b06ed2f15af8acde7a8971e2fd7e09467087`) and captures at 1440 and 390 px in seven slices. The reader could not open the published North Star page from its sandbox, so it judged this page on its own.

Scores before the corrections below, out of 10: story 9, clarity 8, evidence 9, language 9, page design 8.

The reader remembered the contrast between the named witnesses and the unnamed princess, the line-break exercise, Anna's losses in one spring together with the reminder that nobody can prove she was the buyer, and Aleks speaking to us at the end. It called the separation of wall, scholarship and inference the page's greatest strength, and all four closing questions open.

| Finding | Decision |
| --- | --- |
| Must fix: the Glagolitic letters stand off the line. | Fixed by aligning them. No font is bundled, so a reader's own fonts decide the final shape. |
| Must fix: the duck cannot be made out. | The catalogue has no drawing of it. A second view in grey with higher contrast and two outlines now stands below the photograph, and the text says the lines are faint. |
| Must fix: a wall line crosses the map's scale label, and the labels are tiny. | Fixed. Larger labels, their own strip, and a legend inside the map. |
| Should fix: «подьяк» looks like a modern headword. | Fixed. It stands in quotation marks as the catalogue's spelling, and note 27 says so. |
| Should fix: the prose discusses a quotation that is only in note 13. | Fixed. The quotation is in the paragraph, and the text says the translation does not explain the two kinds of hryvnia. |
| Should fix: the date of the widow's death is missing from the calculation. | Fixed: 7 October 1111. |
| Should fix: Petro's notice is a faint strip. | Fixed. Korniienko's drawing stands under the photograph. |
| Optional: the witness quotation starts abruptly. | Fixed with a short lead-in. |
| Optional: a different last sentence for the duck section. | Declined. Astra's line keeps its voice and returns to the opening question. |
| Optional: «До речі» in the myth. | Declined. It would make the point about the word *руська* sound like an aside. |

## Browser checks of the rich page

Chromium, 23 December 2026, at 1440 and 390 px, the one-file page, opened as a file and again inside a sandboxed frame. No sideways scrolling, 18 of 18 pictures loaded and enlarged, no outside request, no console error, no axe violation. All 17 word links opened their cards. All 20 map stops opened theirs, and all 15 links from a stop to its story and back worked, by mouse. One stop was also opened from the keyboard.
