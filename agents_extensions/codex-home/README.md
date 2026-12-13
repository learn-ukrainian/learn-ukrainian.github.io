# Reusable Codex home configuration

This is the canonical portable source for Codex home defaults, orchestration
guidance, and named profiles. Routine coding and generic `multi_agent_v2`
children default to GPT-6.1 Terra high. Drivers explicitly use GPT-6.2 Sol high.

| Profile | Model | Effort | Required session access |
| --- | --- | --- | --- |
| `terra_coder_high` | `gpt-6.1-terra` | high | workspace-write |
| `luna_explorer_medium` | `gpt-6-luna` | medium | read-only |
| `luna_explorer_high` | `gpt-6-luna` | high | read-only |
| `luna_coder_high` | `gpt-6-luna` | high | workspace-write |
| `astra_advisor_high` | `gpt-6.3-astra` | high | read-only |
| `astra_coder_high` | `gpt-6.3-astra` | high | workspace-write |
| `sol_coder_high` | `gpt-6.2-sol` | high | workspace-write |
| `sol_red_team_high` | `gpt-6.2-sol` | high | read-only |
| `sol_ukrainian_content_high` | `gpt-6.2-sol` | high | workspace-write |
| `sol_advisor_high` | `gpt-6.2-sol` | high | read-only |

The default spawned agent is Terra 6.1 high for routine non-security code.
Terra receives owned paths, a complete brief and verification command. It has no
security-tool, security-sensitive-code, destructive-cleanup, driver, orchestration,
formal-review, critique, designated-approval or Ukrainian-content authority.
[The Terra coder boundary](https://github.com/agentic-machinery/machinery/blob/main/agents_extensions/shared/rules/model-assignment.md#terra-coder-boundary)
records the limits and official model-page and system-card evidence. Luna profiles
remain available explicitly with a complete Sol advisory envelope when task
fit and resource policy admit. Use Luna medium for routine scouting and high
for ambiguous investigations or bounded coding. Use `sol_coder_high` for
everyday Codex coding and `astra_coder_high` for difficult non-security
implementation in assigned paths. Use `astra_advisor_high` for read-only
advice on consequential architecture and difficult technical decisions.
`sol_advisor_high` handles Luna bounded-work envelopes and difficult Ukrainian
curriculum judgments, and is the explicit advisory fallback when Astra is
unavailable. The project's current operator policy governs designated approval.
Use `sol_ukrainian_content_high` for source-grounded Ukrainian authoring with
VESUM, sources, and track immersion checks.
Select named profiles explicitly; full-history inheritance alone does not
guarantee model and effort. The driver retains final disposition.

Other model-family agents can request CF (cross-family) review from a GPT-6
reviewer through an existing Codex execution route. Compare actual author and
reviewer families before claiming CF coverage. A GPT-6 review of a GPT-6
author is same-family. Use `sol_red_team_high` where eligible for adversarial
review. Neither Astra profile may issue a review of record.

On Mac or VPS, fetch the intended commit and verify the execution account,
effective Codex home, runtime, and live model support. Do not silently substitute
an unavailable model. Use the runtime's configured `CODEX_HOME` when set instead
of the example target below.

Use a Machinery deployer that supports both Astra profiles. Verify its dry-run
against a disposable home before applying to an existing home.

Deploy from a dispatch worktree with the project interpreter:

```bash
.venv/bin/python -m lu_machinery.deploy_codex_home --codex-home "$HOME/.codex" --dry-run
.venv/bin/python -m lu_machinery.deploy_codex_home --codex-home "$HOME/.codex"
.venv/bin/python -m lu_machinery.deploy_codex_home --codex-home "$HOME/.codex" --check
```

In a linked worktree, use the canonical checkout's `.venv/bin/python` when
that worktree has no interpreter. Home deployment is explicit and separate
from `npm run agents:deploy`, which controls repository mirrors.

The deployer manages four config keys: main model and reasoning effort, and
default subagent model and reasoning effort. It preserves authentication, MCP
configuration, project trust, plugins, hooks, features, and unrelated files.
It does not enable multi-agent support in a runtime that lacks it or set a
concurrency limit. Review the target `AGENTS.md` first: it is a managed
replacement, so reconcile account-specific instructions in source before
deployment. Changed originals are backed up under the target
home's `.deploy-backups/` directory. A failure must be investigated using its
receipt before retrying; per-file atomic replacement is not a multi-file
transaction. Dry-run and check modes do not write.

The deployer refuses to apply changes while the superseded `astra_worker_low`
or `astra_red_team_high` profiles remain active. Inspect those target files and
move them into a private backup outside `agents/` before deployment. Record the
moves for rollback. Review any existing `astra_advisor_high.toml` as a managed
replacement. Older retired names
(`luna_explorer_xhigh`, `luna_worker_max`, `sol_worker_high`,
`terra_worker_high`) remain preserved by the deployer and require the same
manual inspection if present. Preserve unrelated profiles.

Start a fresh task and inspect the loaded catalog after deployment. Codex
custom agents inherit the parent session's sandbox. Run Astra advice in a
read-only session and Astra coding in a workspace-write session. Check quota
and health, then run a bounded representative spawn to verify model, effort,
and effective access restrictions. Report remote activation separately from
local validation. Keep complete host configuration and backups out of Git.
See the [Codex custom agent file schema](https://developers.openai.com/codex/subagents/#custom-agent-file-schema).

For rollback, use the receipt to restore replaced files and their original modes.
Remove only new managed files absent before deployment, and restore any legacy
profiles manually retired above. Preserve unrelated or subsequent changes.
Start a fresh task and verify the restored catalog.
