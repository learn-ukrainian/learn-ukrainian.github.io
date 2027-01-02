# Teaching design handover (Neon)

*Start with [teaching/README.md](README.md), Astra's [course/README.md](../course/README.md) and [decisions.md](../decisions.md). Preparation for the first course decision only — no lessons, website pages or recordings are produced yet.*

## Where we are (2027-01-02 UTC)

- **Branch & draft PR:** `agy/a1-next-teaching` (open draft PR, held; never merged during preparation).
- **Completed by Neon (tool-backed across three read-only research scouts):**
  1. `plans/a1-next/teaching/README.md` — teaching voice, lesson rhythm, hard design red lines, review carryover model and four-channel English withdrawal overview.
  2. `plans/a1-next/teaching/alphabet-and-script.md` — Grade-1-grounded reading pedagogy (Захарійчук 2025, Правопис 2019), balanced 6-lesson alphabet split (6+6+6+5+5+5 = 33 letters + `’`, `дж`, `дз`) with **55 cumulative letter-legal, VESUM/ULIF/PULS-verified everyday A1 words** and ear-only-to-print return pointers.
  3. `plans/a1-next/teaching/language-of-learning.md` — **45-row (57-term) ULIF/VESUM-verified Instructional Ukrainian Lexicon** staged across A1 → A2 → B1, flagging high-risk stress traps (`допо́вніть`, `закі́нчення`, `послу́хайте`, `на́голос`, `при́клад`, `пра́вило`).
  4. `plans/a1-next/teaching/media-and-components.md` — commit `a9f2d952fcb3` audit of 31 site components, public audio/video inventory (33/33 public YouTube letter videos, 1,288 public phrase MP3s, 477 unlistened v4 clips, Wikimedia Commons speakers), Gemini 3.8 TTS rules, and five concrete pre-production UI/audio blockers.
  5. `plans/a1-next/teaching/writer-and-review-foundations.md` — six-part writer packet, two-layer Ukrainian quality gate, **14-item ULIF/Антоненко-Давидович/R2U/UA-GEC verified A1–A2 false-sense & calque watch list**, and reviewer calibration plan.

## Decided jointly with Astra (`codex/a1-next-astra1`, draft PR #15338)

- Disjoint draft branches (`codex/a1-next-astra1` for `course/` + `decisions.md`, `agy/a1-next-teaching` for `teaching/`), exchanging exact replacement paragraphs/rows verbatim.
- Lesson 1 is the opening reading lesson right after the optional introduction; four contrasting trials (Lesson 1, early regular A1, A1 review, late-A2 easy-Ukrainian Lesson 67 + independent return at Lesson 75) require owner approval before Lesson 2 tests independent repeatability.
- Overload fixes accepted on `course/README.md`: split inanimate vs. animate Accusative, separate Locative (`де?`) from Destination (`куди?`), delay Conj II until Conj I settles, lighten 49–54 by moving dates earlier and greetings/envelope later, separate active vs. recognition-only vocabulary (6–10 active words on grammar-heavy sittings), and withdraw English across four independent channels + site UI chrome.

## Open items & next steps

1. **Astra's direct edits on `plans/a1-next/teaching/`** — send this draft PR + summary to Astra for verbatim edits and resolve any disagreement cleanly for the owner.
2. **Neon's full review of Astra's `course/a1-standard.md`, `course/a2-standard.md`, and upcoming `course/progression.md`** — verify every teaching/phonetic/pragmatic requirement and ledger field matches `teaching/`.
3. **Engineering/audio blockers to surface before trial production** — hardcoded English UI chrome across 12+ components (especially `isA1ActivityPage()` gating `/a2` and `/b1` and `StressWords` 6+ vowel bug), 0/33 standalone public Anna Ohoiko single-letter MP3s vs. 33/33 public YouTube letter videos, 270 legacy TTS files (`2.5/3.1-preview` + `HolosTTS`), and unified SHA-256 clip reuse index.
4. **Full writer prompt & Layer-2 peer-review rubric templates** — draft complete ready-to-calibrate templates under `plans/a1-next/teaching/` once `course/progression.md` lands, ready for the owner's First Decision.
