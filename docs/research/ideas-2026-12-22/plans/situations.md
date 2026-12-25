# Plan: Situations, Two lives, Dojo to lab

Proposal: [saved here](../situations/proposal.md) (PR #14246), which holds three separate ideas. Approved to be built on 2026-12-23. Corrected that day for the
new A1+ course, and again after advice from GPT 6.3 Astra and Gemini 4 Neon.

**Result: none of the three conversations fits A1+ as written. With the wording below, all three do: «Кава» from
lesson 35, «Лікар» from lesson 54, «Де зупинка?» from lesson 87.** Dojo to lab stays one small KubeDojo PR. Two lives
waits.

## 1. What the learner gets

**Situations.** The learner sees a picture of a week with work bags on Monday and Thursday. The receptionist says:

> — Добрий день! У понеділок о дев’ятій є час. Можете?

The learner taps one of two full replies, «А в середу можна?» or «А в четвер можна?». Thursday clashes with the picture,
so «У четвер я працюю.» appears and the learner tries again. Wednesday moves the conversation on.

There is no English inside a situation: not in the text, the buttons, the picture descriptions or the messages for
screen readers.

**Dojo to lab.** After a missed question in KubeDojo's Daily Dojo, **Try it in a terminal** opens the exact step of the
lesson exercise.

**Two lives.** Two biographies side by side at an event both people lived through. It waits until at least 12 published
biographies give six supported pairs.

## 2. What fits A1+, and what to change

Every word form of all six versions was checked, by the script described in
[the first plan](first-true-line.md#3-how-to-repeat-the-check).

| Conversation | As written | What blocks it | Change | Then fits from |
| --- | --- | --- | --- | ---: |
| Кава | never | «карткою», «готівкою», «із собою»: this case is not taught. «Маленьку каву», «велику каву» come only at 90 | The customer orders first; milk or no milk; «Картка чи готівка?», as in the lesson 35 notes; no question about size | **35** |
| Лікар | never | «Записано» only | «Гаразд.»; the receptionist offers a time and the caller repeats it | **54** |
| Де зупинка? | never | «направо», «наліво», «дістатися» are not in the list; «до готелю», «біля вокзалу», «автобуса» need a case that is not taught | «праворуч», «ліворуч»; «Вибачте, де тут готель?»; answer the second question with a side | **87** |

**New wording**

| Кава (35) | Лікар (54) | Де зупинка? (87) |
| --- | --- | --- |
| — Добрий день! | — Добрий день! У понеділок о дев’ятій є час. Можете? | — Добрий день! Вибачте, де тут готель? |
| — Добрий день! Каву, будь ласка. | — Добрий день! У понеділок я працюю. А в середу можна? / А в четвер можна? | — Добрий день! Ідіть прямо, потім ліворуч. / … потім праворуч. |
| — З молоком чи без молока? | — Можна. У середу о другій. | — А де зупинка? |
| — З молоком, будь ласка. / Без молока, будь ласка. | — Так, у середу о другій. Дякую! / Так, у середу о першій. Дякую! | — Ліворуч. / Праворуч. |
| — Картка чи готівка? | — Гаразд. До побачення! | — Дякую! До побачення! |
| — Картка. / Готівка. | | |
| — Ось, будь ласка. | | |
| — Дякую! До побачення! | | |

The Thursday version of «Лікар» mirrors this one, with «о першій».

**After a wrong reply** the learner sees a short reminder and tries again: «О другій.» for the wrong time, «Ні, ліворуч —
вокзал.» or «Ні, праворуч — готель.» for the wrong side. The page shows it beside the map, outside the speech bubbles: a
stranger who asks the way does not correct the answer.

**Where the advisers differ**

| Point | Astra | Neon | Decision |
| --- | --- | --- | --- |
| Size of the cup | wait for 90 | «Велику чи маленьку?» as a phrase at 35 | Wait for 90. The adjective form is taught there. |
| Payment | «Картка чи готівка?», to understand only | «Карткою чи готівкою?» | «Картка чи готівка?». The lesson 35 notes teach it. |
| «Лікар», the ending | «Гаразд. До побачення!» | «Добре, чекаємо на вас!» (59) | «Гаразд.» Then it opens at 54. |

- **«Де зупинка?» can open earlier.** «Готель» (87) and «вокзал» (84) hold it back. With two places taught before lesson
  79, it opens at 79, where «зупинка» is taught.
- «Картка» and «готівка» are words to understand in A1+, not to use. Tapping a reply asks for understanding only.
- The map must show the crossing and the way the learner faces.
- The wording follows the advice, but nobody has reviewed the result yet.

## 3. What must change before building

1. **Take the new wording** and tie each conversation to an A1+ lesson number, not to modules of the old course.
2. **No device voice.** The earlier plan offered the browser's voice. A1+ shows a play button only when there is a
   recording, and does not record outside speakers. The first version has text and pictures. Sound comes with the
   approved A1+ audio: scene, dialogue, key phrases.
3. **Pictures: Astra makes them, as WebP,** the format the site already uses in `site/public/images/`. Astra keeps the
   prompt and teaching notes beside the data file. Three conversations in two versions make six pictures. Coffee now
   shows milk or no milk instead of a cup to take away.
4. **Not in the exam track.** The card moves from `CoursesTrack.tsx`, which is "Courses & Exams", to
   `VocabularyTrack.tsx`. A test fails if a situation appears beside the ЗНО / НМТ decks.
5. **The title «Ситуації» is not an A1+ word.** Add it to the course as a page title, or let the picture and the title
   of the conversation lead.
6. **Page and buttons say «ви»,** as the conversations already do.

## 4. Work slices

| PR | Files | Builder | Reviewer |
| --- | --- | --- | --- |
| 1. Conversations and checker | `site/src/data/situations/{clinic,route,coffee}.yaml`, `site/src/lib/situations.ts`, one unit test | Opus 5.6 for code, Astra for Ukrainian | Neon |
| 2. Pictures | Six WebP images in `site/public/images/situations/` | Astra | Neon |
| 3. Player and page | `site/src/components/practice/SituationPlayer.tsx`, `site/src/pages/practice/situations.astro`, one card in `VocabularyTrack.tsx`, tests | Opus 5.6 | Neon |
| 4. Dojo to lab (kube-dojo) | `src/data/daily/types.ts`, `src/data/daily/ztt-module-0.3.ts`, `src/scripts/daily-player.ts`, `tests/daily-e2e.mjs` | Opus 5.6 | Neon |
| Later. In lessons | One conversation at the end of its A1+ lesson | Opus 5.6 | Neon |

PRs 1 to 3 take about 9 worker-hours, PR 4 about 2, without reviews. Accepted lessons of the old course stay unchanged.

## 5. Acceptance tests

- **PR 1:** the build fails on a missing next step, an ending nobody can reach, a loop other than "try again", or Latin
  letters in the text. `a1_line_fit.py` gives a lesson no later than the one the conversation is tied to.
- **PR 2:** a reviewer who sees only the picture and the question can pick the right reply.
- **PR 3:** the tapped reply's ID is compared with the script; no model takes part. A test plays every path of all six
  versions. A wrong reply keeps the picture and allows another try. No English anywhere, screen reader labels included.
  No play button without a recording. It works at 390 and 1,366 pixels, and with storage blocked.
- **PR 4:** the link appears only after a miss, never during an open closed-book review, and changes no score.

## 6. Points from the council reader

| Point | Settled |
| --- | --- |
| Say who makes the pictures and in which format | Astra, six WebP images; see section 3. |
| Keep A1 dialogues out of the exam track | The card is in the vocabulary track, and a test keeps it there. |

## 7. Risks and decisions

- **The picture carries the meaning.** If it is unclear, the exercise is unfair. So PR 2 is tested before the player is
  finished.
- **Tapping a reply is not speaking.** We promise practice in understanding and choosing, no more.
- **Operator decides:** first publication of the page; later, conversations inside lessons.
