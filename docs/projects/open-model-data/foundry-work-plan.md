# Ukrainian Data Foundry work plan

The first deliverable is a **private review package** that another reader can rebuild and check against the sources.
This page orders the work for [#15273](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/15273)
under [the approved plan](PLAN.md), [the private review build](REVIEW_BUILD.md) and
[the word-card data plan](WORD_CARDS_DATA_PLAN.md). It changes none of their acceptance criteria.
A successful rebuild establishes reproducibility. A claim about model improvement requires a separate evaluation.

## 1. Check what the tests measure and keep them separate

**Can we certify the tests? Not yet.** Three questions need separate evidence. Does each answer fit its question?
Can any part of the test reach a learning file? Does the scorer reward the right behaviour?
Keep a result for each question on each test version. Earlier public benchmarks can exercise the software.
Their presence in an exclusion list cannot certify the new tests.

### Check the portable tool

Start with the [portable command](../../../scripts/projects/open_model_data/foundry_cli.py) and the
[exporter](../../../scripts/projects/open_model_data/model_view_exporter.py). The input-order repair in #15336
covers one route. Use #15275 to check the following cases.

- Put the learning record first, then repeat with the evaluation record first. Try an exact copy, a copy that
  matches after normalizing case or whitespace, a near copy and a record with corrections.
- Keep the evaluation record. Compare the faithful source, modern learning, correction and preference files
  byte for byte with a run containing only the unrelated eligible records. Removing everything must fail.
- Recheck the written files against the same exclusions, including any extra evaluation files supplied at
  preparation. Refuse missing or changed exclusions. Restore a forbidden row and update the file counts and
  hashes in a test fixture. Verification must still reject it.

Run each check separately from a checkout with the tracked examples and evaluation fixtures.

```bash
.venv/bin/python -m pytest -q tests/test_open_model_foundry_cli.py
.venv/bin/python -m pytest -q tests/test_open_model_view_exporter.py
```

For #15278, run the [quickstart](../../runbooks/ukrainian-data-foundry-consumer-quickstart.md) twice in fresh
directories and compare all files. For #15279, test the existing streaming path at 100,000 and 100,001 records,
then on the full inventory. Plant a duplicate and a held-out match across different partitions. Vary order and
partition size, interrupt once and prove that no partial result is accepted. Report time, peak memory and counts
by exclusion reason. Independent runs on small partitions cannot establish global separation.

### Check every component and seal the final tests

An independent evaluation steward owns #9608, including the boundary check from #9602. Builders get the exclusions
they need without access to final answers. Keep a development set for repairs and a separate final set for
each component. Reserve related material together before extraction, including citations used by other components.

| Component | Unit to keep together |
| --- | --- |
| C1 · Human corrections | Whole UA-GEC authors, all their documents, annotations, references and both layers |
| C5 · Spelling | A paragraph of the 2019 spelling rules and its printed examples |
| C6 · Russian-influenced phrases | The same UA-GEC divisions as C1, plus whole source rows for book pairs |
| C9 · Textbooks | Whole books across sections, questions and answers |
| C2 · Forms and stress | A lemma and all its slots and variants |
| C3 · Meanings and relations | A headword sense and its bound relations |
| C4 · Idioms | An idiom, definition and citations |
| C7 · Historical contrasts | A contrast pair and its context |

1. Keep the official UA-GEC test partition intact. Draw development authors from training only. Tag translations
   by source language. Reconcile the keyed exam tasks with the official keys and exclude unkeyed essays. Reserve
   examples of regional, historical and quoted usage where preservation is the correct response.
2. Check each question, locator, source version, answer and acceptable alternative together. Flag repeated or
   templated items, conflicting labels and cases where the scored edit leaves another issue unresolved.
   Record the disposition of every item. Withhold disputed cases and report the resulting coverage.
3. Inject forbidden document IDs, sentences, correction pairs and near copies into each applicable output.
   Test both development and final exclusions across components with sentence hashes and word sequences.
   Check the actual files. A clean control must pass. If a source cannot support both sets, report the gap.
4. Score correct answers, unchanged input, empty answers and malformed responses. Copying should score poorly
   on correction and well on preservation. Check all valid references and report their counts.
5. Freeze the reviewed versions. Keep final content outside the repository, record hashes and log every read.
   Prove the log works. A disclosed final item must be replaced independently before it can count as unseen.

Proceed with a component only when its content, separation and scoring evidence is available.
A word-card selection, a public benchmark and an independently sealed test serve different purposes.

## 2. Check the three direct components, then the books

Use the [review build](../../../scripts/projects/open_model_data/review_build/) for private records. Reconcile the
[source register](../../sources/permissions-register.yaml) with the
[holdings inventory](../../../registry/projects/open_model_data/sources/holdings_manifest.yaml) and the current
snapshots (#15277). Record the edition, source ID, locator, attribution, transformations and permitted evidence
role. Retain the exclusions for withdrawn material (#6958) and quarantined builds (#9607).

- **C1** pairs the learner's sentence with the aligned human correction from the same document and annotator.
  Preserve legitimate alternatives. Check unchanged sentences as well as errors.
- **C5** pairs each printed example with the paragraph that actually contains it. A genuine example under
  another rule must fail.
- **C6** uses two routes. Check human calque edits in the fluency layer separately from book passages that
  explicitly support both sides of a correction. Withhold ambiguous pairs. Count C6 once.
- **C9** follows these three. Resolve the open section extraction problems in #8341 first. Bound the evidence
  for each section, isolate extraction failures and show that repeated page edges do not erase real lines.
  Check school and university books separately. Bind a printed heading to its section, or a printed question
  to its printed answer. Withhold contents pages, damaged text and exercises without answers.

Keep Russian quotations in context and mark the spans. Prevent them from becoming examples of standard Ukrainian
or targets for automatic rewriting. No model-written text enters the data. Use source text, the
[reviewed instruction catalog](instruction-catalog.md) with source fields, and lossless serialization only.

For #15276, report wrong corrections among reviewed corrections and unnecessary changes among preservation
controls separately. Follow [review build §7](REVIEW_BUILD.md) for each component. Check forms with VESUM and
consult ULIF for meanings, paradigms and stress. A lookup miss needs investigation. Two independent reviewers
check a stratified sample of 300 accepted records, or every record if fewer than 300. For a sample, the wrong
share must be at most 2% and the Wilson 95% upper bound at most 5%. A census requires zero wrong after fixes.
Withhold unsupported records. Rebuild and review the new version after a fix.

## 3. Use the same word cards across all consumers

Card preparation can run in parallel. Start with the ten examples covering the ten parts of speech
(#14568, #14569, #15333). Use the [first selection](../../../registry/atlas/release-1/words.jsonl) of 8,000 entries,
including the course inventory (#11943). Certification applies to the actual version consumed.

- Preserve identity across homonyms, parts of speech, sense renumbering, splits and merges (#15282, #15283).
  Distinguish stress that changes a meaning from alternative stresses for one meaning. Check that related
  spellings cannot cross the split through different identifiers.
- Trace each field through the card, dictionary and data export. Distinguish missing evidence, inapplicable
  fields, unresolved conflicts and suppressed facts. Check that withdrawing a source removes the affected
  assertions everywhere (#15281, #15285). Keep corpus, domain and counting unit with frequencies (#15284).
  Keep English translations separate from the Foundry records.
- For C2, require ULIF and VESUM to agree on the entry, grammatical slot and variants. Count omissions and
  take stress from ULIF. For C3, bind relations to the right sense. For C4, keep the citation, idiom and
  definition in the same entry (#8988). Keep C7 separate and opt-in, outside default learning and pretraining
  (#8989). A historical contrast cannot establish a modern norm.

Prove the same release works in the dictionary, form checking, detection of Russian influence, exercises,
data export and independent evaluation. Compare each projection with its source units and test a deliberately
wrong sense and a held-out lemma. Only after these checks should work expand to roughly 250,000 entries.

[Review build §6](REVIEW_BUILD.md) permits private review before the training pilot. The training configuration
in #13661 has its own dependency on #13662. Only an approved plan change can move that work ahead of the pilot.

## 4. Rebuild one private package

For #13288, account for **C1–C7 and C9**. Keep learning files separate from evaluation material. For every
component, reconcile the source denominator with accepted, excluded, rejected and unresolved units. Report
record counts separately because one unit can supply several records. A rejection needs positive evidence.
Include the versioned manifest, source tags, notices, review results and a reader's guide. Test a source-filtered
subset. An independent rebuild must match the record, accounting and manifest hashes. A missing component
leaves the package incomplete.

Attach the command, date, checker, code revision, input versions, denominator, result and remaining gaps to
each claim. Keep raw text and private evidence out of public reports. The audit in #15273 covers all ten
capabilities. Its public description waits for proven results and a separate publication decision.

For #15280, specify the baseline, treatment, margins and protection checks before running a comparison.
Keep development decisions away from final answers. An improvement claim requires the approved comparison
on every component and no unacceptable loss on preservation. Training, spending, publication and changes
to the approved plan each require an explicit decision.
