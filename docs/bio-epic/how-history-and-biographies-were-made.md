# How the History Lessons and Biographies Were Made

This note answers how the history lessons and biographies were built from the repository's
first commit on 2025-11-28 through 2026-12-18, and records the single-biography process as
of 2026-12-24.

History came first; biographies came later. The legacy biography track and empty history plans
are scheduled for removal under `#13929`, so this page cites Git commits rather than legacy
file paths that will vanish.

## Short Version (for People Who Ask)

> Each life is written from real historical sources, never Russian ones. Readers from three
> different AI families test it blind for clarity, a separate model checks every sentence
> against its source, and a Ukrainian editor reads it last. Two models from different companies
> compare the finished page with its sources once more. The page and its Markdown file go
> through a final review, and a life that passes it goes live.

## Timeline: 2025-11-28 to 2026-12-18

Every period below cites at least one commit that resolves on `main`.

| Period | Milestone | Commits |
| --- | --- | --- |
| 2025-11-28 | Repository starts as `curricula-opus` (same repo) | `704a44d376` |
| 2025-11-30 | First course plans (biographies only planned entries) and first six written B2 history lessons | `6d87019a9f`, `15dc7d0fd8` |
| 2025-12-13 – 2025-12-19 | Early literature lessons on Ivan Kotliarevskyi and Hryhorii Kvitka-Osnovianenko | `19d8fe9eda`, `0778430d13` |
| 2025-12-24 – 2025-12-25 | Planned biography block moves B2 to C1 (25 to 65 modules); early literature lessons archived; lightly edited Kvitka reissue and C1 biography template added | `54cb3f746f`, `d219bc7dab`, `7f02facce8` |
| 2025-12-30 – 2025-12-31 | 36-lesson chronological B2 history sequence (lessons 71–106) written | `b14ffdceb2`, `f60416f1df` |
| 2026-01-14 – 2026-01-18 | Dedicated `b2-hist` and `c1-bio` tracks, chronological reorder, `c1-hist` plan | `37899a0efa`, `e426b51348`, `3f8e622de2` |
| 2026-02-27 – 2026-02-28 | Tracks renamed (`bio`, `hist`, `istoriohrafiia`); Gemini batch bio builds | `74c33b6180`, `fecb312801`, `f45d5220c0`, `c7f45674df` |
| 2026-03 – 2026-04 | V6 plan conversion, artifact clean-ups, 12 research-only seminar tracks archived | `e1b357570a`, `be67f1a2f8`, `eb31032451` |
| 2026-05 – 2026-07 | Gap audit, decolonization checklist, readiness gates, epic `#4431`, seminar pilots | `78c1ee5963`, `b437e812ef`, `50fd757606`, `2e18d29411` |
| 2026-08 – 2026-11 | Quiet period; light maintenance on audit fixtures and gates | `d2b18a5ae8`, `ba3c393142` |
| 2026-12-18 | Rewritten story reader opens; Danylo Romanovych and Vasyl Stus published | `b2ffeb0a1c`, `2706154ae9`, `30205da12e`, `2e1929a5f9`, `2a4d428782` |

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

## How One Biography Is Made

*Snapshot as of 2026-12-24.*

1. **Sources first.**
   Letters, memoirs, documents, and scholarly work for the person are collected before
   writing starts. Russian-language sources are never used. Page numbers, names and titles are
   looked up in the opened source here, once; a mistake found later is corrected everywhere at
   the same time.
2. **Writing.**
   One model writes the life as a true story for adult readers (B2–C1), with source notes
   attached to the story's paragraphs naming their historical sources (in the published
   pages, each paragraph carries source notes or shared source references). Danylo
   Romanovych's writer was picked through a blind contest of three writers; Vasyl Stus was
   written by GPT-6.3 Astra. Avoid chopping the story into micro-paragraphs. Fold a brief lead-in
   into the quotation or scene it introduces, and group routine transitions into paragraphs of
   two to four sentences. Aim for Danylo Romanovych’s rhythm of about five story paragraphs
   per reading minute.
3. **Blind readers.**
   Three models from different companies read only the text, each playing a reader —
   including one playing someone raised abroad in a Ukrainian family without Ukrainian
   schooling — and mark where they got lost, lost interest, or felt the text sounded
   translated, preachy, or cold. Vasyl Stus took four rounds.
4. **Fact check after every rewrite.**
   A model from another company checks each sentence against its cited source. What is added
   after the first text (sentences, captions, dates, map cards) is checked at once, with the
   source open.
5. **Ukrainian editor.**
   A final independent reader reads the whole text as a demanding Ukrainian editor.
6. **The page.**
   The reader brings together the map and timeline, sources beside the story, a small
   dictionary with stress marks, and pictures with author and licence.
7. **Into the site, hidden.**
   The checked text goes into the site data word for word, with tests, and a model from a
   different family reviews it before merge.
8. **Every statement against its source.**
   Before publication two models from different companies, neither seeing the other's list, open
   each cited source and compare it with every statement of the finished page: story, notes,
   cards, timeline, map and family tree. One model alone misses about a quarter of the faults; the
   numbers, and the table that each release continues, are in
   [How True Are the Published Lives and History Lessons?](quality-of-lives-and-lessons.md).
   In the four lives published together on 2026-12-24 (Dashkevych, Vyshnevetskyi,
   Kostiantyn-Vasyl Ostrozkyi, Kosynskyi) one model compared 1,241 statements and named 16 wrong
   ones, 26 that said more than their source, and 34 with a wrong page number or a damaged
   quotation. Typical faults were a fact credited to the wrong historian, a guess told as
   a fact, and a date taken from a letter for the date of the event. The editor opens each
   passage again before changing anything, because the checker also errs, and then corrects
   every field that repeats the statement.

   This step is fixed since 2026-12-24. A record in the repository names who compared what, and CI
   refuses a public page, or a later change of a sentence, without it. The order for the checker, the
   two commands and what the record does not prove:
   [Every Statement Against Its Source](source-check.md).
9. **Final review and publication.**
   New biographies and corrections to published lives both go through the rendered-page
   review below, and repeat it on the corrected revision. Since 2026-12-23 a life that has
   passed it goes public without a further approval.
   - *First publication:* a small pull request sets `published`, adds the `whats_new` note
     and puts the person into `series.json`. The record of step 8 comes with it. The shared test `trail-post-bio-series.test.ts`
     checks every life, hidden or public, so a new life brings no test file of its own.
   - *Correction of a public life:* its date in `whats_new` and its place in `series.json`
     stay as they are.

   The CTO then publishes the merged revision, and the live page and its Markdown
   counterpart are checked. A public page names no model and says nothing about how it was
   made or what its makers could not find.

### Final rendered-page review

1. Build the production site from a clean checkout. Record the full commit SHA of the
   revision actually built. Serve that build on localhost and open both the biography
   and its generated Markdown file.
2. Expand every story section, including the notes and exercise sources. Save full-page
   screenshots at desktop (1440 px wide) and phone (390 px wide), the expanded DOM,
   the visible text and the Markdown. Keep them with the revision and the review report.
3. Check links and fragment targets, image loading, browser console errors and axe
   accessibility results. Inspect both captures for clipping, overlap, image crops and
   legibility. Record failures and anything the checks could not settle.
4. An independent Ukrainian editor reads both formats, inspects both captures and uses
   Sources to check the language and citations. The editor follows each note back to
   the story or exercise and looks for missing attributions and internal editing notes.
   If a capture cannot be viewed, the visual review stays open.
5. After corrections, rebuild and repeat the review on the new revision. A real fault
   holds back that page only; the others go out.

### Independent reader review after publication

*Added 2026-12-21.* After an outside reader's review of the published series found problems
— quiz-style «Після розповіді», missing stress marks, and duplicated apparatus — that the
in-pipeline reviews had passed, each live biography gets a separate reader review after
deployment.

As a standing post-deploy step, an independent Gemini Neon reader using the
outside-the-repo `ukrainian-tutor` instruction set (skill) reads the live deployed
biography as a rendered page at phone (390 px) and desktop (1280 px) viewports with
folded sections opened and the map shown, alongside the `.md` Markdown export for exact
quotes, and compares the live page with the series exemplar (Danylo Romanovych). Findings
go back into that biography's next fix PR, and shared template defects are fixed once in
the shared template.

- **When.** Every time a biography goes live or changes live, after the Pages deploy,
  review both the live page and its Markdown (`.md`) version.
- **Who.** A Gemini Neon reader with web access and only the `ukrainian-tutor` instruction
  set — no project brief, plans, rules, or review history — so it reads like an outside
  reader.
- **What it looks at.** The story, «Після розповіді» (open questions, not recall checks),
  the glossary stress marks, the sources apparatus, and leftover export text.
- **What happens to findings.** Each finding goes on the biography's issue and is fixed
  like any other finding. A finding that repeats across pages goes into the writer brief
  and, where it can be checked mechanically, into the series check.

## How One History Lesson Comes to the Site

The history lessons use the same design as the biographies. An approved lesson page is imported
into data; the import stops if a word, stress mark, link or picture would change. The steps and the
shape of the data are in [`site/src/trail-post/history/README.md`](../../site/src/trail-post/history/README.md).
Before `published` is set, every statement is compared with its source, as in step 8 above:
[Every Statement Against Its Source](source-check.md).

## Verification Notes

- Every commit SHA above can be verified on `main` with `git cat-file -e <sha>` and
  `git show -s --date=short --format="%h %ad %s" <sha>`.
- Legacy track and audit file paths are deliberately omitted here so that the removal under
  `#13929` leaves this history note accurate and path-free.
