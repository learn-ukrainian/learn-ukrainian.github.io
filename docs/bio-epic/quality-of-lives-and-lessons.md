# How True Are the Published Lives and History Lessons?

*Measured on 2026-12-24. GPT-6.2 Sol and Gemini 4 Neon read the sample blind. A new session of Claude Opus
5.6 opened the sources and decided; in other sessions that same model had edited and corrected these pages. How
the pages are made: [How One Biography Is Made](how-history-and-biographies-were-made.md#how-one-biography-is-made).*

**In short.** After correction, about 1 to 2 sentences in 100 still say something that their source
does not say: a random sample of 573 sentences had 8 faults. None was invented, and none changes what a
page is about. One checking model alone misses about a quarter of the faults, so from now on two models
from different companies read every page before it goes public.

## The table

Each release adds one row. A fault is counted once, even when the page repeats it.

| Checked | Pages | First checker | Sentences | Faults named | Held beside the source | Held per 100 sentences | Left in the sample |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-24 | 6 lives, Sviatoslav to Nestor | GPT-6.2 Sol | 2,999 | 222 | 170 | 5.7 | 2 of 150 |
| 2026-12-24 | 7 lives, Olha to Roksolana | Gemini 4 Neon | 3,454 | 110 | 105 | 3.0 | 5 of 175 |
| 2026-12-24 | 10 history lessons | Gemini 4 Neon | 2,764 | 116 | 114 | 4.1 | 1 of 248 |
| 2026-12-24 | 3 history lessons: Pereiaslav, Baturyn, Kruty | Gemini 4 Neon and GPT-6.2 Sol, after a first list | 1,953 | 180 | 115 | 5.9 | not sampled |
| 2026-12-24 | 8 first lives, Danylo to Amelina | Gemini 4 Neon | 3,408 | 36 | 22 opened, all held | at most 1.1 | not sampled |
| 2026-12-24 | 4 lives of the first Cossack age | Gemini 4 Neon | 1,964 | 76 | 74 | 3.8 | not sampled |
| 2026-12-24 | 3 lives of the second Cossack age | Gemini 4 Neon and GPT-6.2 Sol, after a first list | 3,003 | 180 | 124 | 4.1 | not sampled |
| 2026-12-24 | Nalyvaiko and Smotrytskyi | GPT-6.2 Sol and Gemini 4 Neon, after a first list | 2,234 | 185 | 111 | 5.0 | not sampled |
| 2026-12-24 | 4 lives of the Khmelnytskyi age | Gemini 4 Neon and GPT-6.2 Sol, after a first list | 4,612 | 343 | 162 | 3.5 | not sampled |
| 2026-12-24 | 4 lives, Doroshenko to Orlyk | Gemini 4 Neon and GPT-6.2 Sol, after a first list | 4,678 | 367 | 278 | 5.9 | not sampled |
| 2026-12-24 | 2 history lessons and 1 life: Rusalka Dnistrova, the last Sich, Palii | Gemini 4 Neon and GPT-6.2 Sol | 2,358 | 235 | 165 | 7.0 | not sampled |
| 2026-12-25 | 2 lives: Dovbush and Kalnyshevskyi | Gemini 4 Neon and GPT-6.2 Sol, after a first list | 2,172 | 235 | 175 | 8.1 | not sampled |
| **2027-01-21, next measurement** | The pages published after 2026-12-24 | both models | | | | | owner: `claude-cto` |

**Named** is the checker's list. **Held** means that whoever corrected the page opened the source and
agreed. These faults are corrected, except in the eight first lives: those are accepted texts, so their
faults went to the CTO as a list. The faults of the four lives of the first Cossack age come from `#14414`.
The three lives of the second Cossack age (`#14459`) had already been corrected from a first list when both models
read them whole. Sol named 105 of the 124 sentences corrected after that, Neon 51, both of them 32. Most are small:
a wrong page or link, or a word that says a little more than its source.
Nalyvaiko and Smotrytskyi (`#14477`) were read in the same way. Sol named 85 of the 111 corrected sentences, Neon
52, both of them 26. In Nalyvaiko many are single letters in old Polish quotations, so all of these were compared
with the page images.
The four lives of the Khmelnytskyi age were read in the same way. Sol named 103 of the 162 sentences corrected after
that, Neon 89, both of them 30. Of those that stand, about a third only modernise old spelling, as the page says;
others got a better link, explain a word for this story, or stand in a scene that already names its teller.
Doroshenko, Mazepa, Orlyk and Yurii Khmelnytskyi were read in the same way. Sol named 233 of the 278 sentences
corrected after that, Neon 123, both of them 78. Most say a little more than the source or stand in a caption,
word list or exercise. Three descriptions did not fit their pictures; only looking at the picture showed that.
Of the 448 faults named on the 23 sampled pages, 246 said more than the source, 102 were wrong and 100 were
wrong references.
The three lessons on Pereiaslav, Baturyn and Kruty had been corrected from a first list too. Sol named 80 of the 115
sentences corrected after that, Neon 70, both of them 35. The re-check of the changed sentences then named 14 more,
one of them a real slip on a map; so a correction needs its own check.
The lessons on Rusalka Dnistrova and the last Sich and the life of Palii had no first list, so their figure stands for
what a finished page holds before any check. Sol named 135 of the 165 corrected sentences, Neon 73, both of them 43.
The re-check of the changed sentences named 59 more, and 42 of these were corrected as well. One led to an older edition
that prints another year under a letter than the translation we had used.
Dovbush and Kalnyshevskyi had been corrected from a first list. Sol named 150 of the 175 sentences corrected after
that, Neon 58, both of them 33. Two kinds of small slips came several times: Polish quotations with accents that the
printed book does not have (15 quotations, seen only on the page images), and the words "nobody knows" where only our
own sources are silent.

## What each step catches

| Step | What we saw |
| --- | --- |
| Review of the finished page | Six pages we followed closely all passed it, after remarks mostly on language and order. The check of every statement then named 4 to 39 more faults on each. |
| Every statement against its source, one model | Finds about 7 of 10 faults (Neon) or 8 of 10 (Sol). |
| Opening the source for every finding | Threw out 52 of Sol's 222 findings and 7 of Neon's 226. Without it we would have "corrected" true sentences. |
| Both models on the same sentences | Of the 8 faults left, Sol found 7 and Neon 2; one was found by both. |

**Which checker, then? Both.** Sol sees more, above all where a page says more than its source, but about
one finding in four is mistaken. Neon is seldom mistaken, but it passes over small exaggerations, and it
finds almost nothing when it reads its own pages again.

## Where the faults come from

We compared the source collection, the first text, the second edit and the finished page for three good
pages (Olha, the baptism of 988, Saint Sophia) and three weak ones (Nestor, Yurii Lvovych, Orsha 1514).
They had 90 faults:

| By kind | Faults | By step | Faults | Per 1,000 new words |
| --- | --- | --- | --- | --- |
| Stronger than the source | 29 | Source collection | 19 | not measured |
| Wrong page or reference | 28 | First text | 11 | 0.4 |
| Wrong person, date, place or quotation | 22 | Second edit | 47 | 2.4 |
| A guess told as a fact | 10 | Captions, dates, map cards, links | 13 | 6.7 |
| Invented (a shoe that the picture does not show) | 1 | | | |

None of the 16 faults of the Orsha page was in its first text; the second edit doubled the length. On Yurii's
page one misread page mark in the source collection gave about eight wrong references.

**A richer page is not a less true one.** We compared the length, passages of speech, sources and pictures
of the 23 corrected pages with their faults. No measure went with more faults in all three groups. Where Neon
checked, pages with more sources had fewer faults; where Sol checked, slightly more. The groups are too small
for proof.

## What we change

All three are in force since 2026-12-24. `claude-cto` has the measurement repeated on 2027-01-21, with the same
kind of sample.

1. **Two models from different companies check every statement before publication.** Neither sees the
   other's list, and every finding is opened beside its source. *Why:* either one alone leaves about
   1.3 to 1.4 faults per 100 sentences. *It helped if* a sample of the new pages has at most 1 per 100.
2. **What is added after the first text is checked at once**, with the source open: new sentences,
   captions, dates, map cards. *Why:* 60 of 90 faults came in there. *It helped if* that share is under
   one third, and the last check finds fewer than 9 real faults on a page (now 17).
3. **Page numbers, names and titles are looked up once, when the source is collected**, and a mistake is
   corrected everywhere at the same time. *Why:* 28 of 90 faults, and 22 of the 36 in the eight first
   lives, are wrong references. *It helped if* they are at most one in ten.

## How to repeat the measurement

1. Fix the commit; here `459bf2c0f27`. Take every different sentence of the story, the notes and the other
   fields that has at least six words and is not a question or an instruction. That is "Sentences".
2. Shuffle each page's sentences with a fixed seed (here `14271-2026-12-24-<page>`) and draw 28. Count the
   first 25 that at least one model takes for a statement of fact. (One lesson had only 23.)
3. Give both models the same sentences, without the other's answer or the earlier lists.
4. A model that did not edit the pages opens the source for every sentence that either model names. Count
   only what the source confirms.

## What these numbers do not show

- Eight faults are few: with 95 % confidence between 0.7 and 2.7 in 100 are left. Faults that both models
  missed are not among them; an estimate from their overlap gives 1.9 in 100.
- The two models named 26 sentences. After opening the sources, the deciding session dropped 17; the other
  blind model had passed 16 of those. Still, it shares its model with the editor of these pages and may have been
  too kind. If all 26 counted, 4.5 in 100 would be left. Next time a model that did not edit the pages decides.
- One of the 26, a page number on Roksolana's page, could not be opened. It is not counted.
- The step where a fault began was found by comparing versions, partly by hand. Faults corrected on the way
  are not seen.
- The eight first lives and the four lives of the first Cossack age were read by one model only, so by the
  rate above they still hold unnamed faults.
