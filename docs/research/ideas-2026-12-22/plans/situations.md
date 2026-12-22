# Plan: Situations, Two lives, Dojo to lab

Proposal: PR #14246, which holds three separate ideas. Status: plan for council review, then the operator's
decision.

**Recommendation: build Situations now, in Practice only. Build Dojo to lab as one small KubeDojo PR. Do not
start Two lives yet.**

## 1. What the user gets

### Situations

The learner opens **«Ситуації»** in Practice and chooses **«Лікар»**. A picture shows a week with work bags on
Monday and Thursday. The receptionist asks:

> — Добрий день! У понеділок о дев’ятій можна?

The learner taps one of two full replies:

> — Добрий день! Я працюю. У середу можна?
>
> — Добрий день! Я працюю. У четвер можна?

Thursday clashes with the picture, so the reminder **«У четвер я працюю.»** appears and the learner tries
again. Wednesday moves the conversation on: **«У середу о другій є час.»** It ends with **«Записано. До
побачення!»**

**There is no English inside a situation** (operator decision). This covers text, buttons, picture
descriptions and messages for screen readers.

### Dojo to lab

KubeDojo's Daily Dojo is in English. After missing a question about copying and moving files, the learner sees
**Try it in a terminal**, which opens the exact step of the lesson exercise.

### Two lives

Two biographies side by side at an event both people lived through. This comes later.

## 2. Smallest first version

- **Three conversations:** clinic, directions and coffee, each with two versions. Astra has already written
  them and checked all 50 word forms.
- **Its own page,** `/practice/situations/`, opened from a card in Practice.
- **Required lessons shown as links** before the conversation starts. The proposal has learners tick off
  finished lessons. Three conversations do not need that.
- **A speaker button on each line,** using the device's Ukrainian voice. If the device has none, the button is
  hidden. The text is always visible, so nobody is blocked.

**Later:** conversations inside lessons, lesson tick lists, recorded voices, more A1 topics, B1 and B2.

The proposal's first lesson embed is in `checkpoint-time-nature`, an accepted A1 module. It is frozen, so
embedding should start with the new A1 edition instead.

**Two lives waits** until at least 12 published biographies give six supported pairs. Eight are published now,
and the proposal found no shared exact year between them.

## 3. Data it reads

| Part | Data |
| --- | --- |
| Situations | Three YAML files from the proposal; six new pictures; progress in the learner's browser |
| Dojo to lab | `src/data/daily/ztt-module-0.3.ts` and headings on the published lesson page |
| Two lives, later | `site/src/data/bio/entries/*/entry.json` |

## 4. Work slices

| PR | Files | Builder | Reviewer |
| --- | --- | --- | --- |
| 1. Conversations and checker | `site/src/data/situations/{clinic,route,coffee}.yaml`, `site/src/lib/situations.ts` (format and checks), one unit test | Opus 5.6 for code; Ukrainian text by Astra, unchanged | Neon |
| 2. Pictures | Six images in `site/public/images/situations/` | Astra (art) | Neon |
| 3. Player and page | `site/src/components/practice/SituationPlayer.tsx`, `site/src/pages/practice/situations.astro`, one card in `site/src/components/practice/CoursesTrack.tsx`, unit and browser tests | Opus 5.6 | Neon |
| 4. Dojo to lab (kube-dojo) | `src/data/daily/types.ts`, `src/data/daily/ztt-module-0.3.ts`, `src/scripts/daily-player.ts`, `tests/daily-e2e.mjs` | Opus 5.6 | Neon |
| Later. Lesson embed | `scripts/pipeline/config_tables.py`, `scripts/generate_mdx/core.py` | Opus 5.6 | Neon |

The player gets its own component because `LexiconPractice.tsx` already has 6,677 lines. In PR 4 the author
writes one link by hand in the pack. The proposal's skill matching is worth building only if the link proves
useful.

## 5. Acceptance tests

**PR 1:** the build fails on a missing next step, an ending nobody can reach, a loop other than "try again", a
word form not in the required lessons, or any Latin letter in text the learner sees or hears.

**PR 2:** each picture shows exactly the days, places or items in its teaching notes. A reviewer who sees only
the picture and the question can pick the right reply.

**PR 3**
- **Answers are checked by rule:** the tapped reply's ID is compared with the script. No model takes part.
- A test plays every path through all six versions to the end.
- A wrong reply keeps the picture, shows the reminder and allows another try. The score counts only first
  attempts.
- A test reads the whole player, including labels for screen readers, and fails on any English, even when the
  site is set to English.
- Leaving and coming back resumes at the same turn. With storage blocked, the conversation still works.
- At 390 and 1,366 pixels wide, picture, question and replies fit without sideways scrolling, and buttons are
  at least 44 pixels high.
- With no Ukrainian voice, no dead speaker button appears.

**PR 4:** the link appears only after a miss and never while a closed-book review is still open. It opens an
existing heading. Following it changes no score or review date. Checked on phone and desktop.

## 6. Effort

| Work | Worker-hours | Pool |
| --- | ---: | --- |
| PR 1 | 2 | Claude b |
| PR 2 | 3 | Codex (Astra) |
| PR 3 | 4 | Claude b |
| Reviews | 1 to 2 | Gemini (Neon) |
| PR 4 | 2 | Claude b |

Situations alone (PRs 1 to 3) is about 9 worker-hours before reviews.

## 7. Dependencies, risks and decisions

- **The picture carries the meaning.** If it is unclear, the exercise is unfair. That is why PR 2 is tested
  before the player is finished.
- **Device voices differ in quality.** Recordings are better but need speakers. Text on screen keeps the first
  version usable either way.
- **Tapping a reply is not speaking.** We should promise practice in understanding and choosing, no more.
- **Daily Dojo has no visitor statistics by design.** Only a trial with learners can show whether PR 4 helps.

**Operator decides:** the first voice (I recommend the device's own); first publication of the page; later, any
lesson embed.

## 8. Proposed slot

Situations comes third of the four ideas, after A1 has its workers, because it needs Astra's time for the
pictures and A1 content needs Astra too. Dojo to lab can go into the KubeDojo lane whenever a worker is free.
Two lives waits for more biographies.
