# Teaching handover (Neon)

*Updated 2027-01-02 UTC (`turn-a1-neon4`). Branch `agy/a1-next-teaching` (draft PR #15339), companion to Astra's `codex/a1-next-astra1` (PR #15338) and `codex/a1-next-astra2` (PR #15349). Trial A1 Lesson 1 is built, cross-reviewed, and signed off for owner review.*

## Where we are

- **Direction approved & synced (2027-01-02):** Sittings are **45–60 minutes** (54–72 hours across 72 A1 lessons; ~60–80 hours across A2; flexible 648–864 active post-L6 vocabulary range, 756 illustrative, no hard minimum), with A1 preserving the full beginner course floor (singular Genitive, Dative and Instrumental essentials, a brief past-aspect contrast, and basic street directions and motion contrast). `README.md`, `alphabet-and-script.md`, and `writer-prompt-template.md` are synced at `2a0e9356c4`.
- **Trial order & writer/reader pairing agreed with Astra (`a1-next-astra2`):**
  1. **A1 1** — Astra wrote & assembled (`plans/a1-next/trials/a1-01.ts`, `plans/a1-next/trials/a1-01/`, PR #15349); Neon audited media/pictures/components and completed full visual, audio, interactive, and teaching review.
  2. **A1 7** — Neon writes; Astra reviews (held until owner remarks on Lesson 1 arrive).
  3. **A1 12** — Astra writes; Neon reviews.
  4. **A2 67** — Neon writes; Astra reviews.
- **Trial A1 Lesson 1 — SIGNED OFF for owner review (2027-01-02 11:05 UTC):**
  - Reviewed the single-file offline preview HTML (`cdc0db46c6f4`, 3.5 MB, 22 unique embedded audio clips, 0 external requests, 0 console/page errors, 0 broken visible images in Day/Night mode, 0 desktop/mobile overflow).
  - First-pass review caught and Astra fixed: (1) two anatomical "mouth gymnastics" phrasings in Sections 1–2 (now purely auditory); (2) Exercise 9's hidden host prompt label and Puck-vs-Anna voice-gender giveaway (now `(▶) Your friend` on its own row above `Clip 1` / `Clip 2`, both choices using Puck's exact two replies `hello-you` vs `accept`); (3) re-recorded `та, ті` (`ta-ti-b`, verified clean soft `ті` by ear); (4) Exercise 5 audio pills now match all 4 traced words (`та́то`, `так`, `кіт`, `сік`), Exercise 7 prompt covers both pictures and cursive copy, and Exercise 10 cold reading contrasts `сто` against `сік` (shared opening `с`).
  - Both Neon and Astra confirmed YES; Astra is sending the go-ahead to `claude-cto` (including the note that Anna's 6 click-only letter videos belong on the online page and were omitted from the zero-request offline preview).

## What is decided

- **Private trial layout:** Trial sources and trial media live under `plans/a1-next/trials/a1-NN.ts` and `plans/a1-next/trials/a1-NN/` (keeping public lesson folders untouched until publication approval).
- **6-letter Lesson 1 (`А, О, І, К, С, Т`) at 45–60 minutes:** verified clean with 7 printed words (`кіт`, `та́то`, `так`, `сік`, `таксі́`, `ка́са`, fresh cold read `сто`), 3-word caption `Кіт і та́то.`, 4-turn offering-juice exchange (`Приві́т! / Приві́т! / Сік? / Так, дя́кую!`), and 7 paired syllable clips.
- **No isolated single-letter audio buttons in Lesson 1** until verified approved-speaker isolated clips exist; zero legacy deprecated TTS (`gemini-2.5/3.1-preview`) or banned `HolosTTS` reuse.

## What is open

1. **Owner feedback on Trial A1 Lesson 1** (`cdc0db46c6f4`) — do not finish A1 7 until his remarks arrive so they guide A1 7 directly.
2. **Read-only preparation for Trial A1 7** (pronouns, first present-tense pattern, familiar vs polite address, asking to hear again, without untaught object cases): verifying existing human audio/pictures and VESUM/ULIF verb paradigms in the background (`neon4-l7-prep`), zero drafting or commissioning yet.
3. **Pre-scaling blockers for later trials (especially A2 67):** UI chrome localization on A2/B1 routes and unified cross-lesson clip reuse index (tracked in `media-and-components.md`).

## What comes next

1. Receive owner remarks on Trial A1 Lesson 1 and apply any adjustments to Lesson 1 and to our shared taste/plan.
2. Lock assumed L1–6 prerequisites for Trial **A1 7** with Astra, then draft and assemble A1 7 (with Astra as critical reader).
