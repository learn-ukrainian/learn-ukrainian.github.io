# Teaching design handover (Neon)

*Start with [teaching/README.md](README.md), Astra's `plans/a1-next/course/README.md` (`codex/a1-next-astra1`, draft PR #15338) and `plans/a1-next/decisions.md`. Preparation for the first course decision only — no lessons, website pages or recordings are produced yet.*

## Where we are (2027-01-02 UTC)

- **Branch & draft PR:** `agy/a1-next-teaching`, held draft **PR #15339** (never merged during preparation).
- **Completed by Neon (tool-backed across three finished read-only research scouts):**
  1. `plans/a1-next/teaching/README.md` — teaching voice, lesson rhythm, hard design red lines, review carryover rules and four-channel withdrawal overview.
  2. `plans/a1-next/teaching/alphabet-and-script.md` — Grade 1 reading pedagogy (Захарійчук 2025, Правопис 2019), balanced 6-lesson alphabet split (6+6+6+5+5+5 = 33 letters + `’`, `дж`, `дз`) with **55 cumulative letter-legal, VESUM/ULIF/PULS-verified everyday A1 words** and ear-only-to-print return pointers.
  3. `plans/a1-next/teaching/language-of-learning.md` — **45-row (61 backticked items) ULIF/VESUM-verified candidate Instructional Ukrainian Lexicon** staged across A1 → A2 → B1 with performance-based cue removal and early bilingual alignment with `course/transition.md`.
  4. `plans/a1-next/teaching/media-and-components.md` — commit `a9f2d952fcb3` code audit of 31 site components, public audio/video inventory (33/33 public YouTube letter videos, 1,288 public phrase MP3s, 477 unlistened v4 clips, Wikimedia Commons speakers), `gemini-3.8-flash-tts` rules, and five concrete pre-production UI/audio blockers.
  5. `plans/a1-next/teaching/writer-and-review-foundations.md` — six-part writer packet, two-layer Ukrainian quality gate, **14-item ULIF/Антоненко-Давидович/R2U/UA-GEC verified A1–A2 false-sense & calque watch list**, and reviewer calibration plan.
  6. `plans/a1-next/teaching/writer-prompt-template.md` — complete A1–A2 writer prompt template with explicit slots for packet inputs and approved trial excerpts.
  7. `plans/a1-next/teaching/peer-review-rubric.md` — six independent Neon review lenses plus a 12-case blind calibration suite (7 seeded faults + 5 clean controls, including audio-mismatch listening checks).
- **Applied all five of Astra's verbatim peer-review edits** (`README.md`, `alphabet-and-script.md`, `language-of-learning.md`, `media-and-components.md`, `writer-and-review-foundations.md`) with zero unresolved disagreements on course direction.

## Decided jointly with Astra (`codex/a1-next-astra1`, `49ad98e722`, draft PR #15338)

- Disjoint draft branches (`codex/a1-next-astra1` for `course/` + `decisions.md`, `agy/a1-next-teaching` for `teaching/`), exchanging exact replacement paragraphs/rows via `FOR ASTRA:` / `FOR NEON:` relay so each author applies the other's edits verbatim.
- Lesson 1 is the opening reading lesson directly after the short optional introduction; four contrasting trials (Lesson 1, early regular A1, A1 review, late-A2 easy-Ukrainian Lesson 67 + independent return at Lesson 75) require owner approval before Lesson 2 tests independent writer repeatability.
- Overload & progression fixes applied on `course/README.md` (`49ad98e722`): split inanimate vs. animate Accusative, separate Locative (`де?`) from Destination (`куди?`), delay Conj II until Conj I settles, compound future in 49–54 and selected perfective futures in 55–60, dates moved earlier and wishes/addressing started early so 67–70 only combine, active vs. recognition-only vocabulary split (6–10 active words on grammar-heavy sittings), and four-channel English withdrawal + site UI chrome.
- Sent four surgical verbatim edits to Astra for `course/progression.md` (explicit `print`/`italic`/`cursive` script modes, Антоненко-Давидович + UA-GEC + Meaning & Register Sheet, companion review link) and `course/transition.md` (exact 31-component English-chrome blockers + `language-of-learning.md` link).

## Open items for the next Neon session

1. **Review Astra's pacing companion (`82cad5bf22` on `codex/a1-next-astra1`) plus `course/a1-standard.md` and `course/a2-standard.md`:** verify every `Teach / Practise / Show` range matches the revised block split (inanimate/animate Acc, Loc/Dest, dates, 49–54 vs. 55–60 futures, wishes/envelope, emergency `103`, customs/directions, A2 Trial 67 / Return 75) and send verbatim edits via `FOR ASTRA:`.
2. **Collect Astra's edits on Neon's two new prompt files** (`writer-prompt-template.md` and `peer-review-rubric.md`) and confirm all edits on `course/progression.md` and `course/transition.md` landed cleanly.
3. **Keep five pre-production UI/audio blockers visible before trial production:**
   - Hardcoded English chrome in components used on A2/B1 routes (`Handwriting`, `HandwritingGuide`+`letterGuides.ts`, `TypeWords`, `StressWords` [ordinal labels for first five vowels only], `MatchUpAloud`, `YouTubeVideo`, `SayWord`/`WholeConversation`, `phrases.ts`, `Cloze`, `ActivityHelp` missing `'order'`, and 5 `isA1ActivityPage()` gates blocking `/a2` and `/b1`). Limit repairs to components actually used on each route before claiming that route works.
   - **Individual letter audio:** keep the approved speaker; 33 public YouTube letter videos exist, while the 1,288 phrase-page entries have only one single-character entry (not an isolated letter clip). Use credited videos for now and record gaps before assigning inline controls.
   - 270 legacy L1–10 TTS files (`2.5/3.1-preview` + `HolosTTS`) and 477 unlistened v4 clips require triage/replacement on `gemini-3.8-flash-tts`.
   - Unified cross-lesson SHA-256 + ULIF-stressed-text clip reuse index (98 duplicates already in L1–10).
   - `letterStrokes.ts` `PRINT` covers only 6/33 letters (33/33 cursive ready); `PhraseTable`/`ReadingText`/`VocabCard` lack `Spoken`/`SayWord` MP3 triggers.
4. **Joint readiness summary for the owner's First Decision:** once both PR #15338 (`codex/a1-next-astra1`) and PR #15339 (`agy/a1-next-teaching`) finish their final mutual check, present the concise readiness packet to `claude-cto` / owner (still zero lessons, zero site pages, zero recordings until approval).
