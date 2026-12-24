# Learner signals: do readers finish what they start?

The site counts visits with [GoatCounter](https://www.goatcounter.com/help/privacy). On a biography or a
history lesson it also sends up to four events, each at most once per opened page. Readers find the same
facts, without the detail, at `/privacy/`.

## The numbers

| Number | Name in the counter | When it is counted |
| --- | --- | --- |
| Opened | `/bio/roksolana` (a page, not an event) | The page became visible. |
| Half read | `half:/bio/roksolana` | Half of the words of the story were on the screen long enough to be read. |
| Read to the end | `end:/bio/roksolana` | Half read, and also the last quarter of the story's words: at least four fifths of them, with the last line. All in the same opening of the page. |
| Exercises finished | `exercises:/bio/roksolana` | Every exercise with something to click was tried. |
| Went on | `next:/bio/roksolana` | The reader followed a link to another page of ours, from the text, the menu or the footer, with a click, the keyboard or the middle button. A link opened through the browser's own menu is not seen. |

- **Long enough** means 5.5 words a second, twice the pace that the pages promise (165 words a minute).
  Time goes to the lines on the screen, from the top down; a line is about ten words. On a zoomed page a line
  counts while half its width is on the screen, or while it fills half the screen's width. Time stops when the page is in the background or a
  window lies over it. A page left open never gets past its first screen.
- **The story** is the chapters of a life, or a history lesson up to its map or dates. Sources, word lists
  and places to visit do not count.
- GoatCounter counts a reader once per page and event as long as its session lasts, eight hours at most. So
  each number is a number of visitors, not of clicks. Openings in two sessions count twice, even when only
  minutes lie between them.
- For the Monday report give the event next to "opened" of the same page and week. The two are counted at
  different moments: a lesson opened on Sunday night and finished after midnight is "opened" in one week and
  "end" in the next. So a share is an estimate, can pass 100 percent, and is left out when nobody opened the
  page that week. Four weeks together give a steadier share than one.

## What they cannot say

- **Whether anybody understood or enjoyed it.** The text was on the screen; that is all we know.
- **Who read, or whether the same person came back.** That would need a mark on the reader's device without
  asking, and Safari deletes such marks after seven days. We leave it out.
- **Who finished on a second evening.** Reading starts from zero each time the page is opened. Somebody who
  reads the first half today and the rest tomorrow counts as "half" today and as "half" and "end" tomorrow;
  after 60 percent today, the last 40 percent tomorrow count as nothing. So "end" is lower than the truth,
  most of all for long lives.
- **Whether exercises were right.** Finished means tried. Ten history lessons end with questions to talk
  about, and the lives of Ivan Sirko and Olena Stepaniv have nothing to click, so they never send this number.
- **The full number of readers.** We do not count browsers that ask not to be tracked, blocked counters, pages
  without JavaScript, or people who read faster than 330 words a minute.
- **Much, while the numbers are small.** With fewer than about 30 openings a week, one reader moves the share
  by several points. Give the counts, not only the percentage.

## Whose visits do not count

- Test browsers: they mark themselves as automatic, and GoatCounter drops them, like crawlers that say so.
- Every copy on our own machines: `localhost`, `[::1]`, private addresses and files opened from disk.
- Our own browsers on the public site, once somebody has ticked the box at `/privacy/` in them. Do this once
  in every browser you use for checking pages. Readers can do the same.

## Where it lives

- `site/src/trail-post/learn-signal.ts` holds all of it. The frame of the new pages (`TrailPostShell.astro`)
  loads it. A new page is counted without any work of its own when its text stands in `.chapter .par p`, or in
  `.l-part .l-text`, and its exercises in `#practice`, as in the biographies.
- `site/astro.config.mjs` loads the counter, unless the browser sends Do Not Track or Global Privacy Control.
- `site/public/count.js` is GoatCounter's own file with a few changes marked `LU`: it never sends the part of
  an address after `?`, because a searched word stands there; it knows `[::1]` as our own machine; and
  GoatCounter's own address ending `#toggle-goatcounter` only switches the counter off, never on. Repeat
  them after an update; the tests fail without them.
- Tests: `site/tests/unit/learn-signal.test.ts` and `site/e2e/learn-signal.spec.ts`.

To see what a page sends, open the network list of the browser and filter for `goatcounter`. An event has
`e=true`, the name above in `p`, the width of the screen in `s`, and no title or previous page.
