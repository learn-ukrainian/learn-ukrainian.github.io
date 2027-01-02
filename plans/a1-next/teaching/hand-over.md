# Teaching handover (Neon)

*Updated 2027-01-02 UTC (`turn-a1-neon4`). Branch `agy/a1-next-teaching` (draft PR #15339), companion to Astra's `codex/a1-next-astra1` (draft PR #15338). Course direction is approved; Trial A1 Lesson 1 is in production.*

## Where we are

- **Direction approved & synced (2027-01-02):** Sittings are now **45–60 minutes** (54–72 hours across 72 A1 lessons; ~60–80 hours across A2), with A1 preserving the full beginner course floor (singular Genitive, Dative and Instrumental essentials, a brief past-aspect contrast, basic street directions and motion contrast, and ~8–12 active words on grammar-heavy / 14–18 on vocabulary-rich sittings). `README.md`, `alphabet-and-script.md`, and `writer-prompt-template.md` are updated to match; no over-planning ahead.
- **Trial order & writer/reader pairing agreed with Astra (`a1-next-astra2`):**
  1. **A1 1** — Astra writes and assembles; Neon audits media/pictures/components and performs critical teaching & Ukrainian-taste review.
  2. **A1 7** — Neon writes; Astra reviews.
  3. **A1 12** — Astra writes; Neon reviews.
  4. **A2 67** — Neon writes; Astra reviews.
  Each trial is delivered as a complete single offline HTML page (<14 MB, zero external network requests, public site unchanged) and reviewed before finishing the next.
- **Completed in this turn (`turn-a1-neon4`):**
  - Completed tool-backed **Lesson 1 media, recording, picture, vocabulary and component audit** for `{А, О, І, К, С, Т}` and sent the consolidated packet to Astra.
  - Confirmed 8 immediately reusable verified human word/phrase MP3s (`так`, `та́то`, `кіт`, `сік`, `сто`, `таксі́`, `Приві́т!`, `Дя́кую!`), all 6 public YouTube letter videos (`А, О, І, К, С, Т`, online click-only), and **0 of 6** verified isolated single-letter audio clips (no inline single-letter audio buttons assigned; existing deprecated/non-approved files excluded).
  - Agreed on L1 content shape with Astra: 7 printed words (`кіт`, `та́то`, `так`, `сік`, `таксі́`, `ка́са`, and `сто` reserved for cold reading), 4-turn spoken dialogue (`Приві́т! / Приві́т! / Сік? / Так, дя́кую!` grounded visually in offering a glass of juice, dissected first then played whole), and 7 paired syllable clips (`ка, ак`, `са, ас`, `та, ат`, `та, то`, `са, сі`, `та, ті`, `кі, ік`).
  - Flagged three Lesson 1 component constraints before assembly (`letterGuides.ts` untaught `м`/`и`/`п` in `А`/`Т`; `letterStrokes.ts` `PRINT` missing `І`/`С`; `PickSyllables.tsx` unwired).
  - Completed A1 floor audit against the 45–60 min budget and shared the concrete A1 retention list with Astra.

## What is decided

- **6-letter Lesson 1 (`А, О, І, К, С, Т`) stays unchanged at 45–60 minutes:** extra time supports explicit cursive teaching (`HandwritingGuide`), two-way blending, fresh cold reading (`сто`), subset-keyboard typing, and spoken turn-taking rather than letter overload.
- **No isolated single-letter audio buttons in Lesson 1** until verified approved-speaker isolated clips exist; rely on the credited letter videos (online) and verified key-word recordings.
- **Zero legacy deprecated TTS (`gemini-2.5/3.1-preview`) or banned `HolosTTS` reuse:** new L1 audio (`ка́са`, 4-turn two-speaker dialogue, 7–8 paired syllable clips) goes on `gemini-3.8-flash-tts` with listening QA.

## What is open

1. **Consolidated Lesson 1 media commission** (sent to `claude-cto` via Astra): `ка́са` (Leda), 4-turn two-speaker dialogue take + extracted turns (Puck + Leda), 7–8 paired syllable clips (Leda), and 2–3 small visuals (`ка́са` sign, offering-juice greeting scene, optional `100` visual for `сто`).
2. **Lesson 1 assembly & offline HTML build** (Astra), incorporating the `letterGuides.ts` L1 override and cursive-only `<Handwriting />` (or `PRINT` additions for `І`/`С`).
3. **Offline letter-video note:** YouTube embeds require network access and will not play inside the single-file offline HTML preview; confirm how the offline page handles the video slot gracefully.
4. **Remaining pre-scaling blockers (for later trials, especially A2 67):** UI chrome localization on A2/B1 routes and unified cross-lesson clip reuse index (tracked in `media-and-components.md`).

## What comes next

1. Perform critical teaching, pacing and Ukrainian-taste review of Astra's assembled Lesson 1 page and offline preview once ready.
2. Incorporate review fixes, deliver Lesson 1 for feedback, and wait for remarks before finishing Lesson 7.
3. After Lesson 1 feedback, lock assumed prerequisites for Trial **A1 7** and draft it (with Astra as critical reader).
