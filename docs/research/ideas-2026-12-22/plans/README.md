# Build plans for the four polished ideas

Card: agentic-machinery/machinery#3178. Written 2026-12-22 by Claude Opus 5.6. **On 2026-12-23 it was decided that all
four ideas will be built, the real lines for beginners first, because they improve A1.** The plans were corrected that
day for the new A1+ course. Nothing is built or published yet.

| Order | Plan | Fits A1+? | First version | Waits for |
| ---: | --- | --- | --- | --- |
| 1 | [The first true line](first-true-line.md) | **Yes: 27 lines, from lesson 4 on,** at least one in every unit | One line at the end of a lesson: 2 PRs, about 6 worker-hours | Review of the lines, a person's approval, the first built lessons |
| 2 | [Situations, Two lives, Dojo to lab](situations.md) | **Yes, with new wording: from lessons 35, 54 and 87** | Three conversations in Practice: 3 PRs, about 9 worker-hours | Review of the new wording; six pictures |
| 3 | [Ukrainian cloud dictionary](cloud-dictionary.md) | **No use for A1** | 24 terms on KubeDojo's glossary page: 2 PRs, about 6 worker-hours | Permission to change that page |
| 4 | [Text X-Ray](text-xray.md) | **No use for A1;** starts at A2 | 12 passages in Practice: 2 PRs, about 7 worker-hours | A Ukrainian review of every passage |

Only the first place is decided. The order of the other three is my recommendation: Situations comes second because it
is the only other idea that helps A1. The cloud dictionary belongs to KubeDojo and can run beside it.

## How the fit was measured

[`a1_line_fit.py`](../../../../scripts/readings/a1_line_fit.py) reads [`a1-texts.yaml`](a1-texts.yaml) and the A1+ word
list. It gives the first lesson after which every word **form** is taught: its letters, its word and its ending. Run it
again when the word list changes. The command is in [the first plan](first-true-line.md#3-how-to-repeat-the-check).

- The word list (PR #14263, 1,505 words) is a draft, so every lesson number can move.
- Endings in units 9 to 14 come from the outline only. Those units have no lesson notes yet.
- The script checks words and endings. It does not judge whether a line is good or a conversation sounds natural.

## Decisions for the operator

| # | Decision | Recommendation |
| --- | --- | --- |
| 1 | Who gives final approval to the literary lines? | The operator, or one person the operator names |
| 2 | May KubeDojo's published Ukrainian glossary page change? | Yes, in one reviewed PR |
| 3 | May we write to the CNCF Ukrainian translators? | Yes, one comment, with the operator approving the text |
| 4 | May new pages be published for the first time? | Decide per page, on a preview |

The earlier question about a device voice is gone: A1+ plays only real recordings. Changes to accepted biographies and
lessons need their own approval.

## How effort is counted

One worker-hour is one hour of an agent session, including review fixes and waiting for CI. The basis is 24 PRs landed
here on 21 and 22 December, mostly 1 to 2.5 hours from opening to landing. These are estimates. Work that needs a
person is not included.
