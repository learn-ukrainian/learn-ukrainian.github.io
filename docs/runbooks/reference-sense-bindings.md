---
lifecycle: active
---

# Reference sense bindings

This procedure implements #9582 AC-04 and the approved #9546 design, with the
operator's order for A1 glosses (#9543, 2026-10-03) and the owner's decision of
2026-11-30 (#13515): the Oho! A1 book is the owner's purchased copy, so a binding
records the book meaning it uses, with its page locator and credit, and the
check compares it with the extracted meanings directly. A learner gets one plain
meaning, chosen in this order (`sources.select_gloss`):

1. the request's `meaning` (the lesson's sense, checked against ULIF/VESUM
   before it is written; an open-dictionary candidate spelled the same is
   cited, otherwise the meaning itself is the gloss with source
   `request_meaning`), then the candidate a request note's lead clause names;
2. the open-dictionary row of the pinned ULIF/VESUM entry, when it excludes
   other rows;
3. Anna Ohoiko's A1 dictionary (`ohoiko_reference` bindings below);
4. the plain first meaning; the cross-family lesson review catches a wrong gloss.

A reviewed (`reviewed.v1`) or exact (`a1_reference_meaning.v1`) binding still
wins outright. An invalid binding still withholds. This runbook does not change
plans, source decisions, or publication eligibility.

## Book meanings extraction

The owner's PDF and the extracted meanings stay outside Git. The meanings live in
the product checkout's data folder: `data/references/ohoiko-oho-a1-meanings.jsonl`
(`sense_bindings.MEANINGS_FILE`; `.gitignore` lists it). `scripts/backup-data.sh`
backs up only the paths on the machinery backup allowlist
(`lu_machinery/config/backup-allowlist.json`), so that file is in the nightly
backup only once the allowlist keeps it; check the allowlist rather than
assuming. The extractor refuses
to write inside any checkout, so extract into a temporary directory, prove the
result there, then copy it into place:

```bash
OUT="$(mktemp -d)"
.venv/bin/python -m scripts.ingest.build_ohoiko_a1_reference \
  --pdf BOOK_PDF --inventory registry/lexicon/source-inventory/ohoiko-oho-a1-reference.yaml \
  --private-meanings "$OUT/meanings.jsonl"
.venv/bin/python -m scripts.ingest.prove_ohoiko_a1_reference \
  --pdf BOOK_PDF --inventory registry/lexicon/source-inventory/ohoiko-oho-a1-reference.yaml \
  --meanings "$OUT/meanings.jsonl"
install -m 0644 "$OUT/meanings.jsonl" PRODUCT_CHECKOUT/data/references/ohoiko-oho-a1-meanings.jsonl
```

Each line uses a public page locator followed by `#N`, the one-based
row position across the inventory's sources/headwords. This distinguishes
entries sharing a page. Never alter inventory ordering independently of the
extraction and bindings. The extractor accounts for every physical line,
including continuation lines and shared meanings on multi-entry lines. The
proof uses raw character masks and physical columns independently of the
extractor, and reports counts and mismatch locators only.

Every command below reads that file from the current checkout, else from the
main checkout, so dispatch worktrees need no copy; `--reference-meanings PATH`
overrides it.

## Exact selection and committed shape

```bash
.venv/bin/python -m scripts.curriculum.evidence sense-select a1
.venv/bin/python -m scripts.curriculum.evidence sense-select a1 --write
```

The first command only measures; diagnostics contain W-ids, the match kind,
locators and reason codes. The second writes `_sense_bindings.yaml` and
its integrity lock in the level evidence directory. Schema:
`schemas/evidence-sense-bindings-v1.schema.json`.

`sense-select` writes `ohoiko_reference` bindings. A word is a member when an
entry's printed label (stress marks and terminal punctuation removed) and the
public inventory headword both equal its lemma, with a compatible POS (her noun,
verb and adjective labels must equal the word's; adverb and unlabelled entries
cover the closed classes). Her meanings, compared as `reference_sense_v1`
normalises, choose the English: the first open-dictionary learner candidate
(inside the ULIF-pinned row when ULIF decides the homonym) equal to one of them
is the gloss (`match: dictionary`). If none equals and ULIF pinned no row, her
first meaning's head is the gloss when it passes `is_learner_gloss`
(`match: book`; verbs take `to`). The binding records where the English comes
from: her page `locator`, her `meaning` at that locator exactly as extracted,
and `credit` (author and title from the `owned-oho-a1-workbook` record of
`registry/sources/owned-rights.yaml`). The store records
`gloss_basis: {method: ohoiko_reference, binding, locator}`. A dictionary match
the rows no longer contain, a book gloss under a ULIF pin, or a locator outside
the lemma's printed entries is `reference_binding_invalid`. A request meaning or
named note lead precedes the binding and then no basis is recorded.

`sense-select` no longer writes `a1_reference_meaning.v1`; the builder and
verifiers still read an existing binding of that method exactly as below.
`a1_reference_meaning.v1` uses `reference_sense_v1` and the existing parser.
`span_index` enumerates `_sense_spans` over `_sub_senses`, across the row's
translation list in source order, **before** learner filtering. `atom_index`
identifies an atom within that parser span, before learner filtering. `span` is
the matched atom's exact source spelling, excluding surrounding whitespace,
notes and separators. The verifier re-derives both indices and text from the
hash-bound row; missing or stale indices produce `reference_binding_invalid`.
Normalisation is NFC, casefold, collapsed whitespace and terminal punctuation,
with leading `to` removed only for verbs. Display preserves source spelling.

Classification happens on the complete translation group **before** either the
existing parser or atom splitting can discard annotations. Closed constants in
`scripts/curriculum/evidence/reference_sense_v1.py` and the shared
`sources.REGISTER_LABELS` constant document every admitted label:

- `GRAMMATICAL_ANNOTATIONS`: grammatical labels, including possessive,
  countability, reflexive, proper noun and explicit `+ CASE` notes. Ignored
  wherever they appear.
- `RESTRICTING_LABELS`: register, time, attitude, region/country, figurative use,
  paganism and short/long scale. Exact aliases have one canonical label.
- `TOPIC_LABELS`: domains, including sports, medicine, music, furniture,
  anatomy/anatomical and mechanics/mechanical. These restrict selection.
  A leading `label:` prefix is a topic label and restricts the complete group;
  an unknown prefix remains unselectable and can only compete for ambiguity.
  `ukraine`, `us` and `uk` restrict only as whole edge or nested parenthetical
  labels; they do not restrict when mentioned inside a definition.

A trailing parenthetical with no recognised label is a definition (including
Latin taxonomic names). It is kept in the source sense signature and candidate
list, but is neither matched nor displayed. Recognised labels inside a trailing
or nested definition still restrict the whole group, subject to the region rule
above. A binding certifies the **displayed atom**, not equivalence of trailing
definitions; those definitions are not compared with the reference meaning.
Every restricting/domain
label must equal the reference's label set; a topic-labelled sense cannot match
a bare reference head for selection. However, an atom with additional topic
labels (including a leading `label:` prefix) competes with a selectable atom
matching the same reference head. If their source sense signatures differ,
the result is `reference_ambiguous` and goes to the reviewed remainder.
Register/restricting label mismatches continue to exclude a sense entirely.
Leading unknown parenthetical labels, partly recognised label lists
and uncertain internal scope are withheld. Unknown labels and uncertain scope
are counted as excluded **parser spans per reference-selection attempt**; a
record with multiple inventory entries can evaluate a row more than once.

After classification, top-level `,`, `;` and `/` delimit atoms. Each inherits its
group's labels and definition. A complete atom must match exactly, with no fuzzy,
substring, stemming, synonym or model selection. **Multi-head references are
never accepted under v1:** the source sense signature includes the atom, so
distinct heads cannot share it. They remain a documented limitation and go to
the reviewed remainder. Candidates with identical displayed atom text
and labels collapse to the lowest row id, then span/atom index, even when their
definitions differ; different visible text or labels is ambiguous. Lemma, POS
and homonym compatibility bind before selection. A matcher result without an
exact match (`reference_no_match`, `reference_ambiguous`, `reference_multi_head`,
`reference_kaikki_only`) writes no binding, so the member takes the plain first
meaning.

## Reviewed remainder

Use the supported `lexical` manifest kind. Export only public dictionary
candidates into the module's state directory in the dispatch worktree:

```bash
.venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-001 --candidates \
  > curriculum/l2-uk-en/evidence/a1/_state/MODULE/lexical-W-001.candidates.json
sha256sum curriculum/l2-uk-en/evidence/a1/_state/MODULE/lexical-W-001.candidates.json
```

The export contains `word`, `lemma`, `pos`, `candidates_sha256` and the complete
`candidates` list. Pin its printed SHA-256 in this manifest, replacing `MODULE`
with the module slug and `CANDIDATE_FILE_SHA256` with that hash:

```yaml
lexical_schema: 1
kind: lexical
level: a1
slug: MODULE
word: W-001
inputs:
  candidates:
    path: curriculum/l2-uk-en/evidence/a1/_state/MODULE/lexical-W-001.candidates.json
    sha256: CANDIDATE_FILE_SHA256
```

Save it as `lexical-W-001.manifest.yaml` beside the export. The candidate file
must be committed at the dispatch head, as for every bound review input. Choose the cross-family Ukrainian
seat under the `review-loop` Ukrainian profile; an OpenAI author uses the
eligible Google seat. Set `REVIEW_AGENT` and `REVIEW_MODEL` to that seat's
catalogued harness and model, and `AUTHOR_MODEL` to the concrete author model.
Use new `REVIEW_ID`, `ATTEMPT_ID` and `REVIEW_TASK` tokens for each attempt.
The exact render and dispatch commands are:

```bash
.venv/bin/python -m scripts.review.prompts.render \
  curriculum/l2-uk-en/evidence/a1/_state/MODULE/lexical-W-001.manifest.yaml \
  --output lexical-prompt.md --review-id "$REVIEW_ID" --attempt-id "$ATTEMPT_ID" \
  --review-access isolated
.venv/bin/python scripts/dispatch.py dispatch \
  --agent "$REVIEW_AGENT" --model "$REVIEW_MODEL" --effort high \
  --mode read-only --worktree --task-id "$REVIEW_TASK" \
  --prompt-file lexical-prompt.md --pinned-head "$(git rev-parse HEAD)" \
  --review-profile ukrainian --review-author-model "$AUTHOR_MODEL" \
  --review-id "$REVIEW_ID" --attempt-id "$ATTEMPT_ID" \
  --review-attempt curriculum/l2-uk-en/evidence/a1/_state/MODULE/lexical-W-001.manifest.yaml \
  --review-access isolated
.venv/bin/python scripts/dispatch.py wait "$REVIEW_TASK" --run-nonce "$REVIEW_NONCE" --timeout 1800
```

Use the run nonce returned by dispatch as `REVIEW_NONCE`. Do not pass an output
schema, `--branch`, `--pr` or `--require-review-verdict`. The bound path admits
only the exact server-rendered prompt and provisions the attempt's Sources
ledger. Its bare JSON result goes directly to `sense-bind`, rather than the
plan/lesson return recorder. Use the approved subject's coordinates:

```bash
.venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-001 --candidates
.venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-001 \
  --row-id 1 --span-index 0 --atom-index 0 --review-task REVIEW_TASK --author-model gpt-6.2-sol
```

The dispatch's result is a JSON object with `verdict: APPROVE` and `subject`:
`word`, `candidates_sha256`, `table`, `id`, `row_sha256`, `span_index`,
`atom_index`, `span`, `labels` and `definitions`.
The subject must exactly equal the selected candidate plus W-id and list digest.
The terminal task record must be `done`, profile `ukrainian`, have a recorded
review attempt and a digest-matching result. The attempt's sources ledger must
verify and contain successful `verify_words`, `query_cefr_level`, and
`check_russian_shadow` calls for this lemma. The binding CLI derives
model, family, harness, author identity and date from that record; it accepts no reviewer identity
flags or free-text gloss. Changed candidates, failed/incomplete dispatches,
unrelated subjects and non-approving verdicts are refused.
`review_subject_stale_or_unapproved` identifies a wrong subject;
`review_sources_unproven` identifies missing, corrupt or unrelated ledger evidence;
`review_prompt_unproven` identifies an absent lexical admission contract, changed
manifest or non-exact saved prompt. Keep the manifest, pinned export, saved prompt
and task evidence available until the binding is written. None of these steps
changes publication eligibility.

## Verification

After committing the bindings:

```bash
.venv/bin/python -m scripts.curriculum.evidence sense-select a1 --check
.venv/bin/python -m scripts.curriculum.evidence pack-verify a1 MODULE --strict
```

`sense-select --check` reselects every book and formula binding from the
meanings file and fails with `reference_binding_reselection_failed` (or
`formula_binding_reselection_failed`) unless the committed bindings equal the
result; reviewed bindings are re-derived from their review dispatch.

CI verifies public row hashes, parser/atom positions, exact atom text, learner
bounds, inventory locators and credit, without the meanings file or the review
task store. It reports the book meaning **and reviewed-binding provenance** of
each cited gloss as **unverifiable in CI (book meanings file or review dispatch
required)**, with `W-NNN:book_meaning` or `W-NNN:review_provenance` under
`not_checked`. That warning is not a pass. Where the meanings file is present,
`pack-verify` re-derives each cited book-backed binding from the book, exactly
as `sense-select --write` would write it (the lemma's book entries and
`book_choice` for `ohoiko_reference`, the formula selection for a formula the
book chose, the exact matcher for a legacy `a1_reference_meaning.v1`). An equal
binding is checked. Any difference in meaning, locator, gloss, match or span,
or a file that does not cover the inventory exactly once, fails with
`sense_proof_invalid`. A wrong Ohoiko gloss therefore cannot pass there, even
beside the right meaning. Builder, word-store verifier and
pack gloss gate use bindings first. Rendering and immersion counting both
consume the selected `gloss_en`, never `sense_gloss`.

To refresh after a new extraction: replace the meanings file, run
`sense-select a1 --write`, review the binding diff, commit it, then run the
verification above.

## Formula records

A formula is a printed fixed chunk (`kind: formula`, `text`, ordered lexical
`parts`, optional declared `aliases`). Each original Cyrillic token must be an
attested form of its pinned lexical part; formulas cannot nest or introduce
parts into learner state. Only `! . ? …` are permitted as terminal punctuation.
The printed text is preserved. Aliases enumerate exact dictionary headwords;
they are VESUM-attested alternative spellings, never evidence of sense.

`formula_row.v1` pins the definition digest, complete candidate digest and exact
open-dictionary row/span/atom. Formula selection needs no per-item review
receipt. Ukrainian source meaning guides selection; the bilingual row supplies
the displayed English atom. A cross-family lesson review checks applicability.
Selection tries, in order, a normalized match to the A1 book's
meaning, a match to the request's meaning in `note`, and the first eligible
candidate atom in source order. No candidate row leaves `formula_binding_missing`;
malformed definitions and stale coordinates fail with typed integrity reasons.
No part glosses are composed. A formula takes only its own binding, so the
lexical order above never applies to it; its record carries
`gloss_basis: {method: formula_row.v1, binding}`.

Supply `build-words --reference-meanings data/references/ohoiko-oho-a1-meanings.jsonl`
for book selection. Without it, request notes and open-source order remain
available. A book-selected formula binding records the inventory, locator,
book meaning and credit alongside the open dictionary atom. `--dry-run`
measures without writing a store or bindings.

`sense-select --write` also selects formulas and preserves existing valid
formula entries without changing their bytes. `--check` verifies their public
formula path separately from lexical reviewed receipts, and reselects
book-chosen formulas from the meanings file. The lexical reviewed remainder keeps its dispatch and
sources-ledger contract.

`sense-bind --candidates` displays every eligible formula candidate with full
coordinates and definition/candidate digests. An explicit formula choice accepts
only printed candidate coordinates, without `--review-task` or free text:

```bash
.venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-001 --candidates
.venv/bin/python -m scripts.curriculum.evidence sense-bind a1 --word W-001 \
  --row-id 1 --span-index 0 --atom-index 0
```

Rebuilding removes stale formula glosses; a citing pack fails with
`formula_binding_invalid`. Public CI verifies formula definition, candidate
list, row hash, exact atom eligibility and store agreement. A book-chosen
formula keeps the book-meaning notice in CI and is compared on the host like a
lexical book binding. Formula bindings have no reviewer-provenance warning. Rendering, Словник and immersion
counting all consume the same printed text and selected gloss.
