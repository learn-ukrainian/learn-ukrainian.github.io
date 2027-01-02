# One thing · Dovbush and the pail of milk

This is a wide timing study for [#14929](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14929).
The only film input is [dovbush.json](scenes/dovbush.json). Keep the rendered files off the site.

## Words

The [public biography, paragraph 80](https://learn-ukrainian.github.io/bio/oleksa-dovbush/#a80)
supplies the first sentence. [Paragraph 81](https://learn-ukrainian.github.io/bio/oleksa-dovbush/#a81)
supplies the question and the manager’s quotation. Join the two parts of the quotation with
one space at the comma. Preserve the spelling inside the quotation and the full stop after the
closing guillemet. The last statement opens [the section on feeding an outlaw](https://learn-ukrainian.github.io/bio/oleksa-dovbush/#khlib).
The end card repeats the question and gives the page title and address.

## Drawings

The model is [Коновка з кришкою](https://commons.wikimedia.org/wiki/File:Коновка_з_кришкою.jpg)
in the Hutsul Museum in Verkhovyna. The photograph by Viktoriia Pechkina (2020,
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) shows close vertical grain,
two wide, flat hoops and a deep side handle. The drawing omits the lid to reveal the milk.
The Museum Fund of Ukraine’s [Коновка Р-2004](https://museum.mincult.gov.ua/collections/konovka-r-2004)
in the Klymentii Sheptytskyi Museum of Folk Architecture and Rural Life in Lviv gives a
second view of the open rim and describes a handle cut with the stave.

Neither record identifies the vessel in the letter. The dawn meadow, light, four pairs of hands
and passes from one to the next are staging. The count represents beats in the scene.
All artwork in `art/` is original SVG for this study, [CC BY-SA 4.0](../../../LICENSE-CONTENT.md).
The separate handle and knot move across the view as the vessel turns. Each grip is drawn
once and used on both sides at different angles and heights.

## Sound

`sound/milk.ogg` is one edited Foley cue. Three drops from craigsmith’s
[Wooden Drops](https://freesound.org/people/craigsmith/sounds/438854/) give the wooden bucket
its resonance. Each has a short layer of real milk from Denis Chapon’s
[goats milking pouring out milk from bucket](https://freesound.org/people/Denis%20Chapon/sounds/191823/).
Both recordings are [CC0](https://creativecommons.org/publicdomain/zero/1.0/).
The edit trims, filters and slows the bucket drops and mixes them with the milk.
There is no voice, score or ambient track.

## Render privately

Use the unchanged [Way 2 renderer](https://github.com/learn-ukrainian/learn-ukrainian.github.io/tree/59d848acc0dd6f1364fc591e346071033de3e2c4/site/scripts/videos-way-2)
with its bundled Alegreya fonts (Juan Pablo del Peral, SIL OFL), the site’s Playwright
dependencies, sandboxed Google Chrome and ffmpeg with libx264. The commands below run from
the repository root in a fresh scratch directory. The pinned commit is on
`claude/cto-opus56-video2`. Fetch that branch first if the commit is absent.

```bash
work=$(mktemp -d)
git archive 59d848acc0dd6f1364fc591e346071033de3e2c4 site/scripts/videos-way-2 site/e2e/support/hardened-browser.mjs | tar -x -C "$work"
ln -s "$PWD/site/node_modules" "$work/site/node_modules"
ln -s "$PWD/site/scripts/videos-one-thing" "$work/site/scripts/videos-one-thing"
node "$work/site/scripts/videos-way-2/render.mjs" --scene site/scripts/videos-one-thing/scenes/dovbush.json --format wide --pages 2 --out "$work"
```

Add `--sheet` for the timed sheet. The renderer resolves filenames from its own
`art/` and `sound/` directories, so the scene uses sibling paths. Only the wide picture
has been composed for this study. The renderer also checks vertical caption bounds.
