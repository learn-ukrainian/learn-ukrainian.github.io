# Fresh lesson-based build — requirements

> Sub-epic [#8397](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/8397), parent #7994.
> Source: operator direction, 2026-09-21. Status: **accepted by the operator 2026-09-21** (requirements
> R-01…R-34 and the defaults in §4, with Q7 and Q8 changed as recorded there; R-35 added by operator
> ruling the same day). This file is the frozen input for the plan schema, the arcs, the plans and
> the build prompts. A later change to a requirement is made here first, then downstream.

## 1. What changes and what does not

**Changes.** The `--upgrade` command (preserve and expand an old module) is abandoned for A1–B2:
it was expensive and it misled — upgraded Module 1 shipped with a plan that said "first 7 letters"
while the content taught 33. "Curriculum upgrade" now means an **upgraded build engine**. For
A2–B2 it creates modules fresh from new plans. For A1, [`plans/a1-plan-v4.md`](../../plans/a1-plan-v4.md) (65 lessons, provisional count) and [`plans/general-plan-v4.md`](../../plans/general-plan-v4.md) replaced [`a1-cut-plan.md`](a1-cut-plan.md) (`dec-021`) as the plans in force on 2026-12-15 (`dec-022`); building under the new plan has not started and `/a1-v1/` stays published. Every current adapt-mode writing, review and safety rule below (from owner decision 2026-12-07, A1-PHASED-1207; [A1 adapt mode](#build-engine)) stays in force until its change is separately approved (`plans/general-plan-v4.md` §7 proposes trial rule changes; it does not enact them).
The largest visible change is the layout: a module is a sequence of lessons.

**Does not change.** The methodology: decolonized pedagogy, Ukrainian State Standard 2024,
textbook and corpus grounding, VESUM and stress verification, student-aware immersion derived from
ULP, cross-family review, and all independent correctness and coverage gates passing. Fresh lessons
use content-based sizing under R-01/R-04; generic module audit and upgrade policies are unchanged.

## 2. Requirements

Each requirement has an id so plans, prompts, gates and reviews can cite it.

### Layout

- **R-01 Lessons.** A module is split into lessons sized by their job and content. About 45
  minutes of total learner work, including the workbook, is guidance, not a gate.
- **R-02 No lesson cap.** A module has as many lessons as its content needs. Nobody pads a module
  to reach a count or squeezes one to stay under a count. On 2026-12-15 (`dec-022`),
  [`plans/a1-plan-v4.md`](../../plans/a1-plan-v4.md) (65 lessons, provisional count) replaced the
  130-lesson cut-map upper bound in [`a1-cut-plan.md`](a1-cut-plan.md) ("A1 lesson count" under §2 Build engine);
  building under the new plan has not started.
- **R-03 Recap close.** A module closes with a learner recap of *that* module: normally its last
  lesson; for a short module, a recap section closing its last lesson, if the plan review agrees
  (so a short module is not dragged out). It is not a
  "Textbook Check", not a school-system explainer and not another presentation-practice-production
  cycle.
- **R-04 Content adequacy.** A lesson covers its job, planned teaching and practice. There are
  no fixed word, activity, item or time quotas: never reject or pad a complete lesson to meet one.
  Optional legacy `word_target` metadata is deprecated and ignored by all gates.
- **R-05 Previous edition stays.** The earlier edition remains reachable (`/a1-v1/` today).

### Plans

- **R-06 Plan is the spine.** A module plan contains `lessons[]`. Each lesson states its job, its
  inventory (letters or sounds, grammar, vocabulary), its activities and its videos. The writer
  follows the plan; the writer does not invent the lesson structure.
- **R-07 Title equals job.** If a plan's title or subtitle disagrees with what its lessons teach,
  the plan is fixed before anything is written.
- **R-08 Plans are built with the sources MCP.** Teaching points, examples and sequencing are
  taken from pedagogy and knowledge that exists in our corpus (school textbooks, ULP, the
  dictionaries, the style guide, the State Standard), and each plan records where each point came
  from. Every Ukrainian word form, stress and morphological fact in a plan is tool-verified, never
  recalled from memory.
- **R-09 Full arc first.** A level's arc (module order, one-sentence job per module, progression of
  letters, grammar and vocabulary) is written and reviewed before its module plans.

### Build engine

- **R-10 Build in the engine, never by `--upgrade`.** For A2–B2 the engine builds from the plan,
  the evidence pack and the MCP. For A1 it adapts the old A1 course in adapt mode (below), with the
  same evidence pack, word store and MCP.
- **R-11 No context poisoning.** Old builds and old plans are never given to the writer or to the
  engine, except the A1 adapt-mode input below. The arc author may mine old plans for textbook
  citations only, and re-verifies each one through the MCP before using it.

**A1 governing plan (`dec-022`, owner decision 2026-12-15) and A1 adapt mode (`dec-021`, 2026-12-07).**
On 2026-12-15 (`dec-022`), [`plans/a1-plan-v4.md`](../../plans/a1-plan-v4.md) (65 lessons, provisional
count) and [`plans/general-plan-v4.md`](../../plans/general-plan-v4.md) replaced
[`a1-cut-plan.md`](a1-cut-plan.md) (`dec-021`) as the plans in force. The published A1 course
(`/a1-v1/`) stays published and unchanged, and building lessons under the new plan has not started.
Every current adapt-mode writing, review and safety rule below stays in force until its change is
separately approved (`plans/general-plan-v4.md` §7 proposes trial rule changes; it does not enact
them). Historical `dec-021` context (A1-PHASED-1207): this replaced the
2026-11-30 clean start (DEC-397F-A1CLEAN, `dec-020`) and dropped its blind comparison: the owner
chose the old course as the base. Under `dec-021`, A1 adapted the old A1 course (`curriculum/l2-uk-en/a1-v1/`) cut
into one-job lessons and fixed, as [`a1-cut-plan.md`](a1-cut-plan.md) (now superseded by `plans/a1-plan-v4.md`) set out. Its cut map
(§5) gives each lesson's job and stands in for the module plan's `lessons[]`. Before any lesson
of a phase is drafted, that phase's cut-map review fixes, for each lesson, the **block selection**
(the old module files, line ranges and activity items it takes) and the **fix list** (that
lesson's defects and their fixes), recorded in the repository as the authoritative writer input.
The cut plan's appendices and the module 1 pilot map are its starting evidence; the engine design
defines the record's format. For A1 the per-module Contract 1 plan review and plan
promotion cycle is replaced by one review of the cut map per phase (cut plan §3, §4); the lesson
reviews stay: Contract 2, the teacher review against Ukrainian Lessons (check 7) and the
fresh-learner test (check 8). Adapted lessons take the canonical `/a1/<old-slug>/<n>/` routes, and
the cut-phase plan entries replace the fresh A1 plan inputs for those slugs (D4); `/a1-v1/` stays
published. Publishing a phase needs, for every lesson in it, a recorded Contract 2 approval and
separate check 7 and check 8 receipts (the cut plan's review path, §4), then the owner's preview
review and a current Pages GO.
For each lesson the writer receives, as labelled input, only its reviewed
block selection and fix list, and adapts and fixes those blocks; it may not reach other old text. The engine
records lineage per block (kept, adapted, replaced, new) and the input hash in the lesson
manifest. Old plans stay out of the inputs. Adapt mode changes inputs, never gates: VESUM and
Sources verification, per-form stress, Russianism checks, the immersion bands (A1 keeps its
designed English support), decodable print across the whole page, answer keys, cross-family
review and R-12 all apply. The adapt-mode engine design lands with the engine change
(`docs/epics/fresh-build-a1-adapt-mode.md`, a separate PR). The work goes phase by phase,
starting with A1.1; the owner reviews phase 1 before phase 2. The fresh-build A1 plans
(`introduction-to-ukrainian` v26/v27, the module 2 wave) are retired for A1 and kept as
reference only. The A1-v1 edition stays published under R-05.

- **A1 audio (D5).** Every A1 lesson opens on audible Ukrainian. Models use credited Ukrainian
  Lessons (Anna Ohoiko) clips where one matches. Where none matches, any other audio source
  (human recordings or TTS) is an owner decision before those lessons build.
- **A1 lesson count (D6, superseded as plan count by `dec-022`).** [`plans/a1-plan-v4.md`](../../plans/a1-plan-v4.md)
  (provisional count of 65 lessons) replaces the 130-lesson cut map in `a1-cut-plan.md` (`dec-021`).
  New material in a lesson remains practice (listening, speaking, writing), never more prose.

- **R-12 No hand edits.** `module.md` and its siblings are produced by the engine. A defect is fixed
  in the plan, prompt, gate or code that caused it. In A1 adapt mode a defect in an old block is
  fixed in the engine's adapt step, through the lesson's fix list; never by hand in the output or in
  `a1-v1/`.
- **R-13 Fast tools.** The sources MCP must support heavy batch use: many words per call, compact
  responses, one "word card" call for morphology + stress + level + meaning (#8398). VESUM alone is
  not enough; ULIF data and the Atlas dictionary are part of the evidence base.

- **R-22 Stress is per form.** Each inflected form of a Ukrainian word may carry a different
  stress (`рука́`, `ру́ку`; `руки́` genitive singular vs `ру́ки` plural). Plans, word cards, gates
  and lessons treat stress at word-form grain, keyed by the form's grammatical tags — never one
  stress per lemma.

### Language and immersion

- **R-14 A1 immerses gradually.** English scaffolding in A1 is by design and recedes lesson by
  lesson, student-aware: the learner has completed every lesson before this one.
- **R-15 A2 is Ukrainian.** A2 is fully Ukrainian with occasional English support. From A2 the
  English share is never raised.
- **R-16 Simple Ukrainian.** In A1 and A2 the Ukrainian itself is very simple and fits the level of
  the learner that the specific lesson is aimed at — vocabulary and grammar the learner has met, plus
  what this lesson introduces.
  *Reading fixed by the operator, 2026-09-21 (plan schema revision 8):* the limit is on the
  **words** a lesson uses and on the grammar it **explains**. A form of a known word whose category
  has not been taught yet may be used; the learner memorises it and learns the system later
  ("it is normal. later he will learn about it").
- **R-35 The sources are the single source of truth for Ukrainian; they override any model,
  including the Ukrainian expert seat** (operator ruling 2026-09-21).
  - The authorities are the project's own corpus and reference data: the school textbooks in the
    corpus, Правопис 2019, VESUM, and the ULIF database (paradigms, per-form stress, homonyms,
    phraseology), with the dictionaries and the style guide already in `data/sources.db` behind
    them.
  - A model — Gemini in the AGY lane, or any other seat — is the reader and judge of those
    sources, not an authority beside them. A language claim from a model is accepted only with
    the source that supports it (tool output, chunk id or entry id). A claim that contradicts a
    source loses. A claim the sources are silent on is recorded as *unsupported by source* and
    stays open; it is never promoted to fact because a model said it, and never applied to
    learner content on that basis alone.
  - Where two sources disagree, the disagreement is reported with both citations and goes to the
    operator; nobody averages them.
  - This applies to every artifact: arcs, plans, evidence packs, lessons, activities, reviews. It
    refines, and does not replace, the existing rule that Ukrainian forms, stress and morphology
    are tool-verified and never recalled from memory.

### Learner experience

- **R-17 Exercise-rich.** Lessons carry many activities, inline and in the workbook tab.
- **R-18 Video.** A lesson includes YouTube video where a suitable one exists; the plan names it.
  No video is invented or guessed; a lesson without a suitable video simply has none.
- **R-19 Engaging activities.** Activities must be pleasant to use. **Quiz** and
  **find-and-fix-the-error** are the models. Today's **true-false** and **fill-in-the-blank** are
  the examples of a dull experience. Whether each is redesigned or retired is decided by a
  cross-family design discussion, because it changes `docs/best-practices/activity-pedagogy.md`,
  the activity schemas and the site components.

- **R-33 Practice decks are part of the plan and are built with the module.** Each lesson plan
  names what goes into practice (its core vocabulary and authorised forms, stress items, and the
  patterns its activities drill); the deck is generated deterministically from the plan and the
  level word store, in the same build as the lesson — not a later phase. Spaced scheduling across
  lessons and modules is the existing Practice Hub's job (#4387); modules feed it and do not
  re-implement it. **Honest gap (verified 2026-09-21):** `scripts/audit/generate_practice_deck.py`
  only builds whole-level decks from `data/atlas.db`, and the Practice Hub only consumes those
  level shards and daily pools. A per-lesson deck generator and a Practice Hub feed for module
  decks do not exist yet; both are build prerequisites and get their own child issues.
- **R-34 Every taught word has an Atlas entry.** A vocabulary card links to the word's Atlas
  dictionary entry. If the entry is missing when a module is built, the build triggers Atlas
  enrichment for that word through the Atlas pipeline — deterministic, from dictionary sources, never
  LLM-written (decision 2026-09-11) — and reports any word that still has no entry instead of
  linking to nothing. **Honest gap (verified 2026-09-21):** `scripts/lexicon/enrich_manifest.py` is a
  full-batch generator with no single-word entry point, and `scripts/atlas/fill_local.py --slug`
  only enriches articles that already exist. Admitting one new lemma, enriching it and exporting
  its shard on demand must be built (Atlas lane, #4387) before the build can trigger it.

### Scope and order

- **R-20 Levels.** A1 first, then A2, B1, B2, using the same schema, engine and workflow.
- **R-21 Evidence packs and workflow.** Plans, evidence packs and the build workflow are all
  improved as part of this work, not only the prompts.

### Pipeline (accepted by the operator 2026-09-21)

- **R-24 Build order.** Arc → module **plan** with `lessons[]` → **evidence pack** → module
  structure (landing, lesson skeletons, learner state per lesson) → lessons, one writer call per
  lesson → recap lesson, written last from the module's actual lessons → gates → cross-family
  review → publish.
- **R-25 Evidence pack replaces the wiki essay as pipeline input.** One pack per module, built
  with the sources MCP, then frozen and hashed. It is structured data, not prose: per teaching
  point, verbatim textbook quotes with chunk ids, model exercises from the textbooks, example
  sentences, known learner errors, verified word records with form-grain stress, videos. The
  reasoning the old wiki carried (why this order, what English speakers get wrong) lives in the
  plan as a short rationale per lesson.
- **R-26 The writer does not search.** A lesson writer receives that lesson's plan entry, that
  lesson's evidence, and the learner state "completed lessons 1..n−1"; in A1 adapt mode also the
  lesson's reviewed block selection and fix list. The MCP is used after the
  draft, for verification.
- **R-27 Lesson shape follows the textbooks.** Theory in small steps, each followed by practice,
  then a larger practice block — the exercise density of the school textbooks in the corpus.
- **R-28 Coverage is deterministic.** Every evidence id a lesson plan lists must be used and cited
  in that lesson. This replaces the LLM wiki-coverage judge and its correction loops.
- **R-29 Seminars later.** The same structure will reshape seminar modules; that is out of scope
  until A1 is done.

### Immersion and pedagogy (A1 updated by #10105; A2+ unchanged)

- **R-30 Vocabulary-based A1 scaffolding (#10105, approved R1–R12).** Fresh A1 uses
  unique cumulative core vocabulary before the lesson, excluding base/incidental vocabulary;
  names retain the existing counting semantics. The preserved keys are compatibility identifiers,
  not module selectors. Missing, noninteger, boolean or negative counts fail closed.

  | Core count | Existing key | Advisory Ukrainian share |
  | --- | --- | --- |
  | 0–24 | a1-m01-03 | 0–15% |
  | 25–59 | a1-m04-06 | 10–20% |
  | 60–139 | a1-m07-14 | 15–30% |
  | 140–241 | a1-m15-24 | 25–40% |
  | 242–399 | a1-m25-34 | 35–50% |
  | 400–599 | a1-m35-54 | 45–60% |
  | 600+ | a1-m55+ | 55–70% |

  These are uncalibrated editorial parameters. Authentic methodology supports scaffolding,
  not these exact percentages. ULP observations are an attributed comparator, not calibration;
  140/242 are inherited thresholds, while 25/60/400/600 are editorial additions.
  Explicit `ArcPosition.band_key: a1-orientation` selects English orientation per lesson,
  for `about` lessons (`kind: about`) only (owner order C-9741, 2026-12-05T22:03Z;
  approved by `claude-cto` decision D3 in the `turn-a1-20` brief, sha256
  `4458b66a49a7d9d154260541f1baad1a65bf430bc738b220c2b74f04621d947d`, 2026-12-06T02:55:18Z):
  no advisory share, overview exemplars only, zero new core words, and (when an `about`
  lesson closes the module) an English practical orientation recap with no Ukrainian
  production requirement. Every non-`about` lesson at an `a1-orientation` position (for
  example, A1 module 1 lesson 2 introducing activity types practising real Ukrainian)
  takes the normal A1 band computed from cumulative core vocabulary, may introduce
  recorded core words, and receives the matching writer band and review expectations.
  Normal zero-core lessons select the first band (`a1-m01-03`). Module position never
  selects orientation, and a missing or invalid lesson kind fails closed. #10108 owns
  the arc declaration/generation.
  Fresh lesson payloads at every level carry no dialogue/example/vocabulary minimums or replacement quota;
  the uncalibrated marker remains. Legacy structural overrides are unchanged.
  A2 remains 75–100% bridge, 85–100% ramp/first 20, 90–100% through 50, 95–100% thereafter;
  B1+ remains full immersion. #10132 removes module targets from A2+ lesson payloads;
  any lesson-minimum calibration remains separately owned by curriculum-upgrade and requires scoped approval.
  Accepted legacy `a1-v1` audit range drift and top-band reachability at the plan milestone
  belong to the curriculum-upgrade driver; no second policy is introduced. No automated
  a1-v1 audit consumer was found in workflows. #10110 owns learner pilot proof/calibration.
- **R-32 The State Standard is a minimum, ULP is the schedule.** Every A1–B2 requirement of the
  State Standard 2024 must be covered at its level. Teaching something earlier than the Standard
  places it is allowed when ULP does so at the matching point of its course; the arc records the
  ULP evidence. Gates and reviews treat the Standard as a floor, not a ceiling.
- **R-31 ULP / Anna Ohoiko pedagogy is the model.** `docs/best-practices/ulp-presentation-pattern.md`
  (her seven practices and the S1→S6 progression) and the 2026-05-13 immersion decision stay
  binding for plans, evidence packs and lessons.
- **Design note for the schema child.** The bands are keyed by *module number* today. With lessons,
  and an arc that may renumber modules, the key has to become the learner's position in the
  course (cumulative lessons and vocabulary), not a module index — otherwise a renamed or split
  module silently changes its immersion band.

### Sequencing

- **R-23 Planning does not wait; implementation waits for data.** Atlas and the ULIF intake are a
  parallel project and the ULIF intake is slow. Curriculum planning (requirements, plan schema,
  arcs, module and lesson plans for every level) proceeds now. Module builds start only when the
  data base is ready for that level ("base ready for A1" is defined on #8400). Plan fields that
  need form-grain stress or a word card are marked pending and filled from the base when it lands;
  nothing is filled from memory in the meantime.

## 3. Roles

Design and planning sit with the curriculum-upgrade driver seat. Other fleet agents implement from
the driver's briefs. Ukrainian language questions are settled from the sources (R-35): the
sanctioned language lanes read and apply those sources and cite them; they do not outrank them.
Every review of record is cross-family at the exact head.

## 4. Open questions for the operator

The operator said some things were probably left unsaid. These are the gaps the driver can see;
each has a proposed default that applies unless corrected.

| # | Question | Proposed default |
| --- | --- | --- |
| Q1 | What counts toward the roughly 45-minute guide — reading, videos, inline activities, workbook? | All learner work on the lesson page, workbook included. Size is judged by job and content adequacy; counts are descriptive and there is no numeric word, activity, item or time gate. |
| Q2 | Does each lesson keep the four tabs (Урок · Словник · Вправи · Ресурси)? | Yes, per lesson; the module landing aggregates. |
| Q3 | Is the learner state tracked per lesson rather than per module? | Yes — "has completed lessons 1..n−1" at lesson grain, including vocabulary met. |
| Q4 | May the new arc rename, split, merge or reorder the 55 A1 modules? | Yes, where the arc review agrees; slugs of published `/a1-v1/` pages do not change. |
| Q5 | Checkpoint modules: keep them, and do they follow the same lesson layout? | Keep; a checkpoint is lessons of mixed review and a self-check, no new material. |
| Q6 | Which video sources are acceptable? | Channels already in the corpus first (ULP and the others in `data/external_articles/`); anything else needs a recorded reason. Link rot is checked by a gate. |
| Q7 | Should vocabulary cards link to the Atlas dictionary entry for the word? | **Operator:** yes, and a missing entry is generated through the Atlas pipeline — see R-34. |
| Q8 | Should lessons feed spaced review (practice decks) across lessons and modules? | **Operator:** not later — decks are planned and built with the module — see R-33. |
| Q9 | Audio: is recorded or synthesized pronunciation in scope for A1? | Out of scope here; videos carry pronunciation. Revisit after A1. **Revised 2026-12-07 for A1 (D5):** see "A1 audio" in §2 Build engine. |
| Q10 | What does "better wiki" mean concretely? | **Operator:** no — no wiki is generated for core modules; the evidence pack replaces the wiki as the model's research input. |
| Q11 | When A2 is rebuilt, is the current A2 archived like A1 (`/a2-v1/`)? | Yes, same pattern. |

## 5. What "done" means for this document

The operator has read it, corrected it, and the corrected version is merged. Requirements added
later get the next free id; ids are never reused.
