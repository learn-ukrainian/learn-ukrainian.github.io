# Last train and two other experiments for one tired adult

**Build Last train first.** Give the learner five minutes to make a promise look true while every night booking request fails. Then give them the power to rewrite the promise. Tomorrow, let them beat their own fix. That second win is the reason to build this. A person alone can discover a hole in a rule they were proud of yesterday, see exactly who fell through it and leave with a better question to ask at work. I would spend the first week making those two minutes of discovery irresistible before commissioning another scenario.

## 1. Last train · KubeDojo

**Tonight.** Open [the ticket office](astra-solo-prototype/index.html) in a browser with JavaScript enabled. From GitHub, download the raw HTML file first. It runs offline as one file. There is no clock. The cream ticket shows 99.96% success. Move a thousand failed booking requests from the busy day train to the night train. Tap again. Watch the night service disappear while the big green number holds perfectly still. Now choose an alarm that rings only on the final board. A stricter overall target rings on both. A separate target for each route catches the difference. Try the wrong rule first to compare its verdicts on both boards.

**Tomorrow.** Can you strand people even with that fix? Tap **2 · Connections** any time, including on a fresh phone. Swap failures between web and app in pairs. Even the separate route and channel reports stay unchanged. The missing question is whether someone can book *this route through this channel*. The second puzzle is open immediately so a late train never costs you a turn.

**What actually ran.** The [SRE lesson](https://kube-dojo.github.io/platform/disciplines/core-platform/sre/module-1.3-error-budgets/) and its [worked arithmetic](https://github.com/kube-dojo/kube-dojo.github.io/blob/f849ce72a1681689ceb88bc9407d3c562c30319b/src/content/docs/platform/disciplines/core-platform/sre/module-1.3-error-budgets.md#L68-L84) supply the hypothetical 10 million requests, 99.9% target, 10,000 allowed failures and 4,000 actual failures. I invented the railway and the splits. The browser produced these results after four moves in each puzzle.

| Final board | Failed / attempted | Overall success | Budget used | What passed despite the loss |
| --- | ---: | ---: | ---: | --- |
| Night train | 4,000 / 4,000 | 99.96% | 40% | Overall target |
| Night train in the app | 1,000 / 1,000 | 99.96% | 40% | Night 99.95% and app 99.95% |

**Effort and risk.** Estimate three days to pilot. Start today by handing out this file alongside the existing worked example. Requests can include retries. Never label them stranded people. These alarms compare monthly snapshots. Real alerts need time windows, and tiny groups can be noisy. Ask which journeys deserve their own measure before adding more.

**Solo test.** Compare against reading the worked example for the same time. On a fresh table of prescription refills by branch and channel, can the reader find the completely blocked group *and* pick a rule that stays quiet on the healthy table? Count first attempts only. Keep the experiment if at least four more people out of twenty do both and voluntary returns also improve.

**Why I think this is new here.** I checked both live practice surfaces, [Learn Ukrainian](https://learn-ukrainian.github.io/practice/) and [Daily Dojo](https://kube-dojo.github.io/daily/), the former’s [daily deck](../../../site/src/components/PracticeDailyDeck.tsx), the latter’s [pack format](https://github.com/kube-dojo/kube-dojo.github.io/blob/f849ce72a1681689ceb88bc9407d3c562c30319b/docs/daily-dojo/pack-spec.md), KubeDojo’s source tree and open issue titles in both projects. I searched issue titles and bodies across states for “hidden outage”, “green dashboard”, “break the dashboard” and “error budget” with “game”. [The restart exercise](https://github.com/kube-dojo/kube-dojo.github.io/issues/2841) asks what evidence survived. [Daily recall](https://github.com/kube-dojo/kube-dojo.github.io/issues/4417) and [the SRE upgrade](https://github.com/kube-dojo/kube-dojo.github.io/issues/2283) are close neighbours. I found no exercise where you construct two different outages with identical dashboard totals and then defeat your own alarm. That search only covers the two projects and the terms above.

## 2. The earliest I knew · Learn Ukrainian, A1

**Tonight.** You have a shopping bag, two pictured baskets and a short recording. Listen until a cut. Tap the basket you think the speaker wants, or tap “I need more”. Each tap lets you hear one more beat. Your first choice leaves a little mark on the sound strip. At the end, replay the precise stretch between your guess and the first sound that actually settled the choice. One round deliberately ends with two possible baskets. Waiting can be the best answer.

**Tomorrow.** Hear a different speaker start the same way and finish differently. Can you catch the turn this time? Save just the cut number and choice locally, with a replay from scratch when storage is unavailable. Headphones are optional. A silent mode reveals the checked transcript in chunks and measures reading separately.

**Effort and risk.** Allow a week for three pairs. Today, mark cuts in a local A1 recording with the [bounded clip player](../../../site/src/lib/audio/clip-playback.ts). Audition a second voice from the [A1 audio matching work](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14129) once matched. Have a Ukrainian editor mark the earliest defensible cut, checking forms against VESUM and ULIF. Reject pairs where background noise, differing pauses or a picture gives away the answer. Bundle approved clips and cuts with the page.

**Solo test.** Compare with full-clip replay. On two unfamiliar recordings, can the learner choose the correct basket on one and withhold judgment on the genuinely ambiguous one? Require four extra successes per twenty and more voluntary returns. A quicker guess alone earns nothing.

## 3. Read the rests · Learn Ukrainian literature

**Tonight.** A pocket theatre shows two empty chairs. A short Ukrainian passage appears one clause at a time. Tap a chair when you think the speaker changes, or the space between for the narrator. Then dim the words. Just the punctuation and your pattern of voices remain. Bring the words back and see an editor’s reading alongside yours. Tap a disputed turn to expose the speech tag that settles it, or two readings where the text leaves it open. It works in silence.

**Tomorrow.** Get the same opening rhythm from another writer. This time the dash interrupts a thought. Can you keep the same speaker in the chair? After the reveal, open the preceding paragraph to find out what prompted the interruption. The reward is getting drawn into a Ukrainian book on its own terms.

**Effort and risk.** Budget two weeks for six carefully edited scenes. I counted 400 of 5,000 records in the [literary candidate collection](../../../data/datasets/hramatka_literary_poltava_v1/README.md) containing all three marks `—`, `?` and `!` in the text field. That is a scouting filter only. Today, trace `lit-29718` back to its edition and test whether the surrounding paragraph establishes the speakers. Reject it if attribution is uncertain. Use Sources to locate the passage, preserve its original spelling and edition locator, and check any new glosses with VESUM and ULIF. Publish only verified excerpts with static turn annotations. Never grade an ambiguous dash as an error.

**Solo test.** Compare with ordinary reading of the same scenes. On an unseen passage, ask who speaks the next line and which words establish that. Require four extra correct pairs per twenty and more voluntary returns. Score only independently annotated, unambiguous turns.

## How to read the bets

For each pilot, randomly give each version to 20 solo adults, 40 in all. Give both groups the same optional second visit and an unseen task prepared by someone outside the writing team. No reminders, facilitator or partner. Count voluntary next-day opens and correct first attempts separately against **all 20 starters per arm**, including dropouts as misses. Use a consented, on-device tally that participants can show at the end of the pilot. Record missing tallies separately and check whether they could reverse the result. These are small pilot thresholds for deciding what to build next. No learner results have been collected. All three fit static Pages files, with no learner account, live model or project server.
