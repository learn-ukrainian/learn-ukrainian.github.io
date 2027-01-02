# Teaching handover (Neon)

*Updated 2027-01-02 UTC (`a1-next-neon8`). Branch `agy/a1-next-teaching` (draft PR #15339), companion to Astra's `codex/a1-next-astra2` (held draft PR #15349). All trials stay strictly private until owner approval.*

## Where we are

- **Trial A1 Lesson 1 (`plans/a1-next/trials/a1-01.ts`, Astra write / Neon review):** Completed, reviewed by the owner (who loved it and flagged only the stress-mark font detail), and repaired with embedded Noto Sans (including italics so stress marks center over vowels and replace the dot on `і́`) plus Astra's two doubled-stop fixes.
- **Trial A1 Lesson 7 (`plans/a1-next/trials/neon/a1-07.ts`, Neon write / Astra review):** Built, peer-read by Astra (`507d45c4e77e`), and revised with all 6 of Astra's findings plus his 2 punctuation catches:
  1. Re-recorded Call 1 (`conversation-ty`, sibling Take 2, `Leda` + `Puck`, cuts `2.48 s / 5.89 s / 8.86 s`, verified by `takes.py` and by ear) as a sister-and-brother call with `А що ро́бить та́то?` / `Він за́раз обі́дає.`, dropped duplicate `lunch-day.webp` from Call 1, and removed unused `де` from the L7 word list (`17` Anna + `44` L7 = `61` embedded clips).
  2. Matched Part 1 `byHand` to `тато, вдома, зараз`, replaced the unintroduced `чита́є` distractor in Ex. 1 with `та́то`, added cover-the-models cue, and moved the joined `чита́є` look to Part 3 after the verb table.
  3. Updated Ex. 7 (`unjumble`) hints with exact starting words and patterns while noting other Ukrainian word orders can work.
  4. Updated Ex. 10 (`handwriting`) to ask for paper recall of `чита́ю` before the labelled pad, and restructured `Speak for yourself` with a clear ending self-check (`-ю` / `-є`) plus covered model questions below the attempt.
  5. Capitalised cover lead `Чита́ю.`, simplified the lowercase dialogue `ви` note (citing Правопис 2019 §§ 45, 60 in `a1-07.md`), dropped the `А ви?.` and Part 3 `?,` punctuation glitches, and aligned the 8–11 trajectory with Astra (keeping `ро́биш/ро́бите/ро́бить` as fixed chunks through 12).
  6. Moved `#pattern table` horizontal-scroll containment outside `@media (max-width: 640px)` in `a1-07.css` and verified `scrollWidth === innerWidth` across `320, 375, 641, 720, 768, 1100, 1280`px.
- **Trial A1 Lesson 12 (`plans/a1-next/trials/astra/a1-12.ts`, Astra write / Neon review):** Completed blind first-read + deep Playwright/audio/ULIF audit of `lesson-12-draft.html` (`d9fc917986bf`), verified both flagged turns by ear (`home-5` A5, `work-6` B6, plus `work-3` and all standalone clips — all clean), caught two doubled periods and cover-before-typing cues around Ex. 5/7/10, and signed off on `lesson-12-recheck.html` (`48be4db560a5`, 0 errors, 0 doubled punctuation, 0 overflow across all 7 widths). Held ready between us until the owner reads Lesson 7.
- **Trial A2 Lesson 67 (`4.5.2/2` `е́ліпсис` + `тире́`, Neon write / Astra review):** Prepped (`a2-67-prep.md`) and aligned with Astra on:
  - Правопис 2019 § 161, I, п. 4 (dash marks a contrasting pause; may be left out when pause need not be marked — no false mandatory-dash binary) and § 23, I.6 (`— у музе́ї`, `у` after a dash pause before a consonant);
  - Overt verb in Clause 1 first, progressing from unchanged omitted verb (`У четве́р я була́ в теа́трі, а в субо́ту — у музе́ї.`) to shifted person/gender ending (`Я замо́вила ка́ву, а брат — чай.`), keeping ONE focused distinction (dropping timetable extension);
  - Identical-second-scene case contrast (`у музе́ї` vs `у музе́й`), audio-tied pause choice, and unambiguous wrong-case error correction checked by restoring the omitted verb;
  - Opt-in Ukrainian-mode component fixes (~20 lines + failing tests on the held trial branch, all A1 defaults untouched, zero public route).

## What is decided

- **One-take TTS rule (`computer-voices-and-recordings.md`):** Order one take per new text first; only order a retake when a specific fault is identified.
- **Offline HTML preview hygiene:** Use the deduplicated `window.lessonClips` + `importmap` single-file packer (~3.7 MB, 0 React hydration errors, 0 network requests, embedded Noto Sans OFL), never duplicating audio base64 inside `astro-island` props.
- **Sequencing:** Deliver revised Lesson 7 for owner reading before releasing Lesson 12 or commissioning A2 67 recordings.

## What is open

1. Final quick peer re-check of revised `lesson-07-recheck.html` by Astra, then notifying `claude-cto` that Lesson 7 is ready for the owner.
2. Holding signed-off Trial A1 Lesson 12 (`48be4db560a5`) until owner remarks on Lesson 7 arrive.
3. Implementing the opt-in A2 Ukrainian-locale component fixes (~20 lines + failing tests) and drafting/recording Trial A2 Lesson 67 after Lesson 7 delivery.

## What comes next

1. Send revised `lesson-07-recheck.html` (`~3.7 MB`, 0 errors, 61 clips, all 7 viewports clean) to Astra via `for-partner/`, confirm his quick re-check, and tell `claude-cto` that Lesson 7 is ready for the owner.
2. Wait for owner feedback on Lesson 7 before releasing Lesson 12 and advancing A2 67; keep `hand-over.md` current before the 15:15 UTC maintenance cutoff.
