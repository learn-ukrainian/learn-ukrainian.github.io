# Cloud agents: a session of Claude Code on a machine of Anthropic

A cloud session clones this repository on a fresh machine, works on one ticket and pushes a branch. It relieves
our servers, not our allowance. `scripts/cloud/setup.sh` gives it the pinned uv, Python and lu-machinery and our
commit checks.

## Set up the environment once

Only a person can do this: the [documentation](https://code.claude.com/docs/en/cloud-environments) names no
command or API that edits an environment. On [claude.ai/code](https://claude.ai/code) open the environment
selector under the message box, then **Default**, and fill in:

| Field | Text |
| --- | --- |
| Network access | **Limited**, with **Allow package managers** ticked |
| Allowed domains | empty |
| Environment variables | empty. Never a key: whoever uses the environment can read them. |
| Setup script | the block below |

```bash
#!/bin/bash
# Workplace for learn-ukrainian. Guide: docs/runbooks/cloud-agents.md
timeout -k 10 240 bash -c '
  repo=/home/user/learn-ukrainian.github.io
  if [ ! -d "$repo/.git" ]; then
    repo=/opt/learn-ukrainian-seed
    git clone --quiet --depth 1 https://github.com/learn-ukrainian/learn-ukrainian.github.io "$repo" || exit 1
  fi
  bash "$repo/scripts/cloud/setup.sh"
' || echo "cloud setup: WARM-UP FAILED. Each session now sets itself up, which takes longer."
rm -rf /opt/learn-ukrainian-seed
```

The limit of four minutes covers the whole block, because Anthropic keeps only what ends in about five. It keeps the
result for about two days, so most sessions start with everything on disk. The clone is fetched
afterwards, so **every session runs `bash scripts/cloud/setup.sh` first**: about two seconds with the saved result,
about 40 without it. A new uv, Python or lu-machinery pin needs no change here.

## Start a run

`claude-cto` starts it with the `RemoteTrigger` tool, `action: create`:

```json
{
  "name": "<short name>", "enabled": true, "run_once_at": "<UTC, a minute ahead, 2026-12-24T15:24:18Z>",
  "clear_mcp_connections": true,
  "job_config": {"ccr": {
    "environment_id": "<ID of Default>", "product_surface": "PRODUCT_SURFACE_CODE_REMOTE",
    "session_context": {
      "model": "<model ID from the catalog>", "allowed_tools": ["Bash", "Read", "Edit", "Write"],
      "sources": [{"git_repository": {"url": "https://github.com/learn-ukrainian/learn-ukrainian.github.io"}}]},
    "events": [{"data": {
      "uuid": "<new lowercase UUID>", "session_id": "", "type": "user", "parent_tool_use_id": null,
      "message": {"role": "user", "content": "<prompt>"}}}]}}
}
```

`clear_mcp_connections` must be `true`, or every connector of the account comes along. The prompt stands alone:

```text
Run `bash scripts/cloud/setup.sh` first and wait for "cloud setup: ready" before any commit or push. If it fails,
stop and report its last lines.
There is no Monitor, no Fleet Comms and no `sources` server here. The rules are in
.venv/lib/python3.14/site-packages/agents_extensions/shared/rules/core.md; P0, P4 and P8 bind you.
Task: <the ticket's text, its files and what counts as done>
Run the affected tests with `.venv/bin/python -m pytest <files> -q -n 2`.
Work on the branch claude/<task>. End every commit message with `X-Agent: claude/<task>`. Never use --no-verify.
Push, then open a draft pull request with `gh api`; `gh pr` and `gh issue` do not work here.
End with at most ten lines: branch, commit, what you tested, what is missing.
```

`action: list_runs` with the trigger ID gives the session ID, and `get_run_log` its log. Long output is cut there.

**Fits:** small tickets in this public repository with named files and tests: Python under `scripts/`, tests,
documents. **Does not fit:** Ukrainian text (no dictionaries), security code, anything private, the data files in Git
LFS, and builds of `site/` (they need a newer Node than the image has).

## Take the result in

A cloud branch is a proposal. It counts only after our normal review and landing.

1. Scan its commit messages with our private rules on one of our hosts. This sends nothing:

   ```bash
   git fetch origin claude/<task>
   tip="$(git ls-remote origin refs/heads/claude/<task> | cut -f1)"
   echo "refs/heads/x $tip refs/heads/claude/<task> $(printf '0%.0s' {1..40})" |
     "$LU_PYTHON" .githooks/pre_push_gate.py --push-messages origin \
       https://github.com/learn-ukrainian/learn-ukrainian.github.io.git
   ```

   A finding is already public. Treat it as a leak: [`secret-scanning.md`](secret-scanning.md).
2. A dispatched worker takes the branch over with the `takeover` skill and lands it with `full-send`: independent
   review at the exact head, green CI, merge queue.

## What it costs

A run counts toward the same plan limits as a local session; the machine itself is free. Its share of the
allowance is unmeasured: note the usage before and after the next runs. At most 100 scheduled runs start per hour.

## What happens to each check

| Check | In the cloud |
| --- | --- |
| Secret scan (gitleaks), Ruff, type check and every other pre-commit hook | Runs at each commit, unchanged. |
| Commit message check | Runs at commit and at push with our **public** rules: credentials, addresses, keys, names. The push scans every commit that GitHub's `main` lacks at that moment, and refuses tags. The private rules stay on our hosts; see step 1 above. |
| Push gate: `X-Agent` line, leaks in every outgoing commit | Runs, unchanged. |
| GitHub's rule for `main` | Holds: only the merge queue changes it. CI and its TruffleHog scan run as for every branch. |
| Owned paths of a task | Do not apply: there is no task record. The reviewer compares the files with the ticket. |
| Guards of Claude Code (`.claude/`) | Absent. That folder is not in Git, and its hooks call programs of our hosts. Do not run `npm run agents:deploy` in a cloud session: those hooks would block every command. |
| Rules from the Monitor | Read from the installed release, as the prompt says. |
| Hooks after merge and checkout, handoffs, inbox | Absent. They serve our shared checkouts and queues. |

Setup installs the hooks first, each in one step. If it stops later, they refuse every commit; if a repeat stops,
the working ones stay. Only a first run cut off in its first second leaves a clone without them, so nothing is
committed before setup reports "ready". The script refuses a linked worktree and any clone that has other hooks, so
it cannot replace those of our own hosts.
