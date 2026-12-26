# Ideas round, 22 December 2026

Proposals for things Learn Ukrainian and KubeDojo could build. Each folder holds one paper, `proposal.md`, and its demo.
A paper often has two or three ideas; the table has one line for each.

These are proposals, not accepted designs. Only the ideas marked "decided" have a build plan, in [`plans/`](plans/README.md).

## The ideas

| Idea | What it is | For whom | State |
| --- | --- | --- | --- |
| [The first true line](first-true-line/proposal.md) | At the end of a lesson, one real line of Ukrainian literature in which the learner knows every word | Beginners, then all levels | Decided 2026-12-23, [plan](plans/first-true-line.md). The card is built, not shown in a lesson yet (#14431) |
| [Situations](situations/proposal.md) | A short talk on the phone screen, at the clinic, in a café or on the way, where the learner picks each answer | A1 learners | Decided 2026-12-23, [plan](plans/situations.md) |
| [Two lives](situations/proposal.md) | Two biographies side by side at an event that both people lived through | Readers of the biographies | Decided 2026-12-23, [plan](plans/situations.md). Waits for more biographies |
| [Dojo to lab](situations/proposal.md) | From a missed question straight to the exercise that shows the answer | KubeDojo learners | Decided 2026-12-23, [plan](plans/situations.md) |
| [Cloud dictionary](cloud-dictionary/proposal.md) | Ukrainian names for cloud terms, with case forms, reasons and real sentences | Ukrainian engineers | Decided 2026-12-23, [plan](plans/cloud-dictionary.md). Work item: kube-dojo/kube-dojo.github.io#4963 |
| [Text X-Ray](text-xray/proposal.md) | Paste a Ukrainian text and see stress, level and Russianisms, or find the mistakes in a real text | Learners from A2, teachers | Decided 2026-12-23, [plan](plans/text-xray.md) |
| [Your name on the wall of Saint Sophia](sophia-names/proposal.md) | Type your name and see who scratched the same name into the wall | Everybody | **Built**, public since 2026-12-24 (#14432) |
| [Rehearse a hotel call](hotel-call/proposal.md) | Say your own dates and nights to a hotel, then check each answer | A2 learners studying alone | Not decided |
| [The walls of Saint Sophia](sophia-walls/proposal.md) | A map of all inscriptions in the cathedral, in two languages, with photographs | Readers of history | Not decided |
| [KubeSim](kubesim/proposal.md) | Find and repair a broken cluster in the browser, without a cluster | KubeDojo learners | Not decided |
| [Last train](last-train/proposal.md) | A puzzle: every night booking fails while the service still meets its target | KubeDojo learners | Not decided |
| [The earliest I knew](last-train/proposal.md) | Listen and tap as soon as you know which picture is meant | A1 learners | Not decided |
| [Read the rests](last-train/proposal.md) | Decide who is speaking in a literary passage from its punctuation | Readers of literature | Not decided |
| [Archive rescue, the two Zakhars](two-zakhars/proposal.md) | Repair a broken archive that takes two people for one | Classes of engineers and readers together | Not decided |
| [A silent film to dub](two-zakhars/proposal.md) | Direct a partner who cannot see the film, with the words of the first lesson | Beginners in a class | Not decided |
| [A cluster made of envelopes](two-zakhars/proposal.md) | Four students play the parts of a Kubernetes cluster | KubeDojo classes | Not decided |

The first papers also described some of these ideas in a shorter form. The later paper holds:

- First true line and cloud dictionary: their own folders, not the second and third part of `sophia-names/proposal.md`.
- Text X-Ray and KubeSim: their own folders, not `sophia-walls/proposal.md`.
- Two lives and Dojo to lab: `situations/proposal.md`, not the second and third part of `hotel-call/proposal.md`.

## Where each folder comes from

The files were saved from closed drafts. The papers have new links, because the files moved. Everything else is unchanged,
apart from two notes in the `README.md` of `text-xray` and `kubesim`, the old folder names in commands, and one
command in `sophia-walls`.
GitHub keeps every commit named here.

| Folder | Draft | Commit | Left out |
| --- | --- | --- | --- |
| `first-true-line` | #14243 | `b75af6a4026dcfdbf61e1ee161649dec459ae956` | nothing |
| `situations` | #14246 | `02080ad38e8ab942b7e90e57f7a6c2d3d6fea3fc` | nothing |
| `hotel-call` | #14242 | `fb5875eae5fc75810273b4c698b0da8631ea5b1d` | nothing |
| `cloud-dictionary` | #14245 | `983b8982a504114a5330bbe6b1221c9c6d3b5f49` | nothing |
| `text-xray` | #14247 | `bbb2c41f36a89767930baf2c2f52985c6fda828e` | `data/`, one megabyte written by `build_data.py` |
| `kubesim` | #14250 | `f58cd9d0aae13cc7c153450d10820db2985a3b6d` | `data/offline-mirror.js`, a second copy of `data/incidents.json` |
| `sophia-names` | #14227 | `0a49654d20c35699de72d8a9e6cdc118712cd790` | nothing |
| `sophia-walls` | #14225 | `da0248e034f0f423e6944d75c7a16f5f1f6bb6bc` | its demo, a first Text X-Ray that `text-xray` replaces |
| `two-zakhars` | #14223 | `cfdb66b01b54185d111a93aafe97ddf7fd5ee81d` | nothing |
| `last-train` | #14238 | `9e22a7da54d857ecb5b58ff8fcb81cc176dbc28a` | nothing |

## How to open a demo

Most demos are one `index.html` that opens straight from the disk. `text-xray` and `kubesim` need a local web server;
their `README.md` says how.
