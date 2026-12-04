# Frozen writer selection rule

Use `gpt-6.2-sol` at high effort by default. Switch to `gemini-4-neon-high` on AGY only if it is clearly better on judged A1 voice and no worse on deterministic checks 0 to 11. Apply the rule after all eight drafts have engine results and valid, sourced, blind Contract 2 returns. If the run stops short of that denominator, report the selection as unevaluated. Sol remains the predeclared default in that case.

## Clearly better on A1 voice

The blind judge assigns each draft 0, 1 or 2 points on each criterion below and cites example locations. Ukrainian judgments require Sources receipts under Contract 2.

| Criterion | What the judge looks for |
| --- | --- |
| Explanations | Clear, accurate explanations sized for a beginner and tied to the lesson job |
| Running text | Natural Ukrainian, with register and dialogue appropriate to the plan |
| Learner burden | Manageable sentence length and clause depth, with demands appropriate to prior learning |
| English support | Accurate, well-placed scaffolding within the lesson's immersion rules |

For each criterion, 2 means consistently meets it, 1 means a specific lapse with the lesson still usable on that criterion, and 0 means a material failure or repeated lapses. Sum the four scores for a draft, then average the two drafts for each writer and lesson. Gemini is clearly better only if its mean is at least 2 points higher on the 0 to 8 scale in **each** lesson. An unavailable or invalid score leaves the comparison unevaluated. Report the Contract 2 verdict and findings count alongside the voice score.

## No worse on deterministic checks

For each check 0 through 11, compare the two drafts from each writer within the same lesson. Gemini must have at least as many `passed` results and at most as many `failed` results as Sol at every check in both lessons. `not_checked` earns no pass. Retain the engine's status and reason, including downstream results after an earlier failure and the engine's reported disposition for check 10. Check 0 comes from the lesson preflight and rendered-prompt check. Use check 8 as reported, including its post-resolution gates. A gain in one check or lesson cannot offset a regression in another.
