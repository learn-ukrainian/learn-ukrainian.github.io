# Plan: Ukrainian cloud dictionary

Proposal: [saved here](../cloud-dictionary/proposal.md) (PR #14245). Approved to be built on 2026-12-23 and corrected that day for the new A1+ course.

**Result for A1+: no use.** Of the 24 terms, only «застосунок» is a word of the course (lesson 62). The dictionary is for
engineers who already read Ukrainian. It belongs to KubeDojo and should not appear in A1+.

**Recommendation: put the 24 finished terms on KubeDojo's existing Ukrainian glossary page, and correct the
old table in the same PR.** Do this before adding terms or contacting the CNCF team.

## 1. What the user gets

A Ukrainian engineer opens `/uk/glossary/` on KubeDojo and types "node", «вузлами» or even «ноди». They see:

- the term with its stress, **ву́зол**, and a one-sentence definition: «Один комп’ютер у кластері, фізичний або
  віртуальний.»
- the label **«Сайти розходяться в термінах»** when KubeDojo and Kubernetes prefer different words
- why we advise this word
- all case forms, each copied with one tap and without the stress mark
- real sentences, each linked to its page

The page is in Ukrainian, with the English term beside each entry.

## 2. Smallest first version

- The 24 terms from the proposal, after one edit and one independent review.
- Search, case forms, copying, reasons, examples and a filter for disputed terms.
- The old table corrected. Today it says «Нода / Вузол», «відкат» and «оркестрація», while the new entries
  advise «вузол», «відкочування» and «оркестрування». It also says «Под», which the proposal leaves open.

**Later:** more terms; sending evidence to the CNCF team; replacing words on other KubeDojo pages («нода»
appears 3,723 times, and accepted pages are frozen); exercises; audio; links to the Word Atlas.

## 3. Data it reads

| Data | Where | When |
| --- | --- | --- |
| Definitions, reasons and variants | [`terms.json`](../cloud-dictionary/terms.json) from the proposal | When the data file is built |
| Word forms and stress | `data/vesum.db` and ULIF in `data/sources.db`, in learn-ukrainian | When the data file is built |
| Our own usage | KubeDojo, `src/content/docs/uk/` | When the data file is built |
| Kubernetes usage | Public `kubernetes/website`, `content/uk/` (CC BY 4.0) | When the data file is built |

The Kubernetes sentences are the one source that is not ours. They are short, credited and linked, and the
counts carry a date. If the council wants our own data only, drop them and lose the comparison between sites.
The published page makes no outside requests.

The dictionaries live in learn-ukrainian and the page in KubeDojo. So the builder stays in learn-ukrainian,
and KubeDojo receives one finished data file (about 66 KB in the prototype).

## 4. Work slices

| PR | Repository | Files | Builder | Reviewer |
| --- | --- | --- | --- | --- |
| 1. Terms and builder | learn-ukrainian | `registry/lexicon/cloud_terms.json`, `scripts/lexicon/build_cloud_terms.py`, `tests/test_build_cloud_terms.py` | Opus 5.6 for code; Astra edits the Ukrainian text | Neon |
| 2. The page | kube-dojo | `src/data/uk-terms.json`, `src/components/UkTerms.astro`, `src/scripts/uk-terms.ts`, `src/content/docs/uk/glossary.md` (becomes `.mdx`), `tests/uk-terms.test.ts` | Opus 5.6 | Neon |
| Later. CNCF evidence | none | A table of the 15 matching terms and one comment on cncf/glossary#3781 | Opus 5.6 | Neon, then the operator |

Renaming the page to `.mdx` must keep the address `/uk/glossary/`. PR 2 must also pass KubeDojo's checks that
compare Ukrainian and English pages.

## 5. Acceptance tests

**PR 1**
- The build stops on a word that VESUM lacks and that is not a listed gap, on a ULIF form missing from VESUM,
  and on an example that is no longer on its page. One test per case.
- Where neither dictionary has a word, no case table is produced.
- Running the builder twice on the same input gives the same file.

**PR 2**
- "node", "iac", «вузлами» and «ноди» each find the right term. Search compares text with a fixed list of
  forms; it never guesses.
- An unknown word shows a "not found" message in Ukrainian and a link that opens a prepared GitHub issue.
- Copying gives the form without its stress mark.
- A test fails if the old table and a new entry advise different words.
- The page works at 390 and 1,366 pixels wide, in light and dark mode and by keyboard.
- With JavaScript off, all terms are still readable.

There are no graded answers, and no model runs on the page.

## 6. Effort

| Work | Worker-hours | Pool |
| --- | ---: | --- |
| PR 1 | 3 | Claude b |
| Editing the Ukrainian text | 1 | Codex (Astra) |
| PR 2 | 3 | Claude b |
| Reviews | 1 to 2 | Gemini (Neon) |
| CNCF table, later | 1 | Claude b |

## 7. Dependencies, risks and decisions

- **Our advice may be wrong or unwelcome.** Each term shows its reason. Once the CNCF team publishes a term,
  theirs comes first.
- **The term for "control plane" changes to «площина керування».** The proposal had «площина управління», and the
  Kubernetes site prefers «панель управління». ULIF lists «керування» and «управління» as synonyms, so this is a choice
  of term, not the repair of an error. The entry says so and keeps the other variants searchable. It needs a new reason
  and new examples before PR 1. Astra edits it and Neon confirms it.
- **Definitions based on СУМ-20 use a mirror copy.** The reviewer checks them against the official edition.
- **Counts go out of date.** The page shows their date; rebuilding is a manual step at first.

**Operator decides:** permission to change the published glossary page; later, whether we contact the CNCF
team, and the exact text.

## 8. Points from the council reader

| Point | Settled |
| --- | --- |
| «площина управління» → «площина керування» | Accepted, as a choice of term; see section 7. |
| «Сайти розходяться» needs «в термінах» | Accepted. |
| One form of address | «Ви» wherever the page speaks to the reader. |
| Build this idea first | Not followed. The real lines come first, because they improve A1. |

## 9. Slot

Third of the four. It belongs to the KubeDojo lane, so it can run beside the others when that lane has a free worker.
