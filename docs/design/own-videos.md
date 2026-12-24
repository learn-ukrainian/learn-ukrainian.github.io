# Our own videos

Proposal of 24 December 2026 for issue #14429. Pilot: «Стіни Софії говорять», 79 seconds, wide and upright.
Director and artist: GPT-6.3 Astra. Script, movement, sound, subtitles: Claude Opus 5.6. Check of facts and Ukrainian: Gemini 4 Neon.

**Recommendation:** make the next films for history and lives: one question per film, 60 to 90 seconds, text on the screen, no voice.
Find a speaker of our own before film 9: the A1 films need real voices, the others can wait.

| Part | What helps most | Why |
| --- | --- | --- |
| History | One object that asks a question: a wall, a letter, a map that moves | Place and order in time are easier to see than to read |
| Lives | One decision and what it cost, told through objects and places, no invented face | A film makes a stranger matter; the page gives the evidence |
| A1 | A word in a small scene of 20 to 40 s: hear it, a pause to answer, then see it | Only sound and movement add something to these pages |

**The first ten.** History: 1 the walls of Saint Sophia (what was the princess called?), 2 Orsha (how does an army cross a river unseen?), 3 Trypillia (how many houses on one evening?),
4 Konotop (why must the messenger wait?), 5 Chornobyl (who had been told already?). Lives: 6 Anna Yaroslavna (what remains of a queen?), 7 Roksolana (which name do we call her by?),
8 Skovoroda (what fits into a traveller's bag?). A1, with real voices: 9 сік, сир, суп (which one do you hear?), 10 a first meeting (what is your name?).
Saint Sophia came before Orsha because its pictures are stronger: light that writes a line, a bird that leaves the wall. Orsha needs a battle map, which its lesson already has.

## Time and cost of one film

**The next film, estimated:** one hour of model time for history or a life, 40 minutes for an A1 scene, no money without a hired speaker. The operator watches once: 5 minutes.

**The pilot, measured until the final film:** under two hours, first script included; no money beyond our subscriptions.

| Model | Time | Tokens read (from the cache) | Tokens written |
| --- | --- | --- | --- |
| GPT-6.3 Astra | 39 min | 17.4 M (16.9 M) | 66,000 |
| Claude Opus 5.6 | 1 h 50 min, waiting included | 24.0 M (23.4 M) | 163,000 |
| Gemini 4 Neon | 8 min | 1.5 M (1.4 M) | 55,000 |

Two rounds with Astra: 10 faults, then none. Gemini found 8: 6 fixed, 2 matters of taste kept. The worst was a bird drawn after the deed, although it is older. The builder found 5, among them letters in the wrong rows. The first review of the script found 4 weak places in it, all repaired.

## The voice: three honest ways

| Way | Cost | What it gives |
| --- | --- | --- |
| No voice | Nothing | Works without sound, ready now. Trains reading, not listening |
| A speaker of our own | No money; one to two hours of one person per film (our estimate) | A warm voice that belongs to us, and listening practice. The best way if somebody is willing |
| A hired speaker | Price lists: [1,800 to 3,200 UAH a minute](https://dyktory.in.ua/), [6,000 UAH a finished minute](https://mi100pro.com.ua/articles/commercial-proposal-2026/); ten films about 25,000 to 75,000 UAH | Even quality, fixed dates. Later changes cost again; the contract must allow free use on the web without an end date |

The scene file marks every line a speaker could read, so a voice needs no new drawings. No synthetic voice.

## Where they are released

1. **Our pages first.** The lesson shows a still picture with a play button. Nothing of the film is loaded before the click; then it comes from our own address, without a cookie or a request to anybody else.
   Upright phones get the upright file. Subtitles and a transcript stand beside it, and the lesson is complete without the film.
   Our host allows [1 GB for the site and about 100 GB a month](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits): room for ten films and about 6,000 full views a month.
2. **Our own YouTube channel second**, for people who do not know us: the wide film and the upright one as a Short, both with a link to the lesson. We never embed it, because YouTube collects data about viewers.

**Only the operator can** open the channel, keep its password and [confirm a phone number](https://support.google.com/youtube/answer/9890437), which our own cover pictures need; say whether the films are made for children;
publish the first ones; choose the voice and sign with a hired speaker. We prepare files, covers, titles, descriptions and subtitles.

## What we built on

- **Short, one idea.** In 6.9 million viewings of course films, [short ones held people best](https://up.csail.mit.edu/other-pubs/las2014-pguo-engagement.pdf). Those were lectures, so it is a hint.
- **A question first.** Questions asked before a teaching film [improved memory of what they asked about](https://www.sciencedirect.com/science/article/pii/S2211368116301103).
- **Nothing that does not help, and light on what matters.** Leaving out extras improved learning in 18 of 19 tests, pointing in 26 of 28 ([Mayer](https://www.unh.edu/teaching-learning-resource-hub/sites/default/files/media/2023-06/itow-research-based-principles-for-designing-multimedia-instruction-mayer.pdf)).
- **Subtitles in Ukrainian.** They helped vocabulary more than translated ones, though [only five studies compared them](https://www.mdpi.com/2079-8954/10/5/133).

**The next film needs one new folder** in `site/scripts/videos/`: `film.json` (scenes, movement, text, sound), `text.css` (where the text stands), drawings, free recordings with their licences. `render.mjs` makes both films, subtitles, transcript and stills.
It refuses text that is not in the lesson word for word, goes too fast (0.8 s plus a second for 12 characters, at least 2.5 s) or leaves the frame. Films are not committed.
