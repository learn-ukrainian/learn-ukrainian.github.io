# A1 word-card parity for W5

All 236 recovered A1 slice cards (slices 2–6, pinned in
[`a1-original50-recovery.json`](../../../../data/datasets/word-cards/receipts/a1-original50-recovery.json))
are accounted for against the W2 selection (`registry/atlas/a1/selection.json`)
and the code-built A1 cards from `scripts/atlas/word_card_assembly.py`.

## Cohort membership (236 recovered cards)

| Recovered slice | Recovered | Matched and compared | W2 held as ambiguous | VESUM entry absent from word store |
| --- | ---: | ---: | ---: | ---: |
| 2 | 11 | 2 | 0 | 9 |
| 3 | 45 | 42 | 3 | 0 |
| 4 | 60 | 1 | 0 | 59 |
| 5 | 60 | 7 | 1 | 52 |
| 6 | 60 | 12 | 1 | 47 |
| Total | 236 | 64 | 5 | 167 |

W2 selects 279 card IDs; 64 match the recovered cohort by card ID and VESUM
entry ID, and 215 sit outside the recovered cohort. The five W2-held cards are
`W-001` (`wc_h54f47k5py6b`), `W-081` (`wc_ea2fvbcb6p3k`), `W-088`
(`wc_043h3npd7ed4`), `W-234` (`wc_a4ndp7w0v8dq`), and `W-275`
(`wc_cxjtr6481e7t`).

## Field parity summary (64 compared cards, 7 code-filled fields)

Before the W5 builder fixes (`cards_sha256`
`2ac14958a4f62e33df935565df4e92e30dbe8571564bc733a6d2af87797cb1c3`), the
comparator reported 80 literal field differences across the 64 compared cards
(plus one hidden match-on-empty on `cefr` for `хліб`). Fixing three builder
bugs eliminated every builder-bug difference and raised the verified A1 build
to 279 cards / 4,458 assertions (`cards_sha256`
`3493aa07c248665b83b4b7fc3a845c62bffe0b33f866a974b2cd4208450b515a`,
`word_card_assembly verify` passed 4,458/4,458 locators with 0 errors).

| Field | Before fix | Builder bugs fixed | After fix | Remaining classification |
| --- | ---: | ---: | ---: | --- |
| `spelling` | 0 | 0 | 0 | — |
| `pos` | 0 | 0 | 0 | — |
| `aspect` | 0 | 0 | 0 | — |
| `gender` | 3 | 0 | 3 | 3 `old-card error` |
| `stress` | 2 | 1 | 1 | 1 `old-card error` |
| `cefr` | 11 | 9 (+1 revealed) | 3 | 3 `newer-store fix` |
| `paradigm` | 64 | 5 (`impers` slot) | 64 | 7 `old-card error`, 57 `newer-store fix` (49 slot-key format only, 8 slot-key + `:arch`/`:alt`) |
| Total | 80 | 15 card-field bugs | 71 | 11 `old-card error`, 60 `newer-store fix`, 0 `builder bug` |

Post-fix parity report stdout SHA-256:
`f7d64ec4112910ca4887bc10cebe0945b6c420e089f74d1de200dd6d6be932e6`.

## Builder bugs fixed in W5

1. **Dropped VESUM verb impersonal forms (`impers`)** in
   `scripts/atlas/word_card_sources.py` (`vesum_slot`, `vesum_paradigm`,
   `compare_paradigms`): `vesum_slot` previously ignored `impers`, silently
   dropping `-но/-то` forms on all five compared verbs (`дати` → `дано`,
   `любити` → `люблено`, `писати` → `писано`, `пити` → `пито`,
   `бачити` → `бачено`) and 10 verbs across the 279-card build. `vesum_paradigm`
   now retains `impers` under canonical slot `impers`, while `compare_paradigms`
   excludes `RELATED_FORMS` symmetrically on both ULIF and VESUM.
2. **Dropped ULIF headword stress on agreed same-target homonym splits** in
   `scripts/atlas/word_card_assembly.py` (`a1_ulif_stress_entries`,
   `assemble_a1_lexeme`): `assemble_a1_lexeme` previously asserted ULIF stress
   only when `a1_ulif_identity` returned a single sense-allocation candidate.
   Non-personal-name entries now reuse `headword_ulif_stress` with raw-page
   authenticity verification, recovering `ручка` (`wc_wmqrn30c224z`, `ру́чка`)
   in the cohort and 7 siblings across the 279-card build (`ферма`, `дзиґа`,
   `кувати`, `прапор`, `дружина`, `папір`, `диван`), while keeping all 10
   personal names held (`ulif_proper_name_kind_unbound`, PR #13592 R1 F1).
3. **Over-narrow A1 PULS CEFR binding and `adv:pron` POS mismatch** in
   `scripts/atlas/word_card_assembly.py` (`_a1_puls_pos`, `a1_puls_cefr`,
   `assemble_a1_lexeme`): `assemble_a1_lexeme` previously required
   `len(by_entry) == 1 and candidate is not None`, and `puls_witnesses` mapped
   `adv:pron` to `pron` instead of `adv`. A1 CEFR now binds when the VESUM
   entry is unique for its `(proper, puls_pos, compatible_aspect)` class with
   no conflicting ULIF headword stress, mapping only `noun`/`adj` pronouns to
   `pron` and keeping `adv:pron` as `adv`. This fixed all 9 missing cohort CEFR
   cards (`він`, `вона`, `воно`, `хто`, `той`, `ручка`, `стіл`, `як`, `так`)
   plus 40 siblings across the 279-card build (including `хліб`
   `wc_2pz4fz2mf1ye`), while continuing to fail closed on 11 same-POS multi-entry
   VESUM homographs and 1 conflicting-stress ULIF homonym (`дякувати`).

## Classified remaining differences (71 total, 0 builder bugs)

- **`gender` — 3 `old-card error`**: `wc_16se443s25m6` (`цей`, `adj`),
  `wc_fpqf4tvz9y1a` (`синій`, `adj`), `wc_hqegd3tewbkh` (`той`, `adj`). The
  historical slice cards wrongly asserted masculine gender `m` from the
  adjective citation form; adjectives inflect for gender and have no inherent
  lexical gender (already removed in the current slice replay and builder).
- **`stress` — 1 `old-card error`**: `wc_gfcfzpebf6wf` (`Іван`, `noun`,
  `prop:fname`). The historical slice card attached `ulif:entry:633` whose
  label (`іменник чоловічого роду, істота`) lacks a personal-name marker; the
  builder holds personal-name ULIF bindings fail-closed as
  `ulif_proper_name_kind_unbound` per PR #13592 R1 F1.
- **`cefr` — 3 `newer-store fix`**: `wc_2pz4fz2mf1ye` (`хліб`),
  `wc_9sx49mn7gh14` (`чай`), `wc_py0epqn7swtw` (`кава`). The historical slice5
  capture omitted PULS rows for these lemmas; the current `sources.db` supplies
  `A1` via `puls_cefr` IDs 355, 259, and 3931.
- **`paradigm` — 7 `old-card error`**: invariable cards `wc_08svjhdbe0fq`
  (`ще`, `adv`), `wc_da7t5vpprjw3` (`якщо`, `conj`), `wc_4653n4fkgz2n` (`як`,
  `adv`), `wc_ej8v791n10g9` (`добре`, `adv`), `wc_nyb2hw5v8fpn` (`ні`, `part`),
  `wc_tdpr4c96sg4p` (`так`, `adv`), `wc_m3m8szjcrpwb` (`додому`, `adv`). The
  historical slices emitted a 1-slot paradigm holding the uninflected lemma;
  the v1 builder records `not_applicable` with an empty paradigm.
- **`paradigm` — 49 `newer-store fix` (canonical slot-key format, 0 form
  differences)**: all 49 other inflected cards (44 initially + the 5 fixed
  verbs) have identical form sets once historical raw VESUM tag slot keys
  (e.g. `noun:anim:m:v_dav`) are mapped to canonical v1 dot-separated slot keys
  (e.g. `v_dav.s`, with raw VESUM tags preserved in `value["tags"]`).
- **`paradigm` — 8 `newer-store fix` (canonical slot-key format + `:arch`/`:alt`
  forms retained by VESUM `forms` view)**: `wc_2qm4y2v41d81` (`ти`: `тя`),
  `wc_4m61x36fvpyg` (`твій`: `твойого`), `wc_c1vmktebvgsd` (`вона`: `єї`),
  `wc_c2wqq0y4tdf3` (`мій`: `мойого`), `wc_n1kd5yjsendz` (`він`: `єго`, `него`,
  `єму`), `wc_tabtj29yne4z` (`ім'я`: `імени`), `wc_16se443s25m6` (`цей`: `цеї`,
  `цею`, `ціх`), and `wc_hqegd3tewbkh` (`той`: `теї`). Historical slices read
  `clean_analyses` (dropping `:arch`/`:alt`); the current VESUM `forms` view
  retains every visible form outside `bad`/`obsc`/`subst` and preserves the
  exact `:arch`/`:alt` tags on the paradigm assertion.

## Reproduce

```bash
.venv/bin/python -m scripts.atlas.word_card_parity census
.venv/bin/python -m scripts.atlas.word_card_assembly build \
  --manifest registry/atlas/a1/selection.json \
  --registry registry/atlas/identity/registry.json \
  --register docs/sources/permissions-register.yaml \
  --output "$TMPDIR/a1-build"
.venv/bin/python -m scripts.atlas.word_card_assembly verify \
  --manifest registry/atlas/a1/selection.json \
  --registry registry/atlas/identity/registry.json \
  --register docs/sources/permissions-register.yaml \
  --output "$TMPDIR/a1-build"
.venv/bin/python -m scripts.atlas.word_card_parity compare \
  --recovery-receipt data/datasets/word-cards/receipts/a1-original50-recovery.json \
  --recovered slice2.json slice3.json slice4.json slice5.json slice6.json \
  --built-cards "$TMPDIR/a1-build/cards"
```

Census stdout SHA-256:
`3bc31d3ce08591f0343ff3ef6a0627de8daeb799f4c52f71432bef21e587628d`.

[W5 acceptance criteria](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/13581)
