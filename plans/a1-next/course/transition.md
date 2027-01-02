# Can someone learn the next thing in Ukrainian?

Use the [four columns in the course map](README.md#how-english-disappears) separately. Teach a direction by showing the action. Give it again with help. Change the task so that copying the demonstration no longer works. Return to it later without the English cue. Do the same for a meaning, a correction and a grammar explanation, recording each in the [teaching history](progression.md).

## What the learner needs along the way

Each row adds a small family of **meanings to understand**. Select the actual wording from verified usage at detailed planning. Earlier language keeps doing work. Recognising a command does not authorise a writer to ask the learner to form one.

| A1 | Add to the language of learning | A different way to show understanding |
| --- | --- | --- |
| 1–6 | Listen, repeat, look, read, write. Letter, sound, word. | Move from hearing to writing on cue. Return to an oral phrase in print once its letters are available. |
| 7–12 | Ask, answer, again, more slowly. Question, answer, speaker. | Request a replay and answer for someone else. |
| 13–18 | Choose and match. One, several, same, different. | Match a changed description after the pictures switch places. |
| 19–24 | Complete, check, try again. Example and ending. | Repair a choice using an ending after the model is hidden. |
| 25–30 | Find, show, here, there, where and in which direction. | Distinguish the place in a note from a destination without relying on an arrow. |
| 31–36 | Compare, before, now, earlier, later. Person, gender and number. | Use the requested point of comparison to check a past account. |
| 37–42 | Put in order, first, then, why and because. | Change a sequence and identify the cause of the change. |
| 43–48 | Replace, keep, change. Form, request and command. | Act on a correction that preserves one part of a phrase and changes another. |
| 49–54 | Read the table, follow the example, say it another way. | Apply a short illustrated explanation to a different person. |
| 55–60 | Possible, necessary, already and still. | Work out which part of a reply still needs attention. |
| 61–66 | Main idea, detail, leave out and add. | Recover a missing fact from a second source. |
| 67–72 | Bring together the instructions for listening, comparing, correcting and checking. | Follow several familiar directions in a different order with no new review language. |

| A2 | Extend comprehension to… | Evidence before removing the next support |
| --- | --- | --- |
| 1–8 | Simple definitions, classes and identifying features | Use a definition to choose between close alternatives. |
| 9–16 | Ownership, quantity and the changing part of a word | Identify the part affected in a different phrase. |
| 17–24 | Recipient, intention, clarification and a polite alternative | Revise a request for a different addressee. |
| 25–32 | Direction, repetition, sequence and exceptions | Follow changed directions despite a familiar visual layout. |
| 33–40 | Similarity, opposition and degrees of comparison | Explain a distinction using a known word or an opposite. |
| 41–48 | Activity, result and a change of focus | Change the interpretation of a second account using a short explanation. |
| 49–56 | Speaker, source, cause and purpose | Separate what happened from why someone did it. |
| 57–64 | Usual and possible forms, alternatives and reasons for a correction | Use feedback on one example to repair a second without translation. |
| 65–72 | A genuinely unfamiliar point explained through known language | Apply it to a new case, understand the correction and retry. |
| 73–80 | A second new point with different examples and support | Repeat the full process without borrowing the earlier layout or explanation. |

## When a number is useful

Keep the existing [course policy](../../../scripts/curriculum/pedagogy_config.py) in force. A1's editorial bands use cumulative vocabulary when available and module order otherwise. The [older outline's thresholds](../../a1-course/immersion.tsv) refer to a different sequence. Do not equate old and new lesson numbers, relax a constraint or infer comprehension from a percentage. At a comparable stage check the old minima too, keeping ordinary and review lessons separate. Bring any mismatch back before accepting a group.

For A2 the current policy uses module numbers. The minimum Ukrainian shares are 75% for 1–3, 85% for 4–20, 90% for 21–50 and 95% from 51. Our proposed final two blocks go further. By 65 the entire learning path must work in Ukrainian. In 51–64 confine any residual English to a vocabulary gloss or a first-use term where allowed. Check the actual band and its language restrictions, including the treatment of examples and headings.

Compare groups at a similar vocabulary and teaching stage against the available reference ranges, including the public Ukrainian Lessons Podcast. Separate spoken from written material and reviews from new teaching. Retain the group, word-count basis, range, sample size and unmatched items. Compare like with like, including vocabulary lists on both sides or neither. Inspect the default view and the help path separately. If a group lags, locate the English doing work the learner can now do in Ukrainian. Repair the explanation or teach the missing direction earlier. Adding words to improve a ratio teaches nothing. There is no measured range for this proposed sequence yet.

## Two different tests near the end of A2

**Trial at 67.** Assume the learner can follow the earlier directions and comparisons, read a compact table, use familiar cases and verb contrasts, recognise the grammar labels in the explanation, and follow a reason for a correction. Give the trial writer a list of the exact forms, senses and instructions assumed, separately from anything demonstrated. Reserve one untaught distinction, for instance the effect of leaving repeated material out of a second clause. Confirm it is genuinely new before choosing it. Keep the vocabulary familiar.

**Return at 75.** First check the earlier distinction after a delay. Then teach a different unfamiliar point, for instance how deliberate repetition changes the force of a reply. Use a different context, voice and visual arrangement. A review of the first point alone tells us nothing about learning the second.

For both, require a fresh application before showing a solution. Include a plausible wrong turn, an explanation of what went wrong, a second attempt on changed material and a way to check it. A correct guess or a retry with the answer still visible gives insufficient evidence. Test the help path even if the first response was right.

Inspect headings, examples, captions, audio, transcript, instructions, visible and accessible control names, empty states, wrong choices, hints, answer reveals, retries and final summaries. Compare with the instructional inventory in `plans/a1-next/teaching/language-of-learning.md` and the component audit in `plans/a1-next/teaching/media-and-components.md` on [the teaching draft](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/15339). Check each actual route before using it as evidence of immersion.

Three places to test first on the current site are particularly easy to miss.

- [FillIn](../../../site/src/components/FillIn.tsx#L188-L194) can show Ukrainian feedback and still select an English empty-choice label outside A1. Check what a screen reader announces as well as what is visible.
- [MatchUpAloud](../../../site/src/components/MatchUpAloud.tsx) passes a fixed English setting to the matching task and its help. [Cloze](../../../packages/activity-kit/src/components/Cloze.tsx#L264-L295) depends on the language flag it receives. Test the help path in both.
- [StressWords](../../../site/src/components/StressWords.tsx#L9-L60) has English feedback and five ordinal labels. Test a word stressed on the sixth vowel as well as a long word stressed earlier. The limit concerns the position of the stress.

If a control sends the learner back into English, identify it for repair before claiming full immersion.

The first trial can test whether the writing works under stated assumptions. Only the completed preceding sequence and fresh learner attempts can establish whether the transition actually works. Trace a failed step back to the earliest missing prerequisite, teach it there and try again with different material.
