# A1 position 8 writer canary

Checks 0–11 for the anonymous drafts of lessons 1 and 2 of `things-have-gender`.
Check 0 passed for both lessons. Preflight and prompt rendering each exited 0, and the rendered prompts matched their frozen SHA-256 values.

| Lesson | Frozen prompt SHA-256 |
| --- | --- |
| 1 | `774c9a7cf7be36f1b89ce934a2f8097c56df9ba666551f4a8207b118008b841a` |
| 2 | `90d81869b5bcf11ca3263cdab47ce59596babab57283d9a804f54995eeb34eea` |

| Draft | Lesson | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | Stop | Reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [d1](d1/gates.json) | 2 | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 2 | evidence_gap |
| [d2](d2/gates.json) | 2 | passed | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 3 | step_practice_order |
| [d3](d3/gates.json) | 2 | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 2 | evidence_gap |
| [d4](d4/gates.json) | 1 | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 2 | evidence_gap |
| [d5](d5/gates.json) | 2 | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 2 | evidence_gap |
| [d6](d6/gates.json) | 1 | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 2 | evidence_gap |
| [d7](d7/gates.json) | 1 | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 2 | evidence_gap |
| [d8](d8/gates.json) | 1 | passed | passed | passed | failed | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | not_checked | 3 | step_practice_order |

Each linked JSON report preserves the engine's full check rows and reasons.

Both canonical regeneration files were absent before the first preflight and after scoring. Git reported no changes outside `canary/`.
