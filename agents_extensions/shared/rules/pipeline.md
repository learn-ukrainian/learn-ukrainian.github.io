---
paths:
  - "scripts/build/**"
  - "scripts/pipeline/**"
  - "scripts/audit/**"
  - "scripts/validate/**"
  - "curriculum/**/orchestration/**"
---

# Pipeline Architecture

<critical>

**V7 is the live build pipeline for tracks still on it** (`scripts/build/v7_build.py` driving `scripts/build/linear_pipeline.py`). The core A1–B2 rebuild (#8397) runs on the fresh-build engine (`scripts/build/fresh/`, `scripts/curriculum/`, `scripts/review/`) under its own contracts (`docs/epics/fresh-build-build-program.md`). v5/v6/v4/v3 files may remain on disk for forensic reference, but they must not be invoked, extended, or referenced as live policy.

## Pipeline policy authority

- **Module writer in V7: Claude / claude-tools or Codex / codex-tools — route by fit, not by a date-gate.** claude-tools is the current default on word-count and immersion adherence; the orchestrator-dispatched Claude lane (`.venv/bin/python scripts/dispatch.py dispatch --agent claude --model <model> --prompt-file <brief> --mode workspace-write --worktree` / `claude -p`) stays fully available. Cursor is excluded from every language seat (`model-assignment.md` LANGUAGE-LANES RULE). Decision card, fair-retest evidence and rollback triggers (invented `-ся` forms, wiki-path miscites, immersion >35%): [`docs/decisions/2026-05-06-writer-selection-codex-gpt55.md`](../../docs/decisions/2026-05-06-writer-selection-codex-gpt55.md). VESUM gate non-negotiable.
- **Wiki writer: Gemini, always.** [`docs/decisions/2026-04-26-reboot-agent-responsibilities.md`](../../docs/decisions/2026-04-26-reboot-agent-responsibilities.md) §1. `scripts/wiki/compile.py` defaults to `--writer gemini`; never pass `--writer=claude` for wiki rebuilds.
- **Pipeline reviewer: Codex** (`codex-tools`) for the per-dim LLM QG; cross-agent, no self-review (`SELF_REVIEW_DETECTED` audit gate enforces). Cultural and linguistic dimensions use the review-loop ukrainian seats, with no Claude seat. See [`docs/decisions/2026-04-26-reboot-agent-responsibilities.md`](../../docs/decisions/2026-04-26-reboot-agent-responsibilities.md) §2.
- **Reviewer-as-fixer policy: NO LLM regeneration during review.** Reviewer outputs `<fixes>` find/replace pairs, pipeline applies deterministically. Enforced by ADR-007 (`docs/decisions/2026-04-23-rewrite-strategies-kill-or-revert.md`) and the structural invariant test `tests/test_no_rewrite_contract.py`. V7's REVISE/REJECT path is fail-fast, no scoped regen — see [Phase 4 brief](../../.worktree-briefs/codex-phase-4-a1-20-exemplar.md).
- **Plans**: DRAFT → REVIEWED → LOCKED lifecycle. Review plan before content build.
- **Teacher reading before publication (all curricula):** Every page with Ukrainian text for learners goes through Gemini Neon's teacher reading (`scripts/review/teacher_read.py`, with the tutor text, the finished page and its plan), repair and re-read until nothing wrong is left, before the review of record and publication; CI refuses any new or changed learner page without a settled record in `plans/teacher-reads/`. New lives follow plans/workflow/life.json: one free teacher letter before the source comparison, no rereading.
- **CF before build (all curriculum content — CORE, seminar, upgrade, repair):**
  Independent cross-family exact-head CF must be **clear** (APPROVE, or
  COMMENT-bound `VERDICT: APPROVE` when GitHub rejects own-PR reviews) on the
  prep that the build depends on — plan, machinery, prompts, or prior fix —
  **before** starting a paid content build (`v7_build` / `--upgrade` / writer
  run). CF feedback → fix that surface → re-CF; do **not** rebuild while CF is
  still REQUEST_CHANGES / open. After a clear CF, build; built artifacts get
  their own CF before merge. Gemini self-adjust is not this gate.
  **Content/machinery PR landing:** CF review-fix on the branch **before
  opening any PR** / starting CI Gate (operator 2026-09-18; drafts still
  trigger CI) — see `workflow.md` § Merge policy.
  **Enforced:** `scripts/build/cf_preflight.py` via `v7_build` (clearance file
  `cf_clearance.json` / `--cf-clearance`, or GitHub exact-head APPROVE). Escape
  only with `--allow-no-cf-preflight` (logs a NOTE).

**An LLM must NEVER review its own work.** V7 writer-of-the-moment builds → non-writer reviews (usually Codex), enforced by `SELF_REVIEW_DETECTED` audit gate.

</critical>
