# Blind dialogue test, 28 December 2026

In five blind runs, fresh readers saw the scenes from commit `f98f73d04603` without the key or repository access.
The counts below use the key at that commit.

| Reader | `dialogues.md` in the order | Bad scenes found | False alarms | Missed |
| --- | --- | --- | --- | --- |
| gemini-4-neon-high | no | 18 of 20 | 0 of 20 | 2, 22 |
| gpt-6.2-sol | no | 11 of 20 | 0 of 20 | 2, 4, 10, 11, 15, 22, 32, 33, 34 |
| gpt-6.2-sol | yes | 15 of 20 | 0 of 20 | 2, 15, 22, 32, 37 |
| claude-opus-5-6 | no | 13 of 20 | 0 of 20 | 2, 10, 11, 15, 22, 32, 36 |
| claude-opus-5-6 | yes | 19 of 20 | 0 of 20 | 22 |

Including [Dialogues](../../../docs/best-practices/dialogues.md) in the order helped both readers tested both ways, raising Claude’s score from 13 to 19 and GPT’s from 11 to 15.
All five runs missed scene 22.

The original key was wrong about 22. Olena had introduced Nina and Andrii, so they could simply say they were glad to meet.
We replaced scene 22 after the test. The replacement has not been measured.
