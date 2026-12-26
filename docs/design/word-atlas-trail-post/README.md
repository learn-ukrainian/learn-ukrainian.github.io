# Word Atlas in Trail Post

Open [index.html](index.html) directly in a browser with JavaScript enabled. The file carries its own pictures, sound and search index. Try **руці**, **замок**, then **see**. Switch languages or change the light while reading. This is a design sample for #14568. Its 14 entries illustrate editorial choices and the English is provisional.

## Reading and building a card

1. **Entrance.** Keep the Trail Post masthead, the language pair and the day or night switch in reach. Use the shell paper, ink, serif headings, sans-serif controls and double rules. The magnifying glass enlarges a detail on a page. Each entry repeats its index mark in a five-beat band. The text always identifies the reading.
2. **Search.** Accept Ukrainian, inflected forms and English. Ignore acute accents, case and differences between apostrophes. Show exact headwords, matching forms and whole English glosses first. Only if none match, show prefixes followed by other text matches. Show each reading separately, even when only the stress or the word class differs. Link into the expression index on a matching heading. An empty query restores all entries. A miss offers the same way back. Keep the query when following a result.
3. **First glance.** Give the stressed headword a play button, class, gender or aspect, region when attested, a short English gloss and the first Ukrainian meaning. Put the partner verb and its case question here. Link confusing readings in both directions. The language switch changes the interface and the index gloss. Preserve Ukrainian forms, quotes and definitions in both views.
4. **Forms.** Keep tables open. Mark the matching row. Use singular and plural columns, split adjectives by number and separate verb tenses and moods. Give an invariant noun one line. Omit the table for particles, conjunctions and expressions. At 390 px put forms immediately below the summary. At 1440 px keep the summary on the left beside the scrolling text. Jump links move to headings.
5. **Depth.** Number senses locally and attach synonyms and opposites to the relevant sense. Follow with usage, an attributed quotation, idioms, proverbs, origin in supported steps and the source key. Omit missing fields and their links. Never infer a history from a similar spelling. A thin entry can end after its single sense, form note and credits. An expression has its own sound, sense and example and links back to a constituent.
6. **Length.** Show up to five selected expressions in place. Beyond five, give the total and a separate, searchable reading list with ten articles per page and navigation at both ends. For рука the local `frazeolohichnyi` table yields 522 headings containing a complete ULIF form. Grouping identical definition texts gives 227 articles. Keep every matching heading and record number. Long source texts stay in Ukrainian and may contain transcription errors.

## Evidence and assets

- ULIF records supply stressed forms, grammar, available short glosses and sense groups. VESUM supplies morphology checks. The verb tables identify the two short variants found only in ULIF. Gaps in meaning use the named СУМ-20 mirror. English glosses are original samples. The idiom texts come from ULIF and the 2003 СФУМ. The proverb is attested in Запотоцький et al., *Географія* (2023), chunk s0011.
- ЕСУМ II 474, V 135–136 and VI 62 support the three histories. The local transcription splits князь between кнюхало and княжество and continues рука under приручний. Omit damaged reconstructions. Грінченко supplies historical attestation for файний. The register note uses *Як ми говоримо*, p. 57.
- Trail Post [art register](../../../site/src/trail-post/art/register.json), GPT-6.3 Astra, CC BY-SA 4.0. Use both prints of `magnifying-glass` and the rose, flower, star, acorn, oak, bird and eye marks. The register credits the individual objects. Colours and type come from [shell tokens](../../../site/src/trail-post/shell/tokens.css). Sound samples use the [pinned Piper voice](../../../scripts/audio/generate_pronunciation.py), speaker 0, with stressed input. They need listening review before publication.

## Exercise inventory for a later pass

The [A1 renderer](../../../site/src/trail-post/lesson/lesson.ts) provides 14 exercise kinds. Its [styles](../../../site/src/trail-post/lesson/lesson.css) apply inside the lesson. Recheck these components outside that frame before treating their shared presentation as finished.

| Area in `site/src/components` | In the A1 renderer | Further components to cover |
| --- | --- | --- |
| Choice and recognition | Quiz, MarkTheWords, ImageToLetter | Select, TrueFalse, OddOneOut, GrammarIdentify, Observe |
| Letters, sound and writing | CountSyllables, StressWords, Handwriting, WatchAndRepeat, TypeWords | PickSyllables, DivideWords, LetterGrid, Transcription, PracticeStress, HighlightMorphemes |
| Pairs, groups and sequence | MatchUpAloud, GroupSort, Order, Anagram | MatchUp, Classify, Unjumble, RitualSequencing |
| Text and dialogue | FillIn, DialogueBox | Cloze, ErrorCorrection, Translate, ReadingActivity, EssayResponse, Debate, PerformanceActivity |
| Longer reading and comparison | — | CriticalAnalysis, AuthorialIntent, SourceEvaluation, ComparativeStudy, EtymologyTrace, TranslationCritique, VariantComparison, DialectComparison, PaleographyAnalysis, MotifFormula |

Check the shared instructions, sound controls, answer feedback and retry states with each group. This inventory makes no exercise design changes.
