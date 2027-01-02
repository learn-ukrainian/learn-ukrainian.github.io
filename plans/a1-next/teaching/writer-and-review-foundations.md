# Writer prompt, Ukrainian protection and peer-review foundations

*Preparation draft for Section 8 and Section 9 ("Third") of our joint plan. Ready to be paired with Astra's progression checks (`course/progression.md`) and calibrated with short excerpts from the four approved trial lessons before the Lesson 2 repeatability test.*

Earlier failures happened when writer instructions asked for warm, direct teaching while plans dictated scenes and writers received zero examples of what good teaching in this course looks like. Writer instructions, lesson packets, automated checks and peer review must be built as **one aligned system**.

## 1. What every future writer receives

A fresh writer should never work from memory or guess what came earlier. Every writing packet contains six compact pieces:

1. **Learner snapshot & place in the course:** exact lesson number, unit goal, solo-study assumptions and the current stage on all four English-withdrawal channels.
2. **Approved lesson plan:** what the learner will be able to do by the end, target grammar (1–2 closely linked points), active vs. recognition-only word list, likely beginner questions, and required practice rungs. No prescribed fictional backstory or stage directions.
3. **Progression-ledger slice (from `course/progression.md`):** exact letters (print/italic/cursive/keyboard), `(lemma, sense_id)` vocabulary, grammar slices, ear-only phrases awaiting print return, and instructional Ukrainian terms currently `exposed_bilingual` vs. `ukrainian_only_assumed`.
4. **Verified Sources & Meaning/Register Sheet:** automated dictionary record for every new word and target phrase (VESUM morphology, ULIF stressed paradigm and `sense_gloss`, Правопис 2019 spelling notes, PULS CEFR level, and any usage/false-sense warnings). An empty ULIF sense gloss is a gap even when the form and stress are present. Attach the matching SUM-20 sense for that gap, then VTS by name only if still needed. If neither decides it, leave the meaning unresolved and return it for research. Keep the chosen reading separate from other dictionary matches.
5. **Available recordings and site components:** reusable verified clip IDs, public YouTube letter videos, and exact component capabilities/limits for this lesson (no requesting unsupported widgets).
6. **Two or three task-matched excerpts from our own approved trials:** populated once the four trials are approved (an alphabet writer sees an alphabet excerpt; a grammar writer sees a contrast-and-table excerpt; a review writer sees a recombination excerpt).

## 2. Two-layer Ukrainian protection (why dictionary existence is not enough)

Checking whether a Ukrainian word exists in VESUM catches typos and non-words, **not** wrong senses, Russian calques or unnatural collocations — because words like `луна́` (echo, not moon) and `тома́т` (plant/juice/seasoning, not everyday fresh tomato) are real Ukrainian words.

### Layer 1 — Automated pre-review gate (runs before peer review)

These are checks to require. Record which run automatically and which the editor must perform. A program can flag a new form, but an editor must judge whether the earlier explanation was enough, the intended sense fits and the reply sounds natural. A missing check remains unverified.

- **Ledger legality check:** zero untaught letters in reading/typing tasks, zero untaught vocabulary or grammar forms inside reviews (including hints and distractors), zero unexplained multi-form dumps, and every ear-only phrase tracked to its print return.
- **Dictionary & orthography check:** every target word and inflected form verified against VESUM, ULIF (`query_ulif_records` for stress and `sense_gloss`) and Правопис 2019; zero Latin transliteration; zero dual acute marks on one learner word; zero СУМ-11 citations.
- **Meaning & Register Sheet generation:** emits one compact evidence row per new `(lemma, sense_id)` so both writer and reviewer inspect the exact intended sense, stress and warnings.
- **Media & component schema check:** valid component props, no missing recordings, no duplicate MCQ keys, proper solo self-check answers.

### Layer 2 — Independent peer review (Astra + Neon, no third gate)
- **Astra's pass:** progression legality, 2024 State Standard alignment, workload balance, four-channel English withdrawal, and review purity.
- **Neon's pass:** teaching clarity from a beginner's eyes, warmth and adult voice (zero screenplay/mouth-gymnastics/robotic commands), natural Ukrainian usage and collocations, cultural pragmatics, solo-learner error recovery, and semantic/register audit against the watch list below.
- **Severity rule:** a serious failure in natural Ukrainian, learner clarity or progression cannot be outweighed by polish elsewhere. Every critique names the exact passage/exercise, explains the learner harm and states what must change. Repeated faults across lessons trigger a fix to the plan, packet or writer prompt — not endless patching.

## 3. A1–A2 High-Risk False-Sense, Russianism & Calque Watch List

Use each entry to prompt a contextual check. Record the exact source and locator for the intended reading, with gaps and exceptions. A tool returning a word is no verdict on an entire sentence. Never build a naive ban-list (many of these words are valid in their *true* Ukrainian sense); check **intended meaning and collocation** against Ukrainian authorities (ULIF, VESUM, Правопис 2019, СУМ-20 for gaps, Антоненко-Давидович, UA-GEC and modern Ukrainian textbooks — never СУМ-11 and never Russian sources).

| Trap in A1–A2 | Why naive existence checks miss it | Natural Ukrainian (ULIF-stressed) | Ukrainian authority & locator basis |
| :--- | :--- | :--- | :--- |
| `луна́` for "moon" | Valid Ukrainian word (= *echo*) | `мі́сяць` / `Мі́сяць` | ULIF `Мі́сяць` (*природний супутник Землі*); СУМ-20 `луна́` (*відбиття звукових коливань*) |
| `тома́т` for fresh tomato | Valid word (= plant / juice / paste) | `помідо́р` | ULIF `тома́т` (*рослина; сік; приправа*); PULS A1 `помідо́р` |
| `прийма́ти у́часть` | Both words valid separately | `бра́ти у́часть` / `взя́ти у́часть` | Антоненко-Давидович (*Як ми говоримо*, entry *Приймати участь – брати участь*) |
| `слі́дуючий` for "next" | Russian active participle calque | `насту́пний` | VESUM `:bad`; absent from ULIF; ULIF `насту́пний` |
| `рахува́ти` for "think/opine" | Valid word (= *to count*) | `вважа́ти` | Антоненко-Давидович (*Рахувати… уважати*: mathematical sense only); ULIF `вважа́ти` |
| `ві́рний / ві́рно` for "correct" | Valid word (= *faithful/loyal*) | `пра́вильний / пра́вильно` | Антоненко-Давидович (p. 131, *Вірний, правдивий, правильний*); ULIF `пра́вильно` |
| `міша́ти` for "disturb/bother" | Primary sense = *to stir/mix* | `заважа́ти` | ULIF `заважа́ти` (*перешкоджати*); СУМ-20 marks `міша́ти²` colloquial |
| `відкрива́ти две́рі/вікно́` | Valid for shops/discoveries | `відчиня́ти / відчини́ти две́рі` | Антоненко-Давидович (*Відкривати, відчиняти*); UA-GEC (`0648/1026/0657`, `F/Collocation`) |
| `на протя́зі` for "during" | Literally = *in a draft of air* | `про́тягом` / `упродо́вж` | ULIF `про́тяг` vs. `про́тягом`; Антоненко-Давидович (p. 131); UA-GEC (`0490`, `1730`) |
| `са́мий кра́щий` | Both words valid separately | `найкра́щий` | Антоненко-Давидович (p. 48); ULIF `найкра́щий` |
| `неді́ля` for "week" | Valid word (= *Sunday*) | `ти́ждень` | ULIF `неді́ля` (*сьомий день тижня*) vs. `ти́ждень` |
| `біле́т` for train/cinema ticket | Valid for exam card / lottery | `квито́к` | СУМ-20 marks transit `біле́т` archaic; UA-GEC (`0539`, `F/Calque`); PULS A1 `квито́к` |
| `ви́ключення` for "exception" | Valid word (= *expulsion*) | `ви́няток` | СУМ-20 `ви́ключення` (expulsion); UA-GEC (`0566`, `1136`, `F/Calque`); ULIF `ви́няток` |
| `До́брого дня! / До́брий ра́нок!` | Valid Gen./Nom. morphology (Standard p. 13 notes both daytime forms) | `До́брого ра́нку!`, `До́брий день!` | Course preference grounded in О. Пономарів & Авраменко (7 кл. §2 p. 6; 11 кл. p. 202); UA-GEC (`0223`, `1302`) *(keep `До́брого дня!` passive)* |

*(Additional A2 collocations to watch: `склада́ти/скла́сти і́спит` rather than `здава́ти і́спит` [Антоненко-Давидович p. 44]; `У чо́му річ?` rather than `В чо́му спра́ва?`; avoid English "Hi, how are you?" calques to strangers.)*

## 4. Calibration before the Lesson 2 repeatability test

Before commissioning Lesson 2 to an independent writer (Section 9 "Third"):
1. Insert short approved excerpts from the four trials into the writer prompt.
2. Run our peer-review prompts against a small **calibration set** mixing clean natural Ukrainian passages with seeded faults (wrong sense of a real word, unexplained paradigm dump, wooden dialogue, untaught letter in a reading task, wrong stress). Include one valid recording attached to the wrong turn and a correctly matched recording as its control. Require listening to the actual takes.
3. Verify both **catch rate** (real faults flagged with exact fixes) and **restraint** (clean idiomatic Ukrainian left untouched).
4. Hand Lesson 2 to a clean writer with zero coaching and inspect what the writer produces, what review catches, and whether any manual rescue was still needed.
