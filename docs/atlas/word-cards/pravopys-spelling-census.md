# Правопис 2019 spelling census for word cards

The authorized edition of «Український правопис» (Наукова думка, 2019,
ISBN 978-966-00-1728-3) determines Ukrainian spelling. VESUM attests forms and
morphological tags, and ULIF supplies lexicographic evidence. Use a paragraph
number, the printed page, and the relevant item or example when a paragraph
covers more than one feature. [Official edition and provenance](../../sources/pravopys-2019-official-source.md)

This census maps all 168 numbered paragraphs to the spelling features of a
[Word Card v1](../../../schemas/word-card-v1.schema.json). It covers rules
that would apply to an eligible card value, including proper names and
multiword expressions. Membership in the A1 cohort
requires its own evidence. The `spelling` assertion is
the lemma or headword string. `lemma` and `headword` are source capability
names in the assertion checker's `FACET_CAPABILITIES`.
[Assertion checker](../../../scripts/atlas/word_card_assertion_check.py)
`paradigm` asserts the surface form in a slot. A spelling rule can govern
a slot's ending while its source still has to establish the lexeme and slot.

## How to apply the rows

- The table lists direct uses. For a value that contains a Ukrainian word or
  phrase, apply the relevant `spelling`, `paradigm`, or `mwe_form` rule to
  the applicable letters, capitalization, apostrophe, hyphen, or word
  boundary. For example, a noun with an apostrophe retains it in applicable
  paradigm forms and in a definition that contains that form.
- **Text** means the orthography of Ukrainian text in
  `definition_uk`, `sense_label`, `examples`, `collocations`, and
  `mwe_frame`, plus the modern Ukrainian text inside
  `russification_exposed` when applicable. Context rules apply only when
  the value has the relevant context, such as a sentence start or a name
  that takes quotation marks. The orthography of a cited extract can be
  assessed separately from its suitability as a modern spelling example.
  Keep its original characters and citation as source evidence.
- **Graphic labels** covers the orthography of abbreviated Ukrainian
  `grammatical_label` and `register` values. The spelling of a label
  and the evidence for assigning that label are separate claims.
- For `spelling_variants`, a rule may explicitly license alternatives.
  Each member also needs its own applicable spelling rule. Context,
  register, and inflectional slots can limit the choice. For example, the
  two genitive variants of a numeral belong in its `paradigm` slot when
  the paragraph licenses them for that slot.
- Section 65 governs use of the written stress mark. Spelling of the
  underlying letters follows the token's applicable rule. Verify the
  stressed syllable with ULIF or another qualified stress witness.
- `none` means the paragraph supplies no spelling constraint on a card
  assertion. It can still govern line layout or punctuation in a display.

## Paragraph-to-field census

Page ranges refer to the body of the official edition. The printed contents
give paragraph titles and start pages. The end page comes from the body,
where a paragraph ends before the next heading or paragraph.

| § | Printed page(s) | Direct fields or facets | Spelling feature or reason for `none` |
| --- | --- | --- | --- |
| 1 | 11 | `spelling` | Letters е and и in stressed and unstressed syllables. |
| 2 | 11 | `spelling`, `spelling_variants` | Word-initial і or и, including the explicitly listed alternatives. |
| 3 | 12 | `spelling`, `paradigm` | Letter ї at word start and after a vowel or apostrophe. |
| 4 | 12 | `spelling`, `paradigm` | Letters я, ю and є at word start and after vowels, apostrophe or consonants. |
| 5 | 12 | `spelling` | Letter г in the listed native and borrowed spellings. |
| 6 | 12–13 | `spelling` | Letter ґ in the listed words, derivatives and names. |
| 7 | 13–14 | `spelling`, `paradigm` | Apostrophe within words, including its omission in the listed environments. |
| 8 | 14 | `spelling`, `paradigm` | Йо and ьо at the specified positions. |
| 9 | 14–18 | `spelling`, `paradigm` | О/е alternation with і in related words and inflection, with exceptions. |
| 10 | 18–19 | `spelling`, `paradigm` | Е or о after the listed consonants and й in stems and endings. |
| 11 | 19–20 | `spelling` | О/а and е/і/и alternations in the listed verb roots. |
| 12 | 21 | `paradigm` | Г/к/х to з/ц/с in the applicable noun case forms. |
| 13 | 21 | `paradigm` | Ґ to з in first-declension dative and locative singular. |
| 14 | 21–22 | `spelling`, `paradigm` | Г/к/х to ж/ч/ш in derivatives, vocatives and verb forms. |
| 15 | 22 | `paradigm` | Д to дж in first-person singular and passive participles. |
| 16 | 22 | `spelling`, `paradigm` | Т/з/с/зд/ст alternations in verb forms and passive participles. A lexicalized participle carries the same spelling. |
| 17 | 22 | `spelling`, `paradigm` | Ст to щ in first-person singular and before -ен-. A lexicalized participle carries the same spelling. |
| 18 | 22–23 | `paradigm` | Labial alternation with л in conjugation and passive participles. |
| 19 | 23 | `spelling` | Consonant changes and exceptions before -ськ- and -ств-. |
| 20 | 24 | `spelling`, `paradigm` | Жч and щ in comparative adjectives and adverbs, including separately recorded forms. |
| 21 | 24 | `spelling` | Consonant changes or retention before adjectival and nominal -н-. |
| 22 | 24–25 | `spelling` | Consonant and cluster changes before a suffixal vowel. |
| 23 | 25–28 | `spelling`, `spelling_variants`, `mwe_form`, Text | Contextual у/в and listed alternatives in prepositions and word onsets, including lexical exceptions. |
| 24 | 28–29 | `spelling`, `spelling_variants`, `mwe_form`, Text | Contextual і/й in conjunctions, particles and word onsets, including the positions requiring і and the choice of і or та after specified letters. |
| 25 | 29–31 | `spelling`, `spelling_variants`, `mwe_form`, Text | Contextual з/із/зі/зо, with each form distinct from its distribution. |
| 26 | 31–32 | `spelling`, `paradigm`, `spelling_variants` | Where the soft sign is written in stems, suffixes and inflected forms. |
| 27 | 32–33 | `spelling`, `paradigm`, `spelling_variants` | Where the soft sign is omitted in stems and forms. |
| 28 | 33–34 | `spelling`, `paradigm` | Written cluster simplification and retained consonants in exceptions. |
| 29 | 34–35 | `spelling`, `paradigm` | Doubled letters at morpheme boundaries and in applicable inflections. |
| 30 | 36–37 | `spelling`, `paradigm`, `spelling_variants` | Doubled letters for consonant length, including relevant noun cases. |
| 31 | 37–38 | `spelling`, `spelling_variants` | З-/с- and alternatives with із-, зі-, зо-. Also retained final voiced consonants in prefixes, the choice of пре-/при-/прі-, архі-/архи-, and fixed vowels in анти- and квазі-. |
| 32 | 39–42 | `spelling`, `spelling_variants` | Noun suffix spellings and their conditioned variants. |
| 33 | 42–45 | `spelling`, `paradigm` | Adjective and participle suffix spellings, including written alternations. |
| 34 | 45–46 | `spelling`, `paradigm` | Written verb suffixes and their spellings in derived nouns and participles, including treatment of borrowed stems. |
| 35 | 46–51 | `spelling`, `mwe_form` | Compound linking vowels and spacing or hyphenation, including approximate quantities. |
| 36 | 51–54 | `spelling`, `mwe_form` | Solid, separate and hyphenated compound nouns, including numeral and letter components. |
| 37 | 54–55 | `spelling`, `mwe_form`, Text | Hyphen or space between an appositive and its noun in a lexical expression or in text. |
| 38 | 55 | `spelling`, `mwe_form` | Solid spelling of compound numerals and separate spelling of multiword numerals. |
| 39 | 55–56 | `spelling`, `paradigm`, `mwe_form` | Solid, hyphenated or separate complex pronouns, including forms with an intervening preposition. |
| 40 | 56–60 | `spelling`, `mwe_form` | Solid and hyphenated compound adjectives, including the listed source constructions. |
| 41 | 60–65 | `spelling`, `spelling_variants`, `mwe_form` | Solid, separate and hyphenated adverbials, including listed alternative spellings. |
| 42 | 65 | `spelling`, `mwe_form` | Solid, separate and hyphenated complex prepositions. |
| 43 | 65–66 | `spelling`, `mwe_form` | Solid, separate and hyphenated conjunctions, with distinctions from lookalike syntactic groups. |
| 44 | 66–70 | `spelling`, `mwe_form`, Text | Solid, separate and hyphenated particles and particle-bearing constructions. |
| 45 | 70–71 | Text | Capitals at the start of a sentence or text, including sentence examples. |
| 46 | 71–72 | Text | Contextual capitals in forms of address and stage directions. |
| 47 | 72–73 | Text | Initial capitals or lowercase in rubric text. |
| 48 | 73–74 | Text | Initial capitals or lowercase after a colon, in direct speech and in quotations. |
| 49 | 74–77 | `spelling`, `mwe_form` | Capitalization of personal names, nicknames, mythological names and derivatives. |
| 50 | 77–80 | `spelling`, `mwe_form` | Case and required quotation marks in geographical and administrative names. |
| 51 | 80 | `spelling`, `mwe_form` | Capitals in astronomical names and lowercase in generic components. |
| 52 | 81 | `spelling`, `mwe_form` | Case in names of events, periods, holidays and organized events. |
| 53 | 81–83 | `spelling`, `mwe_form`, Text | Case in religious names and generic terms, with contextual capital letters where specified. |
| 54 | 83–86 | `spelling`, `mwe_form` | Case and required quotation marks in names of institutions and organizations. |
| 55 | 86–87 | `spelling`, `mwe_form` | Case and required quotation marks in document, work, publication and monument names. |
| 56 | 87 | `spelling`, `mwe_form`, Text | Case in official position names, generic titles and the specified contexts. |
| 57 | 88 | `spelling`, `mwe_form` | Case and required quotation marks in names of awards, medals and prizes. |
| 58 | 88–89 | `spelling`, `mwe_form` | Case and required quotation marks in brand and product names, with generic uses distinguished. |
| 59 | 89 | `spelling`, `mwe_form`, Text | Lowercase for breeds and varieties, with context-dependent quotation marks and official names. |
| 60 | 89–90 | Text | Contextual capitals in official and stylistic uses, including singular polite address. |
| 61 | 90–91 | `spelling`, `paradigm`, `mwe_form` | Abbreviation case and spacing, affixed endings, and case in derivatives. |
| 62 | 91–93 | Graphic labels, `mwe_frame`, Text | Conventional graphic abbreviations with dots, hyphens or slashes in labels, slots or displayed text. The full lexical spelling belongs to its own rule. |
| 63 | 93–95 | `none` | Line-break hyphenation of words. The underlying token keeps its spelling. |
| 64 | 95 | `none` | Technical restrictions on line breaks and wrapping. |
| 65 | 95 | `stress`, Text | Use of the written accent mark where the rule calls for it. The lexical stress position has its own evidence. |
| 66 | 96–97 | `paradigm` | Declension assignment used to select applicable noun endings. |
| 67 | 97–100 | `paradigm` | Hard, soft or mixed noun group used to select applicable endings. |
| 68 | 100–107 | `paradigm` | Worked noun paradigms for the declensions and groups. |
| 69 | 107–108 | `paradigm` | First-declension genitive singular endings. |
| 70 | 108 | `paradigm` | First-declension dative singular endings. |
| 71 | 108 | `paradigm` | First-declension accusative singular endings. |
| 72 | 108 | `paradigm` | First-declension instrumental singular endings. |
| 73 | 108–109 | `paradigm` | First-declension locative singular endings. |
| 74 | 109 | `paradigm` | First-declension vocative singular endings. |
| 75 | 109 | `paradigm` | First-declension nominative plural endings. |
| 76 | 110 | `paradigm` | First-declension genitive plural endings and permitted slot alternatives. |
| 77 | 111 | `paradigm` | First-declension dative plural endings. |
| 78 | 111 | `paradigm` | First-declension accusative plural forms conditioned by animacy. |
| 79 | 111–112 | `paradigm` | First-declension instrumental plural endings and listed parallel forms. |
| 80 | 112 | `paradigm` | First-declension locative plural endings. |
| 81 | 112 | `paradigm` | First-declension vocative plural forms. |
| 82 | 112–118 | `paradigm` | Second-declension genitive singular endings by gender and meaning, including permitted alternatives. |
| 83 | 118–119 | `paradigm` | Second-declension dative singular endings and optional forms. |
| 84 | 119–120 | `paradigm` | Second-declension accusative singular forms and permitted alternatives. |
| 85 | 120–121 | `paradigm` | Second-declension instrumental singular endings. |
| 86 | 121–123 | `paradigm` | Second-declension locative singular endings and governed alternatives. |
| 87 | 123–124 | `paradigm` | Second-declension vocative singular endings, including names and address. |
| 88 | 124–125 | `paradigm` | Second-declension nominative plural endings, including listed alternatives. |
| 89 | 125–126 | `paradigm` | Second-declension genitive plural endings, zero forms and exceptions. |
| 90 | 126 | `paradigm` | Second-declension dative plural endings. |
| 91 | 126–127 | `paradigm` | Second-declension accusative plural forms conditioned by animacy, with allowed alternatives. |
| 92 | 127 | `paradigm` | Second-declension instrumental plural endings, including listed forms in -ми. |
| 93 | 127–128 | `paradigm` | Second-declension locative plural endings. |
| 94 | 128 | `paradigm` | Second-declension vocative plural forms. |
| 95 | 128–129 | `paradigm` | Third-declension singular forms, including the specified genitive variants in -и. |
| 96 | 129 | `paradigm` | Third-declension plural endings. |
| 97 | 130 | `paradigm` | Singular and plural slots for the noun мати. |
| 98 | 130–131 | `paradigm` | Fourth-declension singular endings and stem increments. |
| 99 | 131 | `paradigm` | Fourth-declension plural endings and stem increments. |
| 100 | 132–133 | `paradigm` | Case endings and stem behavior of plural-only nouns. |
| 101 | 133–134 | `spelling`, `paradigm` | Hard-group adjective citation endings and classification for inflection. |
| 102 | 134 | `spelling`, `paradigm` | Soft-group adjective citation endings and classification for inflection. |
| 103 | 135–136 | `paradigm` | Written adjective paradigms for the hard and soft groups. |
| 104 | 136–137 | `spelling`, `paradigm`, `mwe_form` | Comparative and superlative spellings, including prefixes and separately written analytical forms. |
| 105 | 137–139 | `paradigm`, `mwe_form` | Cardinal-numeral forms, parallel slot values and treatment of multiword numerals. |
| 106 | 139–140 | `paradigm`, `mwe_form` | Ordinal-numeral endings, including which component of a multiword ordinal takes the ending. |
| 107 | 140 | `paradigm`, `mwe_form` | Forms of fractional numerals and inflection of their written components. |
| 108 | 141 | `paradigm`, `mwe_form` | Personal-pronoun forms, including forms after a preposition. |
| 109 | 141 | `paradigm`, `mwe_form` | Reflexive-pronoun forms, including forms after a preposition. |
| 110 | 142 | `paradigm` | Possessive-pronoun endings and variants in their slots. |
| 111 | 142 | `paradigm` | Demonstrative-pronoun endings and variants in their slots. |
| 112 | 143 | `paradigm`, `mwe_frame` | Interrogative-pronoun endings and listed variants, also when used as written frame slots. |
| 113 | 143–144 | `paradigm` | Determiner-pronoun inflection and parallel forms. |
| 114 | 144–145 | `paradigm`, `mwe_form`, `mwe_frame` | Indefinite and negative pronoun slots, including separated particles before a preposition. |
| 115 | 145–151 | `spelling`, `paradigm`, `spelling_variants` | Indicative endings and tense forms, written consonant changes in verbs and derivatives, and listed infinitive and reflexive variants. |
| 116 | 151–153 | `paradigm` | Imperative verb forms and endings. |
| 117 | 153 | `paradigm`, `mwe_form`, Text | Separate writing of conditional б or би and choice by the preceding sound. |
| 118 | 153 | `spelling`, `paradigm`, `spelling_variants` | Infinitive endings and documented stylistically limited forms, including reflexive endings. |
| 119 | 153–154 | `spelling`, `paradigm`, `spelling_variants` | Participial suffixes and written endings, including lexicalized forms. |
| 120 | 154 | `spelling`, `paradigm` | Adverbial participle suffixes, including independently retained lexical forms. |
| 121 | 155 | `spelling` | Hard or soft Ukrainian л in borrowed words and names. |
| 122 | 155–156 | `spelling`, `spelling_variants` | Ukrainian rendering of foreign g and h, including the named alternatives. |
| 123 | 156 | `spelling`, `spelling_variants` | Ukrainian т or listed ф variants for Greek-origin th. |
| 124 | 156–157 | `spelling` | Ukrainian rendering of English w and th, including conventional exceptions. |
| 125 | 157 | `spelling` | Ukrainian й or traditional alternatives by word for French ll/ill. |
| 126 | 157 | `spelling` | Ukrainian й or the appropriate iotated letter for foreign [j] and its combinations. |
| 127 | 157 | `spelling` | Ukrainian -тр and -др for foreign final -tr and -dr. |
| 128 | 157–158 | `spelling` | Single and doubled consonants in borrowed words, names and specified derivatives. |
| 129 | 159–161 | `spelling` | Choice of і, ї or и for foreign [i] by position and convention. |
| 130 | 161–162 | `spelling` | Е or є for foreign [e], and у or ю for foreign [u], with the specified cases. |
| 131 | 162 | `spelling`, `spelling_variants` | Ukrainian rendering of au/ou, including the explicitly permitted ау/ав doublets. |
| 132 | 162 | `spelling` | Ukrainian renderings of ö, ø, oe and eu by position. |
| 133 | 162 | `spelling` | Ukrainian renderings of English au, ei and ou and established spellings. |
| 134 | 162–163 | `spelling` | Ukrainian а or traditional е for English [æ]. |
| 135 | 163 | `spelling` | Ukrainian rendering of English [əː]. |
| 136 | 163 | `spelling` | Ukrainian spellings for German ei/eu and Dutch ij/y. |
| 137 | 163 | `spelling` | Retained doubled vowel letters in foreign proper names. |
| 138 | 164 | `spelling`, `paradigm` | Apostrophe or its omission in borrowed words and names. |
| 139 | 164 | `spelling`, `paradigm` | Soft sign or its omission in borrowed words and names. |
| 140 | 164–166 | `paradigm` | Case forms of borrowed nouns and the categories whose written forms stay fixed. |
| 141 | 167 | `spelling` | Ukrainian personal names and surnames as written. |
| 142 | 167–170 | `paradigm` | Inflected and invariant surname forms and applicable endings. |
| 143 | 170–174 | `paradigm` | Inflected personal names, including their vocatives and patronymic forms. |
| 144 | 175–179 | `spelling`, `paradigm` | Ukrainian spelling and specified inflection of personal names of other Slavic peoples. |
| 145 | 179 | `spelling` | Redirect for the Ukrainian spelling of non-Slavic personal names to §§ 121–140. |
| 146 | 179–182 | `spelling`, `mwe_form`, `paradigm` | Word boundaries, hyphens and the inflectable parts of compound personal names. |
| 147 | 182–183 | `spelling` | Hyphens and joined spelling in adjectives derived from compound personal names. |
| 148 | 183 | `spelling` | Written Ukrainian geographical names under the general Ukrainian spelling rules. |
| 149 | 183–186 | `spelling` | Ukrainian transcription of geographical names of other countries. |
| 150 | 186–187 | `spelling` | Written adjectival endings in geographical names. |
| 151 | 187–188 | `spelling`, `mwe_form` | Apostrophe and soft sign in geographical names, and Ukrainian renderings of geographic names with generic words and directional adjectives. |
| 152 | 188–190 | `paradigm` | Inflected and invariant geographical names, including which parts take endings. |
| 153 | 190–192 | `spelling` | Suffixes and spelling of adjectives derived from place names and ethnonyms. |
| 154 | 192–196 | `spelling`, `mwe_form` | Separate, joined and hyphenated spelling of compound geographical names. |
| 155 | 197–199 | `spelling`, Graphic labels, `mwe_frame`, Text | Dots in graphic abbreviations and their omission in initialisms and specified unit abbreviations (item 2). Sentence punctuation is outside this spelling rule. |
| 156 | 199–201 | `none` | Question marks mark questions or quoted uncertainty. |
| 157 | 201–203 | `none` | Exclamation marks convey intonation or editorial emphasis. |
| 158 | 203–226 | `none` | Commas organize syntax and fixed-expression contexts. They supply no lexical letter, hyphen or word-boundary rule. |
| 159 | 226–228 | `none` | Semicolons separate parts of sentences or listed units. |
| 160 | 228–230 | `none` | Colons introduce or connect sentence material. Initial case after the colon is covered by § 48. |
| 161 | 230–241 | `spelling`, `mwe_form`, Text | Dash between names in an eponymous or relational expression (I.12–13) when carried as a whole. Sentence dashes are punctuation and approximate-quantity hyphens follow § 35. |
| 162 | 241–242 | `none` | Ellipses mark breaks, omissions or interrupted words. |
| 163 | 243–246 | `none` | Brackets enclose syntactic, editorial, lexical-explanation or citation material. A restored letter belongs to the restored word's spelling rule. |
| 164 | 246–248 | `spelling`, `mwe_form`, Text | Required quotation marks on specified classes of proper names (item 4), including a name carried as a whole. Wrappers around ordinary terms and quotations are punctuation. |
| 165 | 248–249 | `spelling`, Graphic labels, `spelling_variants`, `mwe_form`, `mwe_frame`, Text | Lexical slash in combined conjunctions and certain fixed combinations, and slash in graphic abbreviations (items 1 and 3). Ordinary alternatives in prose use punctuation. |
| 166 | 249 | `none` | Combinations of sentence punctuation marks. |
| 167 | 249–254 | `none` | Punctuation used to present direct speech and quotations. Case at the start of a quotation is covered by § 48. |
| 168 | 255–256 | Text | Contextual letter case in list items. The list markers and terminators are punctuation. |

## Field-to-paragraph index

The ranges list direct uses from the table. The spelling of individual tokens
also follows the relevant lemma, inflected-form or expression rule above.
Materialized values and `assertions[].value_norm` carry the same
feature-level dependencies as their underlying assertions.

| Field or value | Governing paragraphs | Worked A1 case |
| --- | --- | --- |
| `spelling`, including `key_at_creation.spelling` as recorded identity evidence | §§ 1–11, 14, 16–17, 19–44, 49–59, 61, 101–102, 104, 115, 118–139, 141, 144–151, 153–155, 161, 164–165 | **м’ясо**. § 7.1 (pp. 13–14) prints the word with an apostrophe after the labial. VESUM attests the noun. The register capabilities `lemma` and `headword` refer to the string, including this feature. |
| `paradigm` | §§ 3–4, 7–10, 12–18, 20, 26–30, 33–34, 39, 61, 66–120, 138–140, 142–144, 146, 152 | **п’ять**. § 105.2 (pp. 137–139) prints the genitive alternatives **п’яти** and **п’ятьох**. VESUM attests both with the numeral's genitive tag. § 7.1 also governs the apostrophe. |
| `spelling_variants` | §§ 2, 23–27, 30–32, 41, 115, 118–119, 122–123, 131, 165 for explicitly treated alternatives. Each member retains its applicable spelling rule. | **вранці**. § 41.1.2 (pp. 60–65) lists the alternative adverbs **вранці** and **уранці**, each written solid. VESUM returns an adverb entry for each. § 23 supplies contextual onset rules. |
| `mwe_form` and the normalized form inside `key_at_creation.mwe_key` | §§ 23–25, 35–44, 49–59, 61, 104–109, 114, 117, 146, 151, 154, 161, 164–165. Preserve the source spelling in the assertion and apply the schema's normalization for the identity key. | **день**. § 41.2.2 (pp. 60–65) prints **день у день** under separately written adverbials. The phraseology entry corroborates the expression, and VESUM attests **день** and the preposition **у**. |
| `mwe_frame` | §§ 62, 112, 114, 155, 165 for applicable slot forms and symbols, plus the Text rules below for Ukrainian text in a frame. | **час**. The phraseology entry for **час від часу** gives a parenthetical preposition alternative **од**. § 41.2.2 (pp. 60–65) prints the base expression with three words. VESUM attests **час**, genitive **часу**, and the two prepositions. In a slot, the written genitives **кого** and **чого** follow § 112 (p. 143). VESUM identifies them as forms of **хто** and **що**. |
| `stress`, including the spelling in `key_at_creation.stress_patterns` | § 65 governs when to write a stress mark. A stressed string's letters follow their respective spelling rules. | **м’ясо**. § 7.1 (pp. 13–14) prints **м’я́со**. The apostrophe is the orthographic feature in this stressed value. ULIF `verify_stress` returns **м’я́со** with status `ok`. |
| `grammatical_label` | §§ 62, 155, 165 for graphic abbreviations. Full words follow the applicable letter and ending rules. | **день**. ULIF gives the label **іменник чоловічого роду**. The written genitive adjective ending in **чоловічого** follows § 103 (pp. 135–136). VESUM confirms the adjective form and the noun forms in the label. |
| `register` | §§ 62, 155, 165 for graphic abbreviations. Full words follow the applicable letter and ending rules. | **вранці**. The ULIF synonyms group contains the graphic label **розм.**. §§ 62.1 and 155.2 (pp. 91–93, 197–199) govern a dot after a label shortened this way. VESUM attests **вранці** and the expansion **розмовний**. |
| `definition_uk` | Text rules in §§ 23–25, 37, 44–48, 53, 56, 59–60, 62, 65, 117, 155, 161, 164–165, 168 where relevant, plus the spelling rules for the forms used. | **м’ясо**. A VTS definition uses **м’язова**. § 7.1 (pp. 13–14) governs its apostrophe after **м**. VESUM identifies the inflected adjective **м’язова** as a form of **м’язовий**. |
| `sense_label` | Text rules where relevant, plus the spelling rules for the forms used. | **вранці**. ULIF's synonyms group gives **у ранковий час** as a sense gloss. In that phrase § 23.1 (pp. 25–28) covers initial **у** before a consonant. VESUM attests the three words. |
| `examples` | Text rules where relevant, plus the spelling rules for the forms used. | **вчитель**. § 23.1.1 (pp. 25–28) prints **Наш учитель**, with **у-** after a consonant. VESUM attests **наш**, **учитель**, and **вчитель**. The example is the printed phrase. |
| `collocations` | Text rules where relevant, plus the spelling rules for the forms used. | **день**. The ULIF relation note includes **Протягом дня**. Section 9 (pp. 14–18) prints the **день** and **дня** alternation, and VESUM identifies the genitive and the preposition reading. |
| `synonyms` | Apply `spelling`, `paradigm`, or `mwe_form` rules to a Ukrainian term inside the value. | **вранці**. The ULIF synonyms group includes **зранку**, which § 41.1.2 (pp. 60–65) prints solid. VESUM attests both as adverbs. |
| `antonyms` | Apply `spelling`, `paradigm`, or `mwe_form` rules to a Ukrainian term inside the value. | **день**. ULIF pairs it with **ніч**. Section 26.1.1 (pp. 31–32) covers the final soft sign in **день**, and § 9 (pp. 14–18) prints both headwords. VESUM attests both nouns. |
| `russification_exposed` | Text rules where relevant and token spelling rules for the modern Ukrainian text at `soviet_colonization_context.norm.text`. Retain any historical quotation verbatim. | **м’ясо**. If the cited VTS passage used under `definition_uk` is also used as modern evidence, the rule for **м’язова** is still § 7.1. This is a spelling example for the modern text subfield. A paired contrast requires independent evidence. |
| `transliteration` | **None** for the Latin-script output. The Ukrainian input takes its own spelling rule. | §§ 121–154 cover spellings written in Ukrainian. |
| `english_gloss`, `gloss_en` | **None** for English gloss text. | A separately asserted Ukrainian term uses its own field and paragraph. |
| `pos`, `gender`, `aspect`, `cefr`, `frequency`, `heritage_status` | **None** for these categories, ratings and metrics. | Sections on endings govern spellings in `paradigm` and `spelling`; the corresponding labels and values have their own evidence. |

The Text and Graphic labels rows apply to the written words or abbreviations
inside those fields. Their underlying claims about meaning, relation, register,
or history require the evidence for that facet. Card and link IDs, matching
metadata, source coordinates and review annotations identify records and
evidence. Relationship endpoints use IDs under `links[].endpoints`. The
spellings of endpoint headwords are resolved on the respective cards.

### Worked example receipts

The A1 anchors below come from PULS or the checked-in A1 vocabulary
inventory. A form in a longer extract can illustrate a spelling rule while
having its own vocabulary level. The Sources checks ran on 2026-11-29.
`query_pravopys` returned the offline authorized edition
`pravopys_2019_official` for the numbered locators above.

| A1 lemma | A1 evidence | VESUM receipt excerpt from `verify_words` |
| --- | --- | --- |
| **м’ясо** | `food-and-drink/vocabulary.yaml#/8` in the frozen A1 inventory. PULS had no result. | `м’ясо` → `м'ясо`, `noun:inanim:n:v_naz`. `м’язова` → `м'язовий`, `adj:f:v_naz`. |
| **п’ять** | `how-many/vocabulary.yaml#/12`. PULS had no result. | `п’ять`, `п’яти`, `п’ятьох` → `п'ять`, `numr:p:v_naz` for the first and `numr:p:v_rod` for the last two. |
| **вранці** | `my-day/vocabulary.yaml#/5`. PULS had no result. | `вранці`, `уранці`, `зранку` → their respective lemmas, `adv`. `розмовний` → `розмовний`, `adj:m:v_naz:compb`. |
| **день** | PULS A1 row 4799. | `день`, `дня` → `день`, `noun:inanim:m:v_naz` and `noun:inanim:m:v_rod` respectively. `ніч` → `ніч`, `noun:inanim:f:v_naz`. |
| **час** | PULS A1 row 253. | `часу` → `час`, `noun:inanim:m:v_rod`. `від` and `од` have `prep` readings. |
| **хто**, **що** | PULS A1 pronoun rows 312 and 78. | `кого` → `хто`, `noun:anim:m:v_rod:pron:int:rel`. `чого` → `що`, `noun:inanim:n:v_rod:pron:int:rel`. |
| **вчитель** | `people-around-me/vocabulary.yaml#/28`. PULS had no result. | `учитель` and `вчитель` → their respective lemmas, each `noun:anim:m:v_naz`. |

The source wording for the MWE examples is in the phraseology records
`4292` and `19303` returned by `search_idioms`. The label, synonyms,
antonyms and collocation examples cite `query_ulif` at register positions
`2078:23` (день) and `1535:3` (вранці), in the returned
`antonyms:1` and `synonyms:1` groups. The VTS definition example comes
from the modern VTS entry for **м’ясо** as identified by
`search_slovnyk_me` with `dictionaries=["vts"]`. Its role here is to
attest the cited text. [A1 inventory](../../../registry/atlas/a1-v1-inventory.json)

## Edition and inventory evidence

From a clean checkout, set `sources_db` to the local Sources database. The
provenance query ran with a read-only connection on 2026-11-29.

```bash
sqlite3 -readonly -header "$sources_db" 'SELECT source_id, edition, file_sha256, file_url, distributor, pdf_pages, parser_version, paragraph_count, section_count FROM pravopys_sources;'
```

```text
source_id|edition|file_sha256|file_url|distributor|pdf_pages|parser_version|paragraph_count|section_count
pravopys_2019_official|Авторизоване видання 2019 р. — Київ: Наукова думка, 2019. 392 с. ISBN 978-966-00-1728-3|0d2fd75a2e9b2a412d4c8e072f6a8cac06d075a297a770fd037312054b0e501a|https://www.ulif.org.ua/system/files/pravopus-new.pdf|Український мовно-інформаційний фонд НАН України (ulif.org.ua)|392|pravopys_2019_pdf_v4|168|44
```

The accessible local source and cache search found no retained candidate.
One retrieval from the ULIF URL at 16:34 UTC returned
`HTTP 200; 2804294 bytes`. The copy in the task artifacts has SHA-256
`0d2fd75a2e9b2a412d4c8e072f6a8cac06d075a297a770fd037312054b0e501a`,
which matches `OFFICIAL_FILES`, and `pdfinfo` returned `Pages:           392`.
The imprint on p. 2 confirms the ISBN. [Pinned ULIF PDF](https://www.ulif.org.ua/system/files/pravopus-new.pdf)

### Comparing print to storage

The existing parser v4 re-read the pinned PDF's contents (pp. 383–391) and
body (through p. 256). A separate Poppler layout extraction of the contents
checked the ordered paragraph numbers, title text and printed start pages.
The body supplies end pages, section hierarchy and the text hashed in the
database.

| Compared values | Matches | Differences and disposition |
| --- | ---: | --- |
| Paragraph numbers in order and start pages from printed contents | 168/168 each | 0. The v4 and Poppler extractions agreed with the database. |
| Paragraph titles | 167/168 | § 162 prints `(...)` after the title text (p. 391 and body p. 241). The stored title displays `( )`. The body kept the three dots. Poppler's three other literal differences resolve to a stressed-letter encoding (§ 97) and two line-end breaks (§§ 136, 168). The blank titles at §§ 65 and 140 are printed that way. |
| Paragraph end pages and text digests | 168/168 each | 0. All 168 `text_sha256` values were present and matched both the stored text and the re-extracted body. |
| Section order, title, page, level, parent and introductory-text digest against parser v4 body output | 44/44 | 0 reparse differences. Of these, 39 headings have a matching title and page in the contents after label normalization. Four unnumbered part headings have their page anchored by the first numbered entry under them. Section ordinal 18 prints the acute mark in its title (p. 386, referring to p. 95). Its stored title carries the embedded font code U+F0A2. |
| Normalized paragraph text and `hyphen_alternatives` against the v4 reparse using VESUM | 168/168 each | 0 reparse differences. The stored alternatives contain 244 distinct readings at 244 occurrences across 65 paragraphs. The other 103 paragraphs have an empty list. |

The 244 alternatives record uncertain line-end joins in the normalized
extraction. A § that licenses a spelling variant provides separate evidence
in its printed rule. Cite the printed body for the rule and its examples.
The task comparison receipt retains the alternative counts by paragraph.

Parser metadata remains open for the § 162 title and section 18 glyph.
The census uses the printed locators. The [A1 stage ledger](a1-source-completeness-ledger.md#stage-ledger)
records the current evidence and the projector follow-up.
