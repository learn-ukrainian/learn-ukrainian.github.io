# Микола Міхновський: what the second editor changed

First version: Codex (`gpt-6.3-astra`, PR #14658, commit `3f274d4a6f2e`). Second editor and page builder: AGY (`gemini-4-neon-high`).
Paragraph numbers below are those of the second edition, in `draft.md` and on the page. `fact-check.md` and `scenes.md` belong to the first version; `additions.md` checks every added or changed factual sentence in the second edition and every page label outside the story.

## What stayed

The entire arc, voice, and nine-chapter structure of the first text — from the empty folder in Poltava through the family photograph, the silent two or three seconds in Kharkiv, the courtroom and press years, the balcony in Kyiv, the fatal advice of a friend, and the last walk through quiet streets. All nine chapter titles, the opening gesture, the closing quotation from Ivan Pavelko, and almost all primary quotations stayed intact.

| Measure | First edition | Second edition |
| --- | ---: | ---: |
| Paragraphs | 90 | 91 |
| Words (story) | 3,158 | 3,300 |
| Average words per sentence | ~11.2 | ~13.8 |
| Words of the second text already in the first | | ~88 % |

No sentences were shortened arbitrarily; instead, several choppy two- and three-word splits were joined into smoother rhythmic sentences where two halves belonged to one beat (for example, opening the quotation with a colon instead of leaving it stranded after a full stop).

## What changed everywhere

- **A reader who knows nothing about that time.** Added the imperial-border context right in Chapter I (why Yuliian Romanchuk from the Austrian parliament could speak Ukrainian in Poltava while Panna Andriievska from Chernihiv Zemstvo was stopped; why Lviv lay outside the Russian Empire). Explained briefly who the Brotherhood of Taras were (founded by students in 1891 during a trip to Kaniv, p. 12), identified Hrushevskyi as an historian in Lviv (p. 14), explained what Kollard and his friends were accused of before the October 1904 amnesty (spreading illegal RUP newspapers from Galicia, p. 38), anchored March 1917 to the February Revolution and the abdication of Nicholas II (p. 50), explained who the Polubotkivtsi were (p. 61), and anchored the November 1918 anti-Hetman uprising to Skoropadskyi’s federation charter with Russia (p. 69).
- **Quotations and typography.** Introduced standalone quotations cleanly with colons, added the required full stops after `!»` (Правопис 2019, § 164), normalized straight apostrophes (`пам'ятає` → `пам’ятає`) and nested quotation marks (`«… „…“ …»`), and replaced claim numbers `[34]` with numbered source notes `[^1]`–`[^91]` carrying exact source links and excerpts.
- **No silent extrapolations.** Removed unsupported epithets and kept historians in the story only where there is a genuine disagreement that matters to the reader (Ten Commandments vs. 1905 Constitution, 1913 Universal, July 1917 uprising, date of death).

## Scenes and voices brought in

- **Yuliian Romanchuk and the uproar in the Poltava drama theater** (p. 1; Kollard 1972, p. 143): shows the sharp contrast between Galician and Dnieper Ukrainians on the same stage right before Mikhnovskyi walks out.
- **Spring 1899 letter to Borys Hrinchenko after visiting Luhansk** (p. 18; `scenes.md` #9, claim 20; Turchenko 2023, p. 92): bridges his cultural work in Kharkiv to the urgency of his 1900 speeches.
- **Ivan Franko’s 1900 defense in «Поза межами можливого»** (p. 26; claim 27; Turchenko 2013, p. 83): shows how Ukraine’s foremost writer stepped in when critics attacked Mikhnovskyi’s «навпаки логіці подій».
- **Mikhnovskyi’s own 1906 reply in «Слобожанщина»** (p. 32; `scenes.md` #23, claim 45; Turchenko 2023, p. 93): lets him answer the chauvinism charge in his own words («здоровий націоналізм поневолених народів»).
- **The Pushkin-monument leaflet warning** (p. 37; claim 37; Turchenko 2023, p. 90) and **Kollard’s tram ride to tell Mikhnovskyi about the amnesty** (p. 38; Kollard 1972, p. 156).
- **Contemporaries’ criticism of the 1913–1914 pro-Russian turn** (p. 46; Chykalenko’s «роялістичні заходи» and Vynnychenko’s «лояльні ухили», Turchenko 2011, p. 17) and **eyewitness praise of his Kyiv military-court speeches** («ясно й імпонуюче», p. 48; Turchenko 2011, p. 19).
- **The 10 June 1918 meeting with General Wilhelm Groener** (p. 68; claim 80; *Diiachi revoliutsii* 2022, p. 151) and **Mikhnovskyi’s defense of Petro Bolbochan before Petliura** (p. 72; claim 84; Verstiuk & Ostashko 1998, p. 133).
- **Serhii Yefremov’s 7 May 1924 diary note** (p. 81; claim 106; Yuzych 2024) and **Ivan Marchenko’s detail on the discovery of the body around 10–11 a.m.** (p. 87; claim 101; Yuzych 2024).

## Decisions on the weak places

1. **July 1917 Polubotkivtsi uprising (pp. 61–63; claims 72–74).** Identified the Polubotkivtsi clearly from EIU (Second Ukrainian Regiment at Hrushky), preserved Vynnychenko’s direct accusation, set Turchenko’s claim beside Soldatenko’s documentary objection (no trace in documents; likely already out of Kyiv), and kept the arrest/dispatch to the Romanian Front separate from guilt.
2. **November 1918 anti-Hetman uprising (p. 69; claim 81).** Anchored the revolt to Skoropadskyi’s federation charter with Russia, set the flatly opposite statements of Verstiuk & Ostashko (1998) and *Diiachi revoliutsii* (2022) side by side, added Serhii Shemet’s candid admission («дали себе захопити подражненим національним почуванням»), and preserved the shared fact that Mikhnovskyi went to Kharkiv to urge the Zaporozhian Corps to reconcile with the Hetman.
3. **April–May 1924 arrest, death, and farewell note (pp. 81–89; claims 96–102, 106).** Kept EIU’s several-day interrogation distinct from Yefremov’s 5 May diary entry (one day) and 7 May note on friends’ suspicions («Все може бути»), kept Ivan Marchenko’s account clearly attributed as hearsay, preserved all three date versions (3 May, night of 3–4 May, and Yuzych’s 4–5 May hypothesis), noted the unproved GPU-staging version as an unproved version in the 1998 handbook, and distinguished the proverb in his letter to Serhii Shemet from the conflicting retellings of the farewell note.

## Note on the source pack

No factual error requiring a pack correction was found in the pack’s page numbers or titles during the opened-source checks; the pack’s own noted discrepancies (ESU naming Serhii instead of Mykola Shemet in the Lubny trial; Pavelko’s brother named Vasyl in the quotation vs. Viktor in Yuzych’s narrative; Holy Saturday 26 vs. 24 April in Yuzych 2024; the erroneous birth month `31.08.1873` on the Poltava plaque) are all respected and recorded in «Де розходяться свідчення» and captions.
