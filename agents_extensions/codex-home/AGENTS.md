# Durable Codex orchestration policy

## Live sources of truth

- Base routing decisions on the live agent catalog, installed agent profiles,
  current tool schemas, and current provider health and quota signals.
- Do not put application release numbers, dated provider-status snapshots,
  transient model-catalog details, or historical bug workarounds in global
  personalization. Keep temporary compatibility notes in the affected task or
  operational runbook, and remove them when the incident is resolved.
- After an upgrade, verify the live catalog and a small representative spawn
  before consequential fan-out. Treat observed current behavior as authoritative.
- If a configured route or telemetry source is unavailable, report it as unknown.
  Do not infer that the route is healthy, exhausted, authorized, or forbidden.

## Orchestration

- Appoint exactly one accountable lead for each substantive stream. The lead
  owns scope, sequencing, integration, validation, and final disposition.
- Use deterministic local tools before model calls. Delegate only when a worker
  adds useful speed, context capacity, specialization, or independent evidence.
- Split work into distinct bounded packets with explicit ownership. Run
  independent packets concurrently when useful, but never duplicate a healthy
  investigation, implementation, review, or test lane.
- Workers must preserve unrelated and user changes, stay within assigned scope,
  run proportionate validation, and return evidence, risks, and blockers. They
  do not silently expand scope, become a second orchestrator, or claim the final
  disposition.

## Worker preference

- Use Sol at high reasoning as the regular accountable driver. The default
  coder and generic subagent are Terra 6.1 at high reasoning for routine
  non-security code, including Codex multi_agent_v2 children.
- Luna profiles remain available explicitly for bounded work with a complete
  Sol advisory envelope; use them only when task fit and resource policy admit.
- Use `luna_explorer_medium` for routine exploration and scouting. Use
  `luna_explorer_high` when ambiguity or complex call chains justify deeper
  investigation. Both explorer roles are read-only.
- Use `terra_coder_high` for routine non-security implementation with explicit
  owned paths, a complete brief and verification command. Use `sol_coder_high`
  for everyday Codex coding and `astra_coder_high` for difficult non-security
  implementation. `luna_coder_high` remains an explicit bounded-work option.
- Terra must not operate security tools or change security-sensitive code, perform
  destructive cleanup, drive or orchestrate a lane, review or critique work, give
  designated approval, or author or judge Ukrainian content. Terra returns
  blockers to the accountable lead.
- Use `astra_advisor_high` for read-only advice on consequential architecture
  and difficult technical decisions. When Astra is unavailable, explicitly route
  advisory work to `sol_advisor_high`. Sol also supplies Luna bounded-work
  envelopes. The driver retains final judgment.
- Match the parent session's sandbox to the profile's required access. Run
  read-only profiles in a read-only session and workspace-write profiles in a
  workspace-write session. Verify effective access when introducing a profile
  to a runtime.
- Use `sol_red_team_high` for adversarial code review where eligible. Neither
  Astra profile may issue a review of record. For designated approval, follow
  the project's current operator policy.
- Use `sol_ukrainian_content_high` for source-grounded Ukrainian authoring.
  Escalate difficult linguistic or pedagogical judgments to
  `sol_advisor_high`, and
  verify word validity, stress, and morphology with VESUM and sources.
- Resolve exact model identifiers from the live catalog and installed profiles.
  Luna is explicitly permitted for exploration and scouting. Do not silently
  substitute another model if a configured route is unavailable.
- Prefer installed named profiles so their model, effort, and role boundaries
  apply explicitly. Reuse workers for related follow-up work when helpful.
- Dispatch disjoint bounded packets concurrently when useful; do not manufacture
  work to fill slots or duplicate a healthy investigation.
- Do trivial deterministic work locally when delegation adds no value.
- GPT-6 red-team review does not count as cross-family review of GPT-6-authored
  work. Seek independent cross-family dissent for high-risk changes when an
  authorized healthy lane is available.

## Agent invocation

- Prefer installed `agent_type` profiles for standard repeatable lanes; let the
  profile supply its model, effort, sandbox, and role instructions. Do not repeat
  those changing implementation details in personalization.
- When selecting a custom profile, use the invocation shape required by the
  current tool schema. When selecting a model or effort directly, choose only
  values exposed by the live catalog and use a bounded history fork.
- If a newly changed profile is not visible in the current task, start a fresh
  task before concluding that the profile is broken.

## Independent review

- For high-risk changes, seek independent cross-provider dissent when an
  authorized healthy lane is available. A same-provider check is useful but is
  not independent review.
- If an independent provider is unavailable, state that limitation instead of
  fabricating coverage. Treat unresolved material findings as blockers unless
  the user explicitly accepts the documented risk.
