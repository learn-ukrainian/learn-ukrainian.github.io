# How the learner comes to understand Ukrainian instructions

Companion table: [`instructions.tsv`](instructions.tsv). Vocabulary schedule: [`lesson-words.tsv`](lesson-words.tsv).

## The rule

Nothing stands in Ukrainian on a lesson page before its words were taught. Lessons 1–9 keep exercise instructions in English while the learner masters the alphabet and first conversations. From lesson 10 on, each instruction enters as **one whole phrase**, like a greeting (`Послу́хайте й повторі́ть.`), with no grammar explanation of imperatives or cases (those arrive later in their own lessons: `наказо́вий спо́сіб` in lessons 62–63, aspect in lessons 72–73).

One action has **one fixed wording** across the entire course:

- Every recurring instruction is listed in `instructions.tsv` (25 phrases covering 313 of the 316 tasks across lessons 1–29—295 of 298 exercises plus 18 whole-conversation audio tables; the other 3 are early-alphabet syllable exercises in lessons 1 and 3 that stay in English and do not recur after lesson 3).
- One verb form per action: perfective **`Послу́хайте`**, **`Прочита́йте`**, and **`Напиші́ть`**, matching Ukrainian schoolbooks and the fixed lesson 10 phrase `Послу́хайте й повторі́ть.` (with Правопис 2019 § 24 `й` after `-е` before a consonant, `і` after `-я` in `Подиві́ться і ви́беріть.`, and § 23 `в` in `Поста́вте в пра́вильному поря́дку.`).
- Lesson 16 (*Sorry, I don't understand*) still teaches what a learner hears from a teacher in live classroom speech (`Слу́хайте, будь ла́ска`, `Чита́йте пові́льно`, `Повторі́ть, будь ла́ска`, `Скажі́ть, будь ла́ска`, from `words.tsv` lessons 5 and 16) and introduces the printed directions `Скажі́ть.` and `Послу́хайте й відповіда́йте.`.
- At most **two** new instructions enter in one lesson, **none** in a unit review, and **all 25** stand alone by lesson 99 at the latest (last switch at lesson 98).

## How one instruction is taught and faded

Every instruction passes through the same four steps without changing a single word:

1. **Taught (`taught_in`):** The learner hears the recording of the phrase, sees its single fixed symbol (`sign`) and a **first answer already filled in**, reads the English gloss once, and completes the rest of the exercise.
2. **English beside it (`taught_in` to `english_until`):** The exact same Ukrainian phrase and symbol appear above every matching exercise with the English translation printed beside them.
3. **Behind a tap (`english_until + 1` to `tap_until`):** The exact same Ukrainian phrase and symbol stand on the page with no visible English; tapping the phrase opens the English gloss.
4. **Alone (`alone_from` onward):** The exact same Ukrainian phrase and symbol stand alone, with no English beside them or behind a tap.

### Fading distances

Instructions that return in nearly every lesson become automatic within a unit and fade fast; rare or late instructions stay supported longer so a learner never has to guess a verb met once a unit ago:

| Frequency tier | Count in lessons 1–29 | English beside it | Behind a tap | Alone from | Examples |
| --- | ---: | ---: | ---: | ---: | --- |
| Core (nearly every lesson) | 20+ | +5 lessons | +5 lessons | `taught_in + 11` | `Послу́хайте й повторі́ть.` (L10 → alone L21), `Ви́беріть.` (L10 → L21), `Поєдна́йте.` (L11 → L22) |
| Regular (every 2–3 lessons) | 8–19 | +8 lessons | +8 lessons | `taught_in + 17` | `Послу́хайте й напиші́ть.` (L13 → alone L30), `Прочита́йте й ви́беріть.` (L14 → L31) |
| Occasional or late | 0–7 | +12 lessons | +12 lessons | `taught_in + 25` | `Переві́рте.` (L20 → alone L45), `Запо́вніть.` (L43 → L68), `Ви́правте.` (L73 → L98) |

Lesson 10 is fixed to `Послу́хайте й повторі́ть.` (`Повторі́ть` is already known from lesson 5) and `Ви́беріть.`. The latest introduction is lesson 73 (`Ви́правте.`), which stands alone from lesson 98 so lessons 100–114 run entirely in Ukrainian.

## Unit-review check task

Each unit review (lessons 17, 26, 36, 46, 55, 64, 74, 83, 93, 100, 107, 111, 114) introduces **no** new instructions. Instead, it includes one short mixed task that uses **only** instructions learned up to that unit—with English support strictly matching each instruction's current stage in `instructions.tsv`:

- **Lesson 17 (Unit 2 review):** 3–4 micro-steps using Unit 2 phrases (`Послу́хайте й повторі́ть.`, `Ви́беріть.`, `Поєдна́йте.`, `Послу́хайте й напиші́ть.`), with the lesson 10–11 pair already behind a tap and the rest with English beside them.
- **Lesson 26 (Unit 3 review):** First review task with **standalone Ukrainian-only** directions—using only the six core instructions already alone by lesson 23 (`Послу́хайте й повторі́ть.`, `Ви́беріть.`, `Поєдна́йте.`, `Допо́вніть.`, `Розподілі́ть.`, `Послу́хайте й ви́беріть.`).
- **Lessons 36–93 (Units 4–10 reviews):** Each review's short task draws exclusively from instructions whose `alone_from` is at or before that review lesson (15 alone by L36; 17 by L46; 19 by L55; 20 by L64; 21 by L74; 22 by L83; 23 by L93), testing that the learner follows familiar Ukrainian directions without English help.
- **Lessons 100, 107, 111, 114 (Units 11–14 reviews):** All 25 instructions stand alone; every exercise in the review uses Ukrainian-only directions.

## What model courses do

- **Oho! Ukrainian Grammar & Workbook A1** (*Anna Ohoiko*, `owned-oho-a1-workbook` in Sources):
  - *About This Book* (pp. 11–12): pairs a fixed set of visual symbols (audio, notes, pronunciation, cross-links) with a model answer already filled in for most exercises ("Most exercises include a model answer to show you how to complete the task", p. 12; e.g. Unit 1 p. 16 `лелека`, `В`, `E`; Unit 11 p. 38 `ми`, `Ви`; Unit 16 p. 48 `й`; Unit 75 p. 182 `Вибач, Олю!`).
  - *Units 1–75 and Reviews 1–10* (pp. 16–183): keeps **every exercise instruction in English** from p. 16 through Unit 75 (p. 182) and Review 10 (p. 183). Only section headings (`Вправи` pp. 16–182, `Повторення №1–10` pp. 35, 183), short table cues (`Порівня́йте` p. 17, `При́клад` p. 54, `Запам’ята́йте` p. 95), grammar table heads, and `Мій прогрес` checklists appear in Ukrainian. Classroom imperatives (`Слу́хайте!`, `Чита́йте!`, `Повторі́ть!`, `Напиші́ть!`, `Переві́рте!`) are taught only as grammar examples in Unit 72 (p. 175). Our course adopts Oho!'s symbol + pre-filled first answer pattern, but moves exercise instructions into Ukrainian step by step so A2 starts in 100 % Ukrainian.
- **Yabluko (Elementary / Basic A1, UCU):** **not found** — no A1/Elementary student book is in Sources and its pages could not be opened here (only `owned-yabluko-advanced`, vocabulary glossaries for lessons 1–14, is in Sources).
- **Odyssée A1 (CLE International, Unité 0):** **not found** — not in Sources and no openable Unité 0 book pages are available here.
