# Changes from v5 to v6

Version 6 is [v5](../a1-plan-v5/a1-plan-v5.md) with the five changes proposed in [#14110](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14110#issuecomment-7932009886). It is a proposal and needs the owner’s approval. v5 is untouched.

**Read the whole plan on one page in [one-page.html](one-page.html).** It holds the plan, a table of all 64 lessons, the North Stars and every lesson in full. New text is green and v5 text that goes is struck through in its old place.

## The five changes

| | v5 | v6 |
|---|---|---|
| 1. Lesson 1 opening | “The first minute”, an English introduction to the language with a song, school and science, and roughly a thousand years of history. | The section is gone. “The lesson opens with the first voice and the first two letters.” |
| 2. Extra practice | “Translation belongs in optional workbook practice.” | Every lesson has its own section on the page after the main flow, with 20 to 26 more items. Translation belongs there. |
| 3. Lesson dictionary | A beginner card for each practised word. This stays. | Every lesson also ends with a dictionary of its words, each with stress, meaning and audio. |
| 4. Nothing folded away for learners | “Leave the historical detail in an expandable teacher note” and “a separate aligned English reveal”. | “Nothing is folded away for learners.” Only the teacher part may fold. |
| 5. Credit | Two Oho! sources “inform the Oho! move from letters and hand to word and phrase”. | Anna Ohoiko’s Ukrainian Lessons videos and podcast are credited at the point of use and her book is recommended. Lessons are never presented as based on it. |

“Two ways through the same page” keeps its v5 text and is marked “open: teacher part shape to be decided after lesson 1”.

## Activity types

The first draft of v6 gave its exercises invented names such as “Hear and point”. Those are gone. All 275 lines of extra practice, 1,438 items, now start with the exact name of an activity type we already have. Each lesson also names the types for its worked choice and its independent change. The rules and a table of where each type is used are in [Activity types in the lessons](a1-plan-v6.md#activity-types-in-the-lessons).

One type is new, `dictation`. No existing type lets a learner type what they hear and then checks the letters.

## Changed files

| File | Change |
|---|---|
| `one-page.html` | New. The whole plan with the differences marked. Generated from the v5 and v6 Markdown. |
| `a1-plan-v6.md` | Renamed from `a1-plan-v5.md`. Version line, plan-wide rules for the five changes, the activity types section, a `dictation` row in the inventory and the mark on the open teacher part. |
| `north-stars.md` | No longer says L01 contains a language introduction. |
| `lessons/lesson-01.md` | “The first minute” removed. Also the changes below. |
| `lessons/lesson-01.md` to `lesson-64.md` | Types by step, the extra-practice section, where translation belongs, the credit line and links to `a1-plan-v6.md`. |
| `CHANGES.md`, `PROVENANCE.md`, `SHA256SUMS` | Written for v6. |

`learner-progression.md`, `media-map.md`, `standard-map-v5.md` and `ukrainian-checks.md` are byte-identical to v5, including their v5 names and titles.

## Left as it was

- Answers and transcripts that appear after an attempt. They are part of the exercise, not folded content.
- English that can be recalled for a released Ukrainian control. This is an interface label.
- The collapsible inventories in the specifications and the learner progression. Writers read these, learners do not.
- Oho! as a comparator for reviewers in the L01 North Star. It sets a quality bar and is not a source for the lesson.
- The v5 lists of suggested activity types in each lesson.
