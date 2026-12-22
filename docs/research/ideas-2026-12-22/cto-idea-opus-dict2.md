# The Ukrainian cloud dictionary (Opus 5.6, 2026-12-22)

**A Ukrainian engineer types "control plane" and sees what to call it in Ukrainian, how to decline it, who
writes it that way and why we advise it.** A working page with 24 real terms is in
[`cto-idea-opus-dict2-prototype/index.html`](cto-idea-opus-dict2-prototype/index.html). Open the file in a
browser; it needs no server and no internet connection.

I changed the idea in one important way since the first proposal. It promised "one agreed term" for each
concept. We cannot promise that, because the two largest Ukrainian sources do not agree. The page now shows
the disagreement openly, gives our advice with a reason, and leaves the final word to the translators.

## Why it is needed

I counted terms on all 562 Ukrainian KubeDojo pages and all 745 Ukrainian pages of the Kubernetes website.

| English | KubeDojo writes | Kubernetes writes |
| --- | --- | --- |
| control plane | площина управління (1,152 times) | панель управління (543) |
| node | вузол (4,294) and нода (3,723) | вузол (3,939) |
| rollback | відкат (893) | відкочування (42) |
| service mesh | service mesh (155), сервісна сітка (70), сервісна мережа (55) | service mesh (23) |

Of the 24 terms, both sites agree on 10. On 9 they share a favourite but use others too, on 4 they prefer
different words, and one («под» or Pod) I left open.

The second problem is grammar. The Kubernetes translators' guide tells people to look up the genitive ending
(-а or -у) in an online dictionary. It is easy to get wrong: VESUM and ULIF both give «фаєрволу», yet the two
sites write «фаєрвола» 93 times and «фаєрволу» 13 times.

## What the user sees and can do

1. **Search in either language, in any case form.** "node", "iac", «вузлами» and even the unlisted «ноди» all
   find the right term.
2. **Read the answer first:** the Ukrainian term with its stress, a label such as «Сайти розходяться» (the
   sites differ), and a one-sentence definition in plain Ukrainian.
3. **Read why we advise it.** For example, «відкочування» is in both dictionaries, while VESUM marks «відкат»
   as slang.
4. **See all the case forms and copy one with a click.** The copy leaves out the stress mark, so it can go
   straight into a document.
5. **Compare how each site writes it,** with counts and whether each variant is in the dictionaries.
6. **See it in real sentences,** each linked to the page it came from. A learner can go on to read that page.
7. **Suggest a missing term.** If nothing is found, a link opens a prepared GitHub issue.

A filter shows only the terms with competing variants, which is the working list for translators.

**Who it is for.** Ukrainian engineers and students who write about their work, translators, and
learners from about B1 who work with Ukrainian teams. The page is in Ukrainian, with the English term beside
each entry. It is not for beginners.

## How each term is verified

| Question | Source | Rule on the page |
| --- | --- | --- |
| Does the form exist? | VESUM | Every Ukrainian word we wrote is checked. The build stops on an unknown word unless we list it as a known gap. |
| Case forms and stress | ULIF | Stress is shown only when ULIF has it. If ULIF lacks the word, forms come from VESUM without stress, and the page says so. |
| -а or -у in the genitive | ULIF and VESUM, with Правопис 2019, § 82 | The dictionaries give the form; § 82 gives the rule. |
| Meaning | ULIF, then СУМ-20 for gaps | Used for the reasons, such as «панель управління» being a physical panel with instruments. |
| Is it really used? | The two sites | Exact counts, with the date. |

If neither dictionary has a word, the page says so and shows no table, because we would have to invent the
forms. This affects «под» and «мікросервіс». It does not mean the word is wrong: both sites write «мікросервіс»,
and the page tells the reader that a new word is not a mistake.

No Russian source and no СУМ-11 is used anywhere.

## How it relates to the CNCF glossary

The CNCF Cloud Native Glossary has a Russian edition and no Ukrainian one. Five Ukrainian volunteers asked to
start it on 14 November ([cncf/glossary#3781](https://github.com/cncf/glossary/issues/3781)). The request is
still open, and their working branch does not exist yet.

**They translate; we bring evidence.** Their rules fit this well: at least two approvers must agree on every
term, and ten terms are enough to go live. Of our 24 terms, 17 have a CNCF entry, and 15 of those are marked
ready for translation. We would offer the team a table of those 15: the variants, counts, dictionary results
and our advice. We would not send them machine-written articles to review.

Once the team publishes a term, our page shows their choice first, even if we advised another, and links to
their entry. Two of the volunteers also work on the Kubernetes translation, so the same evidence can help there.

## What it reads

Everything is read when the page is built. The published page makes no outside requests.

- **Our data:** `data/vesum.db`, the ULIF tables in `data/sources.db`, and Правопис 2019 and СУМ-20 through the
  `sources` tools.
- **KubeDojo:** `src/content/docs/uk/` in `kube-dojo/kube-dojo.github.io` (CC BY-SA 4.0).
- **Kubernetes:** `content/uk/` in the public `kubernetes/website` repository (CC BY 4.0).
- **CNCF:** `content/en/` in the public `cncf/glossary` repository (CC BY 4.0). To notice when the Ukrainian
  edition starts: `https://api.github.com/repos/cncf/glossary/contents/content/uk`, which returns 404 today.

People write the definitions, reasons and patterns in one file, `terms.json`. `build.py` adds the forms, counts
and links. It fails if an example sentence is no longer on its page; I tested that with a changed sentence and
with a misspelled word, and both stopped the build.

## The smallest first version worth shipping

**Put these 24 terms on KubeDojo's existing Ukrainian glossary page**, `/uk/glossary/`, above the table that is
there now. That page already exists, is in the right place for engineers, and today lists only word pairs, with
no case forms, reasons or examples.

The first version is the prototype plus three things:

1. Two independent Ukrainian reviews (Gemini and Sol, because I am the author), covering every definition,
   reason and piece of advice.
2. The site's own design and navigation.
3. The existing KubeDojo glossary brought into line with the approved advice.

Left for later, only if people use the page: more terms, audio, exercises in the Practice Hub, and Text X-Ray
reading the same `terms.json` to mark inconsistent terms in a user's own text. I also left out links to the
Word Atlas. I checked 21 common cloud words, and only two have a live Atlas page today.

## How we will know users benefit

KubeDojo already uses GoatCounter, which counts visits without cookies. We would count three actions: opening
a term, copying a form, and finding nothing. We would not record what people type.

| Question | Measure | Success after three months |
| --- | --- | --- |
| Do people get what they came for? | Visits in which a form is copied or an example page is opened | At least one in four |
| Does it cover what they need? | Searches that find nothing | Fewer than one in five |
| Does it help people write? | Ten engineers write eight sentences, with and without the page | Fewer wrong forms with the page |
| Do translators use it? | Our 15 offered terms that the CNCF team discusses or adopts | At least 10 |
| Is our own site more consistent? | Share of the main variant on KubeDojo; «вузол» is at 54% today | At least 90% for approved terms |

The targets are my judgement, not based on earlier data. The last row costs nothing: rebuilding the page
measures it.

## Risks

- **We look like outsiders correcting volunteers.** Offer the evidence once, politely, and say that AI helped
  prepare it. If they decline, the page still serves our readers.
- **Our advice is wrong.** The weakest case is «сервісна сітка»: СУМ-20 gives «сітка» and «мережа» close
  meanings. Each piece of advice shows its reason, so readers can disagree with it.
- **Dictionaries lag behind technology.** VESUM and ULIF know «балансувальник» only as a person, so I left out
  its accusative form. On «фаєрвол», § 82 also gives -а to many technical objects, so translators may argue for
  «фаєрвола».
- **The СУМ-20 text comes from a copy** on slovnyk.me, not the official edition. The definitions we rely on
  should be checked against the official one before publication.
- **Counts can mislead.** They are pattern matches, so «служба» also counts operating-system services.
  They show habits, not correctness, and only for the variants we searched for.
- **Quoted sentences are not ours.** They are real, but some are clumsy translations. Reviewers should replace
  the weak ones.

## What the council must decide

| Decision | My recommendation |
| --- | --- |
| Where does it live? | KubeDojo's `/uk/glossary/`. Engineers are already there, and learn-ukrainian supplies the verified data. |
| Whose word is final? | The CNCF team's, once they publish a term. Until then, ours, clearly labelled as advice. |
| Do we contact the CNCF team, and who writes? | Yes, after our two reviews, with one comment on their issue. This is public contact in the project's name, so the operator should approve the text. |
| «Под» or Pod? | Ask the translators first. The Kubernetes guide keeps Pod in English; KubeDojo uses both. |
| Do we change KubeDojo's existing pages? | Yes, but separately and after approval. «Нода» alone appears 3,723 times. |
| Is «площина управління» our advice? | Yes. It pairs with «площина даних», and in СУМ-20 «панель управління» is a physical panel. It goes against the Kubernetes site, so it deserves a real discussion. |

## What I checked, and what I did not

- **Browser:** the page works offline at 360, 820 and 1,280 pixels, in light mode at all three and in dark
  mode on desktop. All 24 terms fit without sideways scrolling, and search and copying work.
- **Links:** all 57 links to example pages and CNCF entries opened.
- **Language:** VESUM has every word in our definitions, reasons and page text, except eight that the page
  itself names as gaps, errors or abbreviations (and the names of the dictionaries). ULIF also has them, apart from newer terms such as «застосунок» and «логування», some plural
  forms, and a few pronouns.
- **Not done:** no independent Ukrainian review, no test with real users, no screen-reader test and no contact
  with the CNCF team.

To rebuild the data, run `build.py --help` for the three folders it needs.
