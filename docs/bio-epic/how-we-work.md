# How we work on Ukrainian history and biographies

We audit the existing pages, repair them, then continue [one plan by era](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/13931).
The two coordinators share decisions. One follows the lives and the other the lessons.
Each checks the other’s proposed corrections against the page and the evidence.

## Read the page before reading its reviews

Start with the page a learner can open. Record its address, version and date.
Keep unpublished drafts and source collections separate. A missing record tells us
what we still need to verify. It says nothing on its own about the quality of the story.

1. Give a fresh Gemini 4 Neon session the whole page to read as a teacher, in Ukrainian.
   Leave it free to say where the story draws a learner in and where it loses them.
   Keep previous verdicts and suspected faults out of the brief.
2. Open the sources behind the claims. For each concern, record the passage, the
   source and the exact place to check. Distinguish a contradiction, a claim stronger
   than the evidence, and a source we could not open. Report how much we checked.
3. Read the story again for interruptions. In [the lesson on the walls of Saint Sophia](https://learn-ukrainian.github.io/hist/sofia-walls/),
   the inscription names witnesses but leaves the buyer’s own name a mystery.
   That puzzle belongs in the opening. The inscription number and line numbers
   belong in the note. Keep attribution in the story when it matters who spoke,
   when witnesses disagree or when certainty would mislead.

Read the lives and lessons of one era side by side. Look for contradictions, two names
for the same thing, a scene told twice or a question another page answers.

For the standard of storytelling, read the lives of Danylo Romanovych, Hryhorii Skovoroda,
Ivan Franko, Ivan Sirko, Olena Stepaniv, Olha of Kyiv, Vasyl Stus and Viktoriia Amelina.
For each page, say what can stay and whether it needs a small correction, a section
retold or a fresh telling of the whole story. Record open questions separately.

## Repair the same story

Reopen the evidence before acting. Under the [repair rules](../runbooks/repair-page.md#who-decides),
a change to an accepted page (version 1.0 or later) needs the project owner’s decision.
For lives and history lessons, the owner has already authorized correcting and reporting
proven factual errors. Check for repeats in captions, maps and exercises. For any other
change, get agreement first. Present one complete page at a time for a decision.

A repair can introduce a new error. Compare each changed sentence with its source
and read it again with its neighbours, including any repeats elsewhere on the page.

## Continue by era

Start from the [410 biography plans](../../curriculum/l2-uk-en/plans/bio).
Before assigning a writer, check the [decisions on the list](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14211),
existing source packs and held pull requests. Flag gaps or disputed placements.
Only the owner changes the list.
Give each person and event one main telling and link to it from related pages.
A life follows the person’s choices. A lesson explains what changed and for whom.

Give writers their assignments in Ukrainian. Start with the project’s own Ukrainian
sources and tell the history from Ukraine’s perspective. Never use Russian-language
material as proof. Check forms in VESUM, meanings, paradigms and stress in ULIF,
and spelling against the 2019 orthography. For dictionary gaps, use SUM-20, then
VTS by name. Never use SUM-11. Leave unresolved questions open.

Keep [one branch and pull request per page](../runbooks/one-page-one-pull-request.md).
Follow the [life](../../plans/workflow/life.json) or [history](../../plans/workflow/history.json)
workflow for the required evidence and which checks to repeat after a change.
After the [sentence checks](source-check.md), give the finished page to a fresh Neon
session for a free teacher reading. If Neon wrote or edited a life, Claude Opus
provides the independent reading required by the life workflow. Resolve concerns and
have the changes reread.

A teacher’s reading and a coordinator’s check are separate from approval.
The reviewer of record must come from a different company from every author.
Approval and passing checks must cover the exact commit. Only the owner can
authorize a new page to go public. Verify the live page and version after release.
