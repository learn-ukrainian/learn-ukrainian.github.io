# Fresh lesson-based build — the build program (hand-over from design to the build orchestrator)

> Sub-epic #8397 (parent #7994). Written by the curriculum-upgrade design seat, 2026-09-22, as the
> hand-over of the design phase. Status: **design complete for A1 build start; the operator's three decisions
> of §6 are taken (2026-09-22).** Everything below is a pointer to a frozen brief or an accepted document; this file
> adds the order, the dependencies, the routing constraints and the acceptance per package. It does
> not restate the contracts. Read the requirements, the plan schema and the two contracts first:
> [`fresh-build-requirements.md`](fresh-build-requirements.md), [`fresh-build-plan-schema.md`](fresh-build-plan-schema.md),
> the writer contract (#8431, body r3), the review contract (#8430, body r4).

> **Governing plans (`dec-022`, owner decision 2026-12-15; supersedes `dec-021` / `a1-cut-plan.md`).**
> [`plans/a1-plan-v4.md`](../../plans/a1-plan-v4.md) (65 lessons, provisional count) and
> [`plans/general-plan-v4.md`](../../plans/general-plan-v4.md) replace [`a1-cut-plan.md`](a1-cut-plan.md)
> (`dec-021`, 2026-12-07) as the plans in force. The published A1 course (`/a1-v1/`) stays published
> and unchanged, and building lessons under the new plan has not started. Every current adapt-mode
> writing, review and safety rule stays in force until its change is separately approved
> (`plans/general-plan-v4.md` §7 proposes trial rule changes; it does not enact them). For A1, the
> position 8 pilot runbook (§5), its plan stage for positions 1–7 and the fresh-build A1 plans
> (`introduction-to-ukrainian` v26/v27, the module 2 wave) remain retired and kept as reference only.
> The rules of §3 bind A1 unchanged, including rule 4 (a contract change goes to two independent
> seats before implementation) and rule 7 (module acceptance). A2–B2 rules stay in force until
> separately approved.

> **Quality path (owner decision 2026-12-18).** §8 separates the North Star pieces from the normal
> build path: which reviews, scores and owner decisions each needs before work advances.

## 1. What the build orchestrator inherits

| Layer | Artifact | State on `main` (verify with the tool) |
| --- | --- | --- |
| Requirements R-01…R-35 | `docs/epics/fresh-build-requirements.md` | accepted by the operator 2026-09-21 |
| Plan and evidence schema | `docs/epics/fresh-build-plan-schema.md` | revision 8 accepted; **revision 9** (this hand-over's docs PR) adds the fields the contracts need (§2 of this file) |
| Arcs A1, A2, B1, B2 | `docs/epics/fresh-build-{a1,a2,b1,b2}-arc.md` | all four accepted by the operator 2026-09-21; only A1 has its generated `_arc.yaml` |
| Writer contract + style card | issue #8431 body, r3 | two independent seats (AGY r1, Codex r2) folded in; **accepted by the operator 2026-09-22** |
| Review contracts (plan + lesson) | issue #8430 body, r4 | two independent seats (AGY r2, Codex r3) folded in; **accepted by the operator 2026-09-22** |
| Word-store primitives | `scripts/curriculum/evidence/{codes,sources,tags,lock,registry}.py` | merged (PR #8450, #8413 A1 part 1) |
| Arc loader + generator (a1) | `scripts/curriculum/arc/` | merged (#8411) |

Every other package is a **brief**: a frozen text on the issue it belongs to, with its sha256 in the comment that posts it, reviewed by at least one independent seat with tools before it was frozen. The orchestrator dispatches briefs; it does not redesign them. When a brief is wrong about the repository, the fix is a revision of the brief (a comment with a new sha256), not a silent deviation by the worker.

## 2. Work packages in dependency order

Legend — **lane**: `language` = a sanctioned language lane only (Claude, Codex, Gemini/AGY, Grok — LANGUAGE-LANES rule), `any` = any lane the live routing allows; **CF** = the cross-family review of record at the exact head; **gate** = the deterministic proof the PR must show.

| WP | Package | Brief (frozen text) | Depends on | Lane | Acceptance |
| --- | --- | --- | --- | --- | --- |
| 01 | Plan v2 schema + single-plan `plan-validate` (#8412 Brief A) | #8412 comment 5766341201 (Brief A) + the revision-8 change (comment 5769009637) + the revision-9 change (comment 5773059129) | — | any | fixtures per rule; CLI in a clean env |
| 02 | Cross-plan rules, grammar registry, scope sidecar, `--strict`, CI (#8412 Brief B) | #8412 comment 5766341454 | 01 | any | the `--all --strict` job green on a fixture level |
| 03 | Word store builder + `words-verify` (#8413 A1 part 2) | #8413 Brief A1 r3 (comment 5769198671, sha256 `8ea74268a01dd3d7`); dispatch header = #8413 comment 5773001736 and §4 of this file | — (part 1 merged) | language | dry run on five real A1 lemmas; determinism test |
| 04 | Module evidence pack + `pack-verify` (#8413 A2) | #8413 comment 5769383696 (r2, sha256 `5397f67b91acc40f`) | 03 | language | a quote whose chunk id moved passes; a changed quote fails |
| 05 | Arc generator modes a2/b1/b2 + band mapping (#8424) | #8424 comment 5773049943 (r3, sha256 `dcfb663fd4b2ce8c`) | plan schema r9 (the B1/B2 §7 tables) | any | `--check` green for four levels; `load_arc("a2")[0].band_key == "a2-bridge"` |
| 06 | Standard mapping corrections; compliance gate and plan-review treat the Standard as a floor (#8404) | #8404 body (the issue is the spec) | — | language | the AC list on the issue |
| 07a | Learner state, Part 1: planned state, base-layer contract, lesson immersion band (#8414) | #8414 comment 5773261200 (r4, sha256 `1f701dbef7b36280`), Part 1 | 01, 03, 05, plan schema r9 | language | config pin test; seven-knee band test |
| 08 | Token resolver: classification, narrowing, constrained questions, receipts (#8413 Brief B) | #8413 comment 5773128486 (r2, sha256 `dbd14390877cf7de`) | 03, 07a | language | the ULP lesson 10 replay numbers reproduced |
| 07b | Learner state, Part 2: observed index, inventory gate (#8414) | #8414 comment 5773261200 (r4, sha256 `1f701dbef7b36280`), Part 2 | 07a, 08 | language | gate fixtures; observed index byte-stable |
| 09 | Per-lesson evidence lock (#8413 Brief C) | #8413 comment 5773049727 (r3, sha256 `5e1c724051f34592`) | 01, 03, 04 | language | `--diff` names exactly the citing lessons |
| 10 | Base-layer request file `evidence/a1/_base.request.yaml` | #8414 r4 (comment 5773261200) §"The base layer" — the rule; the lane writes the file from it | 03 | language (writes planning data, reviewed cross-family like a plan) | built by `build-words`; every line has its closed-class note |
| 11 | Engine E1: draft schema, level-schema additions (`explanation`, `error_ref`), style cards | #8397 comment 5773128681 (E1–E3, r2, sha256 `1f8b3d84b0a527bd`) | plan schema r9 | any (E1 schemas); language (the cards) | a valid draft per level validates; cards' exemplars are sourced |
| 12 | Engine E2: prompt, rendered-prompt check, preflight, immersion payload, writer call | same brief | 11, 07a | language | preflight gap report; rendered prompt with hash |
| 13 | Engine E3: assembler, expanded document, check runner, state files, module build | same brief | 12, 07b, 08, 09 | language | check runner on a fixture module; `verify_shippable --astro-build` |
| 14 | Review R1: review schema, active validator, receipt ledger | #8430 comment 5773128901 (R1–R3, r2, sha256 `48d4e5762638f5fa`) | #8456 harness answer | any (ledger = harness work) | a fabricated receipt is rejected |
| 15 | Review R2: reviewer prompts, module digest, layer assignment, budgets, settle task | same brief | 14, 07b, 13 | language | fix-loop report with a terminal transition |
| 16 | Review R3: seeded-defect planting, adjudication, scoring, runner | same brief | 15 | language (third-family planter and adjudicator) | a seed is deterministic-green or a gate test; report with intervals |
| 17 | Per-lesson practice deck generator + `practice` gate (#8407) | #8407 body | 03, 13 | any | deck consumed by the existing components |
| 18 | Atlas on-demand entry + `atlas-link` gate (#8409) — **Atlas lane** | #8409 body | #8400 identity | Atlas lane | the AC list on the issue |
| 19 | Practice Hub module feed (#8408) — **Atlas lane** | #8408 body | 17 | Atlas lane | the AC list on the issue |
| 20 | `/a1/` landing, module pages, lesson routes, archive link | #8397 comment 5773050121 (r3, sha256 `40923a7c7fef8caf`) | 13's frontmatter keys | any | `--check` green; Astro build with 0 and 1 built |
| 21 | Publication-right field on the source registry + `pack-verify` check (writer contract §1a) — **corpus lane** | writer contract #8431 r3 §1a (the requirement); a short brief is the corpus lane's to write from it | 04 | corpus lane | a `quote` from a source without the field is a gap |
| 23 | R-19 in place: `fill-in` (required 2–4 store-generated form options, `mode: form-choice | orthography`, no free typing inline at A1–A2) and `true-false` (post-text only, required text-citing explanation); `explanation` required on both; explanation register by level; `FillIn.tsx` chips as tap buttons, `TrueFalse.tsx` shows the explanation; `activity-pedagogy.md` rows; `linear_pipeline.py` explanation set | #8397 comment 5773129143 (the decision card, r2 — its "Recommendation" section is the spec; operator: "improve them") | 11 (E1 schema additions) | any (schemas, components); language for the pedagogy-doc wording | schema fixtures; component tests; `plan-validate` rejects `true-false` outside a post-text step |
| 24 | `lesson-review` skill for fresh-build lessons, replacing `content-review` for them (v1 and seminars keep the old skill) — the skill is a thin wrapper over WP 14–15 (manifest, prompt, validator, ledger); source `agents_extensions/shared/skills/` only | review contracts, deliverable (h); operator go 2026-09-22 | 14, 15 | any | the skill runs the validator and refuses a review without receipts |
| 22 | Position 8 pilot: word store, pack, plan, plan review, measurement, canary, lessons, recap, review, LU QA sweep (#8425) | §5 of this file (the runbook) | 01–16 (07a, 07b), 20, 21, 24 | driver + language lanes; LU QA observer once the module is live | `/a1/things-have-gender/` built, gates green, module verdict APPROVE, settle items counted, LU QA sweep triaged |

Follow-ups outside these packages: the grammar checker of writer contract §7 row 10
(an implementing brief after real drafts exist), and the arc's structured grammar/vocabulary
columns (#8412 comment of 2026-09-21: option (b), after the first two or three plans).
Fresh lesson payloads omit module structural minimums at every level (#10105, #10132).
Any A2+ lesson-minimum calibration remains separately owned by curriculum-upgrade and
requires scoped approval. A1 advisory band calibration and learner pilot proof remain held under #10110.

## 3. Rules the orchestrator drives by (binding, from the design)
1. **Nothing typed.** Every Ukrainian string in evidence, a store, a lesson or a page is a tool copy or the writer's resolved text (R-35, #8413 rule "the builder copies; it never writes", #8431 principle 2). A worker that types a form, a stress or a gloss has broken the design; the fix is at the layer that let it happen.
2. **Language lanes only** for anything that judges or produces Ukrainian — including the resolver, the inventory gate, the engine's E2/E3, the reviewer prompts, the settle task, the seed planter and the base-layer request file. Budget-based dispatch substitution is retired; select an explicit qualified language lane (#8449). Reviewer seats must be dispatched in a mode where the `sources` MCP works (#8456).
3. **Cross-family review at the exact head before any PR**, then CI Gate green on that head, then enqueue; never `--auto`, never a draft PR during the fix loop; `merge_closeout <N> --apply` after MERGED (drive-epic §7, §7a).
4. **Briefs are frozen texts.** A worker quotes back every choice the brief left open; the orchestrator settles it by a brief revision (new sha256), not in chat. A material change to a contract (#8430, #8431, the plan schema) is a design change: it goes back to the design seat or the operator, with two independent seats, before implementation.
5. **Operator decisions are constants with dates**: the review measurement numbers (22 per dimension, 30 clean, 1 in 30, 1 in 10), the two-regeneration and 2N budgets, "an unsupported claim holds the module", "any form of an allowed lemma", the immersion numbers of R-30. They live in config with the date beside them; nobody re-tunes them in a PR.
6. **Pages deploys only on the operator's present-tense GO** (drive-epic §7-rollout). "Built and green in a worktree" is not done; the learner URL on `/a1/` after his GO is.
7. **Module acceptance gate for the pilot** (carried over from #8236, the operator's own method): the pilot module does not land until he has accepted it — two read-only reads of the whole module by two families, then his acceptance. After the pilot, he does spot reviews; review at scale is automated by the review tooling (WP 14–16) and the LU QA sweep.

## 4. Dispatch header for WP 03 (word store part 2)
The frozen prompt of the previous session (part 1 merged as PR #8450, `a33c5abb1c`) is Brief A1 r3 with this header: *Part 1 is on `main`; implement `words.py`, `verify.py`, the CLI and the remaining tests; monosyllables are gated before the oracle; CEFR exact match only; branch `<lane>/impl-8413a1-part2` by that exact name (the brief's own "Commit and push" names part 1's branch — this header overrides it); push `HEAD:refs/heads/<lane>/impl-8413a1-part2` explicitly if the remote is behind; no PR.* Routing note from the design seat's last attempt (2026-09-22): Codex weekly was at 13 %; Claude `claude-fable-5-1 --mode workspace-write --worktree` was the cooler eligible seat; review of record then AGY or Codex. Reads: `fleet.usage show` before choosing.

## 5. Position 8 pilot — the runbook (WP 22, issue #8425)
In this order; each step's artifact is checked by the tool named before the next starts.

**Order of the plan stage.** R-24's "plan → evidence pack" is realised in two parts: the arc row fixes the module plan's job and scope first; the pack is built for that scope; then the plan's lessons are written citing the pack's record ids (a plan cannot cite evidence that does not exist yet); plan review promotes the pack lock into the plan. Positions 1–7 go through this whole plan stage, in order, **without building any lesson**, so that the cumulative learner state entering position 8 comes from reviewed plans; the `--allow-missing-prior` waiver is not used.

1. **Base layer and word store** (once for the level, before any plan): WP 10's request file → `build-words a1 --request …` → `words-verify a1` green; count the `pending` forms and the `unresolved` records; the operator's expectation is that ULIF-sourced stress is absent today (`homonym_checked = 0` everywhere) and the trie covers most A1 forms — quote the numbers.
2. **Plan stage, positions 1 to 8 in order.** For each position:
   a. **Evidence pack** from the arc row (its job, skills and scope in `_arc.yaml`) → `pack-verify` green → **provisional lock** (review contract, Contract 1 timing).
   b. **Module plan** in the v2 format — as many lessons as its content needs (R-02); the arc's estimate is not a target; the last lesson is the recap — written by a language lane from the pack and the arc, with the operator's decisions record; `plan-validate --provisional-pack --write-scope` (writes the generated scope sidecar) → `plan-validate --provisional-pack --write-report` green.
   c. **Plan review** (Contract 1) by a cross-family language seat with the full manifest; on APPROVE the pack lock is promoted into `evidence_ref` (`plan-promote`).
   d. `plan-validate --strict` green on the promoted plan.
   Positions 1–7 stop here. Position 8 (`things-have-gender`) continues with step 5.
5. **Reviewer measurement** (WP 16): the first seeded set for the lesson reviewer seat — from *built* lessons, so this step interleaves with 7: the canary lesson and the contract fixtures are the first seed material; the operator sets the threshold after the first report; the held-out confirmation set is frozen before that.
6. **Canary and writer selection**: the same frozen canary prompt goes to GPT-6 Sol @ high and Gemini 3.8 Flash, lessons 1 and 2, two drafts each, scored by checks 0–11 and a blind Claude Fable review under Contract 2; the writer is decided by the rule fixed before results — Sol is the default unless Gemini is clearly better on the judged A1 voice and no worse on the deterministic scores. The chosen writer's lesson 1 draft (#8431 §8.3) passes checks 0–11 with at most one regeneration, reviewed under Contract 2 by a seat that has passed the measurement; on a second failure of the same check, stop and fix the layer.
7. **Lessons 2…N−1**, then the **recap** from the built lessons; module digest per lesson; reviews per lesson; the fix loop with its budgets; settle items counted and reported per module (the operator expects near zero).
8. **Module verdict** computed; two read-only reads (rule 7 of §3); the operator accepts. The module verdict passes `fixloop verdict --check` (also wired into `scripts/build/fresh/cli.py build --module` completion, #8774 r5) before the content PR opens. `build_arc_landing.py` (WP 20, step 9) runs that same freshness recomputation before it trusts a module's `APPROVE` toward the `reviewed` landing state, whenever a findings database is present to check it against; CI has no database (`batch_state/` is gitignored), so there it trusts the committed landing as-is — it was generated locally, where this check already ran (#8774 r6).
9. **Landing** (WP 20) shows the module as `reviewed`; Pages only on his GO.
10. **LU QA sweep of the published module** (operator 2026-09-24: Grok Bot "LU QA" tests pages and activities, as it already does for Atlas and practice). After the Pages GO, once the deployment has succeeded and the public module URL is verified live (§3 rule 6), the driver drafts a `[qa-request][LU QA]` issue (labels `task`, `qa`, `observer:lu-qa`; template: #8686) and the operator assigns LU QA to it. Scope: `/a1/` landing, the module page, every lesson route and all four tabs (Урок, Словник, Вправи, Ресурси), every activity exercised start → correct and wrong answer → feedback/explanation → result → retry, audio and resources links, desktop, narrow mobile and keyboard. Denominator: lessons × tabs and activities × items inspected, with untested surfaces listed. Each finding is a linked, labeled issue; Ukrainian word, stress and morphology findings stay **suspected** until a language lane checks them against VESUM and the `sources` tools. The driver triages each finding to its layer (renderer, engine gate, pack, word store, plan, or writer prose — the provenance file names it), and a defect a gate could have caught becomes a gate issue. LU QA is an external observer: not a review of record, not a fleet seat, no merges or deploys (`docs/runbooks/grok-bot-qa-observer.md`). The module is complete only after the sweep report is triaged and every finding is fixed or explicitly accepted by the operator on its issue.
Calibration outputs of the pilot, recorded on #8425: the share of tokens that needed a constrained question, the untaught-forms share per lesson, settle-item count.

## 6. The operator's decisions (2026-09-22, his words)
1. **R-19 — "i did not want to retire fill-in and true-false but improve them"** → the in-place redesign is decided; it is WP 23. Background: the decision card is #8397 comment 5773129143 (r2, sha256 `39e3f785ebab4b8c`), written after the cross-family discussion (design seat's r1 proposal; AGY's tooled critique, comment 5773123014). **Recommended: constrain and specialise `fill-in` and `true-false` in place** (`fill-in` with required 2–4 store-generated form options and an A1 orthography mode, no free typing inline at A1–A2; `true-false` only as a post-text check with a required, text-citing explanation; explanation register by level). Rejected: retire-and-replace with a new `choose-the-form` type. The pilot can run under the current allowlist; A1 plans at volume should not be written before this is decided.
2. **Replacing the `content-review` skill** for fresh-build lessons (#8430 deliverable (h)) — **"go"**; it is WP 24 (an agent-system change, done with his go on record).
3. **The two contracts** (#8430 r4, #8431 r3) — **"i accept and we will improve it if needed"**; their status lines record it. A later improvement is a design revision with two independent seats, as before.

## 7. Residual the design seat leaves, plainly
- No package has been implemented beyond #8413 A1 part 1; the numbers in the contracts that come from measurement (question rate, settle-item counts, reviewer recall) are unknown until the pilot.
- The grammar checker (writer contract §7 row 10) is undecided by design: it is decided from real drafts.
- The arc data carries structured inventory for letters only; grammar and vocabulary scope in rule 5 of the plan schema stay `not_checked` until the arc gains columns (after the first plans).
- Harness gap #8456 (Codex read-only cannot call the MCP) blocks Codex as a review seat until answered.

## 8. North Star pieces and the normal build path (owner decision, 2026-12-18)

Authority: owner decision of 2026-12-18, 09:28–09:31 UTC (`message_b2a8854a5b1640008f3e5c864faa43d4`), as corrected at 09:35 UTC (`message_5718d31495374917b24ec82102eb4097`), with the content convergence rule (`message_506d13b6576d4afaa377e37dbd36c6bd`). A **North Star** here is a finished representative piece that shows the quality the rest of its group must reach. It is not the mission document [`docs/north-star.md`](../north-star.md). This section nominates no pieces and starts no build.

**Selecting North Stars.** Each group nominates four to six pieces, never more than six, spread across the group's progression and its lesson kinds (first, ordinary, review, culture). The owner approves the selection before any of them is built. There are four groups now:

| Group | When its pieces are selected | Limits |
| --- | --- | --- |
| A1 | Before its pieces are built | Nominations account for the bands that `IMMERSION_POLICIES` and `compute_immersion_band()` define in `scripts/curriculum/pedagogy_config.py`, including the change to Ukrainian-only default labels from lesson 35 under its readiness rule (label boundary: `site/src/trail-post/reader/a1-band.ts`) |
| Biographies | Before its pieces are built | Starts with the four designated pieces; up to two more can be added |
| History | When its build starts, after the first four biographies | Four to six |
| Folk | When its build starts, after history and biographies | Four to six |

Any other level or seminar group needs explicit owner planning before it nominates pieces. Word cards follow the vocabulary of the A1 North Stars and have no group of their own.

**Passing a North Star.** All of these are required, with the owner's read last:

1. Three fresh first-time readers, all from model families other than the writer's, score the piece against a fixed written scale. The median is at least 9/10, and no stop is reported by two readers.
2. An independent Ukrainian language review with the `sources` tools passes.
3. The owner reads the piece and accepts it.

A passed piece is frozen. It changes only as a new version, and it is rechecked when the writer rules change.

**The normal build path.** Every other piece gets the standard source check, one cross-family Ukrainian reviewer and one first-time reader. It goes to the full panel of three readers when its reader scores it below 8 or stops on something the sources answer. Every tenth piece also goes to the full panel as a sample.

**Content review rounds (both paths).** Review continues while rounds keep closing findings, up to a temporary ceiling of six rounds. The ledger returns to the CTO at once when two consecutive rounds leave the same finding open, or when a fix introduces a new blocker or major finding. Scope stays closed after round one, and `sources` evidence and reviewer independence are required at the same head as the verdict. If the recorder refuses an eligible content extension, that goes to the CTO. The machinery review policy (the `review-loop` skill's `references/policy.md` in the installed release), the fix-loop budgets in [`fresh-build-review-contracts.md`](fresh-build-review-contracts.md) and the landing, publication and acceptance rules of §3 stay in force.
