# The two Zakhars

*Three things worth building · 22 December 2026*

An army offers Zakhar his son back if he lets it out of the valley. Eighty-seven paragraphs later, Zakhar walks to Ivan Franko’s funeral. Your restored archive says they are the same man. Every link opens.

**[Play the rescue](astra-prototype/index.html)** · Open `docs/research/ideas-2026-12-22/astra-prototype/index.html` in a browser. If downloading from GitHub, save [the portrait](astra-prototype/young.webp) beside the HTML file. The exercise works offline. Start with **Test both file orders**, try **Position in the backup**, then **Reverse files**. Once you have a repair that survives, try the other case.

## 1. Archive rescue — give a KubeDojo student a Ukrainian collection to save

The first Zakhar is fictional. The second is Franko’s brother. The [published biography](https://learn-ukrainian.github.io/bio/ivan-franko/) gets this right. I broke a copy. A reader can spot the mistake from the story. An engineer can explain how it happened. **Put them at the same desk.** Give the reader the source notes and the engineer the restored index. Let each certify the collection alone, then ask them to decide together whether to reopen it.

The demo runs three ways to reconnect passages to evidence. Matching a name loses a person. Matching by position can pass a spot check and fail on the next import. Restoring the saved references preserves both identities. In the second case, two women named Olha appear in adjacent paragraphs. A careless restore gives the wrong woman credit for collecting wedding songs. The text of both passages stays exactly the same.

The underlying records are unusually good teaching material. [Franko’s entry](../../../site/src/data/bio/entries/ivan-franko/entry.json) gives paragraphs 60, 147, 70 and 71 the reference sets `[40]`, `[87]`, `[42,43]` and `[12,44]`. The summaries are in English for this pitch. Compare [the exchange in chapter seven](https://www.i-franko.name/uk/Prose/ZaxarBerkut/7.html), [the funeral evidence](https://learn-ukrainian.github.io/bio/ivan-franko/#e87) and [the collector’s credit](https://learn-ukrainian.github.io/bio/ivan-franko/#e44). A separate Sources literary search for *Zakhar Berkut* returned Franko’s text in `ukrlib-franko`, chunk `713c68af_c0037`. It introduces the character and his son Maksym. It cannot establish who attended the funeral.

**Build today.** Take the two roles above into one class with [KubeDojo’s backup lab](https://kube-dojo.github.io/linux/operations/module-8.4-scheduling-backups/) or its [Ukrainian edition](https://kube-dojo.github.io/uk/linux/operations/module-8.4-scheduling-backups/). Give the engineer a small local export with the reference column omitted on import. Have the reader write one question the restored collection must answer. Then swap. Borrow the [machinery drill’s](https://github.com/agentic-machinery/machinery/blob/main/drill/clean-machine/README.md) idea of running the same probes before and after a change. Use only public excerpts and invented faults.

**Cost and risk.** Estimate five person-days for a bilingual pilot including editorial review and a second collection. The danger is teaching that a matching number proves a historical claim. It proves fidelity to one edition. A reader must still open the source. Keep the exercise separate from the published biography and label every damaged copy.

**Decision test.** Reserve a different biography. Give ten pairs a restore where one of several citations silently vanishes and a clean copy with shuffled files, in random order. Continue if at least eight pairs accept the clean copy, reject the damaged one and point to the exact unsupported claim without a hint. The demo proves the failure can be reproduced. Learning transfer remains untested.

## 2. A silent film you can dub on your first day

Two figures wait on opposite platforms. A train crosses the frame. When it clears, one figure has moved. The beginner gets to direct a partner who cannot see the film. With just the family labels and place cues from [A1 lesson 1](../../../plans/a1-plan-v5/lessons/lesson-01.md), they put the figures back on a paper stage. When the screens turn around, the two scenes either match or give the pair something specific to say again.

Bring the same cast back for [lesson 11](../../../plans/a1-plan-v5/lessons/lesson-11.md). Now the learner can introduce the family in a photograph. Play the first and latest cuts back to back. A beginner gets to hear their own progress and show someone a tiny film they made in Ukrainian. A teacher gets the same activity with folded paper, no devices or recordings.

**Build today.** Draw four frames with a fixed viewpoint and a visible speaker so that near and far mean the same thing on both sides. Use fictional families, the plan’s English support and only its taught forms. Offer print in place of speech. Have a Ukrainian teacher check the cues before making a flipbook from the frames. Keep any voice takes on the learner’s device.

**Cost and risk.** Estimate three person-days for two cuts. The [new A1](https://learn-ukrainian.github.io/) is in preparation. Pilot this as an optional companion. A predictable plot can give away the answer, so prepare a second ending with the same opening.

**Decision test.** With twelve beginners, randomly assign four possible final layouts. Ask a new partner to reconstruct the unseen ending from the learner’s cues alone. Continue if nine partners succeed, then repeat with unfamiliar figures a week later and require nine again.

## 3. Run a Kubernetes cluster with a pack of envelopes

Four students become the API server, ReplicaSet controller, scheduler and node. Two paper Pods are running. The teacher takes one away and posts the deletion to the API server. The controller requests a replacement. A new Pod appears on the register. The audience expects both copies to be running again. The student holding the scheduler’s envelope is still outside the room.

Freeze the scene. The class can point to the exact moment when two Pod objects exist and only one is running. Then hand over the envelope and let the node report what happens. A teacher can stage the whole thing during a power cut. Hand each student a short real observation from the [Deployments lesson](https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.4-deployments/) afterwards and ask where it belongs in the play.

**Build today.** Print one desired-count card, three numbered Pod cards and a board with separate columns for assignment and status. Start with a fixed [ReplicaSet](https://kubernetes.io/docs/concepts/workloads/controllers/replicaset/). Only the API server updates the board. The envelopes carry observations and requests through it. Use both language editions of KubeDojo for two printable sets.

**Cost and risk.** Estimate two person-days for the kit and a comparison with an existing local lab. A play can accidentally teach a fixed turn order. Run it twice, delaying a different actor, and label the simplifications. Leave rollouts and failure detection for another performance.

**Decision test.** Give ten students a fresh trace with an assigned Pod whose container has yet to start. Continue if eight identify the next responsible actor and explain why increasing the replica count would miss the problem. A student who merely remembers where to hand the envelope has yet to pass.

## What I checked for overlap

I searched titles and bodies of open issues on 22 December in [Learn Ukrainian](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues) (116), [KubeDojo](https://github.com/kube-dojo/kube-dojo.github.io/issues) (50) and [machinery](https://github.com/agentic-machinery/machinery/issues) (123). Searches included *archive rescue*, *digital preservation*, *name collision*, *swapped citations*, *restore drill*, *silent film* and *paper cluster*. I checked [the general plan](../../../plans/general-plan-v4.md), A1 v5, `docs/plans`, `docs/epics`, KubeDojo’s [lab plan](https://github.com/kube-dojo/kube-dojo.github.io/blob/main/docs/labs-project-plan.md) and [route plan](https://github.com/kube-dojo/kube-dojo.github.io/blob/main/docs/curriculum-route-action-plan.md), and the release drill above.

The closest neighbours are [history through primary evidence](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14189), [the anthology](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14078), the existing restore exercise and [Daily Dojo recall](https://github.com/kube-dojo/kube-dojo.github.io/issues/4417). I found no proposal in that set where a literature reader decides whether an engineer has recovered a collection by proving who did what. That is the new part of the first idea. The search cannot cover unrecorded conversations.

## My pick

Build **Archive rescue** first. The silent film gives a beginner an audience and the paper cluster makes an invisible system visible. Only the rescue gives a literature class and an engineering class a shared final exam. Open the first session with the two Zakhars. End it by asking who collected the songs. If the class can show exactly how Olha Roshkevych lost her credit and put it back, we have taught a recovery skill and made a Ukrainian collector’s work harder to erase in the same fifteen minutes.
