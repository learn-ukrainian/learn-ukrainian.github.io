# Fresh lesson-based build — the lesson writer contract and the fixed style card

> Sub-epic #8397, issue #8431. This is §5 of [`fresh-build-plan-schema.md`](fresh-build-plan-schema.md) ("What the lesson writer receives **and returns**"), kept as its own file for length. Status: **ACCEPTED by the operator 2026-09-22** ("i accept and we will improve it if needed"); design final r3, handed over 2026-09-22 (two independent seats: AGY on r1, Codex on r2; both critiques are on the issue). The issue body is the same text; if they differ, the issue is newer.

Parent: #8397 (epic #7994). **Design draft r3 by the curriculum-upgrade driver, 2026-09-22. Two eligible independent seats have critiqued it:** AGY `gemini-3.8-flash-high` on r1 (task `design-critique-8431-r1-agy`: SOUND WITH CHANGES, 6 MUST + 5 SHOULD — folded into r2) and Codex `gpt-6-astra` on r2 (task `design-critique-8431-r2-codex`, comment below: SOUND WITH CHANGES, 8 MUST + 2 SHOULD — all folded into r3; its Ukrainian evidence is read-only database output, quoted in its comment). **The operator's decisions of 2026-09-21 (at the end) are unchanged.** r3 is the version the design seat hands over; what remains is the operator's acceptance and the docs PR that makes it §5 of `docs/epics/fresh-build-plan-schema.md` ("What the lesson writer receives **and returns**"). (An earlier ask to Kimi was a routing error by the driver — Kimi is excluded from language-related work — and was stopped before it replied; nothing here comes from it.) Sibling of the review contracts (#8430). The original planning text of this issue is kept at the end.

## Proposed one-page writer brief (R-26)

This revision under #7994 awaits designated design approval. The September decisions below preserve the historical r3 record, including its original status line. It describes a contract for a separate implementation of the executable writer.

The engine prepares one page for one lesson and one writer call. The page gives the writer:

- The intended learner at this point, what they can already use, and what they should be able to do after the lesson.
- The scene or context where that job matters, including the setting, relationship and register where relevant.
- The checked examples, meanings and recordings needed to teach the job, with the references the draft uses to place them. For adaptation, include only approved, checked teaching material selected for use. For a recap, draw on what the earlier built lessons actually taught.
- The position's immersion and support, including the permitted language for each field, Ukrainian reading or listening, and the English guidance, glosses or other scaffolding that the band calls for.
- The selected voice example and the writing instructions needed for this lesson, including where to write and the response shape for each activity that applies.

**Voice example (sample A, C-11800).** The four-opening package has SHA-256 `2915cd8bfd31f624893c5eec34d726331a8f565a0d7c051544b68e5375349c2c`.

> Remember how you choose between мій and моя? The noun tells you which ending to put on “big” too.

The example connects familiar material to one explanation. Beginning readers still need the prerequisite shapes and words. Adopt its economy and respect for the learner. Write original explanations and demonstrations from the lesson’s approved evidence. This editorial specimen supplies neither lesson copy nor language evidence.

### Fresh A1 opener

Before either call, pin the approved successor to Plan 4.1, the selected evidence, the ordered teaching, reading and listening record, and the exact Trail Post learner entry. The plan governs order and permitted help. For the first task and each scored item, identify where the learner already met the required shapes, sounds, meanings, constructions and operation. Return an evidence gap for a missing prerequisite. Each writer supplies the Sources evidence for their passages to assembly.

- **Astra writes situations, dialogue and rehearsal.** Show an adult using a taught phrase for a purpose. Ground each turn in its earlier model and matching recording, make the meaning clear and give the learner a turn. Keep labels and narrator notes out of the scene.
- **Sol writes explanations and feedback.** Connect the first letter to its sound, work through a blend and link print to meaning. Explain one useful difference with a focused example and the planned English support. Model each assessed operation before use. After the recorded first attempt, explain the discrepancy without repeating the steps.

Give a short direction where the task needs it. Transitions and endings need no routine command.

### Binding the brief to the approved lesson

The engine projects the page from the approved lesson entry and its verified inputs. It presents only the teaching material and the step, activity and record references needed to fill the existing draft slots. The approved plan, source inventory, coverage and sequence rules, original block references and repair evidence stay with assembly and full-context review. The earlier built lessons remain available to that side for a recap. The writer works from the page without searching.

For each attempt the engine records the hashes of the exact brief and voice example alongside the existing plan, evidence, learner-state and style-card pins. It maps each exposed reference to its approved slot or record and retains source and block lineage through to the rendered passage. The engine supplies the existing `lesson-draft-v1` input envelope from those pins and validates the bound response against the same schema and approved inputs. Step and activity order, coverage, inventory, evidence references, provenance and rendering remain under the existing checks. Missing or stale inputs, an unresolved reference or a changed binding stop assembly. The existing plan approval and build gates retain authority.

In adapted material, correct the factual line using the checked evidence, or remove it when the lesson's job permits. If the job requires a claim that the evidence cannot support, return an evidence gap. Keep the original reference, correction and supporting evidence in the adaptation and review records. Write the resulting lesson directly for the learner.

## Principles

1. **The writer returns data, not a page.** One structured document per call, validated by a schema before anything else looks at it. The engine assembles the four tabs from it; nobody interprets prose to find a step, an activity or a citation.
2. **The writer never produces a fact about Ukrainian that a record already holds.** It does not type a stress mark, a gloss, a translation of a cited example, a source line for Ресурси or a vocabulary card. The engine takes each of these from the word store and the pack. What is left to the writer is what only a writer can do: explain, connect, build situations, write dialogue and activity items inside the inventory.
3. **Stop, do not improvise.** Missing evidence is reported as a gap and routed to the layer that owns it (R-12). A lesson with an open gap is not a lesson.
4. **Nothing about itself.** No commentary on its process, no self-assessment, no notes to the reviewer. The output schema has no field for it, and the reviewer contract (#8430) relies on that.
5. **Honest guarantees (r3).** Every check in this contract is labelled by what it proves. A schema can prove a document's shape and its declared gaps; it cannot prove a model told the truth about a gap it concealed. Concealed gaps are the reviewer's to find (#8430 Contract 2 point 5) and the seeded-defect set plants them.

## 1. Output contract — `lesson-draft-v1`

```yaml
draft_schema: 1
lesson: { module: a1/<slug>, n: 2 }
inputs: { plan_sha256, pack_lock, words_lock, lesson_lock_entry_sha256, learner_state_sha256, style_card_sha256 }   # bound by the engine; it refuses a mismatch
status: ok | evidence_gap
steps:                         # exactly the plan's step ids, in the plan's order
  - id: s1
    lead_in: "…"              # optional: one or two sentences that carry the thread from the step before
    blocks:                    # the writer's wording lives only here
      - { kind: prose, text: "…", explains: [T-003] }       # `explains`: the records this explanation rests on (r3, see §1a)
      - { kind: example, ref: EX-001 }                      # by id; the engine prints text, stress, translation
      - { kind: quote, ref: T-007 }                         # verbatim from the pack, attributed by the engine — the only block that prints source prose
      - { kind: paradigm, ref: P-01 }                       # a table of forms: specified in the plan entry (the engine keeps the plan's `paradigm` spec: word id, form tags, row order), generated from the word records
      - { kind: table, rows: [[…]], explains: [T-003] }     # non-paradigm tables only (a schedule, a comparison of uses)
      - { kind: pronunciation, text: "…", explains: [T-005] }
      - { kind: bilingual, uk: ["…"], en: ["…"] }             # side-by-side passage; A1–A2 only, where the immersion rule allows; `uk` and `en` have equal length, aligned line by line
      - { kind: culture, text: "…", explains: [T-011] }      # a fact about Ukraine always carries its record
      - { kind: tip, text: "…" }                            # tip / summary / callout: connective prose; may not carry a language or culture claim (§6) — a claim needs a block with `explains`
      - { kind: summary, text: "…" }
      - { kind: callout, text: "…" }
      - { kind: video, ref: V-002, lead_in: "…" }
      - { kind: image, refs: [I-001, I-002] }               # A1 only, in display order
      - { kind: dialogue }                                  # placed once, in the step whose id the plan's `dialogue.step` names (plan schema addition, §1b)
      - { kind: activity, ref: a1 }                         # exactly the plan's `practice` ids, in order
consolidation: { lead_in: "…", activities: [a5, a6, a7] }   # equals the plan's list
dialogue:
  lines: [ { speaker: Оксана, text: "…" } ]                 # speakers exactly as the plan names them
  translation_en: [ "…" ]                                   # one entry per line, or absent as a whole, per the immersion rule
activities:
  - id: a1                    # id is the plan's; `type` and `placement` are NOT repeated here — the engine takes them from the plan (§2)
    instruction: "…"
    items: [ … ]              # the item shape is the PER-TYPE schema of `schemas/activities-<level>.schema.json` (§1c) — not a generic item
gaps: []                      # see §4; non-empty only with status: evidence_gap
```
Not in the draft, because the engine generates them: **Словник** (from the lesson's `core` and `incidental` records: stressed lemma, authorised forms, gloss, Atlas link), **Ресурси** (from every id cited in the draft, with the pack's source data), the practice deck (R-33), the landing-page numbers (scope sidecar), **inline glosses** (§1d), stress marks (§3).

### 1a. Evidence use, precisely (r3 — replaces "coverage with grounding")

r2 required a `T-` record's quoted text to appear verbatim in any step it grounds. That forced source prose onto the learner page regardless of its vocabulary or length, could conflict with the allowlist and the short theory step, admitted a vacuous pass (paste the quote beside a wrong explanation), and assumed a publication right the pack does not record. r3 separates the two things a citation can mean:
- **`explains: [ids]` on a prose/table/pronunciation/culture block** says: this explanation rests on these records. The coverage gate checks **set arithmetic**: for each step, the union of `explains` and `ref` ids ⊇ the ids the plan's step lists; for the lesson, nothing cited that the plan does not list; every cited id with citable metadata is printed in Ресурси with attribution (omissions are reported as `resource_citation_omitted`). Whether the explanation is *supported* by the record is the reviewer's `evidence_use` dimension (#8430) — R-28's "used and cited" means this mapping plus Ресурси, not verbatim inclusion.
- **`quote` blocks** are the only place source prose reaches the page. The engine prints the pack's `quote` bytes exactly (verbatim check against the record, before stress annotation, NFC-normalised), attributed. A plan that wants a quote on the page lists the record and the step; the writer places the block. **Publication right (r3):** the pack's source metadata (`kind, file, grade, author, page`) records provenance, not permission; the per-source `publish: { allowed: bool, limit_chars, attribution }` field now exists in the `sources` entries of `docs/l2-uk-direct/textbook-selection.yaml`, keyed by the exact corpus `source_file`. `pack-verify` checks the plan’s quote needs against this registry; preflight checks the same permission and per-excerpt character limit, and the quote renderer prints the required Ukrainian citation from registry-owned author, confirmed Ukrainian book title, grade range, recorded part (when applicable), year and positive integer page. Titles and parts come from the catalogue heading for the recorded book slug or its corpus title pages, with per-entry provenance; source identifiers are never titles. Grounding (`explains`) never requires a publication right and never blocks assembly for missing citation metadata. Ресурси prints the unchanged Ukrainian bibliographic citation for a citable public textbook. The eight denied ULP/Ohoiko sources have registry-owned `resource_credit` metadata: lesson notes credit «Ukrainian Lessons Podcast — Анна Огойко» with the Ukrainian Lessons homepage and the episode URL when the record carries one; books credit the author and title as published and link to the book. Their source text is never printed. A source without citable metadata (including the withheld Біленко 2026 book and unregistered `uni-*` sources) is omitted from Ресурси with a typed `resource_citation_omitted` warning in the build report, rather than a failure. Quote blocks from denied or unregistered sources still refuse with `publication_right`. Registry-validated bibliography uses the existing `vesum_exempt` metadata role, retaining source provenance and exact rendered byte mapping; quote prose remains subject to the lesson vocabulary checks. The `ukrainian-short` attribution format uses only `клас`, `ч.` and `с.` labels. Missing title confirmation withholds publication; an unreadable or malformed registry reports `publication_registry_unreadable`, and a missing or unreadable plan reports `publication_plan_unresolved` rather than skipping verification. Only explicit `allowed: true` permits a quote; an absent or denied entry, an over-limit excerpt or incomplete attribution stays a gap (`need: publication_right`, with a typed reason), and the plan cites the record through `explains` only. Pack metadata cannot grant permission; this is not a licence finding.
- `example`, `error`, `video` and `paradigm` reach the page only by `ref`, printed by the engine from the record, so they cannot be cited without being used.

**A1 picture cues (#13686).** Pictures are sourced, or drawn by us and marked as drawn.
A step with `needs: [image]` lists each picture ID in `evidence`.
Use each picture once in an `image` block of up to eight records or in its planned practice. An optional
`target_record` applies to every picture in that block. For practice, the planned
`option_records` or `cue_record` select the picture, and `depicts` binds it to a word.
Keep the closing task's cue set intact. Report a missing picture as an `image` gap.
Never type a path, Markdown image, attribution or label into the draft.

The request pins each local file under `site/public/` by SHA-256. The pack carries the
word IDs, `alt_en`, a separate `label_en` and empty `text_inside`. Describe visible features
in English without printing the Ukrainian answer. A sourced record gives the source page,
author, owner, licence and licence link, plus any adaptation. A drawn record gives the
course as maker, the tool or model as reported and the style. Its independent reviewer
records what they saw without the label or answer. The blind-check receipt includes the
reviewer, receipt ID, image digest, observation, empty text finding and passing verdict.
Only the drawing credit is public. Do not invent a source, illustrator or licence.

### 1b. Plan-schema additions this contract needs (a small revision 9 of the plan schema, docs PR)

- `dialogue.step: <step id>` — the step that hosts the dialogue (r2 said "the step the plan names"; the plan had no such field).
- `steps[].paradigm: { id: P-01, word: W-042, forms: [<form tags>] }` — as r2 proposed; the engine generates the table from the word record in that order.
- `steps[].needs: [example | quote | error | video | image | culture | paradigm]` — the **declared demand** of a step, so that the preflight (§4) can check that the records a step needs exist; r2's "each step has the records its kind needs" had no executable demand.
- `activities[].error_refs` moves to the plan as a requirement (`type: error-correction` ⇒ the plan lists the `E-` ids the activity may draw on) and the draft binds each **item** to one of them (§1c).

### 1c. Activity items — the existing per-type schemas, not a generic item (r3)

The repository already has per-type item schemas: `schemas/activities-<level>.schema.json`, keys `<type>-<level>` (A1: 20 types). The draft's `items` for an activity of type `t` must validate against the `t-<level>` definition **as it stands** (the Codex seat showed r2's example fails it: A1 quiz uses `correct` as an integer or `answer` as a string, and `explanation`, not `explain`; match-up uses `pairs`; error-correction requires `sentence`, `error` and a correction). `lesson-draft-v1` therefore does **not** define item shapes; it references those definitions by `$ref`, and the writer is told the exact item shape per type in its prompt (rendered from the schema, not typed). Two additions, made to the level schemas by a docs-and-schema PR before the pilot: (1) every item type gains a required non-empty `explanation` where it lacks one (this absorbs #8214); (2) error-correction items gain `error_ref: E-…` (required), whose record's `incorrect` text must appear in the item's `sentence` and whose `correct` text must be the item's correction — the gate checks both; whether the error applies in this context stays the reviewer's. Distractors and error text are **typed fields** of these schemas; the inventory and spelling checks skip them by field (the schemas already mark such fields, e.g. `vesum_exempt`), so an intentionally wrong form in an error item is never a `lemma_outside_state` failure. **Stress exercises (R-33):** the item schema for stress practice carries the word id and the engine generates the stressed alternatives from the record; the writer never writes stress alternatives.

### 1d. Inline glosses (r3)

The plan requires `incidental` words to be glossed inline (§2). The writer may not type a gloss. So the draft marks the span: in any text field a token may be wrapped as `[[W-040]]`-style reference (`{{gloss:W-040}}` — exact syntax fixed by the schema), and the engine prints the word and its gloss from the record. A gloss reference to a record outside `incidental` (or outside `core` on its first occurrence) fails the schema gate. This is the only inline markup the writer may use besides the quoted-term span of §6.

### 1e. A1 choice items and scored feedback (#8889, A1 phase)

The owner approved activity contract revision 2 for #8397 on 2026-12-05 at 15:01 UTC,
and revision 3 on 2026-12-05 at 22:03 UTC (withdrawing `teach-content`/`teach-options`
under R3, enforcing R2 untaught-target rejection, and restricting A1 `comprehension` to
Ukrainian-language dialogue or quote hosts).
For each record-derived item, write `kind`, `options_from`, `question`, `explanation`
and `option_why` in the same item order as the plan's `item_kinds`. The plan selects
the evidence and the engine derives options, media and the key. Match each feedback
sentence to the option at that index. Computed choices use ascending numerical order.

| Kind and option source | Activity | How the engine derives the key |
| --- | --- | --- |
| `listening/clips` | Quiz | The only cited, same-origin clip whose models include the target |
| `listening/glosses` | Quiz | The store gloss of the word the hosted clip models |
| `listening/images` | Quiz | The cited picture whose record depicts the word the hosted clip models |
| `listening/letters` | Quiz | The taught letter modeled by the hosted clip (cumulative A1 letter inventory; no contained-sound distractor) |
| `letter/letters` | Quiz, image-to-letter, odd-one-out | The modeled letter or first letter of the selected learner form |
| `feature/diagrams` | Quiz | The image record depicting the target in the cited textbook contrast |
| `feature/beats`, `feature/syllable-numbers`, `feature/syllable-counts` | Quiz | The verified stress position or the syllable count of the selected store form |

`teach-content/teach-options` is withdrawn at A1 (R3): activities practise the language
(sounds, letters, forms, grammar, words), never recall of English teach text. Every A1
activity target must have been taught by that step (R2), either through cumulative
`introduces`/inventory or — for `W-` words — by ear through a cited `V-` clip in that
`teach` step's or an earlier `teach` step's `evidence` whose `models.words` names it
(an activity item's own host or option clips never count as teaching its target or
options). Place a hosted recording before
the activity. The draft schema forbids option texts, keys and URLs in these record-derived
items. Check 7 verifies bindings, unique keys, host placement, Ukrainian-only comprehension
hosts, and feedback alignment. The renderer emits record-sourced options and their
provenance. The soft sign remains ineligible as a sound target.

Other choice items use the following payloads.

For each A1 choice item (quiz, fill-in in `form-choice` or `orthography` mode, odd-one-out,
error-correction with options, translate in options mode, image-to-letter, true-false), the
writer declares `kind` and a sibling `option_why` array aligned with its options (`words` for
odd-one-out). True-false is `kind: comprehension` and uses
`option_why: [why_if_true, why_if_false]`. For every wrong option the feedback says why that
choice fails here, and for the correct one why it works. Each is one real learner-facing
sentence in the permitted register. A wrong option whose failure cannot be explained in one
real sentence is replaced. Distractors come first from the pack's `E-` error records, with
the recorded reason informing feedback; the item-level `explanation` remains. Every new `why`
or `explanation` is subject to resolver, inventory, stress and immersion checks.

`kind: form` tests one taught A1 group (`Gender`, `Number`, `Case`, `Person`, `VerbForm`).
At A1, case-choice items after a negated verb are refused unless a preposition or an agreeing adjective directly before the blank fixes the form.
The trigger conservatively includes finite-verb homographs even when a non-verb reading is also possible.
All options from one lemma force this kind. It supplies `tests_feature`, aligned
`option_records` (or the fill-in `record`), and `requires`: **all** A1 group values imposed
on the slot by the full sentence, not the key's features. A finite verb slot
names `VerbForm: Fin` in `requires`; a plural slot omits `Gender` because plural forms
carry no gender. If any form of the lemma fits through an alternative reading — partitive
genitive after request, offer, or consumption verbs or `можна`, genitive of negation,
animate accusative/genitive syncretism, or another reading — rewrite the sentence so it
forces one reading or drop the item. Never repair it by removing a group from `requires`.
A language-lane seat from another family confirms each option in this sentence with source
evidence and records a requirement receipt beside
the resolution receipts. The post-resolution check admits an option only if one analysis
of its bound record's form carries the whole demand; it reads every analysis. An A1 noun
without a plural atom can satisfy `Number: Sing`. An option without a bound store form fails.
An option is excluded only when every analysis carries a required group with a different
value. An option that is neither admitted nor excluded is undecidable and fails the item.
The key alone must be admitted. Each distractor must be a form that the sentence rules out
by a feature the form itself carries. `tests_feature` names one focus group; the reviewer
judges whether the distractors really make the learner choose along that focus. Tense,
aspect, mood and sense are not A1 distractor groups. The
A1 analytic future uses a single store form from the auxiliary record in the auxiliary slot
or a single store form from the main verb record in the infinitive slot, never a composite
option string.

`kind: orthography` is a sourced closed-list spelling fill-in: it names `target_record`,
the key completes to its learner form and each wrong completion is no VESUM word form.
`kind: vocabulary` binds each different-lemma option to `option_records` and names
`target_record`; only the key names the target. `kind: comprehension` binds an eligible Ukrainian-language dialogue or quote `host` (never English teach text); semantic uniqueness stays with the reviewer. A1 translate rejects
`alternatives` and a second `correct: true`. Group-sort has one A1 `grouping_feature`, group
`value`s, bound `{text, record, why}` entries, and abstains on an entry that can fit two
values until it has a resolution receipt from a language-lane seat of another family than
the writer, or the entry is replaced. Match-up declares
`left_role` and `right_role` from `form | gloss | question | answer`, binds every form side
to a word record, and gives each pair a `why`. Order and unjumble explain the sequence;
pick-syllables has an activity explanation. The A1 checks also reject conflicting answer
aliases, missing keys and invalid index orders, and verify the deterministic syllable and
anagram/unjumble rules in #8889 §C1–C8. These fresh-draft requirements leave existing
`a1-v1` activities valid under the level schema.

## 2. Steps are binding — how a gate checks it

The draft is keyed by step id, so there are no boundaries to detect. The `structure` gate checks: the step ids and their order equal the plan's; each step's `activity` refs equal the plan's `practice` list in order; `consolidation.activities` equals the plan's (each activity has one placement: a step's `practice` or `consolidation`, never both); the dialogue block sits in exactly the step `dialogue.step` names; `type` and `placement` are taken from the plan for every activity (the draft does not carry them); no block kind outside the list above; `bilingual.uk` and `.en` equal in length; `dialogue.translation_en` equal in length to `lines` or absent.

### 2a. `about` lessons (language-about prose, zero activities)

When a lesson plan entry has `kind: about`, the lesson teaches about Ukrainian without exercises:
- **Prompt (`prompt.py` / `lesson-writer.md.j2`):** omits `### Activities`, `## 5. Activity Item Shapes`, activity block rules, and `consolidation.lead_in`; omits `activity_instruction` and `activity_item` from the immersion field table; instructs the writer to emit `activities: []`, `consolidation: { activities: [] }` (no `lead_in`), and no `activity` blocks. If an A1 `about` lesson closes the module with `closes_with_recap: true` and a final `recap` step carrying an approved practical recap `task` (R-30, R-03), the practical recap task note stays in the prompt and the assembler prints the task in the `Урок` tab while keeping zero activities. `check_rendered_prompt` rejects any `about` prompt containing an activity section or activity item shapes.
- **Runner checks (`runner.py`):** every non-activity check runs normally (schema, status, structure/evidence-use, assembly, immersion/counts, words/allowlist, stress/provenance, render). Check 3 fails closed if the plan entry carries any activities/practice/consolidation/patterns (`about_lesson_has_activities`) or the draft carries `consolidation.lead_in` (`about_lesson_consolidation_lead_in`). No check requires an activity.
- **Assembly and render (`assemble.py`, `generate_mdx/core.py`, `verify_shippable.py`):** `generate_mdx` runs with `include_activities_tab=False` so the page renders three tabs (`Урок`, `Словник`, `Ресурси`) with no empty `Вправи`/Activities tab. Check 11 (`verify_shippable --fresh`) requires those three tabs for `about` lessons and fails closed (`unexpected_activity_tab`) if a `Вправи` tab appears.
- **Display Ukrainian (resolver, check 7; approved by `claude-cto` as design (b), 2026-12-06):** an `about` lesson teaches no vocabulary, so its Ukrainian examples need no word-store record. A token of a quoted-term span (`{{uk:…}}`, §6) that no allowlist record spells is a display term. The resolver admits it as `skipped:about_display` only when VESUM attests it (as spelled, or in lower case when capitalised as a title or sentence start; a hyphenated compound whole or by every part) and its sentence (within its block, outside quoted terms) carries English, where the writer glosses it, Ukrainian first. An affix span (`-еньк-`, `-ечок`, `за-`) is never looked up as a word: it is admitted only when an admitted or record-resolved word quoted in the same sentence contains it at the position its hyphens mark. Otherwise check 7 fails with `display_unattested` or `display_unglossed`. An admitted display term prints as written, without a stress mark (the §3 accent ban keeps the writer from marking one, and the engine applies stress only from records); it has no record, so it never enters the observed state, the learner inventory, Словник or the practice deck. The check proves attestation and the presence of English in the sentence; whether that English is the right gloss is the lesson review's. Lessons of every other kind keep the allowlist rule unchanged; plan validation gate M3 reports an `about` lesson's quoted forms by the same VESUM rule.

## 3. Words and stress

- **The writer writes plain Ukrainian text without stress marks.** The engine applies verified, context-appropriate stress from word records. Preserve accepted variants and their usage restrictions in those records; distinguish genuine alternatives from different words or meanings. Unresolved stress follows the existing gap procedure. A combining accent (U+0301, U+0300) anywhere in a draft fails the schema gate. Apostrophes are normalised by the engine to the word store's one convention before anything is matched.
- **The resolver, with its proof boundary stated (r3).** The engine tokenises every Ukrainian string of the **expanded** learner-facing document (writer strings plus every engine-printed block — quotes, examples, paradigms, glosses, vocabulary cards, resources — because a reference block adds text the writer never typed) and, for each token, records a **resolution**: the candidate analyses from VESUM and the word store, the features that all candidates share, the selected record and form, and **how** it was selected. What tags can prove without a model is small and is stated as such: VESUM gives a preposition only `prep` — no governed case (the Codex seat's query: `у, в, з, зі, із` → `prep`); the word store's `government` is a sourced string, not an executable constraint; the tag map (`scripts/curriculum/evidence/tags.py`) interprets atoms within one analysis and does not look at neighbours. So the deterministic narrowing is: candidates restricted to records in the allowlist (planned state ∪ `core` ∪ `incidental`, #8414), then the features common to all remaining candidates. Everything beyond that — agreement with a neighbour, the case a preposition governs, sense — is **a model's judgement**, and the contract says so: it is not a proof.
- **Three kinds of ambiguity, three treatments (r3).** After deterministic narrowing a token is one of: **(i) resolved** — one record, one form, one stress; **(ii) stress-certain, identity-uncertain** — several records or forms share the stress (the Codex seat's measurement on ULP lesson 10: 41 of 91 tokens had several VESUM analyses, 11 several lemmas, and only 1 a remaining stress ambiguity); the printed stress is safe, but the **record identity** decides the gloss, the Atlas link, the observed state and the digest's sense — so it is asked as a constrained question too, but **after** the cheap checks and batched per lesson; **(iii) stress-uncertain** — the readings differ in stress (`за́мок` / `замо́к` share tags; `verify_stress` returns both with `unresolvable_by_tags`); asked as a constrained question before any stress is printed. A **constrained question** is: the sentence, the token, and the two or three enumerated candidates from the word store; a language-lane seat picks one; the answer is a **resolution receipt** (below). A statistical tagger (Stanza, in `scripts/pipeline/stress_annotator.py`) may **propose** an ordering of candidates, never decide: that annotator's repair path that takes `matches[0]` for an unstressed ambiguous word (`stress_annotator.py:170`) is exactly what the engine must not inherit, and its tokenizer splits hyphenated compounds the oracle handles whole — the new resolver tokenises with the oracle's word boundary. How many tokens need a question is measured in the pilot; the one number we have (1 stress question in 91 tokens on a real lesson, before allowlist narrowing) says the rate is low, not zero.
- **Resolution receipts (r3).** Every token resolution — deterministic or asked — is stored beside the built lesson (`_state/lesson-<n>.resolutions.yaml`, deterministic YAML, lock sidecar): token occurrence (tab, unit, offset), candidate set, selected record and form, decision provenance (`deterministic | question:<seat> | proposal:<tagger>+question`), and the input hashes. The reviewer sees the asked ones as resolved ambiguities and may contest them; the observed-state index (#8414) and the digest (#8430) read the record ids from here, never from a re-analysis.
- **The engine never guesses a stress.** A cited or used form whose `stress_source` is `pending` stops the build before the call (R-23); the preflight checks the forms the plan **cites** and, after the draft, the gate checks every form the lesson **uses** — not every form of every admitted paradigm (plan schema §3, "a lesson whose built text uses a form that is still pending").
- **Source markers (r3).** "Any form of an allowed lemma" means any form the word record marks `learner: true`; a form carrying an excluding marker (`alt, arch, bad, dialect, obsc, slang, subst, vulg` — `scripts/curriculum/evidence/codes.py`) is in the record for completeness and is **not** an allowed form: the resolver treats a token whose only analyses are marked forms as `lemma_outside_state`.
- **Surface categories (r3).** The resolver classifies before it resolves: ordinary sentence tokens (resolved as above); single letters and syllables in literacy lessons (`phonetics` items — matched to the plan's letters, never looked up as words); hyphenated compounds (one oracle token); typed error text and distractors (skipped by field, §1c); quoted terms inside English narration (§6); proper nouns (word records with case forms — the plan's speakers and places; a name without a record is `lemma_outside_state`). An unclassifiable token fails.

**Which forms may the writer use — DECIDED by the operator, 2026-09-21:** *"allow yes, if something is have not tought yet the student has to memorize it. it is normal. later he will learn about it."* A writer may use **any form of an allowed lemma** that the sentence needs, whether or not the learner has been taught that form's category (subject to the source markers above).
- **Lemmas stay restricted, forms do not.** The allowlist is planned state + this lesson's `core` and `incidental`, by word record; the inventory gate fails an unknown **lemma**, never a learner-usable form of a known one.
- **An untaught form is used, not explained.** No table, no rule, no terminology for a category the arc places later. The reviewer's learner-fit check (#8430) watches sentence length, clause depth and the share of untaught forms.
- **The plan's per-word `forms` lists stay**, with a different job: the forms this lesson commits to teach and drill, and the ones the practice deck takes. The gate checks that each listed form **appears in a teaching or drilling position** (a paradigm table, an activity item, or the step that introduces the word) — a mere occurrence anywhere does not count (r3).
- **By-ear coverage during A1 letter acquisition (approved by `claude-cto`, session `85d168c5`, 2026-12-06T02:48:48Z):** When an A1 lesson teaches a core or recycled word (lexical record or formula) whose letters are not yet all in the lesson's taught letter inventory (`allowlist.letters`, where printing the word is forbidden by the plan contract's C18 decodability gate), the word counts as taught — and its lemma form counts as covered in a teaching position — when the lesson presents it by ear through a cited clip whose structured `models.words` names that record, either in a `video` block or in a `listening` item bound to that clip. Printed-form coverage stays strictly required for every A1 word whose letters are already taught and for all A2+ lessons (preserving R-15 Ukrainian immersion at A2+, R-30 vocabulary-based A1 scaffolding without altering the counting contract, and the plan contract's C18/R-28/R-35 boundaries).
- **Cost, stated plainly:** the word store holds the **full paradigm** of every allowed lemma, each form with its stress (R-22).

## 4. When the evidence is not enough

**Most gaps are found before the call, by script — availability, not adequacy (r3).** The preflight checks that each step has the records its declared `needs` (§1b) call for: an error-correction activity its `E-` records, an `example` need its `EX-`, a `paradigm` its word's forms with non-pending stress, a `video` its `V-`, a `culture` need its `T-`, a `quote` its record with a publication right (§1a). It proves existence, type, lock integrity and required fields. It cannot prove that a quote supports the explanation, that an example shows the intended contrast, or that the allowlist supports the situation naturally — those gaps only a writer or a reviewer can see. For what only the writer can see, it returns `status: evidence_gap` with
```yaml
gaps: [ { step: s2, need: example | quote | error | word_form | video | image | standard_line | publication_right, detail: "One sentence: what is missing and for which teaching point." } ]
```
**Executable invariants (r3):** with `status: evidence_gap`, `gaps` is non-empty, every `gaps[].step` is a plan step id, and the blocks of **exactly** those steps are empty; with `status: ok`, `gaps` is empty and no step is empty. Any other combination fails the schema gate. What the schema **cannot** catch: a writer that returns `status: ok` and fills a step from memory. That is a concealed gap; the reference checks (an `example` must be a `ref`, a fact must carry `explains`) narrow where it can hide, the reviewer's `evidence_use` and `fact` dimensions are where it is found, and the seeded-defect set plants it. The driver routes a declared gap to the pack builder (or to the plan, if the plan asked for something the sources do not have).

## 5. The fixed style card

The existing versioned card per band (A1, A2, B1+; decision 3) remains a pinned assembly and review input. The brief carries the applicable writing guidance and the approved voice example from the proposed brief above. The card hash stays in the draft envelope and review record.

| In the card | In the plan |
| --- | --- |
| The presentation practices of `docs/best-practices/ulp-presentation-pattern.md`, stated as rules for our own voice: Ukrainian first with the gloss after; side-by-side support for A1 passages of three or more sentences; dialogue in Ukrainian only with the translation after it; comprehension questions in Ukrainian; translation tasks only in the workbook | which steps, which evidence, which activities, which words |
| **Voice:** Use a warm, rich, direct teaching voice grounded in Anna Ohoiko's Ukrainian Lessons Podcast benchmark (`docs/best-practices/ulp-presentation-pattern.md`, R4), without a named persona, self-introduction or process commentary. **No filler prose (R6):** ban sentences about the course, the learner's journey, or what lessons will do; motivational or reassuring filler; and generic abstractions ("grounding yourself", "everyday tasks", "explore", "dive into", "journey", "you will learn"). Every sentence must either teach something concrete about Ukrainian (a fact, a form, a sound, a word, or a cited piece of history) or give a concrete exercise instruction; module overviews state concretely what is taught (sounds, words, forms), not promises. Negative sample (banned): *"You can begin this course right away in English without reading Cyrillic yet. Start by grounding yourself in what Ukrainian is, where it is used, and which everyday tasks your early lessons prepare you for."* Use grammatical terms only where the plan and card permit them. A1 and A2 activity explanations use scaffolded patterns without grammatical terminology. No imitation of another author's persona; named people only inside dialogues; a quotation is marked, attributed and listed in Ресурси | the dialogue's situation, setting, speakers, register |
| **Conversational rules (r3):** what a natural exchange does at this level — question and answer adjacent, elliptical answers where Ukrainian allows them, reciprocal questions, confirmation turns, memorised phrases used as they stand, `ти`/`ви` consistent with the speakers' relationship, agreement with the speaker's gender — stated as rules, with the reviewer's dimension named for each | the exchange's purpose and participants |
| The textbook lesson shape (R-27): a small theory step, then its practice, then the larger block. Explain the planned teaching point in short, plain sentences grounded in its cited records. State the rule's conditions and limits, then use the plan's referenced example. Explain why only when the evidence supports the reason. Do not analyse memorised chunks or grammar scheduled for later. | the `job`, the `rationale`, content adequacy |
| Activity writing rules (R-19): one defensible answer for single-answer types; plausible distractors; an instruction in the language the immersion rule gives; no answer leaking from a neighbouring item; an `explanation` for every item | each activity's `type`, `focus`, `model` |
| Ukrainian on its own terms: no explanation through Russian or "Slavic" comparison; Ukrainian grammatical terms (звук / літера, відмінок, наголос) | — |
| The language rule of §6 (narration language, quoted-term spans) | the immersion rule itself (from learner state) |
| The draft schema, the block kinds, the gloss and quoted-term markup, the gap procedure, the "may not" list below | — |
| Use the official 2019 Ukrainian Orthography for authored prose, including its permitted variants. Preserve sourced quotations unchanged. Explain historical, regional or diaspora differences only when the plan calls for them and cited records support the distinction. | planned historical, regional or diaspora distinctions and their cited evidence |
| Check authored Ukrainian prose and examples against Правопис §§23-25 for у/в, і/й and з/із/зі, including applicable word-initial alternations. Respect pauses, contrast, lexical exceptions and permitted variants. Do not mechanically replace letters or alter sourced quotations. | cited orthography records |
| Use source-supported Ukrainian appropriate to the planned register. Avoid evidenced Russianisms, surzhyk and unnatural English calques. Check heritage evidence before rejecting an unfamiliar regional or historical word. Heritage attestation does not override the lesson's inventory or learner-usable-form restrictions. | the register, inventory and learner-usable forms |
| Where the plan includes etymology, explain only its cited ЕСУМ evidence. Separate attested history from hypotheses and preserve the source's uncertainty. Missing evidence is an evidence_gap, not permission to invent an origin. | whether etymology is included and its cited records |
| Check punctuation against the cited Правопис rule and the construction's actual function, including parenthetical expressions. (OO-30 defect: missing comma in "а втім, часу..."; Правопис §158 I.11 note 2.) | the cited punctuation rule and planned construction |
| Before returning the draft, silently check that every example demonstrates its stated rule or table row, every grammatical label fits the form in context, and commentary refers to examples actually present. Do not infer case from a preposition alone or aspect from a duration expression alone. | the rules, examples and grammatical labels |
| Preserve the cited sense and its defining scope. Do not turn a typical feature into a necessary property. If the records cannot support a correct explanation at the learner's stated level, return an evidence_gap. | the cited senses and learner level |

- l2-uk-en: Use an English contrast only when it supports the planned teaching point, cited evidence supports it, and the immersion payload permits English in that field. Preserve A1's designed support. At A2, keep any permitted clarification brief and retain Ukrainian as the teaching voice. B1+ explanations remain Ukrainian. Add no grammar topic, example or English allowance.
  Contrast wording when used: "English lacks Ukrainian-style noun declension" (English possessives remain relevant); "English has no directly equivalent Ukrainian-style lexical aspect-pair system" (English has progressive and perfect aspect); "Ukrainian has relatively flexible word order that affects emphasis and information structure".
- l2-uk-direct: no L1 bridge (L1-agnostic track).
- Weak-spot checklist: When these topics already occur in the plan, check aspect choice and pairing, prefixed motion verbs, case government, context-appropriate word order, and stress across inflected forms. Check negation and quantity constructions separately. This is an authoring checklist, not a syllabus or an assumption about every English-speaking learner.

**Exemplars.** Keep the editorial specimen above separate from corpus exemplars. For the latter, use attested corpus text with its source (R-35), from a domain outside the band's lessons. The reuse check rejects copying exemplar sentences. For the lesson's own situation, project the checked conversational models from the `EX-` records bound by `dialogue.evidence` into the brief. The pack retains the records and their provenance.

## 6. What the writer may not do, and the language rule

Change the inventory; add, drop, merge or reorder a step or an activity; raise the English share; analyse a construction the arc marks as a chunk; type a stress mark, a gloss, a source line or a table of forms; use a lemma outside the allowlist; invent an example where the plan cites one, an error for an error-correction item, a video, a fact about Ukraine without a cited record; put a language or culture claim in a `tip`, `summary`, `callout` or `lead_in` (those are connective; a claim needs a block with `explains`); write about its own process or assess its own work; address the reviewer.
**The language rule (operator direction, 2026-09-27 — restores "one sentence, one language"; his words: "I dont want the register to be a mesh, we can quote, etc but i would like the learners to start reading asap in ukrainian with english support. but a sentence should be either ukrainian or english and no mishmashing." Not "no Cyrillic at all" in English text — quoting is fine.)**
1. Every sentence is in one language, Ukrainian or English — the immersion rule for the position picks which.
2. An English sentence may quote a Ukrainian item, but only as an object the sentence talks about: the word, form or construction being taught (він / вона / воно, де vs куди, люблю + infinitive), or a Ukrainian term with its gloss (звук — sound). It is marked as a span (`{{uk:…}}` — exact syntax fixed by the schema; the ULP practice 1 of `ulp-presentation-pattern.md:29`: Ukrainian first, gloss after) so the immersion gate counts it as Ukrainian and the resolver resolves it. A quoted span that does the grammatical or semantic work of an English word in that sentence is a violation even though it is marked — the span marks a quotation, not a licence to substitute.
3. A Ukrainian sentence never embeds English except a gloss reference (§1d).
4. Early reading in Ukrainian comes from whole Ukrainian sentences with English support beside them, in a separate sentence or block, never from mixing the two languages inside one sentence.

Mixed sentences outside the quoted-term span of rule 2 fail.

Provide enough teaching and proportionate practice for the learner to do the one stated job.
Include a related extension only when it serves that job. Counts describe the finished lesson.

## 7. After the draft — the verification pass (R-26), in order (r3: every cheap check before anything paid; each check labelled by what it proves)

| # | Check | Proves | Failure goes to |
| --- | --- | --- | --- |
| 0 | **before the call:** evidence preflight (§4), cited forms' stress not `pending`, rendered-prompt check (§8) | availability | pack builder, word store or prompt — no call is made |
| 1 | schema: `lesson-draft-v1` with the per-type item schemas by `$ref`, bound hashes equal the approved inputs, no accent characters, no unknown block kind, gap invariants (§4) | shape and binding | writer or engine |
| 2 | status: `evidence_gap` → stop | declared gaps | pack builder or plan |
| 3 | structure (§2) and evidence-use set arithmetic (§1a) | shape | writer |
| 4 | activities, deterministic part: the key index exists and is in range; multi-select sets are subsets of the options; every error item's `error_ref` resolves and its `incorrect` is in `sentence`, its `correct` is the correction; for fresh A1 apply #8889's pre-resolution alias, key, unit and choice-structure checks (§1e) | shape | writer |
| 5 | **assembly to the expanded document** (engine prints refs, glosses, paradigms, cards, resources) — from here on every check reads the expanded learner-facing text, not the writer's strings | — | engine |
| 6 | descriptive token counts and immersion share for the position — **measured on the expanded document by one counting contract** (below) | counts | pack (gloss record) |
| 7 | **words, deterministic part:** every token classified (§3) and narrowed to allowlist candidates; every `core` item and `recycled` id appears (or, during A1 letter acquisition only, a word containing untaught letters is taught by ear through a cited clip whose `models.words` names it, in a `video` block or a bound `listening` item — approved by `claude-cto`, session `85d168c5`, 2026-12-06T02:48:48Z); each taught `forms` entry appears in a teaching position (with the same A1 by-ear rule for lemma forms whose letters are untaught; printed-form coverage stays required whenever all letters are taught and at A2+); used forms' stress not `pending`; tokens with no allowlist candidate fail | allowlist | writer; a word or form the lesson needs → **plan**; a form without a record → word store |
| 8 | **constrained questions** for the remaining ambiguities (§3 ii and iii), batched, answered by a language-lane seat, stored as resolution receipts — **a model's judgement, recorded, not a proof** | resolution | writer, if the answers show the text needs a sense outside the allowlist |
| 8a | **A1 post-resolution choice and group-sort admission** (§1e): use every analysis of each bound form with the recorded complete `requires`; no inference of agreement or government by the resolver; ambiguous sorting entries abstain pending a receipt or replacement | unique form answer / recorded ambiguity | writer or language lane |
| 9 | stress applied from the records; Словник and Ресурси generated; the lesson locks and frontmatter written (#8413 Brief C) | — | engine |
| 10 | spelling and agreement by script — **proposed, not existing**: no grammar checker exists in the repository; an implementing brief settles whether to add one (LanguageTool was suggested) and what it may fail on; findings are evidence for a gate, never a verdict on Ukrainian (R-35) | signal | writer, or reported only |
| 11 | render: the four tabs build (three tabs without Вправи for `about` lessons; `verify_shippable --astro-build`) | render | engine |
| 12 | review — independent fresh-learner check first, then full-context language review under #8430 | judgement with receipts | assigned by the driver |

**The immersion payload and counting contract (#10105).** Fresh A1 selects the approved
R-30 editorial bands from cumulative core vocabulary, or explicit `a1-orientation` for
`kind: about` lessons at an `a1-orientation` position (non-`about` lessons there take the
normal cumulative-core band; missing or invalid lesson kind fails closed — C-9741, `claude-cto` D3).
Every fresh lesson payload has permitted field languages and an advisory share (none for `a1-orientation` `about` lessons),
no `min_uk_dialogue_lines`, `min_uk_example_sentences` or `min_vocab_entries`;
`lesson_structural_minimums_not_calibrated` remains. No replacement content quota or
promise to calibrate A1 per-lesson floors is made. Legacy module overrides remain untouched.
Issue #10132 removes module targets from A2+ lesson payloads. A2+ immersion shares, field languages
and counting remain unchanged. Any lesson-minimum calibration remains separately owned by
curriculum-upgrade and requires scoped approval.
Share is Ukrainian tokens over all tokens of the expanded Урок tab, including quoted terms
as Ukrainian and gloss/translation support as English, excluding Словник/Ресурси.
The assembler prints the approved plan-step practical task directly after its supporting
blocks, as instruction and record-print units with existing provenance and page mapping.
The draft supplies support, not an English echo, decision field or new task schema.
Independent review judges doability, meaningful decisions, and (for non-orientation recaps
outside the R-30 `a1-orientation` `kind: about` exception) Ukrainian processing;
a structural pass alone cannot certify them.

**Regeneration.** The writer gets back a machine-readable failure — check, step or activity id, the token or item, the reason — never a log. **The same check failing twice on the same lesson is not retried**: the second failure goes to the plan or the pack. At most two regenerations of one lesson in all (operator decision 4), counted against the stable lesson identity (module slug, `n`) across every change of plan, pack, card or prompt — an upstream fix does not reset the count; then the driver. A regeneration invalidates that lesson's resolution receipts; the receipts of other lessons stand.

## 8. Before any paid run

1. **Rendered-prompt check (deterministic):** verify the brief against its bound attempt before the call. Require the approved voice example, the per-type item shapes rendered from the level schema where applicable, and current input pins. Resolve each projected reference against the approved lesson entry. For A1, check adapted material against the reviewed selection and adaptation input hash. For recaps, check the teaching context against the earlier built lessons of the same module. Reject unresolved placeholders, full plan or evidence dumps, original block references, repair records and material outside the bound inputs.
2. **Dry inventory:** the homograph list and the `pending` check run before the call.
3. **Semantic canary, and what it cannot certify (r3):** position 1, lesson 1 is written once, passes checks 0–11 and is reviewed under #8430 before any second lesson is written. It succeeds when it passes with at most one regeneration; it stops the pilot when the same check fails twice, and the failure is fixed at its layer first. A literacy lesson exercises neither error correction, nor paradigms, nor hard homographs, nor recap inputs, nor later immersion bands; those paths are certified by **contract fixtures** (synthetic drafts through checks 1–9 for each: a same-stress sense ambiguity, a marked form, a hyphenated compound, an intentional error item, a regeneration that invalidates receipts) run in CI before the pilot, and by the held-out evaluation of #8430 as later lessons are built.

## Decisions of the operator, 2026-09-21 (unchanged in r3)
Question 1 he answered himself; on the others he said **"i accept the defaults"**, so each proposal is a decision.
1. **Any form of an allowed lemma may be used; an untaught form is memorised, not explained** (§3; plan schema revision 8).
2. **The writer types no stress marks; the engine applies them and never guesses.** An ambiguous token gets one constrained question, answered by a language-lane seat and checked in review. The pilot measures how many tokens need it.
2a. **Словник and Ресурси are generated, not written** — with the sense the lesson uses, the government of a verb or preposition where the word record carries it, grouping by the plan's steps, and the plan's `use:` line in Ресурси. All from sourced fields.
3. **One style card per band — A1, A2, B1+.** Exemplars only under the three conditions of §5.
4. **Two regenerations of a lesson, then the driver;** the same check failing twice is not retried but goes to the plan or the pack.

**What is still missing before this design is final:** the operator's acceptance of r3 (two independent seats have read it).

## Deliverables (for implementing agents, after acceptance — briefed in the build program, `docs/epics/fresh-build-build-program.md`)

(a) this contract as §5 of the plan-schema document, with the §1b additions as plan-schema revision 9; (b) `schemas/lesson-draft-v1.schema.json` referencing the per-type activity item definitions, and the two additions to `schemas/activities-<level>.schema.json` (`explanation` everywhere, `error_ref` on error items); (c) the tokeniser-resolver with classification, deterministic narrowing, the constrained-question step, resolution receipts, and the oracle's word boundary — shared with the pack builder and the inventory gate (#8414); (c2) the word store holding full paradigms with stress for every allowed lemma (decision 1; #8413 A1); (d) the three style cards, each with its hash, written by a language lane from the card contents above and the ULP pattern document, with attested exemplars only; (e) the prompt template, the immersion payload function and the rendered-prompt check; (f) the assembler from a draft to the expanded document and the four tabs, the lesson frontmatter (#8413 Brief C) and the resolution/observed state files; (g) the contract fixtures of §8.3; (h) the source publication-right field and its `pack-verify` check (corpus lane). (c) depends on #8413; (f) on #8414.
