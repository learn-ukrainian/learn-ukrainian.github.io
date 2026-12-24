# Records of the comparison with the sources

One file for each public page, `bio/<slug>.json` or `hist/<slug>.json`. The site does not show them. Do not
write them by hand; `npm run source:record` does. The steps are in
[`docs/bio-epic/source-check.md`](../../../../docs/bio-epic/source-check.md).

| Field               | What it is                                                                                                                                                                                          |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `checks[]`          | One comparison: `date`, `checker`, `wrote`, the sentences `read` out of all sentences `of` the page, and the `faults`                                                                               |
| `checks[].faults[]` | What the sentence `said` and a fingerprint of its `words`, its `kind` (`wrong`, `stronger`, `reference`, `uncheckable`), `why`, and how it was `settled`: `corrected`, or `kept: <reason>`          |
| `sentences`         | By part of the page, the fingerprints of the compared sentences that stand on it now. Each is made of the words, the sentence before them, and what a note, label, title, caption or stop is beside |

`waiting.json` lists the pages that were public before the check existed and have no record yet. It only gets shorter.
