# Content Quality Review Prompt

You are reviewing a BUILT Ukrainian language course module. The module has already passed pipeline audit gates (activity count, VESUM coverage; legacy runtime length checks are migrated separately under #12256 AC-02). Your job is to find quality issues the pipeline CANNOT catch: pedagogical quality, plan adherence, linguistic accuracy, content coherence, and engagement.

## Input

You will be given the module slug and track. Read these files:

1. **Content markdown** (`{track}/{slug}.md`) -- the main lesson content
2. **Activities YAML** (`{track}/activities/{slug}.yaml`) -- interactive exercises
3. **Plan YAML** (`plans/{track}/{slug}.yaml`) -- what SHOULD have been built
4. **Meta YAML** (`{track}/meta/{slug}.yaml`) -- build metadata
5. **Vocabulary YAML** (`{track}/vocabulary/{slug}.yaml`) -- if it exists

All paths relative to `curriculum/l2-uk-en/`.

## Track Detection

Same as plan-review: determine mode from track (core / history / biography / literary / oes-ruth). This affects which checks apply.

## Review-Tier Selection

Select the appropriate review tier based on level:

| Level | Tier | Reference |
|-------|------|-----------|
| A1, A2 | Tier 1 (Beginner) | See `../plan-review/review-tiers/tier-1-beginner.md` |
| B1, B2 | Tier 2 (Core) | See `../plan-review/review-tiers/tier-2-core.md` |
| FOLK, HIST, BIO, ISTORIO, LIT, OES, RUTH | Tier 3 (Seminar) | See `../plan-review/review-tiers/tier-3-seminar.md` |
| C1, C2 | Tier 4 (Advanced) | See `../plan-review/review-tiers/tier-4-advanced.md` |

Read the tier file and apply its rubrics alongside the checks below.

---

## Checks (ALL tracks)

### 1. PLAN ADHERENCE

Compare the built content against the plan YAML:

- [ ] **Objectives covered** -- Every plan objective addressed by the content. List each objective and note which section covers it. Flag missing objectives as **CRITICAL**.
- [ ] **Vocabulary present** -- Every `vocabulary_hints.required` word appears in the markdown prose AND in the vocabulary YAML (if it exists). Flag missing required words as **HIGH**.
- [ ] **Content outline followed** -- Each plan section's `points` are addressed in the corresponding content section. Flag skipped points as **MEDIUM**.
- [ ] **Section structure matches** -- Content sections align with plan's `content_outline` sections. Flag missing/extra sections as **MEDIUM**.
- [ ] **Cultural hooks present** -- Any cultural hooks mentioned in the plan appear in the content. Flag missing hooks as **LOW**.

### 2. Linguistic accuracy

Load the `verify-ukrainian` skill before making any Ukrainian language verdict.
The only supported `SKILL.md` SHA-256 digests during the release transition are
`5f0d7741a274849177f5cd69fe67d6011092fff0127f6d14654b758d81279b2e`
(Machinery 0.1.132) and
`552b5e8c931776736caa460f9f68cb9360b8777f42c22f5d9806558260f73b49`
(the Machinery PR #2896 candidate).
Check the bytes of your deployed copy against the digest for the installed Machinery
release. If the copy is missing or stale, call `mcp__sources__get_verify_ukrainian_skill`
and compare its `sha256` with that same digest before following the returned `markdown`.
If no copy matches, mark the language review INCONCLUSIVE.

Apply the skill to the module's Ukrainian prose, examples, vocabulary and
activities, including marked answers. Keep its evidence rows in Linguistic
Accuracy. Check contextual case, conjugation and agreement. Verify the module's
own false-friend and Russianism claims to the same standard.

### 3. PEDAGOGICAL QUALITY

Apply the appropriate tier rubric, then also check:

- [ ] **Lesson arc** -- Does the module follow a natural progression? (intro -> present -> practice -> consolidate -> summarize)
- [ ] **Cognitive load** -- Are new concepts introduced at an appropriate pace? Too many new words/concepts per section?
- [ ] **Examples before rules** -- Good pedagogy shows examples first, then derives rules. Flag "rule first, examples later" as **LOW**.
- [ ] **Practice opportunities** -- Sufficient practice after each new concept? Flag long stretches of exposition without practice as **MEDIUM**.
- [ ] **Warmth and encouragement** (A1/A2 especially) -- Feels like a supportive tutor, not a textbook? Apply tier-1 emotional safety mapping for beginners.

### 4. ACTIVITIES QUALITY

Read the activities YAML and check:

- [ ] **Schema compliance** -- Each activity matches its type's schema. Check required fields (type, title, items/pairs, correct answers). Read `docs/ACTIVITY-YAML-REFERENCE.md` for schema details if needed.
- [ ] **Language testing, not content testing** -- Can the learner answer without reading the Ukrainian text? If YES, the activity tests content recall, not language. Flag as **HIGH** (Rule 9a). Exempt: ZNO-format activities.
- [ ] **Correct answers are correct** -- Apply the linguistic accuracy checks above to the marked answers.
- [ ] **Distractors are plausible** -- Wrong answers should be plausible but clearly wrong. Not absurd, not trick questions.
- [ ] **Variety** -- Check activity type distribution. Flag if >50% are the same type as **LOW**.
- [ ] **Decodability** (Cyrillic modules only) -- Activity items use only letters from the cumulative charset.

### 5. ENGAGEMENT & FORMATTING

- [ ] **Engagement boxes** -- Count callout boxes (> [!cultural], > [!myth-buster], > [!tip], > [!warning], etc.). The per-level minimum is `min_engagement` in `scripts/audit/config.py` (the pipeline gate counts it; A1 has no count minimum by design). Judge quality — placement, Ukrainian mnemonic value, relevance — and flag as **MEDIUM** when the level's minimum is missed or the boxes are filler.
- [ ] **Tables** -- Grammar explanations should use tables, not prose. Flag prose-only grammar as **LOW**.
- [ ] **Readable teaching** -- Flag dense, poorly segmented exposition when it obscures a teaching step. Use examples, transitions and structural breaks where they help comprehension; no word quota determines a finding.

Accept content when every plan objective and content point is taught accurately, with sufficient explanation for the intended learner, useful worked examples, and aligned practice with feedback. Require explicit connections between ideas and explanations of unfamiliar terms, steps and reasoning. Reject missing coverage, unsupported claims, repetitive padding, decorative digressions, dry lists replacing teaching, and compression that forces learners to infer untaught connections. Judge length by what the teaching requires; neither reward nor penalize a word count.
- [ ] **Videos embedded** -- If the plan references pronunciation videos, are they embedded as markdown links in the content? Flag missing embeds as **MEDIUM**.

### 6. LLM FINGERPRINT

- [ ] **Generic AI openings** -- Flag "In this lesson, we will explore..." or "It is important to note..." patterns. These should be rewritten to conversational tone.
- [ ] **Repetitive transitions** -- Flag if multiple sections start with the same pattern (e.g., "Now let's look at...").
- [ ] **Word salad** -- Flag sentences that randomly mix Ukrainian and English within the same clause or string unrelated ideas together.

---

## Mode-Specific Checks

### CORE MODE (A1-C2)

- [ ] **Immersion ratio appropriate** -- Estimate Ukrainian vs English word ratio. Compare against tier targets (A1 uses scaffolded immersion; A2 bands come from `IMMERSION_POLICIES` in `scripts/curriculum/pedagogy_config.py` — `a2-bridge` M01-03: 75-100%, `a2-ramp` M04-07: 85-100%, M08-20: 85-100%, M21-50: 90-100%, M51+: 95-100%; B1+ is Ukrainian-only body prose).
- [ ] **Grammar accuracy** -- Verify grammar explanations against textbooks using `mcp__sources__search_text`. Flag incorrect rules as **CRITICAL**.

### HISTORY/BIO/ISTORIO MODE

- [ ] **Factual accuracy** -- Spot-check 3-5 factual claims using `mcp__sources__query_wikipedia`. Flag errors as **HIGH**.
- [ ] **Decolonization stance** -- Ukrainian agency centered, not passive objects of Russian/Soviet history. Flag imperial framing as **HIGH**.
- [ ] **Analytical, not encyclopedic** -- Content drives analysis and critical thinking, not just narrates facts. Flag purely descriptive sections as **MEDIUM**.

### LITERARY MODE (LIT, LIT-*)

- [ ] **Textual evidence** -- Literary analysis cites specific passages, not vague generalizations. Flag unsupported claims as **MEDIUM**.
- [ ] **Author/work accuracy** -- Verify key claims about literary works using `mcp__sources__search_literary` or `mcp__sources__query_wikipedia`.

### OES/RUTH MODE

- [ ] **Primary source accuracy** -- Verify text dating, genre, linguistic features using `mcp__sources__search_literary` with period filter.
- [ ] **Not anachronistic** -- No modern features projected onto historical texts.

### FOLK MODE

- [ ] **Learner-page register and fluency** -- Search for English UI/register leaks (`Texts you'll read`, rendered `title_en`, `C1+ learner`) and read the rendered module page as a Ukrainian student. Flag broken syntax, sentence splicing, word salad, or source/proof boilerplate even when deterministic source gates pass.

- [ ] **FOLK framing hard gate** -- Apply `docs/folk-epic/FOLK-FRAMING-STANDARD.md`; any pagan-core / Christian-shell, occult-as-belief, magic-as-core, or demonology-as-belief framing is a blocker.
- [ ] **No Soviet/Russian demonizing lens** -- Do not describe Ukrainian folk culture as primitive, backward, superstition, banditry, "Little Russian," or common-Russian inheritance except as explicitly marked hostile/historical framing.
- [ ] **Source hygiene** -- Public learner pages cite public URLs only. Internal chunk IDs/source IDs must not appear in public-facing content.
- [ ] **Primary readings** -- Hosted readings are full public texts where applicable, formatted as readings rather than blockquote noise, and lesson excerpts are source-faithful.
- [ ] **Decolonization stance** -- Ukrainian cultural agency remains central without hagiography or romantic overclaiming.

---

## Output Format

```markdown
# Content Review: {slug}

**Track:** {track} | **Sequence:** {sequence}
**Mode:** core / folk / history / biography / literary / oes-ruth
**Tier:** 1-beginner / 2-core / 3-seminar / 4-advanced
**Pipeline:** [actual gate results; distinguish runtime checks from semantic acceptance]
**Verdict:** A / B / C / F / INCONCLUSIVE

## Plan Adherence
| Objective | Covered? | Section | Notes |
|-----------|----------|---------|-------|
| ... | YES/NO | ... | ... |

### Vocabulary Coverage
| Required Word | In Prose? | In Vocab YAML? | In Activities? |
|--------------|-----------|----------------|----------------|
| ... | YES/NO | YES/NO | YES/NO |

## Linguistic Accuracy
| Issue | Severity | Location | Details |
|-------|----------|----------|---------|
| ... | CRITICAL/HIGH/MEDIUM/LOW | Section X, line Y | ... |

## Pedagogical Quality
**Lesson Quality Score:** X/10
**Tier Rubric Results:** [from tier file]

## Activities Quality
| Activity | Type | Issues |
|----------|------|--------|
| ... | ... | ... |

## Engagement
| Metric | Count | Minimum | Status |
|--------|-------|---------|--------|
| Callout boxes | X | Y | PASS/FAIL |
| Tables | X | -- | -- |
| Videos embedded | X/Y | -- | PASS/FAIL |

## Issues Found

### CRITICAL (blocks deployment)
1. ...

### HIGH (should fix before deployment)
1. ...

### MEDIUM (fix if possible)
1. ...

### LOW (informational)
1. ...

## Grade Justification

[1-3 sentences explaining the overall grade]
```

### Grading Scale

| Grade | Meaning | Action |
|-------|---------|--------|
| **A** | Excellent -- ready for deployment | No fixes needed |
| **B** | Good -- minor issues only | Optional polish |
| **C** | Adequate -- has issues that should be fixed | Fix HIGH issues, rebuild if needed |
| **F** | Fails -- CRITICAL issues found | Must fix and rebuild |

**Auto-fail triggers (immediate F):**
- Any CRITICAL issue
- Missing >2 plan objectives
- Any sourced Ukrainian language error (see the review rules below)
- Lesson Quality Score <= 5

### Review rules (#10665, binding)

These apply `agents_extensions/shared/rules/ukrainian-linguistics.md` §8 to this review.
Every learner-visible line of a built module is text under review.

- **Ukrainian errors block.** A sourced Ukrainian error anywhere in the module (prose,
  examples, tables, activities and their answers, vocabulary) is **CRITICAL**, whatever
  severity a check above names: form, stress, agreement, Russianism or calque, register,
  fact or source. One such error makes the grade F. It is never a follow-up.
- **One row per error class** in Linguistic Accuracy, listing every occurrence with its
  location, the source-verified correction and the tool that proves it.
- **Unconfirmed is not a blocker.** A suspected error the available tools do not confirm
  after the tool escalation is not a blocking finding. If a required Sources check is
  unavailable, report INCONCLUSIVE instead of a grade, naming the missing check; it blocks
  like F. A `check_russian_shadow` hit alone is a suspicion.
- **Pedagogy** blocks (CRITICAL or HIGH) only when the content contradicts the plan;
  preferences are MEDIUM or LOW follow-ups. Grades A and B may carry tracked follow-ups.
