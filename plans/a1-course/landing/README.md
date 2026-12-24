# The new entrance of the A1 course

Two designs, both hidden. The page `/a1/` stays as it is until one of them is chosen.

| Design | Page | Idea |
| --- | --- | --- |
| 1. The way | `/preview/a1-entrance-way/` | The form of the lives and the history entrance: the first lesson, how a lesson goes, what one can do after the course, a line of the units, then one unit below the other. A unit with open lessons shows them; a unit to come opens to show its list. |
| 2. The stamp sheet | `/preview/a1-entrance-stamps/` | The first lesson comes first. Below it stand how a lesson goes and four things one can do after the course. The whole course is one sheet of stamps; each stamp says what one can do after the unit and opens to show its lessons. |

The code is in `site/src/trail-post/a1/`. Both designs share the data, the words and the memory for the last lesson.

## Where the content comes from

- **Units and lessons:** `../lessons.tsv`. A unit's goal is the first sentence under its heading in `../outline.md`. A
  unit without a goal stops the build.
- **Open or coming:** a lesson opens by itself when `site/src/data/a1/lessons/lesson-NN/lesson.ts` exists, the same
  rule that gives it a page. The sentence under the start button and the "1 of 9 open" of a unit are counted from this.
- **What one can do, how a lesson goes:** `site/src/trail-post/a1/words.ts`. The Ukrainian sentences are the examples in
  `lessons.tsv`; only their English is written there.
- **Coming back:** the browser keeps one number, `lu-a1-course:last-lesson`. Nothing is sent. The page forgets it on request.

## Pictures

All come from the art register. **Unit 12, Health and help, has no drawing there**; it shows a small ornament instead.
Three drawings fit only loosely: two speakers at a dulcimer for unit 2, three sheep for unit 3, a hand painting
a jug for unit 6. Better ones would be two people who meet, a family photo and a morning at home.

## What a first reader said

On 2026-12-24 Gemini 4 Neon read a first version of both pages as a beginner would and preferred the stamp sheet: calmer,
half as long, and the first lesson cannot be missed. After that reading:

- Both: a unit says "1 of 9 open" and not "Open"; "free, no account" stands under the start button; "A1" is no longer
  used without an explanation; the captions are larger.
- Design 1: the start is a filled button; units to come are folded; the greeting for beginners is gone for somebody who
  comes back; six examples in place of eight.
- Design 2: it shows four Ukrainian sentences; an opened unit to come says that its lessons are not open yet.

Left open, because the unit goals belong to `../outline.md`, a plan that needs approval to change. Better English for five of them:

| Unit | Now | Better |
| --- | --- | --- |
| 1 | Read, write and say your first sentences. | You read, write and say your first sentences. |
| 6 | You tell what you do and when. | You talk about what you do and when. |
| 8 | You tell what happened. | You talk about what happened. |
| 13 | You invite, congratulate and talk about traditions. | You invite people, send good wishes and talk about traditions. |
| 14 | You put everything together, almost only in Ukrainian. | You put everything together, almost entirely in Ukrainian. |

The reader also asked for sound beside the Ukrainian sentences. There are no recordings of them yet.

## What other courses do

Read on 2026-12-24. The pages of Deutsche Welle (Nicos Weg) and NHK (Easy Japanese) could not be opened from here.

| Course | What it does | What we do |
| --- | --- | --- |
| [LearnNoW, NTNU](https://www.ntnu.edu/learnnow) | Says in one line what it is, for whom, and that it is free. Its first step is a guide, not a lesson. | The same one line. The first step is the lesson itself. |
| [Language Transfer](https://www.languagetransfer.org/) | No account and no advertising, and it says so. It opens with praise from users and does not say what a lesson is like. | One sentence on "free, no account"; no praise; a lesson is described in five steps. |
| [Ukrainian Lessons](https://www.ukrainianlessons.com/thepodcast/) | "If you are a beginner, start with season 1": one clear step. Around it stand a sale and a countdown. | One clear step and nothing beside it. |
| [Talk To Me In Korean](https://talktomeinkorean.com/curriculum/) | A one-line goal for each course. The lessons are counted in large numbers. | A one-line goal for each unit; no totals. |
| [Dreaming Spanish](https://www.dreaming.com/spanish) | One button, but no list of lessons before it. | The whole course is in view, with what is open. |

None of these pages says anything to a learner who comes back without an account.

## When one design is chosen

1. Move it to `/a1/`, take off `noindex`, and delete the other design with its styles and page.
2. Give the lessons their public address in `lessonHref` (`course.ts`).
3. Let the lesson page call `rememberLesson(lesson.number)` from `last-lesson.ts`. Until then only a click on this page
   is remembered, not a step from one lesson to the next.
4. In the shared menu and footer, "A1" and "Course map" still lead to the earlier course.
5. Add the page to the browser tests in `site/e2e`.
