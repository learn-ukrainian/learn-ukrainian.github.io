# A1 word-card parity for W5

The W2 selection matches 64 of the 236 recovered card IDs and their VESUM
entry IDs. The other 172 recovered cards lack a selected counterpart. The census
uses the spelling claims in the five slice manifests and checks that their
inventory and the W2 selection name the same VESUM snapshot.

| Recovered slice | Recovered | Matched | W2 held as ambiguous | VESUM entry absent from the word store |
| --- | ---: | ---: | ---: | ---: |
| 2 | 11 | 2 | 0 | 9 |
| 3 | 45 | 42 | 3 | 0 |
| 4 | 60 | 1 | 0 | 59 |
| 5 | 60 | 7 | 1 | 52 |
| 6 | 60 | 12 | 1 | 47 |
| Total | 236 | 64 | 5 | 167 |

W2 selects 279 card IDs. Of those, 215 sit outside the recovered cohort.

## Reproduce the census

From the repository root, run:

```bash
.venv/bin/python -m scripts.atlas.word_card_parity census
```

The JSON has one membership row per recovered card ID. Each row gives the slice,
the VESUM entry ID, the W2 word ID when available, and the reason for the
membership result. At the W5 starting revision, the stdout SHA-256 is
`3bc31d3ce08591f0343ff3ef6a0627de8daeb799f4c52f71432bef21e587628d`.

## Field comparison remains open

Zero of the 236 recovered cards have a verified field comparison. W3's
`word_card_assembly build` accepts a frozen pilot manifest and refuses the W2
selection with `REFUSED: Invalid object fields`. Twenty of the 150 pilot IDs
appear in the recovered slice manifests. Two of those twenty also appear in
the W2 selection.

The [recovery receipt](../../../../data/datasets/word-cards/receipts/a1-original50-recovery.json)
pins five historical assembly files by SHA-256. The Git tree contains the receipt.
The comparator requires the five files it pins.

Given those files and a complete directory of word-card JSONs from one builder
run, use:

```bash
.venv/bin/python -m scripts.atlas.word_card_parity compare \
  --recovery-receipt data/datasets/word-cards/receipts/a1-original50-recovery.json \
  --recovered slice2.json slice3.json slice4.json slice5.json slice6.json \
  --built-cards build/cards
```

The comparison reports all 236 membership rows even if the build emits fewer
cards. For each available pair it checks spelling, part of speech, gender,
aspect, paradigm, stress, and CEFR. It preserves the literal values and paradigm
slot keys from both outputs. A difference stays unresolved until its source
evidence supports a classification. Missing built cards remain visible in the
coverage count.

In a fixture run, one identical pair gave zero differences. Removing its
selected stress mark produced one unresolved stress difference with the
source locators from both cards. The comparison refused the fixture when
checked against the historical recovery pins.

[W5 acceptance criteria](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/13581)
