# Three things we could build now (Opus 5.6, 2026-12-22)

**Build first: «Твоє ім’я на стіні Софії» (Your name on the wall of Saint Sophia).** You type your
name and see who scratched it into the cathedral's plaster up to 900 years ago. A working prototype is in
[`opus56-prototype/index.html`](opus56-prototype/index.html). Open the file in a browser; it needs
no server, only an internet connection.

| Rank | Idea | A reader sees | State today | My effort estimate |
| --- | --- | --- | --- | --- |
| 1 | Your name on the wall | Their own name, carved in Kyiv, with the photo and drawing | Prototype works | About a week to a public page |
| 2 | The first true line | A real sentence by Franko or Stus that they can already read | Measured on 3% of our literature | About two weeks to a page for A1 |
| 3 | The Ukrainian cloud dictionary | One agreed, sourced Ukrainian term for each cloud concept | Volunteer team formed in November | About a week for the first 50 terms |

## 1. Your name on the wall of Saint Sophia

**What a reader sees.** Type "John", "Olena" or «Марко». The page shows an inscription with that name:
the scholar's drawing, the photo of the wall, the original reading, the modern Ukrainian translation,
the date and the place in the cathedral. Marko's says: «Г(оспод)и помози рабоу своемоу Маркови
поѧщь[моу]», "Lord, help your servant Marko, who sings" (1175–1315).

Then comes the surprise: **Маркови → Маркові**. The ending on the wall is the dative ending that
our live lesson [A2, dative nouns](https://learn-ukrainian.github.io/a2/dative-nouns/) teaches today.

**Why it matters.** This is decolonization without an argument. Our own library says the ending
-ови/-еви is dominant in the Sophia graffiti, is still alive in Ukrainian, and gave way to -у/-ю in
Russian and Belarusian (*Історія української культури*, vol. 1, 2001, chunk `294b54e7_c0027`).
I tested the first part on the inscriptions. After "servant his", in records dated no later than 1325
whose ending is visible on the wall, **54 names take -ови/-еви and 30 take -у/-ю**. Readers can check
that with their own name.

It also gives people a reason to share the site. Nobody shares a grammar table; people share their name.

**What the prototype proves**

- The portal has grown since our snapshot: 4,563 records today, 4,157 in our copy.
- 937 records carry a name we can match, covering 113 modern names. Іван has 138, Анна 11, Борис 1.
- Some names have died out: Жизнобуд, Гостята, Войнята, Путько.
- I read 120 random name matches. All 120 pointed to a person named in the translation; in two of them the
  scholars themselves are unsure of the reading. I drew the sample before two last small fixes.
- The page stores only record numbers, dates and wall positions. Everything else loads live from the
  portal, whose drawings are marked CC BY-NC.

**Uses:** the Saint Sophia records, VESUM, ULIF, the A2 lesson, and the planned lesson «Стіни Софії
говорять» (#14189), which it would open.

**Effort and risk.** About a week with one author and one Ukrainian reviewer. The risks:

- *The portal is slow or down.* One of my test runs timed out. Ask the Gothenburg team for permission to cache.
- *A saint is taken for a visitor.* I removed the cases I found; a bare name can still be a saint's label.
- *Few women.* Only 31 records match a woman's name. Say so on the page, and show those women well.
- *Rights.* Our registry says this collection must not be redistributed without clearance. The live-loading
  design respects that; a cache would need the clearance.

**First step today.** Write to the portal team with the prototype and ask two things: may we cache, and
would they link to us? Meanwhile, a Ukrainian reviewer reads all 1,075 name matches.

**How we would know it worked.** In the first month: at least 1,000 names searched, one in five
visitors opens a second page on our site, and the portal or the cathedral museum links to it. We would need
a privacy-friendly counter first.

## 2. The first true line

**What a learner sees.** Each A1 lesson ends with one real sentence from Ukrainian literature in which
**the learner has already met every word**. No simplifying and no translation, just the author's name under it.
A page called "What can I read now?" grows with every lesson.

These are real, and every word is on the A1 list:

> «Я тут, я завжди тут, я все з тобою!» (Леся Українка, `8726aea5_c0000`)
>
> «Моє старе пальто, скажи про все.» (Василь Стус, `f763697a_c0000`)
>
> «Знайду дорогу до вас так само, як ви знайшли до мене.» (Іван Франко, `62fe6c44_c0225`)

**Why it matters.** Our North Star says learners come to read Stus in the original, and that the language is
"the cost of admission". Today that reward is years away. This moves the first payment to week one.

**Evidence.** I took the 2,043-entry A1 reference list already in our repository and searched 4,515 of our 145,820
literature passages, about 3%. Of 47,441 short sentences and verse lines, **772 use only words from that list**.
Franko alone has 51 and Shevchenko 26. Only a machine that knows every Ukrainian word form can find these, and we have one.

**Uses:** the literature corpus, VESUM, the A1 list, spare server time for the full search, and Neon or
Opus to choose the beautiful lines from the merely correct ones.

**Effort and risk.** About two weeks. The risks:

- *Known words are not known grammar.* The next filter must also check the endings taught so far.
- *Fragments.* Many of the 772 are dull or cut from a longer sentence. Expect to keep perhaps one in ten.
- *Russian passages.* One Shevchenko play in our corpus has Russian stage directions, so each line needs its own language check.
- *A1 lesson 1 is not accepted yet.* Start as a separate page, so it does not wait for that decision.

**First step today.** Run the search over the whole corpus on the second server, then have two models
pick the best 100 lines without seeing each other's choice.

**How we would know it worked.** Ten beginners who finished A1 lesson 10 read five lines unaided. At least
eight of them can say what four of the lines mean.

## 3. The Ukrainian cloud dictionary

**What a reader sees.** A Ukrainian engineer looks up "control plane" and finds one agreed term, a short
definition, the reason for the choice, and a link to a KubeDojo lesson that uses it. The same entry appears
in the CNCF Cloud Native Glossary, which engineers everywhere use.

**Why it matters.** That glossary has a Russian edition and **no Ukrainian one**. A Ukrainian team of
five volunteers asked to start one on 14 November
([cncf/glossary#3781](https://github.com/cncf/glossary/issues/3781)), and it is still open. The terms are
unsettled: our glossary calls the control plane «площина управління», while the Ukrainian
Kubernetes site calls it «панель управління».

**Uses:** both projects. KubeDojo has 562 Ukrainian pages that show terms in real sentences. Sources can
check each term for form, spelling and Russian calques.

**Effort and risk.** About a week for 50 terms. The main risk is arriving as a machine that floods volunteers
with text. We should offer evidence and let them decide. Whether they accept AI-assisted drafts must be asked first.

**First step today.** Build a table of the 50 most used terms: how KubeDojo, the Ukrainian Kubernetes site and
the dictionaries render each one, and where they disagree. Offer it on the issue once the operator agrees.

**How we would know it worked.** The volunteers adopt at least 30 of the 50 terms, and KubeDojo uses the
agreed list on every Ukrainian page.

## My recommendation

Build **Your name on the wall** now and open it to the public with the Saint Sophia lesson. The second idea
may teach more people more Ukrainian over a year, and it should come next. But this one is the thing only we would
make: a language course that also holds the cathedral's records and the dictionaries to explain them. It works
today, it asks nothing of a visitor except their name, and it answers the claim that Ukrainian is a recent
invention with a photograph of a wall in Kyiv, where eight centuries ago someone asked God to help
«Маркови», with an ending Ukrainians still use every day. A stranger who came for their own name leaves
having read a line of medieval Kyiv and learned a living Ukrainian ending. I know of no better first minute for this project.

## What I checked

- **Live sites:** the home pages and page lists of both sites; the eight published biographies in `llms.txt`.
- **Plans and issues:** all open issue titles in learn-ukrainian and KubeDojo, open pull requests in learn-ukrainian,
  the North Star, the corpus inventory, and issues #14189, #14211, #13931, #14207, #13448, #13834, #9128, #14078 and #14110.
- **Is it new?** I searched open and closed issues for each idea. None proposes a name search, lines chosen by
  a learner's known words, or a contribution to the CNCF glossary. The nearest are #14189 (a Sophia *lesson*),
  #9128 (sentences for gap-fill practice) and #14078 (an anthology of whole texts).
- **Dictionaries:** ULIF gives «Іва́нові» first in the dative of «Іван». VESUM confirms the 25 modern datives the page shows.
- **Not done:** no Ukrainian reviewer has read the prototype's text, and I did not test it with real users. The effort
  figures and targets are my judgement, not measurements.

To rebuild the name index:
`.venv/bin/python -I docs/research/ideas-2026-12-22/opus56-prototype/build_index.py /tmp/sophia.json`
(downloads the public records if the file is missing, about three minutes).
