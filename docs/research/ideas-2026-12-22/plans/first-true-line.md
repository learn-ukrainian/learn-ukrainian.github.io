# Plan: The first true line

Proposal: PR #14243. Status: plan for council review, then the operator's decision.

**Recommendation: build one page of approved lines first. Leave biographies and lessons unchanged until the
page works.** The proposal wanted to start on biography pages. Those pages are accepted and frozen, and only
three of the eight published people (Franko, Skovoroda, Stus) have a line in the chosen set.

## 1. What the user gets

A page called **«Що я вже можу читати?»** The learner chooses a level and sees real lines by Ukrainian
writers, with nothing simplified:

> **А Дніпро — це наш батько.**
> Богдан Лепкий · «З-під Полтави до Бендер»
>
> *Ти знаєш тут кожне слово.*

Tapping a word shows its stress, its dictionary form and a Word Atlas link if that page exists. At A1,
**«Перевір себе»** reveals a short English version. From A2 there is no English. Nothing is graded.

## 2. Smallest first version

- The page, with the lines that pass every check below. That is at most 29 of the 30: Skovoroda's line waits
  until we can name its translator.
- Lines are grouped by **level**, not by lesson.
- The chosen level is stored in the browser. No account is needed.

**Why level and not lesson.** The proposal's lesson numbers follow the new A1 edition. That edition has 55
positions and no built lessons (`site/src/data/arc-a1.json`). Visitors use the older course at `/a1-v1/`. I
looked for each word of the 17 A1 lines anywhere in that course:

| Result | Lines |
| --- | ---: |
| Every word form appears | 9 |
| At least one form is missing | 8 |

Missing forms include «мабуть», «вперше», «щастя» and «пам'ятаю». For those eight lines, «Ти знаєш тут кожне
слово» would be untrue today. They move to the first level where the claim holds, or wait for the new A1.

**Later:** lines on biography pages, one line at the end of each new A1 lesson, lines beside history lessons,
lesson numbers, a button that sends words to Practice, more than 30 lines.

## 3. Data it reads

| Data | Where | When |
| --- | --- | --- |
| Literary passages | `literary_texts` in `data/sources.db` | When lines are checked |
| Word forms and stress | `data/vesum.db`; ULIF tables in `data/sources.db` | When lines are checked |
| What the published course teaches | `curriculum/l2-uk-en/<level>/`, `curriculum.yaml` | When lines are checked |
| Approved lines | New file `site/src/data/first-lines.json` | When the site is built |

The databases are not in Git, so CI cannot repeat the source check. The worker runs it where the databases
are and puts the result in the PR. CI checks the approved file itself.

## 4. Work slices

| PR | Content | Files | Builder | Reviewer |
| --- | --- | --- | --- | --- |
| 1. Lines and checker | The approved lines, and a script that checks source, forms, stress and level | `scripts/readings/check_first_lines.py`, `site/src/data/first-lines.json`, `tests/test_first_lines.py` | Opus 5.6, from `find_lines.py` in the proposal | Neon |
| 2. The page | `/readings/first-lines/` in the Trail Post design, linked from `/readings/` | `site/src/pages/readings/first-lines.astro`, `site/src/pages/readings/index.astro`, one unit test, one browser test | Opus 5.6 | Neon |
| Later A. Biographies | A block of 3 to 5 lines per person | `site/src/trail-post/shell/StoryReader.astro`, `story.ts` | Opus 5.6 | Neon |
| Later B. New A1 lessons | One line after the last exercise | `scripts/build/fresh/assemble.py` and its contract | Opus 5.6 | Neon |

Astra writes the short Ukrainian page text before PR 2, and Neon reviews it. Neon also repeats the question
"who is speaking here?" for each line. A person then approves the list.

## 5. Acceptance tests

**PR 1**
- Each line matches its source passage exactly, apart from added stress marks.
- Every form is in VESUM. Stress comes from ULIF, or the entry states a reason.
- Every form in a line for level L appears in the published course up to the end of L. From B1, at most one
  word may be new, and it is marked.
- The test fails if a word is changed, an author or approval is missing, or a level is set too low.
- Every entry records who approved it and when.

**PR 2**
- Choosing A1 shows only A1 lines. Choosing A2 adds A2 lines.
- No English text appears on a line from A2 up.
- The page never shows the surrounding source passage.
- Everything works at 390 and 1,366 pixels wide, by touch and by keyboard, without sideways scrolling.
- With storage blocked, the page still works and simply forgets the level.

There is no answer checking, because nothing is graded. No model runs on the page.

## 6. Effort

| Work | Worker-hours | Pool |
| --- | ---: | --- |
| PR 1 | 3 | Claude b |
| PR 2 | 3 | Claude b |
| Page text | under 1 | Codex (Astra) |
| Reviews | 1 | Gemini (Neon) |

One person also has to read about 30 lines with their context.

## 7. Dependencies, risks and decisions

- **A line can be right in language and wrong in context.** The proposal replaced seven lines for this reason.
  Hence the second reader and the human approval; nothing is published automatically.
- **My course check is only a first filter.** It looks for word forms anywhere in the module files, not for
  whether they were taught. PR 1 must do better, and must cover A2 to C2, which I did not check.
- **The readings section is being rebuilt (#14078).** Its owner must agree to the address. That issue leaves
  graded readings for later, so this page must stay a separate, small list.

**Operator decides:** who approves the lines; first publication of the page; later, any block on accepted
biographies.

## 8. Proposed slot

First of the four ideas, once biographies, history, A1 and KubeDojo have their workers. It supports two of
those priorities: it leads readers to our writers and gives the new A1 lessons a ready ending.
