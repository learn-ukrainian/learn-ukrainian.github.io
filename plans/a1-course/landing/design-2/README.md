# Design 2: the stamp sheet

Not chosen on 2026-12-24, and kept because its sheet may replace the list of units if the chosen design becomes too long.
Nothing builds these files. They worked at commit `ee1737af34`, the last head of pull request #14523, with its tests.

| File | Its place in the site |
| --- | --- |
| `Stamps.astro`, `stamps.css` | `site/src/trail-post/a1/` |
| `a1-entrance-stamps.astro` | `site/src/pages/preview/` |

To use only the sheet, take the section `id="course"` of `Stamps.astro` and the rules for `.sheet`, `.stamp` and `.drawer`.
Two things have changed since: `Able.astro` has no `count` any more and shows all examples, and every unit has a drawing,
so the branch for a unit without one can go.
