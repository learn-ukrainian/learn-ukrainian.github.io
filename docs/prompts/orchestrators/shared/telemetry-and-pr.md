# Shared Telemetry And PR Requirements

Prompt suite component version: 0.2
Last reviewed: 2026-06-21

Module-build and remediation prompts must encode this policy.

## Commit Trailer

Every commit must include an `X-Agent` trailer:

```bash
git commit -m "scope: summary" --trailer "X-Agent: codex/<task-id>"
```

Run the trailer linter before push:

```bash
.venv/bin/python scripts/audit/lint_agent_trailer.py
```

## Module-Build Telemetry

Record telemetry in the PR body or final orchestration note. The SQLite database under `data/telemetry/` is local runtime state and must not be committed.

Required fields include:

- `level`
- `slug`
- `run_id`
- `branch`
- `commit_sha` when known
- `pr_number` and `pr_url` when known
- `status`
- `swarm_used`
- `swarm_label`
- `swarm_note`
- `participants`, each with `token_source`

Solo runs still require `swarm_used: false` and a `swarm_note`.

Follow the [module-build telemetry format](../../../runbooks/module-build-token-telemetry.md#pr-summary-format).

## PR Body Requirements

Module-build and remediation PR bodies should include:

- scope and target modules
- source files changed
- generated MDX files changed
- validation commands and outcomes
- audit findings addressed, if this is remediation
- independent review outcome before merge
- token telemetry summary, including `swarm_used` and `swarm_note`
- statement that no generated `status/`, curriculum `audit/`, curriculum `review/`, or telemetry DB artifacts are included

## Independent Review

Before merge, require an independent-family review. The builder should not be the sole reviewer of its own module work. Record reviewer identity, review scope, and final disposition in the PR body or orchestration note.
