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

## Drawings

GPT-6.3 Astra drew the art of this design in December 2026. Every drawing is an
original vector study after the objects that its entry names. The object and its
place are facts; the arrangement, the colours and the setting are invented. No
museum photograph is copied or traced. Never present a drawing as evidence.

`art/register.json` lists them all: subject, English description, museum object,
place, source link and licence. `marks` are small signs, `scenes` have one
drawing for day, one for night and a note where they fit, and `studies` are kept
with their record but never shown (the Crimean Tatar Örnek flower).

- A mark: name it in the `marks` of TrailPostShell, then use `<Band mark="oak" beat={5} />`
  or `<use href="#tp-m-oak" />`.
- A scene: `scene('bend')` from `art/scenes.ts` gives `{ day, night }`, each with
  `src` and `alt`. Show one of the two by theme, with `loading="lazy"` below the
  first view. An empty `alt` is right when the text beside it says the same.

A page carries only the marks it names and loads only the scene it shows. For a
new drawing, add the SVG and its entry: a mark in `art/`, the two files of a scene
in `art/scenes/`. `tests/unit/trail-post-art.test.ts` fails
for a drawing without a full entry, a scene without its night, and an SVG with a
script or an outside address.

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

Before publishing a life, add `whats_new` to its entry. Set `published` inside
that object to the editorial release instant with seconds and a UTC offset.
Include `en_title` and paired plain-text notes `uk` and `en` about one concrete
detail from the story. Check the translation against the original. The catalog
rejects published lives without this material. Drafts never appear. The page
and Atom feed use the person number for a stable link and show the latest
publications first. An optional later `updated` instant records revisions
without changing the original release order.

Use `site/src/data/whats-new.json` for a collection, section or correction.
Give it the same fields plus `uk_title`, a permanent `id` outside the `bio-`
namespace, the `kind` and a public track entrance in `href`. For a correction
to a life, use its `person` number in place of `href` and explain the earlier
claim and the corrected reading with a source in the linked work.

For visual checks run `node src/trail-post/bio/build-fixture.mjs` from site.
It prints an isolated output directory with Danylo and the complete timeline.
Browser tests use synthetic readers in a separate fixture. Never deploy either
directory. The regular site build has no draft mode.

## Adding an A1 lesson

A lesson of the new A1 course is data. Put `lesson.ts` in a new folder under
`site/src/data/a1/lessons` and export `lesson` with the type `Lesson` from
`site/src/trail-post/lesson/lesson.ts`. The page `/preview/a1-lesson-NN/`
appears by itself, hidden from search engines. No page code is needed. The
type lists the blocks and exercises there are; the page numbers the exercises.

- Text is plain, with four marks: `{key}` is a word that plays its recording,
  `**і**` is Ukrainian print, `*m*` is an English letter or word spoken about,
  `[text](https://…)` is a link. A key without a recording stops the build.
- Give the cover one scene, and a part a scene where it helps the lesson, two
  to four in all. A scene is a print from `art/scenes` with a day and a night
  file, or an inline drawing whose colours come from the `--art-*` names in
  `lesson/art.css`. Outlines are warm brown, in the colours of the prints.
- Name the object behind a print in the credits, with a link to its museum
  record. Other pictures carry an alt text, and a photo a caption with its
  author, licence and link.
- `title` is the one in `plans/a1-course/lessons.tsv`. `subtitle` may say what
  the lesson teaches. Every exercise has an h3.
- Each part gets the next ornament of the register, on its stamp and on the
  trail. The trail stands beside the text on a wide screen. On a phone it is
  one line at the top that opens to the list, like the map of a life.
- Colours, type and cards of the exercises live in `lesson/lesson.css` under
  `.tp-lesson`. The same exercises on the site's other pages stay as they are.
  Blue belongs to the vowels, because the text of lesson 1 says so.
