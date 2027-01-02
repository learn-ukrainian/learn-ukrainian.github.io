# Mykhailo Kotsiubynsky: what the second editor changed

First text: Codex (`gpt-6.3-astra`, commit `597c2a085ce3`). Second editor and page builder: AGY (`gemini-4-neon-high`).
Paragraph numbers below follow the second edition in `draft.md` and `entry.json`. `scenes.md` and `fact-check.md` belong
to the first edition; `additions.md` checks every added or changed fact in the second edition and all page labels.

## What stayed

The entire letter-driven thread of the first text: from the wire strung over the flooded Cheremosh to the clinic letters
in Kyiv, closing on the echo between the audience walking out in Poltava (1903) and the viewers standing in protest at
the Kyiv premiere (1965). All ten chapters with their original titles, the opening and closing scenes, the restrained
voice, and almost all quotations stayed intact.

| Measure | First edition | Second edition |
| --- | ---: | ---: |
| Paragraphs | 75 | 76 |
| Words (story prose, alphanumeric tokens) | 2,937 | 3,275 |
| Rough sentences | 269 | 252 |
| Average words per sentence | 11.06 | 13.00 |
| Words of the second text already in the first | — | 87.9% |

No sentences were shortened without a specific grammatical or factual reason; average sentence length increased slightly
where opened-source context joined smoothly onto existing beats.

## What changed everywhere

- **Clarity for a reader new to the period.** Named the Cheremosh as a Carpathian river cut off by the 1911 flood (1–2),
  introduced Volodymyr Hnatiuk as an ethnographer (2), identified Ts. Neiman as a Vinnytsia ethnographer (13), named the
  Galician journal *Зоря* (16) and the Zhytomyr paper *Волынь* (23), and gave brief context for *Знание* and *Современник* (61).
- **Quotation punctuation and typography.** Replaced repetitive mid-sentence em-dashes before quotations (`— «...»`) with
  standard Ukrainian colons (`: «...»`) where direct speech or a full quotation is introduced; replaced the straight
  apostrophe in `дев'ятнадцятою` (63) with typographic `’` (`дев’ятнадцятою`).
- **Claim numbers replaced by numbered source notes.** Converted paragraph-end `[N]` claim markers into sequential
  `[^1]`..`[^76]` footnotes naming author, work, page, and exact link, matching `entry.json` verbatim.
- **«Після розповіді» shaped into four interactive source-reading stops.** Built four open discussion stops comparing
  primary letters, prose openings, editions, and eyewitness accounts, preserving the first writer's open questions on
  «Intermezzo» and the fair, the two «houses», «горох / порох», and the two halls (Poltava and Kyiv).

## Scenes and details brought in from opened sources

- **Flood wire and «artificial post» (1–2).** Added from *Hnatiuk 1914*, pp. 21–22, why the wire was needed (flood cut
  Kryvorivnia off from the left bank, mail, and supplies) and how students formed a wheel over the river.
- **Father's post in Bar & mother's portrait (5–6, 12).** Father served as «поліційний наглядач» in Bar in the late 1870s
  before losing that post (*Yefremov 1922*, p. 6); mother came from a clerical family with «світське», «аристократичне»
  manners (*Yefremov 1922*, p. 7) and later moved to live with her son in Chernihiv (*Yefremov 1922*, p. 8). Added the
  1891 folk teacher's exam (*ESU*, 13).
- **Vira Deisha's Cossack ancestry and «Муся» (21).** Added her great-great-grandfather Dizha of the Zaporozhian Host
  (*EIU*, Yurii Kotsiubynsky) and the domestic nickname «Муся» (*Yefremov 1922*, p. 34).
- **Why censorship pushed him out of *Волынь* (23).** Named his articles defending the empire's nationalities —
  «пасинків якщо не Росії, то принаймні долі» (*ESU*).
- **Vasyl Symyrenko's quiet rescue of the mortgaged house (25).** Added Yefremov's footnote (*Yefremov 1922*, p. 43, n. 1)
  that patron Vasyl Symyrenko resolved the bank loan and his heirs returned the papers at the end of 1917.
- **Literary debate of 1902–1905 (27, 29, 37).** Added his warning to Kobylianska about readers' hostility to modern
  trends (*Lysty*, vol. 5, p. 273), the century-of-village-themes diagnosis and Trediakovskyi quip to Panas Myrnyi
  (*Lysty*, vol. 5, pp. 280, 294), and his European literary taste plus «попросту обридження» toward finished work
  (*Lysty*, vol. 6, p. 43).
- **«Сонцепоклонник», Alfred Jensen, Lviv & Rome (47, 49).** Added the nickname «Сонцепоклонник» (*Chytomo 2024*),
  European translations during his lifetime (*ESU*), his May 1909 question to Swedish Slavist Alfred Jensen («Чи можу я
  писати Вам своєю рідною мовою?», *Lysty*, vol. 6, p. 116), and his June 1909 stops in Lviv (distressed by Franko's
  state) and Rome (*Lysty*, vol. 6, pp. 119, 122).
- **The second cigarette box & the Kryvorivnia house plan (57–60).** Opened *Hnatiuk 1914*, pp. 19–20 and 22–23, to
  restore the actual mechanics of both anecdotes: Hnatiuk asking to ration his chain-smoking (and Kotsiubynsky already
  holding a full spare box), and Kotsiubynsky choosing a hillock above the chapel, drawing the gallery and garden plan,
  and refusing Hnatiuk's suggestion to earn 900 rubles quickly with a three-sheet Russian story — preferring nine sheets
  in Ukrainian.
- **Hidden tuberculosis, Lysenko's death, mother's pension form (65–67).** Added Dr. Ya. Nevestiuk's 1912 tuberculosis
  diagnosis unknown to Kotsiubynsky (*Hnatiuk 1914*, p. 15), the 7 November 1912 note about Mykola Lysenko's death
  (*Lysty*, vol. 7, p. 261), and the December 1912 pension-petition form written for his blind mother from his clinic
  bed (*Lysty*, vol. 7, p. 282).
- **Flicker of hope & church register #7 (71, 73).** Added the closing hope of the 6 (19) February 1913 postcard
  («А може таки ще побачимось з Вами та будемо сміятись з своїх теперішніх гадок», *Lysty*, vol. 7, p. 303; *Hnatiuk
  1914*, p. 166) and the two contrasting lines of Resurrection Church register entry #7 (*DAChhO 1913*, #page=5):
  «не запрошували причту» before death, yet «причт у повному складі» at his funeral.

## Decisions on the three weak places

1. **Aplaksina dating (45–46, claims 56–57).** Checked both *Chytomo 2024* and UkrLib (`tid=13797`). Kept the first
   writer's honest restraint in the story (stating that the electronic edition dates the note to March 1904 without
   claiming a start date for the relationship or a date when Vira found the letter) and documented *Chytomo*'s internal
   1894/1902 contradiction in the page's «Де розходяться свідчення» and «Що залишилося невідомим» sections.
2. **February 1913 postcard («горох» vs «порох», 70–71, claim 88).** Opened both *Hnatiuk 1914*, p. 166 (`#page=170`),
   and *Lysty*, vol. 7, p. 303 (`#page=315`). Both readings are genuinely printed as cited; without the autograph,
   neither is chosen over the other, and both appear side by side in the story, notes, and «Після розповіді».
3. **City of death (73, claim 89).** Opened *ESU*, *IEU*, *EIU*, the Chernihiv museum article (2017), and the scanned
   Resurrection Church register (`DAChhO 1913`, `#page=5`, entry #7). Confirmed that the register records death on
   12 April (o.s.), burial on 15 April (o.s.), age 48, cause «отъ порока сердца», and no city of death. Kept all four
   named authorities side by side and separated burial on Boldyna Hora in Chernihiv from the disputed city of death.
