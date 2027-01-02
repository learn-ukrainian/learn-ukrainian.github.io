# Hryhorii Kvitka-Osnovianenko, version 0.9

Writer: gpt-6.3-astra
Editor: gemini-4-neon

## First publication at `2f410893fef9`

The writer and editor are recorded in [#14612](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14612). The first draft, scenes and fact check share the time of `14faa21296ba`. The source pack was repaired in `34aa252d06dd`. The edit, additions and hidden page share `3618e7127de7`. The later language and teacher repairs are in `01db3e3711b6`, the last source check in `a2de213aece2`. The [earlier review](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14612#issuecomment-8094871137) applies to that hidden version. The December 26 readings remain historical records.

In `entry.json`, compared with `d3036c7388c0`, the only changes outside the four paragraphs below are the publication flag and announcement timestamp. The announcement wording, quotations, links, notes, pictures, captions, exercises and all 73 word cards are unchanged. The five substitutions below also reproduce the entire change to `draft.md`. The numbered rows in [additions.md](additions.md) give the passages in full context.

| § | Before | After | Evidence and scope |
| --- | --- | --- | --- |
| 9 | п’ятирічним хлопчик тяжко хворів на очі й осліп, мати поїхала з ним | хлопчик тяжко хворів на очі й осліп, а коли йому було п’ять років, мати поїхала з ним | Радзикевич (1937) and «Просвіта» (1911), p. 3, date the pilgrimage and recovery at five. The onset of blindness is undated. |
| 9 | сам Квітка згадував лише про дитячі хвороби | сам Квітка в листі згадував про дитячі хвороби | In the letter of 15 March 1839 Kvitka also considers other explanations. |
| 45 | багатого дурня, якого обдурює солдат, влаштовуючи щасливу для героїв розв’язку. | багатого дурня. Там солдат хитрощами влаштовує щасливу для героїв розв’язку. | Чижевський, p. 361, says the soldier deceives «українців». The first draft leaves the target unspecified. |
| 54 | сидять верхи на товстій вербовій колоді | сидять на товстій вербовій колоді | «Конотопська відьма», ch. 5, says «сидять на ній» and leaves their posture unspecified. |
| 81 | капелюшок, які дуже сподобалися Анні Григорівні | капелюшок, який дуже сподобався Анні Григорівні | The letter of 1 January 1843 qualifies the hat alone with «очень ей понравившеюся». |

The teacher tool’s `_walk_story_json` yields 735 lines for each entry. Only lines 31, 107, 127 and 187 differ (one-based). Applying the table in order reproduces the new text byte for byte. SHA-256 of the UTF-8 lines joined with LF, without a final LF:

- Hidden — `cf0014499c7566c97e85638fc5020008c3a3830d88db25468eab26640760c003`
- Publication — `f7fb1dd92698b02f95bb6ca36987cd907a7f5b21049dcb98faaa997a765f4bc6`

In §39 «Маруся й слова не промовила» means she did not say even a word. The particle stays. There is no joining conjunction to replace under §24(4) of the 2019 spelling rules, hence no adjacent change under §23.

## Checks on 29 December 2026

Commit `2f410893fef9` (01:41:20 UTC) contains the five substitutions above, the updated additions and the dictionary check. The following checks apply to that text.

GPT-6.2 Sol compared all 25 outstanding rows with the sources (`hist19-src-kvit`, 01:50:24–01:56:42 UTC). The answer marked 19 as supported, four as making no factual claim and two as uncheckable after HTTP 403 responses. Both cited pages returned HTTP 200 on a separate check. For `9a4f3aeb`, the contents identify the 1937 edition and link to Радзикевич’s chapter 11. For `a9047ce6`, paragraph 5 on «Сватання на Гончарівці» falls on page 361 of Чижевський’s history. Both references stand.

Claude Opus 5.6 read the whole page (`hist19-teach-kvit`, 02:03:43–02:06:58 UTC). The teacher required no changes. All six optional suggestions were still open at `c23c61e9b279`. The signature image alone does not distinguish «…енка» from «…енко». This reading supersedes the [26 December record](https://github.com/learn-ukrainian/learn-ukrainian.github.io/blob/2f410893fef958c3440b31ded69b79a19bc8f0f9/plans/teacher-reads/bio/hryhorii-kvitka-osnovianenko.json).

## Six repairs after the reading on 29 December 2026

GPT-6.3 Astra made these changes to edition 0.9 at 09:33:41 UTC. The teacher record preserves the first answer and its fingerprint. The changes still need comparison and rereading.

| Place | Change | Source |
| --- | --- | --- |
| Sisters and note 19 | Identified Єлизавета’s husband as М. С. Смирнитський. The letter’s «Саввича» is a patronymic. | [Note to the letter of 14 November 1808](https://www.myslenedrevo.com.ua/ru/Lit/K/KvitkaOsnovjanenko/Corresp/1801-30/1808-11-14.html), vol. 7, pp. 167–169, «Єлизавета – з М. С. Смирнитським». The genitive follows §142 of the 2019 orthography. |
| §60 and its note | Explained the connection between «Пустолобов» and the novel about Stolbykov. | The [letter of 28 April 1839](https://www.myslenedrevo.com.ua/ru/Lit/K/KvitkaOsnovjanenko/Corresp/1839/1839-04-28.html) links «Пустолобове» to [excerpts from the second redaction](https://www.myslenedrevo.com.ua/ru/Lit/K/KvitkaOsnovjanenko/MiscelWorks/Stolbikov2.html), vol. 5, pp. 435–469. Chapter 1 names the Pustolobov family. |
| Eight of the fifteen reflection cards | Added «переклад з російської» beside the date, as on Kotliarevskyi’s cards. The quotations and source lists stay intact. | [Letters linked in the exercises](draft.md#прочитайте-й-подумайте), vol. 7, to Краєвський (1 January 1843), Коні (24 July 1843), Плетньов (15 March 1839, 26 April 1839 twice, 8 February 1841, 1 May 1843) and Максимович (13 August 1840). |
| §7 | Identified Kvitka’s own letter to Shevchenko as the one signed with two names. | [23 October 1840](https://www.myslenedrevo.com.ua/ru/Lit/K/KvitkaOsnovjanenko/Corresp/1840/1840-10-23.html), vol. 7, pp. 266–268, «Григорій Квітка, або Основ’яненко». |
| §71 | Linked «навиліт» to a card explaining «наскрізь» in context. The quotation is intact. | ULIF 123665 supplies «нави́літ» but no gloss. VESUM lists both adverbs. [СУМ-20 mirror](https://slovnyk.me/dict/newsum/навиліт) and [ВТС](https://slovnyk.me/dict/vts/навиліт) give the literal sense. The figurative reading comes from [Shevchenko’s preceding words](https://www.t-shevchenko.name/uk/Corresp/1839-43/1841-02-19.html) and ULIF’s «бачити наскрізь». |
| Signature alt text | Stopped the transcription before the uncertain final letter and described the uncertainty. | [Full 1040 × 166 image](../../../site/src/data/bio/entries/hryhorii-kvitka-osnovianenko/pidpys@2x.webp). The filename alone cannot resolve the last stroke. |

Compared with `c23c61e9b279`, 721 of 735 teacher lines match in order. Lines 27, 54, 141–142, 545, 626, 665, 667, 678, 680, 682, 710, 712 and 727 changed. The new card adds lines 482–484. Both builds kept the same 91 paragraphs in order, with prose edits only in §§7 and 60. The two notes, family entry, card labels, glossary, signature description and edition footer account for the remaining reader changes. The first draft’s scene list and fact check still document that draft.

## Editorial record from the hidden draft

The notes below describe the editor’s intermediate text. Later repairs and the current counts are documented above and in [additions.md](additions.md).

GPT-6.3 Astra wrote the first text (pull request #14612, commit `14faa21296ba`). Gemini 4 Neon (High) edited it, checked every added and changed sentence against the opened source pages, and built the hidden page. The eight parts, their titles, the opening with the unknown «Перебендя» letter, the «Маруся» and «Конотопська відьма» readings, the correspondence with Shevchenko, and the closing on the Kharkiv gravestone are Astra’s. So are most of the scenes.

`scenes.md` and `fact-check.md` are Astra’s and follow the first text. The edited `draft.md` replaces trailing claim numbers with numbered source notes (`[^1]`–`[^91]`) giving author, work, page, and direct quote. `additions.md` sets every added or changed factual sentence — and the page’s captions, dates, map stops, timeline, word cards, family, world events, links, and `whats_new` — beside the exact words of its source.

| | First text | Now |
| --- | --- | --- |
| Words | 2,923 | 3,166 |
| Paragraphs | 87 | 91 |
| Sentences | 272 (avg 10.8 w/sent) | 241 (avg 13.1 w/sent) |
| Word cards | 48 | 49 |
| Map stops | 11 | 15 (3 maps) |
| Pictures | 10 (proposed) | 9 (1 cover + 8 in gallery, all vetted Commons) |

## Everywhere

- **People say who they are at first mention.** A reader who knows nothing of the 1800s now sees at once who Hryhorii Skovoroda, Petro Pletnov, Mykhailo Maksymovych, Dmytro Chyzhevskyi, Fedir Koni, Andrii Kraievskyi, Yevhen Hrebinka, and Petro Hulak-Artemovskyi were.
- **Smoother sentence pace without flattening the voice.** Fragmentary sentences where the moment was not tense were joined into fuller Ukrainian periods, keeping the first writer’s ironic warmth and abrupt turns where they work best (such as «Йому не повірили. Він написав „Марусю“.»).
- **Modern encyclopedia titles moved to notes.** References such as «Англомовна „Енциклопедія України“» left the story body for footnotes and «Де розходяться свідчення».
- **Footnotes replace raw claim numbers.** Every paragraph ends with `[^N]` linked to its exact work, page, and quotation, matching the page’s `#eN` evidence notes verbatim.

## The three weak places

1. **The Kuriazh monastery stay (claim 6).** Kept Kvitka’s own 14 November 1808 account («з півтора року спокійно, задоволено й весело», «непусті обставини») while stating the wider range in the literature (10 months to 4 years) without naming modern encyclopedias in the narrative. Full breakdown sits in note `[^16]` and «Де розходяться свідчення».
2. **The first reading of Shevchenko’s verse (claims 16, 55).** Replaced «взимку між 1839 і 1840 роками» with the exact wording of the Shevchenko editorial note («Наприкінці 1839-го або на початку 1840 року… імовірно»), stating plainly that the exact day of reading in Osnova is unknown.
3. **Conflicting Kyiv recollections (claim 65).** Added the context from the 13 August 1840 letter (writing a Kyiv-set story for Maksymovych’s «Киевлянин») and noted that «1830» appears in parentheses in the same letter alongside «40 років тому», leaving the tension openly unresolved.

## Part by part

| Part | Changed | Why |
| --- | --- | --- |
| I | Added the domestic opening («Сиділи вдвох із дружиною, аж ось принесли книжки…») and the brother’s travels to Moscow, Kyiv, and Petersburg (`1840-10-23`). Sharpened the «Перебендя» dating. | Grounds the opening scene in Kvitka’s own lively opening sentence and makes the brother’s authority funnier before Part VIII’s break. |
| II | Added the double signature «Григорій Квітка, або Основ’яненко», grandfathers/great-grandfathers colonels (`Просвіта 1911, с. 3`), «прості звичаї» and «гордовита мати», «бажання триматися осторонь світу», «ще не постригся», full 1806–1807 militia dates and «не для вітчизни», and the contemporary epigram (`Єфремов 1924, с. 416`). Moved eye-loss and flute to after 1806. | Ties Part II directly to Part I’s signature question, corrects the chronology of the fireworks injury, and closes his restless youth with the contemporary epigram. |
| III | Added the third sister Lyzaveta (`1808-11-14`), «не дивитися вистави» / «регочуть», Repnin’s first name, «з кожною поштою», county marshal office, «Украинский вестник» (1816–1817 with R. Honorskyi and Ye. Filomafitskyi), and the 1817 friendship with Petro Hulak-Artemovskyi (`Просвіта 1911, с. 5`). | Shows Kvitka’s full Kharkiv civic & publishing range and introduces Hulak-Artemovskyi early so his cheer in Part VII lands. |
| IV | Restored exact title «Дворянские выборы», named Aksakov, dated «Супліка» (1833) and added its language plea («як говоримо, так і писати треба»), noted «Салдацький патрет» (1833) as first modern Ukrainian short story, added writing «ще більше для Анни Григорівни», Yefremov’s George Sand / Auerbach comparison (`Єфремов 1924, с. 413`), and Pletnov’s «маскарад» remark (`1839-03-15`). | Gives a reader unfamiliar with the 1830s the literary stakes of Kvitka’s Ukrainian prose. |
| V | Added Chyzhevskyi’s profession and the second half of Hrabovych’s argument («та стилізованого оповідача»). Tightened the log-beating sentence. | Faithfully reflects Hrabovych’s exact argument in chapter 16. |
| VI | Clarified «совісним суддею», added the «Приезжий из столицы» / «Ревізор» episode (`1840-05-18fk`), clarified «Киевлянин» and «(1830 г.)», and added Anna’s «Revue étrangère» (`1839-04-26`). | Deepens Kvitka’s publishing anxieties and adds a concrete glimpse of Anna’s reading world. |
| VII | Named Anton Holovatyi, added the Nov 1841 encouragement to Shevchenko («Спасибі, що плюєте на се…») and «Молодик» (`1841-11-22`), linked «Пан Артемовський» back to 1817, and named Yevhen Hrebinka as author of «Сеня». | Connects the Kharkiv literary circle with Shevchenko’s Petersburg years. |
| VIII | Added Kharkiv as literary center (1838 public library; Bahalii’s list of writers, `Багалій 1918, с. 290–291`), Kraievskyi’s role, the 13 June 1843 appeals to archbishop and governor-general and the black seal on Kraievskyi’s packet (`1843-06-13`), Sreznevskyi’s «перший народний письменник», and removed unverified «мармуровий» before «надгробок». | Balances the bitter family break with Kvitka’s stature in Kharkiv and corrects the gravestone material claim. |

## Mistakes in the first text, corrected

- **Fireworks eye-loss and flute chronology (claim 63).** The first draft placed both before 1801 (paragraph 11). On page 4 of the opened 1911 «Просвіта» biography (`prosvita_p-006.png`), the fireworks accident and flute playing follow the Kuriazh monastery stay and the 1806 militia service. Moved to paragraph 17.
- **Gravestone material (claim 79).** The first draft wrote «мармуровий надгробок», although `sources.md` (Back-check) explicitly withdrew «біломармуровий» as unverified. Changed to «надгробок».
- **«Від села до села» (claim 4).** Changed to «по великих селах», matching «по большим селам» in `1801-11-27`.
- **«Перехитрює» (paragraph 45).** Not attested in VESUM; replaced with «обдурює» (matching Chyzhevskyi, p. 361).
- **«Справа була» (paragraph 28).** Flagged as a possible Russianism; replaced with «задум був», which also matches Kvitka’s own «самая мысль» (`1839-04-26`).

## The page

- **Cover (`portret`).** Engraved portrait of Kvitka-Osnovianenko from the 1911 Lviv «Просвіта» edition on Wikimedia Commons (public domain), rendered at 300 dpi and cropped cleanly to the portrait.
- **Gallery (8 pictures).** Every picture links to its Wikimedia Commons file page and free licence: 1911 «Просвіта» title page (bottom ink mark cropped), 1840s Kharkiv University Hill lithograph, Pokrovskyi Cathedral, Kvitka’s autograph (dark top border cropped), Shevchenko’s 1840 self-portrait, c. 1900 Kharkiv view from Kholodna Hora, and both sides of the Kvitka gravestone (2024 front, 2023 reverse).
- **Maps (3 maps, 15 stops).** Built from Natural Earth coastlines and rivers (`ne_50m` land/rivers + `ne_10m` Siverskyi Donets for Kharkiv environs): Map 0 zooms in on Osnova, Kharkiv, Kuriazh Monastery, and Ozeriana so neighboring pins never collide; Map 1 covers Ukraine (Kharkiv, Poltava, Konotop, Kyiv); Map 2 covers Eastern Europe (Kharkiv, Kyiv, Moscow, Petersburg).
- **Reflection cards.** Five interactive card-comparison sections under «Прочитайте й подумайте», synced 1-to-1 with `draft.md`.

## Language

All forms checked with VESUM and `scripts.story_checks`; all 49 word-card stresses verified against ULIF (`query_ulif_records`, catching `за́рубка`, `вряди́-годи́`, and `ха́лепа, хале́па`), and every gloss checked against ULIF, СУМ-20, or ВТС (named on the card). Zero faults and zero `look at` hints remain in the final check; receipt committed at `site/src/data/language-checks/bio/hryhorii-kvitka-osnovianenko.json`.
