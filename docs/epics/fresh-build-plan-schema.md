# Fresh lesson-based build — plan and evidence-pack schema (design)

> Sub-epic #8397, child 3. Status: **design draft r9** (r1 reviewed by AGY `gemini-3.8-flash-high`, task
> `design-review-8397-schema-r1`: REVISE, 7 findings, all folded in) by the curriculum-upgrade driver, for
> cross-family design review and operator correction. Implements requirements R-01…R-09, R-22,
> R-24…R-28, R-30, R-32, R-33, R-34, R-35 of [`fresh-build-requirements.md`](fresh-build-requirements.md).
> **Revisions 3–7 (2026-09-21):** §2a added — the semantics the plan validator needs, found while briefing
> #8412 (a pre-dispatch critic showed that rules 1–7 could not be implemented without guessing). The
> first code against this design is the arc data file (#8411, merged). Revision 4 folds in two independent
> reviews of revision 3 (`design-review-8412-r3`, Gemini lane, 10 findings; `critic-8412-design-r3`, Kimi seat, 5);
> revision 5 folds in the six findings of the confirming review (`design-review-8412-r4`). On its finding about
> `recycled` versus planned learner state, the accepted §4 and §5 are kept: planned state remains the writer's
> allowlist, and `recycled` is defined as the subset a lesson commits to re-expose.
> **Revision 8 (2026-09-21) — forms are not restricted, lemmas are (operator decision).** Asked which forms a
> lesson writer may use (#8431, question 1), the operator answered: *"allow yes, if something is have not
> tought yet the student has to memorize it. it is normal. later he will learn about it."* A writer may use
> **any form of an allowed lemma**; a form whose category the learner has not been taught is met as something
> to memorise and is not explained. Changed: §2 (the meaning of a lesson's `forms` list), §3 (the word store
> holds full paradigms), §4 (planned state; the new paragraph on forms), §6 (the inventory gate). R-16 is read
> accordingly: its limit is on vocabulary and on what a lesson *explains*, not on the forms of known words.
> **Revision 9 (2026-09-22) — the fields the two contracts need; the contracts themselves.** The lesson writer
> contract ([`fresh-build-writer-contract.md`](fresh-build-writer-contract.md), #8431 r3) and the review contracts
> ([`fresh-build-review-contracts.md`](fresh-build-review-contracts.md), #8430 r4) are §5 and the *review* row of §6,
> kept as their own files; each was critiqued by two independent seats (AGY, Codex) and **accepted by the operator on
> 2026-09-22**. §2 gains `dialogue.step`, `dialogue.speakers[].evidence`, `dialogue.places`,
> `steps[].needs`, `steps[].paradigm` and `activities[].error_refs` (writer contract §1b; learner state #8414: names are
> admitted by id, never by string). §3 fixes what a built lesson records (`evidence.lesson_entry_sha256`, #8413 Brief C).
> The build order and the packages are in [`fresh-build-build-program.md`](fresh-build-build-program.md).

## 1. Three artifacts, one owner each

| Artifact | Path | Owns | Does not own |
| --- | --- | --- | --- |
| **Level arc** | `curriculum/l2-uk-en/lesson-plans/<level>/_arc.yaml` | module order, one-sentence job per module, the progression table (letters/sounds, grammar, vocabulary themes), learner-position checkpoints | lesson detail |
| **Module plan** (schema v2) | `curriculum/l2-uk-en/lesson-plans/<level>/<slug>.yaml` | `lessons[]`: each lesson's job, inventory, steps, activities, videos, rationale, targets | source text, word facts |
| **Evidence pack** | `curriculum/l2-uk-en/evidence/<level>/<slug>.yaml` + `.lock` (sha256), plus the shared level word store `evidence/<level>/_words.yaml` | the frozen source material and verified word records that lessons cite by id | sequence, pedagogy decisions |

**Why `lesson-plans/` and not `plans/`.** `curriculum/l2-uk-en/plans/<level>/` already holds the
old-format plans — for A1, 55 files whose names equal all 55 slugs of the new arc — and §7.4 keeps
them on disk unconverted. Seven existing tools also read every `*.yaml` in that directory as an
old-format plan (`scripts/build/vocab_gen.py`, `scripts/build/plan_tracking.py`,
`scripts/generate_mdx/generate_objectives.py`, `scripts/generate_mdx/generate_plan_markdown.py`,
`scripts/rewrite_activity_hints.py`, `scripts/tools/fix_plans_phase1.py`,
`scripts/tools/enrich_summary_points.py`). The new artifacts therefore live under their own root,
named for what it holds rather than for a schema version. Rules that follow: the new validator
and every new reader are scoped to `lesson-plans/` and refuse files outside it; any lookup of "the
plan for slug X" takes the root explicitly and never searches both; the evidence-to-plan join by
slug names `lesson-plans/` explicitly. (Found 2026-09-21 while implementing #8411; decided on the
sanctioned design consult recorded on #8397.)

Two more files live beside the plans and are owned by the validator's tooling, not by an author's
prose: the level grammar registry `lesson-plans/<level>/_grammar.yaml` and the generated scope
sidecars `lesson-plans/<level>/_scope/<slug>.yaml` (both defined in §2a). Every name in that
directory that begins with an underscore is not a plan.

Sequence exists in exactly one place (the plan). Facts exist in exactly one place (the pack). That
is the structural answer to the Module 1 failure, where plan, derived lesson map and content each
carried their own version of "what this module teaches".

### Explicit exact-byte retirement (#10108)

A level may have `_retired.yaml`, an append-only record with exactly
`retirement_schema: 1`, `plans` and `routes`. Each plan entry has `slug`,
`sha256` (64 lowercase hexadecimal characters) and `old_position` (positive
integer). Each route entry has `slug` and `old_position`. Unknown or duplicate
keys, invalid values or duplicate entries fail as `retirement_record_invalid`.

Only the exact recorded plan bytes are excluded by shared `active_plan_paths`
and refused by `load_plan` as `plan_retired`, before builders read other inputs.
A changed replacement file is ordinary, including arc, evidence, review and
promotion gates. Arc mismatch alone never retires or hides a plan. Whole-level
validation names current exclusions; zero active plans exits 0 and proves no
plan's quality. Retired plans, scope and state/receipt/evidence bytes remain
preserved. Recorded routes generate empty retired MDX stubs outside arc order;
intersection with the active arc fails. Landing scope requires an active plan,
and reviewed badges require `plan_review_status` freshness, never a bare verdict.

## 2. Module plan v2

Top-level fields kept from v1: `module`, `level`, `sequence`, `slug`, `version`, `title`,
`subtitle`, `focus`, `objectives`, `connects_to`, `prerequisites`, `register`, `changelog`.
Optional v2 top-level field: `overview_en` (learner-facing English prose, `minLength: 40`, stating
concretely what is taught — the actual sounds, words, forms, or cited facts — with no course,
journey, or motivational filler talk; optional in schema so already-promoted plans stay valid,
required on every new A1 Contract 1 `--provisional-pack` submission as `overview_en_missing`,
copied into arc data by `build_arc_landing.py`, and rendered on the module page introduction).
`overview_en` is A1-only: the validator refuses it on any plan above A1 as `overview_en_level`,
because from A2 the English share is never raised (R-15). A Ukrainian-language module overview
for A2 and above is future work.

Removed from the plan (they move): `minutes` (computed, §2a); `content_outline` and the module-level `word_target`
(→ per lesson); `references` and `vocabulary_hints` (→ evidence pack); `pedagogy: PPP` as a
module-wide label (→ lesson `shape`).

```yaml
plan_schema: 2
overview_en: "Concrete English overview of what this module teaches (sounds, words, forms; no course or journey talk)."   # optional in schema; required for new A1 Contract 1 submissions
arc_ref: { level: a1, position: 1 }        # must match _arc.yaml
evidence_ref: { path: evidence/a1/<slug>.yaml, sha256: <lock> }

lessons:
  - n: 1
    slug: sounds-and-letters                # stable; becomes /a1/<module>/<n>/
    title: "…"                              # Ukrainian; must describe what the lesson does (R-07)
    kind: teach                             # teach | practice | recap | checkpoint | about (§2a)
    # closes_with_recap: true              # only on a last `teach` or `about` lesson that closes the module (rule 1b)
    job: "One sentence: what the learner can do after this lesson that they could not before."
    rationale: "Why here, why in this order; what English speakers get wrong."   # replaces wiki prose
    # word_target: <n>                    # optional deprecated legacy metadata; ignored by all gates
    inventory:
      phonetics: { letters: [А, О, У], sounds: [] }   # optional block; A1 letter modules only
      grammar:                              # named points; ids are stable within the level (§2a)
        - { id: G-a1-001, point: "One sentence naming the point.", evidence: [T-003] }
      vocabulary:
        core:                               # actively taught; enters learner state as "known"
          - lemma: мама
            evidence: W-012
            forms: ["noun:anim:f:v_naz", "noun:anim:f:v_zna"]   # forms this lesson teaches and drills (r8; R-22)
        incidental:                         # allowed in dialogues/situations, glossed inline,
          - { lemma: кава, evidence: W-040 }  # NOT counted as known; no `forms` — nothing is taught or drilled (r8)
        recycled: [W-003, W-007]            # word-store ids introduced in an earlier lesson or plan (§2a)
    steps:                                  # textbook shape: theory step → practice, repeated (R-27)
      - id: s1
        kind: teach                         # teach | practice | recap (§2a)
        teach: "Point taught, in one sentence."
        introduces: { letters: [А], grammar: [G-a1-001], vocabulary: [W-012] }   # §2a
        uses: { grammar: [], vocabulary: [] }                                     # §2a
        evidence: [T-003, T-007]            # pack ids; every id must be used and cited (R-28)
        practice: [a1, a2]                  # activity ids below; disjoint from consolidation (one placement per activity)
        needs: [example, paradigm]          # r9: the record kinds this step's blocks need (example | quote | error | video | culture | paradigm);
                                            # the engine's preflight checks each exists before the writer is called (writer contract §4)
        paradigm: { id: P-01, word: W-012, forms: ["noun:anim:f:v_naz", "noun:anim:f:v_rod"] }   # r9, optional: a table of forms the
                                            # engine generates from the word record in this order; the writer places it (writer contract §1)
      - id: s2
        …
    consolidation: [a5, a6, a7]             # the larger practice block closing the lesson; disjoint from step practice (one placement per activity)
    activities:
      - id: a1
        type: quiz
        placement: inline                   # inline | workbook
        focus: "Pedagogical guidance; declared fields below bind the corresponding facts."
        targets: [W-012]                    # optional in PR1; scored keys or unscored presented words, never distractors
        options: [мама]                     # closed Cyrillic printed pool, NFC and exact case (quiz/fill-in)
        learner_reads: [T-003, {ref: X-004, words: [мама]}]  # full pack print or source-attested selected words
        model: X-004                        # optional: textbook exercise it is modelled on
        error_refs: [E-001, E-002]          # r9, required when type is error-correction: the E- records its items may draw on (writer contract §1c)
    videos:
      - evidence: V-002                     # never a bare URL; the pack verifies it (R-18)
        use: "Where in the lesson and why."
    dialogue:
      step: s3                              # r9: the step that hosts the dialogue block (writer contract §1b)
      situation: "…"
      setting: "…"                          # place and objects, as v1 required
      speakers: [ { name: Оксана, role: waiter, gender: f, evidence: W-301 }, { name: Тарас, role: customer, gender: m, evidence: W-302 } ]
                                            # r9: a name is a word record with its case forms; the inventory gate admits it by id (#8414)
      places: [ { name: Київ, evidence: W-310 } ]   # r9, optional: place names used in the dialogue, by record
      register: informal                    # informal | formal
      target_grammar: "…"                   # what the dialogue exists to show
      evidence: [T-010]                     # r9: includes the EX- records of attested exchanges for this situation (writer contract §5)
    practice:                               # R-33: the deck is generated from this + the word store
      vocabulary: core                      # every core lemma of this lesson, in the forms it teaches;
                                            # the deck generator adds this lesson's `recycled` ids itself
      stress: [W-012, W-019]                # word records whose stress placement is drilled
      patterns: [a2, a5]                    # activity ids whose pattern is recycled into the deck
    reading_passages: []                    # optional; B2+ and seminar tracks later
```

Rules the validator enforces (all deterministic):

1. `lessons` is non-empty; `n` is 1..N contiguous. The module closes with a recap (R-03) in exactly
   one of two shapes: (a) the last lesson has `kind: recap`; or (b) the last lesson is `teach` or
   `about` and carries `closes_with_recap: true` with a final `recap` step that introduces nothing
   — allowed only when the module has at most two teach/about lessons, and flagged for the plan
   review to confirm. Only checkpoint modules are exempt from the closing-recap shapes: all their
   lessons are `checkpoint`, with no new inventory. At an explicit `a1-orientation` position, the
   module must close with an approved practical recap `task` (R-30, R-03) — an English practical
   orientation recap when the closing lesson is `kind: about`, or a normal A1 practical recap when
   the closing lesson is non-`about` — while any `about` lessons remain completely exercise-free
   and add zero core words (`orientation_core_words`).
2. The recap lesson has empty `inventory.vocabulary.core`, empty `phonetics` and `grammar`, and no `teach` steps (§2a).
3. Every `evidence` id exists in the locked pack; the pack hash matches `evidence_ref.sha256`.
   Word ids (`W-…`) resolve in the shared level word store `evidence/<level>/_words.yaml`, which
   has its own `.lock` (§7.2); every other id resolves in the module pack.
4. Every `inventory.vocabulary.recycled` id and every id a step `uses` was introduced earlier: in an
   earlier lesson of this plan or in the plan of an earlier arc position (grammar and vocabulary
   used inside the lesson that introduces them must be introduced in an earlier step). The arc is
   not an input to this check (§2a).
5. Union of lesson `core` inventories equals what the arc says this module introduces — nothing
   more, nothing less (limited today to what the arc carries as data — §2a). A generated,
   structured `scope` (letter count and list, grammar points, core-lemma count) is **derived from
   the lessons by the validator, never typed**, and kept as a sidecar file (§2a); the landing page
   renders its numbers from it. The deterministic title check is
   limited to enumerated letter lists found in `title`/`subtitle`, which must equal the `scope`
   letter list (a subtitle enumerating seven letters over lessons that teach 33 fails here);
   digit quantities are not parsed and are reported as not checked (§2a).
   Broader "does the title describe the job" is judged in the cross-family plan review.
6. Every `teach` step in a non-`about` lesson has at least one practice activity; activity types
   are in the level's allowlist; planned practice linkage and workbook presence are checked without
   count quotas. Each activity has one placement — either in a step's `practice` list or in
   `consolidation`, never both (`activity_in_step_and_consolidation`). An `about` lesson
   (language-about orientation/context, no exercises) carries **no** activities: its `teach` steps
   need no `practice`, it is exempt from workbook presence, and any non-empty `activities`,
   `consolidation`, `practice.patterns`, or `steps[].practice` fails `plan-validate` with
   `about_lesson_has_activities`. Other lesson kinds keep rule 6 unchanged.
7. No Ukrainian word form, stress or morphology appears in a plan except as a reference to a pack
   word record; every `forms` tag cited in a lesson must exist in that word record.

### 2a. Semantics the validator needs (revision 3, 2026-09-21)

Rules 1–7 above use words that were not yet mechanical. They are defined here; where a number or
a data source does not exist yet, the validator **reports the rule as not checked** — it never
passes silently and never invents a value.

- **Files in `lesson-plans/<level>/`.** A module plan is `<slug>.yaml`. Every other file or folder
  there begins with an underscore and is never a plan: `_arc.yaml`, `_grammar.yaml`, and the folder
  `_scope/`. Every reader of plans must skip names that begin with `_`.
- **Lesson kinds and step kinds.** Step kinds are `teach | practice | recap`. `teach` steps exist
  only in `teach` or `about` lessons. A `practice`, `recap`, `checkpoint` or `about` lesson
  introduces nothing: its `inventory` has empty `phonetics`, `grammar` and `vocabulary.core`, and
  none of its steps carries `introduces`. An `about` lesson also forbids `activities`,
  `consolidation`, `practice.patterns`, and `steps[].practice` (`about_lesson_has_activities`), and
  is exempt from workbook presence. A `recap` step is the closing step of rule 1(b) (on a final
  `teach` or `about` lesson carrying `closes_with_recap: true`) or a step of a `recap` lesson; a
  `practice` step rehearses what is already introduced. A `checkpoint` lesson has `practice` steps
  only, or none. Only checkpoint modules are exempt from rule 1's closing shapes.
- **"Introduces" is declared, not inferred.** A `teach` step
  carries `introduces: { letters, grammar, vocabulary }` (ids, any list may be empty) and may carry
  `uses: { grammar, vocabulary }`. A lesson's `inventory` must equal the union of its steps'
  `introduces`: `phonetics.letters` ↔ letters, `grammar[].id` ↔ grammar, `vocabulary.core[].evidence`
  ↔ vocabulary. An item introduced in two steps, or present in the inventory and in no step, fails.
  A `practice` or `recap` step has no `introduces`, or an empty one. "A recap lesson introduces nothing" (rule 2)
  and "a final `recap` step that introduces nothing" (rule 1b) mean exactly this.
- **Grammar points** are records `{ id, point, evidence }`. The id is `G-<level>-<nnn>`; `point` is
  one English sentence; `evidence` lists pack ids. Level-wide uniqueness needs a registry, because
  plans are drafted out of order: `lesson-plans/<level>/_grammar.yaml` is an append-only list of
  `{ id, point, introduced_at: { position, lesson } }` (plus `superseded_by: <id>` on a record that
  a later one replaces). A plan may introduce only an id that the
  registry assigns to that position and lesson with the same `point`; an id is never removed or
  renumbered. `plan-validate` checks the plan against the registry and the registry for duplicate
  ids. Append-only is mechanical, not a review courtesy. `plan-validate --strict` compares
  the registry with the same file at `git merge-base HEAD origin/main`: every record present there
  must still be present, in the same order, with `id`, `point` and `introduced_at` unchanged; new
  records come only after them. The single permitted change to an existing record is adding
  `superseded_by: <id>`, where that id exists in the registry and is not itself superseded; a
  plan may not introduce or use a superseded id. Correcting a merged point's wording is therefore
  a deliberate act: a new id, and the old record kept and marked. Edge cases: if the file does not
  exist at the merge base (first registry, or a new level) every record is new and the check
  passes; on `main` itself the merge base is `HEAD` and the check passes; if no merge base can be
  computed (a shallow clone), `--strict` **fails** and says to fetch full history — the CI job
  that runs it checks out with full history.
  "Used but not introduced" (rule 4) means: every id in a step's `uses.grammar` or
  `uses.vocabulary` must have been introduced in an earlier step of the same lesson, an earlier
  lesson of the same plan, or a plan at an earlier arc position.
- **`recycled` and `uses`.** `vocabulary.recycled` is a list of word-store ids (not lemmas). Each
  must have been introduced in an earlier lesson or an earlier plan — never in the same lesson.
  Every id in a step's `uses.vocabulary` that this lesson does not itself introduce must be listed
  in `recycled`, and every `recycled` id must be used by at least one step.
- **Missing earlier plans fail closed.** If rule 4 needs the plan of an earlier position and that
  file does not exist under `lesson-plans/<level>/`, validation fails with the missing positions
  listed. `--allow-missing-prior` turns that failure into a printed, machine-readable waiver
  (`waived: prior_plans_missing`) for pilots written out of order; a waived run is never reported
  as a clean pass. Enforcement point: the build preflight and CI call `plan-validate --strict`,
  which rejects every waiver flag, so a plan that needs a waiver cannot be built or merged as
  buildable.
- **The arc side of rule 5 is limited by the arc's data.** The arc file carries structured
  `letters` for the literacy positions and prose for everything else. Rule 5 therefore checks
  `arc_ref`, the slug, and letter equality (and that non-literacy plans introduce no letters), and
  reports `not_checked: arc_has_no_structured_grammar_or_vocabulary` until the arc gains such
  fields. Lesson counts are not compared with the arc's estimate; the module plan decides.
- **`scope` is a generated sidecar, never part of the hand-written plan:**
  `lesson-plans/<level>/_scope/<slug>.yaml`, written by `plan-validate --write-scope` and checked
  byte-for-byte by `plan-validate` (the same generate-and-check pattern as `_arc.yaml`). It holds
  the letter count and list, the grammar-point count and ids, and the core-lemma count, and —
  once it can be computed — each lesson's `minutes`. A `scope` key inside the plan file fails. The
  landing page and the arc review read the sidecar.
- **Title check.** This check reads the **module's** `title` and `subtitle` only; a lesson's title
  may name just that lesson's letters and is not compared with the module-wide `scope`. In the
  module `title` and `subtitle`, a run of two or more enumerated single letters must
  equal the `scope` letter list, or validation fails — that is the unambiguous case (the Module 1
  subtitle that enumerated seven letters over lessons teaching 33). Numbers are not parsed: a
  natural title may count something that is not inventory (days of the week), and a number that
  happens to equal a `scope` count proves nothing about the noun it modifies. The validator
  therefore always reports `not_checked: title_quantities_not_parsed`, quoting any ASCII digits it
  found in the title and subtitle, and the cross-family plan review checks stated quantities,
  digits or words, against the `scope` sidecar. There is no separate "attention" status: the
  validator's outcomes are failure, `not_checked` and `waived`, nothing else.
- **`minutes` is not a plan field.** Decision 7.3 stands: it is computed. Since #10104
  (2026-10-08), the reading time it uses comes from the actual content; `word_target` is
  deprecated and ignored. Until the constants it
  needs exist (reading speed, per-type activity time), it is not computed either, and the
  validator reports `not_checked: minutes_constants_undefined`. A `minutes` key in a plan fails.
- **`word_target`** is optional deprecated legacy metadata. If present, it is a positive integer;
  it has no default and is ignored by all gates, not a minimum. Lessons are sized by job and
  content, using about 45 minutes of total learner work as guidance, never a quota.
- **Structured activity declarations (#9541, decision #9540).** The schema gives optional shape,
  just as for `error_refs`; the validator owns requiredness. Presence, including `[]`, is authoritative
  for that field. `focus` remains writer/reviewer guidance and cannot override a declaration; gates
  do not infer targets, options or learner-read words from it when the corresponding field is present.
  - `targets`: unique word-store ids `[W-…]`. On scored types they are keys/word targets; on
    `letter-grid`, `observe`, `phrase-table` and `watch-and-repeat` they are presented words.
    Distractors and excluded words are omitted. `[]` declares no word targets (letters/sounds/numbers
    can still be tested). C1 fails an unknown, out-of-set or later-introduced target at the earliest
    step linking the activity in `practice`, otherwise at lesson end, even for unlinked activities.
  - `options`: strings forming the complete permitted pool of Cyrillic printed choices, including
    distractors; English labels allowed at A1 are not listed. Preserve NFC and exact case; phrases
    and the empty-completion string are allowed. Item subsets/permutations are permitted, not a
    fixed item sequence. `quiz` and `fill-in` require the field; unscored types forbid it, even `[]`.
    These two policy checks are notes in PR1 so legacy plans keep passing `--strict`; PR2 promotes
    them to failures. Non-NFC strings already fail. In letter-stage modules C18 checks every letter
    of every declared option at its activity's step; a recording never exempts printed options.
  - `learner_reads`: pack ids or `{ref, words: [...]}` selectors. An id means all printable text
    of that pack record; a selector means only its listed source-attested words/formulas. Each
    selection must occur as a contiguous token run in the record's print (line wrapping is
    whitespace), with NFC spelling and exact case. Non-printable/unknown refs and absent selections fail even outside letter-stage
    modules. In a letter-stage module C21 also fails untaught letters in declared print at the
    activity's step. Teacher-read framing is excluded from the declaration, not inferred from focus.
  - C26 reads a comprehension activity's `targets`, not W-ids mentioned in its focus. Host bindings
    retain the writer contract's `kind: comprehension` and `host: {kind, ref}` syntax (no new host
    field). Unknown targets fail; a known target absent from resolvable quote/video hosts fails.
    Word/formula spellings match contiguous token runs, not unordered token membership. Drafted
    dialogue hosts and transcription-only evidence remain notes. Sibling host declarations do not
    shelter declared targets. Dialogue `target_grammar` and step teach-text directives retain their
    legacy advisory/print checks because these fields do not declare those facts.
  - Absent fields retain existing prose-derived outcomes until PR2 migration. The writer templates
    expose declared fields as binding constraints only when defined; undeclared-plan prompts retain
    identical bytes. These checks prove the plan; verbatim option rendering and automated comparison
    of the draft with its plan are a separate follow-up owned by the curriculum-upgrade driver.
- **Activity counts** are descriptive, with no numeric lesson quota. The type allowlist is the
  set of definitions in `schemas/activities-<level>.schema.json`, read at run time.
- **A1 workbook presence (#8889 §A1):** every lesson except a recap has at least one activity with
  `placement: workbook`. The recap keeps the R-03 / A1 arc D4 shape below and does not gain a
  second exercise set. This is a presence rule, not a numeric per-lesson floor.
- **Rule 7, precisely.** An inventory entry (`vocabulary.core` and `vocabulary.incidental`) names a
  word as `{ lemma, evidence, forms }` where `evidence` resolves to a word-store record, `lemma`
  equals that record's lemma, and every tag in `forms` exists in that record. Since revision 8 `forms`
  is **required on `core`** (the forms the lesson teaches and drills) and **absent on `incidental`**
  (an incidental word is neither taught nor drilled, and any of its forms may be used — §4); the
  validator fails a `forms` list on an incidental entry, so that nobody reads it as a restriction. Everywhere else —
  `recycled`, a step's `introduces` and `uses`, `practice.stress` — a word is a bare `W-…` id. Cyrillic text is otherwise allowed only in the prose fields a reviewer
  reads (module `title`, `subtitle`, `focus` and `objectives`; lesson `title`, `job`, `rationale`,
  `teach`, activity `focus`, structured `options` and `learner_reads[].words`, video `use`, the `dialogue` text fields and speaker names) and as single letters in `phonetics.letters` and `introduces.letters`. `connects_to` and
  `prerequisites` hold slugs and are ASCII.
  A combining acute or grave accent (U+0301, U+0300) anywhere in a plan fails: stress lives in the
  word store. Word forms quoted inside prose fields are not machine-checked; they are in scope for
  the cross-family plan review, which checks them against the sources (R-35). Every sentence of those prose fields is in
  one language (operator direction 2026-09-27; writer contract §6): an English sentence may quote a Ukrainian item only
  when it is about that item, never in place of the English word for the thing named — the plan review checks this.
- **A v1 plan** is any file without `plan_schema: 2`, or with a `content_outline` key. It is
  rejected with a message saying v1 plans are not read or converted (§7.4).
- **Failure, not-checked and waiver codes are a registry**, one constant per code in the validator
  package, listed in its `--help`; tests assert the exact set of codes a fixture produces.

### Pre-generated lesson guidance for plan and activity authors

A tutor reacts to the learner's actual sentences; a lesson must anticipate them and cannot ask back. This table is design guidance for plan and activity authors; it adds no writer scope beyond what the plan specifies.

| Tutor behaviour | Pre-generated lesson equivalent |
|---|---|
| "Природніше сказати" on the learner's own error | Anticipated-error notes ("Типова помилка -> правильно + чому") only where the plan carries evidence of real learner errors (UA-GEC via search_ua_gec_errors, plan known-difficulty notes); never invented errors |
| "Як кажуть носії" upgrade + a question that makes the learner use it | A planned production activity whose answer key requires the new expression |
| Immediate feedback | Answer keys with a one-line reason per wrong option where the activity schema has a field for it |
| Review mode (weave 3-5 items into a paragraph) | A planned recap activity reusing the lesson's items in one guided production task |
| Anki cards | Engine-generated vocabulary from the lesson's core and incidental records, using existing supported record fields and verified stress. Aspect-pair information and examples remain governed by the plan and cited records; this table adds no per-word example requirement. |
| Conversation / roleplay persona | Model dialogue for a real situation (docs/best-practices/dialogue-situations.md), then a guided role task |
| Personal interests | Topic variety decided at plan level (no per-learner personalisation) |
| "Mark stress only when confident" | Writer marks no stress; the engine applies only verified stress (writer contract §3) |
| Ask the learner / confirm / modes | Not applicable: each lesson is self-contained for its learner-state position; the plan must carry what the writer needs |
| Advantage the lesson has | Everything is verified and cross-family reviewed before a learner sees it |

### 2b. A1 activity planning and report (#8889, A1 phase)

Choose activities from the pack's textbook models (`model: X-…`) first. The plan fixes type,
placement, focus and order before the lesson writer runs. Declare `targets` for scored word keys
or unscored presented words (empty for glyph-only work), `options` for the quiz/fill-in Cyrillic
choice pool, and `learner_reads` for exact learner-decoded pack print (§2a). These fields describe
an activity's permitted content; they do not prescribe items or permit `focus` to expand the pool. Give every non-recap lesson workbook
practice that serves its teaching points. An A1 recap performs the approved practical plan task
using taught inventory (#10105; A1 arc D4). A story is optional support, and early A1 uses
English instructions instead of a story-question closure. It has no separate workbook exercise set. Do not use `classify` in a new plan;
`group-sort` is the supported sorting type.

The A1 placement table is the intersection of the activity definitions in
`schemas/activities-a1.schema.json` and the pedagogical placements in
`docs/best-practices/activity-pedagogy.md`. The generated validator table owns enforcement;
when the schema and pedagogy disagree, its discrepancy entry must state the resolution.
`classify` is defined in the legacy schema but forbidden in fresh plans. The legacy §3 matrix
in the pedagogy document remains the v1 reference; it does not grant fresh-build placement.

| A1 type | Fresh placement | Plan use |
| --- | --- | --- |
| `image-to-letter`, `letter-grid`, `watch-and-repeat` | inline | Short alphabet or pronunciation work |
| `divide-words`, `count-syllables`, `pick-syllables` | both | Syllable work |
| `anagram` | workbook | Word puzzle |
| `unjumble`, `order`, `odd-one-out` | both | Reordering or contrast |
| `observe`, `phrase-table` | both | Visual or substitution support |
| `match-up`, `group-sort` | both | Pairing or sorting; bind form records and feature groups as specified below |
| `quiz`, `true-false`, `fill-in` | both | Checks; true-false follows the unchanged host and cap rule in activity pedagogy |
| `error-correction`, `translate` | workbook | Find and fix or translation; A1 translation is workbook only |
| `classify` | forbidden | Deprecated; use `group-sort` |

At plan stage `plan-validate` emits an activity report per lesson and module: counts by placement
and type, distinct types per lesson and workbook, largest single-type share, longest same-type
run, and workbook presence. A field the stage cannot know is
`not_available_at_this_stage`. The draft report adds response opportunities and explanation
coverage; the rendered report counts workbook tasks actually rendered and playable. These
reports help the reviewer judge variety and volume; a type count by itself is not variety.
For a mapped v1 module, show v1 workbook activities and response opportunities beside the
fresh totals. A reduction needs a stated reason in the plan review; it is not an automatic gate.
No numeric word, activity, item or time quota applies. The reviewer judges objective coverage
and job adequacy; about 45 minutes of total learner work is guidance (R-01/R-04).

The draft report's response unit is fixed by type; the plan report cannot count the units that
depend on draft items. This table describes the A1 types and the shared counting rule where
applicable. Each `image-to-letter` choice item counts as one response opportunity.

| Type | Response unit |
| --- | --- |
| `quiz`, `fill-in`, `true-false`, `error-correction`, `odd-one-out`, `translate`, `pick-syllables`, `image-to-letter` | Each item |
| `match-up` | Each pair |
| `group-sort` | Each entry |
| `order`, `unjumble` | One per sequence |
| `anagram`, `count-syllables`, `divide-words` | Each word |
| `letter-grid`, `observe`, `phrase-table`, `watch-and-repeat` | Unscored; no response opportunity counted |

A1 group-sort names an A1 `grouping_feature` (`Gender`, `Number`, `Case`, `Person`, or
`VerbForm`), gives every group a `value`, and binds each entry to its word record and `why`.
An entry that can fit two values needs a resolution receipt from a language-lane seat of
another family than the writer, or the entry must be replaced. The engine may not choose
the analysis that matches the key. Match-up names `left_role` and
`right_role` (`form`, `gloss`, `question`, `answer`); any side with role `form` has its word
record, and each pair has a `why`. These are draft item fields, while the plan states the
activity type, focus, placement, model, and evidence it will need.

The owner approved activity contract revision 2 for #8397 on 2026-12-05 at 15:01 UTC,
and revision 3 on 2026-12-05 at 22:03 UTC (withdrawing `teach-content`/`teach-options`
and `content_checks`, enforcing R2 untaught-target rejection, and restricting A1
`comprehension` to Ukrainian-language hosts).
Each scored A1 choice in a new Contract 1 submission has an entry in the activity's
`item_kinds`, in the intended draft order. Each entry names `kind` and `options_from`.
Quiz, fill-in, true-false, image-to-letter and odd-one-out require a nonempty list.
Error-correction and translate declare their choice items or use an empty list for production-only practice.

| Source | Plan bindings |
| --- | --- |
| `clips` | `target_record` and ordered `option_records` from the lesson's modeled `V-` records. The engine plays whole same-origin clips. |
| `glosses` | Video `host`, target `W-` record and ordered `W-` option records with English glosses |
| `images` | Video `host`, target `W-` record and ordered `I-` option records with `depicts` bindings |
| `letters` | A word or single-letter video model as the target and letters from the lesson inventory as option records. Image-to-letter also names an image `cue_record` depicting the target word. |
| `diagrams` | A cited `T-` source as `cue_record`, a target word and ordered diagram image records with `depicts` bindings. Optional video host. |
| `beats`, `syllable-numbers`, `syllable-counts` | A target `W-` record and optional `form_tags` and video host. The engine computes the choices from the store form. |
| `forms`, `words`, `letters` for printed listening | The cited target and required word-option records. Printed choices stay within the activity's Cyrillic option pool. |
| `orthography_lists` | `mode: orthography`, a word target and the sourced closed option list |
| `text`, `boolean` | An eligible Ukrainian-language dialogue or publishable Ukrainian quote host (never English teach text or a non-Ukrainian quote; `a1_comprehension_host_not_ukrainian`). True-false uses `boolean`. |

`teach-content`/`teach-options` (and step-level `content_checks`) are withdrawn at A1
(R3, `a1_teach_content_withdrawn`): activities practise the language itself, never recall
of English teach text. Every A1 activity target (`targets`, choice `target_record` and
`option_records` — `W-` words, letters, `V-` clip model words/letters, and `G-` grammar
ids) must already be taught by that step: in the cumulative `introduces`/inventory of
this lesson up to its step, an earlier lesson of the plan, or an earlier/prerequisite
plan, or — for `W-` words — taught by ear through a cited `V-` clip in that `teach`
step's or an earlier `teach` step's `evidence` whose `models.words` names it (R2,
`a1_activity_target_untaught`; an activity item's own host or option clips never count
as teaching its target or options). Provisional `plan-validate` rejects missing, untaught,
withdrawn, non-Ukrainian-hosted or unrepresentable declarations before Contract 1, naming
the lesson, activity, item and reason. The pinned report includes one `a1_choice_checked`
row per admitted declaration. Strict validation of a plan already promoted under an
earlier revision reports its undeclared activities as `a1_choice_undeclared` in `not_checked`.

### 2c. A1 practical recap contract (#10105)

A recap/checkpoint lesson, or an embedded closing recap, has a `task` on its last
step (embedded: kind recap). Fields: unique `id`; action select_for_context,
personalize, label, respond or read_and_use; nonempty English `context_en` and
`instruction_en`; response_mode spoken, written, selection or spoken_or_written;
nonempty array `success_criteria_en`; `learner_reads` using the existing record/word
selector shape (empty only where no learner print is required). Reuse step.uses and
step.evidence. No decision field: semantic judgment decides meaningful choice.
Scripts require known evidence, inventory available before the step, exact source
print and decodability, order/placement, and no recap introductions. Earlier teaching
in the same lesson counts. Early A1 is activity_instruction: [en] in immersion_table.yaml;
its recap is a practical task, not comprehension questions. Copying-only/question-only
actions are outside the enum; disguised copying remains a semantic finding.
At an explicit `a1-orientation` position, orientation applies per lesson to `kind: about`
lessons only (C-9741, `claude-cto` D3): `about` lessons add zero core words
(`orientation_core_words`), use overview exemplars only, and when an `about` lesson closes
the module its recap is an English practical orientation recap without Ukrainian production.
Non-`about` lessons at an `a1-orientation` position take the normal cumulative-core A1 band,
may introduce recorded core words, and follow normal A1 practical recap rules. Legacy A1 closure lacks
this contract and fails a1_recap_migration_required; #10108 owns retirement.
A2+ retains C7/C8 and admits no A1 task field. No draft schema changes are required.
English context, instructions and observable criteria may quote taught Ukrainian as teacher
metalanguage, not learner print or inventory evidence; review confirms each quoted form
and construction is taught before the step (historical D4 superseded by arc section 9).

## 3. Evidence pack

```yaml
evidence_schema: 1
module: a1/<slug>
built_with: { mcp_commit: <sha>, sources_db: <sha256>, vesum: <sha256|null>, ulif_forms: <sha256|pending> }

texts:        # T-…  verbatim quotes
  - id: T-003
    source: { kind: textbook, file: …, grade: 1, author: …, page: 24, chunk_id: … }
    quote: "…"                              # verbatim; verified by verify_quote / chunk hash
    supports: "What teaching point this quote grounds."
exercises:    # X-…  model exercises from textbooks (theory→practice density reference)
  - id: X-004
    source: { … }
    pattern: "What the exercise makes the learner do."
    items_sample: [ "…" ]
examples:     # EX-… corpus sentences usable as models
  - id: EX-001
    sentence_ref: { words: [W-…] }          # surface text lives here once, verified at build
    text: "…"
    translation_en: "…"
    source: { kind: textbook, chunk_id: … }
errors:       # E-…  learner-error evidence (UA-GEC, style guide)
  - id: E-001
    pattern: "What goes wrong, in one sentence."
    incorrect: "…"
    correct: "…"
    source: { kind: ua-gec|style-guide, ref: … }
videos:       # V-…
  - id: V-002
    url: …
    channel: …                              # corpus channels first (R-18 / Q6)
    checked: { http_status: 200, date: 2026-… }
    transcript_ref: …                       # corpus subtitle record when we have it
standard:     # S-…  State Standard 2024 lines this module serves
```

The shared level word store `evidence/<level>/_words.yaml` (decision 7.2) holds the word records;
a module pack contains **no** `words:` list and refers to words by id only. One record:

```yaml
words:        # W-…  one record per lemma **sense** (homonym-safe); ids are level-wide
  - id: W-012
    lemma: мама
    entry: { source: ulif|vesum|atlas, key: [мама, 1] }   # (spelling, homonym_index) per #8400
    pos: noun
    cefr: { level: A1, source: puls }
    forms:                                  # the full paradigm of the lemma (r8); a form may be `pending`
      - { form: мама, tags: "noun:anim:f:v_naz", stressed: "ма́ма", stress_source: ulif|trie|pending }
    gloss_en: "mom"
    shadow: { russian_shadow: false }
```

Rules:

- Built by a tool run (MCP batch calls), never typed from memory. The builder records the exact
  source hashes in `built_with`. No pack section reads VESUM, so a pack built where the VESUM file is
  absent records `vesum: null` (and no `russian_patterns`, which folds in the VESUM hash) rather than
  a hash of a file it never opened.
- Frozen by `.lock` — two separate locks (§2 rule 3). An edit to a **module pack** changes its hash
  and invalidates the plan's `evidence_ref` until the plan is re-reviewed. An edit to the **level word
  store** changes `_words.yaml.lock`; it lists the plans that cite the changed records (§7.2) and
  those are re-verified. `built_with` is recorded in both files; `ulif_forms` is meaningful for the
  word store, which since revision 8 holds full paradigms and is therefore the larger of the two.
- **What a built lesson records (r9, #8413 Brief C).** A per-lesson lock `evidence/<level>/_state/<slug>/lessons.lock.yaml`
  hashes the records each lesson cites; the built lesson's frontmatter carries the exact key `evidence: { lesson_entry_sha256 }` only (`evidence.lesson_entry_sha256`) — never the whole-module lock hash, which changes whenever any lesson's citation changes and would invalidate untouched lessons — so a pack fix invalidates only the lessons that cite the changed records. The plan's
  `evidence_ref` keeps the module-pack hash the plan review bound to; plan review runs on a **provisional** lock that is
  promoted into `evidence_ref` on APPROVE (review contracts, Contract 1).
- `stress_source: pending` is legal while the ULIF base is not ready (R-23); a build refuses a
  lesson whose cited forms are still `pending` — and, since r8, a lesson whose **built text uses** a
  form that is still `pending`. Planning is not blocked; building is.
- The pack contains **no sequencing and no pedagogy prose**.

## 4. Learner state at lesson grain (R-14, R-30)

Two layers, because a plan cannot know everything a built lesson will contain:

- **Planned state** (available at plan time, used by plan-validate and as the writer's allowlist):
  a project-wide base layer of closed-class function words and proper-noun handling (as
  `scripts/audit/checks/learner_state.py` already does) + all `core` items of earlier modules and
  of lessons `1..n−1`, held as word-store record ids (one per lemma **sense**), not as bare
  lemmas. `incidental` items never enter it. Planned state is the writer's allowlist, as before.
  A lesson's `vocabulary.recycled` list (§2a) is a **subset** of it with a different job: the words
  this lesson *commits* to bringing back — the plan's steps may rely on them, the practice deck
  includes them, and the inventory gate checks they really appear. A writer may still use any
  other word in planned state without the plan listing it.
- **Observed state** (after a lesson is built): a post-build index of what the lesson actually
  exposed — forms and exposure counts. It feeds recycling decisions and later lessons' exposure
  counts. A built lesson that uses a word-store record outside planned state
  plus its own `core` and `incidental` fails the inventory gate; it does not silently extend the
  state.

**Forms (revision 8).** The allowlist restricts **lemmas**, not forms. A sentence needs the case its
verb or preposition governs and the agreement its noun imposes, whether or not the plan listed that
form for that word; a writer held to listed forms cannot write natural Ukrainian. So:

- A built lesson may use **any form** of a word-store record that is in planned state or in its own
  `core` or `incidental`. The inventory gate fails a lemma outside that set, never a form of a lemma
  inside it.
- A form whose grammatical category the learner has not yet been taught is **used, not explained**:
  no rule, no table and no terminology for a category the arc places later. The learner memorises it,
  as with anything the arc marks a chunk, and meets the system when the arc reaches it.
- **The risk this opens, named:** nothing mechanical now stops a writer from filling an A1 dialogue
  with case forms the learner has never seen. The **only** check is the lesson review's learner-fit
  dimension (review contract, #8430, Contract 2 point 3: constructions, sentence length and clause
  depth fit the position). The observed state (below) records every form a built lesson exposed, so
  the share of not-yet-taught forms per lesson can be **reported** by script; turning that report
  into a gate with a threshold is a decision for after the pilot has shown real numbers.
- A lesson's `forms` lists (§2) keep a narrower job: the forms this lesson **teaches and drills**.
  The practice deck (R-33) and the inventory gate's "every core item appears" check use them.
- The price is in the word store (§3): it holds the **full paradigm** of every lemma it admits, each
  form with its stressed spelling (R-22), because any form may now be printed and none may be printed
  with a guessed stress. A form may be `pending` in the store; a lesson that uses it does not build
  (R-23). This widens the dependence on the ULIF base from the cited forms to all forms of all
  admitted lemmas.

**Immersion.** Fresh A1 adopts the approved editorial R-30 bands (#10105); A2+ is unchanged:

- A1 uses unique cumulative core vocabulary before the lesson, excluding base/incidental inventory.
  Existing names retain their counting semantics. Explicit `a1-orientation` selects English
  orientation without an advisory-share target for `kind: about` lessons only (C-9741,
  `claude-cto` D3); non-`about` lessons at an `a1-orientation` position take the normal
  cumulative-core A1 band, and a missing or invalid lesson kind fails closed. There is no
  position fallback. ULP remains a comparator.
- A2 keeps its module-indexed ramp (`compute_immersion_band` returns the module band for A2 today);
  the arc maps each new module to the band of the old module range it replaces, so a split module
  inherits, not shifts, its band. That mapping table is part of the arc deliverable.
- Structural minimums (`min_uk_dialogue_lines`, `min_uk_example_sentences`, `min_vocab_entries`)
  belong to legacy module workflows. Fresh lesson writer and review payloads omit these
  minima at every level (#10105, #10132), retaining `lesson_structural_minimums_not_calibrated`.
  Fresh builds do not check numeric structural minimums at either lesson or module grain.
  Lesson-level equivalents remain a separate calibration task owned by curriculum-upgrade,
  requiring scoped approval and evidence from a built module before introducing any minima.

## 5. What the lesson writer receives (R-26)

**r9:** what the writer *returns*, the style card, the resolver, the gap procedure and the verification pass are the writer contract, [`fresh-build-writer-contract.md`](fresh-build-writer-contract.md) (#8431 r3). The four inputs below are unchanged for A2–B2; A1 adds one labelled input (below).

Exactly four things: the lesson's plan entry; the evidence records that entry cites; the learner
state for that position (planned state as §4 defines it, held as word-store ids) with the
immersion rule for it; the fixed style card (ULP practices, voice,
four tabs). Not the other lessons' plans, not the whole pack, not any earlier edition — except, at
A1, the labelled old blocks below.

**A1 adapt mode (`dec-021`, 2026-12-07; governing plan replaced by `dec-022`, 2026-12-15; requirements "A1 adapt mode").**
On 2026-12-15 (`dec-022`), [`plans/a1-plan-v4.md`](../../plans/a1-plan-v4.md) (65 lessons, provisional count)
and [`plans/general-plan-v4.md`](../../plans/general-plan-v4.md) replaced [`a1-cut-plan.md`](a1-cut-plan.md)
(`dec-021`) as the plans in force; building under the new plan has not started and `/a1-v1/` stays published.
The adapt-mode input, writing, review and safety rules below stay in force until a change to them is
separately approved (`plans/general-plan-v4.md` §7 proposes trial rule changes; it does not enact them).
Under those rules, an A1
lesson's writer also receives, as one labelled input, the old A1 module blocks
(`curriculum/l2-uk-en/a1-v1/`) of that lesson's block selection, with its fix list, both fixed by
the phase's review of the cut map (originally [`a1-cut-plan.md`](a1-cut-plan.md) §5, now replaced as the plan in force by `plans/a1-plan-v4.md`); the entry
gives the lesson's job and scope. Nothing
else from the earlier edition is an input. This qualifies §7 decision 4 ("Start clean") for A1
lesson material only: no v1 plan is converted, v1 plans stay on disk as the record of `/a1-v1/` and
the engine never reads them; adapting named lesson blocks is not converting a plan. Citations taken
from old material are still re-verified through the MCP before use (R-11). How the engine carries
the cut map, the lineage per block and the input hash is the adapt-mode design
(`docs/epics/fresh-build-a1-adapt-mode.md`, landing with the engine change).

The recap writer additionally receives the **built** lessons `1..N−1` of the same module — this is
the only place built lessons of this edition are an input, and only within the module being
built. (The A1 labelled old blocks above are source input from the earlier edition, not built
lessons.)

## 6. Gates implied (all deterministic unless stated)

| Gate | Checks |
| --- | --- |
| plan-validate | §2 rules 1–7 with the semantics of §2a; not-checked items are reported, never passed silently. The build preflight and CI run it with `--strict`, which refuses any waiver |
| pack-verify | every quote matches its chunk; every word record re-verifies against current sources; every video URL answers |
| coverage | every evidence id cited by the lesson plan appears in the lesson and in Ресурси |
| inventory | lesson introduces exactly its `inventory.vocabulary.core` plus its new `phonetics` and `grammar` items; uses no word-store record (lemma sense) outside planned learner state + this lesson's `core` and `incidental` — any form of an allowed record is allowed (r8, §4); every form the built text uses has a non-`pending` stressed form; a token that VESUM analyses as a form of several records is **admissible** when at least one of them is allowed, and is then resolved to one record as the writer contract specifies (#8431 §3: what VESUM tags prove first, then one constrained question) — it passes only if the resolved record is allowed, and an unresolved token fails, because the gate never guesses; every `recycled` id actually appears (§4) |
| standard-coverage | R-32: every State Standard requirement the arc assigns to this module is cited by at least one lesson (`standard:` ids in the pack); an item taught earlier than the Standard places it must carry a ULP evidence id. Teaching early is never a failure by itself. Reads the corrected mapping file (#8404) |
| stress | every stressed form in the lesson matches the pack's form record for that grammatical context |
| practice | the generated deck contains every `practice` item of the lesson plan and nothing outside the lesson's inventory + learner state |
| atlas-link | every core lemma resolves to an Atlas entry; a miss triggers Atlas enrichment and is reported, never linked blind (R-34) |
| immersion | existing structural gates, keyed by learner position |
| review | cross-family content review (LLM) — the only non-deterministic gate; specified in full by the review contracts, [`fresh-build-review-contracts.md`](fresh-build-review-contracts.md) (#8430 r4): one task per lesson, receipts for every language claim, an active validator, a seeded-defect measurement of every reviewer seat, the settle step, the fix loop with its budgets |

**A1 trial switch (`#13905` comment `7750386518`, `#13966`):** Only for the A1 trial lessons named in `scripts/build/fresh/a1_trial.yaml` until `a1-lesson-8-review` (refused for any level other than `a1`), the trial switch enables Changes 1–4 (print with recording/stress/English support while keeping `learner_reads` and C21 intact, planned word tiers where only `use_alone` words count as known and must appear/be practised, writer step/activity freedom checked by Check 3 against the writer's step list while locking `job`, closing `task`, and `inventory`, and Change 4 reviewer structure judgement) and enforces all five program stops. Every other lesson keeps all gates above unchanged.

## 7. Design decisions (operator accepted the driver's recommendations, 2026-09-21)

1. **Steps are fixed structure.** Which steps exist, their order, their evidence and their practice
   activities are binding and machine-checked; the wording inside a step is the writer's. An awkward
   step order is fixed in the plan, not improvised around.
2. **Shared word store per level.** `curriculum/l2-uk-en/evidence/<level>/_words.yaml` (+ `.lock`)
   holds one record per lemma sense for the whole level, with where it is first introduced. Module
   packs keep texts, exercises, examples, errors, videos and standard lines, and reference words by
   id. A correction (for example a ULIF stress fix) is made once. The store is versioned; a change
   lists the modules whose plans cite the changed records so they can be re-verified.
3. **`minutes` is kept and computed**, not typed: reading time from the word target, a per-type time
   per activity, and the video durations from the pack. The arc review uses it to spot overloaded
   lessons; no gate fails on it.
4. **Start clean.** No v1 plan is converted. v1 plans stay on disk as the record of `/a1-v1/` and
   are never read by the new engine. The arc author may look up which textbook pages they cited and
   re-verifies each citation through the MCP before using it (R-11).

Resolved earlier in r2: form-grain vocabulary (kept for stress and for what a lesson teaches; as a limit on what a writer may use it was lifted in revision 8, §4), core vs incidental, planned vs observed learner
state, lesson-grain immersion, quantity-only deterministic title check, dialogue fields,
`examples`/`errors` shapes, optional `phonetics` and `reading_passages`.

Added after #8403: a text quote is anchored by **verbatim text + content hash + (source file,
page)**. `chunk_id` is a convenience locator only — textbook chunk ids shifted on a re-chunk and
left 93 wiki registries dangling, so an id alone is not a stable reference.
