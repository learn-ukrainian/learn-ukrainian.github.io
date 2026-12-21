# Independent check: history design v3 against both reviews of v2

**Verdict: REQUEST_CHANGES**

Design v3 resolves all 16 must-fix findings from the two v2 reviews. The check found three new defects that
must be fixed before E4, B2, H7 and H8 are drafted. Each is a correction to a few sentences. The structure,
the 117 stories, the 31-story first build and the choice of North Stars can stand.

| New must-fix | Where | Defect | Passages |
| --- | --- | --- | --- |
| N1 | E4 ★, E0 | The 1572 charter itself mentions a paid contingent. The design never says so and introduces pay through the 1575–76 accounts. | `5794da94_c0148` |
| N2 | B2 ★ | The scale model of Maidanetske is in Talne, not Legedzyne. | `9eb0a759_c0074`, `9eb0a759_c0075` |
| N3 | H8, H7 | Two cited passages name Jews as targets. Neither row says so. | `7191ab62_c0478`, `ff4cddde_c0013` |

- Checked on 20 December 2026 by Claude Opus 5.5, which also wrote one of the two v2 reviews.
- Design v3: SHA-256 `b022e1b0819dce02cb630c17193232c69e7eb82ffc21465dcbca80088d118965`
- Change record: SHA-256 `faff425c215670ac454707764fbc82f6776865e4a3c941d836fc35d8acbfad89`
- Opus review of v2: SHA-256 `50c577326b2f0df102fae98d679221fe531562e3546437503071dea58f318387`
- Neon review of v2: SHA-256 `45f5253f350ebaa9c0ccc3d758636284a947d5fb8f521db25c7f19017054f1f0`

## New must-fix findings

### N1. E4 gives the charter too little

The beat table sends the reader from "A wide jurisdiction" (H7.147) to "A narrower payroll" (H7.148). It
rightly takes the number 300 and the rate from the 1575–76 treasury accounts, and the optional cards separate
"jurisdiction in the charter" from "300 on later pay evidence". What is missing is the charter's own
reference to paid men.

H7.148 says more. Hrushevskyi reports that the charter confirms the recruitment, and he quotes it: Yazlovetskyi
had chosen „межи козаки низовыми певный почетъ тыхъ козаковъ ку службе нашой, которымъ юргелтъ зъ
скарбу нашого ити маєтъ", a certain number of lower-Dnipro Cossacks for royal service, to be paid from the
treasury. The charter gives no further details. The number 300 and the rate come from the accounts.

So the charter attests both groups: all lower-Dnipro Cossacks under Badovskyi's justice, and an unnumbered paid
contingent among them. This makes the story stronger, because one document already shows that a Cossack could
be under that jurisdiction without being in the paid contingent.

It also narrows the disagreement. Hrushevskyi and Shcherbak (`3d7a3a6b_c0088`) both say the charter confirms
recruitment. They differ on whether the number 300 belongs to the charter.

**Fix**

- In the beat table, let the charter show jurisdiction and an unnumbered paid contingent. Let the accounts
  supply the number and the rate.
- Split the second card into "a paid contingent, in the charter" and "300 and the rate, in later accounts".
- Say in "Two historians" that the dispute is about the number.
- Make the same distinction on the E0 time strip and in its exit check.

### N2. B2 opens in the wrong museum

The story begins "at Legedzyne with the scale model of Maidanetske", and the North Star table ends with a "return
from the Legedzyne model". Burdo and Videiko place the model in the Museum of the History of Grain Farming in
**Talne** (`9eb0a759_c0074`, continued in `9eb0a759_c0075`). Building students made it under the museum's
director, V. F. Mytsyk. Legedzyne, 15 km from Talne, has the reserve's directorate and a separate museum for
the Talianky finds.

**Fix**

- Open in Talne, or open in Legedzyne with an object that is there. The art textbook shows one exhibit and a
  reconstructed house (`8-klas-mystetstvo-komarovska-2025_s0006`, `_s0007`).
- Correct the directory row, the North Star table and "Visit today", and add `9eb0a759_c0074` to the key list.
- Check where the model is now. The book dates from 2007 and mentions plans to bring the directorate and a
  Trypillia museum to Talne.
- Use a useful detail from the same passage: about 1,500 model buildings were placed from the magnetometry plan.
  The model is therefore already an interpretation of the plan the reader sees next.

### N3. H8 and H7 pass over violence against Jews

The design's own rule is "Never hide violence against civilians to protect a reputation", and H2 now applies it
well. Two later rows do not.

- **H8, Dovbush.** D2.478 says he „рідко нападав на селян, а все більше на жидів і на панів": he rarely
  attacked peasants, and mostly attacked Jews and lords. The school account has the opryshky killing lords and
  robbing estates (`8-klas-istoria-ukr-schupak-2025_s0290`). The row speaks only of pursuit, reputation and
  song.
- **H7, the chronicler's praise.** The praise verse in Gr.13 celebrates Khmelnytskyi because he „бив ляхів з
  жидами", beat Poles together with Jews. The row asks readers to study it as praise and gives no warning.

**Fix**

- H8: name the targets that the sources name, ask what the later hero image leaves out, and explain the dated
  wording.
- H7: either choose other lines, or frame this one critically and point to F2 for what happened to Jewish
  communities in 1648.

## Should fix

| ID | Where | Problem | Passages |
| --- | --- | --- | --- |
| S1 | E9 | The sources disagree on the Orthodox bishop of Peremyshl: *Захарій* Копистенський in one school book, *Михаїл* or *Михайло* in two other works. The story promises each council its participants, so flag it. Br.306 also prints the Rome journey as "1695"; P1.664 gives the end of 1595. | `8-klas-istoria-ukr-hlibovska-2025_s0051`, `8-klas-istoria-ukr-schupak-2025_s0060`, `2971c499_c0306`, `47fdfd34_c0664` |
| S2 | F2 | The evidence of Jewish participation in Cossack life includes a Jewish trading company at the Nova Sich in the 18th century. Used as a contrast inside 1648, it needs its date. The same passage reports mass killing in 1648–56 and calls Yarema Vyshnevetskyi a defender of Jews; that needs context. | `8-klas-istoria-ukr-schupak-2025_s0170` |
| S3 | D5 ★ | The trade report is by Paprocki under 1572, a century after Hacı Giray died. E1 warns against backdating it. D5 does not. | `b9b76e31_c0368` |
| S4 | F6 ★ | The school book dates the Moscow talks 23 March–5 April. T14.238 dates the submission 14 March. Add a calendar check before building the sequence. | `8-klas-istoria-ukr-schupak-2025_s0183`, `uni-istoriya-tantsiura-2014_s0238` |
| S5 | G6 | Mazepa's death is 22 September 1709 in one source and 22 August in the other. Flag it. | `8-klas-istoria-ukr-hlibovska-2025_s0233`, `7191ab62_c0283` |
| S6 | E7 | Yakovenko's text has Osman III at Khotyn. The school account has Osman II. Check the printed page. | `b9b76e31_c0562`, `8-klas-istoria-ukr-hlibovska-2025_s0129` |
| S7 | A3 | The table of new modules after the migration rows still asks "Who could speak…". The directory row changed to "Who came…". | none |
| S8 | D6 | The `https` address for Hrushevskyi VI fails its certificate check. The `http` address opens the right page. The design requires a working link. | public link |

## Were the v2 must-fixes resolved?

Yes, all 16. "Resolved" means the requested change is in v3 and the passages opened for it support it. Where a
new defect sits in the rebuilt text, the last column names it.

| Review finding | Result in v3 | Still open |
| --- | --- | --- |
| Opus 1 · E4 distinction | Fourth card, historians' disagreement, earlier recruitment and the school text's overstatement are all there | N1 |
| Opus 2 · source base | Ten new editions inspected and classified; used in E–H with limits | none |
| Opus 3 · B2 | Rebuilt on Burdo and Videiko around one question; the 20% ancestry claim is tested as a myth | N2 |
| Opus 4 · D3 | Rebuilt on the chronicle, Yakovenko and Hrushevskyi; links Danylo's life | none |
| Opus 5 · Union of Brest | Own module, E9, between E5 and the return to E6 | S1 |
| Opus 6 · showcases | D3 and F6 replace A3 and W10; D5 opens inside Crimea with evidence that is not about raids | S3 |
| Opus 7 · who inherits Rus | D1 asks it, with Hrushevskyi's critique and the "common cradle" thesis; F6 and P4 test "reunification" | none |
| Opus 8 · Uman | H2 names nobles, Jews, and Catholic and Uniate clergy, and questions the count | none |
| Opus 9 · biography links | Identities mapped to site records; only published lives are links; five doubtful placements corrected or held | none |
| Opus 10 · named gaps | Each has a home: G5, V1, K4 and M5, H5, F2, N3, N2 and H3, W6 | S2 |
| Neon 1 · corpus and Trypillia | As Opus 2 and 3; Russian-language and Soviet bibliography is screened out | N2 |
| Neon 2 · biography stream | Number collisions, retired figures and slugs handled; two-way agreement proposed | none |
| Neon 3 · wrong merges | No. 75 goes to H3 and H5, no. 47 to E6, G5 and H7, no. 58 to G1 | none |
| Neon 4 · reading depth and links | Narrative first, a note on every paragraph, a public link rule | S8 |
| Neon 5 · A3 citation, star balance | Hy.49 removed; A3 and W10 are ordinary modules | S7 |
| Neon 6 · women and regions | Hulevychivna, Roksolana, Mariia Mahdalyna Mazepa, Kobrynska and Rudnytska among others; Ostroh, Odesa, Kharkiv, Podillia, Polissia and Budzhak placed | none |

The 11 should-fix items in the Opus review are also addressed.

## What was checked

- **Passage IDs.** All 490 IDs in the change record exist in the Sources store.
- **First build, E–H.** All 195 distinct cited passages were opened, in whole or in part. The brief asked for 30.
- **North Stars.** All 75 distinct passages cited by the 12 stars were opened, in whole or in part.
- **Disputed passages.** N1 and N2 were read in full through `get_chunk_context`. `verify_quote` found
  the three quotations above; the charter quotation leaves out Hrushevskyi's footnote number. `search_text` and `search_literary` supplied the second sources for
  S1 and the opryshky.
- **Structure.** The counts of 117 stories, 31 in E–H and 12 stars are right. All 140 old plans are accounted for
  and every destination exists. All 457 biography rows match the manifest at the design's pinned commit.
- **Owner rules.** The design states the rule against pages for traitors and enemies, and no E–H question or star
  centres on one. It excludes Russian-language editions. Some Ukrainian works quote documents in Russian or
  older Ruthenian; the design already warns about the cases in F1 and H4.
- **Terminology.** The 16 terms in Appendix B were checked again: all are in VESUM, none was flagged by the
  Russian-shadow check, and PULS gives a level for four (мова A1, князь B1, гетьман B2, кріпацтво C1), as the
  design says.

## Limits

- This was a relevance check. Long passages were often read only in part, so a smaller problem may remain.
  Every passage still needs a full reading and a scan check when its story is written.
- Outside E–H and the stars, only some passages behind the repaired gaps were opened.
- The Neon review supplied for this check is the summary of its six must-fixes. Its full text was not available.
- The per-person "site disposition" notes in the biography appendix were sampled only.
- The checker also wrote the Opus review of v2. The Neon findings are the independent half of that comparison.

## Before drafting

1. Fix N1–N3, and S1–S8 in the same pass.
2. Compare the changed text with the passages named here. No new full review is needed if nothing else changes.
3. Then start E0 with E4.
