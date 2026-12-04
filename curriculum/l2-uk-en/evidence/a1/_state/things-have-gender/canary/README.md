# Position 8 writer canary stop record

The canary for `things-have-gender` stopped before the first paid call. There are zero of eight drafts, zero of eight draft gate reports and zero of eight blind Contract 2 returns. The writer comparison is unevaluated. Sol remains the predeclared default for this experiment. There are no writer or judge task IDs or run nonces, and neither Claude account was used. The planned judge was native `claude-opus-5-5` on account b.

## Evidence in this directory

- `selection-rule.md` fixes the comparison thresholds before any draft was scored.
- `prompt-sha256.tsv` records the exact renderer-checked prompt hash for each lesson. Each prompt was rendered once. The renderer prints an extra newline in stdout mode, so the captured bytes were checked against the engine's hash after removing that newline.
- `regeneration-ledger.tsv` records presence and content status before and after the stop for each real lesson's regeneration ledger. Both files were absent at both observations.

The input was `d5d5a50cfc0aca176267baa716630432336523cd`. The position 8 plan was version 13.0 with five lessons and the recap last. `plan-review-status --require-promoted` returned exit 0 and `reviewed_promoted` for all eight plans in positions 1 through 8.

| Lesson | `preflight` exit | Preflight status | Homographs | `render-prompt` exit |
| --- | ---: | --- | ---: | ---: |
| 1 | 0 | `ok` | 26 | 0 |
| 2 | 0 | `ok` | 28 | 0 |

These exits came from `scripts.build.fresh.cli preflight a1 things-have-gender --lesson N` and `scripts.build.fresh.cli render-prompt a1 things-have-gender --lesson N` in the dispatch checkout. The renderer writes a hash sidecar to the canonical state even in stdout mode. The two generated sidecars were moved to task scratch, and the ledger paths and Git status were checked.

## Why scoring stopped

- `scripts.build.fresh.cli build a1 things-have-gender --lesson 1 --output-dir <scratch>` exits 2 with `error: unrecognized arguments: --output-dir`. With the pinned checkout as the repository root, `build_module` selects canonical lesson state, and `run_lesson` loads and writes `lesson-N.regeneration.yaml` there. `assemble --output-dir --site-dir` documents checks 5, 9 and 11. It cannot provide the requested full gate report.
- `write --writer agy` would use `gemini-4-hydrogen-medium`. The parser rejects `--model gemini-4-neon-high --prompt-file <frozen prompt>` with exit 2 and `error: unrecognized arguments`. `write --writer codex` resolves `gpt-6.2-sol` at high effort. Both routes render internally on each invocation, and the writer's task identity has no canary namespace. `--output-dir` changes file locations while leaving that task identity shared with the normal writer path.

## Selection status

| Writer | Lesson | Drafts delivered / expected | Checks 0 to 11 per draft | Judged A1 voice | Contract 2 verdict | Findings |
| --- | ---: | ---: | --- | --- | --- | --- |
| Sol | 1 | 0 / 2 | Unscored | Unscored | None | Unavailable |
| Sol | 2 | 0 / 2 | Unscored | Unscored | None | Unavailable |
| Neon | 1 | 0 / 2 | Unscored | Unscored | None | Unavailable |
| Neon | 2 | 0 / 2 | Unscored | Unscored | None | Unavailable |

No draft check failed and no judge return was rejected because neither stage started. `claude-cto` owns routing the engine follow-up and resuming the eight-draft measurement. The follow-up can expose the runner's existing state and site directory parameters, accept the frozen prompt and explicit writer pin, namespace canary writer tasks, and place the render hash sidecar beside its output. The draft comparison is a prerequisite for reporting a canary-selected writer.
