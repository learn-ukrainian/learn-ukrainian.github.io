# How the comparison packs were built

Three readers compare four versions of the life of Olha and four versions of the lesson on the walls of
Saint Sophia. Each reader sees the whole finished page of every version and is not told who made it. This
note says what was built, what was added to the versions, how they differ and what is missing. It does not
judge them.

The packs and the page folders are not in this repository. The key that joins letters to versions is kept
apart from both. **Readers must not open this note before they have judged:** it names the versions.

## The versions

| Version | Pull request | Head |
| --- | --- | --- |
| olha-1 | #14233 | `f2859d85a0` |
| olha-2 | #14229 | `afd8578c76` |
| olha-3 | #14241 | `c9a665bdd4` |
| olha-4 | #14254 | `383defb4ab` |
| sofia-1 | #14251 | `0848db8dda` |
| sofia-2 | #14231 | `5dc97b2cc1` |
| sofia-3 | #14255 | `2a61545575` |
| sofia-4 | #14257 | `a72754d05a` |

These were the newest heads on 23 December 2026. The page design came from `main` at `c951ec684f`.

## What differs

| | olha-1 | olha-2 | olha-3 | olha-4 | sofia-1 | sofia-2 | sofia-3 | sofia-4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Chapters | 10 | 6 | 8 | 10 | 9 | 6 | 7 | 9 |
| Words in the story | 2702 | 1471 | 2182 | 2245 | 1706 | 936 | 1315 | 1709 |
| Words on the page, without sources | 4383 | 2229 | 3541 | 3597 | 2781 | 1469 | 2181 | 2761 |
| Words in the sources section | 4332 | 1450 | 3379 | 4323 | 961 | 154 | 443 | 1056 |
| Pictures | 4 | 3 | 4 | 4 | 4 | 6 | 9 | 4 |
| Maps | 2 | 2 | 2 | 2 | 1 | 1 | 1 | 1 |
| Map stops | 20 | 10 | 22 | 19 | 11 | 6 | 6 | 11 |
| Places in the map list | 10 | 5 | 11 | 10 | 7 | 5 | 5 | 7 |
| Timeline rows | 9 | 9 | 9 | 8 | 12 | 8 | 11 | 12 |
| Entries in the word list | 22 | 10 | 19 | 24 | 13 | 4 | 6 | 13 |
| of these, marked in the story | 22 | 10 | 19 | 24 | 12 | 3 | 5 | 12 |
| Questions for the reader | 3 | 3 | 3 | 3 | 4 | 4 | 4 | 3 |
| Notes | 85 | 43 | 59 | 85 | 36 | 26 | 26 | 36 |

A word is an unbroken run of letters; the counts come from the finished pages. A question is one numbered
task, which may contain several question marks. The cover of an Olha version is a photograph of its own and is
counted. The cover of a Sofia version repeats one of its pictures and is not counted again.

## How the pages were built

**Olha.** The four pages are the real site pages, built from the entries at the heads above. Nothing in
their text, pictures or maps was changed. The entries stay unpublished in the repository; they were switched
on only in a private copy of the site.

**Sofia.** The versions exist only as drafts, so I built their pages in a private copy of the site. They use
the site's reader: the same cover, map beside the story, folds, notes, word cards and fonts. Every version
has the same block order: cover, story with map, timeline, places, then and now, what is not known, where to
go, words, claims checked, questions, sources. A block that a version does not have is left out. Each version
keeps its own headings.

Each page is a folder that opens without a server, with one first file and its own pictures and fonts.

### What I added to the Sofia versions

These choices are mine, not the writers'. A reader should not credit or blame a version for them.

- **Cover:** the first picture the version names, a line with the period, and a reading time counted from the
  story.
- **Chapters:** the same numbered label above every chapter.
- **Notes:** sources that stood inside or below paragraphs became numbered notes and one sources section. In
  sofia-3 the source lines under pictures became captions.
- **Map stops:** I placed them where the story moves to another place on the version's own map. Dates come
  from the version's timeline, otherwise from its place list.
- **Maps:** I drew all four.
  - sofia-1 and sofia-4 name a map of the region but have no file. I drew it from open geographic data
    (Natural Earth, OpenStreetMap). sofia-4 has two extra labels, because its own notes ask for them.
  - sofia-2 has a sketch in text. I drew the cathedral plan from the geometry in the museum's catalogue.
  - sofia-3 has its own plan. I redrew it from the same geometry in the site's colours.
- **Words:** each listed word is marked where it first occurs in the story, unless that place is a link.
- **Pictures:** only the ones a version names. Two pictures of the deed inscription were turned upright.
- **Letters:** one font for Old Cyrillic and one for Glagolitic, the same in all four.

Notes that the writers left for editors at the head of a draft are not on the pages.

## What is missing

This list names blocks of the page. A version without a block may still touch on its subject elsewhere: the
story of sofia-2, for example, says what can be seen in the cathedral today and what is unknown.

- No picture is missing in any version.
- sofia-1 and sofia-4: «преставитися» is in the word list but occurs in the story only inside a linked
  quotation, so it is not marked. sofia-2 and sofia-3: «послух» is in the word list but not in the
  story.
- olha-2 has no "meanwhile in the world" and no "recordings". Under "what remains today" it has one short
  paragraph on the river bank at Korosten, where the other three lives have a longer "where to go" part.
- sofia-2 has no "then and now", "what is not known" or "where to go".
- sofia-3 has no "then and now".
- sofia-2 and sofia-3 have no separate section on claims: one myth stands in the section on words.
- sofia-1 and sofia-4 have no "where to go".
- sofia-2 and sofia-3 have no list of picture credits; the credits are in the captions.
- sofia-4 has 8 story paragraphs without a note, and sofia-3 has one.
- The Sofia pages have none of the blocks that only a biography has, such as family or recordings.

## How the packs were made

Each reader gets one pack per lesson, with the four versions as letters. The letters were drawn at random,
separately for each reader and lesson. A pack holds, for every version:

- the whole text of the page in one file, with marks where each picture, map stop, note and word card stands;
- captures of the whole page at 1440 and 390 pixels, cut into tiles, with every fold open;
- each picture on its own, and the map at every stop.

An Olha pack has 127 images and a Sofia pack 89, each below 18 MB in total. To stay below that, the Olha
images are compressed more strongly. Compare picture quality only within one lesson.

One thing was removed from the packs only: olha-3 and olha-4 name their authors in a paragraph of the sources
section. The page folders keep it.

A capture is not the live page. Folds are open, answers to exercises are visible, and the map is held in place
at each stop.

## Checks

| Check | Result |
| --- | --- |
| Eight pages at 1440 and 390 pixels: sideways overflow, broken pictures, dead inner links, console errors | none |
| Map changes at every stop, at both widths | all stops |
| Every word card and every note opens | all |
| The page works inside a restricted frame | all eight |
| Outside links | 122 of 122 answer |
| Largest page folder | 3.85 MB (limit 15) |
| Search of all six packs, file names and image metadata included, for version names, branches and model names | nothing found |
| Every word of a page is in its pack text, apart from the author paragraph named above | all eight |

The outside links were checked once, before the last change to the labels on two maps; no link changed
after that. The packs hide names, not style: a reader who knows a writer's habits may still guess.
