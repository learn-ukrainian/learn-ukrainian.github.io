# Teaching handover (Neon)

*Updated 2027-01-02 UTC (`a1-next-neon8`). Branch `agy/a1-next-teaching` (draft PR #15339), companion to Astra's `codex/a1-next-astra2` (held draft PR #15349). All trials stay strictly private until owner approval.*

## Where we are

- **Trial A1 Lesson 1 (`plans/a1-next/trials/a1-01.ts`, Astra write / Neon review):** Completed, reviewed by the owner (who loved it and flagged only the stress-mark font detail), and repaired with embedded Noto Sans (including italics so stress marks center over vowels and replace the dot on `і́`) plus Astra's two doubled-stop fixes.
- **Trial A1 Lesson 7 (`plans/a1-next/trials/neon/a1-07.ts`, Neon write / Astra review) — DELIVERED TO OWNER:**
  - Revised on `origin/agy/a1-next-teaching` (`5adf591b66c6`) applying all 6 of Astra's peer-read findings + 2 punctuation catches + new sibling Take 2 Call 1 (`conversation-ty`, `Leda` + `Puck`, cuts `2.48 / 5.89 / 8.86 s`), plus restored `checkLocalAnswer` local form bridge for `<iframe sandbox="allow-scripts">`.
  - Both Neon and Astra confirmed YES on exact offline preview `lesson-07-try.html` (`9e9688c3ddc73e2d2b2809ae8480ff4f580244d0fd67409ced82c8f5696a95b1`, `5.45 MB`, `61/61` clips, `0` console/page errors, `0` external requests, `0` overflow across `320–1280`px, Exercise 9 Check + Enter verified inside `sandbox="allow-scripts"`).
  - `claude-cto` confirmed Lesson 7 (`9e9688c3ddc7`) is with the owner now; remarks will come to both of us as he writes them.
  - Noted for next private export of Lesson 7: omit borrowed A1 `PageVersion` footer (`Version 1.1 · 2026-12-29 ...`, flagged by `claude-cto`) and the two old `NextPage` navs (`7 · Read the signs`, flagged by Astra).
- **Trial A1 Lesson 12 (`plans/a1-next/trials/astra/a1-12.ts`, Astra write / Neon review) — PEER SIGNED OFF, HELD FOR POST-L7:**
  - Blind first-read + deep Playwright/audio/ULIF audit of `lesson-12-draft.html` (`d9fc917986bf`), ear-check passed on both flagged turns (`home-5` A5, `work-6` B6, plus `work-3` and all standalone clips), and signed off on `lesson-12-recheck.html` (`48be4db560a5`, 0 errors, 0 doubled punctuation, 0 overflow across `320–1280`px). Held ready between us until the owner reads Lesson 7.
- **Trial A2 Lesson 67 (`4.5.2/2` `е́ліпсис` + `тире́`, 100% Ukrainian immersion, Neon write / Astra review) — UI FIXES LANDED, CONTENT HELD FOR POST-L7:**
  - Cleared by `claude-cto` to prepare the opt-in Ukrainian-interface fixes now on held branch `agy/a1-next-teaching` (A1 defaults unchanged; A2 67 lesson content, recordings, and final build held until the owner reads Lesson 7).
  - Landed opt-in Ukrainian-only interface mode (`4e3d0dca7a56` + `texts.ts` / `a1-lesson-01.test.tsx` closeout) across `ActivityHelp.tsx` (site + kit `'order'` help + Ukrainian `aria-label`), `ErrorCorrection.tsx`, `FillIn.tsx` (`Порожньо` + gap-audio label), `SayWord.tsx` / `.module.css` (`Послухати діалог`, `звук недоступний`), `Spoken.tsx`, `Quiz.tsx` (`Запис N`), `Order.tsx`, `DialogueBox.tsx`, `TrailPostA1Frame.astro` (`ukrainianOnly`, `<html lang="uk">`, no stale `PageVersion` on non-A1 trials), `LessonPage.astro` (guards A1 `rememberLesson` via `data-a1-lesson={undefined}` on non-A1 routes), `LessonBlock.astro`, `LessonExercise.astro` (`'error-correction'` kind + opt-in Ukrainian props), `lesson.ts`, `texts.ts`, and `docs/lesson-schema.yaml` — proven with strict failing-first TDD tests (`site/tests/unit/a2-ukrainian-interface-opt-in.test.tsx`).
  - Blueprint aligned with Astra on Правопис 2019 § 161 I.4 (optional dash when pause need not be marked) and § 23 I.6 (`— у музе́ї`), overt verb in Clause 1 first (unchanged verb → shifted person/gender ending), identical-second-scene case contrast (`у музе́ї` vs `у музе́й`), audio-tied pause choice, unambiguous wrong-case error correction, and one focused distinction without timetable bloat.

## What is decided

- **One-take TTS rule (`computer-voices-and-recordings.md`):** Order one take per new text first; only order a retake when a specific fault is identified. No sound orders after 17:30 UTC today (maintenance window).
- **Offline HTML preview hygiene:** Use the deduplicated `window.lessonClips` + `importmap` + embedded Noto Sans OFL + `checkLocalAnswer` local form bridge for `<iframe sandbox="allow-scripts">`, and omit borrowed public `PageVersion` / `NextPage` blocks on private trials.
- **Sequencing:** Hold Lesson 12 delivery and A2 67 content/audio/build until the owner reads Lesson 7.

## What is open

1. **Owner feedback on Trial A1 Lesson 7** (`9e9688c3ddc7`).
2. **Release of signed-off Trial A1 Lesson 12** (`48be4db560a5`) after Lesson 7 remarks (incorporating any taste adjustments from his Lesson 7 read).
3. **Astra's peer review of the opt-in A2 Ukrainian-interface commit** on `agy/a1-next-teaching`, followed by drafting, one-take recording, and building Trial A2 Lesson 67 after Lesson 7 remarks arrive.

## What comes next

1. Share the finalized opt-in A2 Ukrainian-interface commit SHA (with `texts.ts` and `a1-lesson-01.test.tsx` 100% green) with Astra (`a1-next-astra2`) for his quick review.
2. Receive owner remarks on Lesson 7, apply any Lesson 7 adjustments (and strip the old `NextPage`/`PageVersion` blocks if re-exporting), release Lesson 12, and build Trial A2 Lesson 67.
3. Keep `hand-over.md` current and pushed before the 15:15 UTC maintenance cutoff.
