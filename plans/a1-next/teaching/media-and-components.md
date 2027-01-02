# Recordings, media and site components

*Audited directly against repository commit `a9f2d952fcb3` (`site/src/components/`, `plans/a1-sound-index.json`, `plans/a1-plan-v4-clips.json`, `docs/resources/ulp-alphabet.yaml`, and the active audio production rules). No lessons or recordings are made during preparation.*

## 1. Audio and video hierarchy (public resources + Gemini TTS)

1. **Public human recordings first.** Even when a character speaks the same words inside a computer-voiced dialogue, a standalone phrase button uses a verified human recording whenever a clean one exists.
   - **Anna Ohoiko's public teaching resources (Ukrainian Lessons)** — always with visible credit and link to Ukrainian Lessons:
     - **33 / 33 public YouTube letter videos** are already indexed (`docs/resources/ulp-alphabet.yaml`). Embed them directly where seeing and hearing a letter or sound contrast genuinely helps.
     - **1,288 public word/phrase MP3s** across 17 public phrase pages (`plans/a1-sound-index.json`, unstressed labels — always verify stress via ULIF before reuse) plus **477 public podcast/phrase-page clips** (`plans/a1-plan-v4-clips.json`, currently unlistened — require listening QA before reuse).
   - **Other public speakers (Wikimedia Commons / Shtooka / Lingua Libre / PodorozhiUA)** — vetted per clip for warmth, clarity, license compliance and accurate stress (`Halia Raptova` CC BY 3.0 US, `Zhenia Muzyka` CC BY 3.0 US, `Tohaomg` CC BY-SA 4.0, `Svitlana Churak` CC BY 3.0 US, `PodorozhiUA` CC BY-NC-ND 4.0). Drop lifeless, poorly cut or mis-stressed clips instead of keeping them.
2. **Computer voices (`gemini-3.8-flash-tts`) for course dialogues and example sentences.**
   - Active model for all new recordings: **`gemini-3.8-flash-tts`**. Never use HolosTTS for A1; make no new takes on `gemini-3.8-flash-lite-tts` or `gemini-2.5-flash-preview-tts` (preview 2.5/3.1 models have an earliest Google deprecation date of 30 Jan 2027).
   - **Voice separation & casting:** One voice and model per speaker (including "You"). Two speakers in one dialogue must be opposite sex or **at least 3 semitones apart** so a learner can tell them apart with eyes closed. Never use **Sulafat** or **Zephyr**; never pair **Gacrux** with **Leda** in a new dialogue.
   - **Whole-conversation takes:** Record a conversation in one multi-speaker take (`scripts.a1_course.takes` + `pairs` for same-sex scenes) so learners can play both the complete natural exchange and individual turns. Put delivery directions only in the `style` metadata field, keep ULIF-verified acute stress marks in `text`, and run both automated checks and a human/ear listening pass on stress-sensitive lines and full conversations before publishing.

### Recording Order Manifest (submitted only after text passes peer review)

Never order recordings for draft text. After a lesson or small unit (3–6 lessons) passes peer review and ULIF stress verification, submit one structured manifest with:
`clip_id | lesson_id | kind (letter/word/phrase/dialogue_full/dialogue_turn/example) | source (public_anna / public_commons / gemini_3_8_tts / human_request) | speaker_voice | stressed_text_ulif | stress_risk_flag | status (ordered/generated/checked/approved/redo)`.

## 2. Site component toolkit for A1–A2 lessons

All components below exist on commit `a9f2d952fcb3`:

| Pedagogical job | Existing components | What works well today | Current constraints writers must respect |
| --- | --- | --- | --- |
| **Alphabet & video** | `LetterGrid`, `WatchAndRepeat`, `YouTubeVideo` | 33/33 public YouTube letter videos; click-to-load `youtube-nocookie.com` | `LetterGrid` & `YouTubeVideo` hardcode English labels (`"Play video"`, `"✕ Close"`). |
| **Handwriting & cursive** | `HandwritingGuide`, `Handwriting`, `letterStrokes.ts`, `letterGuides.ts` | Full **33/33 joined cursive SVG glyphs** with context-aware joins and mistake illustrations | `PRINT` strokes only cover **6/33 letters** (`А К М О Т У`); trace pads are visual self-compare only; all UI chrome and all 33 `letterGuides.ts` texts are English-only. |
| **Keyboard typing** | `TypeWords` | Restricted on-screen Ukrainian keyboard (`rows` = taught letters only) + `"Use my own keyboard"` toggle; audio dictation; stress-insensitive grading | All buttons and `typingReply()` hints are hardcoded English; strips punctuation except final `?`. |
| **Sounds, syllables & stress** | `CountSyllables`, `PickSyllables`, `StressWords`, `ImageToLetter` | Audio-backed syllable counting, stress tapping, picture-to-word MCQ with `optionWhy` feedback | `StressWords` is 100% hardcoded English and breaks on words with 6+ vowels (`"The undefined vowel..."`); `PickSyllables` has no audio. |
| **Dialogues & inline audio** | `DialogueBox`, `Spoken`, `SayWord`, `ClipPlayer` | Single shared `<audio>` player; whole-conversation + per-turn playback; anti-spoiler hiding (`waiting`) until answered | `WholeConversation` hardcodes `"Play the conversation"`; `SayWord` hardcodes English `aria-label`; `phrases.ts` spoiler regexes are English-only. |
| **Controlled & contextual practice** | `MatchUp`, `MatchUpAloud`, `FillIn`, `Cloze`, `Order`, `Unjumble`, `ErrorCorrection`, `Observe` | Rich interactive variety: audio matching, orthography letter masking, line ordering, word/letter unjumbling, two-step error spotting + fix, hidden-model solo speaking/reading (`Observe`) | `MatchUpAloud` hardcodes `isUkrainian={false}`; `Cloze` ignores live `useChromeLocale`; `ActivityHelp` omits `'order'`; `Select` is deprecated (use `MarkTheWords`). |
| **Presentation** | `RuleBox`, `PhraseTable`, `ReadingText`, `VocabCard`, `ChromeText.astro` | Clean bilingual chrome support (`ChromeText.astro`, `RuleBox`, `VocabCard`) | `PhraseTable`, `ReadingText` and `VocabCard` have no built-in `Spoken`/`SayWord` MP3 playback yet. |

## 3. Five concrete pre-production blockers to resolve before scaling

Flagged from our code and manifest audit for joint resolution with Astra and engineering before we build the four trials and A2 lessons:

1. **Hardcoded English UI chrome breaks late-A2 and B1 immersion.** `Handwriting`, `HandwritingGuide` + `letterGuides.ts`, `TypeWords`, `StressWords`, `MatchUpAloud`, `YouTubeVideo`, `SayWord`/`WholeConversation` and `phrases.ts` all hardcode English strings; `Cloze` ignores live `useChromeLocale`; five components (`ImageToLetter`, `WatchAndRepeat`, `FillIn`, `ErrorCorrection`, `ActivityHelp`) gate Ukrainian `aria-label`s on `isA1ActivityPage()` (`/a1` only, breaking `/a2` and `/b1`); `StressWords` crashes on 6+ vowel words; `ActivityHelp` omits `'order'`. **Action:** localize shared chrome and fix `isA1ActivityPage()` before the A2 Lesson 67 trial.
2. **Single-letter audio policy vs. available public files.** Current audio guidance requires Anna Ohoiko exclusively for single-letter sounds, yet **0 / 33 standalone single-letter MP3s** exist in her public phrase pages (she publishes **33 / 33 YouTube letter videos**). Existing Lesson 1 already used other voices for single vowels. **Action:** clarify before Lesson 1 recording whether single-letter teaching relies on Anna's 33 public YouTube videos alone, or allows a vetted public human speaker / new licensed human recording for inline single-letter audio buttons.
3. **Legacy TTS deprecation and unlistened clip triage.** In legacy Lessons 1–10, 255 of 301 TTS files use `gemini-2.5-flash-preview-tts` (83) or `gemini-3.1-flash-tts-preview` (172) facing earliest deprecation on 30 Jan 2027, plus 15 banned `HolosTTS` files in Lesson 2. Separately, all 477 clips in `plans/a1-plan-v4-clips.json` are marked unlistened (54 with automated warnings). **Action:** do not blindly inherit legacy audio; run listening QA before reusing any v4 clip and generate new course audio on `gemini-3.8-flash-tts`.
4. **No unified cross-lesson clip reuse index.** Legacy lessons already store 98 duplicate MP3 copies across `lesson-01..10` because `a1-sound-index.json`, `a1-plan-v4-clips.json` and per-lesson manifests are separate. **Action:** establish one canonical SHA-256 + ULIF-stressed-text index so A1-next reuses verified clips cleanly across lessons.
5. **Handwriting and presentation ceilings.** `letterStrokes.ts` `PRINT` covers only 6/33 letters (`А К М О Т У`) and throws on others; `PhraseTable`, `ReadingText` and `VocabCard` lack inline `Spoken`/`SayWord` MP3 triggers. **Action:** decide whether Lesson 1–6 drawing pads focus on cursive (33/33 ready) or extend `PRINT` glyphs to all 33 letters, and wire `Spoken` into tables/cards where needed.
