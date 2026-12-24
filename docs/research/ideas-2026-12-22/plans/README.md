# Build plans for the four polished ideas

Card: agentic-machinery/machinery#3178. Written 2026-12-22 by Claude Opus 5.6. **On 2026-12-23 it was decided that all
four ideas will be built, the real lines for beginners first, because they improve A1.** The plans were corrected that
day for the new A1+ course, and again after advice from GPT 6.3 Astra and Gemini 4 Neon. Nothing is published yet.

| Order | Plan | Fits A1+? | First version | Waits for |
| ---: | --- | --- | --- | --- |
| 1 | [The first true line](first-true-line.md) | **Yes: 26 lines, from lesson 4 on.** A unit without a good line gets none | The card and one shelf page, hidden | The first built lessons. The 26 lines were accepted on 2026-12-24 |
| 2 | [Situations, Two lives, Dojo to lab](situations.md) | **Yes, with new wording: from lessons 35, 54 and 87** | Three conversations in Practice: 3 PRs, about 9 worker-hours | Review of the new wording; six pictures |
| 3 | [Ukrainian cloud dictionary](cloud-dictionary.md) | **No use for A1** | 24 terms on KubeDojo's glossary page: 2 PRs, about 6 worker-hours | Permission to change that page |
| 4 | [Text X-Ray](text-xray.md) | **No use for A1;** starts at A2 | 12 passages in Practice: 2 PRs, about 7 worker-hours | A Ukrainian review of every passage |

Only the first place is decided. The order of the other three is a recommendation, and the advisers differ:

| Adviser | Second | Third | Fourth |
| --- | --- | --- | --- |
| Astra | Situations | Text X-Ray | Cloud dictionary, on its own in KubeDojo |
| Neon | Cloud dictionary | Situations, once the wording is repaired | Text X-Ray |

Situations stays second: it is the only other idea that helps A1, and its wording is now repaired. The cloud dictionary
belongs to KubeDojo and can run beside it. Text X-Ray stays last: it gives A1 nothing and needs the most careful review.

## How the fit was measured

[`a1_line_fit.py`](../../../../scripts/readings/a1_line_fit.py) reads the lines, [`a1-texts.yaml`](a1-texts.yaml) and the
A1+ word list. It gives the first lesson after which every word **form** is taught: its letters, its word and its ending. Run it
again when the word list changes. The command is in [the first plan](first-true-line.md#3-the-data-and-how-to-repeat-the-check).

- The word list (1,505 words) is a draft, so every lesson number can move.
- Endings in units 9 to 14 come from the outline only. Those units have no lesson notes yet.
- The script checks words and endings. A person judges the construction, and that judgement is recorded beside the
  result. **A text that comes too early waits for a later lesson. Nobody bends natural Ukrainian to make it fit.**

## Decisions for the operator

| # | Decision | Recommendation |
| --- | --- | --- |
| 1 | Who gives final approval to the literary lines? | **Decided 2026-12-24:** the operator, once per level. The 26 lines of A1+ are accepted |
| 2 | May KubeDojo's published Ukrainian glossary page change? | Yes, in one reviewed PR |
| 3 | May we write to the CNCF Ukrainian translators? | Yes, one comment, with the operator approving the text |
| 4 | May new pages be published for the first time? | Decide per page, on a preview |

The earlier question about a device voice is gone: A1+ plays only real recordings. Changes to accepted biographies and
lessons need their own approval.

## How effort is counted

One worker-hour is one hour of an agent session, including review fixes and waiting for CI. The basis is 24 PRs landed
here on 21 and 22 December, mostly 1 to 2.5 hours from opening to landing. These are estimates. Work that needs a
person is not included.
