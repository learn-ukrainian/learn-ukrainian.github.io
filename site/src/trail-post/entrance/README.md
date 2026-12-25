# The entrances of the biographies and of history

`/bio/` and `/hist/` are one page with two contents. Both serve three readers:

- one with **nothing** takes the story under «Почніть звідси» ([which one](#where-a-newcomer-begins));
- one with a **name, a place or a year** uses the field, or opens the plain list under it;
- one with a **time** follows the row of twelve eras to an era, and from there to its own page.

An era on an entrance shows up to six stories. `/hist/era/<id>/` shows all of them, the
events and the people side by side, stage by stage.

## Where a newcomer begins

`begin` in `sections.ts` names the stories in their order. The biographies offer one. History offers
Trypillia first and the walls of Saint Sophia second, under «Потім прочитайте». Each of the two has
one line that says why to read it, with facts from its lesson only. We do not know who the people of
Trypillia were, so the page never calls them Ukrainians. An unpublished story is left out and the
next one moves up; when none is published, the entrance offers its first published story.

## A new story

Nothing here changes. A published life (`published: true` in its `entry.json`) and a published
history lesson appear by themselves on their entrance, in the list, in the search and on the page
of their era. An unpublished story is never named, counted or linked.

- **A life** stands where `stage` in `src/data/bio/timeline.json` puts it. Every person of the plan
  already has one. It is an editorial choice: the time when the person mattered most, which is
  often not the time of birth. Change the word to move the person.
- **A history lesson** stands where its `year` falls.
- The six stories come from all stages of the era in turn. Within a stage the order is that of
  `series.json` for lives and of the years for events.

## Eras

`src/data/history/eras.json` holds the twelve eras and their stages. No stage has more than about
40 people of the plan, so the largest era stays readable. An era with `quiet` (war, terror, famine,
occupation) has no mark, no arch and a double rule. `art` names the object behind the drawing.

The drawings are the scenes `ERA.1` to `ERA.12` of `../art/register.json`. A page asks for the day
or the night drawing, never for both, with and without JavaScript. A drawing is never shown as evidence, and the pages say so.

## See it at full size

From `site/`:

```bash
node src/trail-post/entrance/build-fixture.mjs 410 140
```

This builds both entrances with 410 test lives and 140 test events in a temporary directory and
prints its path. Nothing in `src/pages` imports it, and the public build cannot reach it.
`e2e/trail-post-entrance.spec.ts` checks the same build.

## What museums, encyclopedias and reading series taught

1. The National Gallery lets people choose a time by its years and shows the count beside each
   period. Our row of eras does the same.
2. It splits a large period into smaller ones. Our eras have stages.
3. Its list of artists puts a painter with one work beside one with fifty, and neither looks
   empty. Our list prints only names and years.
4. It says that names of periods are open to debate. We print the years beside every name.
5. A search without a result says so in words. Ours does too, and the field stays filled.
6. The Rijksmuseum shows about five stories of a group and then a way to the rest. We show six,
   or three on a phone.
7. «Локальна історія» shows three or four stories of a theme and a link to all of them.
8. It also shows a thin theme as it is, without filler or promises. So do our small eras.
9. The Oxford Dictionary of National Biography puts the search field first, because most of its
   readers arrive with a name. Our field stands before the eras.
10. It also shows its ten newest lives, a way in for a reader who has no name in mind. We offer
    one story to begin with, and in history a second one after it.
