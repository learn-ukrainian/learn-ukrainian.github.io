# Dictionary Check of Lives and History Lessons

A public life or history lesson cannot land with a word that no dictionary has, or with a stress mark on a word card that
ULIF contradicts. The author asks the dictionaries once for each text. CI only compares, because it has no dictionaries.

## For the author

After every change of a text, before you ask for a review:

```bash
.venv/bin/python -m scripts.story_checks bio/<slug> --receipts     # or hist/<slug>
```

It takes about ten seconds and needs the Sources server on your machine. It prints each fault with file, line and what
to do, and lists words to look at. It writes the receipt `site/src/data/language-checks/bio/<slug>.json`; commit it with the
text. Without `--receipts` the command does what CI does.

| It says | What to do |
| --- | --- |
| `no dictionary has “…”`, `VESUM marks “…” as wrong` | Correct the word. If it is quoted, put it in «…» |
| `the stress of “…” is wrong` | Take the stress of ULIF |
| Either, but the word is right | Add it to `site/src/data/language-checks/accepted.json`, with the source or the reason |
| `the dictionary receipt is old` or `is missing or cannot be read` | Run the command above |
| `look at: …` | Decide yourself. Most of these are right, so CI does not stop them |

`accepted.json` holds for all pages. The reviewer reads each new line of it.

## What it covers

- Every word outside quotations that starts with a small letter: story, notes, cards, captions, questions, sources. It must be
  in VESUM or ULIF. So must the word on a card. The parts of a compound are looked up one by one.
- Every stress mark on a word card. A card without one is caught by
  `trail-post-bio-series.test.ts` and `trail-post-history-series.test.ts`.
- Hidden pages are checked when you name them, but CI asks for a receipt only when `published` is set.

## What it does not cover

- Words with a capital letter, so also a misspelt first word of a sentence, and the spelling of names.
- Quotations («…», `<q>`, `<blockquote>`, the cards of the questions) and lines with two or more words in old
  letters such as ѣ or ъ.
- A wrong word that exists: «кіт» for «кит», a wrong case, a paronym.
- A stress that ULIF does not have. The command lists it.
- An adjective in -ський that no dictionary has, such as «добжинський». Those found so far come from a place and are right. The
  command lists them. One that VESUM marks as wrong, such as «бразільський», is still a fault.
- Russianisms. The lists of Antonenko-Davydovych and UA-GEC gave 53 firm findings on the first 35 pages, nearly all of them in
  quotations or right in their sentence. The command lists what it finds outside quotations.

## What leaves the review order

The Ukrainian reviewer of a life or a lesson no longer checks these two points, and the order says so:

1. whether each word form in the page's own text exists;
2. whether the stress marks on the word cards agree with ULIF.

The reviewer still reads everything else in the list above, and judges the new lines of `accepted.json`.

## Mechanical text check in CI (`check_lesson_text.py`)

`scripts/ci/checks.sh` runs `scripts/audit/check_lesson_text.py --changed-vs-base origin/main` on every pull request.
It reads only new and changed lines of lessons (`site/src/content/docs`, `curriculum/l2-uk-en`), biographies
(`site/src/data/bio/entries/*/entry.json`), history lessons (`site/src/data/history/lessons/*/lesson.json`), and
history drafts (`plans/history-drafts/*/draft.md`). Certain mistakes are errors and fail CI; suspicions are warnings
and never block.

```bash
.venv/bin/python scripts/audit/check_lesson_text.py                       # changed lines vs origin/main
.venv/bin/python scripts/audit/check_lesson_text.py --files <path> ...    # whole draft or file
.venv/bin/python scripts/audit/check_lesson_text.py --all-published       # all published pages vs baseline
.venv/bin/python scripts/audit/check_lesson_text.py --proper-names        # proper names spelt two ways
```

### What it covers

Beside internal identifiers, split letters (`и`+`\u0306`, `і`+`\u0308`), invisible characters, mixed Latin/Cyrillic
words, non-breaking spaces, line-end cut words, missing full stops after `«…[!?…]»`, known Russianisms, and bare tool
names (#14258), the check covers four deterministic language rules (#14219):

| Check | Level | Rule |
| --- | --- | --- |
| Quotation marks and apostrophe | error | Ukrainian prose uses `«…»` (nested `„…“`) and one apostrophe character `’` (U+2019). Straight `"…"`, English curly `“…”` in Ukrainian prose or inside `«…»`, outer `„…“`, and `'` (U+0027) or `ʼ` (U+02BC) between Cyrillic letters are errors. English sentences quoting a Ukrainian word and JSON/YAML/JSX syntax are spared. |
| Stress in word lists | error | Word lists in biographies (`glossary`), history lessons (`words` blocks), history drafts (`## Слова`), MDX `<VocabCard>`, and `vocabulary.yaml` use combining acute `U+0301` on a vowel only, never on one-syllable words, and one mark per simple word (hyphenated compounds carry one per part). Biographies, history lessons, and history drafts also require stress on every polysyllabic headword (except quoted old spellings `«…»` and non-initial capitalized names). |
| Forbidden sources in citations | error / warning | **Error:** `СУМ-11` (`sum.in.ua`, 11-volume 1970–1980 edition) is never cited as a source, and no Russian-language dictionary, linguistic site (`gramota.ru`, `academic.ru`, `ru.wiktionary.org`, `ru.wikipedia.org`, `bigenc.ru`, Ожегов, Ушаков, Даль, Фасмер, БСЭ/БРЭ), or Russian-letter/`.ru` entry in a word-list `source` field is used for meaning, form, or stress. **Warning:** banned Russian-language historical collections listed in `docs/best-practices/russian-language-books.md` (excluding `перша публікація`/`першодрук` provenance notes) and non-linguistic `.ru`/`.su` links. Quoted historical documents marked with `<q>`, `<blockquote>`, `class="say|old|src-w|src-raw"`, `«…»`, or old orthography (`ѣ`, `ъ`), as well as photo credits, are allowed. |
| Proper-name spelling consistency | warning | Compares mid-sentence proper names against the registry built from all published pages (biographies, history lessons, public core lessons) to flag names written in two ways (letters such as `г`/`ґ`, doubled consonants, internal `и`/`і`/`ї`/`е`/`є`/`ь`, hyphen vs space/joined, apostrophe presence/absence). Inflected cases of the same name (including Ukrainian consonant gemination such as `Січ`/`Січчю`, `Поділля`/`Поділлям`) are ignored. |

### Known findings on existing pages

Pre-existing findings across published pages are recorded in `scripts/audit/known_text_findings.json`, sorted by page
and line. The list only gets shorter: CI fails if a pull request adds any entry to `known_text_findings.json`. After
fixing existing pages, prune resolved entries with:

```bash
.venv/bin/python scripts/audit/check_lesson_text.py --all-published --write-known
```

### Immersion band for lessons

The share of Ukrainian text against `compute_immersion_band()` (`scripts/curriculum/pedagogy_config.py`) is already
checked elsewhere and is not duplicated in `check_lesson_text.py`:

- `scripts/audit/phases_gates.py` (`evaluate_immersion`, gated by `scripts/audit/gates.py:evaluate_immersion` inside
  `scripts/audit/audit_module.py`) checks module Cyrillic share (`scripts/audit/cleaners.py:calculate_immersion`)
  against `get_immersion_range()`.
- `scripts/audit/ulp_fidelity_gate.py` (`_ratio_check`) and `scripts/build/linear_pipeline.py` check the UK:EN ratio
  against `get_immersion_range()`.
- Fresh builds enforce the band's English-channel rules in `scripts/build/fresh/assemble.py`
  (`compute_lesson_immersion_band`) and `tests/build/test_fresh_page_invariants.py`.
