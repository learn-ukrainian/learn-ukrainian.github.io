# A1 Naturalness Scan Protocol

## Purpose
Scan A1 activities for naturalness while strictly maintaining vocabulary and grammar constraints per Ukrainian State Standard 2024.

## Critical Constraints

<critical>

**NEVER violate these rules when fixing activities:**

1. Check vocabulary against the current specification in `plans/a1-plan-v5/lessons/` and the verified entry state.
2. Check grammar against that lesson and the relevant rows of the 2024 State Standard.
3. Preserve the focus of the exercise and the lesson's A1 support.

</critical>

## Prepare for the scan

Follow the sequence in `plans/a1-plan-v5/a1-plan-v5.md` from L01 through L64.
Use `plans/a1-plan-v5/learner-progression.md` to locate the preceding checkpoint and
`plans/a1-plan-v5/standard-map-v5.md` for the Standard references. Reconcile the
checkpoint with the finished predecessor. Keep recognition separate from productive use.

## For each activity file

### Step 1. Load the lesson context

Record the lesson number, source specification, goal, taught forms, recognition bank,
permitted support and grammar for this activity.

### Step 2: Extract Prose Activities

**Target activity types:**
- `type: fill-in`
- `type: cloze`
- `type: unjumble`

**Skip:**
- `type: quiz` (comprehension, no prose)
- `type: match-up` (vocabulary pairs)
- `type: group-sort` (categorization)
- `type: true-false` (comprehension)

**Extraction method:**
For each prose activity, reconstruct complete sentences:
- **fill-in**: Substitute `___` with `answer` field value
- **cloze**: Extract first option from `{option1|option2|option3}`
- **unjumble**: Use `answer` field (already ordered)

### Step 3: Naturalness Analysis

**Switch to Ukrainian language mode for this step.**

**Analyze each prose activity for:**

1. **Subject Consistency**
   - ❌ Random shifts: Я читаю. Він говорить. Вона спить. (no context)
   - ✅ Unified context: Я читаю. Мій брат говорить. Моя сестра спить. (family)

2. **Discourse Markers**
   - ❌ Missing: Я прокинувся. Я поснідав. Я пішов.
   - ✅ Present: Спочатку я прокинувся. Потім я поснідав. Нарешті я пішов.

3. **Topic Coherence**
   - ❌ Jumps: Я йду до школи. Кава без цукру будь ласка. (what?)
   - ✅ Logical: Я йду до школи. Школа знаходиться біля парку.

4. **Redundancy**
   - ❌ Pointless repetition: Я завжди снідаю. Я зазвичай снідаю. Я щодня снідаю.
   - ✅ Purposeful variation: Я завжди снідаю вранці. А брат часто пропускає сніданок.

**Score (1-10):**
- **9-10**: Perfect natural discourse, native-like flow
- **8**: Good, coherent, minor roughness acceptable
- **5-7**: Mechanical/drill-like but grammatical, needs connectors
- **1-4**: Random/incoherent, complete rewrite needed

### Step 4. Validate constraints

For each flagged activity, check every proposed change against the lesson's entry
state and teaching steps. Identify any form used before it is taught. Verify the
grammar and spelling with the prescribed Sources tools. Keep the response possible
with the support available at that point.

### Step 5. Report and verify

For each score below 8, record the file and activity, the original text, the
coherence problem, a proposed correction and its vocabulary and grammar evidence.
Recheck earlier corrections and report their updated scores. Group findings by
lesson in one report and include the number of activities reviewed.

## Success Criteria

- [ ] All activities score >= 8/10 for naturalness
- [ ] Zero vocabulary violations (100% compliance with curriculum plan)
- [ ] Zero grammar violations (100% compliance with State Standard 2024)
- [ ] Pedagogical focus preserved in all fixes
- [ ] Previously committed fixes validated and re-scored
