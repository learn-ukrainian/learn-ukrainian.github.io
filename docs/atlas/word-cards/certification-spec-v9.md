# A1 word cards, design v9: compiler and certification

The approved design is [`design-v9.md`](design-v9.md). It is committed byte for byte with SHA-256
`86c1e7bcf2937510995446d8f0b660f8899f6ec092b59b9a46a012e40454c67e`. Designated approval came on
2026-12-04 from `gpt-6.2-sol` and `claude-opus-5-5`, with two non-blocking defects; section §6.A
was replaced on 2026-12-16 with designated council approval from `gpt-6.3-astra` and
`gemini-4-neon-high` (both approve with changes), and the closed list of Anna Ohoiko learner books
was added by designated decision on 2026-12-16 02:49Z. This page records how `scripts/atlas/a1_v9/`
implements the design, and how it fixes those two defects.

## Commands

```bash
.venv/bin/python -m scripts.atlas.a1_v9 words               # build registry/atlas/a1-v9/words.json from Git inputs
.venv/bin/python -m scripts.atlas.a1_v9 words --check       # verify words.json matches Git inputs without rewriting
.venv/bin/python -m scripts.atlas.a1_v9 build --out DIR     # compile every A1 word independently + browse index.html
.venv/bin/python -m scripts.atlas.a1_v9 decide --picks P --review R --picked-by-model M1 --approved-by-model M2 --picks-sha256 SHA --out registry/atlas/a1-v9/decisions/NAME.json
.venv/bin/python -m scripts.atlas.a1_v9 certify             # replay twice and compare with the committed pilot records
.venv/bin/python -m scripts.atlas.a1_v9 certify --write     # rewrite pilot records.jsonl and receipt.json
.venv/bin/python -m scripts.atlas.a1_v9 preview --out PATH  # Ukrainian browse HTML from the committed pilot records
.venv/bin/python -m scripts.atlas.a1_v9 examples --card ID  # admissible textbook sentences, input to the example pick
```

The inputs are `registry/atlas/a1-v9/pilot.json` (the frozen word IDs from
`registry/atlas/a1/selection.json`, plus the recorded homonym decisions) and
`registry/atlas/a1-v9/example-admissions.json` (the recorded example picks and their reviews). The outputs are
`records.jsonl` (`word-card.v3`) and `receipt.json` (store pins and digests). `certify` also prints the example
audit: admitted examples, examples from error-correction passages (must be 0) and the §6.A.2 exclusion fixtures.

## What the compiler does

| Design section | Implementation |
| --- | --- |
| §1 profiles | `verb_paired` (own column plus a proven partner column), `nominal` (cases by number or gender), `indeclinable` (VESUM `:nv`), `invariable` (adverb, preposition, conjunction, particle, interjection) |
| §2.A Ukrainian by default | `translations: {}` and `default_toggle_state: "off"` on every record. The preview has no English content. |
| §2.B allowlist | Precedence is official СУМ-20 (`COALESCE(quarantine_reason,'')=''`), then the СУМ-20 mirror (served rows), then ВТС (`dictionary_slug='vts' AND use_role='reference' AND sovietization_risk=0`). A «X див. Y.» article is followed once. |
| §3.A verb layout | The school person order is fixed. The present tense of a perfective verb is `structurally_absent:aspect_ineligible`. Synthesized cells (`futr_analytic` § 115 п. 8.1а, `pluperfect` § 115 п. 9, `conditional` § 117 with б after a vowel and би after a consonant, and `(не)хай` + 3rd person) carry a rule id and no VESUM form id. The auxiliary is ULIF 30318 `бу́ти`, first variant only. |
| §3.B slot states | Every cell has an `obligation`, a `form_state` and a `stress_state`. A synthesized cell is `marked` only when every polysyllabic component is marked. Otherwise it is `unresolved:component_stress_unresolved`. The publication effect follows the matrix: required cells block; the synthetic imperative is `conditional_required`; optional cells only log `optional_stress_unresolved`. |
| §3.B/§3.C number | A plural column without VESUM plural forms prints `—` card-wide only when every included sense carries a `тільки/лише одн.` locator. Otherwise it is `unresolved:plural_unattested_unverified` and blocks with `noun_number_restriction_unreviewed`. `:ns` with ULIF `множинний іменник` gives `pluralia_tantum`. |
| §4 identity | The card ID comes from the frozen selection. More than one clean VESUM entry for the lemma and POS is `held:meaning_form_link_unreviewed`, and such a card binds no dictionary senses until a review links a meaning to its forms. Two entries with opposite aspects form one biaspectual card. |
| aspect partners | A partner is rendered only with a dictionary co-mention: a paired header (`… недок., … док.`) or a «Док. до X» reference. The partner must have one clean VESUM entry. A pair attested only by Anna-500 is `held:aspect_pair_unreviewed`. Anna-500 (frozen parse, §5.B) is a cross-check, never a source. |
| senses | Each sense shows the dictionary's own text before the definition, verbatim (usage labels, government and restrictions such as «тільки одн.», «у знач. присудк. сл.» or «ба́чиш (ба́чите, ба́чте), у знач. вставн. сл.»), then the definition. Nothing is paraphrased. A sense that does not parse holds the card. |
| §6 example | Only an admitted example is shown on the learner card (see Example admission below). A card without one keeps at most one dictionary illustration as a `pending_admission` candidate in the audit details. The candidate is the shortest unedited A1-readable attributed illustration of the first sense. Examples never gate the forms, and records keep the locators of the other illustrations, never their text. |
| §7.8 certifier | Two cold compiles must be byte-identical and match the committed bytes. The certifier also checks: the toggle is off; there are no translations; synthesized cells have no VESUM id; every card ID is in the selection; no `—` without a proven reason; no card-wide plural `—` unless every sense is covered; blockers are re-derived from cells; no `ready` card has a blocker, a hold, an empty sense or a required unresolved stress; no example is admitted without passage admission and every candidate is flagged; any ВТС row is reference with zero risk. |

## Rules added on the owner's request (2026-12-05)

- **Unconfirmed extra variants.** A card shows the forms of the bound ULIF paradigm. A further
  VESUM variant in a slot that already has a ULIF-confirmed form is left off the card when ULIF
  does not list it and no authority confirms its stress (trie-only or ULIF-omitted reading). It is
  recorded in `omitted_variants` as `omitted_unverified_variant` and never blocks: the plural
  variant дитини beside діти, and одно beside одне. Only a card bound to one ULIF entry is pruned (each
  стіл homonym card is bound to its own entry). A genitive singular variant that the bound СУМ-20 mirror
  head prints in full with its stress is confirmed by that head (design v9 §B, `sum20_mirror_head`) and
  shown with evidence `sum20_mirror_head:<locator>`: стіл² shows «стола́, сто́лу» from «СТІЛ², стола́ і
  сто́лу, ч.», though ULIF 226339 lists only стола́. A slot whose ULIF form has no confirmed stress still
  blocks, and a homograph that ULIF lists with competing stresses still blocks.
- **ULIF homonyms with different stress.** First, ULIF's own sense gloss separates them when a
  recorded decision in `pilot.json` (`homonym_decisions`) names the entry of the card sense and
  quotes its `sense_gloss`. The compiler refuses a decision whose entry or gloss does not match
  the store, even when only one candidate is left. дякувати binds ULIF 66678 «(складати подяку)», not 66679 «(бути за дяка)». When no
  decision exists, ULIF's grammar label separates them if exactly one entry matches the card's
  VESUM animacy, gender and plural-only status (рись: «іменник жіночого роду, істота»). After
  that, СУМ-20 separates them. Every automatic binding records its evidence in `decided_by`, and
  stress for every slot then comes from that entry. The homonym whose stressed
  headword is the only one printed as a СУМ-20 article head binds (`decided_by` holds that
  locator), and every slot then takes its stress from that ULIF entry's own rows. When neither
  separates them, the card is held with `held:ulif_homonyms_unseparated`. Capitalised ULIF headwords are proper names and are not homonym candidates.
  Homonyms with the same stress need no separation.

A1 census at the #13721 head: 263 common A1 words; 77 have 2+ parsed ULIF entries. 58 of those
separate by proper-name or POS exclusion, 11 are same-stress homonyms needing no separation,
5 bind by grammar label (сім'я, кава, рись, дружина, ласка), 1 by recorded decision (дякувати),
and 2 were left for a recorded decision (коса, зв'язок). Those two now have homonym cards (below).

## Homonym cards (one card per dictionary homonym)

`pilot.json` `homonym_cards` records, per selected spelling, one card per numbered dictionary homonym
(design §4.A.4, §4.B). Each card names the printed homonym label (`КОСА́¹` in a СУМ-20 mirror page, `I`
in a ВТС entry) with the article's SHA-256, and the ULIF entries whose `sense_gloss` it covers. The
compiler refuses a decision whose article changed, whose label is not printed exactly once in order,
whose gloss differs from the store, or whose stressed head is not the ULIF headword. Several ULIF
entries may be bound only when they print the same stressed headword; a slot then needs one agreeing
reading across them. The selection's card ID stays with the A1 sense; the other homonyms got new opaque
`wc_` IDs, minted once and recorded there (claude-cto, 2026-12-06), so `registry/atlas/identity` is
unchanged. Homonyms share their VESUM entry only when every genitive the header prints is the ending of a
genitive singular form of that entry, and the ULIF animacy agrees with it. Otherwise the card is
`held:meaning_form_link_unresolved` with the conflict recorded, and its paradigm is `withheld`: no table
is shown and the card binds no VESUM entry. Its gender and animacy come only from its own ULIF label (without a ULIF entry, the gender its dictionary header prints), never from the shared VESUM entry; an animacy the label does not print is left blank. A numbered homonym that no ULIF entry carries is
`held:homonym_ulif_entry_missing`, with no stress and no table. Usage labels that the article header
prints for the whole homonym (for example «діал.») are copied verbatim into `dictionary_header.labels`
and shown above the senses. The A1 homonym is an editorial choice, not a frequency claim. The mirror's
numbering is the mirror's, and it makes no claim of official headword completeness.

| Word | Cards | Result |
| --- | --- | --- |
| коса (W-097) | КОСА́¹ «волосся» (A1, ULIF 102615), КОСА́² (102616), КОСА́³ (102617), КОСА́⁴ «діал.» (102618); mirror 44988 | 4 ready. КО́СА (unnumbered, невідм.) is `held:unnumbered_dict_entry`, ULIF 102614 (no gloss) is `held:unanchored_ulif_entry`, and 102612–13 are `excluded_prop` |
| зв'язок (W-182) | ВТС 190156 II зв'язо́к (A1, ULIF 83553 + 83554), I зв'я́зок «діал.» (ULIF 83552) | II ready. I is held, with no table: ВТС prints «-зка», but VESUM 142397 has only зв'язку. ВТС prints both heads with stress and labels: «I зв'`язок-зка, ч., діал. В'язка (у 1 знач.). II зв'яз`ок-зку, ч. 1》 Спілкування, можливість спілкування з ким-, чим-небудь.» |
| стіл (W-225) | СТІЛ¹ «меблі» (A1, ULIF 179748), СТІЛ² «престол» (226339); mirror 134865 | both ready. On both cards the variants стола (accusative) and столові (locative) are unconfirmed by ULIF and left off; on стіл² so is the locative столу. The genitive сто́лу on стіл² comes from the mirror head (ULIF 226339 omits it) |
| кава (W-151) | ВТС 4779 I (A1, ULIF 91699 «напій»), II «діал. Галка» (ULIF 91700), III (no ULIF entry) | I blocked: ULIF prints no plural. II is held: ULIF 91700 is «істота», but the only clean VESUM entry 157965 is inanimate. III is held: `held:homonym_ulif_entry_missing` |

## Example admission (design §6.A, amended 2026-12-16)

This build records no example picks: #13746 withdrew every textbook example, so `example-admissions.json`
is empty and every card shows a pending-example notice. Re-admission under the rules below is #13747.

`scripts/atlas/a1_v9/examples.py` decides admission in code; semantic judgement and selection stay with
the picker and independent reviewer. A recorded pick in `example-admissions.json` is admitted when all of
these hold on every compile:

1. **Whole page out for defective text (`textbooks`).** A textbook page (grades 1–11) or passage from the
   closed list of published Anna Ohoiko learner books (`ulp-1-00-lesson-notes` through
   `ulp-6-00-lesson-notes`, `anna-ohoiko-1000-words-2nd-ed`, `anna-ohoiko-500-verbs`,
   `owned-oho-a1-workbook`) is excluded as a whole (`example_in_excluded_scope:<kinds>`) if it contains
   any mark of error correction or defective text, whatever the heading:
   - `error_correction`: error correction or criticism of wrong, unnatural, calque or surzhyk usage;
   - `punctuation_or_boundary_restoration`: restoring removed punctuation or sentence boundaries;
   - `form_choice_or_gap_drill`: drills on wrong/uninflected forms, slash choices or fill-in-the-blank gaps;
   - `bracket_substitution`: substitution in brackets (arithmetic parentheses in math problems stay admitted);
   - `jumbled_words`: jumbled words or scattered proverbs.

   `owned-fmu-1-premium` is excluded because its text layer in the store is damaged (`"ходиғ ти"`), and
   `private-teacher-*` / `owned-teacher-*` stay refused. Every word of an example from the listed learner
   books must be a form known to VESUM. `textbooks:54195` (ULP lesson 184, «Виправте помилки в реченнях»)
   and `textbooks:72422` stay as regression fixtures.
2. **Sentence by sentence on all other textbook pages.** The chunk digest and chunk ID still match the
   store, and the sentence is verbatim at the recorded offsets with complete sentence boundaries (a
   printed two-line wrap is stored as printed and rendered with one space), 3 to 10 words (digits are not
   words and do not count against the level check), no gaps, brackets, slash choices, Latin letters, two
   speakers run together, or scanning noise, using a form of the lexeme with clean VESUM forms at the
   card's level (A1: target form plus PULS A1/A2 words, function words and pronouns). A sentence
   intersecting any of these inside-page scopes is refused:
   - `heading`: an all-caps line, a section/lesson/vocabulary header line, or a lesson title immediately
     following a bare section/lesson header (`Lesson 4.`, `Урок 4.`);
   - `rule_table`: a line with a table/column separator (`|`, non-leading-number tab, multi-column table;
     a two-column Ukrainian/English parallel layout or a tab after a task number is not a table) or a
     `Правило` / `Запам'ятай` / `Зауважте` rule block;
   - `answer_key`: an answer key (`Відповіді`, `Ключ`, `Answer key`) or worked answer (`Зразок`);
   - `task`: a `Завдання` / `Вправа` or English task instruction line (the instruction line only);
   - `pupil_prompt`: a sentence outside character speech that itself gives the pupil a task (imperative
     of a closed list of textbook task verbs) or asks the pupil a question (`?`).

   Character speech includes dialogue dashes (`—`, `–`, `―`, `-`), speaker-name lines in podcast notes
   (`Тарас: …`), and turns immediately followed by a dialogue reply dash.
3. **Dictionary and modern literature.** Verbatim literal-sense quotations are also admitted from
   `sum20_articles` (unquarantined), `sum20_mirror_articles` (labelled as mirror) and `slovnyk_me_entries`
   (`dictionary_slug='vts'`, `use_role='reference'`, `sovietization_risk=0`), only when printed with a
   named Ukrainian-language author (work title recorded when printed, not required). Excluded: text after
   `//` or `||` in the sense, idioms after `◇`, `Образно.`, `У порівн.`, ellipses `..`, editorial `[...]`,
   verse line breaks, archaic, dialectal or Sovietized wording, Latin lookalikes, СУМ-11, Russian-language
   authors, any attribution carrying a translator's credit (`пер.`, `перекл.`, `переклад`), and anonymous sources (`з газ.`, `з навч. літ.`,
   `з наук. літ.`, `із журн.`, `з усн. мови`, `прислів'я`). Modern literary passages from `literary_texts`
   are admitted when `language_period='modern'`, `genre IN ('prose', 'fable')`, author and work are named,
   and spelling is modern standard Ukrainian.
4. **Level.** The first example must be readable at the card's level. A harder dictionary or literary
   quotation with modern standard spelling may appear only as a second example beside a readable first one,
   labelled as `literature`.
5. **Independent review in full context.** The card is ready with no hold, and the pick names one of its
   senses. An `APPROVE` from a Ukrainian review seat of another family (`gpt-6.2-sol`,
   `gemini-4-neon-high`, `claude-opus-5-5`) binds `value_sha256` (card, text, passage locator and digest,
   sense ID and definition, and meaning-to-forms link) and records the reviewer's task ID plus either the
   reviewed Git head (`pinned_head`) or the SHA-256 of the answer file it was read from (`review_sha256`).
   Any rewrite reopens it (`admission_review_reopened`). A recorded rejection keeps the pick in the audit
   as `admission_review_rejected`, with the reviewer's finding.

The certifier re-checks every admitted example against the store and recomputes its approval digest. The
exclusion marks are case-insensitive and stress-mark-insensitive, and rejoin Cyrillic line-break hyphens.
It refuses any textbook example whose page matches a Rule 1 mark, and requires `textbooks:54195` and
`textbooks:72422` to stay excluded.

## The blocked cards of #13721

| Card | Outcome | Sources evidence |
| --- | --- | --- |
| стіл | unblocked | recorded decision СТІЛ¹ ↔ ULIF 179748 «(меблі)»; the stress of every shown form comes from that entry |
| дзюрчати | blocked `required_stress_unresolved`, `attested_slot_stress_unresolved` | ULIF 60499 prints the headword row and 11 forms (infinitive, 3rd person present and future, past, verbal adverbs); ВТС 45145 header «дзюрча́ти -чить, недок.» prints no person restriction, so 1st/2nd person and imperative stress have no source this build accepts (historical first- and second-person attestations exist, but none is a stress authority here) |
| кава | blocked `required_stress_unresolved` | ULIF 91699 «ка́ва (напій)» prints singular rows only; VESUM 157965 has plural rows; ВТС 4779 I prints no number label |
| жито | blocked `noun_number_restriction_unreviewed` | ВТС 3159 sense 3 «тільки мн. жита, -ів»: the plural exists, so no `—`. VESUM 116453 and ULIF 70921 have no plural rows to print. ULIF prints the plural as a separate entry, 70859 жита́ «множинний іменник» «(поля з рослинами жита на них; самі рослини цих полів)». It fits sense 3 but needs a reviewed link to this card |
| він | blocked `required_stress_unresolved` | ULIF 43617 `parse_error`. The СУМ-20 mirror 26323 header prints only «його́ (з прийм. від ньо́го, у ньо́го і т. ін.)». The article body stresses йому́ only inside phraseological units and their cross-references (for example «хай (неха́й) йому́ біс», «Нічо́го йому́ не вді́єш»), not as a form of the paradigm, so йому and ньому have no accepted stress source in this build |

## The two approval defects

1. **`aspect_label_conflict`.** When the VESUM aspect has no matching ULIF entry, the compiler now
   separates two cases. A ULIF entry whose label states the other aspect is
   `unresolved:aspect_label_conflict` (покупати and поспілкуватися: VESUM `perf`, ULIF
   `дієслово недоконаного виду`). No ULIF entry at all is `unresolved:ulif_entry_missing`
   (поподорожувати, поремонтувати).
2. **One reason code for ULIF-only imperatives.** A synthetic imperative slot with no clean VESUM
   row is `unresolved:impr_ulif_only` when the bound ULIF entry prints imperative forms (the 10 of
   13 Anna-500 verbs in §5.B). It is `unresolved:vesum_impr_absent` only when neither store has
   one. Both block with `impr_absence_unreviewed`, and neither prints `—`.

## Full-course A1 build, decisions and browse page (#11943)

- **Word list (`registry/atlas/a1-v9/words.json`):** built solely from files in Git by
  `python -m scripts.atlas.a1_v9 words`. It merges the 2,144 rows of `registry/atlas/a1-v1-inventory.json`
  and the 321 entries of `curriculum/l2-uk-en/evidence/a1/_words.yaml` by normalized key (NFC, no stress
  marks, ASCII apostrophe, lowercase, trailing `! ? . …` stripped). Each row records `card_id`, `word`,
  `pos`, VESUM `entry` (or `null`), `kind` (`word`, `phrase`, `name`), first published Atlas `lesson`
  (mapped via `a1-v1` module numbers and the frozen first-use index in
  `scripts/atlas/a1_v9/card_placement.json`, with `null` for unplaced entries), `word_id` and `reason`. Eleven entries
  used solely in old module 45 (`when-and-where`) are left out and counted; `саме` (`W-073`) stays via
  `_words.yaml` with `lesson: null`, and `так` keeps both `_words.yaml`/`selection.json` POS entries
  (`part` and `adv`), giving 1,514 rows (1,186 headwords, 328 linked forms, 184 multiword). Store records marked `learner: false`
  (such as archaic `передо`) are withheld and produce no row. Proper names and Ukrainian feasts keep
  their Правопис 2019 capital letters in `word` (`Павло`, `Штати`, `Великдень`, `Святвечір`, `Новий рік`,
  `День Незалежності України`, and their greetings). A `DECIDED_ROWS` table in `words.py` maps each decided
  word to a list of own-row overrides and/or added second-use rows: it resolves lesson-specific homographs
  and multi-headword forms (`друга` → `другий`, `п'ята` → `п'ятий`, `папір` → 261346, `скільки` → 360599,
  `хочу`–`хочуть` → `хотіти`, `сьома` → `сьомий`, `пане` → `пан`, `друзі` → `друг`, `ранку` → `ранок`,
  `гривні` → `гривня`, `зустрінемося` → `зустрітися`), keeps `злито` and doubtful `ото` waiting with
  `no_vesum_entry`, marks set expressions (`Бувай!`, `смачного`) as phrases, displays `з задоволенням` as
  `із задоволенням` (Правопис 2019 § 25) while preserving its card ID, and adds separate rows for taught
  second uses (`та` → `той`, `друга` → `друг`, `його` → `він`, `її` → `вона`, `це` → `цей`, conjunction
  `що` 429016, and neuter `сім'я` 359285). Inventory keys with several VESUM entries keep
  one row with `entry: null` and `reason: "several_dictionary_entries"`. Existing `wc_` IDs from
  `selection.json`, `pilot.json` and `registry/atlas/identity/` are kept read-only; card IDs are assigned
  in passes over all rows (headwords before forms inside each pass: exact authoritative matches first, then
  exact prior signatures including renamed `_prior_key`, then spelling fallback only when that prior row was
  not matched by another row, then newly minted opaque IDs last). `sources` records the SHA-256 digest of
  every input file read by `build_word_list` and `_load_existing_ids` (including the placement index,
  `scripts/atlas/a1_v9/card_order.json`, `selection.json`, `pilot.json`, and `registry/atlas/identity/*.json`) through one shared
  `input_digests` function used for both writing and checking: the committed-list test runs the
  byte comparison and `_words.yaml`/`selection.json` checks only when those recorded digests match the
  present inputs (while always checking committed card IDs and row-count consistency), whereas
  `words --check` keeps refusing any drift.
- **Decisions (`registry/atlas/a1-v9/decisions/*.json`, schema `a1-v9-decisions.v1`):**
  `python -m scripts.atlas.a1_v9 decide --picks P --review R --picked-by-model M1 --approved-by-model M2 --picks-sha256 SHA --out registry/atlas/a1-v9/decisions/NAME.json`
  requires `--picked-by-model`, `--approved-by-model` and `--picks-sha256` before reading any answer file
  (deriving family solely from the closed model-to-family map, refusing unknown models or same-family runs,
  and skipping any row whose answer-file model disagrees), verifies that the picks file matches `--picks-sha256`,
  requires every row with a `binding` to carry a `card_id` from `words.json` in both the pick and the review
  (skipped with `binding_card_id_missing` or `unknown_word_entry` otherwise; entry-based resolution stays only
  for rows without a `binding`), counts a review row carrying `card_id` only for that card and an entry-only
  review only when unambiguous (`review_ambiguous` otherwise), skips duplicate picks or reviews for the same
  card with `duplicate_row`, parses every answer and decision JSON file through one safe helper whose
  `parse_int`/`parse_float`/`parse_constant` turn >19-digit integers, `NaN`/`Infinity`, and non-finite floats
  into values `parse_id` refuses (so one malformed number never aborts the file), parses every integer id
  strictly as an `int` (not `bool`) or <=19 ASCII digits `0-9`,
  verifies any agreed `binding` (same `entry`, same ULIF id set, same dictionary partition) and every
  dictionary or ULIF digest supplied by either side against the live stores (`binding_store_changed` on any
  stale digest), writes the store's digests into top-level `bindings` with `decided_by` taken strictly from
  the CLI-attested models and tasks (binding-only rows without a sense are accepted so article choice can be
  approved before meaning), reads existing bindings only from `--decisions-dir` or the declared default
  `registry/atlas/a1-v9/decisions` (excluding `--out` itself when it lies there, never scanning `--out`'s
  parent directory), shares `make_aux_loader` and `compile_word_card` (choosing `AuxForms` from the compiled
  entry's POS, binding included) with `build`, isolates per-row compile or lookup refusals/exceptions with
  typed reasons (`refusal:...` / `error:<Type>:...`) so one failing row never stops the batch, skips any row
  whose pick or review entry disagrees with the bound or compiled entry (`entry_mismatch` /
  `binding_entry_mismatch` / `review_entry_mismatch`), requires every sense pick row (not binding-only rows)
  to carry `meaning_form_link_sha256` and compares it against the live compiled card's link (skipping missing
  or differing links without writing and recording the pick's value in `cards` and each example's
  `value_sha256`),
  re-reads each approved example substring from the store (skipping duplicate pick locators or disagreeing
  review example text), skips any review row
  whose `sense_id`, `definition_sha256` or `meaning_form_link_sha256` disagrees with the pick, requires a reviewed target locator and
  digest (`cross_reference: {locator, definition_sha256}` in the pick row,
  else skipped with `cross_reference_target_not_reviewed`) before pinning a cross-reference target,
  stores the choice of one meaning among several only when pick and review both carry the
  `meanings_sha256` of the offered list, and
  records `picks_sha256`, `review_sha256`, `chunk_sha256` and `value_sha256`.
  Failing rows, bindings, or examples are printed with their reason and omitted without stopping the batch.
- **Isolated build (`python -m scripts.atlas.a1_v9 build --out DIR`):** compiles each row of `words.json`
  on its own (`--lessons 1-8` and `--word X` filter the run, pulling in the headword of every selected linked
  form — both `form_of` and binding-linked — counting each selected form once, and enforcing
  `selected_rows == finished + linked_forms + waiting`) and writes `meaning_form_link_sha256` (from
  `meaning_form_link(record["identity"])`) next to `identity` on every line of `cards.jsonl`. A `Refusal`, hold, blocker or exception
  during compile, cross-reference resolution or decision application affects that word alone. Approved
  decisions fill `views.a1.sense_id` and pass examples through `examples.admit`; a missing or changed
  `meaning_form_link_sha256` (`decision_meaning_form_link_changed`), or a stale definition,
  cross-reference target, or passage digest, is ignored and recorded as waiting reasons. Verified decisions naming
  explicit VESUM entries for `several_dictionary_entries` words (e.g. `коли` 170386 `adv` and 170387
  `conj`) expand into separate deterministic cards at build time. Until decided, the waiting row of such a
  word carries `candidates` in `waiting.jsonl` — one `{entry, pos, meaning_form_link_sha256}` object per
  clean dictionary entry of that spelling (or `reason` if compilation fails), compiled through
  `compile_word_card` with the same row `decide` builds. Cross-reference senses («Те саме, що …»,
  «Присл. до …», «Поїзд (у 1 знач.).») carry `cross_reference.meanings`: every meaning that the pointer names,
  in article order, each with `sense_number`, `shades` (how many 1.1, 1.2 stand under it), locator, digest and
  source. A pointer without a number names all numbered meanings. `not_shown` lists what is missing with a
  `reason`. `choice` is `only`, `not_chosen` (no reader said which one the sentence shows, all stand equal) or
  `chosen` (with the locator in `chosen`); the program never chooses. A
  lesson sense whose reference target is missing, unbound or changed keeps the card waiting
  (`sense_reference_missing`, `decision_cross_reference_unbound`, `decision_cross_reference_changed`).
  A card is **finished** only when `publication.status == "ready"`, a cross-family approved sense is
  verified (and resolved if it is a cross-reference), and at least one example is admitted. Outputs (not
  committed to Git): `cards.jsonl`, `waiting.jsonl`, `summary.json` and the self-contained offline
  Ukrainian browse page `index.html` (finished cards first in lesson order, plan order within a lesson
  then Ukrainian alphabet, larger lesson meaning before smaller other meanings, clean `Керування`, whole
  examples with line wraps collapsed to one space, top summary with top three waiting reasons in plain
  Ukrainian, waiting cards never labelled ready for publication even when compiler status is `ready`,
  waiting banners introduced with `Причина:`, uncompiled waiting entries carrying `teaching_pos` so
  pronouns display as `займенник` and ordinals as `числівник` (omitting class when unknown),
  the dictionary source named `УМІФ` throughout, and one closed `Перевірка` block in plain words with
  zero technical identifiers in view).
- **Store index use (`sources.py`):** `vts` filters `normalized_word=? COLLATE NOCASE AND normalized_word=?`
  to use the `COLLATE NOCASE` index while keeping exact-case filtering; `ulif_entries` filters
  `status IN ('ok', 'not_found', 'transient_error', 'parse_error') AND normalized_query=? ORDER BY id`
  to use the `(status, normalized_query)` index.

## Limits

- Comparison strips are omitted (`comparison_forms_not_linked`). VESUM and ULIF do not link `:compb`
  lemmas to their comparative entries, and the design treats suppletive degrees as reviewed.
- `views.a1.sense_id` stays `null` on a card until a verified `a1-v9-decisions.v1` decision or reviewed sense choice binds a sense.
- Unreviewed dictionary illustrations remain `pending_admission` candidates in the audit details until an
  independent review records an admission in `example-admissions.json` or a verified decision file.
- Cards with no admitted example show `example_unavailable` (strict whole-page exclusion of defective-text pages leaves some words without an admissible textbook sentence).
