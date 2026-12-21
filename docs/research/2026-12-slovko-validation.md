# Slovko Ukrainian WordNet (2026-12-15) Validation Report

> **Issue:** `learn-ukrainian #14177` (AC-01, AC-04) · **Generated:** `2026-12-21T09:55:38Z`
>
> **Evidential status:** Every automated flag below is a **suspicion**, not a linguistic
> verdict. Per #14177 AC-04, machine flags must be triaged by a Ukrainian review seat with
> `sources` authorities before anything is reported to the Slovko maintainers.

## Input provenance & reproducibility

- **Dataset:** Slovko Ukrainian WordNet (`slovko:2026-12-15`)
- **Zenodo DOI:** `10.5281/zenodo.25255780` — `slovko-wordnet-2026-12-15-18575.zip` (MD5 `d04c0abf7d4d8cb9c30623eecf4c2f09`, matches pinned: `True`)
- **Internal SHA-256 verified:** `slovko.xml` (`a991e5876c99a17d…`), `concepts.jsonl` (`6d0a87f4fd4b563d…`)
- **License declared in `release.json`:** `CC-BY-4.0` (`status=proposed`, `scope=slovko_original_contributions`)
- **Release review status:** `expert_gold=False` (model-reviewed; expert review pending per upstream release notes)
- **Denominator:** **19,034** senses (18,102 single-word, 932 multi-word) across **18,701** lexical entries and **18,575** synsets (501 lemma-less synsets excluded from sense checks)
- **СУМ-11 handling:** Excluded as a normative source; queried locally strictly to detect definitions, quotations, and Sovietization-risk entries traceable to СУМ-11.

```bash
.venv/bin/python scripts/research/slovko/validate.py --data-dir data/corpus_audit/slovko --out-dir data/corpus_audit/slovko/out --report-path docs/research/2026-12-slovko-validation.md
```

## AC-04: Flag counts per class (suspicions, not verdicts)

- **Senses with ≥1 suspicion flag:** 7,615 / 19,034 (40.0%)
- **Senses with no automated flag:** 11,419
- **Senses with release-supplied headword stress checked vs local ULIF:** 17,359
- **Senses with ≥1 СУМ-11 provenance/overlap flag:** 6,740

| Flag class (suspicion) | Count | % of senses | n | v | a | r | Meaning |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `sum11_example_text_match` | 6,361 | 33.42% | 885 | 2,120 | 1,656 | 1,700 | Example quote has high normalized overlap with a local СУМ-11 entry text for the same lemma (suspicion). |
| `sum11_cited_definition` | 700 | 3.68% | 0 | 0 | 0 | 700 | Sense dc:source explicitly cites sum11 (provenance flag). |
| `sum11_cited_example` | 696 | 3.66% | 0 | 0 | 0 | 696 | Example dc:source explicitly cites sum11 (provenance flag). |
| `vesum_missing` | 464 | 2.44% | 67 | 37 | 36 | 324 | Single-word lemma not found in local VESUM (suspicion). |
| `sum11_definition_text_match` | 393 | 2.06% | 266 | 64 | 51 | 12 | Definition has high normalized text/token overlap with a local СУМ-11 entry for the same lemma (suspicion). |
| `russian_shadow_suspicion` | 355 | 1.87% | 36 | 36 | 31 | 252 | In-process check_russian_shadow heuristic flagged the lemma (suspicion, not verdict). |
| `stress_ulif_not_found` | 273 | 1.43% | 33 | 1 | 1 | 238 | Slovko entry attaches a stressed headword, but local ULIF has no stressed form for that lemma (suspicion). |
| `style_guide_suspicion` | 189 | 0.99% | 51 | 58 | 49 | 31 | Lemma matches a headword/phrase in Антоненко-Давидович style_guide table (suspicion, not verdict). |
| `stress_mismatch_vs_ulif` | 177 | 0.93% | 58 | 30 | 50 | 39 | Stressed headword attached to Slovko entry differs from local ULIF stress index(es) (suspicion). |
| `vesum_pos_mismatch` | 143 | 0.75% | 15 | 0 | 0 | 128 | Single-word lemma exists in VESUM, but none of its POS tags match Slovko POS (suspicion). |
| `vesum_multiword_missing_token` | 37 | 0.19% | 36 | 0 | 0 | 1 | Multi-word lemma not in VESUM as a unit and at least one token is missing from VESUM (suspicion). |
| `antonenko_phrase_suspicion` | 24 | 0.13% | 7 | 5 | 10 | 2 | Definition or example matches a source-bound Антоненко-Давидович phrase pattern (suspicion, not verdict). |
| `sum11_sovietization_risk_suspicion` | 21 | 0.11% | 0 | 1 | 4 | 16 | Matched СУМ-11 entry has sovietization_risk > 0 AND a Sovietization keyword appears in Slovko's own definition/example (suspicion). |

## Sample flagged rows (30 examples across flag classes)

Every row has `verdict_class: suspicion` and requires review-seat triage before external reporting.

| # | Sense ID | Lemma | POS | Flags | Evidence summary | Definition (truncated) |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | `slovko-s-617831303534` | жовтневий | `a` | `sum11_example_text_match`, `sum11_sovietization_risk_suspicion` | СУМ-11 ex exact_substring; soviet_kw(example)=жовтнев | Який припадає на жовтень або характерний для цього місяця. |
| 2 | `slovko-s-617830303233` | офіційний | `a` | `antonenko_phrase_suspicion`, `sum11_example_text_match` | АД-phrase (example): Справа в тому, що → річ у тім, що; СУМ-11 ex exact_substring | Який установив, видав або засвідчив уповноважений орган чи … |
| 3 | `slovko-s-756b6164762d732d61766630303438` | з розстановкою | `r` | `vesum_multiword_missing_token` | missing tokens: розстановкою | Роблячи короткі паузи між окремими словами або послідовними… |
| 4 | `slovko-s-756b6164762d732d617630323538` | днями | `r` | `vesum_pos_mismatch` | VESUM POS: noun | В один із кількох днів незадовго до або невдовзі після моме… |
| 5 | `slovko-s-617830353136` | ринковий | `a` | `stress_mismatch_vs_ulif` | sum:РИ́НКО́ВИЙ vs ULIF:ри́нковий | Який міститься або відбувається на базарі чи характерний дл… |
| 6 | `slovko-s-617830303034` | великий | `a` | `style_guide_suspicion`, `sum11_example_text_match` | АД: Значний, чималий, неабиякий (великий); СУМ-11 ex exact_substring | Який своїми фізичними розмірами перевищує звичайні для пред… |
| 7 | `slovko-s-617834343438` | віл-інфікований | `a` | `vesum_missing`, `stress_ulif_not_found`, `russian_shadow_suspicion` | not in VESUM; ulif:ВІЛ-інфіко́ваний vs ULIF:none; ru=None conf=1.00 | Який живе з вірусом імунодефіциту людини. |
| 8 | `slovko-s-617830343733` | діючий | `a` | `vesum_missing`, `russian_shadow_suspicion` | not in VESUM; ru=None conf=1.00 | Який перебуває в експлуатації або продовжує виконувати свою… |
| 9 | `slovko-s-616368726f6d61746963` | ахроматичний | `a` | `sum11_definition_text_match` | СУМ-11 def exact_substring (J=0.20, C=1.00) | Безколірний, безбарвний |
| 10 | `slovko-s-617830393035` | правлячий | `a` | `vesum_missing`, `sum11_example_text_match` | not in VESUM; СУМ-11 ex exact_substring | Який перебуває при державній владі й визначає політику держ… |
| 11 | `slovko-s-756b6164762d732d617634363032` | вверх | `r` | `sum11_cited_definition`, `sum11_cited_example`, `sum11_example_text_match` | dc:source=sum11; example=sum11; СУМ-11 ex exact_substring | Проти течії, у напрямку до витоку річки. |
| 12 | `slovko-s-756b6164762d732d617634363036` | відколи | `r` | `sum11_cited_definition`, `sum11_cited_example`, `sum11_example_text_match` | dc:source=sum11; example=sum11; СУМ-11 ex exact_substring | З якого моменту почалася дія або триває певний стан? |
| 13 | `slovko-s-617830303031` | новий | `a` | `sum11_example_text_match` | СУМ-11 ex exact_substring | Який недавно виник або який недавно створили. |
| 14 | `slovko-s-617831383136` | більшовицький | `a` | `sum11_example_text_match`, `sum11_sovietization_risk_suspicion` | СУМ-11 ex exact_substring; soviet_kw(example)=більшов | Який належить до започаткованої Леніним політичної течії чи… |
| 15 | `slovko-s-617830333339` | низький | `a` | `antonenko_phrase_suspicion` | АД-phrase (example): у минулому році → торік | Який за величиною показника або ступенем розвитку поступаєт… |
| 16 | `slovko-s-756b776e2dd0b2d0bed180d0bed0bdd0bed0b2d0b8d0b920d0bfd182d0b0d1852d6e2d30313538313231362d3031` | вороновий птах | `n` | `vesum_multiword_missing_token` | missing tokens: вороновий | Окремий представник родини воронових (Corvidae). |
| 17 | `slovko-s-756b6164762d732d617630323731` | днями | `r` | `vesum_pos_mismatch` | VESUM POS: noun | Упродовж багатьох днів поспіль. |
| 18 | `slovko-s-617830353239` | названий | `a` | `stress_mismatch_vs_ulif`, `sum11_example_text_match` | ulif:на́званий vs ULIF:назва́ний; СУМ-11 ex exact_substring | Якого визнають за батька, матір, сина, дочку чи іншого роди… |
| 19 | `slovko-s-617830303432` | великий | `a` | `style_guide_suspicion`, `sum11_example_text_match` | АД: Значний, чималий, неабиякий (великий); СУМ-11 ex exact_substring | Який уже виріс і вийшов із дитячого віку. |
| 20 | `slovko-s-756b6164762d732d617636333839` | внайми | `r` | `stress_ulif_not_found` | sum:ВНАЙМИ́ vs ULIF:none | У тимчасове користування за плату, переважно коли йдеться п… |
| 21 | `slovko-s-617830393432` | одиночний | `a` | `vesum_missing`, `russian_shadow_suspicion`, `sum11_example_text_match` | not in VESUM; ru=None conf=0.98; СУМ-11 ex exact_substring | Розрахований на перебування або участь однієї людини. |
| 22 | `slovko-s-617830303833` | загальний | `a` | `sum11_definition_text_match`, `sum11_example_text_match` | СУМ-11 def shared_5_gram (J=0.02, C=0.67); СУМ-11 ex exact_substring | У якому беруть участь усі присутні або всі члени певної гру… |
| 23 | `slovko-s-617831343134` | недостовірний | `a` | `vesum_missing`, `russian_shadow_suspicion` | not in VESUM; ru=None conf=1.00 | Який дає підстави сумніватися, що повідомлене відповідає ді… |
| 24 | `slovko-s-756b6164762d732d617634363136` | всередині | `r` | `sum11_cited_definition`, `sum11_cited_example`, `sum11_example_text_match` | dc:source=sum11; example=sum11; СУМ-11 ex exact_substring | У внутрішній частині чогось, у межах його зовнішньої поверх… |
| 25 | `slovko-s-756b6164762d732d617634363230` | головно | `r` | `sum11_cited_definition`, `sum11_cited_example`, `sum11_example_text_match` | dc:source=sum11; example=sum11; СУМ-11 ex exact_substring | Здебільшого за складом, коли називають те, що становить осн… |
| 26 | `slovko-s-617830303037` | останній | `a` | `sum11_example_text_match` | СУМ-11 ex exact_substring | Який завершує ряд і після якого в цьому ряду більше немає ж… |
| 27 | `slovko-s-617831383733` | комсомольський | `a` | `sum11_example_text_match`, `sum11_sovietization_risk_suspicion` | СУМ-11 ex exact_substring; soviet_kw(example)=комсомол | Який належав комсомолу, радянській комуністичній організаці… |
| 28 | `slovko-s-617832313831` | богословський | `a` | `antonenko_phrase_suspicion`, `sum11_example_text_match` | АД-phrase (example): справа в тому, що → річ у тім, що; СУМ-11 ex exact_substring | Який стосується систематичного осмислення й тлумачення вчен… |
| 29 | `slovko-s-756b776e2dd18fd189d0b5d180d0bed182d0b0d0b7d0bed0b2d0b8d0b920d0b4d0b8d0bdd0bed0b7d0b0d0b2d1802d6e2d30313731303734372d3031` | ящеротазовий динозавр | `n` | `vesum_multiword_missing_token` | missing tokens: ящеротазовий | Динозавр мезозойської ери, що належав до групи ящеротазових. |
| 30 | `slovko-s-756b6164762d732d617630393238` | побільше | `r` | `vesum_pos_mismatch`, `sum11_example_text_match` | VESUM POS: adj; СУМ-11 ex exact_substring | У більшій, по змозі якнайбільшій кількості. |

## AC-01: Side-by-side comparison — Slovko vs `ukrajinet` (200 lemmas)

Deterministic stratified sample from `puls_cefr` (`seed=20261221`, balanced across A1–C1 and `n/v/a/r`). `ukrajinet` has no `pos` column in the local store, so the headline comparison matches **both** Slovko and `ukrajinet` by **lemma only**; POS-matched Slovko coverage is shown separately.

| Metric | Slovko (lemma) | Slovko (POS-matched) | `ukrajinet` (lemma) | ULIF synonyms (ref) |
| --- | ---: | ---: | ---: | ---: |
| Lemmas covered (/200) | 84 (42.0%) | 84 (42.0%) | 135 (67.5%) | 120 (60.0%) |
| Covered exclusively (lemma) | 13 | — | 64 | — |
| Single-word synonym tokens inspected | 72 | — | 451 | — |
| Synonym tokens valid in VESUM | 68 (94.4%) | — | 389 (86.3%) | — |
| Synonym tokens flagged by `check_russian_shadow` (suspicion) | 3 (4.17%) | — | 44 (9.76%) | — |

Both covered (lemma): **71** · Neither covered: **52**.

### Coverage by CEFR level

| Level | Sample | Slovko (lemma) | Slovko (POS) | `ukrajinet` (lemma) | Both (lemma) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `A1` | 40 | 27 | 27 | 36 | 26 |
| `A2` | 40 | 18 | 18 | 31 | 17 |
| `B1` | 40 | 14 | 14 | 24 | 10 |
| `B2` | 40 | 12 | 12 | 21 | 8 |
| `C1` | 40 | 13 | 13 | 23 | 10 |

### Coverage by POS (sampled `puls_cefr` POS)

| POS | Sample | Slovko (lemma) | Slovko (POS) | `ukrajinet` (lemma) | Both (lemma) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `n` | 50 | 15 | 15 | 40 | 15 |
| `v` | 50 | 21 | 21 | 33 | 19 |
| `a` | 50 | 19 | 19 | 27 | 14 |
| `r` | 50 | 29 | 29 | 35 | 23 |

### Illustrative AC-01 side-by-side rows

| Level | POS | Lemma | Slovko senses / syns | `ukrajinet` synsets / syns | Missing/shadow suspicions |
| --- | --- | --- | --- | --- | --- |
| `A1` | `n` | музикант | 1 / музика | 2 / гравець, інструменталіст | — |
| `A1` | `n` | дощ | 1 / — | 4 / дощова вода, опади, злива | — |
| `A1` | `n` | кава | 1 / — | 5 / кавакава, кавова ягода, кавове зерн… | UK-miss:кавакава,java; UK-sh:java |
| `A1` | `n` | частина | 3 / — | 5 / фрагмент, уривок | — |
| `A1` | `v` | допомогти | 1 / — | — | — |
| `A2` | `r` | щомісяця | 2 / регулярно, дедалі | — | — |
| `B1` | `a` | залізничний | 1 / — | — | — |
| `B1` | `a` | нечемний | 1 / грубуватий | — | — |
| `A1` | `n` | морква | — | 3 / daucus carota sativa, культурна мор… | — |
| `A1` | `n` | хлопчик | — | 2 / син | — |
| `A1` | `v` | сказати | — | 1 / — | — |
| `A1` | `v` | читати | — | 12 / перекладати, розуміти, вчитися, на… | — |

## Caveats & next step

- **Suspicions only:** `vesum_missing`, `vesum_pos_mismatch`, `stress_*`, `russian_shadow_suspicion`, `style_guide_suspicion`, `antonenko_phrase_suspicion`, and `sum11_*` flags are automated signals, not linguistic verdicts. Proper nouns, technical terms, new borrowings, and homograph POS tags can trigger false positives.
- **Stress source distinction:** `slovko.xml` carries no stress marks in `<Lemma writtenForm>`; stress checks inspect headwords attached inside `concepts.jsonl` `dictionary_entries` (`source: ulif` and `source: sum`).
- **СУМ-11 overlap:** High lexical overlap with СУМ-11 can also reflect shared definitions inherited by СУМ-20; explicit `dc:source` citations pointing to `sum11.wdbk.org` are separated as `sum11_cited_definition` and `sum11_cited_example`.
- **Upstream handoff:** No issue or comment has been posted to Slovko. Per #14177 AC-04/AC-05, a Ukrainian review seat must triage the findings JSONL first, and the owner reviews before anything is offered upstream.
- **Residual for #14177:** AC-02 (replace/supplement/skip recommendation), AC-03 (optional ingestion into Sources), AC-04 human/review-seat triage, and AC-05 (offering the triaged report upstream) remain open on `#14177`.
