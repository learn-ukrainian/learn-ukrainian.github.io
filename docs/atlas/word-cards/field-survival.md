# Which fields survive from the sources to the A1 learner view

**Card:** #15285 · **Measured:** 2027-01-02 UTC, cards built at commit `6f3530ebc119` · counts only, no dictionary text.

A lexical field travels from the pinned sources to the shared word card, and from there to the learner view. The
shared word card (`word-card-v1`, made by `scripts/atlas/a1_v9/shared_card.py`) is the authoritative reusable record.
The learner view (`scripts/atlas/a1_v9/site_export.py`, read by `site/src/lib/lexicon/a1-v9-cards.ts`) is one
consumer of the same build. `scripts/atlas/learner_view_survival.py` compares the two card by card.

**Result.** 111 outcomes that the shared cards hold and the page is meant to show are lost on the way to learners.
Everything else that the page lacks is withheld on purpose, disputed, or already missing on the shared card.

## Root causes

| Root cause | Meaning | Outcomes |
| --- | --- | ---: |
| `carried_or_projected` | the learner view holds the value, as it is or in learner form | 26,102 |
| `intentional_learner_omission` | the shared card holds it, the learner view leaves it out by decision | 723 |
| `missing_source` | no evidence after a finished search, or no source in the frozen inputs | 13,347 |
| `extraction_gap` | not extracted yet (50,602), or held by the shared card and lost in the export (111) | 50,713 |
| `unresolved_conflict` | the sources disagree and nobody has decided | 41 |
| `not_applicable` | the field cannot exist on this card; not a loss, so not a root cause | 2,525 |

An outcome is one field of one subject: the card, one meaning, or one slot of the paradigm. A field of a meaning is
therefore counted once for each meaning. "Not extracted" is the shared card's own reason `extraction_not_finished`:
nobody has finished the search, so the number also covers words for which the sources may hold nothing. Every
outcome without a value keeps the cause that the shared card gives, whatever the page does with the field. Where an
outcome holds several values, one lost value makes it a gap.

## Denominators

| Count | All shared cards | Cards of the learner view |
| --- | ---: | ---: |
| cards | 978 | 832 (`published_cards`) |
| `unique_lemmas`: different headword spellings, case ignored | 972 | 830 |
| `homonyms`: cards that share their spelling with another card | 12 | 4 |
| `linked_forms`: inflected forms of the word list that point to a card | 328 | 294 |
| `senses`: meanings with a lasting `ws_` identity | 4,556 | 4,505 |
| `senses_without_lasting_id` | 1,232 | 541 |

`published_cards` counts the cards that `site-export` releases from this commit. The data file committed for the site
held **one** card at this commit; compared alone it gives 1 card, 1 lemma, 0 homonyms, 6 linked forms and 9 senses.

The other 146 shared cards have no learner card. The report lists every reason (`unpublished_cards_by_reason`); the
largest are no committed decision (80), no admitted example (31) and no ULIF source (11). One card can have several.

### The whole A1 inventory

The cards come from the **1,516** entries of `registry/atlas/a1-v9/words.json` at this commit. The builder expands one
of them into a further card by a recorded decision, which makes 1,517 rows:

| Rows | Count |
| --- | ---: |
| compiled cards, all of them on the shared side | 978 |
| words that wait and have no card yet | 204 |
| inflected forms linked to a card | 335 |

The frozen draw `registry/atlas/release-1/draw.json` pins an earlier A1 list of 1,515 entries. Since #15328 the list
has one more: `wc_10mgt14195re` and `wc_fmhppmhr5c1t` are two homonyms of the same VESUM entry 255511. Both have a
shared card here, neither has a learner card yet. So the frozen draw says nothing about whether every card of today's
list survives. The comparison joins cards by `wc_` id and meanings by `ws_` id, never by VESUM entry.

## What the learner view does with each field group

The source of this table is `FIELD_DISPOSITIONS`; the numbers are outcomes on the 832 cards of the learner view.

| Field group | Learner view | Place in the view | Why | Shown | Omitted | No source | Not extracted | Lost on the way | Conflict | N/A |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `spelling` | carried | `headword` | the word itself | 832 | 0 | 0 | 0 | 0 | 0 | 0 |
| `stress` | carried | `stress.readings` | every sourced reading is shown | 712 | 0 | 0 | 0 | 0 | 0 | 120 |
| `pos` | carried; `grammar`: projected | `grammar, name_kind, provenance.ulif_entries` | part of speech, gender, aspect, animacy, conjugation; the dictionary header stays on the shared card | 2,920 | 0 | 0 | 0 | 98 | 39 | 0 |
| `paradigm` | projected | `forms.tables` | slots are arranged as tables | 13,521 | 0 | 0 | 181 | 0 | 2 | 373 |
| `homograph_of` | projected | `slug, linked_forms` | finished cards of one spelling share a page; a linked form is listed only where its spelling repeats | 7 | 158 | 0 | 667 | 0 | 0 | 0 |
| `definition_uk` | carried | `meaning, meaning.other_senses` | every meaning with its lasting ws_ identity; candidates and dictionary redirects stay on the shared card | 6,208 | 44 | 0 | 148 | 11 | 0 | 39 |
| `gloss_en` | not yet exported | — | no certified English gloss exists yet | 0 | 0 | 0 | 4,641 | 0 | 0 | 0 |
| `examples` | projected | `examples` | admitted sentences of the chosen meaning only | 696 | 0 | 0 | 3,906 | 0 | 0 | 39 |
| `government` | projected | `meaning.government` | only what the chosen meaning governs | 55 | 509 | 0 | 4,079 | 0 | 0 | 39 |
| `aspect_pair` | projected | `grammar.aspect, forms.tables[].headers` | own aspect, and the partner verb as a table column; the partner record stays on the shared card | 47 | 0 | 0 | 51 | 2 | 0 | 732 |
| `collocations` | not yet exported | — | no source extracted, no place on the page | 0 | 0 | 4,602 | 0 | 0 | 0 | 39 |
| `synonyms` | not yet exported | — | not extracted, no place on the page | 0 | 0 | 0 | 4,602 | 0 | 0 | 39 |
| `antonyms` | not yet exported | — | not extracted, no place on the page | 0 | 0 | 0 | 4,602 | 0 | 0 | 39 |
| `idioms` | carried | `idioms` | keys of the idioms placed at the ULIF entry | 340 | 0 | 0 | 4,634 | 0 | 0 | 0 |
| `proverbs` | not yet exported | — | no source extracted, no place on the page | 0 | 0 | 4,602 | 0 | 0 | 0 | 39 |
| `style` | projected | `meaning.qualifier, meaning.other_senses[].qualifier` | printed inside the qualifier of its meaning; labels of the dictionary header stay on the shared card | 732 | 12 | 0 | 3,863 | 0 | 0 | 39 |
| `heritage_status` | not yet exported; `regional`: projected | `meaning.qualifier (regional only)` | no heritage source extracted; a regional label is printed inside the qualifier of its meaning | 17 | 0 | 815 | 3 | 0 | 0 | 0 |
| `etymology` | omitted on purpose | — | not for A1 learners | 0 | 0 | 832 | 0 | 0 | 0 | 0 |
| `spelling_variants` | not yet exported | — | no source extracted, no place on the page; never counted as a form of the paradigm | 0 | 0 | 832 | 0 | 0 | 0 | 0 |
| `paronyms` | not yet exported | — | not extracted, no place on the page | 0 | 0 | 0 | 4,602 | 0 | 0 | 39 |
| `job_names` | projected | `meaning.definition, meaning.other_senses[].definition` | read as the pointing definition of the meaning | 7 | 0 | 0 | 4,595 | 0 | 0 | 39 |
| `diminutives` | projected | `meaning.definition, meaning.other_senses[].definition` | read as the pointing definition of the meaning | 8 | 0 | 0 | 4,594 | 0 | 0 | 39 |
| `word_family` | not yet exported | — | not extracted, no place on the page | 0 | 0 | 0 | 4,602 | 0 | 0 | 39 |
| `audio` | not yet exported | — | no source extracted, no place on the page | 0 | 0 | 832 | 0 | 0 | 0 | 0 |
| `picture` | not yet exported | — | no source extracted, no place on the page | 0 | 0 | 832 | 0 | 0 | 0 | 0 |
| `component_of` | not yet exported; `frequency`: omitted on purpose | — | phrase links are not extracted; frequency is for internal use | 0 | 0 | 0 | 832 | 0 | 0 | 0 |
| `excluded` | omitted on purpose | — | excluded by decision (fields-v10.md, row 27) | 0 | 0 | 0 | 0 | 0 | 0 | 832 |

Idioms and collocations are separate groups, and so are spelling variants and the forms of the paradigm. None of
them is ever counted in the place of another.

## What is lost or disputed, and who owns it

The Atlas team (#15285, with the dictionary work in #14568) owns all of these:

1. **Second aspect partner, 2 cards** (`wc_g06dmpq2f7ks`, `wc_vp3aveq28p8m`). The shared card holds two bound
   partners, the table has one partner column.
2. **Grammar without a place in the learner view, 98 cards:** the note that ULIF prints no plural (51), the class of a
   pronoun (15), the type of a conjunction (15), the reflexive counterpart of a verb (9), and "plural only" (8).
3. **Number marks of a meaning, 11 meanings.** The dictionary prints "plural only" (6) or "singular only" (5) above a
   group of meanings, and the page shows the meaning without it.
4. **Conflicts, 41 outcomes.** Two are real: ULIF and the orthography of 2019 stress one form of two pronouns
   differently. The other 39 are names. There the shared card compares the kind of name and the ULIF label as rival
   values of `grammatical_label`, although both are true. The repair belongs in the shared card.
5. **Meanings without a lasting identity, 541 on published cards.** The page shows them with a reason in place of the
   `ws_` number; the shared card holds them back until the registry allocates one.
6. **Linked forms, 7 of 335.** The builder links them by a recorded binding. The shared card takes only the links
   that the word list itself names, so these never reach it and the report cannot count them.

Values that the shared card keeps without vouching for them are counted for each field with their reason
(`values_held_back_on_the_shared_card`): among others 1,926 waiting idioms, 1,618 rare, archaic or unshown forms, 222
sentences and 53 unreviewed aspect partners.

## How to repeat it

Run in a checkout of the commit, with the stores in `data/` or named by `LU_SOURCES_DB` and `LU_VESUM_DB`:

```bash
IDIOMS=data/datasets/word-cards/builds/ulif-idioms/ulif_idioms.json
.venv/bin/python -m scripts.atlas.a1_v9 build --out "$TMPDIR/build"
.venv/bin/python -m scripts.atlas.a1_v9.shared_card --build "$TMPDIR/build" --idioms "$IDIOMS" \
  --out "$TMPDIR/shared/shared-cards.jsonl"
.venv/bin/python -m scripts.atlas.a1_v9 site-export --out "$TMPDIR/site/a1-v9-word-cards.json" --idioms "$IDIOMS"
.venv/bin/python -m scripts.atlas.learner_view_survival --shared-dir "$TMPDIR/shared" --site-dir "$TMPDIR/site" \
  --out "$TMPDIR/survival.json"
```

| Input | Version |
| --- | --- |
| Sources | `sources.20261219T173955Z-db66648454b9` |
| VESUM | `4bf9f54fa803c64313c9bfadfe37e71585a6548d380b674614d9a396d65b7632` |
| ULIF idioms | `ulif_idioms@sha256:b1493206fc9560eb` |
| Shared card rules | `a1-v9-shared-card.v1` |
| Learner view file, SHA-256 | `309b8319beb303f20bfce126fa872bdc3ecde8a11ac53c7d9784fcaf918e7dec` |
| Report, SHA-256 | `863f43f080d1aff845d485eca26ab9a957710a0f465341a7a0ef6e038c19b4a6` |

The comparison refuses two inputs of different builds. Only A1 is measured here; the broader inventory that #15285
names is still open.
