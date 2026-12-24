# Records of the comparison with the sources

One file for each public page, `bio/<slug>.json` or `hist/<slug>.json`. The site does not show them. Do not
write them by hand; `npm run source:record` does. The steps are in
[`docs/bio-epic/source-check.md`](../../../../docs/bio-epic/source-check.md).

| Field               | What it is                                                                                                                                                                          |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `checks[]`          | One comparison: `date`, `checker`, `wrote`, the sentences `read` out of all sentences `of` the page, and the `faults`                                                               |
| `checks[].faults[]` | The sentence, its `kind` (`wrong`, `stronger`, `reference`, `uncheckable`), `why`, and how it was `settled`: `corrected`, or `kept: <reason>`                                       |
| `sentences`         | By part of the page, the fingerprints of the compared sentences that stand on it now. A semicolon ends a passage. Before `\|` stands what a note, label, title or caption is beside |

`waiting.json` lists the pages that were public before the check existed and have no record yet. It only gets shorter.
