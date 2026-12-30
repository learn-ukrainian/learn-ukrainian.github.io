# How the Lives and History Lessons Are Made

This page says how a life and a history lesson are made today, how that way of work changed and why, and how
the project came to it since its first commit on 2025-11-28. *State of 2026-12-24.*

## In Short

> Each life is written from historical sources, never Russian ones. The sources are collected first, with
> their exact words and page numbers. One writer lists the scenes, tells the story and checks each sentence. A second
> writer edits and enriches it, records the source of every added fact, and builds the page. Then two models
> from different companies compare every statement with its source, each finding is checked in the opened
> source, and a Ukrainian reviewer reads the whole text. A page that passes goes public.

The writers, checkers and reviewers are AI models. The pull request of each page says which of them did what. The
order that each writer gets is in the repository:

- [Order for the first writer](orders-first-writer.md)
- [Order for the second writer](orders-second-writer.md)
- [One Page, One Pull Request](../runbooks/one-page-one-pull-request.md) (branch, PR ownership, and reviewer independence across stages)

How true are the published pages? After correction, a random sample of 573 sentences still had 8 faults, about 1 to 2 in
100. The measurement and its limits:
[How True Are the Published Lives and History Lessons?](quality-of-lives-and-lessons.md)

## How One Biography Is Made

From 2026-12-25 onward, every new life or history lesson runs on **one branch and one pull request** from the collector's
first ten claims through the finished page: see [One Page, One Pull Request](../runbooks/one-page-one-pull-request.md)
for who holds the branch and how reviewers stay independent of every author family on it. Which steps a new page needs, in
which order and with which proof, stands in [`life.json`](../../plans/workflow/life.json) and
[`history.json`](../../plans/workflow/history.json). The text here explains how the work is done.

1. **Sources.** A collector gathers letters, documents, chronicles and scholarly work into one file, the *source
   pack*. Each claim in it has a number, the exact words of its source (at most 25 words per excerpt), the page and a
   link, and is marked as fact, dispute, guess or legend. The collector opens the single draft pull request with the
   first ten claims and pushes after each part. Page numbers, names and titles are looked up here, once, in the opened
   source. Until the page is public, a mistake found later is corrected everywhere at the same time. The collector then
   goes back to 30 random claims. Another model reads the pack too, but not always: by 2026-12-24 it had read 16 of 26
   packs, and not yet the newest ones. (Example: [#14294](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14294).)
2. **Scenes and first text.** The first writer lists every scene in the pack that could carry the story, at least
   20, and decides which come in. Then this writer tells the life and compares each sentence with the pack in a
   table. (Example: [#14400](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14400), 55 scenes and 303 sentences.)
3. **Second text.** The second writer, a different model, edits and enriches the story and says in a list what
   changed and why (example: [#14434](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14434)). Every fact added or changed goes into a table with the exact words of its
   source. This table is ordered since 2026-12-24; the lives published by then were made without it.
4. **The page.** Only when that table is finished does the second writer build the page: map, timeline, word cards with
   stress, pictures with author and licence, questions, sources. Captions, dates and map cards get rows in the
   same table. The writer looks at the page at the width of a phone and of a computer (390 and 1440 pixels).
5. **Into the site, hidden.** The page stands in the site data with `"published": false` and already has its announcement
   in `whats_new`, so that every later check reads it too. One shared test,
   `trail-post-bio-series.test.ts`, holds hidden and public lives to the same rules, so a new life
   brings no test file of its own.
6. **Every statement against its source.** Two models from different companies compare each statement of
   the page with the opened source: story, notes, cards, timeline, map and family. Neither sees the other's
   list. This too is new: the 25 lives public on 2026-12-24 were read whole by one model. Two
   models read only a random sample of sentences, 25 from each of 13 lives, and only after the corrections.
   A record in the repository names who compared what, and CI refuses a public page, or a later change of a
   sentence, without it. The order for the checkers, the two commands and what the record does not prove:
   [Every Statement Against Its Source](source-check.md).
7. **Corrections.** An editor opens the source for every finding before changing anything, because the checkers also
   err. A true finding is corrected in every place that repeats the fact. For a mistaken one the text stays, and
   the pull request says why. (Examples: [#14394](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14394), [#14414](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14414).)
8. **Teacher reading.** After the writers' checks and the dictionary check
   ([Dictionary Check](../runbooks/language-checks.md)), Gemini Neon reads it with the tutor text, the
   finished page and its plan (`scripts/review/teacher_read.py`); the page worker checks every point (repairs confirmed
   ones or declines with proof) and repeats the teacher reading on what changed until nothing wrong is left, recording
   the settled result in `plans/teacher-reads/`.
9. **Ukrainian review of record.** A model from another company than the writers reads the corrected text in full. It
   checks language, stress and sources with the dictionaries, and after corrections reads again until it approves.
10. **Publication.** The pull request of the page itself sets `published` and puts the person into `series.json`, before the
    review of step 9. A page that already landed hidden gets one small publication pull request with a fresh review. The
    records of step 6 and step 8 come with it, and CI refuses a public page or a changed learner text without them. The
    project's coordinating model publishes it and looks at the live page. After that, the page
    [stays as it is](#an-accepted-biography-stays-as-it-is). A real fault holds back its own page, not the others.

### An accepted biography stays as it is

A biography is accepted when it has passed step 9 and is public. The outside reader review is the teacher reading of
step 8. It runs once, before acceptance. Reading again what was repaired in that step is part of it.

After that, a change to the biography needs the operator's decision, and so does another review of it. The same holds for
every accepted page. A reported error, even a proven one, does not permit the change by itself.

- **A decision already given counts.** Now this is [#14751](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14751)
  for the 57 pages on the news list. Link the decision in the pull request.
- **A reviewed fix is then published** without a second approval.
- **A page that is technically broken** (a dead button, a page that does not load) may be repaired at once by the lead of
  the area, who reports it.

The repair changes nothing else, and the page keeps its date and its place in the series.
[Repair a Public Page](../runbooks/repair-page.md#3-repeat-what-the-repair-made-old) lists the records that CI needs. If
a new teacher reading is among them, do not start it on your own: stop and ask the coordinator, unless the decision
already allows it. Whatever a checker names elsewhere on the page is a new change and needs a decision too.

### What both writers keep to

These rules stand only here. Both orders point to them.

**Truth**

- The source pack is the only source of facts. What counts in it is the quoted passage, not the claim sentence
  above it, which may say more. If a scene needs more than the pack has, write the gap down and do not fill it.
- A legend is told as a legend and a dispute with both sides. A guess has the name of the historian and stays as
  unsure as the historian was.
- Quotations are exact.

**Story**

- A true story for adult readers (B2–C1): scenes with people, places and choices, not a list of dates. The parts and
  the depth are those of [Danylo Romanovych](../../site/src/data/bio/entries/danylo-romanovych/entry.json); the voice is not.
- Each life or lesson has its own rhythm, taken from its sources and its person. Choose the pace on purpose: long sentences
  where a scene moves or somebody argues, short ones where something falls. Let the people of the source speak in their own
  way. There is no number to reach, no decoration, and nothing that says more than the source.
- Where the source gives the words people said, use them.
- Historians stand in the notes. They enter the story only where they truly disagree about something that
  matters to the reader.
- Routine transitions make paragraphs of two to four sentences. A short lead-in belongs to its quotation or scene.

**Measure**

- 2,500 to 3,300 words; 8 to 12 stops on the map, more if the person travelled far; 40 to 55 word cards; 8 to
  12 pictures under a free licence, with credit.
- «Після розповіді» asks open questions that send the reader back to the sources. It is no quiz.
- The cover is one strong, large picture of the person or a monument, not a small miniature.

**Language**

- Forms, stress and meaning come from ULIF and VESUM, then СУМ-20, then ВТС by name. Never СУМ-11.
  Check every form you doubt, and every form you change, with the Sources tools.
- No Russian and no Russian-language source.
- «Русь» is Kyivan Rus'; its language is «давньоруська мова».

**What the reader never sees**

- How the page was made, which model wrote it, what was not checked, or claim numbers.

## How One History Lesson Is Made

The steps are those of a life. The ten public lessons were made in December 2026, before the table of additions and
the second checking model. A new lesson needs the record of step 6 as a life does. This is different:

| | A life | A history lesson |
| --- | --- | --- |
| In the middle | one person | an event or a place, told through several people |
| Collected first | the source pack, with numbered claims | a dossier and a list of sources, begun by a model that does not write the lesson |
| Check of the first text | by the first writer | by the first writer and by another model |
| Size | 2,500 to 3,300 words, 40 to 55 word cards | about 1,900 to 2,000 words, about 25 to 30 word cards |
| Also on the page | | myths and errors, each with the evidence against it |
| Recent history | | [rules for people who are alive and for those who died](../../plans/history-drafts/dignity-2014/rules.md) |
| Way into the site | the second writer writes the page data | the approved page is imported; the import stops if a word, stress mark, link or picture would change |

(Examples: [#14350](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14350) and [#14356](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14356), the first and second text of one lesson; [#14382](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14382), the import of all ten;
[#14398](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14398) and [#14410](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14410), the corrections after the comparison with the sources; [#14412](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14412), publication.) The two orders above are
written for lives. The steps of the import and the shape of the data are in
[`site/src/trail-post/history/README.md`](../../site/src/trail-post/history/README.md).

## Steps That Are Not Part of the Work Today

- **Blind readers.** Three models used to read the text without knowing who wrote it, each as a certain
  kind of reader, and marked where they got lost or bored. The last life with such a record is Olha ([#14241](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14241)).
  Early versions of five lessons had outside readers too: Saint Sophia, Trypillia, and the
  revolutions of 1990, 2004 and 2014. No later life or lesson has a record of it.

## How the Way of Work Changed

Newest first.

| Date | What changed | Why | Pull request |
| --- | --- | --- | --- |
| 2026-12-28 | The outside reader review runs once, before a biography is accepted; an [accepted biography stays as it is](#an-accepted-biography-stays-as-it-is) unless the operator decides a change. This ends the reading of public pages from 2026-12-21 | Every correction started the next review. Two biographies took about 60 tasks that way | [#14216](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14216) |
| 2026-12-25 | One branch and one pull request per page from the collector's first ten claims to publication ([One Page, One Pull Request](../runbooks/one-page-one-pull-request.md)); excerpts capped at 25 words | Opening separate PRs for the source pack, first text, and finished page tripled the open-PR pile, and a 40-minute collector run without incremental pushes lost its work when stopped by the provider | [#14271](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14271) |
| 2026-12-24 | Each life or lesson gets its own rhythm; the model page sets only the parts and the depth | On each of the 25 public lives a sentence has on average about 8 to 12 words. One life reads well, but ten in a row may sound like one voice. In 15 of the 16 lives of which we compared both texts, the second edit had made the sentences shorter, by about one word on average | [#14454](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14454) |
| 2026-12-24 | The second writer records the source of every added or changed fact before building the page, and both orders stand in the repository | In six pages with 90 faults, the second edit brought 47: 2.4 per 1,000 new words, against 0.4 in the first text. Its order asked for more scenes, but not for a recorded check | [#14439](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14439), [#14454](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14454) |
| 2026-12-24 | Two models from different companies compare every statement, not one | One model alone misses about a quarter of the faults | [#14439](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14439) |
| 2026-12-24 | Page numbers, names and titles are looked up once, when the source is collected | 28 of the 90 faults were wrong pages or references | [#14439](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14439) |
| 2026-12-24 | Every statement is compared with its source before publication | In 16 source packs, 115 of 480 claims said more than the passage quoted under them | [#14394](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14394), [#14414](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14414) |
| 2026-12-23 | A page that has passed its reviews goes public without a further approval | Ten finished lives were waiting only for one more reading | [#14394](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14394) |
| 2026-12-23 | Historians stand in the notes unless they truly disagree | In the new lives they argued inside the story more often than in the first eight | [#14361](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14361) |
| 2026-12-23 | Each life and lesson is written once, by two writers in turn, and starts with a list of scenes | Four versions of one life and four of one lesson were compared as finished pages. Both times a version by two writers was chosen, and good scenes had stayed out of it | [#14241](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14241), [#14333](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14333), [#14266](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14266) |
| 2026-12-21 | An outside reader reads the public page | A reader found quiz questions and missing stress marks that our reviews had passed | [#14176](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14176) |
| 2026-12-18 | A life is a story with a map: one writer, blind readers, and a check by another model | The older course pages gave way to a story reader | [#14059](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14059), [#14075](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14075) |

**What the study does not prove about the second edit.** The two texts were written by different models under different orders. The study
cannot say whether the order or the model made the difference. The order is what we can change, so we changed it. The
next measurement, on 2027-01-21, shows whether the faults went down.

## Older History: 2025-11-28 to 2026-12-18

History came first, biographies later. The old biography track and the empty history plans are being removed under
`#13929`, so this part names Git commits and not files.

### Late 2025: History First, Biographies Planned

- **2025-11-28 (`704a44d376`) — Same repository from day one.**
  The project started with the initial `curricula-opus` setup commit. There is no separate
  older repository; all history and biography work sits in this Git history.
- **2025-11-30 (`6d87019a9f`, `15dc7d0fd8`) — First course plans and first six written B2 history lessons.**
  The first draft B1, B2, and C1 course plans included history overviews and named
  biographical topics (including Taras Shevchenko, Lesia Ukrainka, and Ivan Franko inside
  literature blocks), without stand-alone biography lessons yet (`6d87019a9f`). That same
  day, the first six written B2 history lessons landed with rendered HTML (Pre-Slavic
  Ukraine, Kyivan Rus I–II, Galicia-Volhynia, Under Lithuania, and Polish Rule;
  `15dc7d0fd8`), putting written history ahead of the first biography lessons.
- **2025-12-13 and 2025-12-19 (`19d8fe9eda`, `0778430d13`) — Earliest person-centred literature lessons.**
  Phase 1 of the literature track included a person-centred lesson on Ivan Kotliarevskyi
  (`19d8fe9eda`, 2025-12-13), followed by the original biography lesson on Hryhorii
  Kvitka-Osnovianenko (`0778430d13`, 2025-12-19).
- **2025-12-24 (`54cb3f746f`, `d219bc7dab`) — Biography block moves to C1 and expands; early literature modules archived.**
  A curriculum rebalance moved the planned biography block out of B2 and into C1, expanding
  it from 25 planned B2 modules to 65 planned C1 modules (`54cb3f746f`). The same day, the
  original six literature lessons (including the December 19 Kvitka-Osnovianenko lesson)
  were moved into a reference archive to prepare for template-based recreation
  (`d219bc7dab`).
- **2025-12-25 (`7f02facce8`) — Lightly edited Kvitka reissue and first C1 biography template.**
  The December 19 Kvitka-Osnovianenko lesson returned as a lightly edited reissue (retaining
  the original prose with minor heading and resource edits), alongside the separate addition
  of the first C1 biography module template.
- **2025-12-30 and 2025-12-31 (`b14ffdceb2`, `f60416f1df`) — 36-lesson chronological B2 history sequence.**
  Late December added the 36-lesson chronological B2 history sequence, lessons 71–106:
  a chronological run from the Trypillian civilization (`b14ffdceb2`, lessons 71–74) through
  the Vistovtsi and neoclassicists (`f60416f1df`, lessons 75–106). A few person-centred
  lessons sat inside that history line: Ivan Mazepa I–III, Hryhorii Skovoroda, Taras
  Shevchenko, Ivan Franko and Lesia Ukrainka (with Borys Hrinchenko), and Mykhailo
  Hrushevskyi.

### January to April 2026: Separate Tracks, Renames, and Archival

- **2026-01-14 (`37899a0efa`) — Dedicated tracks.**
  History and biography modules moved out of general B2 and C1 into their own `b2-hist` and
  `c1-bio` tracks.
- **2026-01-16 and 2026-01-18 (`e426b51348`, `3f8e622de2`) — Expansion and chronological order.**
  `c1-bio` expanded through modules 96–101 (`e426b51348`). Two days later, `c1-bio` was
  reordered chronologically by birth date into 100 modules and the `c1-hist` curriculum plan
  (80 modules) was added (`3f8e622de2`).
- **2026-02-27 (`74c33b6180`, `fecb312801`, `f45d5220c0`) — Track renames.**
  The tracks dropped their CEFR prefixes: `c1-bio` became `bio` (`74c33b6180`), `b2-hist`
  became `hist` (`fecb312801`), and `c1-hist` became `istoriohrafiia` (`f45d5220c0`).
- **2026-02-28 (`c7f45674df`) — Early Gemini batch builds.**
  A Gemini batch run built early `bio` module drafts and re-ran track audits.
- **2026-03 to 2026-04 (`e1b357570a`, `be67f1a2f8`, `eb31032451`) — Clean-ups and seminar archival.**
  In March, 1,086 seminar plans were converted to the V6 format (`e1b357570a`, 2026-03-22)
  and legacy build artifacts were cleared for fresh rebuilds (`be67f1a2f8`, 2026-03-27).
  On 2026-04-14 (`eb31032451`), twelve seminar tracks holding only legacy research and
  discovery outputs — including `bio` and `istorio`, with zero shipped lesson files — were
  archived during the transition to a wiki-backed seminar pipeline.

### May to November 2026: Seminar Preparation, Audits, and Pause

- **2026-05 to 2026-07 (`78c1ee5963`, `b437e812ef`, `50fd757606`, `2e18d29411`) — Heavy seminar-version work.**
  Efforts focused on source grounding, audits, and quality gates for the seminar biography
  track:
  - A 130-figure biography gap audit and a 10-section decolonization checklist
    (`78c1ee5963`, 2026-05-26).
  - An expansion readiness matrix and prompt quality gate (`b437e812ef`, 2026-06-29).
  - Epic `#4431` ("History and biographies, era by era") opened on 2026-07-05.
  - A fail-closed biography readiness ledger (`50fd757606`, 2026-07-10) and seminar pilot
    builds with calibrated LLM scoring (`2e18d29411`, 2026-07-19).
- **2026-08 to 2026-11 (`d2b18a5ae8`, `ba3c393142`) — Quiet period.**
  Active biography drafting paused while work focused on core infrastructure and lower-level
  tracks. Only small maintenance landed on biography checks: isolating BIO/LIT audit test
  fixtures (`d2b18a5ae8`, 2026-10-24) and retiring the dossier word-count gate
  (`ba3c393142`, 2026-10-31).

### December 2026: Story Format Reaches the Site

- **2026-12-18 (`b2ffeb0a1c`, `2706154ae9`, `30205da12e`, `2e1929a5f9`, `2a4d428782`) — Rewritten story version goes live.**
  Instead of shipping the older seminar-module layout, biographies moved to a dedicated
  story reader in Trail Post with a gated catalogue (`b2ffeb0a1c`) and a checked timeline
  preview of 395 figures (`2706154ae9`).
- The first two published lives went live the same day:
  - **Danylo Romanovych** opened the biography section (`30205da12e`).
  - **Vasyl Stus** was added hidden first (`2e1929a5f9`), then switched on as the second
    published life with links to published biographies on the home page (`2a4d428782`).
- Removal of the superseded biography track and empty history plans is tracked in `#13929`.

## Verification Notes

- Every commit in the older history can be checked on `main` with
  `git show -s --date=short --format="%h %ad %s" <sha>`.
- Some pull requests named above are closed and not merged: either a version was only compared, or its text came in
  with another pull request.
