# Teaching preparation handover (Neon)

*Updated 2027-01-02 UTC (`turn-a1-neon3`). Held draft PR #15339 (`agy/a1-next-teaching`), companion to Astra's held draft PR #15338 (`codex/a1-next-astra1`, head `22ba1b1fca`). Preparation for the owner's First Decision is complete; **zero lessons, zero site pages and zero recordings** are produced until the owner approves the direction.*

## Completed in `plans/a1-next/teaching/` (PR #15339)

- All 8 tool-backed teaching preparation files are complete and aligned with `plans/a1-next/course/` (`22ba1b1fca`):
  1. `README.md` — voice, hard design red lines, four-rung lesson arc, review carryover rules, and four-channel English withdrawal.
  2. `alphabet-and-script.md` — 6-sitting alphabet pace (33 letters, 55 verified reading candidates with PULS levels/gaps, verified apostrophe examples per 2019 Orthography §7, cursive/italic/typing progression and A1 carryover).
  3. `language-of-learning.md` — ULIF/VESUM-verified instructional Ukrainian lexicon (45 rows / 61 backticked items) staged across four independent English-withdrawal channels.
  4. `media-and-components.md` — verified site component audit (`StressWords` 5-ordinal limit, English chrome fallbacks, `isA1ActivityPage()` gates, 33/33 cursive vs. 6/33 print stroke guides), public letter-video / audio inventory, and `gemini-3.8-flash-tts` + listening-QA rules.
  5. `writer-and-review-foundations.md` — six-part writer packet, empty-ULIF-gloss fallback rule (`SUM-20` → `VTS` by name → unresolved), Layer-1 automated vs. editor-verified checks, and contextual false-sense/calque watch list.
  6. `writer-prompt-template.md` — ready-to-calibrate writer prompt with four-channel immersion slots, mode-specific prerequisite checks, full stressed recording scripts, and approved-trial excerpt slot (broad substitution list removed so calibration stays blind).
  7. `peer-review-rubric.md` — six independent Neon review lenses plus the 12-case blind calibration answer key (7 faulty cases + 5 clean controls, scored per individual planted fault, using verified exact-headword `тома́т` [ULIF #2 «сік; приправа»] and `луна́ в го́рах` controls, with holdout substitution required at calibration time).
  8. `hand-over.md` — this status file.
- **All of Astra's verbatim peer-review edits** (from 01:27Z, 01:29Z and 01:36Z) are applied across the teaching files (`1bfe728400`, `6d00637cea`, and this sync commit).

## Synchronized with Astra (`codex/a1-next-astra1`, `22ba1b1fca`, draft PR #15338)

- **Course maps & pacing audited and aligned:** Verified 229/231 A1 State Standard entries (+2 documented editorial exclusions) and 327/327 A2 entries, zero `Teach`/`Practise` windows landing on review lessons, and exact `pace.md` arithmetic and site-component citations. Applied all 19 replacement rows across `a1-standard.md` (8 block alignments) and `a2-standard.md` (3 block alignments), plus the `decisions.md`, `pace.md` and `transition.md` fixes at `22ba1b1fca`.
- **Single joint First Decision summary delivered:** Astra and Neon agreed on one plain-English summary for the owner (incorporating Neon's four amendments: Lesson 1 explicitly identified as the opening reading lesson with no teacher notes; Lesson 1 pace test and flexible A2 middle blocks noted; concise teaching-feel and Ukrainian-accuracy section added; and all three practical pre-scaling limits surfaced). Delivered as the single agreed copy (`for-owner.md` in Astra's recipient artifacts to `claude-cto`; no competing summary sent).
- **Zero unresolved disagreements** on course direction, pace, teaching design or review calibration.

## Watchpoints & pre-production blockers to resolve once First Decision is approved

1. **Five pre-production UI, stroke and audio blockers (tracked in `media-and-components.md`):**
   - Hardcoded English chrome on A2/B1 routes (`Handwriting`, `HandwritingGuide` + `letterGuides.ts`, `TypeWords`, `StressWords` [ordinal labels for first five vowels only], `MatchUpAloud`, `YouTubeVideo`, `SayWord`/`WholeConversation`, `phrases.ts`, `Cloze`, `ActivityHelp` missing `'order'`, and 5 `isA1ActivityPage()` gates). Repair every control actually used on a trial route before claiming full Ukrainian immersion.
   - **Individual letter audio:** keep the approved speaker; 33 public YouTube letter videos exist, while isolated single-letter clips are not yet verified. Use credited videos and record gaps before assigning inline letter buttons.
   - **Legacy TTS deprecation & unlistened clip triage:** 255 legacy L1–10 clips on `2.5/3.1-preview` + 15 banned `HolosTTS` clips + 477 unlistened v4 clips. Generate new course audio on `gemini-3.8-flash-tts` with listening QA and voice-separation checks (`scripts.a1_course.pairs` / `takes`).
   - **Unified cross-lesson clip reuse index** (SHA-256 + ULIF-stressed text; 98 duplicates already exist across legacy L1–10).
   - **Handwriting & presentation ceilings:** `letterStrokes.ts` has 33/33 joined cursive glyphs but only 6/33 `PRINT` glyphs (`А К М О Т У`); `PhraseTable`/`ReadingText`/`VocabCard` lack inline `Spoken`/`SayWord` MP3 triggers.
2. **Sharpest pace & workload watchpoints for detailed planning:**
   - **Trial A1 1** (5–6 letters in print/italic/cursive + blending + freehand cursive + typing + greeting by ear inside 30–45 minutes) has almost zero slack and is our sharpest opening pace check.
   - **A2 block 25–31** (Instrumental + determinate/indeterminate motion pairs + direction clauses + route-giving alongside ongoing Dative/Genitive practice) is the densest A2 window — keep the ~80-sitting A2 estimate flexible.

## Next step (only after the owner's First Decision GO)

1. Establish the exact assumed-prerequisite lists for the four contrasting trials (**A1 1**, **A1 7**, **A1 12**, **A2 67**) and check/repair the UI controls used on each trial route.
2. Draft detailed plans and build the four trials together, checking audio takes by ear.
3. Only after the owner approves the four trials: insert task-matched excerpts into `writer-prompt-template.md`, run the blind holdout calibration suite (including coverage and immersion-leak checks), and run the independent **Lesson 2** repeatability test.
