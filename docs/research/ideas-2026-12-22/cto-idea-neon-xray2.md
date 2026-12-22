# «Мовний рентген» (Text X-Ray) with the Word Atlas, UA-GEC Exercises, and Practice Hub

**Date:** 2026-12-22  
**Card:** `agentic-machinery/machinery#3178`  
**Author:** Gemini 4 Neon High (`agy/cto-idea-neon-xray2`)  
**Prototype:** [`cto-idea-neon-xray2-prototype/index.html`](./cto-idea-neon-xray2-prototype/index.html) (offline-capable; fetches real project JSON shards over HTTP; checked at `1366×850` desktop and `390×844` phone widths)

**One engine and one rule source, powering four focused screens:** check your own Ukrainian text, find and fix real errors in a UA-GEC passage, inspect any word in the Word Atlas, and drill what mattered in the Practice Hub. Every screen reads our own static data shards (Word Atlas, VESUM, ULIF, shared calque rules, Heritage Shield, and UA-GEC)—never a copy packed into the page, never invented Ukrainian, never Russian sources, and never СУМ-11.

---

## What the user sees and can do, step by step

All learner-facing screens are in Ukrainian. Rather than crowding every workflow onto one page, each use case gets its own clean screen over the same browser engine:

### 1. Check my own text (`/lexicon/xray/`)

1. A learner, language switcher, or teacher opens **Атлас слів** and clicks **«Рентген тексту»** in the Atlas view bar (beside **Атлас** `/lexicon/` and **Перегляд А–Я** `/lexicon/browse/`), or arrives from the Practice Hub's custom-deck flow.
2. They paste or edit any Ukrainian text. Everything runs locally in the browser; the text never leaves the device.
3. They toggle four live layers:
   - **Наголоси (ULIF):** Unambiguous words get their exact ULIF stress (*наді́юся*, *листопа́ді*, *про́тягом*). Multi-stress homographs (*за́мок / замо́к*, *доро́га / дорога́*, *ро́боти / робо́ти*) get a dotted underline and list every ULIF reading instead of guessing.
   - **Кальки й пастки (`#9603`-scoped):** Lexical calques (`міроприємство → захід`, `співпадати → збігатися`), phrasal calques (`приймати участь → брати участь`), and context-matched sense calques (`вірна відповідь → правильна відповідь`, `відкрийте вікно → відчиніть вікно`, `включіть світло → увімкніть світло`, `відношення до → ставлення до`, `вирішення проблеми → розв’язання проблеми`) highlight with their cited source and a one-tap **«Виправити»** button. Authentic senses (*вірний друг*, *відкрити крамницю*, *рахувати прибуток*) are never flagged.
   - **Щит спадщини (1907):** Genuine Ukrainian words switchers often over-correct (*надіятися*, *свобідний*, *горнятко*, *листопад*, *вагатися*) get a green confirmation citing VESUM, ULIF, Borys Hrinchenko's 1907 dictionary, and *Movne Pytannia* `not_russianism` verdicts.
   - **Рівні CEFR (PULS):** Optional level tinting (`A1`–`C1`) highlighting words above the learner's comfort zone.
4. Tapping any word opens its real Word Atlas card. One tap on **«Перенести слова в Практику»** creates a fail-closed (`#6073`) Practice Hub deck from the text's key and corrected words.

### 2. Find and fix real errors (`/lexicon/xray/exercise/`)

This delivers the classic editing exercise over the exact same engine, rules, and data:

1. **Picking the test:**
   - **Solo learner:** picks a level (`A2`, `B1`, or `B2–C1`) and receives a real human-written Ukrainian passage verbatim from UA-GEC, with a button to cycle to another passage at that level.
   - **Teacher:** filters by level and error focus (*Кальки й сполучуваність*, *Відмінки й керування*, *Правопис і милозвучність*), selects an exact UA-GEC passage, and copies a plain shareable link (`?screen=exercise&test=<id>`). No accounts, logins, or backend are needed.
2. **Finding and fixing errors:** the student reads the unmodified UA-GEC text (with visible corpus provenance, never invented errors), taps any word they suspect is wrong, types their fix, and clicks **«Перевірити»**.
3. **Checked by the same engine and rules:**
   - Tapping a clean word gives immediate feedback and a one-tap link to its Word Atlas card (showing a Heritage Shield note if the learner tried to alter an authentic Ukrainian word).
   - Tapping an error—including multi-word spans like *по іншим містам* → *іншими містами* or *до моїх обов’язків* → *в/у мої обов’язки*—checks the student's typed fix against UA-GEC human corrections and linked shared-rule alternatives, normalizing case, apostrophes, and stress.
   - If the student types another calque or a non-VESUM typo, the **same** calque rules and VESUM lookup explain why. Correct fixes update the passage inline with the cited rule (Antonenko-Davydovych, Ukrainian school textbooks, or Pravopys 2019).
4. **Practice handoff:** on completion, one tap sends the exercise's target lemmas, matching `heritage` drills, ULIF `stress` drills, and context `cloze` sentences into Practice Hub.

### 3. Inspect any word in the Word Atlas (`/lexicon/<slug>/` + inline drawer)

Tapping a word in either X-Ray or the editing exercise opens its canonical Word Atlas card rendered from `EntryRecord` and `resolveHeritageBoxes()`: ULIF stressed headword, part of speech, CEFR level, `#9603` scoped usage box with clickable replacement links, ULIF / СУМ-20 / ВТС meaning (never СУМ-11), VESUM forms, synonyms, course links, and direct buttons to `/lexicon/<slug>/` and `/practice/?lemmaId=<slug>`.

### 4. Drill in the Practice Hub (`/practice/?deck=<id>`)

Exported decks save under Practice Hub's `CustomSet` format (`learn_ukrainian_custom_sets_v1`, inheriting optional Google Drive AppData sync) with `#6073` fail-closed attestation (only Atlas-attested lemmas are saved). While meaning flashcards stay paused (`MEANING_MODES_ENABLED = false` under `#9160`), decks launch directly into **currently enabled** modes: `heritage` (`heritage_pairs.yaml`), `stress` (`PracticeStress.tsx`), and `cloze` (`document-context`), scheduled by `ts-fsrs` (`lu-lexicon-srs`). This upgrades the buried `#5882` paste modal in `LexiconCustomDeckManager.tsx` and complements the single-sentence textbook drills in `ErrorCorrectionPractice.tsx` (`site/src/data/practice-error-corrections.json`, 432 drills).

---

## What it reads

Published pages never pack a private copy of the dictionary or rules into HTML. One build-time compiler projects canonical repo files and databases into static, digest-verified JSON shards; at runtime, the browser fetches only the shards needed for the active text or exercise.

| Purpose | Canonical build input (repo / data) | Runtime static endpoint or browser store |
| --- | --- | --- |
| **Word Atlas cards & metadata** | `data/atlas.db` (`27,128` rows today, scaling under `#8312`), `registry/lexicon/atlas-runtime-release.json`, `site/src/data/lexicon-browse-meta.json` (`usageSources`, `atlas-usage-sources.v1`) | `/atlas/current.json`, `/atlas/versions/<v>/manifest.json` (`HttpAtlasDataSource`), `/lexicon/browse/{letter}.json` |
| **VESUM forms & ULIF stress** | `data/vesum.db` (`6.97M` forms), `ulif_forms` (`4.74M` forms) and `puls_cefr` (`5,939` rows) in `data/sources.db`, compiled by `scripts/lexicon/generate_vesum_form_shards.py` | Existing `/lexicon/vesum-forms/{shard}.json` (`4,096` FNV-1a shards via `VesumFormShardClient`), paired with sibling `/lexicon/ulif-stress/{shard}.json` |
| **Shared calque, paronym & Heritage Shield rules** | `registry/lexicon/heritage_pairs.yaml` (`262` pairs), `scripts/lexicon/calque_corrections.py`, `scripts/lexicon/heritage_classifier.py`, `site/src/lib/lexicon/heritage-severity.ts`, `registry/lexicon/paronym_pairs.yaml` (`197` pairs), `data/movne_pytannya.db` (`not_russianism`), `grinchenko` (`67,275` rows) in `data/sources.db` | One shared static file `/lexicon/xray-rules.v1.json`, compiled in lockstep with `usageSources` and `practice-heritage.{level}.json` |
| **Real error-editing passages** | `data/ua-gec/` (`grammarly/ua-gec`, CC BY 4.0, `1,872` documents in `gec-only` and `gec-fluency`), `ua_gec_errors` (`8,937` rows) in `data/sources.db`, reference curation in `scripts/audit/ingest_ua_gec_gold.py` and `registry/ua-gec-gold/ua-gec-gold.json`, existing textbook drills in `site/src/data/practice-error-corrections.json` | One curated, reviewed static manifest `/lexicon/ua-gec-exercises.v1.json` (splitting per level if it exceeds ~100 passages) |
| **Practice Hub decks & SRS** | `site/src/data/lexicon-practice-deck.pointer.json` (`55` shards), `site/src/lib/lexicon/custom-decks.ts` | `/lexicon/practice-{index,lexemes,cloze,stress,heritage,paronym}.{level}.json`, browser `localStorage` (`learn_ukrainian_custom_sets_v1`, `lu-lexicon-srs`), optional Google Drive AppData (`google-drive-sync.ts`) |

**Source policy:** Zero Russian or Russian-language sources; zero СУМ-11 anywhere.

---

## The smallest first version worth shipping

Ship one vertical slice (~10–12 days, zero new servers) across three bounded PRs:

1. **Shared rule & exercise compiler:** Seed `registry/lexicon/heritage_shield.yaml` from `movne_pytannya.db` (`29` `not_russianism` verdicts) + Hrinchenko (1907). Emit `/lexicon/xray-rules.v1.json` in the same compiler pass as `usageSources`. Add sibling hash-sharded ULIF form stress alongside `/lexicon/vesum-forms/`. Curate **30–45 reviewed originally-Ukrainian UA-GEC passages** (10–15 per band: `A2`, `B1`, `B2–C1`, `is_sensitive = 0`) into `/lexicon/ua-gec-exercises.v1.json`.
2. **One engine + two screens in Word Atlas (`#4387`):** Build `site/src/lib/lexicon/xray-engine.ts` over `VesumFormShardClient`, `HttpAtlasDataSource`, and `xray-rules.v1.json`. Mount `/lexicon/xray/` (check my own text + inline Atlas drawer) and `/lexicon/xray/exercise/` (solo by level + teacher shareable link). Add **«Рентген тексту»** to `atlas-view-nav`.
3. **Practice Hub bridge (`#11151`):** Add `/practice/?deck=<id>` activation and optional `heritage_items` / `stress_items` on `CustomSet` so decks open immediately on enabled modes (`heritage`, `stress`, `cloze`), and route `LexiconCustomDeckManager.tsx`'s `#5882` paste step through the shared intake.

Later growth—expanding `heritage_pairs.yaml`, adding UA-GEC passages, reading KubeDojo's cloud glossary, and scaling to `~408k` Atlas cards under `#8312` and `#9860`—plugs into the same shards with no UI rework.

---

## How we will know users benefit

**Pre-launch quality gates:**

- `>= 95%` precision on held-out UA-GEC `F/Calque` and `<= 0.5%` false positives on 500 clean Ukrainian paragraphs.
- `100%` ULIF stress accuracy (zero guessed homographs) and `100%` parity with Atlas `resolveUsageLabel()`.
- `100%` of shipped UA-GEC exercises verified for exact spans, VESUM-attested fixes, and Ukrainian reviewer sign-off.
- Playwright E2E proof at `1366×768` and `390×844` covering HTTP shard loading, exercise grading, Atlas drawer jump, and Practice Hub deck launch.

**Post-launch signal (90 days via cookie-free GoatCounter, never logging user text):**

| Question | Event measured | Target |
| --- | --- | --- |
| Does X-Ray help fix text? | Sessions applying a fix or opening an Atlas card | `>= 35%` |
| Do learners finish editing exercises? | Started UA-GEC exercises completed to the last error | `>= 45%` |
| Do teachers assign tests? | Visits arriving via `?test=<id>` links | Recurring weekly link use |
| Does it drive retention? | Exported decks reviewed again 7+ days later | Higher than legacy `#5882` paste modal |

---

## Risks

1. **UA-GEC noise and annotator disagreement:** Inspecting `data/ua-gec/` confirmed stylistic edits on valid Ukrainian in Russian translations (e.g., *уверх → вгору*) and occasional `a1`/`a2` disagreement on optional grammar (e.g., `0766` genitive of negation). *Mitigation:* Use only `is_sensitive = 0`, originally Ukrainian (`source_language = ""`) passages, prefer `gec-only` or dual-annotator-confirmed spans, and require Ukrainian review on every exercise.
2. **Hypercorrection from sense-restricted false positives:** Flagging *вірний друг* or *відкрити крамницю* harms learners. *Mitigation:* `#9603` context-pattern matching, Heritage Shield badges, and the `<= 0.5%` clean-text gate.
3. **Multiple valid student rewrites:** A learner may type *у мої обов’язки* for *в мої обов’язки*, or *декілька* for *кілька*. *Mitigation:* Maintain `acceptedFixes` per target (merging `a1`/`a2` and shared-rule alternatives) and, when a fix differs, check VESUM so a valid Ukrainian word is never called nonexistent.
4. **ULIF stress shard size budget:** Full `4.74M` ULIF forms cannot live in git. *Mitigation:* Build 4,096 hash shards in the release pipeline beside `generate_vesum_form_shards.py`, host on the `#8312` asset origin, and degrade gracefully on fetch failure.
5. **No server-side gradebook for teachers:** Static share links assign exact exercises immediately without collecting class scores. *Mitigation:* State this clearly on the teacher picker; add a copyable completion receipt only if teachers ask.

---

## What the council must decide

1. **Exercise route placement:** Keep both screens under Word Atlas (`/lexicon/xray/` and `/lexicon/xray/exercise/`) with a Practice Hub entry card, or mount the editing exercise under `/practice/`? *Recommendation:* Both under `/lexicon/xray/` so they share one shell and Atlas drawer, plus a Practice Hub card.
2. **ULIF stress shard layout:** Extend `/lexicon/vesum-forms/{shard}.json` in place, or publish sibling `/lexicon/ulif-stress/{shard}.json`? *Recommendation:* Sibling shard under the same FNV-1a key so `#5882` stays untouched and stress loads lazily.
3. **Deterministic v1 grading:** Confirm v1 checks free-typed fixes deterministically against curated `acceptedFixes`, shared calque rules, and VESUM (with `ReportProblemAction` for missed valid variants) rather than adding an LLM grader.
4. **Initial UA-GEC catalog size:** Confirm v1 launches with **30–45 reviewed originally-Ukrainian passages** (`A2`, `B1`, `B2–C1`, CC BY 4.0 attribution on every card).
5. **Lane ownership:** Confirm Atlas lane (`#4387`) owns the compiler, `xray-engine.ts`, and `/lexicon/xray/*`, while Practice lane (`#11151`) owns `?deck=` activation, optional `CustomSet` fields, and retiring the old `#5882` modal.
