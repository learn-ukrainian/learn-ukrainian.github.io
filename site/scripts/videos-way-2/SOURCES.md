# Sources and licences · «Стіни Софії говорять»

The [public lesson](https://learn-ukrainian.github.io/hist/sofia-walls/) supplies the story.
[Paragraph 16](https://learn-ukrainian.github.io/hist/sofia-walls/#p16) supplies the words
«І плакала за ним мати його». The label «син Анни» combines Rostyslav’s relationship
to the princess with her name in note 16. The omission concerns this passage alone.
[Paragraph 13](https://learn-ukrainian.github.io/hist/sofia-walls/#p13) discusses a different
passage and another copy. The invitation and example name Анна come from the
[name search](https://learn-ukrainian.github.io/sophia-names/).
`verify-public.mjs` checks the Ukrainian captions, quotation, source of the relationship label,
other labels, wall words, artist’s name and destination. The English edition translates the modern text.
See the [sentence table](voice/facts.md) for the source and status of each spoken line.
Licence symbols and the OpenStreetMap credit come from the attributions below.

## Drawings (`art/`)

Drawn by Claude Opus 5.6 for this film, 2026, [CC BY-SA 4.0](../../../LICENSE-CONTENT.md), with the
exceptions in the table. They are interpretations, never evidence. The cathedral is an imagined view
of the 11th-century building with thirteen domes. The princes and the princess are shapes without
faces: nobody knows their faces, and we show no invented portrait of a real person. The writing in
`chronicle.svg` imitates letters and says nothing. The new `initials.svg` (GPT-6.3 Astra, Codex,
CC BY-SA 4.0) begins the example name on an illustrated wall. It is an invitation to search,
not a claim about a historical inscription.

| File | What is not ours | Licence |
| --- | --- | --- |
| `deed.svg` | Vector trace of the drawing of [inscription 88](https://saintsophia.dh.gu.se/inscriptions/inscription/88/) by Viacheslav Korniienko, 2018, plate 225 | CC BY-NC, also for the trace |
| `photo-deed.jpg` | Photograph of inscription 88, Viacheslav Korniienko, 2018, plate 224. Turned, trimmed, scaled | CC BY-NC |
| `photo-aleks.jpg` | Photograph of [inscription 2781](https://saintsophia.dh.gu.se/inscriptions/inscription/2781/), Viacheslav Korniienko, 2020, plate 140. Trimmed, scaled | CC BY-NC |
| `onuphrius.svg` | Drawn after [the fresco](https://commons.wikimedia.org/wiki/File:St._Onuphrius_-_Google_Art_Project.jpg) of Saint Onuphrius, which is in the public domain | Our drawing, CC BY-SA 4.0 |
| `dove.svg` | Drawn after the dove that is older than the deed ([inscription 64](https://saintsophia.dh.gu.se/inscriptions/inscription/64/)) | Our drawing, CC BY-SA 4.0 |
| `map.svg` | River lines simplified from [OpenStreetMap](https://www.openstreetmap.org/copyright), © its contributors. They are the rivers of today | ODbL |

The place where Rostyslav drowned is not known exactly, so the map has no mark for it: the march ends at the lower Stuhna. The chronicle names no weather; the clouds are the painter’s.

## Sound (`sound/`)

The sound effects are CC0 (public domain dedication), cut and re-encoded. The current cut uses only
two short excerpts from `scratch.ogg`. The other recordings belong to the original pilot.

| File | Recording |
| --- | --- |
| `scratch.ogg` | [“Engraving into stone with rock”](https://freesound.org/s/616957/), TRP |
| `birds.ogg` | [Dawn chorus in a coniferous forest](https://freesound.org/s/745273/), SamsterBirdies |
| `river.ogg` | [River](https://freesound.org/s/124733/), Andy_Gardner |
| `page.ogg` | [Page turn, big book](https://freesound.org/s/726518/), supaluci |
| `room.ogg` | [Quiet air of a small church](https://freesound.org/s/427862/), leonelmail. Made louder |
| `quill.ogg` | [A feather dragged across paper](https://freesound.org/s/615343/), microman502 |

## Narration

The [request](voice/sophia-voices.json) specifies four synthetic voices in Ukrainian and English.
Gemini 2.5 Pro Preview TTS produced the takes as 24 kHz mono audio. The effects licences above apply
only to the files in `sound/`. The narration WAVs and the movies stay outside the repository.

## Fonts

Alegreya by Juan Pablo del Peral, [SIL Open Font License](font/OFL.txt). Old letters use FreeSerif from
[GNU FreeFont](https://www.gnu.org/software/freefont/), free software under GPL 3 with the exception for
embedding in documents. It is not in this folder: install it first (Debian and Ubuntu: `fonts-freefont-ttf`),
otherwise Chrome takes another font without a word.
