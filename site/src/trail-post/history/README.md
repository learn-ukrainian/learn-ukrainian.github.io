# History lessons on the site

One lesson is one folder, `src/data/history/lessons/<slug>/`: `lesson.json` and its pictures.
A new lesson needs no page code.

## Bring in the next lesson

Run these from `site/`.

1. Take the approved folder `plans/history-drafts/<name>`. The reviewed page is
   `render/draft.html`; `render/SHA256SUMS` lists the approved files.
   The original pictures are not on `main`. They stay in the pull request of the lesson; put them
   next to the page again before you import it a second time.
2. Import it. `--year` is the year the story begins (negative before our era) and orders the
   section. `--era` is the colour that the period has in the timeline of the biographies: `ochre`
   for the princes and for independent Ukraine, `pine` for the Cossack age, `indigo` for the national
   revival, `quiet` for the revolution and the terror, `madder` for the resistance and the camps.

   ```bash
   node src/trail-post/history/import.ts ../plans/history-drafts/<name> \
     --slug <slug> --year=1054 --era ochre
   ```

   Write a year before our era as `--year=-3800`. If the page has no opening picture, name one from the lesson with `--cover <file>`. Then add its credit to
   `cover.caption` in `lesson.json`, in the words of the note under that picture.

   An import copies the approved page and knows nothing of later corrections. When you import a corrected lesson again,
   make every change of `tests/unit/history-corrections/<slug>.json` in the new `lesson.json` too.

   For the lists of the section, add `when`, the time alone (`"1240"`), and `place`, the main places
   (`["Київ"]`), to `lesson.json`. The first place stands in the lists; regions and
   other names that a reader may look for follow it. When `when` is more than the one year of `year`
   (`"XI–XIII століття"`), add `until`, the last year (`1300`). A search finds the lesson by every year from `year` to `until`.

3. The import stops, and says where, when a word, stress mark, link or picture would change, when
   the page has a part it does not know, or when a link leads nowhere. Extend `convert.ts` for a
   new part. Never edit the text to make it pass.
4. The import also stops when the script of the page holds words that would be lost. Home towns and
   the name of a moving map come along (`writeOut` in `convert.ts`); extend it for anything new.
5. Look at the hidden page. The test build shows it at `/hist/`:

   ```bash
   node src/trail-post/history/build-fixture.ts   # prints the folder of the built site
   ```

6. Land `lesson.json`, the pictures and the approved `render/draft.html` together. The tests compare
   the two again on every run, compare the text of the page in reading order, and run the text
   checks of the biographies: straight quotes, mixed scripts, words without stress, Wikipedia as a
   source, pictures without a credit.

A lesson starts with `"published": false`. It is then on no page, in no list and in no search. To
publish it, on the order of the editor in charge, set `published` to `true` and add `whats_new`.
A second import keeps both, and the year, `until`, the colour, `when`, `place` and a cover named with `--cover`. An opening
picture on the approved page always comes from the page, and then `--cover` is refused.

The addresses of the old history course, in `src/data/history/retired.mjs`, lead to `/hist/`. A
published lesson that takes one of them wins.

`letters.woff2` is the font that the approved page carries for old letters. In Saint Sophia it is a
small part of FreeSerif, free software under GPL 3 with the exception for embedding in documents.
Its license, source and list of characters are in `public/licenses/gnu-freefont.txt`; a lesson that
brings another font needs the same.

## Shape of `lesson.json`

`lesson.ts` holds the exact shape and checks it. In short:

| Part                                               | What it is                                                     |
| -------------------------------------------------- | -------------------------------------------------------------- |
| `approved`                                         | The approved page and its SHA-256                              |
| `year`, `era`, `title`, `label`, `period`, `cover` | The head of the lesson and its place in the section            |
| `nav`                                              | The short list of contents                                     |
| `letters`                                          | The lesson brings a font for historic letters, `letters.woff2` |
| `sections[].blocks[]`                              | The lesson itself, in reading order                            |

| Block       | What it is                                                                                                                                                                     |
| ----------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `row`       | A step of the story: text, headings, pictures, lists or a table, with its source notes. `kind: "myth"` marks a myth with its evidence. `at` ties the step to a stop on the map |
| `beside`    | One picture next to several rows, such as a photograph and its drawing                                                                                                         |
| `aside`     | A side story                                                                                                                                                                   |
| `map`       | A map or a plan of a building: drawings, close-up views, a legend and the list of stops                                                                                        |
| `dates`     | Events here and in the world, side by side                                                                                                                                     |
| `words`     | The dictionary                                                                                                                                                                 |
| `questions` | Questions to think about                                                                                                                                                       |

Text is HTML with links, emphasis and historic letters only. Drawings are plain SVG with their own
colours. A `fold` on a picture hides it behind a question until the reader opens it.
