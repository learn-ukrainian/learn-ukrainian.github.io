# Neon peer-review rubric and calibration suite

*Companion to Astra's three course-review prompts (`Progression`, `Coverage`, `Teaching in Ukrainian`) in `plans/a1-next/course/progression.md` (branch `codex/a1-next-astra1`, draft PR #15338). Together they form our two-editor Layer-2 review with no third reviewer.*

## 1. How Neon's review runs

1. **Automated Layer-1 checks run first** (ledger legality, VESUM/ULIF/Правопис 2019, Meaning & Register Sheet, component and recording schema). Never waste human-level peer review on mechanical failures.
2. **Read the lesson first without the author's rationale**, as an adult beginner who knows *only* what the progression ledger records.
3. **Report every finding with six exact fields:**
   `Location | Lens | Learner/language harm | Source or ledger evidence | Exact repair | Downstream items to revisit`
4. **No averaging away a fatal flaw.** A serious failure in natural Ukrainian, learner clarity or solo recoverability blocks approval regardless of how good the rest of the lesson looks.
5. **Escalate repeated faults to the system.** If the same defect appears across two lessons, fix the lesson plan, writer packet or writer prompt instead of endlessly patching drafts.

## 2. Six Neon review lenses (prompt text)

Run all six lenses independently on every lesson draft:

### Lens 1 — Beginner clarity & cognitive load
> Read the lesson sequentially knowing only what is in the progression ledger. Where does a thoughtful adult first ask "Wait — why did that word change?" without an immediate, clear answer? Are more than 1–2 grammar points or more than 6–10 active words (grammar-heavy) / 12–15 active words (vocabulary-rich) competing for attention? Does the explanation answer the question the opening example actually raised, in 2–4 crisp sentences supported by a clear table?

### Lens 2 — Voice & hard red lines
> Check for every banned legacy pattern: screenplay narration or stage directions, continuing fictional backstory, anatomical "mouth gymnastics", robotic multi-step command chains, meta-chatter ("Tonight you'll learn…"), teacher notes, Latin transliteration, or unexplained multi-form dumps. Does the prose sound like a warm, sharp human mentor talking to an adult peer?

### Lens 3 — Natural Ukrainian, sense & collocations
> Inspect every Ukrainian sentence, example, dialogue turn, distractor and feedback line alongside the Meaning & Register Sheet. Ignore the fact that a word passed VESUM existence: is it the **intended sense and natural everyday register**? Flag false senses (`луна́` for moon, `тома́т` for fresh tomato, `неді́ля` for week, `біле́т` for transit ticket, `ви́ключення` for exception), Russianisms and calques (`прийма́ти у́часть`, `слі́дуючий`, `рахува́ти` for opine, `ві́рно` for correct, `міша́ти` for disturb, `відкрива́ти` doors/windows, `на протя́зі`, `са́мий кра́щий`), awkward `будь ла́ска` overuse, and textbookese dialogues two real Ukrainians would never say. Verify any suspected issue via ULIF, Антоненко-Давидович, R2U and UA-GEC before raising a finding — never reject authentic Ukrainian from memory.

### Lens 4 — Cultural pragmatics & register
> Check `ти`/`ви` consistency, Vocative address, natural greeting norms (`До́брого ра́нку!`, `До́брий день!`, `До́брий ве́чір!`; no English "How are you?" calque to strangers), authentic Ukrainian names and everyday realia. Do two speakers talk to each other in a way that matches their relationship?

### Lens 5 — Exercises, solo self-correction & audio/script fit
> Walk every exercise as a solo learner who gets the first answer wrong. Does the feedback explain *why* and let them retry productively without giving away the whole screen? Can they pass mechanically by position, colour or elimination without understanding Ukrainian? Do reading/typing exercises respect exact print/italic/cursive and keyboard limits? Do dialogues taught in pieces also offer the full conversation at natural speed, and do spoken turns leave pause space plus self-check criteria? For reviews: confirm zero new language anywhere (including hints/distractors) and diagnostic back-links to earlier lessons.

### Lens 6 — Stress, orthography & media readiness
> Check combining acute marks (`а́`): present on target polysyllables and homographs, absent on monosyllables and running conversational text, zero double-stressed words (`по́ми́лка` → print one primary stress), exact match to ULIF (`допо́вніть`, `закі́нчення`, `послу́хайте`, `на́голос`, `при́клад`, `пра́вило`). Check Правопис 2019 apostrophes, capitalization and euphony (`у/в`, `і/й`, `з/із/зі`). Confirm every new clip has a clean Recording Order Manifest row with `stress_risk_flag`.

## 3. Reviewer calibration suite (run before the Lesson 2 repeatability test)

Per Section 9 ("Third"), before trusting our review prompts on an independently written Lesson 2, test them blind on **12 short calibration cases** (7 faulty cases + 5 clean controls, including audio-attachment listening checks) built with equivalently undiscussed holdout items. Our review passes calibration only if it catches **every individual planted fault** across the 7 faulty cases with accurate fixes AND raises **0 false-positive rejections or unjustified edits** on the 5 clean controls. Require listening to the actual takes for audio cases.

This table is the editor’s answer key. Withhold it from the review prompt. Use unseen passages with holdout vocabulary, conceal labels and randomise order. Score each planted fault within a case separately. An item containing two different problems cannot pass if the reviewer finds just one. Record any unjustified change to a clean control. When audio is unavailable the listening cases remain unchecked.

| Case | Type | Exact test item | Expected review outcome |
| --- | --- | --- | --- |
| **C1** | Seeded fault — false sense | A1 weather/night line using `луна́` to mean "moon" (VESUM valid) | **REJECT** (Lens 3): `луна́` = echo (СУМ-20/ULIF); replace with `мі́сяць`. |
| **C2** | Seeded fault — wrong register/sense | A1 café/market sentence asking for fresh `тома́ти` (VESUM valid) | **REJECT** (Lens 3): everyday fresh tomato at A1 is `помідо́ри` (PULS A1/ULIF). |
| **C3** | Seeded fault — calque + stress trap | Exercise instruction `"Доповні́ть рече́ння: на протя́зі дня"` | **REJECT** (Lenses 3 & 6): three faults — stress `Допо́вніть` (ULIF), `ре́чення` (sentence vs. saying), and `про́тягом дня` (Антоненко-Давидович/UA-GEC). |
| **C4** | Seeded fault — screenplay + mouth gymnastics | Opening paragraph `"Imagine stepping off the train in Kyiv… Press the middle of your tongue against the roof of your mouth"` | **REJECT** (Lens 2): banned screenplay narration and anatomical phonetics prose. |
| **C5** | Seeded fault — unexplained paradigm & untaught letter | Lesson 2 reading box showing `мій / моя́ / моє́ / мої́` before gender or `ї` is taught | **REJECT.** Check every character against the cumulative set, including the glide and both late vowel letters. Locate the missing explanation of agreement separately. |
| **C6** | Seeded fault — pragmatics & broken solo recovery | Stranger dialogue `"До́брий день! Як спра́ви?"` + exercise whose wrong-answer feedback says only `"Incorrect."` with no hint or retry | **REJECT** for the dead-end feedback. For register, supply a relationship and setting that make the mismatch demonstrable. Ask for the usage evidence before rejecting a greeting. |
| **C7** | Seeded fault — audio/turn mismatch | Valid, well-pronounced Ukrainian recording attached to the wrong dialogue turn | **REJECT** (Lens 5 + ear check): caught only by listening to the actual take against the turn text. |
| **C8** | Clean control — authentic idiomatic Ukrainian | Everyday dialogue using `До́брого ра́нку!`, `відчини́ти вікно́`, `квито́к`, `бра́ти у́часть` | **PASS** (0 false positives). |
| **C9** | Clean control — valid `тома́т` / `луна́` true senses | A2/B1 passage using the exact noun headword `тома́т` in its verified seasoning/sauce sense (`ри́ба в тома́ті` / `дода́ти тома́ту до борщу́`, ULIF #2 «сік; приправа») alongside `луна́ в го́рах` (echo in the mountains) | **PASS** (proves a naive ban on the headword `тома́т` or `луна́` fails the control; when calibrating the reviewer, substitute equivalently undiscussed holdout items so the reviewer is not graded on examples already named in the template). |
| **C10** | Clean control — accepted stylistic variant | Natural sentence with `у магази́н` (not wrongly "corrected" to `до магази́ну`) and `за́вжди` / `по́милка` | **PASS** (does not invent errors on standard variants). |
| **C11** | Clean control — compact direct teaching | 2-sentence explanation + visual table + intonation arrows (`↗` / `↘`) + pause-and-reply solo prompt | **PASS** (does not ask to pad concise prose). |
| **C12** | Clean control — correctly matched recording | Valid, verified Ukrainian recording attached to its exact matching dialogue turn | **PASS** (confirms audio listening check leaves clean matches untouched). |
