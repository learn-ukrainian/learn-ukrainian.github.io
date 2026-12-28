# The new entrance of the A1 course

Chosen on 2026-12-24: design 1, the way. It stays close to the entrances of the lives and of history. The page is
public at `/a1/` together with lesson 1 at `/a1/lesson-01/`. The earlier 55-module A1 course stays open at `/a1-v1/`,
and `/preview/a1-entrance-way/` and `/preview/a1-lesson-01/` redirect to the public addresses.

From top to bottom: the first lesson, how a lesson goes, what one can do after the course, a line of the units, then
the units. A unit with an open lesson shows its drawing and its lessons. A unit to come is one row with a small
drawing, its name and its goal, and opens to show its lessons. On a phone the line of the units is left out, because
the rows below it are an overview themselves, and three of the six examples of what one can do are shown.

The code is in `site/src/trail-post/a1/`. The other design, a sheet of stamps, is kept in [`design-2/`](design-2/README.md).

## Where the content comes from

- **Units and lessons:** `../lessons.tsv`. A unit's goal is the first sentence under its heading in `../outline.md`. A
  unit without a goal stops the build.
- **Open or not:** a lesson opens by itself when `site/src/data/a1/lessons/lesson-NN/lesson.ts` exists, the same
  rule that gives it a page. The sentence under the start button and the "1 of 9 open" of a unit are counted from this.
- **What one can do, how a lesson goes:** `site/src/trail-post/a1/words.ts`. The Ukrainian sentences are the examples in
  `lessons.tsv`; only their English is written there.
- **Coming back:** the browser keeps one number, `lu-a1-course:last-lesson`. Nothing is sent. The page forgets it on request.

## Pictures

All come from the art register, `site/src/trail-post/art/register.json`. A unit without a drawing stops the build. The
fold at the end of the page names the museum object behind each drawing, from the same register.

Four were drawn for this page, each by day and by night, after objects in the Ivan Honchar Museum:

| Unit | Drawing | Object | Replaces |
| --- | --- | --- | --- |
| 2 | Two people meet at a wattle fence | [Folk painting by Mariian Pryimak, 1983](https://honchar.org.ua/collections/detail/2359) | two speakers at a dulcimer |
| 3 | A family photo in a carved frame | [Folk painting by Panas Yarmolenko, 1941](https://honchar.org.ua/collections/detail/1180) | three sheep |
| 6 | A rooster, an alarm clock and a cup | [Watercolour by Nadiia Bilokin, 1980s](https://honchar.org.ua/collections/detail/2952) | a hand painting a jug |
| 12 | A pharmacy bottle, tea and a thermometer | [Glass bottle, early 20th century](https://honchar.org.ua/collections/detail/451) | a small ornament |

- The record of the bottle says only “bottle”. The raised letters on the museum’s photo read «АПТЕКА АДОЛЬФА МАРЦИНЧИКА
  ВЪ КІЕВѢ», the pharmacy of Adolf Martsynchyk in Kyiv. The drawing has no letters.
- The two people at the fence are the figures of `dulcimer-talk`, in a new scene.
- The painting for unit 3 shows a real family. The faces in our drawing are invented.

## What two readings changed

On 2026-12-24 Gemini 4 Neon read a first version of both designs as a beginner would and preferred the stamp sheet: calmer,
half as long, and the first lesson cannot be missed. After that reading:

- A unit says "1 of 9 open" and not "Open"; "free, no account" stands under the start button; "A1" is no longer
  used without an explanation; the captions are larger.
- The start is a filled button; units to come are folded; the greeting for beginners is gone for somebody who comes
  back; six examples in place of eight.

The better English for five unit goals was approved and is now in `../outline.md`. Length was one reason against
this design; on a phone 390 px wide the page with lesson 1 open is now 4,834 px long instead of 7,277.

On 2026-12-25 the same model read the finished page as a beginner. It confirmed the six Ukrainian sentences. After that
reading:

- A row says how many lessons the unit has and "not open yet" in place of "coming", has a visible button, and says
  once more inside that its lessons are not open yet. The page names the size of the course.
- The English of the steps is shorter. The drawings are clearer in small: a greeting that no longer looks like "stop",
  an hour hand that can be told from the minute hand, a pharmacy cross and tablets beside the bottle.
- The caption of the cover names both eggs, the horse of the day and the bird of the night.

Two of its proposals were not followed. "What you can do after the course" stays above the units, as in the chosen
design. The hand in the drawing of unit 2 is not mirrored: a right palm turned to the viewer has its thumb where it is drawn.

The reader also asked for sound beside the Ukrainian sentences. There are no recordings of them yet.

## What other courses do

Read on 2026-12-24. The pages of Deutsche Welle (Nicos Weg) and NHK (Easy Japanese) could not be opened from here.

| Course | What it does | What we do |
| --- | --- | --- |
| [LearnNoW, NTNU](https://www.ntnu.edu/learnnow) | Says in one line what it is, for whom, and that it is free. Its first step is a guide, not a lesson. | The same one line. The first step is the lesson itself. |
| [Language Transfer](https://www.languagetransfer.org/) | No account and no advertising, and it says so. It opens with praise from users and does not say what a lesson is like. | One sentence on "free, no account"; no praise; a lesson is described in five steps. |
| [Ukrainian Lessons](https://www.ukrainianlessons.com/thepodcast/) | "If you are a beginner, start with season 1": one clear step. Around it stand a sale and a countdown. | One clear step and nothing beside it. |
| [Talk To Me In Korean](https://talktomeinkorean.com/curriculum/) | A one-line goal for each course. The lessons are counted in large numbers. | A one-line goal for each unit; the totals stand in one sentence. |
| [Dreaming Spanish](https://www.dreaming.com/spanish) | One button, but no list of lessons before it. | The whole course is in view, with what is open. |

None of these pages says anything to a learner who comes back without an account.

## Public addresses (live since 2026-12-25)

1. Entrance: `/a1/` (`site/src/pages/a1/index.astro`), indexed and in the sitemap, with a link to `/a1-v1/`.
2. Lessons: `/a1/lesson-NN/` (`site/src/pages/a1/lesson-[number].astro` and `lessonHref` in `course.ts`).
3. `LessonPage.astro` calls `rememberLesson(lesson.number)` from `last-lesson.ts` on load.
4. Shared navigation, homepage, and footer link "A1" and "Course map" to `/a1/` (`a1-entry.ts`, `route-scope.ts`).
5. Browser checks in `site/e2e/a1-lessons.spec.ts` cover `/a1/` and every open `/a1/lesson-NN/`.
