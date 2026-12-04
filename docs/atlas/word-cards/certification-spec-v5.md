# A1 word-card certification v5 (pilot)

This contract governs the frozen 20-item A1 pilot of the design "A1 word cards and training
data from one record" (#13651). One small compiler turns pinned inputs into canonical
`word-card.v2` records. A deterministic certifier replays them byte for byte. The internal A1
preview renders only from those records. No live Atlas route reads them, and this contract
releases no dataset or training row.

The v4 contract in `certification-spec.md` stays in force for its own paths until an
authorized adoption retires it. No value or approval from
`registry/atlas/identity/a1-selection-senses.json`, `registry/atlas/judgments/a1.json` or
`review-evidence-ledger.json` enters a v5 record or verdict.

## Inputs

| File | Role |
| --- | --- |
| `registry/atlas/a1-v5/pilot.json` | The 20 frozen W IDs, the design digest, file digests of `registry/atlas/a1/selection.json` and `registry/atlas/a1-v1-inventory.json`, and the pinned Sources generation and VESUM build digest. The compiler refuses any drift. |
| `registry/atlas/a1-v5/decisions.json` | Fresh editorial decisions (sense, gloss with its usage line, example) with authors, dependencies and independent reviews. |
| Sources store, VESUM store | Read-only. The compiler resolves both through the storage topology and opens them read-only. |
| Lesson content | The vocabulary files named by the pinned inventory rows, bound by file digest. |

Outputs, all committed: `records.jsonl` (20 records), `ledger.jsonl` (20
`a1-word-record.v1` rows) and `receipt.json`
(`word-card-certification-receipt.v5`).

## Ledger and dispositions

Every W ID has one ledger row with its pinned word-store row digest and either a stable card ID
or a disposition. Allocation is mechanical.

| Source fact | Ledger row |
| --- | --- |
| Selection `selected`, VESUM citation tag without a name subtype | `card_id` |
| Selection `selected`, VESUM `prop` with `fname`, `lname` or `patr` | `lesson_context`, `vesum_prop_<subtype>` |
| Selection `held` for `ambiguous_mapping` | `held`, `stable_lexeme_correspondence_unresolved` |
| Selection `held` for `unsupported_formula` | `expression`, `attested_course_formula` |

A linked lexeme compiles to `word-card.v2`. A cardless row compiles to
`a1-disposition-evidence.v1` with the same sections, so the preview can show its evidence.

## Record contract (`word-card.v2`)

| Section | Content and rule |
| --- | --- |
| `a1` | First-section selection: sense ID, gloss ID, example ID and the highlighted `[slot, column]` keys. Each pointer must dereference inside the record. A held meaning adds `state: held`. |
| `identity`, `grammar` | The VESUM citation row `[forms_all id, entry, form, lemma, stored POS, tags]`. Teaching POS comes from those tags: a nominal or adjectival `pron` reading is `pron`, a pronominal adverb stays `adv`, `numr` stays `numr`. The inventory's POS bucket is never used. |
| `headword` | The plain written word, never stressed. Stress is the separate `stress` helper. |
| `forms` | A labelled slot table. Rows are the seven cases in order (називний … кличний) or the six persons for the perfective future or imperfective present. Columns are singular then plural for nouns, masculine, feminine, neuter, plural for agreeing words. Each distinct VESUM spelling appears once in its slot with its own helper. Forms tagged `arch`, `subst`, `short`, `long`, `alt`, `rare`, `bad`, `slang`, `vulg` or `coll` are listed as withheld variants with that reason. An empty pronoun or numeral slot is `absent` (shown `—`). An empty slot elsewhere is `missing` and blocks publication when required. |
| `sense` | The decision's СУМ-20 mirror article must still hash to the pinned digest. The text at the offsets must be unchanged. The printed partition must precede the sense and name the headword or its bracketed variant. A hold is re-proved from the store: no article for any query key, or an unresolved `див.` target. |
| `gloss`, `usage` | From the gloss decision. |
| `examples` | Source locator (table, row, chunk, digest, offsets), the recomputed passage type and scope, the bound passage, token proofs with VESUM analyses and helpers, and the review status. |
| `decisions` | One entry per decision with derived state, contributors, reviewer and review digest. |
| `publication` | Derived: `blocked` with typed reasons, `pending_review`, `ready` (all decisions approved, no block) or `context_only` for dispositions. |
| `atlas_sections.missing` | Non-A1 Atlas fields, recorded as `missing` with the pilot scope reason. |

## Stress

A helper is `none` for a one-syllable or vowelless token, `marked` with exactly one acute per
reading, or `pending` with a typed reason. Display evidence is a ULIF or reviewed-override
reading from the ULIF-first oracle (`scripts.verification.stress`). A trie-only reading is
`pending`. A ULIF dual-stress spelling becomes individually stressed alternatives. On a ULIF
miss, a genitive-slot form may take the matching spelling from the head of its selected
СУМ-20 article: the first form after the headword, or a «(з прийм. …)» form. This witness is
recorded as `sum20_mirror_head` with article digest and offsets. Phraseology is never read.

A running-text token is marked only when every VESUM analysis gives the same single reading.
Otherwise it is `pending`. A pending helper in a required slot blocks publication with
`required_stress_pending`. Noun, pronoun, adjective and numeral vocatives are optional slots.
The certification steward must still confirm the noun-vocative rule against the A1 course.

## Passage admission

The classifier reads the whole source chunk before it judges a span. A span that intersects an
excluded scope is refused (`example_in_excluded_scope:<kind>`).

| Kind | Scope |
| --- | --- |
| `heading` | A line whose letters are all capitals |
| `rule_table` | A line with a table separator |
| `task` | A textbook line opening with an exercise number, «Завдання», «Вправа» or a bullet, to the chunk end |
| `exercise_gap` | A textbook sentence with a gap marker |
| `pupil_prompt` | A textbook sentence outside character speech that addresses the pupil (ти, ви, твій, ваш, a second-person or imperative verb), with any following questions. The scope runs to the next proven block boundary, so a stitched reading across it is refused. |

Character speech opens at a dialogue dash after a line start or sentence end, followed by a
capital letter. It closes at a dash after punctuation, a paragraph break or a sentence-final
line break. A textbook span is admitted only with a verified attribution: author and work text
at pinned offsets, in the same source file, at or before the example chunk. Its scope is
`textbook_atlas_only`. A literary span needs `language_period: modern` and is
`literary_dialogue` or `literary_narration`. A play or memoir genre needs a pinned witness and
is `literary_play_dialogue` or `literary_memoir`. When the recomputed type differs from the
decision's type, the example stays open.

## Decisions and independent review

Each decision binds its value by digest and its dependencies by digest: gloss and example
depend on the sense. A changed sense reopens them (`reopened`). A review records the reviewer
model, family, harness and run, the verdict on the exact value digest, the passage type for
an example, literal Sources excerpts, the reply digest and tool-call counts. The compiler
refuses a reviewer from a contributor family and a verdict on another value.

| Verdict | State |
| --- | --- |
| `APPROVE` with Sources excerpts, matching passage type | `approved` |
| `APPROVE` with a different passage type | `open` |
| `REQUEST_CHANGES` | `open` |
| `UNKNOWN`, `BLOCKED` or no review | `pending_independent` |
| A held decision | `held`, marked `hold_confirmed_by_review` when the reviewer approved the hold |

A reviewer who supplies a replacement becomes its author, and the replacement needs a fresh
reviewer.

## Certifier and receipt

`certify` compiles twice and requires byte-identical records and ledger, equal to the committed
files. It then re-derives facts from the sources instead of trusting record fields:

- teaching POS from the VESUM entry;
- every helper of the headword, forms and example tokens;
- the passage type and scope of every example from its chunk;
- the ledger shape and inventory coverage;
- every `a1` pointer.

The receipt binds input file digests, source pins, the compiler revision (digest of the
package files), the records and ledger digests, per-record digests, and the coverage,
publication and decision counts. `certify --check` refuses a stale receipt.

## Commands

```bash
work=$(mktemp -d)
.venv/bin/python -m scripts.atlas.a1_v5 build
.venv/bin/python -m scripts.atlas.a1_v5 certify
.venv/bin/python -m scripts.atlas.a1_v5 certify --check
.venv/bin/python -m scripts.atlas.a1_word_cards --batch v5-pilot --site-output "$work/preview"
```

The last command is the internal A1 preview. It runs `certify --check` first and renders the 20
pages only if the records, ledger and receipt are current. The output directory must be
host-only.

## Out of scope

This pilot leaves the rest of the design to later stages:

- the 311-ID cohort build;
- the held-out classifier comparison;
- the owner's sample;
- dataset and training projections (AC-03);
- removal of superseded A1 paths;
- any Atlas publication.

Certification, publication and dataset release remain separate events, each needing its own
current operator GO.
