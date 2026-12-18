# Trail Post for lives and history

The entrance is a book spread. The current section is the masthead link and
the site menu crosses sections. The two songbook drawings and the rose adapt
[shirt Tk-4041, Sumtsov Kharkiv Historical Museum](https://museum.kh.ua/kolektsiia/tk-4041/).
The book is an imagined setting. Its day and night scenes keep the original
3:2 proportions. The bands use the Trail Post stamp paper, spacing and beats
with marks from the shared art register. The A1 preview keeps its own frame.
The unit test compares shared colour and type tokens in both themes.

Use TrailPostShell with a section name and URL. Timeline accepts labelled
periods. Colour accompanies the printed period and never substitutes for it.
Use ochre, pine, indigo or madder to distinguish neighbouring periods. Use
quiet for sensitive material. It removes ornamental bands and retains evidence.
In StoryReader the recurring mark joins chapters, the dated rail returns to a
paragraph, and the map highlights its place. On phones the map folds into a
place label. A list under the years gives the same stops without the drawing.
The family tree links to notes. The dictionary and evidence dialogs return
focus to the passage. Saving a chapter is opt-in and local to the page.
Clearing the checkbox removes it. Exercises open only on request.

## Adding an entry

In site/src/data/bio/entries, give each slug one entry.json and the credited
WebP pairs named in it. Use the stable person number in people.json, including
its gaps. The schema in story.ts defines the fields. Each paragraph has a
number, plain text or glossary references, and evidence. Stops and dates use
those numbers. Map indices select drawings. Pin and optional layer IDs refer
to the drawing's data-place and data-layer attributes. The source groups
ev1 and credit collect paragraph evidence and licences automatically.
Rich blocks are trusted repository-authored fragments, like the source
edition. Keep scripts, event handlers, remote embeds and styles out of them.

Put the stable person number in `site/src/data/bio/series.json` under `order`
at the intended reading position. Reserve numbers before writing if useful.
Unwritten lives and drafts are skipped. A duplicate number or a published life
outside the order stops the build. The first published life starts the series.
Each reader links to the following published life by its current title and slug.

For an optional transition, append an object to `passages` in the same file.
Use `from` and `to` for the two person numbers and `body` for an array of rich
blocks. The passage appears only when those lives are consecutive in that
direction after filtering. Leave headings and links to the reader template.

Start with published set to false. Only after editorial approval and a
Ukrainian reader's sign-off change that entry's flag to true. The same list
drives links, pages and picture endpoints. The separate timeline.json switch
requires every person to have one checked row with n, years, an HTTPS source,
period and tone. Preserve uncertainty in the years label. Unfinished lives get
a source link only. Changes under site/src/data require manual Pages certification.

For visual checks run `node src/trail-post/bio/build-fixture.mjs` from site.
It prints an isolated output directory with Danylo and the complete timeline.
Browser tests use synthetic readers in a separate fixture. Never deploy either
directory. The regular site build has no draft mode.
