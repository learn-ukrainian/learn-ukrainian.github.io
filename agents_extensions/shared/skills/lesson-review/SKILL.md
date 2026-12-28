---
name: lesson-review
description: Run the Contract 2 review of one built fresh-build lesson, from its attempt manifest through a recorded, validated verdict. Use content-review for v1 CORE modules and seminar-content-review for seminars.
argument-hint: "<level> <slug> --lesson <n>"
effort: xhigh
---

# Lesson review: $ARGUMENTS

For GPT-6.2 Sol (`gpt-6.2-sol`), use `high`, including advisory and
escalation turns. This overrides the shared effort above for Sol only;
other providers retain their effort rules and explicit overrides.

This skill runs Contract 2 of `docs/epics/fresh-build-review-contracts.md` for one lesson
of the fresh lesson-based build (#7994, #8430 deliverable (h), build program WP 24).
It wraps the review tooling that already exists and adds none. The contract decides what the
reviewer judges; this skill decides only the order of the commands and when a review is refused.

## Scope

| Target | Use |
| --- | --- |
| A built fresh-build lesson (`curriculum/l2-uk-en/evidence/<level>/_state/<slug>/lesson-<n>.*`), first review or re-review, recap included | this skill |
| A fresh-build writer canary before review | Freeze the prompt and score each saved draft with `scripts.build.fresh.cli build --lesson <n> --output-dir <state>/canary/<campaign>/<opaque-id>` within `LU_TASK_SCRATCH`. Commit the generated manifest and sidecar, its pins and the anonymized draft evidence. Keep the writer record in private task artifacts outside the review checkout. Render and check with `--review-access full`. Dispatch the bound native Claude attempt with `--review-access full --full-checkout --pinned-head <commit>`. Give the recorder the private directory through `--writer-record-dir`. It writes the return, verdict and findings database beside the canary manifest. |
| A v1 CORE module (`curriculum/l2-uk-en/<track>/…`, `plans/<track>/<slug>.yaml`) | `content-review` |
| A seminar module (FOLK, HIST, BIO, ISTORIO, LIT, OES, RUTH) | `seminar-content-review` |
| A fresh-build module plan (Contract 1) | not this skill: `scripts.build.fresh.cli plan-manifest`, then the bound-attempt recipe, then `plan-promote` (build program §5, step 2c) |

The person who runs this skill is the driver of the attempt. The review seat never reads this
skill: inside a bound attempt it receives only the rendered prompt's exact bytes.

## Who may review

- The first seat is a GPT or Gemini seat with the `sources` MCP (rules core P2, Ukrainian
  review), never Claude, and never the lesson writer's family. Claude Opus takes only the second
  seat described under "Failures, budgets and samples". The recorder reads the writer from
  `lesson-<n>.writer.yaml` and refuses a same-family reviewer (`same_family_review`).
- Pick the concrete seat from the live routing rules (`model-assignment.md`, the model catalog),
  not from this file. A seat that cannot record Sources calls in its attempt ledger is not a
  review seat.
- Anyone who makes a Ukrainian language verdict outside the bound prompt (a dispute, a settle
  seat, the second seat's adjudication) loads the `verify-ukrainian` skill before that verdict.
  The only supported `SKILL.md` SHA-256 digests during the release transition are
  `5f0d7741a274849177f5cd69fe67d6011092fff0127f6d14654b758d81279b2e`
  (Machinery 0.1.132) and
  `552b5e8c931776736caa460f9f68cb9360b8777f42c22f5d9806558260f73b49`
  (the Machinery PR #2896 candidate).
  Check the bytes of your deployed copy against the digest for the installed Machinery
  release. If the copy is missing or stale, call `mcp__sources__get_verify_ukrainian_skill`
  and compare its `sha256` with that same digest before following the returned `markdown`.
  If no copy matches, mark the language review INCONCLUSIVE.
- The driver judges no Ukrainian itself. It runs the steps below and acts on their outputs.

## Paths

`$PY` is the project interpreter (`.venv/bin/python`). `R` is the review id, `A` the attempt id,
`T` the dispatch task id, and `<commit>` the reviewed commit. Two kinds of path are used:

- Checkout paths, relative to the checkout of `<commit>`: `<state>` is
  `curriculum/l2-uk-en/evidence/<level>/_state/<slug>`.
- State-store paths, which live under the configured state root and never in a checkout.
  Resolve them once and use the printed absolute paths below as `<tasks>`, `<receipts>` and
  `<db>`:

  ```bash
  $PY -I -c "from lu_machinery import state_paths as s; print(s.tasks_dir()); print(s.review_receipts_dir()); print(s.review_findings_db('<level>'))"
  ```

  The task's saved result is `<tasks>/T.result` and its ledger is `<receipts>/R/A.jsonl`.
  `record` and `fixloop` find `<tasks>` and `<db>` themselves when `--tasks-dir` and `--db` are
  omitted. Pass `<db>` explicitly only to `settle`, which has no default.

## Steps

1. **Build the attempt from the manifest.** The engine writes the manifest. Never write or edit
   one. The lesson must be built with every deterministic gate green:

   ```bash
   $PY -m scripts.build.fresh.cli build <level> <slug> --lesson <n>   # exit 0: all checks passed
   $PY -m scripts.build.fresh.cli closure <level> <slug>               # stale manifests after an upstream change
   $PY -m scripts.review.digest <level> <slug> --up-to <n> --check     # exit 0: digest byte-stable
   ```

   Require `<state>/lesson-<n>.manifest.yaml` with its `.sha256` sidecar, and no
   `lesson-<n>.manifest-error.yaml`. The reviewed commit must contain those state files. A changed
   input means a new manifest and a new attempt.

   **A lesson rebuilt after REVISE gets a re-review (#13465).** When the lesson's verdict of record
   (`<state>/lesson-<n>.verdict.yaml`) is REVISE, `build` writes a re-review manifest: its
   `previous_attempt` pins that attempt's review file and its receipt ledger, and `diff` pins
   the change from the lesson that attempt saw. The renderer then uses the re-review template,
   which carries the earlier findings and the diff. Before step 2, require a non-null
   `previous_attempt` whose `attempt_id` is the REVISE attempt of record. If it is null after a
   REVISE, or `build` wrote `lesson-<n>.manifest-error.yaml`, stop and report the reason to
   claude-cto. Never review a rebuilt lesson as a first review.

   The previous ledger is the one pin that is not in the checkout. The manifest names it by its
   receipt-store path `batch_state/review-receipts/<previous R>/<previous A>.jsonl`, under the
   configured state root, and the reviewed commit never contains it. `render`, `check` and
   dispatch admission verify it against the receipt store and against the identity the pinned
   review attests (`pin_receipt_store_mismatch`); every other pin must equal the reviewed
   commit's bytes. The review file and diff are committed state files like the rest of `<state>`.

   A re-review keeps the previous attempt's review id and takes a new attempt id. `R` in steps 2
   to 5 is therefore `<previous R>`, the `review_id` in the attempt block of the pinned
   `previous_attempt.review`. The validator accepts an inherited receipt only under the current
   review id, so `render` and `check` refuse any other review id before dispatch.

2. **Render the prompt from that manifest**, in a detached checkout of `<commit>` inside your
   dispatch worktree area. Keep that checkout until step 5 has recorded the attempt, because the
   supervisor reads the manifest again at launch.

   ```bash
   $PY -m scripts.review.prompts.render <state>/lesson-<n>.manifest.yaml \
     --review-id R --attempt-id A --review-access full --repo-root <checkout> --output <prompt>
   $PY -m scripts.review.prompts.check <prompt> --manifest <state>/lesson-<n>.manifest.yaml \
     --review-id R --attempt-id A --review-access full
   ```

   `render` exits 0 when it renders, 1 on a refusal and 2 on invalid arguments. `--output` also
   writes `<prompt>.sha256` and `<prompt>.files_read.json`. `check` exits 0 only when the prompt
   is the exact re-render. Never edit the prompt: dispatch re-renders it and refuses any other
   bytes (`prompt_render_invalid`).

3. **Dispatch the bound attempt.** The supervisor creates the empty ledger `<receipts>/R/A.jsonl`
   exclusively and runs the seat's Sources server outside the seat's sandbox. Every Sources call
   the seat makes is written there with its full result. Never create, copy or edit a ledger.

   ```bash
   $PY -m lu_machinery.dispatch dispatch --agent <agent> --model <model> --effort high \
     --mode read-only --full-checkout --pinned-head <commit> --review-access full \
     --review-id R --attempt-id A --review-attempt <state>/lesson-<n>.manifest.yaml \
     --prompt-file <prompt> --task-id T
   $PY -m lu_machinery.dispatch wait T --run-nonce <nonce>
   ```

   Classify the task for the research registry as `workflow.md` § Project Research Registry
   requires, with only values that registry already knows. Do not add `--require-review-verdict`
   or `--output-schema`.

   Admission refuses, before anything is spent: a non-read-only mode, a missing binding flag, a
   spent review and attempt pair, a prompt that is not the exact render, `--output-schema`, and a
   checkout whose bytes differ from any manifest pin (`full_review_tree_mismatch`). Once the
   ledger is claimed, any failure spends the attempt.

4. **Refuse an attempt that did not deliver a sourced return.** Each case below is a failed review,
   recorded once with `record --failure` and never recorded as a return:

   | Settled state | Reason to record |
   | --- | --- |
   | the task is not `done` (timeout, crash, cancelled, rate limited, no deliverable) | that status, e.g. `timeout` |
   | `<tasks>/T.result` is missing or empty | `no_deliverable` |
   | the ledger has zero receipts | `no_sources_receipts` |

   ```bash
   wc -l < <receipts>/R/A.jsonl   # one JSONL line per receipt; 0 means no receipts
   $PY -m scripts.review.record --failure <reason> \
     --manifest <state>/lesson-<n>.manifest.yaml --review-id R --attempt-id A --task-id T
   ```

   Every `record` command for an attempt carries that attempt's role flag: `--second-seat` for a
   second-seat review, `--seed-id <id>` for a measurement lesson. Without it, a failed sample or
   seed counts against the lesson's production budget.

   A lesson always contains Ukrainian, and the contract requires a ledgered Sources check for
   every Ukrainian word, form, stress, gloss or fact the review relies on, including clean checks.
   The active validator refuses a fabricated or foreign receipt (`receipt_not_in_ledger`), but it
   accepts an all-clean return with an empty ledger. That gap is reported to claude-cto. Until
   the validator refuses it, the zero-receipt check in this step is mandatory.

5. **Record the attempt; the recorder runs the active validator.** Only `record` turns a return
   into a verdict. Pass it the raw saved result, unedited:

   ```bash
   $PY -m scripts.review.record <tasks>/T.result \
     --manifest <state>/lesson-<n>.manifest.yaml --lesson <state>/lesson-<n>.expanded.yaml \
     --ledger <receipts>/R/A.jsonl --task-id T
   ```

   For a re-review, `record` reads the previous ledger from the manifest's receipt-store pin and
   refuses a ledger with other bytes (`previous_ledger_mismatch`, exit 2). Do not pass
   `--previous-ledger`.

   `record` binds the return to the done task's saved result bytes and replaces the return's
   `<prompt_sha256>` placeholder with the attested prompt hash. It then runs the active validator
   (`scripts.review.validate.validate_review`) and writes the findings database, settle items,
   budgets and the `lesson-<n>.verdict.yaml` projection. Do not run `scripts.review.validate` on
   the raw result first. The placeholder makes that call refuse a conforming return as
   `schema_invalid`, and editing the bytes breaks the binding (`review_return_task_mismatch`).

   - Exit 0: accepted; the verdict (APPROVE or REVISE) comes from active findings.
   - Exit 1: rejected by the validator, with its codes (for example `manifest_hash_mismatch`,
     `receipt_not_in_ledger`, `expected_not_in_result`, `quote_not_in_unit`,
     `unsupported_without_searches`, `outcome_not_in_ledger`, `check_missing`, `schema_invalid`;
     `$PY -m scripts.review.validate --help` lists them all). It writes a `REJECTED` row and no
     verdict. Count it with `record --failure rejected_return --review-id R --attempt-id A`,
     plus `--manifest` and `--task-id` as in step 4.
   - Exit 3: a terminal transition. Stop; the module goes to the operator and the advisors.
   - Exit 2, and stderr names a return-shape code (`review_yaml_fence_missing`,
     `review_yaml_fence_multiple`, `review_yaml_fence_not_mapping`): the seat returned no usable
     YAML, and nothing was recorded. Count it with `record --failure malformed_return` and the
     same ids, manifest, task and role flag.
   - Exit 2 with `projection_error`: the attempt is recorded, but the verdict file failed to write.
     `fixloop verdict <level> <slug> --repair-projections` repairs it.
   - Any other exit 2: a driver or tooling error (for example `prompt_sha256_unattestable` or
     `writer_identity_unknown`). It is not the seat's failure and is not counted. Stop and report
     the error to claude-cto.

   Never hand-write `lesson-<n>.verdict.yaml`, a findings row or `module-verdict.yaml`. A review
   that has not passed steps 4 and 5 is not a verdict.

6. **Act on the result through the fix loop.** None of these commands judges a review.

   ```bash
   $PY -m scripts.review.fixloop report <level> <slug>          # layers, signals, terminal transitions
   $PY -m scripts.review.fixloop regenerate <level> <slug> <n>  # refused past the budget
   $PY -m scripts.review.fixloop verdict <level> <slug>         # after every lesson has a verdict
   $PY -m scripts.review.fixloop verdict <level> <slug> --check # exit 1: the verdict on disk is stale
   ```

   `report` lists terminal transitions. A `fixloop` command that reaches one exits 3, and the
   module then goes to the operator and the advisors. Never cycle past that.

   A settle item (an active `unsupported_by_source` finding) is prepared from the built lesson
   page, then answered by a sanctioned language seat in its own bound attempt, then recorded:

   ```bash
   $PY -m scripts.review.settle prepare <item_id> --db <db> \
     --document site/src/content/docs/<level>/<slug>/<n>.mdx --prior-ledger <receipts>/R/A.jsonl \
     --review-id <settle-R> --attempt-id <settle-A> --manifest <settle-manifest> --prompt <settle-prompt>
   $PY -m scripts.review.prompts.render <settle-manifest> --review-id <settle-R> \
     --attempt-id <settle-A> --review-access full --output <settle-prompt>
   $PY -m scripts.review.prompts.check <settle-prompt> --manifest <settle-manifest> \
     --review-id <settle-R> --attempt-id <settle-A> --review-access full
   $PY -m scripts.review.settle record <settle-T result> --db <db> \
     --manifest <settle-manifest> --ledger <receipts>/<settle-R>/<settle-A>.jsonl --decided-by <language seat>
   ```

   `prepare` writes the settle manifest and a prompt whose render record carries no review or
   attempt id. Dispatch refuses that record (`review_render_record_attempt_mismatch`), so render
   the prompt again with the settle ids before dispatch; `check` must then exit 0. Then dispatch the settle attempt like step 3, between `check` and `settle record`,
   with the settle manifest as `--review-attempt` and that prompt as `--prompt-file`. No settle
   attempt has yet run through this dispatch path. If admission refuses it, report the refusal
   code to claude-cto and never work around it.

## Failures, budgets and samples

- A failed review (step 4, or a rejected return in step 5) is recorded once, before any retry.
  The attempts run in this order: the first attempt; one retry on the same seat with a new
  attempt id; one attempt on the fallback seat that live routing gives. The third recorded
  failure is terminal (`review_failures_terminal_at: 3` in the installed review parameters):
  `record` exits 3, and the lesson goes to the operator and the advisors with the attempts. A
  failed review is never skipped and never counts as APPROVE.
- The budgets are the contract's: two REVISE rounds per lesson and twice the lesson count in
  regenerations per module, counted by module slug and lesson number. `record` and `fixloop`
  enforce them; never reset them.
- One lesson in ten also gets a second-seat review from a third family on the same manifest,
  recorded with `record --second-seat`. When GPT wrote the lesson and Gemini reviewed it, or the
  other way round, that seat is Claude Opus on its native route with the `sources` MCP
  (`CLAUDE-UK-REVIEW-1129`, #13466). The first seat stays with GPT or Gemini.
- A seeded or clean measurement lesson is recorded with `record --seed-id seed-<id>` or
  `clean-<id>`. It never enters the fix loop.

## Report

Lead with the verdict that `record` printed, or the refusal and its code. Then give the manifest
hash, the review and attempt ids, the task id, the reviewer model, family and harness from the
task record, the number of ledger receipts, the active BLOCKER and MAJOR counts, the settle items
opened, and the next fix-loop action. Do not paste the review's findings as your own judgement.
