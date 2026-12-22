# Olha, fourth reading

Claude Opus 5.6 wrote the first text in [#14233](https://github.com/learn-ukrainian/learn-ukrainian.github.io/pull/14233) at `5edc5f05c38c8fb8f54a912b88e360cbf033a922`. GPT-6.3 Astra edited that text. The questions are new. No prose was imported from another comparison arm.

## How much remains

The ten chapters retain **1,941 of 2,728 words (71.2%)** from the Opus story. The edited story has **2,245 words**, 483 fewer. Of the original 86 paragraphs, 36 remain verbatim. The count excludes headings, notes, exercises and page furniture.

To reproduce the count, concatenate each paragraph’s text runs using the visible label of each glossary link. Match case-sensitive words and numbers with the Unicode pattern `[\w]+(?:[’'-][\w]+)*`. For each aligned pair of paragraphs sum matching block lengths from Python’s `difflib.SequenceMatcher` with `autojunk=False`, original first. Original paragraph 85 was cut and original 86 became 85. Divide by the original word count. This measures matching words in order, including short matches inside rewritten sentences.

## Editorial decisions

| Section | What changed and why |
| --- | --- |
| I · Свати | Kept the entire opening and the three short replies. Attributed the picture of early Kyiv to the chronicle and cut the narrator’s guess at what the envoys heard. They walk back to the boat. |
| II · Вовк | Named Kyivan Rus’ directly. Cut the detour through oaths and religion, keeping the tribute, the wolf and the second trip. Marked the ferryman story as legend at its entrance. The treaty returns us to Olha as a political actor. |
| III · Велика честь | Kept the exchange over the pit. Restored the end of Olha’s answer about the missing men at the feast. Cut the explanation of whom the audience should laugh at. |
| IV · Спис | Introduced the birds as legend before the demand for tribute. Kept the spear, the terrified town and the reckoning with the survivors. |
| V · Попіл | Led with the excavated town. Distinguished the fire from the possible date of the rings and specified when life continued around the third hillfort and left the excavators’ two hypotheses in the note. The chapter ends on the puzzle of setting fire to a burning town. |
| VI · Порожні роки | Cut the repeated death of Ihor. Named Novgorod and the Msta in the northern entry for 947 and removed speculation about the chronicler’s motives. |
| VII · Леви | Attributed the dating and account to Hrushevsky. Restored original spellings in the ceremonial description. Kept the contrast between the recorded payment and the missing conversation. |
| VIII · Почайна | Restored the emperor’s vocative and Olha’s full retort, including «отож». Shortened the embassy debate, retaining the competing historical readings in the notes. |
| IX · Човни | Kept the dialogue and the boy’s crossing. Cut the advance to 988. Restored the translator’s brackets in the message to Sviatoslav. |
| X · Три дні | Used one translation for Olha’s last speech, including her question about leaving her. Cut the 970 succession aside so her burial follows her son’s tears. The last line answers the feast in III. |
| Після розповіді | Replaced answer panels with three open tasks. Write a museum label, voice the emperor, and propose a record that might change the weight of the book’s silence. Each has evidence to reopen. |
| Notes and plan | Qualified the chronicle dates on the map, limited the Synopsis attribution to the claim about Olha’s ancestry, and linked two archaic words to the glossary. Aligned the draft, chronology and glossary with the page. Linked the excavation report, corrected the rings reference to p. 68 and moved the port note to the return embassy. The inherited reader and fact-check files document earlier drafts only. The source register now points to the edited dialogue. |

The cover uses Xsandriel’s 2025 photograph of the monument on Mykhailivska Square. The two WebP sizes, caption, alternative text and credit come from version 2 (#14229). A common cover lets readers compare the writing. The full chronicle miniature stays with the siege, where readers can see what the artist made of the legend. The other two illustrations, map, family tree and person identifier are unchanged. The text credit sits beside the image credits in the page and its Markdown export.
