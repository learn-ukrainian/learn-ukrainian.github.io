# Build plans for the four polished ideas

Card: agentic-machinery/machinery#3178. Written 2026-12-22 by Claude Opus 5.6 for council review, then the
operator's decision. **These are plans. Nothing is built or approved.**

| Order | Plan | In one line | First version | Main thing it waits for |
| --- | --- | --- | --- | --- |
| 1 | [The first true line](first-true-line.md) | Real lines by Ukrainian writers that a learner can already read in full | One page of approved lines: 2 PRs, about 6 worker-hours | A person to approve the lines |
| 2 | [Ukrainian cloud dictionary](cloud-dictionary.md) | How to say, decline and use 24 cloud terms in Ukrainian | On KubeDojo's glossary page: 2 PRs, about 6 worker-hours | Approval to change that page |
| 3 | [Situations, Two lives, Dojo to lab](situations.md) | Short Ukrainian conversations where the learner's reply changes what happens | 3 conversations in Practice: 3 PRs, about 9 worker-hours | Six pictures and the voice decision |
| 4 | [Text X-Ray](text-xray.md) | Find and fix real mistakes; later, check your own text | 12 passages in Practice: 2 PRs, about 7 worker-hours | A Ukrainian review of every passage |

The hours cover building only. Each plan lists text editing and reviews separately.

All four come after the content priorities in #14207: biographies, history, A1, KubeDojo. They should use
only capacity that those lanes leave free. The order above puts the smallest and best-prepared ideas first.

## What the live code changed

I read each proposal and then checked it against the site. Four findings change what to build first:

1. **First true line:** its lesson numbers follow the new A1 edition, which has no built lessons yet. In the
   A1 course that is online today, only 9 of the 17 A1 lines use word forms that all appear in the course.
2. **Text X-Ray:** the word-form files it calls "existing" are not on the live site (HTTP 404). Checking any
   pasted text for stress and level therefore needs hosting work first. The find-and-fix exercise does not.
3. **Cloud dictionary:** KubeDojo's current glossary contradicts the new advice in several rows. Both must
   change in the same PR, or the page will disagree with itself.
4. **Situations:** the proposed first lesson embed is in an accepted A1 module, which is frozen. Practice can
   ship without touching it.

## Decisions for the operator

| # | Decision | Recommendation |
| --- | --- | --- |
| 1 | Who gives final approval to the literary lines? | The operator, or one person the operator names |
| 2 | May KubeDojo's published Ukrainian glossary page change? | Yes, in one reviewed PR |
| 3 | May we write to the CNCF Ukrainian translators? | Yes, one comment, with the operator approving the text |
| 4 | Which voice do Situations use at first? | The device's own Ukrainian voice; recordings later |
| 5 | May new pages be published for the first time? | Decide per page, on a preview |

Changes to accepted biographies and A1 lessons are listed in the plans as later work. Each needs its own
approval.

## How effort is counted

One worker-hour is one hour of an agent session, including review fixes and waiting for CI. The basis is 24
PRs merged here on 21 and 22 December: opening to merge took from 19 minutes to just over 3 hours, mostly 1
to 2.5 hours. I allow 2 to 4 hours per PR. These are estimates. Work that needs a person is listed separately.

## Not here yet

KubeSim and Saint Sophia are still being refined and will get their own plans. The Saint Sophia plan may use
the portal's API only if the portal allows it. It must keep no stored copy and must link to the portal
prominently.
