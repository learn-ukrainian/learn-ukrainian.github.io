# Hello! · Second edit

The first version by Claude Opus 5.6 is preserved at [#14267](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14267), commit `6516d2af7040752381c49c85413fc457018d0f47`. The two previews share its components. GPT-6.3 Astra edited the second lesson.

## After the first reviews

The comparison below describes the [initial team edit](https://github.com/learn-ukrainian/learn-ukrainian.github.io/commit/35b99717817f2eb9fb6cc506aefffba8a23316e1). The nine steps, 52-minute estimate, vocabulary and exercises stay in place. These changes supersede the earlier media notes.

- Anna Ohoiko models “You”. Halia Raptova answers as “Friend” with [the greeting](https://commons.wikimedia.org/wiki/File:Uk-привіт.ogg) and [the reply](https://commons.wikimedia.org/wiki/File:Uk-добре.ogg). This is a practice exchange assembled from four separate clips. A refusal to an automated request did not establish that the podcast was unavailable to learners.
- Six individual sounds from Marta Jenkala’s [Read Ukrainian! 1.2](https://www.ukrainianlanguage.uk/read/unit01/page1-2.htm) replace the videos. The [shared controls](https://github.com/learn-ukrainian/learn-ukrainian.github.io/commit/daf22e6a1ae291ef5fbf7c936cd7fb870af326e5) show the order of the strokes in print before joined writing. A blank line lets the learner copy a word before checking it against the model.
- In step 5 the two places depend on who is speaking. The statement and question combine Raptova’s [first word](https://commons.wikimedia.org/wiki/File:Uk-мама.ogg) and [second word](https://commons.wikimedia.org/wiki/File:Uk-тут.ogg). We trimmed silence, adjusted levels and shaped the pitch of the second word with Praat to illustrate a fall and a rise. These are edited demonstrations. A listener still needs to check the cuts and the intonation.
- Shtooka Project recordings by Halia Raptova and Nicolas Vion, [CC BY 3.0 US](https://creativecommons.org/licenses/by/3.0/us/). The lesson uses MP3 copies. For the question pattern see Marynenko (2021), p. 29, Sources record `uni-ukrmova-punctuation-marynenko-2021_s0048` and Правопис 2019 § 156. The СУМ-20 mirror gives “у цьому місці” for тут and “у тому місці” for там.

## What stayed in the initial edit

Both versions teach the same six letters in the same three pairs, six reading words and three spoken phrases. All six letter videos, the drawing library, all nine tile answers and the six core typing prompts remain. Both have 19 exercise blocks. The estimate moved from 55 to 52 minutes.

**72% of the original page and data lines remain unchanged** (376 of 521). Comparing each original file with its team counterpart using `git diff --no-index --numstat` gives 140 of 212 lines in `lesson.ts`, 48 of 48 in `pictures.ts` and 188 of 261 in the Astro page. This counts markup, styles and comments. It excludes shared components, tests and plans, so it measures source overlap only.

## Changes by step

| Team step | Edit and reason |
| --- | --- |
| 1. Say hello | Give the greeting back before asking a question. Four separate turns let a learner play just the friend’s part. English cues keep Ukrainian spelling out of the first exchange. The old podcast requests returned 403 during testing. The publisher’s shorter recordings also offer slower takes for echoing. |
| 2. Your first word | Hear the word before meeting the letters. Join the same syllable twice and write the result from memory. The stress mark now gets an explanation when the learner needs to decide whether to copy it. |
| 3. Dad is there | Use the first half of “dad” to make “there”. Change only the person in the first sentence. Add a joined model of там so the new word gets written as well as read. |
| 4. Here or there? | Finish three syllables as real words. Find the missing vowel inside “here” and point to both places. Add a joined model of мак. Every reading word now has a model. |
| 5. At the gate | Swap the people between the first caption and the conversation. A memorised answer would put each person in the wrong place. One choice is true of the picture but answers a question about someone else. The feedback explains why. |
| 6. Write and type | Keep the two models and all six typing prompts. Recreate the changed picture on paper so copying leads to independent writing. |
| 7. Dictionary | Move the dictionary ahead of the check. Cover either side for recall and write a word without looking. |
| 8. Check yourself | End with a question to answer. Picking out a question mark alone no longer earns the point. Keep links back to practice. |
| 9. Your turn | End with two real places in the learner’s room and someone they would like to greet. Each caption accepts three subjects. Two flowers work for anyone who prefers to keep family out of the exercise. |
| Tomorrow and teacher notes | Recognise a fresh take of the greeting and answer it. All nine tile tasks now explain a useful sound, letter or word-order cue. The teacher can reuse the same questions across two pictures and hear whether the answers change. |

## Two readings

As a beginner I needed to know which button to press while playing one role. The directions now name the friend’s first line and reply. As a teacher I wanted a way to hear whether someone understood the place words. The new scene, swapped written captions and paired sketch questions give three chances to find out. The [plan](plan.md) lists the media limits and estimated timings. No learner timing study was run.
