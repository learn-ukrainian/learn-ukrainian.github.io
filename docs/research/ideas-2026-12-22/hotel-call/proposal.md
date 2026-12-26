# Three features for someone studying alone

## 1. Rehearse a hotel call with your own dates

An A2 learner sees their arrival date, the number of nights and three questions from a hotel receptionist. They can change the stay by one night and check how to say the new dates and duration in Ukrainian before they call.

**Build this first.** The learner already has a reason to get the answer right. A date on the calendar and a date in an answer sound different. The page shows exactly which word changes. The learner can then put the phone down and use the answer.

[Open the demo](index.html) · [See the phone view](phone.png)

On GitHub, download the raw HTML file and open it in a browser with JavaScript. It works offline. The lesson link goes online.

![The March stay and its three answers on a desktop](desktop.png)

**Try it in a minute.** Start with 5–10 March from [A2 lesson 6](https://learn-ukrainian.github.io/a2/genitive-dates-numbers/). Tap minus once. The arrival stays put. Now the answer is «До дев’ятого березня.» and the stay is «Чотири ночі.» Choose **Спробуйте самі** and **Інший приклад**. The month turns into digits too. Say each answer before revealing it. After the third, tap **Ще одна ніч**. Can you change just the two answers that need to change?

**What we have.** The [dialogue, month table and three example stays](../../../../curriculum/l2-uk-en/a2/genitive-dates-numbers/module.md) give us March, June and July. The [exercises](../../../../curriculum/l2-uk-en/a2/genitive-dates-numbers/activities.yaml) use fixed answers. The lesson explicitly asks readers to change one detail, then leaves them to check it themselves. [B1’s treatment of ordinals](https://learn-ukrainian.github.io/b1/cases-with-ordinal-numerals/) explains why only the last word changes in a compound day number.

**What to add.** Put this one exercise beside the hotel matching task, `act-4`, through the [lesson generator](../../../../scripts/generate_mdx/core.py) that produces [the lesson page](../../../../site/src/content/docs/a2/genitive-dates-numbers.mdx). Keep the existing matching exercise. [Word Atlas](https://learn-ukrainian.github.io/lexicon/) already lets people look up individual words, and [Practice Hub](https://learn-ukrainian.github.io/practice/) has [case drills](../../../../site/src/components/practice/GrammarTrack.tsx). What the call needs is a date calculator and a small set of checked forms. It needs no pasted text, new deck, microphone or account.

**First version and risk.** Allow three person-days including Ukrainian review. Start today by trying this file beside the dialogue. It covers arrivals in 2026–28 and stays of 1–31 nights. A stay can cross a month or year. The numeric range includes the years. The spoken replies give day and month, as in the lesson. Switching to a shorter month moves an impossible date to its last day. The page models one correct reply and lets the learner compare it with their own. It cannot judge pronunciation or rule out another valid answer.

**Test the benefit.** Give ten A2 learners five minutes with the dialogue and ten the same time with the demo. The next day, have each answer a new booking request that crosses a month boundary, then extend it by a night. A Ukrainian speaker who does not know the groups checks whether both stays were conveyed accurately, accepting natural alternatives. Continue if at least seven demo users succeed and at least three more succeed than in the reading group.

## 2. Read about one week in Lviv through two lives

Beside the locked First World War lesson on the history page, a reader sees two short passages about Lviv in September 1914. They can put the passages together to explain what happened to someone who left and someone who stayed, and point to the source for each account.

**The first reading is already there.** In [Olena Stepaniv’s biography, paragraphs 33–35](https://learn-ukrainian.github.io/bio/olena-stepaniv/#a33), she left on 2 September. The account lists the books in her pack but leaves open how she got aboard. In [Ivan Franko’s biography, paragraphs 134–135](https://learn-ukrainian.github.io/bio/ivan-franko/#a134), he stayed. About two hundred Russian soldiers lodged in his home on the first night of the occupation. Compare [Stepaniv’s source note 30](https://learn-ukrainian.github.io/bio/olena-stepaniv/#e30) with [Franko’s note 79](https://learn-ukrainian.github.io/bio/ivan-franko/#e79), which cites his later letter.

**What to add.** A C1 reader browsing [history](https://learn-ukrainian.github.io/hist/) on a phone can read these five paragraphs in a few minutes. Give [row 88](https://github.com/learn-ukrainian/learn-ukrainian.github.io/blob/fb5875eae5fc75810273b4c698b0da8631ea5b1d/site/src/content/docs/hist/index.mdx#L145) a separate reading link, **Одне місто, дві історії**. Stack the two extracts and ask «Знайдіть у кожній розповіді згадку про початок окупації.» Tapping a paragraph opens its evidence and a link back into the full biography. Let the reader compare the date in one account with the less precise date in the other.

**First version and risk.** Budget two person-days for this one pair. Today, use the [published biography catalogue](../../../../site/src/trail-post/bio/catalog.ts) to select the two entries by slug and the paragraphs by number. Render their existing text and evidence links as [the reader](../../../../site/src/trail-post/shell/StoryReader.astro) does. In [LevelLanding](../../../../site/src/components/LevelLanding.tsx), keep the lesson locked and give no completion credit. Check both excerpts against their source notes whenever either entry changes. Never imply that the two people met, that both witnessed the occupation in the city, or that a later letter was written that night.

**Test the benefit.** Give ten readers the two ordinary [biography links](https://learn-ukrainian.github.io/bio/) and ten the paired reading. After five minutes, ask which account dates the departure, what Franko reported and what remains unknown. Keep it if at least seven readers of the pair can support all three answers and at least three more do so than with the links alone.

## 3. Take a missed Daily Dojo question to a real lab

After missing a question on their phone, a KubeDojo learner sees a short code such as **PODS2**. Later they can type it into Daily Dojo search on a laptop and go straight to an experiment that shows how a Pod can be running while a container is still unready.

**The first mistake to follow.** A learner thinks a Pod marked `Running` must be ready. In the [Pods pack](https://kube-dojo.github.io/daily/kubernetes-basics-module-1.3/), the lesson already explains the difference. Its [unit links](https://github.com/kube-dojo/kube-dojo.github.io/blob/dd3c34424e9ded322d06c6499c377aacf7caf789/src/data/daily/kubernetes-basics-module-1.3.ts#L200-L279) lead back to the reading and the full exercise. [Progress stays in that browser](https://github.com/kube-dojo/kube-dojo.github.io/blob/dd3c34424e9ded322d06c6499c377aacf7caf789/src/scripts/daily-state.ts#L1-L8). On another device the learner has to find the point again.

**What to add.** The code brings up a short set of links in [Daily Dojo](https://kube-dojo.github.io/daily/). Check the local prerequisites and start with [Setup](https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.3-pods/#setup). Predict how many containers will be ready. In [Task 1](https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.3-pods/#task-1-create-a-pod-with-a-shared-directory), look for `Running` beside `1/2`. In [Task 2](https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.3-pods/#task-2-make-the-page-available-and-prove-both-paths), see what changes when the writer creates the missing file. Keep [Cleanup](https://kube-dojo.github.io/prerequisites/kubernetes-basics/module-1.3-pods/#cleanup) in view. This is the lesson’s local exercise. The separate Killercoda lab starts fresh and covers different work.

**First version and risk.** Allow two person-days. Map `k8s-basics-1-3-r1-running-is-not-ready-q1` to one public code and those four anchors. The experiment demonstrates readiness. The question’s explanation still covers what happens to Service traffic. In [daily-player.ts](https://github.com/kube-dojo/kube-dojo.github.io/blob/dd3c34424e9ded322d06c6499c377aacf7caf789/src/scripts/daily-player.ts#L1190-L1228), show the code only after full feedback is available. In [daily-hub.ts](https://github.com/kube-dojo/kube-dojo.github.io/blob/dd3c34424e9ded322d06c6499c377aacf7caf789/src/scripts/daily-hub.ts#L647-L667), match the code locally before normal search. No personal data, marks or terminal state travel. Check the anchors at build time and retire the code if the exercise changes meaning.

Try it in both preview designs. [Card 4840](https://github.com/kube-dojo/kube-dojo.github.io/issues/4840) already covers returning to a lab panel and [4841](https://github.com/kube-dojo/kube-dojo.github.io/issues/4841) covers getting back to a lesson. Neither takes a specific misconception to a different device. Keep their completion rules and Daily Dojo’s English interface.

**Test the benefit.** Give two groups of ten people who missed the question identical laptops with the prerequisites installed. Give one group today’s links and the other the code. After a break, count who can find the task without help, produce the two observations, explain the difference and clean up. Continue if at least seven code users succeed and at least three more do so than with links.

## What the demo proves

The [browser check](verify.mjs) exercises touch at 320×640 and 390×844, and keyboard use at 1280×800. Run `node docs/research/ideas-2026-12-22/hotel-call/verify.mjs` with the site dependencies installed. I also compared checkout dates and night endings for all 33,976 possible stays against an independent calendar calculation and explicit count groups. I checked the Ukrainian forms with VESUM and ULIF through Sources. The estimates and pilot thresholds are proposals. No learner trial has run.
