# Correcting a learner-facing source error

## Incident procedure

1. Record the learner surface and the exact passage, source, locator, and number of observed occurrences on the issue. Preserve the source text and the artifact identity so another reader can reproduce what was shown.
2. Contain the learner display first. Withhold the faulty display or apply a narrow, visibly labelled correction supported by a source that attests the same construction. Keep the printed text and its attribution recoverable.
3. Trace the displayed field back to the producer and record where source text acquired authority as teaching material. List the named sources, contextual forms, and candidate occurrences across the Atlas, word cards, practice, stress pairs, and lessons. Record which candidates have evidence and which still need adjudication. Send findings outside the incident's ownership to the responsible lane.
4. Repair each confirmed false display at its responsible boundary. Check the exact archived and current inputs, the learner output, and controls for other sources, constructions, and dictionary forms. Run the affected tests and verify the reviewed revision through CI.
5. Give the CTO the checked, wrong, and corrected counts per surface, with the commands or receipts that establish their denominators. List unresolved candidates and their owners separately. Count a published repair only after verifying its delivery.

## Incident on the Atlas articles for брат, син, and раз

Each article contains one matching example from Anna Ohoiko's *1000 Most Useful Ukrainian Words*. [Issue #14028, AC-03](https://github.com/learn-ukrainian/learn-ukrainian.github.io/issues/14028) · [Release asset 553734444](https://github.com/learn-ukrainian/learn-ukrainian.github.io/releases/download/atlas-manifest/atlas-tree-runtime-78410e752029.zip)

| Source locator | Printed quotation | Learner example |
| --- | --- | --- |
| `ohoiko-1000-words entry 48` | У ме́не є два моло́дші брати́. | У ме́не є два моло́дші бра́ти. |
| `ohoiko-1000-words entry 756` | У Василя́ є три сини́. | У Василя́ є три си́ни. |
| `ohoiko-1000-words entry 696` | Миха́йло був у Пари́жі чоти́ри рази́. | Миха́йло був у Пари́жі чоти́ри ра́зи. |

The Ohoiko enrichment producer in `scripts/lexicon/ohoiko_quality_enrichment.py` carries quotations into `enrichment.examples`. The article published them as authoritative phrase stress. The learner examples now carry a stress-correction label. The article matches the lemma, source, entry locator, and exact quotation, and accepts legacy records where the locator is the only book identifier. The underlying record retains the quotation, the English, and the original source fields. [Correction entries](../../site/src/lib/lexicon/example-stress-corrections.json)

The ULIF monograph attests the counted stress of брат. Syniavskyi attests the counted form of син and explains the pattern with два, три, and чотири. Avramenko explicitly gives the counted form after три and explains the surrounding case pattern. Taranenko records spoken variation for раз and cites the codified counted stress. The correction uses that stress after чотири in this quotation. [ULIF monograph, p. 173](https://ulif.mon.gov.ua/system/files/prikladna_mono_2015.pdf#page=173) · [Syniavskyi, §110.4](https://repository.encyclopedia.kyiv.ua/files/original/97c5c8afe59595927ab76f991311dc10.pdf#page=86) · [Avramenko, §12](https://bohdan-books.com/upload/data_files/tmp_catalog/978-966-10-5807-0_ukr-mova_11kl.pdf#page=35) · [Taranenko, p. 42](https://www.nas.gov.ua/storage/editor/files/taranenko-o-o-ukr-lit-mova-2.pdf#page=43)

The Lessons lane owns the two MY FAMILY occurrences named in the incident brief. The CTO owns any wider candidate audit and any resulting source-context compiler guard.
