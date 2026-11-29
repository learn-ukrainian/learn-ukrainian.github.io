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

This skill runs Contract 2 of `docs/epics/fresh-build-review-contracts.md` for one lesson of the fresh lesson-based build (#7994, #8430 deliverable (h), build program WP 24).
It wraps the review tooling that already exists and adds none. The contract decides what the
reviewer judges; this skill decides only the order of the commands and when a review is refused.

## Scope

| Target | Use |
| --- | --- |
| A built fresh-build lesson (`curriculum/l2-uk-en/evidence/<level>/_state/<slug>/lesson-<n>.*`), first review or re-review, recap included | this skill |
| A v1 CORE module (`curriculum/l2-uk-en/<track>/…`, `plans/<track>/<slug>.yaml`) | `content-review` |
| A seminar module (FOLK, HIST, BIO, ISTORIO, LIT, OES, RUTH) | `seminar-content-review` |
| A fresh-build module plan (Contract 1) | not this skill: `scripts.build.fresh.cli plan-manifest`, then the same render, dispatch and record steps, then `plan-promote` (build program §5, step 2c) |

The person who runs this skill is the driver of the attempt. The review seat never reads this
skill: inside a bound attempt it receives only the rendered prompt's exact bytes.

## Who may review

- The seat of record is a GPT or Gemini seat with the `sources` MCP (rules core P2, Ukrainian
  review), never Claude, and never the lesson writer's family. The recorder reads the writer from
  `lesson-<n>.writer.yaml` and refuses a same-family reviewer (`same_family_review`).
- Pick the concrete seat from the live routing rules (`model-assignment.md`, the model catalog),
  not from this file. A seat that cannot record Sources calls in its attempt ledger is not a
  review seat.
- Anyone who makes a Ukrainian language verdict outside the bound prompt (a dispute, a settle
  seat, the second seat's adjudication) loads the `verify-ukrainian` skill before that verdict.
  The expected SHA-256 of its `SKILL.md` is
  `5f0d7741a274849177f5cd69fe67d6011092fff0127f6d14654b758d81279b2e`.
  Check the bytes of your deployed copy against this pin. If the copy is missing or
  stale, call `mcp__sources__get_verify_ukrainian_skill` and compare its `sha256`
  with the pin before following the returned `markdown`.
  If no copy matches, mark the language review INCONCLUSIVE.
- The driver judges no Ukrainian itself. It runs the steps below and acts on their outputs.

## Steps

`$PY` is the project interpreter (`.venv/bin/python`). `<state>` is
`curriculum/l2-uk-en/evidence/<level>/_state/<slug>`. `R` is the review id, `A` the attempt id,
`T` the dispatch task id, `<commit>` the reviewed commit.

1. **Build the attempt from the manifest.** The engine writes the manifest; you never write or edit
   one. The lesson must be built with every deterministic gate green:

   ```bash
   $PY -m scripts.build.fresh.cli build <level> <slug> --lesson <n>   # exit 0: all checks passed
   $PY -m scripts.build.fresh.cli closure <level> <slug>               # stale manifests after an upstream change
   $PY -m scripts.review.digest <level> <slug> --up-to <n> --check     # exit 0: digest byte-stable
   ```

   Require `<state>/lesson-<n>.manifest.yaml` with its `.sha256` sidecar, and no
   `lesson-<n>.manifest-error.yaml`. The reviewed commit must contain those state files. A changed
   input means a new manifest and a new attempt. A re-review needs no separate command: the next
   manifest pins `previous_attempt`, and the renderer then picks `lesson-rereview`.

2. **Render the prompt from that manifest**, in a detached checkout of `<commit>` inside your
   dispatch worktree area. Keep that checkout until step 6 has recorded the attempt, because the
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

3. **Dispatch the bound attempt.** The supervisor creates the empty receipt ledger
   `batch_state/review-receipts/R/A.jsonl` exclusively and runs the seat's Sources server outside
   the seat's sandbox. Every Sources call the seat makes is written there with its full result.
   Never create, copy or edit a ledger.

   ```bash
   $PY -m lu_machinery.dispatch dispatch --agent <agent> --model <model> --effort high \
     --mode read-only --full-checkout --pinned-head <commit> --review-access full \
     --review-id R --attempt-id A --review-attempt <state>/lesson-<n>.manifest.yaml \
     --prompt-file <prompt> --task-id T
   $PY -m lu_machinery.dispatch wait T
   ```

   Classify the task for the research registry as `workflow.md` § Project Research Registry
   requires, with only values that registry already knows.

   Admission refuses, before anything is spent: a non-read-only mode, a missing binding flag, a
   spent review and attempt pair, a prompt that is not the exact render, `--output-schema`, and a
   checkout whose bytes differ from any manifest pin (`full_review_tree_mismatch`). Once the
   ledger is claimed, any failure spends the attempt.

4. **Refuse a review without receipts.** A lesson always contains Ukrainian, and the contract
   requires a ledgered Sources check for every Ukrainian word, form, stress, gloss or fact the
   review relies on, including clean checks. Count the ledger's receipts (one JSONL line each):

   ```bash
   wc -l < batch_state/review-receipts/R/A.jsonl   # 0 means no receipts: refuse
   ```

   With zero receipts, do not validate or record the return. Count it as a failed review:

   ```bash
   $PY -m scripts.review.record --failure no_sources_receipts \
     --manifest <state>/lesson-<n>.manifest.yaml --review-id R --attempt-id A --task-id T
   ```

   This step is procedural. The active validator rejects a fabricated or foreign receipt
   (`receipt_not_in_ledger`), but it accepts an all-clean return with an empty ledger. That gap is
   reported to claude-cto; until the validator refuses it, this step is mandatory.

5. **Run the active validator** on the raw saved result, unedited:

   ```bash
   $PY -m scripts.review.validate batch_state/tasks/T.result \
     --manifest <state>/lesson-<n>.manifest.yaml --lesson <state>/lesson-<n>.expanded.yaml \
     --ledger batch_state/review-receipts/R/A.jsonl --review-access full --json
   ```

   Exit 0: the review is valid, and the verdict is APPROVE or REVISE, computed from active
   findings. Exit 1: rejected, with codes such as `manifest_hash_mismatch`,
   `receipt_not_in_ledger`, `expected_not_in_result`, `quote_not_in_unit`,
   `unsupported_without_searches`, `outcome_not_in_ledger`, `check_missing` and `schema_invalid`
   (`$PY -m scripts.review.validate --help` lists them all). Exit 2: usage error. A re-review adds
   `--previous-ledger` when the previous ledger is not the sibling file. The validator writes
   nothing.

6. **Record the attempt.** Only `record` turns a return into a verdict. It runs the same
   validator again, binds the return to the done task's saved result bytes, and writes the
   findings database, the settle items, the budgets and the `lesson-<n>.verdict.yaml` projection:

   ```bash
   $PY -m scripts.review.record batch_state/tasks/T.result \
     --manifest <state>/lesson-<n>.manifest.yaml --lesson <state>/lesson-<n>.expanded.yaml \
     --ledger batch_state/review-receipts/R/A.jsonl --task-id T
   ```

   Exit 0: accepted. Exit 1: rejected; it writes a `REJECTED` row and no verdict, so count it with
   `record --failure rejected_return --review-id R --attempt-id A` as above. Exit 3: a terminal
   transition; the module goes to the operator. Exit 2: nothing recorded, or the verdict file failed
   to write (`fixloop verdict <level> <slug> --repair-projections` repairs it). Never hand-write
   `lesson-<n>.verdict.yaml`, a findings row or `module-verdict.yaml`. A review that has not
   passed step 4, step 5 and this step is not a verdict.

7. **Act on the result through the fix loop.** None of these commands judges a review.

   ```bash
   $PY -m scripts.review.fixloop report <level> <slug>         # layers, signals, terminal transitions
   $PY -m scripts.review.settle prepare <item_id> --db batch_state/review-findings/<level>.sqlite \
     --document <state>/lesson-<n>.expanded.yaml --prior-ledger batch_state/review-receipts/R/A.jsonl \
     --review-id <settle-R> --attempt-id <settle-A> --manifest <settle.manifest.yaml> --prompt <settle.prompt.md>
   $PY -m scripts.review.settle record <reply.yaml> --db batch_state/review-findings/<level>.sqlite \
     --manifest <settle.manifest.yaml> --ledger <settle ledger> --decided-by <language seat>
   $PY -m scripts.review.fixloop regenerate <level> <slug> <n>  # refused past the budget
   $PY -m scripts.review.fixloop verdict <level> <slug>         # after every lesson has a verdict
   $PY -m scripts.review.fixloop verdict <level> <slug> --check # exit 1: the verdict on disk is stale
   ```

   `fixloop` exits 3 on a terminal transition: the module goes to the operator and the advisors.
   It never cycles past that.

## Failures, budgets and samples

- A review that times out, returns nothing, has no receipts or fails validation is a failed
  review. Re-run it once on the same seat with a new attempt id, then once on the fallback seat
  that live routing gives. A second failure is terminal: send the lesson to the operator and the
  advisors with both attempts. A failed review is never skipped and never counts as APPROVE.
- The budgets are the contract's: two REVISE rounds per lesson and twice the lesson count in
  regenerations per module, counted by module slug and lesson number. `record` and `fixloop`
  enforce them; never reset them.
- One lesson in ten also gets a second-seat review from a third family on the same manifest,
  recorded with `record --second-seat`.
- A seeded or clean measurement lesson is recorded with `record --seed-id seed-<id>` or
  `clean-<id>`. It never enters the fix loop.

## Report

Lead with the verdict that `record` printed, or the refusal and its code. Then give the manifest
hash, the review and attempt ids, the task id, the reviewer model, family and harness from the
task record, the number of ledger receipts, the active BLOCKER and MAJOR counts, the settle items
opened, and the next fix-loop action. Do not paste the review's findings as your own judgement.
