---
name: plan-review
description: Review CORE plans (A1–C2) against the State Standard, textbooks, and VESUM; use plan-review-seminar for seminar plans.
argument-hint: "<track> [modules: all | 1 | 5-10 | slug-name]"
effort: xhigh
---

# Plan Review (Core): $ARGUMENTS

For GPT-6.2 Sol (`gpt-6.2-sol`), use `high`, including advisory and
escalation turns. This overrides the shared effort above for Sol only;
other providers retain their effort rules and explicit overrides.

**Scope: A1, A2, B1, B2, C1, C2 only.** For seminar tracks (FOLK, HIST, BIO, ISTORIO, LIT, OES, RUTH), use `/plan-review-seminar`.

This skill covers plans under `curriculum/l2-uk-en/plans/{track}/` and V7-built modules.
Fresh-build v2 plans (`curriculum/l2-uk-en/lesson-plans/<level>/`) are reviewed under
Contract 1 with the plan-review manifest (`scripts.build.fresh.cli plan-manifest`), not
this skill.

## Parse Arguments

The user provides one of these argument patterns:

1. **Track + modules**: `a1 all`, `a1 1`, `a1 5-10`, `a1 1,3,5`
2. **Track + slug**: `a1 the-cyrillic-code-i`
3. **Full path**: `curriculum/l2-uk-en/plans/a1/the-cyrillic-code-i.yaml`
4. **Track only**: `a1` (defaults to `all`)

Parse the arguments:

- If `$ARGUMENTS` contains a `/` and ends in `.yaml`, treat it as a **full path** to a single plan file. Extract the track from the path (the directory name under `plans/`).
- Otherwise, `$0` = track, `$1` = module selector (default: `all`).

**Plans directory**: `curriculum/l2-uk-en/plans/{track}/*.yaml`

## Module Selection

- `all` -- process every `.yaml` file in the plans directory
- Single number (e.g., `1`) -- find the plan with `sequence: 1` in its YAML
- Range (e.g., `5-10`) -- find plans with sequence 5 through 10
- List (e.g., `1,3,5`) -- find plans with those specific sequences
- Slug (e.g., `the-cyrillic-code-i`) -- find the plan file `{slug}.yaml`

To match sequence numbers, read each YAML and check the `sequence:` field.

## Execute

Read and follow the full plan review prompt at [plan-review-prompt.md](plan-review-prompt.md). It contains all checks, RAG tool usage, and the output format.
Its review rules (#10665) apply `agents_extensions/shared/rules/ukrainian-linguistics.md` §8:
every sourced Ukrainian error blocks (FAIL), one finding per error class lists every
occurrence, an allegation the available tools do not confirm is not a blocking finding,
and an unavailable required Sources check makes the review INCONCLUSIVE, which still blocks.

For review-tier reference docs, see [review-tiers/](review-tiers/).

**MANDATORY first step**: Read `docs/l2-uk-en/state-standard-2024-mapping.yaml` ONCE before reviewing any plans. This is the curriculum authority for core levels.
**Standard is a floor, not a ceiling (R-32)**: The State Standard defines the minimum requirements for each level. A plan may teach a topic earlier than the Standard lists only when the curriculum arc records ULP evidence for that move. A plan may never drop a Standard item required for the level.

**Output path**: Save each review to `curriculum/l2-uk-en/{track}/audit/{slug}-plan-review.md`

After all plans, produce a summary: PASS/FAIL counts, CRITICAL and HIGH issues grouped by pattern, suggested template fixes. Do NOT fix plans -- report only. Reference issue #729.
