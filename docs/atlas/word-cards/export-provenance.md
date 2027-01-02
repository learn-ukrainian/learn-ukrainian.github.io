# Word-card exports: where permission and origin are checked

This page maps every check that decides whether a word-card value may leave the project (#15281). The shared card
schema is in [schema.md](schema.md), the A1 record in [certification-spec-v9.md](certification-spec-v9.md).

The single authority is `appears_in` in the
[permissions register](../../sources/permissions-register.yaml): `internal`, `site` and `dataset` are separate
decisions. `permission_status` describes outreach and admits nothing. A source without a row is unknown and is
admitted nowhere.

## The two adapters

| | A1 pages | Shared cards |
| --- | --- | --- |
| Input | `word-card.v3` records | `word-card-v1` cards, plus the derivation companion |
| Code | [`a1_v9/site_export.py`](../../../scripts/atlas/a1_v9/site_export.py) | [`word_card_admission.py`](../../../scripts/atlas/word_card_admission.py), written out by [`dataset_projection.py`](../../../scripts/projects/open_model_data/word_cards/dataset_projection.py) |
| Destination | `site` | `site` or `dataset`; one run has one destination |
| Unit that is withheld | Example, further meaning or idiom; otherwise the whole card | One assertion, and everything derived from it |
| Where a refusal shows | `refused` in the exported document; `links_waiting` for idioms | `source_breakdown.filter_reasons` in the manifest |
| Register | Read again on every export. Missing or malformed: nothing is written | Must match the digest pinned in the card. A card built before a change is refused |

## Site and dataset eligibility, step by step

| Step | Check |
| --- | --- |
| Register | `schemas/permissions-register.schema.json` and `tests/validate/test_permissions_register.py` keep the rows whole |
| A1 build | `a1_v9/examples.py` admits only listed tables and books and re-reads each passage by digest and span. `a1_v9/build.py` rebuilds meanings, forms and stress from the stores |
| A1 export, record | `validate_finished_card_sources`: every form, stress, meaning, example and decision names its source row; no text of a model |
| A1 export, permission | `withhold_ineligible_sources` and `_withhold_ineligible_idioms`: each of those sources has `site` scope now |
| Shared card | `admit`: certification for this destination, register digest, then per assertion status, withdrawal, scope, mapping, review and citation |
| Derived value | `admit`: a generated value needs an active derivation record whose inputs are all admitted to the same destination |
| Dataset file | `create_release` copies only admitted fields, each with its citation. Headwords and outer properties are not copied |

## Which register row an A1 value needs

| Value | Register row | If the row lacks `site` |
| --- | --- | --- |
| Forms and grammar | `vesum` | Card refused |
| ULIF entry, name note | `ulif` | Card refused |
| Stress | Row of each evidence entry (`ulif`, a dictionary, `pravopys_2019`, `course_authored` for reviewed overrides) | Card refused |
| Form made by a spelling rule | `pravopys_2019` | Card refused |
| Chosen meaning, and the meanings its pointer names | `sum20`, `sum20_slovnyk_mirror` or `vts_busel_slovnyk_me` | Card refused |
| Further meaning | Row of its own article | That meaning is left out |
| Example | `textbooks`, `literary_corpus`, a dictionary, or `ulp_private` for the learner books | That example is left out; a card without any other example is refused |
| Gloss of the marked word | Row of its dictionary | Its example is left out |
| Idiom | `ulif` or `frazeolohichnyi` | The idiom and its links are left out and counted as `source_not_site_eligible` |

## Withdrawing a source

1. Remove the scope from the register row. For one record of a shared card, pass a withdrawal selector instead.
2. Rebuild the shared cards, so that they pin the new register, and certify them again.
3. Run both exports again. A release made with a selector also writes a withdrawal notice.

Nothing is withdrawn from a file that already exists. The published A1 document changes only when it is exported and
deployed again; the page itself does not read the register.

## English written by a model

A model gloss is an assertion in the field `gloss_en` of a shared card. It is exported with:

| Evidence | Field |
| --- | --- |
| Producer and revision | `producer.kind: generator`, `producer.method: model`, `producer.name`, `producer.version` |
| Source sense | `subject.id` (`ws_…`) and `source_meaning`, the one `definition_uk` extract of that sense |
| Exact text and settings | `output_sha256`, `configuration_sha256`, `inputs` |
| Review | `review.record`, `review.lane`, and `review.approved_for` with this destination |
| Citation | The register row of the project, `course_authored`, never the dictionary of the meaning |

An attested field has none of `producer`, `source_meaning` and `review`. A gloss is withheld when its derivation
record is missing, when any of the evidence above is missing or stale, or when its meaning is withheld. An assertion
that the companion names as generated is withheld if the card calls it an extract.

The A1 document has no field for a model text, and its records keep `translations` empty by design
([design-v9.md](design-v9.md)). A record that carries a translation, an English gloss or a producer other than
`source_extract` is refused as `generated_text_in_site_record`, so it is neither printed as a quotation nor dropped
in silence.

## Known limits

- **Tatoeba has no register row.** Both adapters withhold its sentences. An A1 card whose only example is from
  Tatoeba is refused until the register owner adds a row.
- **Learner books in shared cards.** `a1_v9/shared_card.py` files them under `textbooks`, which has dataset scope,
  while the register lists them as `ulp_private`, which has none. University books (`uni-*`) likewise have a row of
  their own, `textbooks_university`, without dataset scope. `admit` withholds a `textbooks` assertion that names
  such a book in its locator, record key or passage, with the reason `misattributed_source`. One that names no book cannot be recognised. The converter itself
  is a separate follow-up.
- **The label needs the companion.** If a card calls a gloss an extract and the companion does not name it either,
  only the certification review can notice.

Proof: `tests/atlas/test_export_provenance_15281.py` runs both adapters over one synthetic register.
