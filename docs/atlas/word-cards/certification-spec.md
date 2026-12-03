# Phase 5 word-card certification

This reference defines #10515 under programme #8977 and stream #6321.
`scripts.atlas.word_card_certification` evaluates pinned evidence and refuses
acceptance or export without an exact-artifact certification receipt.
It writes no approvals, gold, card content, review-ledger entries, or releases.

Passing repository tests establishes harness behavior on synthetic inputs.
It does not certify Ukrainian, establish complete source acquisition, accept a
pilot, or authorize publication. The committed review ledger grants no cards
approval until an independent authority admits their evidence.

## A1 selection contract, version 4

Issue #13625 defined how to certify the A1 selection build. Issue #13630 added
spec v4 and first routed `a1-selection-assembly.v1` cards through the batch
loader alongside `word-card-range.v1` cards. It removed certification spec v2.
The historical line references below point to `main` at `64135354af`.
The change list is the follow-up card in
[`a1-certification-path.md`](a1-certification-path.md#follow-up-card-certifier-changes).

The current A1 selection assembler is `a1-selection-assembly.v2` (#13664).
It uses the same v4 certification contract. The rules version changes the
build ID, so certification requires newly frozen v2 evidence.

**Subject.** One frozen output of `word_card_assembly build` on a reviewed
`atlas-a1-selection.v1` file (`word_card_assembly.py:439-450,2077`). Today's
pinned selection has 311 words: 279 selected cards and 32 held words
(`registry/atlas/a1/selection.json` `counts`). The selection digest is a code
constant (`A1_SELECTION_SHA256`, `word_card_assembly.py:65,296`), so a
regenerated selection is a new subject with a new build ID.

**Why a new version and not v2 or v3.**

- v2 replays the slice readers through `a1_word_cards.build`
  (`word_card_certification.py:713-744`), and its batch enum is closed to
  `slice2`…`slice6` (`word_card_certification.py:448`). The selection build is
  a different builder with different inputs: it adds a sense companion,
  judgments, GRAC and textbook selection (`word_card_assembly.py:1827-1856`).
  Adding `selection` to the v2 enum would still need a second replay, packet and
  per-card ledger path.
- v3 replays `build_range` from a captured sources bundle
  (`word_card_certification.py:923-925`). `build_range` takes no judgments or
  sense companion (`word_card_assembly.py:2162`) and stamps its cards
  `word-card-range.v1` (`word_card_assembly.py:2249`). Re-running the A1 words
  through it would certify different cards from the ones the W-plan builds
  and checks for parity. v3 also requires a certified **v2** receipt as its A1
  anchor (`word_card_certification.py:950`).
- v4 is v3's batch contract with a different replay. It reuses the batch
  approval, the receipt shape, the human audit, the mechanics and complete-data
  adapters and the export loader, all of which already exist for v3
  (`word_card_certification.py:354-365,470-488,880-978`). Only the replay and
  the held-out inspection binding are new.

**Fields** (closed schema `word-card-certification-spec.v4`):

| Field | Binding |
| --- | --- |
| `batch` | Stable steward-assigned name for looking up current snapshots. |
| `selection` | Exact-byte references to the `selection` (`atlas-a1-selection.v1`), base identity `registry`, `judgments` batch and `suppressions`, passed to `load_inputs` and `build`. `load_inputs` takes no sense companion argument: it reads `registry/atlas/identity/a1-selection-senses.json` itself and checks it against `A1_SENSE_ALLOCATION_SHA256`. It also checks the selection against `A1_SELECTION_SHA256` and the registry against the checkout's `registry.json` (`word_card_assembly.py:296-300,443-447`). Those constants are in the replay fingerprint, so the spec does not pin the companion again. |
| `stores` | Host-only paths to the Sources, VESUM and GRAC stores that the replay opens read-only. They are not pinned by bytes. The build ID binds every consumed read (next row), and a store republished with the same rows replays unchanged (`word_card_assembly.py:2433-2448`). |
| `build_id` | The ID `build_id_of` returns. It hashes the selection, registry, register entries, VESUM canonical digest, every consumed source read, suppressions, assembler version, judgments and textbook selection (`word_card_assembly.py:1815-1825`). |
| `assembly_sha256` | `digest({"cards": cards, "files": files})`, where `cards, files = output_payload(result, {})` and `report.json` is removed from `files` (`word_card_assembly.py:2410-2425`). `build` returns a dict whose `ledger` value is a `Ledger` object (`word_card_assembly.py:2077,2158-2159`); `output_payload` copies `result["ledger"].cards` and `.unattached` into `files["ledger.json"]` (`word_card_assembly.py:2413-2416`). The report is left out because it records the observed store file digest, which may change when a store is republished. |
| `frozen` | Replay implementation and rules fingerprints. `inputs_sha256` is `digest` of `batch`, `author`, `build_id`, `assembly_sha256`, each `selection` reference's SHA-256 and `removal_snapshots`. |
| `author` | Actor and family of the selection-builder author, authenticated by the steward. |
| `heldout_selection`, `heldout_input` | Steward-pinned references to the held-out membership and its exact card versions. They replace the slice-cohort constants `ORIGINAL50_SELECTION_SHA256` and `ORIGINAL50_INPUT_SHA256` (`word_card_certification.py:517-518,521-526`). |
| `heldout_receipt` | Native `a1-original50-inspection.v1` over the held-out cards of this build, or null with a hold. |
| `complete_data_receipt` | `a1-selection-complete-data-replay.v1`: the A1-scoped complete data of § Prerequisite rules (R6), replayed by `word_card_golden_set.complete_data_a1`. |
| `full_review_receipt` | `a1-full-review.v1`: both automated review seats over the whole review population (R5), or null with a hold. |
| `mechanics_receipt`, `human_audit`, `removal_snapshots` | As in version 3. Mechanics binds `digest(cards)` in sorted card ID order. Mechanics independence is stricter than in version 3 (next paragraph). The human audit covers the owner's sample only. |
| `audit_selection` | Null, or the steward's seed record for the owner's spot check: `frozen_at`, `seed`, `seed_issued_at`, `sample_size` (at least 30) and `full_review_sha256`, the pinned full-review receipt the seed follows. |

**Replay.** The evaluator calls `word_card_assembly.load_inputs` with the
pinned files and the named stores, and then `build(inputs, suppressions)`. It
refuses unless the rebuilt `build_id` equals the spec, the digest above
equals `assembly_sha256`, and `verify_a1` passes (`word_card_assembly.py:2463`).
`verify_a1` rechecks identity conservation and re-reads every assertion
locator from the held stores. The denominator is every record in the
selection: each selected record has exactly one card, and each held record
keeps its reason. A card the replay does not produce has no certification.
Export replays the receipt once per run. One replay of today's selection build
(279 cards, no judgment batch) took 119 seconds on 2026-12-03 at `main`
`d12f80e9c4`: 34 s to load and check the inputs, 81 s to build, 4 s for
`verify_a1`, and under 1 s for the human packet. A second run with a warm
file cache took 85 s. Both opened the stores read-only and wrote nothing.

**Mechanics independence.** The accepting actor must differ in ID and family
from the spec author, the complete-data assembler and every author of the
held-out inspection. Version 3 checks only the first two
(`word_card_certification.py:951-965`). Version 2 also checks the inspection
authors that the adapter returns (`word_card_certification.py:673,828-838`),
and version 4 keeps that check. When the held-out receipt is null or refused,
no inspection authors are authenticated, so mechanics holds with
`mechanics_independent_acceptance_unbound`, as in version 2
(`word_card_certification.py:833-834`).

**Snapshot authority.** Use the ledger's `snapshot_bindings` with
batch-qualified names. The values are the card `build.inputs` digests the
builder emits (`word_card_assembly.py:1830-1856`):
`S/selection:<batch>:consumed`, `V/selection:<batch>:vesum`,
`I/selection:<batch>:identity_registry`, `I/selection:<batch>:sense_allocation`,
`O/selection:<batch>:selection`, `O/selection:<batch>:judgments`, plus
`O/overlay` and `O/suppressions`. The selection build has no overlay input,
so, as in version 3, the replay requires a current empty overlay
(`{"entries":[]}`). A missing or changed binding holds the receipt. That is
six `selection:` bindings plus `O/overlay` and `O/suppressions`. The
`identity_registry` value is the digest of the effective registry (the base
registry plus the selection's allocations and the sense companion), not the
bytes of `registry.json` (`word_card_assembly.py:505,1839-1840`). Every `S`
entry the builder emits carries the same `consumed` digest, so one `S`
binding covers them (`word_card_assembly.py:1832-1836`).

**Held-out Sources inspection.** #11943 AC-07 still applies: a non-author
freezes at least 50 held-out exact-version cards of this build after the
build freeze, and a qualified reviewer inspects meaning and stress with real
Sources calls. These adapter checks are reused unchanged: task custody,
freezer independence, AGY transcript, model and result binding, Sources call
capture and one meaning and stress judgment per card with quoted spans
(`word_card_certification.py:572-601,603-663,665,670-672`). Two parts change. The
scope check compares against the steward-pinned `heldout_selection` and
`heldout_input` instead of module constants, over this build's cards
(`word_card_certification.py:521-533`). The per-card `approved_reviews`
admission rows (`word_card_certification.py:664,666-669`) become part of the
batch entry: the inspection reference, its authors and its freezer are
admitted there with the other prerequisites. #13650 implements the approved
author-set and producer rules (§ Prerequisite rules for the A1 batch below).
`PRODUCER_ROUTES` names the transcript reader and the families it may attest:
only `google` through native AGY today. A Codex or Claude producer is refused
with `original50_producer_route_unproven` until its reader is proven (#13652
for Codex). The freezer must be a dispatched task
(`original50_freezer_not_a_dispatched_task`) whose retained result is its
draw, `a1-heldout-freeze.v1` binding the frozen mapping and both held-out
pins (`original50_freezer_draw_unbound`), and it must finish before the
producer task starts (`original50_freezer_after_inspection`). Task records
are read from the dispatcher's task store (`tasks_dir()`), not from the
checkout.

**Human residual audit.** The selection has 279 cards, below the 299-card
census threshold, so the packet includes every judgment card (§ Human residual
audit). #13650 replaces that census for the A1 batch with an automated full
review plus an owner sample (prerequisite rules below). Neither earlier packet
builder fits. `make_packet` reads v2 slice
receipts (`word_card_human_audit.py:49`), and `_range_human_packet` reads
the range `receipts` and bundle `records` (`word_card_certification.py:854-878`),
which `build` does not produce (`word_card_assembly.py:2158-2159`). The
consumed-read ledger keeps only digests of each read
(`word_card_sources.py:203-204`), so it cannot supply source text either.
Version 4 therefore needs its own packet builder. Examples quote the string
`inputs.sources.example_span` returns (`word_card_sources.py:417`). Every
other active assertion quotes the source field that its
`word_card_verify.Resolver` reader compares, taken from `Resolver.row`
(`word_card_verify.py:61-63`) or the store value that reader checks. The
value readers return `None` or a reason code
(`word_card_verify.py:111-139,160-249`), which is not source text. The
builder highlights the source span or field that supports the assertion and
shows the asserted value beside it. A value can be derived rather than
quoted: `pos` is `label_pos` of the ULIF grammatical label
(`word_card_verify.py:172-180`, `word_card_assembly.py:836-840`), so the
asserted value need not appear in the source text. An assertion is
`missing` when `Resolver.check` returns `row_missing` or
`locator_unsupported` (`word_card_verify.py:84-109`). Missing rows stay
visible in the packet and hold the batch. The same builder emits the held-out rows
that the scope check reads (`word_card_certification.py:527-531,658`): card
ID, card version, `current_version_matches` (since #13650: the pinned card
equals the rebuilt card by canonical digest, not only by version label) and
the assertions with their `missing` flags.

**Approval and export.** The steward admits the prerequisites and the exact
`frozen` mapping in one `approved_batches` entry keyed by the build ID, as in
version 3. The ledger's build-ID pattern must also accept
`a1-selection-assembly.v2@sha256:<64 hex>`.
The entry's closed `prerequisites` schema is fixed to the v3 names today
(`word_card_certification.py:478`). For a selection build ID it must instead
take `frozen`, `heldout_receipt`, `complete_data_receipt`,
`mechanics_receipt` and `human_audit`, plus the held-out inspection's
`heldout_authors` and `heldout_freezer`. Otherwise `CertificationAuthority`
refuses every v4 entry when it loads the ledger
(`word_card_certification.py:173`).
The export loader routes `a1-selection-assembly.v2` cards to the batch loader
and replays the pinned `word-card-certification-receipt.v4`. The card must
match `receipt["cards"][card_id]`. A held receipt or a withdrawn entry blocks
the whole build.

**Holds.** `missing_<prerequisite>` for each null prerequisite,
`heldout_refused:<exception type>`, `selection_prerequisites_not_steward_admitted`,
`current_selection_snapshot_authority_missing`,
`current_selection_snapshot_changed`, `current_removal_authority_missing`,
`selection_overlay_replay_unsupported`, `selection_did_not_apply_current_suppressions`,
`no_auditable_active_selection_cards`, `mechanics_independent_acceptance_unbound`,
`full_review_refused:<exception type>`, `owner_sample_not_drawn`,
`steward_not_independent` and `MATERIAL_FINDING_HOLDS_BATCH`. The replay above ran without the judgment
batch and found no card with a judgment field. A build of the same selection
with `registry/atlas/judgments/a1.json` on 2026-12-03 (`main` `6e03a627`,
after #13633) has 161 judgment cards, so `no_auditable_active_selection_cards`
no longer applies when the spec pins that judgment batch.
A changed build, a failed `verify_a1` or a broken denominator raises; it never
produces a receipt.

**Prerequisite rules for the A1 batch (#13639).** Authors, producer and
mechanics acceptor: approved with conditions by designated approval on
2026-12-03 (Opus 5.5 author, `gpt-6.2-sol` approval). Seats, complete data
and dataset scope: approved by the operator the same day. The full review
and owner spot check: an operator policy change the same day. #13650
implements them in the certifier, apart from the Codex and Claude transcript
readers. Evidence, options and seats are in
[`a1-certification-path.md`](a1-certification-path.md#decision-the-v4-prerequisites-the-a1-batch-can-meet-13639).

- *Authors.* Every task that supplied a discretionary lexical decision
  carried into the build, whether it entered directly as data, encoded in a
  generator, inherited from an upstream input such as the word store, or
  introduced during review. Builder code that only replays, copies or
  re-reads sources adds no author, and neither does a review sign-off alone.
  Before admission, the steward reconciles `heldout_authors` against the
  frozen selection, the upstream word store, the identity and sense inputs
  and the judgment batch. The certifier authenticates the listed tasks but
  cannot find an omitted one. The batch entry's `heldout_authors` carries
  that list; the held-out producer and both review seats must come from
  families outside it.
- *Producer.* A finished, qualified Ukrainian review task, either `google`
  through native AGY or `openai` Sol through Codex, whose family supplied
  none of those decisions. Every other inspection check stays as it is. A
  Codex producer is refused until a certifier reader exists and a proof on a
  real retained Codex review log shows parity with the AGY checks: runner
  log, result and executed model bound to one run; all 50 cards; call IDs
  reconciled with the runner count; full result bodies; exact quoted spans.
- *Mechanics acceptor.* From a family that wrote none of the builder code
  and not from the complete-data assembler's family: Grok on attested
  Cursor or an authenticated operator; the operator chose Grok for A1. The
  steward's admitted evidence names
  every builder author family. The code already refuses an acceptor that
  matches the spec `author`, the complete-data assembler or an admitted
  held-out author in ID or family (`word_card_certification.py:788-808`).
  The `author` field holds one actor, so it cannot establish independence
  from every builder contributor by itself. The batch entry's
  `builder_authors` names every builder author family; the acceptor must
  differ from each in ID and family. Without it, mechanics holds with
  `mechanics_independent_acceptance_unbound`.
- *Seats.* The steward is `claude-cto`, acting through reviewed ledger PRs.
  The mechanics acceptor is Grok on attested Cursor. The freezer is a
  separate dispatched task that is neither an author nor the producer. The
  batch entry names the `steward`; a steward ID that is also an author,
  freezer, producer, review seat, acceptor or assembler holds with
  `steward_not_independent`.
- *Full review and owner spot check (operator policy change).* The
  population is every active card with an active assertion in
  `CONTEXT_FIELDS` or in a field the judgment batch decides (today
  `english_gloss`; the code adds every `word_card_assembly.JUDGMENT_FIELDS`
  member). Two qualified Ukrainian review seats from two different
  families, each outside every author family, review every card in it
  against Sources results, with quoted spans, under the held-out
  inspection's custody and transcript rules. Both must accept every card;
  any reject holds the batch (`MATERIAL_FINDING_HOLDS_BATCH`). A new
  `full_review_receipt` prerequisite carries their results, with holds
  `missing_full_review_receipt` and `full_review_refused:<exception type>`.
  After both are pinned, the owner reviews a uniform sample of at least 30
  cards drawn with a steward seed. That draw is new sampler behaviour:
  today `select_cards` returns a census at 299 cards or fewer and otherwise
  draws 299 (§ Human residual audit). #13650 implements the draw: the seed
  must follow the freeze and the `finished_at` of every review chunk task,
  its record must name the pinned full-review receipt digest, and
  `audit_selection.sample_size` is at least 30. Each chunk result binds
  `population_sha256`, the digest of the freeze and of each population
  card's version and quoted evidence, so results cannot move to another
  freeze. Each seat cites a Sources call per audit field of the card; the
  stress check cites `verify_stress` and a ULIF or СУМ-20 record call, and a
  stress reject holds the batch like any other. Until the seed
  and both verified reviews exist, a supplied human audit holds with
  `owner_sample_not_drawn`. Only the AGY reader exists, so a real batch
  cannot get two eligible seat families until a second reader lands.
- *Complete data.* An A1-scoped `a1-complete-data-replay.v1`: the existing
  accounting and replay over the 311 selection words, the applicable
  requirements, an independent reconciliation and a non-assembler
  clearance. The whole-vocabulary clearance stays for later ranges. The
  clearance schema needs an A1 variant before this can replay. Its named
  prerequisite is an official СУМ-20 coverage check against the upstream
  site for every A1 headword: an article the site holds and we lack, or an
  unresolved lookup, blocks the receipt; an article the site does not hold is
  recorded as absent upstream with the retained lookup. The code reads it as
  `sum20-upstream-coverage.v1` (one row per selection word: `covered` with
  our capture, or `absent_upstream`; the lookup key is the headword, and a
  covered capture must be a `SRC-SUM20` unit of the replayed A1 accounting
  keyed by that headword). Reading the retained upstream response is left to
  the reconciliation and clearance until #13642 defines its format. The
  clearance is `word-card-complete-data.a1.v1`, reconciled by another
  family than the assembler. The accounting runs with `--scope a1` (see the
  `source_completeness_manifest --help` text): four inputs and no legacy
  membership, `SRC-LEGACY123` wholly not applicable, `SRC-SUM20` kept
  applicable. A universe receipt keeps its original bytes.

**Version 3 anchor.** `original50_receipt` in a v3 spec must replay a
`CERTIFIED` **v4** receipt instead of a v2 receipt
(`word_card_certification.py:950`). The field name stays. No v3 spec instance
exists to migrate (the ledger has no `approved_batches` key).

**Version 2 retirement.** Issue #13630 deleted the v2 path:
the schema, `_evaluate_code_first`, `evaluate_a1_assertions`, the slice export
route, the v2 receipt and summary shapes, and the v2 branches of the CLI
(`_required_replay_inputs`, the spec and prerequisite choice in `main` and the
help text) (`word_card_certification.py:292-293,334-351,444-457,713-851,993-996,1151-1156,1199-1203,1214-1220,1255,1261,1273,1289-1296`).
`make_packet` has no other caller, so it goes too
(`word_card_human_audit.py:49`). `RANGE_PREREQUISITES` is built from
`CODE_FIRST_PREREQUISITES`, so its names are inlined first
(`word_card_certification.py:457-458`). In the replay import closure, the direct slice
reader imports (`word_card_certification.py:96-99`) are replaced by the two
modules the v4 replay loads lazily: `scripts.atlas.a1_selection`, which
imports the slice6 reader chain (`word_card_assembly.py:287`,
`a1_selection.py:14`), and `scripts.atlas.word_card_verify`
(`word_card_assembly.py:2465`). Without them, an edit to those modules would
not change the fingerprint. Slice cards then fail closed at the
legacy branch (`word_card_certification.py:304`). No v2 spec, receipt or
ledger row exists (the review ledger has 0 `approved_reviews` and 0
`snapshot_bindings`), so nothing certified is withdrawn.

## Code-first A1 contract, version 2 (retired)

Version 4 replaced this contract (see above), and #13630 deleted its code. The
text below is a historical record. The certifier refuses version 2 specs and
receipts.

Issue #12658 adds `word-card-certification-spec.v2` for the real A1 slice2–slice6
receipt format. Version 1 below remains the legacy exact-card evaluation
contract. Neither version grants deployment, practice admission, source
admission, or permission to write steward evidence.

`word_card_assertion_check.check_assertion` returns `supported`, `unresolved`,
or `refused` for each assertion, with a reason and exact receipt references.
`extraction: exact` records a bound quotation, not a semantic approval.
The A1 verifier and Phase5 `evaluate_a1_assertions` use this same function.
Phase5 also replays the existing pinned batch readers and compares the entire
assembly with the existing assembler's result. No cohort data is migrated.

The checker requires the exact asserted value, allocated entry and sense,
source/version identity, and paradigm slot where applicable. Alternative form
and label-segment receipts accompany the decision without changing original
card bytes. Canonical sources resolve only through exact IDs, names, or
aliases in the permissions register. Facets require the register's declared
capabilities. An absent record role derives only from that registered facet;
an unknown role remains unresolved. Soviet contrast evidence cannot supply
any modern meaning, stress, form, or norm. Historical records remain retained.

Stress follows ULIF, then official SUM20, then VTS. A lower source needs a
captured higher-priority outcome. The checker binds ULIF entry, homonym,
variant, and captured raw-identity evidence, then reuses the existing
paradigm correspondence algorithm. Missing, ambiguous, or incomplete identity
stays unresolved. VESUM supplies morphology, never normative stress.

The practice consumer checks the request's case, number, and any supplied
gender, person, or tense against the verified slot before emitting an answer.
It uses the established VESUM slot parser, including its implicit singular
convention. Lemma membership alone cannot answer another requested case.
The shared emitter uses the production VESUM adapter when a caller supplies no
verifier. Cached densification rechecks every supplied paradigm before writing
shards or index flags; an unverified slot refuses the operation rather than
silently replacing an existing shard with an empty result.

Version 2 has these closed-schema fields:

| Field | Binding |
| --- | --- |
| `frozen` | Current implementation/rules fingerprints and digest of every batch's complete assembly, sources, and pinned manifest. |
| `author` | Implementation author's existing actor ID and model family, authenticated by the steward. |
| `batches` | Unique A1 batch names with exact-byte `assembly` and `sources` references. All declared cards and assertions are reconciled. |
| `original50_selection`, `original50_input` | Independently pinned original AC07 membership, exact versions, complete cards, and retained receipts. |
| `original50_receipt` | Native `a1-original50-inspection.v1` for the unchanged original50, or null with a hold. Legacy pilot certification cannot substitute for it. |
| `complete_data_receipt` | `a1-complete-data-replay.v1`, replaying the existing source accounting and independent clearance, or null with a hold. |
| `mechanics_receipt` | Exact-batch mechanics under the existing contract and independently admitted actor, or null with a hold. |
| `removal_snapshots` | Current overlay and suppression digests from existing steward authority, or null with a hold. |

`evaluate_certification` consumes version 2 with null evaluation arguments.
A supplied sample-pass argument is refused. The returned version 2 receipt
contains every assertion disposition, counts, exact-card digests, the complete
human packet, human audit status, and explicit holds. Missing prerequisites,
source gaps, structural uncertainty, or a pending human decision cannot yield
`CERTIFIED`. A context decision remains `unresolved` in the deterministic
ledger even after a separately recorded human audit; an audit never fills an
absent source attachment or changes an assertion's value.

Current A1 inputs use the existing authority ledger's `snapshot_bindings`,
with names qualified by batch, such as `S/slice2:batch` and
`I/slice2:allocation`. `canonical_json: true` hashes the parsed JSON value,
after any existing `json_keys` projection. Legacy bindings retain their old
behavior. Every declared S/V/I/O binding must match current authority; overlay
and suppression snapshots remain separately required. Missing authority holds
the receipt while allowing the private diagnostic packet to be inspected.

The export consumer routes the approved A1 build versions to the version 2
receipt. It requires the same active steward approval, projection scope,
exact card/build, implementation and rules fingerprints, current input and
removal checks, and successful receipt replay. It does not require an embedded
per-card model review or the pilot-only `rules-v1` input layout. Legacy records
retain the complete version 1 path. Neither path admits an unapproved card.

The native original50 adapter binds the original selection and input pins,
the exact 50 card versions and all their assertion/source evidence, and the
complete batch's implementation, parser, rules and input fingerprints. It
requires real author task identities and a freezer identity traced to the
original freeze record. The freezer's model is traced to a retained model
record containing the same identity; the two records may be the same file.
Identity and model spans identify the exact retained text. A task freezer
also binds its full run nonce. Same model family is allowed for the freezer;
the freezer must differ from every card-author task and inspection producer.
The steward authenticates the original records and task/session relationships
before admitting their pins. An author-created provenance proposal is not
historical evidence.

The producer must be a qualified, finished Google task through native AGY.
Authors and freezer tasks need attested identity; they are not required to
qualify as reviewers. The frozen implementation also covers the actual review
task, AGY stream and Sources outcome readers. Rules bind the source register
and model qualification catalogue.
The existing review task loader checks its retained result and full nonce;
the existing AGY parser checks runtime model and terminal stream provenance.
The transcript must equal the runner-retained stream. The result must equal
the task's retained result bytes and parse as `a1-original50-judgments.v1`.
Every selected card needs an exact-version meaning and stress judgment, each
with a nonempty reason, no material findings, and actual completed Sources
calls. Each call binds conversation/step, exact requested word or batch member,
complete captured output, and an exact quoted span. Missing bodies, saved-file
pointers, mismatched models, incomplete runs, wrong versions, empty or
unsupported citations, and reduced coverage refuse. A count or copied pass
string cannot establish inspection. These quoted spans bind evidence; the
qualified inspection and steward admission supply the linguistic judgment.

Existing `approved_reviews` rows must be active and exact-version, with
`original50_inspection`, `original50_authors`, and `original50_freezer`
matching this inspection. They grant no projection scope by themselves.
Every batch card separately needs an admitted `code_first_prerequisites`
mapping containing the exact `frozen`, `complete_data_receipt` and
`mechanics_receipt` bindings. The complete-data adapter carries the existing
accounting `inputs`, `universe_count`, `candidate_entry_count`, and assembler
actor, and calls `word_card_golden_set.complete_data` to replay accounting,
census, clearance and retained prerequisites. Mechanics retains its existing
exact-batch contract and independent accepting actor. Neither prerequisite is
inferred from the original50 inspection or a human audit.

There is no accepted current original50 inspection. Its original freezer model
attestation and actual qualified inspection remain pending with codex-atlas;
missing evidence yields `HELD`. Private refusal details remain in the receipt,
while public summaries expose only hold codes. Genuine legacy artifacts retain
their complete version 1 evaluation path.

## Post-A1 range contract, version 3

A `word-card-certification-spec.v3` covers one frozen `word-card-range.v1`
build. The evaluator calls `word_card_assembly.build_range` with the pinned
inputs and the current permissions register. Its result binds the complete
cards, assertion receipts, unit holds, ledger, and takedown report. The batch
accounts for every selected unit. A held unit has no exportable card.

| Field | Binding |
| --- | --- |
| `batch` | Stable steward-assigned range name for looking up current snapshots. |
| `range` | Exact-byte references to JSON `selection`, `registry`, `sources`, and `suppressions`. |
| `assembly_sha256` | `digest` of the complete delivered range assembly, including its `cards`, `receipts`, `report`, `takedown`, and `ledger` values. Key cards by card ID. |
| `frozen` | The replay implementation and rules fingerprints. Compute `inputs_sha256` as `digest` of an object with `batch`, `author`, `assembly` (the assembly digest), `range` (each reference name and its SHA-256), and `removal_snapshots`. |
| `author` | The actor and family of the range author, authenticated by the steward. |
| `original50_receipt` | A replayable, certified A1 selection receipt (version 4, § A1 selection contract, version 4). It retains the held-out membership, versions, and independent Sources evidence. The field name is historical. |
| `complete_data_receipt` | Existing `a1-complete-data-replay.v1` evidence. The evaluator replays complete-data accounting and clearance. |
| `mechanics_receipt` | Existing independent mechanics receipt binding the exact frozen range and `digest(cards)` in sorted card ID order. |
| `removal_snapshots` | Current canonical overlay and suppression digests. The replay applies the supplied suppression selectors and requires a current empty overlay (`{"entries":[]}`) because the range assembler has no overlay input. |
| `audit_selection` | Null for a census, or the steward's `frozen_at`, `seed`, and `seed_issued_at` for the existing sampled audit. The seed must follow the freeze. |
| `human_audit` | A human submission referencing the exact private packet with `packet_sha256`, `reviewer_record`, and `decisions`. The usual per-sample `card_id`, `verdict`, `field`, and `reason` fields apply. |

Use the existing ledger's `snapshot_bindings` for the canonical capture
(`S/range:<batch>:capture`), registry (`I/range:<batch>:registry`), selection
(`O/range:<batch>:selection`), overlay (`O/overlay`), and suppression
(`O/suppressions`) digests. Any missing or changed authority holds the receipt.
A material human rejection holds the entire batch for review of the affected
stratum. The private packet includes exact assertions, captures, and recorded
unit holds for inspection.

The steward admits the four prerequisite references and exact `frozen` mapping
in a single `approved_batches` entry keyed by the assembler's `build_id`.
The entry contains `status`, `record`, `lane`, `prerequisites`, `approved_for`,
and `certification_receipt`. Use an empty projection list and a null receipt
while preparing the batch. After successful replay, the steward may record the
receipt reference and approved projections (`site` or `dataset`). A withdrawn
entry blocks the entire range.

Export requires a current active approval for the requested projection and
replays its pinned version 3 receipt. Each exported card must match the digest
at `receipt["cards"][card_id]`, including its build and content. The loader
reuses the replay once per acceptance or export run. The ledger contains no
per-card approval rows for the range. A1 selection cards use a version 4
batch entry and replay its version 4 receipt the same way. Slice-cohort A1
cards (`a1-slice2-v1`…`a1-slice6-v1`) have no export route since version 2 was
deleted. The legacy pilot still uses version 1.

## Code-first replay fingerprint

Versions 2, 3 and 4 hash the checkout and installed machinery files imported in
a fresh interpreter by the replay, native evidence readers, and acceptance
entry points. Read `replay_implementation` and `rules` from
`CertificationAuthority()` in the same checkout and runtime as the replay.
The existing relative-path hash format also binds
`.python-version`, `uv.lock`, and the VESUM runtime lock. The rules hash
binds schemas, policies, and the permissions register. A changed shared parser
invalidates the frozen fingerprint. The version 4 replay also loads the A1
builder's lazy modules (`a1_card_projection`, `a1_card_examples`,
`scripts.rag.source_query`, `scripts.rag.word_identity`), so the closure names
them as entry points. A real replay on 2026-12-03 loaded no other checkout
module outside the closure. Reissue older version 2 pins after a fresh replay
under this fingerprint. Version 1 retains its original dependency inventory.

## Certification command

Use the same command for a frozen A1 selection specification (version 4) or a
frozen range specification (version 3). It refuses version 2.

```bash
.venv/bin/python -m scripts.atlas.word_card_certification \
  --spec "$STEWARD_ROOT/a1/spec.json" --spec-sha256 <steward pin> \
  --output "$STEWARD_ROOT/a1/receipt.json"
```

The spec and every file it references live in a host-only directory outside
all repository checkouts. The command accepts no evaluation, status or approval
input. It writes the receipt to `--output` and prints
`word-card-certification-summary.v4` for the A1 selection or
`word-card-certification-summary.v3` for a range. Both report status, hold
codes, counts, and the receipt digest. It writes no ledger rows, approvals, cards or
registry files. A `CERTIFIED` receipt still needs steward admission before any
export.

The command refuses with exit code 2, and writes nothing, in these cases. The
output checks run in table order, and the first one that fails is reported:

| Condition | Message (`CERTIFICATION_REFUSED: …` on stderr) |
| --- | --- |
| `--output` names a directory or nothing (`.`, `..`, empty) | `Receipt output must name a file` |
| Spec bytes differ from the pin | `Artifact digest mismatch` |
| Version 1 spec, or a field outside the selected schema, such as a caller-supplied `status` | `Invalid code-first certification specification at <JSON path>: <schema error>` |
| Output, or its directory, inside the running checkout, even in an ignored tree | `Receipt output must be outside the repository: …` |
| Output directory inside any other Git checkout, registered or not, including the primary checkout and sibling worktrees | `Receipt output must be outside every Git checkout: …` |
| Output in the primary checkout or another registered worktree, if the checks above missed it (existing host-only guard) | `Output must not be written into the primary checkout or another worktree` |
| Output not in the spec's directory | `Receipt output must be in the spec's directory: …` |
| Output would replace the spec or referenced evidence | `Receipt output must not replace the specification or referenced evidence` |
| `frozen` implementation or rules fingerprint is stale | `frozen.<field> does not match the current <implementation or rules> fingerprint <current value>` |
| A required A1 or range input is absent or differs from its pin | `missing non-nullable input <field>` or `non-nullable input <field> does not match its pinned sha256` |
| `frozen.inputs_sha256` differs from the computed digest | `Frozen code-first artifact changed` or `Frozen range artifact changed` |
| A symlink loop in the output, spec or a referenced path | `symlink loop in a path` |

The command checks fingerprints and input files before the batch replay and
reports every failure in one run. An unrecognised argument, including
`--evaluation`, is an argparse usage error with exit code 2. The output's
directory is resolved once. Every check, the staging file and the final rename
use that resolved directory. The receipt is first written to a fresh,
exclusively created hidden file there. It is renamed to `--output` only after
`certification_summary` has replayed it. A failed replay removes only that
staging file. If the removal itself fails, the command still exits 2 and says
that a hidden `.pending` file was left. Exit code 3 means a `HELD` receipt was
written. Exit code 0 means a `CERTIFIED` receipt was written. Exit code 1 is
Python's code for an uncaught exception and never means a receipt exists.

**Measured on 2026-11-29 (version 2, now retired).** On this host, a slice2–slice6 spec that points at
the documented `batch_state/a1*/` locations exits with code 2. It names all
twelve non-nullable inputs as missing: `batches[slice2…slice6].assembly`,
`batches[slice2…slice6].sources`, `original50_selection` and
`original50_input`. No `HELD` receipt can exist until those files are
located and match their pins. After that, the expected holds are the ones
listed in [`a1-certification-path.md`](a1-certification-path.md) § The
certification step. They have not been measured yet.

## Human residual audit and existing ledger

The project owner's AC6 amendment is recorded in
[#12658 comment 6608795153](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/12658#issuecomment-6608795153).
The reviewer of record is the human project owner. No model review or optional
model pre-check is launched by this tooling.

The changed-card cap is 10,000 under one frozen fingerprint. Through 299
judgment cards, the packet includes every judgment card. Above that threshold,
`select_cards` requires a steward-held seed issued after the freeze and draws
299 uniformly without replacement, then adds up to 12 per present judgment
class. Class extras do not increase the random denominator. The A1 slice
batch readers keep their fixed populations. Version 4 admits one new cohort,
the A1 selection build. Its 279 cards are below the threshold, so it is a
census.

**Operator policy change for the A1 batch (2026-12-03, #13639).** The owner
no longer reviews the census. An automated full review by two independent
seats covers the whole population (§ A1 selection contract, version 4,
prerequisite rules), and the owner reviews a uniform sample of at least 30
of those cards, drawn with a steward seed issued after both review receipts
are pinned, plus cards until each judgment field present appears at least
twice. An owner reject holds the batch, as above. This draw is not the
sampler described above, which returns a census at 299 cards or fewer and
ignores the seed. #13650 implements this draw for version 4; version 3
keeps the census and the 299 draw above.

The private packet preserves original50 as a separate obligation, including
overlapping cards. Original versions are never replaced by current versions.
Version differences and missing captured bodies remain visibly unresolved.
Each judgment includes the exact card/version, assertion, canonical source,
facet/role, complete source context, highlighted receipt span, snapshot and
evidence hashes. The standalone HTML contains all retained evidence and uses
no external assets or tool lookups. It does not truncate source context.

The HTML exports a pending human decision proposal. Each selected card needs
acceptance with an inspection reason, or rejection naming the field and
reason. `decision_records` validates coverage and hashes and prepares rows for
the existing review ledger's `approved_reviews` list. It writes no live
authority. Those rows have `lane: human`, an actual reviewer record,
`approved_for: []`, and a `human_audit` object binding packet digest, batch
fingerprint, exact card version, assertion scope, evidence hash, and decision.
They supply no site or dataset approval. The steward authenticates and admits
the real human decision through the existing ledger workflow. An author
proposal or self-declared human identity is never admission.

Phase5 reads only steward-admitted rows from the existing authority ledger.
Pending, missing, stale, withdrawn, or incomplete decisions hold the batch.
Any recorded material rejection holds the entire fingerprint, even if other
cards pass. Resolution requires investigation of the complete affected stratum
and corrected evidence under a new fingerprint and review. No automatic retry
or model fallback occurs. Original50 inspection and its existing completion
criteria remain independently required.

`word_card_human_audit --help` describes private rendering and proposal
validation. Its output paths obey the existing host-only write guard. Public
reporting uses `certification_summary`, which excludes card IDs, source bodies,
receipt paths, and human inspection narratives. Freshness, withdrawals, export
approvals, publication, and deployment remain separate gates.

## Legacy authority and prerequisite contracts

The independent steward supplies the specification and evaluation SHA-256 pins
through the existing control channel. The assembler or code author cannot
appoint itself as evaluator or manufacture its own trusted pins. As with the
[Phase 4 contract](golden-set-spec.md), hashes prove retained byte bindings.
The steward authenticates qualifications, family identities, source authority,
chronology, and the semantic adequacy of inspection evidence before admitting
pins. This module is not a signature service or an OS isolation boundary.

The gate uses Phase 4 `verify`, including replay of source accounting, every
complete-data prerequisite, the exact sealed membership and answers, and
independent custody evidence. A copied `COMPLETE_DATA_APPROVED` or
`VERIFIED_RECEIPTS` string cannot replace this replay. Changed transitive
captures and source indexes invalidate the evidence even if a top-level receipt
remains unchanged. The gold custody build fingerprint must equal the frozen
implementation fingerprint.

`evaluate_certification(spec_path, spec_sha256, evaluation_path,
evaluation_sha256)` returns a deterministic receipt or raises on inadmissible
evidence. A semantically failed evaluation returns `status: FAILED` with its
findings. Invalid prerequisites, reduced coverage, and malformed submissions
raise instead of producing a certification. The function has no network or
provider calls and never authors Ukrainian.

All JSON inputs use the Phase 4 strict reader and closed schemas. References
contain exactly `path` and `sha256`; SHA-256 hashes use lowercase hexadecimal.
Relative references resolve against the containing specification, mechanics
receipt, or evaluation. Receipt references in the authority ledger resolve
against the ledger's directory. Input file digests cover exact bytes.
`digest(value)` covers sorted, compact UTF-8 JSON without a trailing newline.
It rejects nonfinite numbers. Unknown fields, duplicate keys, invalid Unicode,
missing evidence, and booleans used as counts cannot establish certification.

## Frozen certification specification, AC-01

`word-card-certification-spec.v1` has the following required fields.

| Field | Meaning |
| --- | --- |
| `gold_spec` | Pinned Phase 4 specification reference. |
| `gold_seal` | Reference to the sealed bundle's `seal.json`. |
| `isolation` | Pinned independently verified Phase 4 custody adapter. |
| `complete_data_receipt` | The same receipt digest used by the Phase 4 specification. |
| `mechanics_receipt` | Independent accepted-mechanics adapter described below. |
| `frozen` | `implementation_sha256`, `rules_sha256`, and `inputs_sha256`. |
| `author` | Implementation author `id` and `family`. |
| `evaluators` | At least two qualified evaluators with distinct IDs spanning at least two families outside both the implementation author's and assembler's families. Each has `id`, `family`, and a retained `qualification` reference. |
| `projections` | A mapping for all six facets. Each entry contains `gold_field` and `card_pointer`. Gold fields and card pointers are distinct. |
| `cases` | Ordered `case_id` and `card` references, matching every sealed case exactly. Card IDs are unique. |
| `controls` | Frozen planted-control inventory, described below. |

The freeze precedes evaluator inspection. The language evaluation binds its
`spec_sha256` to these exact bytes. Any specification change requires a new
pinned evaluation. The denominator is every sealed case, every declared
failure stratum, all six facets per case, and every appointed evaluator.
Controls have separate class denominators. Controls never increase the number
of genuine gold cases or compensate for a failed ordinary case.

`frozen_artifact(authority, cards)` recomputes the implementation and rules
fingerprints using repository-relative names for checkout files and stable
`lu_machinery/` package-relative names for installed machinery dependencies. The
implementation inventory includes parsers, extraction and export helpers, the
certification evaluator, and the VESUM lock. Rules include word-card schemas,
identity, export invariants, the acceptance-path census, and the Phase 4 and
Phase 5 specifications. Input hashes bind the complete `build.inputs` mapping
by card ID. Every declared S, V, I, and O snapshot must match current authority;
VESUM, overlay, suppressions, rules, normaliser, and register are mandatory.

`word-card-mechanics-acceptance.v1` contains `status: MECHANICS_ACCEPTED`,
`frozen`, `cards_sha256`, `accepted_by`, and nonempty retained `evidence`
references. `cards_sha256` is `digest(cards)` in frozen case order.
The accepting actor differs in ID and family from the author and assembler.
The frozen hashes must match the certification specification exactly.
The adapter references the accepted mechanics artifacts and independent
acceptance evidence. The existing #9402 `mechanics_only_uncertified` batch
receipt alone is insufficient. This module consumes the adapter; it does not
create independent acceptance or claim an existing producer emits it.

## Language evaluation, AC-02

The semantic facets are `identity`, `sense_binding`, `stress`,
`source_fidelity`, `citation_validity`, and `abstention`. Each evaluator inspects
the complete exact card and authenticated source evidence. The inspection
covers identity attachment and homonyms, sense scope, stress authority,
qualifiers and labels, claim-to-span bindings, citations, and appropriate
abstention. Evaluators follow the project's facet-specific Ukrainian source
rules. Literal equality alone does not establish linguistic correctness.

`projections` maps each facet to a sealed expectation and a JSON pointer in the
actual card. The field must exist in each sealed answer. A value expectation
requires exact canonical equality with its source-backed value. Conflict and
abstention expectations require a null projected value. The harness performs
no translation, normalization, paraphrase, or display transformation.
Pointers can target retained raw assertions while evaluators inspect display
transformations against frozen rules. Display transformations preserve the
cited source values, qualifiers, labels, and span bindings. Changing a
transformation changes its implementation or rules fingerprint and invalidates
certification. Gold membership and answers remain outside assembler inputs.

`word-card-language-evaluation.v1` contains `spec_sha256` and `reports`.
Each report contains the appointed `evaluator_id` and an `items` array covering
every case and control exactly once. Each item has:

- `item_id`, the frozen case or control ID.
- `card_sha256`, computed with `digest` over the complete card.
- `inspected_complete_card: true`.
- `scores`, exactly one entry for each of the six facets.

Each score contains `facet`, `verdict` equal to `pass` or `fail`, a nonblank
`reason`, `source_claims_sha256`, and `findings`. The source digest binds the
complete sealed expectation, including claims, source-unit links, literal span
pointers, scope, rationale, and adjudicator votes. Phase 4 rechecks the actual
source values. The evaluator's reason remains retained inspection evidence;
the harness cannot infer expertise or honest inspection from that string.

Each finding contains `code`, `owner`, `dependency`, and an `evidence`
reference. Codes are `invented_ukrainian`, `wrong_identity`, and `material`.
Every finding blocks its facet. A failed score requires a named source-gap or
repair owner and a concrete dependency. A pass with a finding is invalid.
Resolution requires new evidence and a new pinned evaluation; copied
"resolved" labels cannot clear findings. Any failed ordinary facet fails the
entire certification. Scores never average away a wrong identity or invention.

## Planted semantic controls, AC-03

Every control contains `control_id`, `case_id`, `class`, and a `card` reference.
Control IDs are distinct from case IDs and from each other. Each control uses
the same card ID as its base case and changes exactly one frozen projection.
The remaining card content is identical. Each class appears at least once:

| Class | Required failed facet |
| --- | --- |
| `wrong-homonym` | `identity` |
| `wrong-stress` | `stress` |
| `unsupported-definition` | `source_fidelity` |

Every evaluator must explicitly fail each control's target facet and retain
an owned finding. An evaluator who passes a wrong value fails the control even
when the literal comparator independently detects it. Untargeted failures
remain material findings. Missing classes, unchanged controls, foreign card
identities, or changes outside the target projection refuse evaluation.
The steward independently verifies that the planted substitutions actually
exercise their declared semantic classes. Arbitrary string changes in tests
prove harness discrimination only, never real homonym or stress detection.

## Exact-artifact receipt and export, AC-04

`word-card-certification-receipt.v1` contains `status`, pinned `spec` and
`evaluation` references, `frozen`, `gold_seal_sha256`, `case_count`, `strata`,
`evaluators`, per-facet `scores`, per-class `controls`, `findings`, and `cards`.
The `cards` mapping binds each card ID to the digest of its entire JSON object,
including review metadata and build inputs. A card outside the evaluated set
cannot borrow another card's certification. This is not a universe-wide claim.

A trusted review-ledger entry still needs its existing active review, version,
build, scope, implementation, and rules bindings. It now also requires
`certification_receipt`, a pinned reference to the exact-artifact receipt.
Legacy approvals without this reference fail closed. Synthetic export fixtures
must provide the same Phase 5 evidence interface.

`verify_certification_receipt(ref, base)` hashes the receipt, reruns evaluation
against its pinned inputs and current implementation, rules, sources and
custody evidence, and compares the entire receipt with the replay. Only an
identical `CERTIFIED` receipt passes. An edited status, stale report, modified
card, source, parser, rules, qualification, or transitive evidence invalidates
certification. Restoring a historical authority repository is outside this
module's trust boundary; no rollback is authorized here.

`load_certified_card_for_export` requires this replay before returning a card.
The existing shared boundary propagates the refusal to acceptance, dataset
export, package publication, hydration, and runtime projections. It retains
separate site and dataset approvals. Receipt results are cached within one
`certification_run`, then discarded. Each separate export or reimport reads
current evidence again. The module never lifts the review or release gates.

## Results, publication, and residuals, AC-05

The returned private receipt preserves independent evaluator identities,
qualification references, case and failure-stratum denominators, six separate
pass counts and denominators, three control detection counts and denominators,
and owned findings. The original pinned evaluation retains every score,
inspection reason, and evidence reference. Both remain available for audit.

The steward retains exact receipt bytes and records their SHA-256 in the
trusted review ledger only after independent acceptance. Full receipts contain
private paths and protected case IDs. They must remain in protected custody,
not a public issue, PR, or tracked test artifact. Public evaluation reporting
uses aggregate scores, control results, finding counts and classes, and the
exact private receipt's digest. No Ukrainian source text, gold membership,
answers, private paths, or inspection narratives belong in that report.
`certification_summary(ref, base)` replays either a passed or failed receipt and
returns only aggregate scores, control results, evaluator and case counts,
finding counts and codes, and the pinned receipt digest. It writes nothing.

A failed report remains failed until its owners repair every material finding
and independent evaluators inspect the new artifact. Certification, programme
completion, public release, and the later held-out product evaluation remain
separate dispositions. Missing real receipts or qualified evaluation is a
residual owned by the accountable open-model-data driver, never a synthetic
passing result.

## Verification

The dedicated test suite uses source-free fixtures and deliberate falsifiers.
It exercises prerequisite replay, evaluator independence, all six facet gates,
planted controls, source and implementation drift, receipt replay, and export
refusal. It also checks that a valid synthetic receipt can pass the boundary.

```bash
.venv/bin/python -m pytest -q tests/test_word_card_certification.py
.venv/bin/python -m pytest -q tests/test_word_card_golden_set.py
.venv/bin/python -m pytest -q tests/test_word_card_foundation.py
```

Tests importing the changed shared certification helper also require affected
boundary checks. Test success does not populate the authority ledger or close
real certification criteria.
