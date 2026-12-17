# NON-NEGOTIABLE RULES

All rules are hard requirements. Partial compliance = failure.

<critical>

## Quick Reference

Coverage and teaching adequacy apply to every workflow (rule 1).

| When... | Do this |
|---|---|
| Building content | Teach every objective and content point accurately, with explanation, worked examples, practice and feedback |
| Coverage or evidence gap | Identify the unsupported objective or missing evidence and route it to source research or versioned plan review; never invent or pad |
| Audit gate shows ❌ | Fix it. ALL gates must be GREEN or the module fails |
| Fixing a module | Follow the current build correction or module-completion contract (rule 4) |
| Reviewing content | Cite SPECIFIC examples from the text, or the review is invalid (rule 6) |
| Plan can't be met | STOP building. Report to user. Propose new plan version (rule 7) |
| Review verdict REVISE | Follow the owning workflow’s repair budget and obtain fresh review evidence (rule 4) |
| Creating JSONL/data | Add ingestion flag + update tracking doc in SAME commit (rule 11) |
| Making any verifiable claim | Run a tool — VESUM/Monitor API/grep/etc. (rule 12) |

</critical>

---

## 1. Coverage and teaching adequacy

<critical>

Accept content when every plan objective and content point is taught accurately, with sufficient explanation for the intended learner, useful worked examples, and aligned practice with feedback. Require explicit connections between ideas and explanations of unfamiliar terms, steps and reasoning. Reject missing coverage, unsupported claims, repetitive padding, decorative digressions, dry lists replacing teaching, and compression that forces learners to infer untaught connections. Judge length by what the teaching requires; neither reward nor penalize a word count.

This criterion binds legacy modules and core fresh-build lessons alike. Use source-backed necessary pedagogy; never invent facts, interpretation or examples to fill space. An unsupported objective or evidence gap requires a specific report and source research or versioned plan review. Length alone is never a reason to expand, trim, accept or reject content.

Activity, type-variety and vocabulary requirements in rule 2 retain their legacy scope; fresh-build lessons follow their own contracts (rule 4). Naturalness, source fidelity, practice and plan-file protections remain binding.

Executable length gates and stored sizing metadata are migrated separately under #12256 AC-02 and AC-03. This guidance changes neither their current runtime behavior nor plan data. Report a length-only runtime failure as migration evidence; do not pad, change a locked plan or bypass a check to satisfy it.

</critical>

---

## 2. Audit Gates — ALL Must Pass

ALL gates must be GREEN (✅) or the module FAILS.

| Gate | Requirement |
|---|---|
| Teaching adequacy | Full objective/content-point coverage, sufficient explanation, worked examples and aligned practice with feedback |
| Activities | ≥ minimum count for level |
| Unique_types | Sufficient variety |
| Vocab | ≥ minimum vocabulary for level |
| Naturalness | ≥ 8/10 |

Fix every failing gate. No exceptions, no "good enough."

---

## 3. Section coverage and comprehensibility

Teach every section's contracted content points where the plan places them. Make connections explicit, explain unfamiliar terms and reasoning, and use worked examples before aligned practice. Tables and lists organize material; they do not replace necessary teaching. Segment prose where the learner needs a pause or a new step, without sentence, paragraph or section word quotas.

Repair genuine coverage and explanation gaps with sourced pedagogy. Identify unsupported objectives and missing evidence for research or versioned plan review. Never fill a section with repeated prose.

---

## 4. Build Corrections and Module Completion

V7 (`scripts/build/v7_build.py` and `scripts/build/linear_pipeline.py`) is the live
pipeline for tracks still on it. The core A1–B2 rebuild (#8397) runs on the fresh-build
engine (`scripts/build/fresh/`, `scripts/curriculum/`, `scripts/review/`) under its own
contracts (`docs/epics/fresh-build-build-program.md`). The linear pipeline owns its
bounded deterministic correction proposals; it does not expose a general LLM rewrite or
regeneration loop. Follow the [`build-monitoring` skill](../skills/build-monitoring/SKILL.md)
when launching or watching V7 builds. Old v5/v6 files remain forbidden as before.

V7 module completion follows [`track-completion`](../skills/track-completion/SKILL.md),
which owns the durable lifecycle ledger and repair budgets. Its canonical
[`post-build-review`](../skills/post-build-review/SKILL.md) remains read-only.
Repair the owning source and obtain fresh review evidence through that workflow;
do not substitute a historical build-loop budget for the current completion contract.
Core fresh-build modules complete through the fresh-build runbook
(`docs/epics/fresh-build-build-program.md` §5), not `track-completion`.

**Reviewer fixes are bounded patches, not rewrites.** Per-dimension reviewers
return structured JSON findings and never rewrite content. When a Python QG gate
fails, the bounded correction step (`render_reviewer_correction_prompt` in
`linear_pipeline.py`) asks the reviewer-as-fixer for one `<fixes>` block of
`<find>/<replace>` or `<insert_after>` entries, each replacement at most 6 lines
**and** 240 characters (`_validate_reviewer_fix_shapes`); the pipeline validates
and applies them deterministically and records what applied. Patch the root cause
rather than rewriting sound content, and take word counts from the deterministic
counter, never from reviewer estimates.

---

## 5. Quality Standards

| Requirement | Threshold |
|---|---|
| Review score | 9+/10 target (8+ minimum PASS) |
| **MIN-score gate** | **`min(dim_scores)` ≥ 8 to PASS, not weighted average.** A single failing dim fails the module. <8 → REVISE; <6 → REJECT. See `docs/best-practices/strict-reviewer-persona.md`. (Threshold dropped from 9 to 8 by user 2026-04-23.) |
| Russian ghost words | Zero (кот → кіт, хорошо → добре) |
| Dialogues | Natural situations from textbooks — not invented. Someone searches for keys, not interrogation. |
| Vocabulary | All words VESUM-verified. Writer generates словнік YAML with contextual translations. |
| Plans | Must have `references` (textbook + ULP links). No plan ships without references. |
| Stress marks | Added by deterministic annotator AFTER review, not by writer. |

Rewrite any text that fails naturalness. No robotic or disconnected prose.

**Reviewer architecture (load-bearing, user-stated 2026-04-23):** Each review dimension runs as an INDEPENDENT model call with its own strict persona — no single-pass multi-dim bundling. Aggregator takes MIN, not weighted average. Persona reference: `docs/best-practices/strict-reviewer-persona.md`. **Do NOT design new review prompts that bundle dims into one pass with a weighted average — that pattern is rejected.**

---

## 6. LLM Self-Validation — Cite Evidence or It's Invalid

Reviews must cite SPECIFIC examples from the actual content.

**FAKE:** `✅ PASS | High-style analytical register with historical terms.` — no evidence, invalid.
**HONEST:** `✅ PASS | Case endings correct ("Данилом Галицьким" — instrumental). Aspects: "зумів об'єднати" (pf), "прагнула" (impf). No Russianisms.` — cites real examples.

Every review must: read content first, verify grammar with examples, list vocabulary found, check facts with evidence. No evidence = failed review.

---

## 7. Plan Versioning (Architecture v2.1)

Plans in `plans/` are the source of truth. They require user approval to change.

> `plans/{level}/{slug}.yaml` → VERSIONED (immutable without approval)

**When build can't meet plan:** STOP → report "Plan requires X but Y isn't achievable because Z" → propose new plan version → user approves → write the new plan with an incremented `version` field. Prior versions live in git history (`git show HEAD:<path>`), not tracked `.bak` files.

**Never** silently modify plan files or stage plan `.yaml.bak` files. Existing sizing fields are not teaching targets; do not change locked metadata to fit an output.

**Exception**: The pipeline may auto-fix plan `vocabulary_hints` entries that fail VESUM verification. Changes are version-bumped and logged in `plan_fixes`. Content outline, objectives, and existing plan metadata remain immutable without approved versioned revision.

---

## 8. Batch Fixes Within Module

When fixing a module, diagnose ALL issues first, fix ALL at once, verify ONCE.

**Wrong** (O(3N) tokens):
```
Read → Fix A → Audit → Read → Fix B → Audit → Read → Fix C → Audit
```

**Correct** (O(3) tokens):
```
1. DIAGNOSE: Read review findings + audit results
2. EXECUTE: Apply ALL fixes in ONE pass
3. VERIFY: Re-enrich + re-review ONCE
```

---

## 9. Activities Test LANGUAGE, Not Content

Activities practice Ukrainian language skills, not subject knowledge.

### 9a. Content-heavy modules (HIST, BIO, ISTORIO, LIT, RUTH, OES)

**Golden Rule:** Can the learner answer without reading the Ukrainian text? If YES → rewrite it.

| Pattern | Verdict |
|---|---|
| "У якому році..." (dates) | ❌ Tests content recall |
| "Хто був..." (names) | ❌ Tests content recall |
| "Згідно з текстом, як автор..." | ✅ Tests comprehension |
| "У тексті модуля автор характеризує..." | ✅ Tests comprehension |

### 9b. ZNO-format activities (EXEMPT from 9a)

ZNO activities test language mechanics directly — наголос, фонетика, орфографія, морфологія. These are standalone language skill tests exempt from 9a.

---

## 10. Complete The Work — No Tech Debt

Every operation must be finished end-to-end in the same commit:

| When you... | You MUST also... |
|---|---|
| Create JSONL data | Add ingestion flag to script + update `DICTIONARY-PIPELINE-STATUS.md` |
| Write plans | Add references (textbook + ULP links) to every plan |
| Build a module | Verify MDX renders correctly (not empty, has all tabs) |
| Fix a bug | Verify the fix with the existing test or tool that covers it; add a test only when the CTO approves that specific test |
| Close a GH issue | Verify ALL acceptance criteria, not just "most" |

"For now", "batch job for later", "flag for human" = failure. If it needs doing, do it NOW.

---

## 11. Tool-grounded claims — deterministic over hallucination (TOP PRIORITY, 2026-05-09)

<critical>

**Every verifiable claim must be backed by a tool call.** The pre-trained guess feels right; it's wrong often enough to break Ukrainian curriculum, code, and orchestration. Skipping the tool = hallucinating with confidence.

The project has VESUM (6.7M forms), СУМ-20, ВТС, Грінченко (67K), ЕСУМ, Monitor API, full code corpus, deterministic scripts. **Use them.** (СУМ-11 is closed to agents, and no tool opens it, because it was made under Soviet occupation to push Ukrainian toward Russian.)

| Domain | Don't recall — run | |
|---|---|---|
| Ukrainian word | `mcp__sources__verify_word(s)`, `verify_lemma`, `check_modern_form` |
| Russianism / surzhyk | `mcp__sources__search_style_guide`, `check_russian_shadow` |
| Heritage defense | `mcp__sources__search_heritage` |
| Definitions / short meaning | Read the matching ULIF `sense_gloss` via `query_ulif_records`. For gaps, use `query_sum20`, then named ВТС (`query_slovnyk_me`, `dict="vts"`). A СУМ-20 miss says nothing about the word. |
| File contents / signatures | `Read`, `grep` / `ugrep`, `wc` |
| Build status / module gates / git state | Monitor API at `localhost:8765/api/...` |
| Word counts | `scripts/audit/audit_module.py` + `config.py` |
| Stress marks | Use the applicable ULIF reading from `verify_stress` / `verify_stresses` or `query_ulif`. Check the reading's source. Use `query_sum20` for an accented headword when ULIF has no applicable reading. |
| Test pass / lint clean | `pytest`, `ruff check` |

**Decision test:** if you introduce a number, name, path, SHA, or Ukrainian word that wasn't in your very recent tool output and you didn't run a tool to confirm — STOP, run it.

**Exempt (creative output):** narrative writing, dialogue invention from textbook situation, design proposals, brainstorming. But every CLAIM about an artifact inside that creative output is still tool-backed.

Apply the [Ukrainian source rules by facet](ukrainian-linguistics.md) for dictionary precedence. The [tool-grounding examples](../../../docs/best-practices/deterministic-over-hallucination.md) describe the general evidence requirement for all agents.

</critical>

---

## 11a. Blocker claims — the four-line template (TOP PRIORITY, advisor ruling 2026-08-05)

<critical>

Rule 11 governs whether a tool produced a claim. It does **not** govern whether the sentence says
more than the tool result said — and that gap has its own failure mode.

A claim of **incapacity** — "I can't", "I'm blocked", "this needs your permission", "access is
denied" — is the worst place for that gap, for a structural reason: **a wrong fact gets caught
downstream by gates and tests, but a wrong blocker is never tested.** Its whole function is to stop
work and hand the problem to the operator. Nothing catches it except the operator's attention.

**A refusal is a fact about one exact command string, never about a capability.**

Incident that produced this rule (2026-08-05, hramatka lane): the driver ran
`ssh -o BatchMode=yes hramatka 'hostname; uname -a'` and it **succeeded**. Later one command —
`ssh hramatka "... sudo -n ... register_review_record ..."` — was refused by the permission
classifier. The driver then told the operator, twice, that it needed permission "to run `ssh` to
the hramatka host", and that this blocked a queue of six PRs. That was false. SSH was never
blocked. The disproof was already in the same transcript when the false claim was made. No new
evidence was needed — only the discipline to look at evidence already held.

**Every blocker claim MUST carry all four lines. No line may be omitted.**

```text
BLOCKED:     <the verbatim command that was refused or failed>
ERROR:       <the literal error / refusal text, quoted, not paraphrased>
STILL WORKS: <output of a probe showing the surrounding capability is intact>
ASK:         <the narrowest grant that unblocks — must match BLOCKED, not a category containing it>
```

`STILL WORKS` is the load-bearing line. It forces the discriminating test that separates "one
`sudo` write was refused" from "ssh is blocked". In the incident above that line could not have
been filled in honestly, which would have exposed the error before it reached the operator.

**ASK must not widen.** If `BLOCKED` is one `sudo` subcommand, `ASK` is that subcommand — not
"ssh access", not "host access", not any category containing it.

**Before asserting a capability is gone, run the cheapest probe of that capability.** If a probe of
it already succeeded earlier in the session, the claim is refuted — say so instead of asking.

**Operator audit is one glance:** any missing line ⇒ reject the claim unread. A fabricated quote is
falsifiable against the transcript in seconds.

**Honest limit, stated rather than hidden:** no hook can verify that a quoted line is *accurate*.
Enforcement makes the format mandatory; the format makes a fiction falsifiable at a glance; the
glance is the real verifier. This reduces recurrence — it does not eliminate it, and no mechanism
will. Treat a violation as grounds to pull the lane, not as something to argue about.

</critical>

---

## 11b. The orchestrator orchestrates — design and code belong to the lanes (HARD, operator 2026-08-06)

<critical>

The operator pays for a fleet of subscription lanes. An orchestrator that implements work itself
loses that money **twice**: a paid lane sits idle, and the most expensive seat burns quota doing
what a cheaper one was already bought to do. This is not a style preference — it is the economics
the fleet is built on.

**Belongs to the orchestrator, and is not delegatable:**
deciding *what* to build · routing and dispatch · verifying claims (re-probe, mutation-check) ·
judging a cross-family review · merge decisions · UA linguistic verification via `sources`.

**Belongs to the lanes, always:**
the **design**, the code, and **fixes to review findings — those return to the lane that authored
the branch, however small the fix.** There is no line-count threshold: an idle lane plus an
orchestrator writing implementation is a violation regardless of size.

**Two stages for anything with a real design choice.** The lane returns a short design note first —
what it proposes, what it cannot do, alternatives rejected, how it could be bypassed — posted to the
issue. That gets an independent cross-family review. Only then does implementation start.
Genuinely mechanical work (a rebase, a pin bump) skips stage one; forcing a design round there is
ceremony, and ceremony has already cost this project real time.

**A brief states the problem, never the solution.** It carries: the problem, the constraints, the
acceptance criteria, the evidence required, and what is out of scope. It does **not** carry file
names to change, code shapes, or a described end-state implementation. A brief containing those has
done the lane's thinking for it, and reduces a paid engineer to a typist.

**Auditable, so the operator never has to argue about it:**

| Check | Violation looks like |
| --- | --- |
| Read any file in `batch_state/briefs/` | It names files to change, code shapes, or an end-state implementation |
| `git log` on a lane's branch | Orchestrator commits on a branch it did not author |
| Lane status at the moment of an inline edit | A lane was idle and available |

**Why the artifact matters more than the rule:** rule 11 already existed and a blocker was still
overstated; the operator contract already said "whole-fleet utilization" and the orchestrator still
went solo for an hour. A promise is worth nothing here. A brief is a file that can be read in ten
seconds, and `git log` shows who typed. Enforce on the artifact, not on intent.

</critical>

---

## Enforcement

Negotiating requirements down, skipping audit gates, producing under-length modules, shipping without references, leaving incomplete work, giving up before PASS, **or making verifiable claims without running the tool** = task failure.
