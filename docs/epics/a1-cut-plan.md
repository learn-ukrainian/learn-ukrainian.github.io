---
lifecycle: superseded
superseded_by: plans/a1-plan-v4.md
---
# A1 cut plan: the earlier A1 course, cut into lessons and fixed

> **Superseded by:** [plans/a1-plan-v4.md](../../plans/a1-plan-v4.md)
>
> **Replaced on 2026-12-15 (`dec-022`).** [`plans/a1-plan-v4.md`](../../plans/a1-plan-v4.md) (draft 4.1, 65 lessons provisional) and [`plans/general-plan-v4.md`](../../plans/general-plan-v4.md) (draft 4) replace this cut plan (`dec-021`) as the plans in force. The published A1 course (`/a1-v1/`) stays published and unchanged, and building lessons under the new plan has not started. Every current writing, review and safety rule stays in force until its change is separately approved (`plans/general-plan-v4.md` §7 proposes trial rule changes; it does not enact them). The text and appendices below stay intact as the dated 2026-12-07 record.

> Decision record (superseded 2026-12-15 by `dec-022`): A1-PHASED-1207 (2026-12-07) adopts this plan phase by phase with the recommended defaults D1-D6; phase 1 is reviewed before phase 2. Committed verbatim from the staged plan (sha256 `675fb61aeedc4ba0aabe81be7e74f770bc9b6ea6a824889b71fc7ce5622e1a7d`) except one path in section 6, replaced with plain words. The appendices are frozen audit evidence. Rules: [`fresh-build-requirements.md`](fresh-build-requirements.md) (A1 adapt mode), decision `dec-021` (superseded by `dec-022`) in [`../decisions/decisions.yaml`](../decisions/decisions.yaml).

Decision page for the owner. Prepared by turn-a1-23 (2026-12-07) from two independent audits of all 55 old A1 modules (`curriculum/l2-uk-en/a1-v1/`, main 1b67b54ad2), each Ukrainian claim checked with the Sources dictionaries, plus a pilot of module 1 (section 6).

## 1. In plain words

**What the learner gets.** The same A1 course, in the same order and the same eight parts (sounds and first contact, my world, actions, time and nature, places, food and shopping, communication, past and future), but as **130 short lessons instead of 55 long pages**. Each lesson has one job the learner can do at the end ("say hi and ask how someone is", "read your first word", "ask what it costs", "give the dispatcher your location"), takes about 45 minutes with its workbook, and keeps the four tabs (Урок, Словник, Вправи, Ресурси).

**What stays.** The old course's explanations, examples, dialogues and most of its activities: the audits name, line by line, what each lesson takes from the old module. Nothing is generated from scratch, and the October 2026 answer-key repairs are kept.

**What changes.**
1. **Pace.** Old module 1 teaches the whole alphabet, stress, euphony and a first conversation on one page. The cut teaches letters three at a time, and the learner only reads words made of letters already taught; greetings come first by ear, with audio.
2. **Every lesson teaches before it tests.** Many old pages score a form before showing it. The cut opens on audible Ukrainian, shows a short model, guides practice, then asks the learner to speak and write their own line. In modules 28-55 today there is no embedded audio, no dedicated listening, speaking or writing activity, and not one stress mark.
3. **Order fixes.** Things the old course used before teaching them are moved: noun plurals before plural adjectives, clock minutes before the review that tests them, age in the numbers lesson, and A2 grammar (purpose clauses, indirect questions, third-person commands) out of A1.
4. **Checkpoints become real review.** The seven checkpoints and the finale stop introducing new words and grammar.
5. **142 fixes with evidence:** 87 teaching problems, 25 Ukrainian language errors (wrong stress such as подру́га for по́друга, a Latin letter inside a Cyrillic word, a false "error" for feminine собака), 17 wrong or ambiguous answer keys, and 13 fact or credit problems (an incomplete emergency-call model, a shop total that does not add up: 2 × 35 + 40 is 110, not 75; an uncredited real bus number; an unsupported tipping rule).
6. **Credits.** Every public source is credited where it is used (Ukrainian Lessons / Anna Ohoiko audio first).

**What you decide** is in section 2. My recommendation: approve the cut map, and build the lessons through the existing lesson engine in a new "adapt" mode (old module as labelled input), not by one-off edits.

## 2. Decisions for the owner

| # | Decision | Recommendation | Why |
| --- | --- | --- | --- |
| D1 | Approve the cut map (section 5): 55 modules into 130 lessons, eight parts, reorders listed | Approve, phase by phase, starting with A1.1 | Every split follows one job per lesson; the alternative (keeping 55 long pages) keeps the overload the audits document. |
| D2 | How lessons are produced | **Adapt mode in the existing engine:** the old module blocks named in the cut map are the writer's labelled input; the writer adapts and fixes them; the engine's checks and reviews run unchanged; nothing is written by hand | Reuses the renderer, checks and reviews already built and keeps every fix traceable to old file:line. One-off LLM editing (how the pilot was made, for speed) has no provenance gates and cannot scale to 130 lessons safely. Generating from new plans is what the owner rejected. |
| D3 | Rules that this direction reverses | Record the owner's decision, then revise: DEC-397F-A1CLEAN (A1 starts clean, 2026-11-30), requirements R-10 "create, never upgrade", R-11 "no old builds as input", R-12 "no hand edits" (kept: edits happen in the adapt step, not by hand), the writer contract's "exactly four inputs", and issue #10171 (excludes A1-v1 from author inputs). The 2026-10-16 import design (`docs/epics/fresh-build-a1-v1-import.md`) already lists the sentences to change | These rules would otherwise block every adapted lesson in review. The import design's blind A/B gate is dropped: the owner has already chosen the old course as the base. |
| D4 | Fresh-build A1 plans and module branches (introduction-to-ukrainian v26/v27, module 2 wave) | Retire for A1; keep them as reference only | Their content is superseded by the cut; the verified history facts move to the optional story page (section 7). |
| D5 | Audio for every model | Use credited Ukrainian Lessons clips where they match; where none matches, a new audio source (human recordings or TTS) is an owner decision before those lessons build | The cut makes audio the first step of every lesson; A1.5-A1.8 have none today. |
| D6 | Lesson count | Accept 130 as an upper bound; merge lessons in review where two jobs prove small | The 2026-09 "preserve and expand" edition was rejected for padding (#10102). The guard here: new material in a lesson is practice (listening, speaking, writing), never more prose. |

## 3. What is reused from the fresh build, and what is not

Reused as built: the lesson page renderer (`scripts/generate_mdx` plus the fresh lesson layout: four tabs, prev/next, module page); the activity components and their YAML format (every old activity type already renders on the published /a1-v1/ pages); the A1 chrome toggle (#13760) and audio credits (#13759) now in progress; the word store's per-form stress (R-22), which adds the missing stress marks; Atlas word links; the checks for Ukrainian forms (VESUM), stress, Russianisms, immersion band, answer keys, rendered page and hashed manifest (the decodable-print check covers letter-choice options only today and must be extended to the whole page for A1.1, as the import design notes); Contract 2 lesson review, the teacher review against Ukrainian Lessons (check 7) and the fresh-learner test (check 8); locked evidence packs as the place for audio models and citations.

Not reused: the from-scratch writer call and plan-shaped prompts; Contract 1 plan-review cycles (replaced by one review of the cut map per phase); the v26/v27 module 1-2 plans and the `about` lesson kind for lesson 1.

To build: the adapt mode itself (selection of old blocks by the cut map, lineage per block: kept / adapted / replaced / new, and the input hash in the lesson manifest), and the page-wide decodable-print check, as the import design describes. This is engine work for one implementation child plus a cross-family design review before it starts.

## 4. Review path per lesson

1. Adapt: one writer turns the named old blocks into the lesson and applies that lesson's fixes from section 5.
2. Automatic checks (forms, stress, Russianisms, decodable print, immersion band, answer keys, render).
3. Review of record outside the writer's model family, with the Sources tools: Ukrainian language, pedagogy against the rubric (OHO rows, Ukrainian Lessons practices, the State Standard floor), answer keys, credits; facts checked against sources.
4. Teacher review against the closest Ukrainian Lessons episode, and the fresh-learner test.
5. Owner reads each phase as a preview before it is published; after publishing, the LU QA sweep.

## 5. The cut map (all 55 modules, in A1 order)

Totals: 130 lessons; 142 defects (pedagogy 87, language 25, activity key 17, fact 13), counting the pilot's 12 for module 1 in place of audit-a's sketch and the one lesson module 2 gains (section 6). Defect detail with old file:line and evidence: module 1 in `pilot-milestone1.md`, modules 2-55 in appendices A and B. Reorders across modules (all inside A1): L13.1 (noun plurals) runs right after P8 and before P9; L29.1 runs before L28.1; L28.3 runs after L34.2; L39.1 (prices) runs before L38.2; L50.3 runs before P51; P1 to P3 share the 33 letters three at a time and P4 takes stress and melody.

| Pos | Old module (words, activities) | Lessons | Defects (ped / lang / key / fact) |
| --- | --- | --- | --- |
| | **A1.1** | | |
| P1 | sounds-letters-and-hello (2249, 10) | L1.1 Say hi and ask how someone is; L1.2 Read your first word (А, М, О); L1.3 Read a word one syllable at a time (Т, К, Л); L1.4 Read the cat and the whale (И, І, П); L1.5 Greet someone and give your name; L1.6 Meet someone and read a few words | 9 / 1 / 1 / 1 (pilot, section 6) |
| P2 | reading-ukrainian (1547, 10) | L2.1 Read with У, Р, В (moved from module 1 by the pilot); L2.2 Read with Е, Н, С; L2.3 Read with Д, Б, З; L2.4 Hear Г, Ґ, Х; L2.5 Read with Ф, Ц, Ж; L2.6 Read with Ч, Ш, Щ; L2.7 Read Й, Я, Ю in words; L2.8 Hear the beats and read the word | 2 / 1 / 0 / 0 |
| P3 | special-signs (1432, 11) | L3.1 Read Є and Ї; L3.2 Read a soft ending with Ь; L3.3 Read and write an apostrophe | 2 / 0 / 0 / 0 |
| P4 | stress-and-melody (1591, 11) | L4.1 Hear the strong syllable; L4.2 Say it or ask it; L4.3 Hear the shape of an exchange | 1 / 0 / 1 / 1 |
| P5 | who-am-i (1853, 10) | L5.1 Exchange names; L5.2 Introduce someone; L5.3 Say what you do; L5.4 Say where you are from | 1 / 2 / 1 / 0 |
| P6 | my-family (1735, 10) | L6.1 Name people in a family photo; L6.2 Say whose family member it is; L6.3 Ask who is in the family | 2 / 1 / 0 / 1 |
| P7 | checkpoint-first-contact (1869, 9) | L7.1 Read a first-contact card; L7.2 Meet someone new | 2 / 1 / 0 / 0 |
| | **A1.2** | | |
| P8 | things-have-gender (2344, 11) | L8.1 Label things around you; L8.2 Say what is yours | 1 / 2 / 1 / 0 |
| P9 | what-is-it-like (1580, 10) | L9.1 Describe one thing; L9.2 Describe a group of things | 3 / 0 / 0 / 0 |
| P10 | colors (1920, 10) | L10.1 Ask about a familiar object’s color; L10.2 Tell two blues apart; L10.3 Describe someone by one visible feature | 2 / 0 / 0 / 1 |
| P11 | how-many (1898, 10) | L11.1 Count objects from zero to ten; L11.2 Hear and write a number; L11.3 Ask what it costs; L11.4 Ask and say an age | 2 / 0 / 0 / 1 |
| P12 | this-and-that (1581, 8) | L12.1 Point to this object; L12.2 Choose this one or that one | 2 / 0 / 0 / 0 |
| P13 | many-things (1592, 7) | L13.1 Name one thing or several; L13.2 Describe groups you can point to | 2 / 0 / 0 / 0 |
| P14 | checkpoint-my-world (1857, 8) | L14.1 Describe your desk or room; L14.2 Choose something and ask its price | 2 / 0 / 0 / 0 |
| | **A1.3** | | |
| P15 | what-i-like (1347, 4) | L15.1 Say which activity you enjoy; L15.2 React to a book, film or song | 1 / 1 / 0 / 0 |
| P16 | verbs-group-one (1337, 4) | L16.1 Say what I do and what you do; L16.2 Say what we and they do; L16.3 Use a familiar writing verb | 2 / 0 / 0 / 0 |
| P17 | verbs-group-two (1489, 4) | L17.1 Ask if someone speaks Ukrainian; L17.2 Say what people do | 2 / 0 / 0 / 0 |
| P18 | i-want-i-can (1707, 4) | L18.1 Say what you want to do; L18.2 Say whether you can go; L18.3 Give a reason you cannot go | 2 / 0 / 0 / 0 |
| P19 | questions (1516, 4) | L19.1 Ask for one piece of information; L19.2 Ask yes/no and answer no; L19.3 Say nobody, nothing or never | 2 / 0 / 0 / 0 |
| P20 | my-morning (1095, 4) | L20.1 Say what you do to get ready; L20.2 Tell your morning in order | 2 / 1 / 0 / 0 |
| P21 | checkpoint-actions (1795, 4) | L21.1 Ask what people do; L21.2 Arrange an activity around your routine | 2 / 0 / 0 / 0 |
| | **A1.4** | | |
| P22 | what-time (1636, 4) | L22.1 Read the hour on a clock; L22.2 Say when something starts; L22.3 Understand minutes and half hours | 2 / 0 / 0 / 0 |
| P23 | days-and-months (1621, 3) | L23.1 Make a plan for a day; L23.2 Say which month or season; L23.3 Give a birthday date | 2 / 0 / 0 / 1 |
| P24 | weather (1217, 3) | L24.1 Describe the weather now; L24.2 Say what the weather will be like | 2 / 0 / 0 / 0 |
| P25 | my-day (1468, 4) | L25.1 Describe a typical day; L25.2 Give the time span of a routine | 2 / 0 / 0 / 0 |
| P26 | free-time (1881, 3) | L26.1 Say what you do for fun; L26.2 Say how often; L26.3 Invite someone for the weekend | 1 / 0 / 1 / 0 |
| P27 | checkpoint-time-nature (1830, 3) | L27.1 Read and report a weekly plan; L27.2 Agree on an outdoor or indoor plan | 2 / 0 / 0 / 0 |
| | **A1.5** | | |
| P28 | euphony (1790, 8) | L28.1 Say where you live smoothly; L28.2 Join two people or things; L28.3 Say where you came from smoothly | 1 / 1 / 1 / 0 |
| P29 | where-is-it (1512, 8) | L29.1 Where is everyone?; L29.2 Give a city and street | 1 / 0 / 0 / 0 |
| P30 | my-city (1383, 8) | L30.1 Show someone your neighborhood | 1 / 0 / 0 / 0 |
| P31 | where-to (1407, 8) | L31.1 Say where you’re going; L31.2 Going on foot or by transport | 1 / 0 / 1 / 0 |
| P32 | transport (1300, 8) | L32.1 Say how you get there; L32.2 Buy a train ticket | 1 / 0 / 1 / 1 |
| P33 | around-the-city (1463, 12) | L33.1 Ask for and follow directions | 1 / 0 / 1 / 0 |
| P34 | where-from (1811, 10) | L34.1 Where are you from?; L34.2 Where are you coming from? | 1 / 0 / 1 / 0 |
| P35 | checkpoint-places (2368, 10) | L35.1 Give someone a city route | 1 / 1 / 0 / 0 |
| | **A1.6** | | |
| P36 | food-and-drink (2568, 10) | L36.1 Say what’s for breakfast; L36.2 Choose a drink with or without something | 1 / 0 / 1 / 1 |
| P37 | i-eat-i-drink (2150, 10) | L37.1 Say what people eat and drink; L37.2 Change the food word when needed | 1 / 1 / 0 / 0 |
| P38 | at-the-cafe (1904, 10) | L38.1 Order at the counter; L38.2 Ask for the bill and pay | 1 / 1 / 0 / 1 |
| P39 | shopping (1734, 10) | L39.1 Ask and recognize the price; L39.2 Buy a stated quantity | 1 / 0 / 0 / 1 |
| P40 | people-around-me (1735, 10) | L40.1 Name a person you see or know; L40.2 Refer back to someone | 1 / 1 / 0 / 0 |
| P41 | checkpoint-food-shopping (1859, 10) | L41.1 Shop, then order lunch | 1 / 1 / 1 / 0 |
| | **A1.7** | | |
| P42 | hey-friend (1869, 10) | L42.1 Greet a friend by name; L42.2 Address someone politely | 1 / 0 / 0 / 0 |
| P43 | please-do-this (1679, 10) | L43.1 Make a polite request; L43.2 Ask a friend to do something | 1 / 1 / 0 / 0 |
| P44 | linking-ideas (2282, 10) | L44.1 Add something or offer a choice; L44.2 Say what’s different; L44.3 Give a reason | 1 / 1 / 1 / 0 |
| P45 | when-and-where (1830, 10) | L45.1 Confirm where or when | 1 / 1 / 1 / 0 |
| P46 | holidays (1625, 10) | L46.1 Write a holiday greeting; L46.2 Say what your family does on a holiday | 1 / 1 / 1 / 1 |
| P47 | checkpoint-communication (1533, 10) | L47.1 Ask for help preparing a greeting | 2 / 0 / 0 / 0 |
| | **A1.8** | | |
| P48 | what-happened (1865, 10) | L48.1 Say what you did yesterday; L48.2 Say where you were | 1 / 1 / 0 / 0 |
| P49 | yesterday (2446, 10) | L49.1 Tell the order of your day | 1 / 0 / 0 / 0 |
| P50 | what-will-happen (1953, 10) | L50.1 Say where you’ll be; L50.2 Say what you’ll do; L50.3 Say what you’ll finish or be able to do | 1 / 1 / 0 / 0 |
| P51 | my-plans (1916, 10) | L51.1 Say when you’ll do it; L51.2 Arrange a time together | 1 / 1 / 1 / 0 |
| P52 | my-story (1999, 10) | L52.1 Tell your story in three time frames | 1 / 0 / 0 / 0 |
| P53 | health (2077, 10) | L53.1 Say what hurts; L53.2 Ask for help at a clinic or pharmacy | 2 / 1 / 0 / 0 |
| P54 | emergencies (2164, 10) | L54.1 Ask a bystander to call; L54.2 Give the dispatcher the incident and location; L54.3 Report a missing passport | 1 / 1 / 1 / 1 |
| P55 | a1-finale (2112, 10) | L55.1 Run an errand in Ukrainian; L55.2 Tell someone about your day and tomorrow | 1 / 0 / 0 / 1 |

## 6. Pilot: module 1 cut into lessons (#13761)

The pilot writer (gpt-6.2-sol) cut old module 1 itself and replaces audit-a's P1 sketch. Its map (milestone 1, `pilot-milestone1.md` sha256 652157b9...):

1. Say hi and ask how someone is: greetings by ear with audio, a worked reply, own-voice variant; no letters yet.
2. Read your first word: А, М, О.
3. Read a word one syllable at a time: Т, К, Л (the old eye, dad and milk examples).
4. Read the cat and the whale: И, І, П (decodable кіт / кит contrast).
5. Greet someone and give your name: time-of-day greetings, the name exchange, own-name recording; no new letters.
6. Meet someone and read a few words: review and role play; nothing new.

Driver reconciliation: the pilot teaches 9 letters in module 1 and leaves У, Р, В to module 2, so module 2 gains one lesson ("Read with У, Р, В") before audit-a's six letter lessons; Є, Ї, Ь and the apostrophe stay in module 3. Letters per lesson stay at three or fewer and the total stays 33.

Defects found in module 1 (12, with old file:line and Sources receipts S1-S8 in `pilot-milestone1.md`): orientation before the first word (D1); the whole alphabet on one page (D2); the first word analysed through six untaught letters (D3); a printed exchange with no audio model or own reply (D4); register switches and a three-turn name exchange (D5); sound counts and definitions as the task (D6); a broad unstressed-О claim from one word (D7); inconsistent stress marks and ambiguous name stress (D8); guessable options and an untaught farewell reply (D9); Ukrainian Lessons models listed away from where they are used, without author (D10); out-of-scope examples (D11); spelling and euphony rules competing with first sounds (D12).

Preview (ready): the pilot preview, kept outside the repository (README.txt says how to open it; SHA256SUMS digest eca7d366...; headless Chromium proof: 7 routes HTTP 200, 24 tabs, 43 playback checks, 0 console errors). Branch `codex/a1-23-pilot` head d4993c5a, no PR. Six lessons, 24 activities, 83 distinct Ukrainian strings, all forms and stresses resolved. Review of record outside the writer's family with the Sources tools: round 1 native Opus 5.5 REQUEST_CHANGES (4 findings fixed), round 2 AGY Gemini Neon REQUEST_CHANGES (2 fixed), round 3 AGY Gemini Neon APPROVE at the pushed head.

The driver read every page and tab (notes: `pilot-reading-notes.md`). It teaches Ukrainian from the first screen, with credited audio, three letters per letter lesson and a real review lesson. Known defects, none in the language: the site shell shows a "Learner Path" box that talks about the course and labels lessons "Module 01..06"; the letter table is cut off on a phone; the speaking tasks rely on the learner's own recorder; lesson 5's name dialogue is one-sided. Publishing on /a1/ needs decisions D2/D3: the canonical lesson paths are generator-owned, so the pilot lives in `curriculum/l2-uk-en/a1-cut/` with rendered snapshots.

## 7. Optional reading: the story of the Ukrainian language

Pending (#13762).

## 8. Evidence and how far to trust it

- Audits: a1-23-audit-a (positions 1-27) and a1-23-audit-b (28-55), gpt-6.2-sol, read-only, Sources MCP: 968 and 3,289 Sources calls; 5,880 and 5,250 module-form checks. Their unresolved items (VERIFY) are listed at the end of each appendix: mostly CEFR-index gaps (names, function words) and a few stress readings for names.
- Driver spot check (claude-opus-5-5, outside the audits' model family): 16 of the 24 language claims re-run with the Sources tools; 15 confirmed, 1 rejected (audit-b's stress Катя́ for the name: the dictionary headword катя́ is an interjection, a homonym; the name stays VERIFY). Table in section C.
- Not yet checked: the pedagogy findings are judgements against the cited rubric rows, not tool facts; each lesson's review of record re-judges them. Audio availability per lesson is not yet inventoried (D5).

## Appendix A: audit detail, positions 1-27 (verbatim from a1-23-audit-a.result)

#### P1 sounds-letters-and-hello -> 5 lessons

Lessons:

- L1.1 “Say hello and goodbye” — job: greet and close a short exchange by ear. From `module.md:52–58,217–229,235–265`, `act-5` items 1–2 and 5, and `act-9` items 1–2 and 5–6. New: a four-turn audio model, listen-and-choose, guided turns, and an own-voice reply. Keep the undecodable script off the learner screen at this point.
- L1.2 “Hear and write А, М, О” — job: connect the three sounds with their printed and handwritten forms. From `module.md:17–26,105–113,130–136`, `act-3` items 1, 17, 19, and `act-8` items 1, 2, 4. New: hear, identify, write, and say each letter. Use the existing mother and eye examples only once their letters are available, with the eye example carried into L1.4.
- L1.3 “Read with Т, І, И” — job: distinguish І and И and blend them with familiar consonants. From `module.md:66–75,77–88,134–139,304–305` and `act-3` items 11, 12, 23. New: replace undecodable clip examples with sound-only presentation or decodable print, then add a two-way listening contrast and handwriting.
- L1.4 “Build a word with К, Л, У” — job: blend syllables into a familiar printed word. From `module.md:105–126`, `act-2` items 3–4, `act-3` items 15, 16, 24, and `act-10` item 2. New: a worked blend, vowel taps, and hear-to-write practice using the letters taught so far.
- L1.5 “Read your first greeting with П, Р, В” — job: decode the greeting already heard in L1.1. From `module.md:52–75,136–137,175–181`, `act-3` items 3, 20, 21, `act-4` item 5, and `act-9` item 1. New: decode only after teaching the three letters, then write the greeting and use it in the already-modelled exchange.

Prerequisites / reorder: Carry the name exchange at `module.md:267–283` into P5. P2 takes the next 18 letters, P3 takes Є, Ї, Ь and teaches the apostrophe, and P4 takes the stress and melody material. Check the final print inventory across prompts, options, feedback, captions, and vocabulary cards as well as the lesson body.

#### P2 reading-ukrainian -> 7 lessons

Lessons:

- L2.1 “Read with Е, Н, С” — job: blend these letters into a short word. From `module.md:55–68,76–89`, `act-2` items 1–4, and P1 `act-3` items 7, 18, 22. New: decodable substitutions and hear, point, write, say.
- L2.2 “Read with Д, Б, З” — job: decode three new consonants in familiar vowel frames. From `module.md:125–142`, `act-3` item 1 as a worked review, and P1 `act-3` items 2, 6, 10. New: a short copying and dictation sequence with taught letters.
- L2.3 “Hear Г, Ґ, Х” — job: distinguish the three sounds and match each to print. From the reading routine at `module.md:129–138` and P1 `act-3` items 4, 5, 26. New: a credited sound contrast, with the clip word held when it contains untaught letters.
- L2.4 “Read with Ф, Ц, Ж” — job: read and write three words built from taught letters. From `module.md:129–145` and P1 `act-3` items 9, 25, 27. New: decodable word cards, a worked blend, and sound-to-letter practice.
- L2.5 “Read with Ч, Ш, Щ” — job: hear and read the three sibilant patterns in prepared words. From `module.md:125–142` and P1 `act-3` items 28–30. New: model the Щ sound sequence by ear and practise it in a short decodable word.
- L2.6 “Read Й, Я, Ю in words” — job: read the model words according to letter position. From `module.md:91–120`, `act-2` item 5, `act-3` item 5, and P1 `act-3` items 14, 32, 33. New: two-position listening and copying. Carry Є and Ї to P3.
- L2.7 “Hear the beats and read the word” — job: count vowel beats and blend a printed word. From `module.md:33–74,125–162,208–248`, `act-1` items 2–5, `act-3` items 1–6, `act-4` items 1–2, and W1–W2 selected decodable words. New: hear, tap, mark, blend, write. Use two prepared joined-sound examples before the final mixed check.

Kept: Vowel-beat routine, familiar model words, and the accurate word-specific keys. | Improved: Add a worked item, independent listening, handwriting, and source credit at the hand-under-chin cue and each clip. | Dropped: Full-alphabet preview, definition quiz, and P3 spellings in this module’s scored checks.

Prerequisites / reorder: P1’s 12 letters first. Move `день`, `Львів`, `Київ`, and apostrophe examples to P3 wherever they appear in P2 print or feedback. Preserve line-break recognition at A1, with sign-specific examples after P3 instruction.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P2-D1 | pedagogy | `reading-ukrainian/module.md:44`, `reading-ukrainian/activities.yaml:9` | The first syllable set requires ь, я, and ї before the cut sequence teaches those letters. | OHO 1, 7 | Filter examples, options and feedback against each lesson’s prior letter inventory. |
| P2-D2 | language | `reading-ukrainian/module.md:170`, `reading-ukrainian/module.md:193` | The joined-sound advice reads as a rule for every written дж and дз. | `search_text` підземний підживити звуки → OHO A1 workbook p. 23 gives the two-sound boundary examples. | Teach the sound in the named examples and qualify the generalization in one sentence. |
| P2-D3 | pedagogy | `reading-ukrainian/module.md:208`, `reading-ukrainian/activities.yaml:155` | Notebook matching can be completed in print alone, and the final check mostly asks learners to explain rules. | OHO 3, 5, 7 and Standard §1.3.1.1 | Supply an actual handwritten model, then have the learner hear, read, and write a known word. |

#### P3 special-signs -> 3 lessons

Lessons:

- L3.1 “Read Є and Ї” — job: recognise the two letters and read their model words. From `module.md:38–54`, `act-1` item 3, P2 `act-2` item 6 and `act-4` item 3, and P1 `act-3` items 8 and 13. New: four-mode practice and an audio-first position contrast for Є.
- L3.2 “Read a soft ending with Ь” — job: stop on the softened consonant. From `module.md:71–101,174–191`, `act-2` items 1–3, `act-3` item 2, and W7 item 2. New: audio minimal contrast, a handwritten model, and a short hear-and-write task.
- L3.3 “Read and write an apostrophe” — job: hear the separation and write it in prepared words. From `module.md:55–67,105–170,174–191`, `act-1` items 1–2, `act-3` items 1 and 3–4, `act-4` items 1 and 3, and W5 items 1–3 and 5. New: a worked no-sign comparison and a short mixed listen/write recap of the two signs.

Kept: **Use the current version as the base.** The current positional table, the grouped soft-ending matches, and the October spelling and explanation repairs are stronger than the pre-upgrade snapshot. | Improved: Use the old snapshot’s line-end models selectively under Правопис §63, after the signs have been taught. Put §§7, 26, and 138 beside the relevant current examples. | Dropped: The snapshot’s suggestive “hear й, consider an apostrophe” shortcut and required vocabulary about naming the signs.

Prerequisites / reorder: P2’s last lesson supplies Й, Я and Ю. Teach Ь before any print with both signs. The apostrophe is a spelling sign and does not add to the letter count.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P3-D1 | pedagogy | `special-signs/module.md:38`, `special-signs/activities.yaml:8` | The first drill asks learners to explain apostrophe and softness before they have practised either independently. | OHO 3, 4, 7; `query_pravopys` 7, 26, 138 → separate spelling rules. | Move the two contrast questions after both models. Play the contrast before asking for a spelling. |
| P3-D2 | pedagogy | `special-signs/activities.yaml:80`, `special-signs/activities.yaml:149`, `special-signs/module.md:189` | The spelling task requires parsing untaught sentences, then depends on a tutor for pronunciation feedback. | OHO 3, 14, 15 and Standard §1.1.1 | Use prepared short words or taught frames, a playable model, and a written repair before the learner reads aloud. |

#### P4 stress-and-melody -> 3 lessons

Lessons:

- L4.1 “Hear the strong syllable” — job: locate stress in a familiar word and reproduce it. From `module.md:32–83,236–251`, `act-1` items 1–4, `act-3` items 1–2, and W3. New: audio before print, a short stress dictation, and a worked castle/lock contrast.
- L4.2 “Say it or ask it” — job: distinguish a statement from a yes/no question with the same words. From `module.md:95–109,121–127,198–218` and `act-2` items 1–4. New: hear and identify the contour, rehearse the pair, then say both versions with a familiar noun.
- L4.3 “Hear the shape of an exchange” — job: use and recognise the model contours in a short exchange. From `module.md:104–119,176–196,253–267` and `act-4` items 2–4 as adapted. New: a four-to-six-turn model with a question-word question and an exclamation, followed by a voiced reply and a punctuated written line.

Kept: The coffee statement/question pair, the stress notebook task, and the castle/lock contrast. | Improved: Credit and place matching pronunciation audio at each model. Keep the seed/family pair available as an optional extension: `query_ulif` сім'я distinguishes **сі́м'я** ‘seed’ from **сім'я́** ‘family’. | Dropped: The longer-word inventory, the early number stress drill, and the terminology questions.

Prerequisites / reorder: P2 syllable beats and P3 decodable print first. Move productive teen-number examples to P11.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P4-D1 | pedagogy | `stress-and-melody/module.md:5`, `stress-and-melody/module.md:148`, `stress-and-melody/activities.yaml:142` | A self-studier is told to look at the mark first. The same lesson then adds lexical stress, longer numerals, logical stress, and sentence melody. | OHO 3, 4, 12 and Standard §§4.1.5, 4.1.8 | Open each cut with a matching audio decision. Recycle a few words and isolate the sentence-contour work. |
| P4-D2 | fact | `stress-and-melody/module.md:36`, `stress-and-melody/module.md:194` | The definition equates stress with a syllable. The return question is labelled yes/no even though it hands back the preceding question. | Standard §§4.1.5, 4.1.8 and the exchange at lines 179–182 | Describe stress as prominence on a syllable. Teach the return question as an echo and the arrows as model contours. |
| P4-D3 | activity key | `stress-and-melody/module.md:246` | “Which notebook word ends with the stressed vowel?” fits вода́, молоко́, and метро́. | OHO 13; `verify_stresses` вода́, молоко́, метро́ → all three end in the stressed vowel. | Accept all three or play a particular word and ask for its matching card. |

#### P5 who-am-i -> 4 lessons

Lessons:

- L5.1 “Exchange names” — job: ask and answer a name question with a peer or an unfamiliar adult. From `module.md:35–85,110–140`, `act-1` items 1–4, `act-2` items 1–5, and W4 items 1–5. New: separate four-to-six-turn scripts, a register cue before each role-play, and an own-name recording.
- L5.2 “Introduce someone” — job: point to and identify a person. From `module.md:86–103,142–172` and `act-3` items 1–5. New: a photo-card task and a written label, with the object question kept as brief contrast.
- L5.3 “Say what you do” — job: give a simple role or profession. From `module.md:174–205,207–245`, `act-4` items 1–4 as prompts for complete lines, and W2 items 1–3. New: a small role-card exchange using the existing paired forms.
- L5.4 “Say where you are from” — job: ask and answer an origin question. From `module.md:247–286,292–318`, W4 item 6 and W6 item 5. New: two model places, a supported slot for the learner’s own place, and the written name/origin card.

Kept: The peer/formal contrast, the pointing frame, and the useful profession pairs. | Improved: Separate the jobs, shorten the models, and attach the relevant credited listening excerpt to each job. | Dropped: The full pronoun recital, the broad vocabulary appendix, and the vocative repair at W1 item 6.

Prerequisites / reorder: P1 greetings and P4 question melody. Treat origin as taught whole phrases. Save productive age, independent origin-case formation, and vocative practice for their own instruction.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P5-D1 | pedagogy | `who-am-i/module.md:35`, `who-am-i/module.md:174`, `who-am-i/activities.yaml:95` | Name, origin, role, register and a pronoun table are all required together. The pronoun quiz uses Ukrainian scenario metalanguage before learners need it. | OHO 2, 5, 8, 15; `query_cefr_level` займенник → A2. | Use English scenario cues and practise complete Ukrainian replies in the relevant cut. |
| P5-D2 | language | `who-am-i/module.md:174` | The heading uses Latin `é` inside `займéнники`. | `verify_words` займéнники, займенники → first absent, second attested; `query_ulif` займенник → займе́нники. | Use the Cyrillic form wherever the heading survives. |
| P5-D3 | language | `who-am-i/module.md:167` | The stress in подру́га selects the wrong syllable. | `verify_stress` подру́га → по́друга; `query_ulif` подруга → nominative по́друга. | Mark по́друга if the example is retained. |
| P5-D4 | activity key | `who-am-i/activities.yaml:47`, `who-am-i/activities.yaml:54` | Identical name-question stems expect different registers. The option lists reveal the intended case without any relationship cue. | OHO 12–13 | Put the peer or unfamiliar-adult situation in the stem, then allow any taught response that fits. |

#### P6 my-family -> 3 lessons

Lessons:

- L6.1 “Name people in a family photo” — job: identify a close family member in a photo. From `module.md:46–78,85–118`, `act-2` items 1–8 and W5 items 2–4. New: a four-turn photo exchange, listening choices by picture, and written labels.
- L6.2 “Say whose family member it is” — job: choose a possessive by the person being described. From `module.md:167–202`, `act-4` items 1–8 and W5 items 1 and 5. New: one worked speaker swap to show that the noun controls the form, followed by an own-photo response. Keep neuter and plural as a few model phrases here.
- L6.3 “Ask who is in the family” — job: ask and answer whether someone has a sibling. From `module.md:23–45,132–163,213–249`, `act-1` items 1–3 and `act-3` items 1–6. New: a short yes/no information gap and a written family line, followed by a recap mixing family identification and possession.

Kept: **Use the current version as the base.** The snapshot has the same lesson, vocabulary and resources. The current activities retain useful support and the October correction to the exercise that formerly treated valid **Я маю брата** as an error. | Improved: Divide the two dialogues by job, simplify the instructions, and credit Episodes 6 and 7 at their listening tasks. | Dropped: Scored patronymics, untaught negative genitive, and the extended kinship and register list.

Prerequisites / reorder: Reuse P5’s naming and pointing routines. Keep one/two sibling counts as a small model set only after its audio is settled. Move productive number agreement to P11 and revisit plural possessives with known noun plurals.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P6-D1 | pedagogy | `my-family/module.md:29`, `my-family/activities.yaml:217`, `my-family/activities.yaml:254` | The first model carries possessive genitive, sibling numeral agreement and third-person naming. The workbook assesses a negative pattern the lesson explicitly defers. | OHO 2, 8–9; `module.md:161–163` | Open with one photo task. Move the negative genitive repair to its taught slot and keep short **Ні.** here. |
| P6-D2 | fact | `my-family/module.md:92`, `my-family/module.md:120` | The household/wider-kin gloss can read as a reliable lexical distinction, and the naming custom has no point-of-use source credit. | `query_sum20` сім'я, родина → mirror entries cross-gloss the primary family senses. `search_text` прізвище ім'я по батькові → Вашуленко, `2-klas-ukrmova-vashulenko-2019-1_s0053`. | Give overlapping family glosses. If the formal-name model is kept for recognition later, credit its source beside it. |
| P6-D3 | language | `my-family/activities.yaml:5` | `фото-розмови` inserts a hyphen in a combining-form compound. | `query_pravopys` 35 → join productive initial combining forms; `verify_words` фоторепортаж, фотознімок, фотоальбом, фотоколаж → 4/4 attested. | Use a short English direction here and keep the Ukrainian photo prompt. |
| P6-D4 | pedagogy | `my-family/module.md:49`, `my-family/module.md:213`, `my-family/activities.yaml:329` | A seven-turn photo model, optional listen-once directions, and a formal-name match compete with the intended spoken photo task. | OHO 3, 8, 10, 15 | Use the existing photo cues in a shorter audio model, then guide a reply and have the learner supply a person of their choice. |

#### P7 checkpoint-first-contact -> 2 lessons

Lessons:

- L7.1 “Read a first-contact card” — job: read and fill out a simple card using familiar identity and family words. From `module.md:79–125,256–259`, `act-1` items 8–10, `act-3` items 1–4 and 6–7, and W1 items 1–5. New: one worked card and a short dictation of taught words.
- L7.2 “Meet someone new” — job: sustain a short greeting, name/origin question, family reply, and close. From `module.md:53–69,165–211,221–241,261–276`, `act-2` items 1–6 and 8, `act-5` items 1 and 4, and `act-6` items 1–4 as adapted. New: a four-to-six-turn audio model, role cards, and a short written chat version.

Kept: The peer encounter, short spoken introduction, and notebook card. | Improved: Use only names, places, endings, and social chunks previously modelled. Credit ULP 1.10 at its excerpt. | Dropped: The age test here, novel vocatives and future-profession language, sound-count trivia, and the course-chat commentary.

Prerequisites / reorder: P1–P6. P11 owns age. Keep vocative production for its later A1 instruction.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|
| P7-D1 | pedagogy | `checkpoint-first-contact/module.md:64`, `checkpoint-first-contact/module.md:114`, `checkpoint-first-contact/activities.yaml:43`, `checkpoint-first-contact/activities.yaml:270` | Age and new vocative forms are presented and scored as review. | OHO 9, 11; P5 and P6 teach neither productive age nor a general vocative pattern. | Reuse the earlier name and role frames and assess age later. |
| P7-D2 | pedagogy | `checkpoint-first-contact/module.md:171`, `checkpoint-first-contact/activities.yaml:251` | The 14-turn model and the “habit of learning gender” item measure reading stamina or terminology more directly than first contact. | OHO 5, 10, 15 and Standard §1.4.2 | Use one short listen-and-respond encounter and one card or chat task. |
| P7-D3 | language | `checkpoint-first-contact/module.md:42` | **Звуки́** misplaces the stress in the heading. | `verify_stresses` Звуки́ → Зву́ки; OHO A1 workbook p. 23 attests зву́ки in this sense. | Use **Зву́ки** if the label survives. |

#### P8 things-have-gender -> 2 lessons

Lessons:

- L8.1 “Label things around you” — job: use the gender of a familiar room noun to refer to it. From `module.md:41–92,120–155`, `act-1` items 1–6 after the model, `act-2`, `act-3` items 1–6, and `act-5` items 1–6. New: short audio-to-picture decisions, then a guided and an independent room label.
- L8.2 “Say what is yours” — job: use the matching possessive when pointing to an object. From `module.md:157–201,279–309`, `act-4` items 1–8 and `act-w4` items 1–5. New: a picture difference task with a spoken answer and a written inventory line.

Kept: **Use the current version as the base.** Both snapshots share the lesson, vocabulary, and resources. The current activity file preserves the repaired keys and useful glosses. | Improved: Use the snapshot’s shorter direction style as an editing reference, and keep the three concrete noun anchors and the October context repairs. | Dropped: The rare-word diagnostics, the profession appendix duplicated from P5, and the purported feminine-dog correction.

Prerequisites / reorder: Reuse P5 **це** and P6 possessions. Teach L13.1 after P8 and before P9’s plural descriptions.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P8-D1 | pedagogy | `things-have-gender/module.md:39`, `things-have-gender/module.md:204`, `things-have-gender/module.md:274` | Testing comes before the concrete model, and the recap adds profession forms and rare diagnostic vocabulary. | OHO 3, 5, 11 | Start with the table/book/window scene. Recap using the same objects and taught family words. |
| P8-D2 | activity key | `things-have-gender/activities.yaml:532`, `things-have-gender/activities.yaml:565` | The prompt never identifies the noun to classify. A sentence can contain nouns of different genders, such as the chronicle and Kyivan Rus. | OHO 13; the item gives three gender options without a target noun. | Use one familiar object per item or visibly mark the target noun. |
| P8-D3 | language | `things-have-gender/module.md:101`, `things-have-gender/module.md:267` | The lesson treats feminine agreement with **собака** as an error. | `verify_words` собака → masculine and feminine readings; `query_ulif` собака → both genders; `search_slovnyk_me` собака → Orthoepic Dictionary marks feminine rare. | Keep one masculine model if useful and remove the false correction. |
| P8-D4 | language | `things-have-gender/activities.yaml:175`, `things-have-gender/activities.yaml:379`, `things-have-gender/activities.yaml:460` | The instructions select the wrong accent for “correct,” “translation,” and the plural “traps.” | `query_ulif` правильний, переклад → rule sense **пра́вильний**, translation sense **пере́клад**. `verify_stress` па́стки, lemma пастка, Case=Acc,Number=Plur → **пастки́**. | Use **пра́вильний**, **пере́кладом**, and **пастки́** wherever those instructions remain. |

#### P9 what-is-it-like -> 2 lessons

Lessons:

- L9.1 “Describe one thing” — job: ask what one object is like and give one matching quality. From `module.md:25–40,42–67,73–85,104–129`, `act-1` items 1–4 and 6, `act-2` items 1–9, `act-3` groups 1–3 and `act-4` items 1–4. New: a short audio object contrast and a written description.
- L9.2 “Describe a group of things” — job: use a plural adjective with a known plural noun. From `module.md:91–94,125–127,153–181,219–245`, `act-1` item 5, `act-2` item 10, `act-3` group 4 and W1 item 6. New: one worked singular-to-plural contrast, guided picture answers, and one independent description.

Kept: The hard-ending examples, opposites that can be pictured, and the room context. | Improved: Present Ukrainian before the gloss, use small adjective sets, and recycle **і** in a familiar frame. | Dropped: The adjective taxonomy in the recap, the long interference list, and P10 color or soft-form tests here.

Prerequisites / reorder: Move L13.1 before P9. Teach the plural noun before asking for the plural adjective. Save new contrast connectors for a context that teaches them.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P9-D1 | pedagogy | `what-is-it-like/module.md:23`, `what-is-it-like/activities.yaml:44` | The first scored question asks for plural agreement before the lesson’s model and before the noun-plural module. | OHO 3, 9 | Move the plural noun cut earlier and put the model before the scored item. |
| P9-D2 | pedagogy | `what-is-it-like/module.md:205` | The recap introduces qualitative/relative terminology and unrelated descriptive vocabulary. | OHO 5, 11 | Recap by describing a second familiar room or desk with the two taught patterns. |
| P9-D3 | pedagogy | `what-is-it-like/activities.yaml:350` | The workbook assesses colors, demonstratives, and lexical traps before the corresponding lessons. | OHO 2, 9, 14 | Keep the October agreement repairs. Rebuild the items with taught nouns and qualities. |

#### P10 colors -> 3 lessons

Lessons:

- L10.1 “Ask about a familiar object’s color” — job: ask the fixed question and answer with a known hard-pattern color. From `module.md:25–34,74–107`, `act-1` items 1, 3–5 and 8 and `act-2` items 1–8. New: show color swatches, model a four-turn exchange, then guide a voiced answer.
- L10.2 “Tell two blues apart” — job: describe a pictured object using the appropriate blue word and ending. From `module.md:109–124,179–218`, `act-1` items 2, 6–7, `act-2` items 9–10 and `act-4` items 1–5. New: credited visual contrast and a worked soft-form model.
- L10.3 “Describe someone by one visible feature” — job: give one useful visual cue to identify a person. From `module.md:220–239,274–278`, W1 items 1–3 and W3 items 5–7. New: a portrait choice, guided exchange and short written clue.

Kept: The color question, clear hard/soft examples, and the eye and hair phrases as prepared chunks. | Improved: Use the blue swatches as examples with ordinary blue and sky-blue glosses, and credit ULP 1.25 at its audio. | Dropped: The clothes-shopping accusative exchange, idiom aside, and compound shades as required production.

Prerequisites / reorder: P9 agreement and L13.1’s familiar plurals. Save buying and clothing actions for their later lesson.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P10-D1 | pedagogy | `colors/module.md:38`, `colors/module.md:150` | Seven- and eight-turn dialogues require flower names, plural liking, shopping language, and object forms while the target is color. | OHO 2, 8, 10 | Use short picture exchanges with known nouns, then add the one new soft-pattern adjective. |
| P10-D2 | fact | `colors/module.md:191`, `colors/activities.yaml:53` | The flag example has no visible source for the state-symbol fact. | Article 20 specifies two equal horizontal blue and yellow bands. [Constitution of Ukraine](https://president.gov.ua/ua/documents/constitution/konstituciya-ukrayini-rozdil-i) | Credit Article 20 and the visual’s publisher beside the flag example. |
| P10-D3 | pedagogy | `colors/activities.yaml:427`, `colors/activities.yaml:436` | The activity asks about genitive terminology and what the course considers active vocabulary. | OHO 5, 12 | Have learners identify an object by color and reply in their own voice. |

#### P11 how-many -> 4 lessons

Lessons:

- L11.1 “Count objects from zero to ten” — job: say a small quantity of known objects. From `module.md:68–94,111–123`, `act-1` items 1–6 and W1 items 1–3. New: a worked one/two/many contrast, oral counting, and a small written answer.
- L11.2 “Hear and write a number” — job: transcribe a teen, a tens number, or a spoken digit group. From `module.md:96–112,128–152,236–271`, `act-5` items 1–4 and W1 items 4–10. New: actual dictation with replay and a repeat-back using clearly fictional digit groups.
- L11.3 “Ask what it costs” — job: ask and repeat back a price. From `module.md:22–65,154–180`, `act-3` items 1–8, W3 items 2 and 4 and W5 items 1–2 and 6. New: a price-tag information gap and a written receipt entry.
- L11.4 “Ask and say an age” — job: exchange ages with the fixed age frame. From `module.md:184–232`, `act-4` items 1–6 and W5 items 3–4. New: model two compound-number boundaries before a guided exchange, then write an age on an identity card.

Kept: The number models, the practical price dialogue, and the October note that **Я маю 20 років** is valid. | Improved: Credit ULP 1.5, 1.9, and 1.19 where their models are used. Teach number agreement through small model sets and make the phone task listening. | Dropped: Half-hour testing in W4 item 7 and coins as required production.

Prerequisites / reorder: L13.1 supplies familiar plurals. P10 supplies known descriptive phrases. P7’s age items come here and the half-hour item moves to P22.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|
| P11-D1 | pedagogy | `how-many/module.md:20`, `how-many/module.md:33`, `how-many/module.md:68` | Prices up to hundreds precede the basic number models they require. | OHO 3, 9 | Teach and hear the number forms first. Use the market exchange once listeners can recover the amount. |
| P11-D2 | fact | `how-many/module.md:120`, `how-many/module.md:192` | The blanket “5+” description conflicts with the later 21–24 examples. | `search_text` двадцять один чотири одинадцять числівники іменники → university grammar, `uni-ukrmova-sulm-attestation-vspu-2021_p0060`; the module itself gives 21 and 22–24. | Bound the first rule to 1–10. Show 11–14 and the 21–24 pattern explicitly before scoring compound numbers. |
| P11-D3 | pedagogy | `how-many/activities.yaml:130`, `how-many/activities.yaml:358` | “From dictation” is a printed conversion, while the ordinal-clock item assesses a later lesson. | OHO 3, 9 and Standard §1.1.1 | Play the digit group with the script hidden, then check the written digits. Move the clock item to P22. |

#### P12 this-and-that -> 2 lessons

Lessons:

- L12.1 “Point to this object” — job: distinguish identifying something from specifying which one is nearby. From `module.md:91–126`, `act-1` items 1–8 and `act-3` items 1–6. New: one picture-led worked contrast and a voiced pointing task.
- L12.2 “Choose this one or that one” — job: distinguish near and far for one object or a familiar group. From `module.md:130–186,231–243`, `act-2` items 1–8, `act-4` items 1–6 and W1 items 1–4 and 6. New: paired objects at visible distances, a four-to-six-turn choice dialogue, and a written label.

Kept: The two uses of **це** and concrete near/far comparisons. | Improved: Demonstrate distance before asking the learner to select a form. Reuse P9–P10 qualities in a short choice. | Dropped: Emphatic forms, accusative shopping questions, and code-switch repair on this cut.

Prerequisites / reorder: P9 agreement and L13.1 plural nouns. Move **цю** production to the lesson that actually teaches object forms.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P12-D1 | pedagogy | `this-and-that/module.md:19`, `this-and-that/activities.yaml:85` | The items arrive before the contrast models. The distance in the fill-in task is supplied by the answer pattern, with no view of the objects. | OHO 3, 12 | Model a physically visible near/far choice first and use it in the item. |
| P12-D2 | pedagogy | `this-and-that/module.md:188`, `this-and-that/activities.yaml:231`, `this-and-that/activities.yaml:330` | The recap introduces **цю** and the emphatic forms, and the workbook scores an untaught buying construction. | OHO 2, 9, 11 | Keep the recap to familiar pointing and descriptions. Move the buying item to the object-form lesson. |

#### P13 many-things -> 2 lessons

Lessons:

- L13.1 “Name one thing or several” — job: recognise and produce a small set of common nominative plural pairs. From `module.md:98–139,214–225`, `act-1` items 1–10, `act-2` items 1–8 and W1 items 1–8. New: one/many picture contrast, then hear, say, and write a familiar pair.
- L13.2 “Describe groups you can point to” — job: combine a familiar plural noun with a taught adjective and helper. From `module.md:145–206,227–261`, `act-3` items 1–8, `act-4` groups 1–2 and W2 items 1–6. New: a listening-and-pointing task and a spoken description of the group the learner picks.

Kept: The common singular/plural pairs and visual contrast. | Improved: Give productive plural adjectives their first practice in P9. Use this second cut for retrieval with pointing and possession. | Dropped: Repeated full tables and the isolated ending recital.

Prerequisites / reorder: Run L13.1 directly after P8. Run L13.2 after P12, before P14. The P13 labels preserve source lineage.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P13-D1 | pedagogy | `many-things/module.md:25`, `many-things/module.md:98`, `many-things/activities.yaml:8` | The module asks learners to supply plurals before giving the pairs. The earlier modules already expect the same noun forms. | OHO 3, 9 | Move the common pairs forward and give a worked one/many example before assessment. |
| P13-D2 | pedagogy | `many-things/activities.yaml:5`, `many-things/module.md:248` | “Write the plural” is multiple choice. The final speaking task supplies six complete answers with no cue for independent substitution. | OHO 3, 13–15 | Use actual short writing, then guide one spoken substitution before an independent picture response. |

#### P14 checkpoint-my-world -> 2 lessons

Lessons:

- L14.1 “Describe your desk or room” — job: give a short description with familiar agreement and plural forms. From `module.md:50–81,102–139,212–250`, `act-1` items 1–10, `act-4` items 1–8 and W2 items 1–5. New: listen to a description and choose the matching room, then complete a brief spoken and written description.
- L14.2 “Choose something and ask its price” — job: complete a short stall exchange. From `module.md:141–147,162–176`, `act-2` items 5–8, and W4 items 2, 4–6. New: a four-to-six-turn exchange using earlier objects, colors, distances and prices.

Kept: The desk/room model, plural transformations, and practical price question. | Improved: Separate the room and stall tasks, shorten the market exchange, and place the workbook self-check after both. | Dropped: Four new market-object words from scored review and the category-sort terminology task.

Prerequisites / reorder: P8–P13 including both plural cuts. If cultural objects are retained elsewhere, introduce and visibly credit them in a teaching lesson first.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P14-D1 | pedagogy | `checkpoint-my-world/module.md:83`, `checkpoint-my-world/activities.yaml:103` | Four words presented as recognition labels immediately become scored agreement targets. | OHO 9, 11 | Use the already taught room or shop nouns and move the cultural labels to an earlier, sourced presentation. |
| P14-D2 | pedagogy | `checkpoint-my-world/module.md:162`, `checkpoint-my-world/module.md:212` | A 14-turn market dialogue and a 6–10-sentence text put two different performance tasks into one checkpoint. | OHO 3, 10 and requirements R-01, R-03 | Use a short stall conversation and a separate room-description self-check. |

#### P15 what-i-like -> 2 lessons

Lessons:

- L15.1 “Say which activity you enjoy” — job: ask and answer about a favourite activity. From `module.md:33–56,89–133`, `act-1` items 1–8, `act-3` items 1–8 and `act-4` items 1, 3 and 5. New: a four-to-six-turn audio exchange, guided action substitutions and a written preference.
- L15.2 “React to a book, film or song” — job: say whether a familiar thing appeals to you. From `module.md:59–80,138–184,186–216`, `act-2` items 2, 4, 6 and 8 and `act-4` items 2, 4 and 6. New: a paired reaction task with a worked affirmative/negative contrast.

Kept: Both useful preference frames and the related Ukrainian examples. | Improved: Teach them as two usable patterns. Credit ULP 1.14 at the model and keep a few actions for later recycling. | Dropped: The categorical division between permitted complements and translation as the first test.

Prerequisites / reorder: Use P12 pointing forms and P4 yes/no melody. Teach **не** in these fixed examples, then consolidate it in P19.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P15-D1 | language | `what-i-like/module.md:22`, `what-i-like/module.md:225` | The lesson turns chosen beginner frames into a restriction on what may follow the verbs. Two “repairs” also change the scope of the negation. | `search_text` мені подобається читати → ULP 1.14 gives the infinitive construction. The pairs at lines 226–227 move **не** from the complement to the main verb. | Teach the selected complements as models. For correction, preserve the intended meaning and use an unmistakably mismatched form. |
| P15-D2 | pedagogy | `what-i-like/module.md:29`, `what-i-like/activities.yaml:69` | The first activities score forms and translations ahead of the model, with limited practice producing a preference. | OHO 3, 10, 15; ULP practice 6 | Model and rehearse a real preference exchange. Put any reverse translation in the workbook. |

#### P16 verbs-group-one -> 3 lessons

Lessons:

- L16.1 “Say what I do and what you do” — job: use the familiar singular present forms in a short exchange. From `module.md:90–102,142–159`, `act-1` items 1–4 and 8–9 and `act-3` items 1–3. New: a listen-and-identify speaker contrast, then a voiced reply.
- L16.2 “Say what we and they do” — job: use the matching group or polite-address form. From `module.md:104–124,161–168`, `act-1` items 5–7 and 10, `act-2` items 4–6 and `act-3` items 4–6. New: a small timetable task using the existing verbs, then a written line.
- L16.3 “Use a familiar writing verb” — job: ask and answer about reading or writing with the taught forms. From `module.md:175–185,200–227`, `act-4` items 2–6 and P21 `module.md:28–33`, `act-1` item 6. New: move the compact **пишу / пишеш / пишете** contrast before the checkpoint and practise it in context.

Kept: **читати** as the first model and the concrete **працювати** and **готувати** examples. | Improved: Teach one set of people at a time and attach known object chunks to the practice. | Dropped: Full recitation of six paradigms and an early scored **робиш** item.

Prerequisites / reorder: P5 supplies the person cues and P15 supplies familiar actions. Keep **робиш** as a heard question chunk until P17.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|
| P16-D1 | pedagogy | `verbs-group-one/module.md:34`, `verbs-group-one/activities.yaml:177` | The first form test leads the model, and the final drill targets a Group Two form in a Group One lesson. | OHO 2–3, 9; P17 teaches **робити** at `module.md:112–124`. | Play and show the taught form first. Move the scored **робиш** item to P17. |
| P16-D2 | pedagogy | `verbs-group-one/module.md:107`, `verbs-group-one/module.md:229` | The examples present a large subgroup table as the complete first-conjugation habit, then P21 tests **пишете** without this prerequisite. | OHO 2, 4, 9; compare P21 `activities.yaml:53`. | Identify the forms as the first pattern being taught. Move the small writing-verb contrast into L16.3. |

#### P17 verbs-group-two -> 2 lessons

Lessons:

- L17.1 “Ask if someone speaks Ukrainian” — job: ask and answer with singular Group Two forms. From `module.md:30–55,85–107`, `act-1` items 1–4, `act-3` items 1–2 and 5, and P16 `act-4` item 1. New: a heard speaker contrast and a guided real or fictional reply.
- L17.2 “Say what people do” — job: use the person form for a few common Group Two actions. From `module.md:112–174,180–197,210–253`, `act-1` items 5–10 and `act-4` items 1–6. New: a worked **бачать / говорять** contrast, short picture prompts, and an own-voice report.

Kept: The speech question and the useful **говорити, бачити, робити** models. | Improved: Use production before group naming, and bind special first-person forms to short phrases. | Dropped: Scored classification of bare infinitives and the reflexive appendix as productive material.

Prerequisites / reorder: P16 present-tense person cues. Teach productive **-ся** in P20.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P17-D1 | pedagogy | `verbs-group-two/module.md:26`, `verbs-group-two/activities.yaml:78` | Forms are scored before the model, and sorting bare infinitives rewards recall of a list over using the forms. | OHO 3, 5 | Play and show two present-tense models, then ask for the response that fits a speaker or scene. |
| P17-D2 | pedagogy | `verbs-group-two/module.md:56`, `verbs-group-two/module.md:112`, `verbs-group-two/module.md:257` | Reflexive forms, six paradigms and conjugation labels compete with a first Group Two exchange. | OHO 2, 4, 8; `query_cefr_level` дієвідміна → B2 metalanguage. | Keep a few high-use verb frames and let the recap test real questions and answers. |

#### P18 i-want-i-can -> 3 lessons

Lessons:

- L18.1 “Say what you want to do” — job: ask and answer about a desired action. From `module.md:84–119,126–138`, `act-1` items 1–2, 4, 6 and 8 and `act-2` items 1 and 5. New: a short invitation model and guided infinitive substitution.
- L18.2 “Say whether you can go” — job: accept or decline a proposed activity. From `module.md:20–42,140–169,208–211`, `act-2` items 2 and 4. New: an audio role-play with one real scheduling constraint and a written reply.
- L18.3 “Give a reason you cannot go” — job: use one prepared obligation phrase to finish arranging a plan. From `module.md:170–200,215–239` and `act-2` items 3 and 8. New: a four-to-six-turn exchange with one model obligation phrase and two guided substitutions.

Kept: The three useful modal frames and the infinitive after them. | Improved: Make ability and obligation intelligible through the situation. Keep **мушу** as a small supported phrase. | Dropped: The conjugation-label quiz, contrived triple-modal stems, and the café service exchange here.

Prerequisites / reorder: P15’s fixed verb-plus-action pattern and P16–P17 person forms. Move polite ordering to the food and shopping arc.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P18-D1 | pedagogy | `i-want-i-can/module.md:84`, `i-want-i-can/module.md:140`, `i-want-i-can/activities.yaml:200` | Three paradigms and a classification quiz compete with making a plan. | OHO 2, 5, 8; `query_cefr_level` хотіти, могти, мусити → A1, A1, A2. | Practise one modal job at a time. Make the obligation chunk small and supported. |
| P18-D2 | pedagogy | `i-want-i-can/module.md:51`, `i-want-i-can/activities.yaml:153` | Café advice and artificial “want/can/must” chains leave little practice responding to an actual invitation. | OHO 3, 10, 12, 15 | Use a schedule clash and a doable alternative. Let the learner choose the action and produce the reply. |

#### P19 questions -> 3 lessons

Lessons:

- L19.1 “Ask for one piece of information” — job: choose a question word that gets the needed answer. From `module.md:110–129,197–202`, `act-1` items 1–4, 7–8 and `act-3` items 1–3 and 6. New: a short information gap and contrasting location/direction pictures.
- L19.2 “Ask yes/no and answer no” — job: ask a familiar yes/no question and give a short negative answer. From `module.md:131–165`, `act-2` items 1–4 and `act-4` item 6. New: guided contour practice and a written negative response.
- L19.3 “Say nobody, nothing or never” — job: use a model negative response when a person, object or frequency is absent. From `module.md:165–183,203–218`, `act-2` items 5–8 and `act-4` items 1–4. New: one worked contrast showing where **не** stays, then one short spoken and written answer.

Kept: Flexible word order recognition, the question-word jobs, and the worked positive/negative pairs. | Improved: Use familiar answers and progressively widen the question inventory. | Dropped: The advanced answer to the schedule question and the stand-alone **ніде немає** test from this cut.

Prerequisites / reorder: P4 yes/no melody and P16–P18 taught verb frames. Use familiar time words for **коли** here, then recycle it with clock and calendar lessons.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|
| P19-D1 | pedagogy | `questions/activities.yaml:26`, `questions/activities.yaml:44` | The questions assume location and direction forms, and the time item adds a full from/to schedule before P22 or P25. | OHO 2, 9 | Prepare a fixed place-answer pair and use a familiar time word. Recycle the question with a full schedule after P25. |
| P19-D2 | pedagogy | `questions/module.md:165`, `questions/activities.yaml:199` | Basic negation and negative concord are introduced together. “The book is nowhere” also requires the separate **немає** construction. | OHO 2–4; compare the fixed **не** contrasts at `module.md:150–157`. | Practise ordinary **не** first. Then model concord with a few verbs learners can already use. |

#### P20 my-morning -> 2 lessons

Lessons:

- L20.1 “Say what you do to get ready” — job: use familiar reflexive routine verbs in simple personal forms. From `module.md:58–98`, `act-1` items 1–10 as whole-form items and `act-2` items 1–5 and 7. New: audio for the endings, a worked routine/object contrast, and a voiced answer.
- L20.2 “Tell your morning in order” — job: say and write a three- or four-step morning sequence. From `module.md:102–149`, `act-3` items 1–5 and `act-4` items 1–3 as adapted. New: order heard steps, replace one guided step, then record and write a personal sequence.

Kept: The paired washing and dressing examples and the order words. | Improved: Teach the complete person forms and let audio model pronunciation. | Dropped: Required clock hours and weekday cues, duplicate sequencing, and the ad hoc pronunciation transcription.

Prerequisites / reorder: P16–P17 present forms. Use early/late and sequence words here. Schedule the morning by the clock after P22.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P20-D1 | language | `my-morning/module.md:60`, `my-morning/module.md:140` | “Choose the normal present ending, then add -ся” gives the wrong result for the third-person singular model. | `verify_words` прокидається, прокидаєся → attested, absent; `query_ulif` вмиватися → third person вмива́ється. | Teach whole person forms, including the third-person ending in the model. |
| P20-D2 | pedagogy | `my-morning/module.md:111`, `my-morning/activities.yaml:160` | The order task relies on clock phrases before P22, and a weekend drill uses the later calendar frame. | OHO 9 | Sequence picture or audio events with taught order words. Reintroduce clock times after P22. |
| P20-D3 | pedagogy | `my-morning/activities.yaml:167`, `my-morning/activities.yaml:195` | The same sequence item appears twice. Adding the same ending to a supplied stem rarely requires choosing a person form. | OHO 6, 12, 15 | Reuse one item as the worked example. Ask a whole-form choice in a new situation and then elicit a spoken line. |

#### P21 checkpoint-actions -> 2 lessons

Lessons:

- L21.1 “Ask what people do” — job: hear and report a familiar action with the right person form. From `module.md:18–56,58–109`, `act-1` items 1–10 and `act-2` items 1–5. New: a listening grid and a brief written report after the listener fills it.
- L21.2 “Arrange an activity around your routine” — job: ask, answer, and give a reason in a short exchange. From `module.md:148–199,201–234`, `act-2` items 6–8 and `act-3` items 1–6 as adapted. New: a short role-play with one refusal and a written follow-up.

Kept: Mixed present forms, the neighbour model, and the routine repair examples. | Improved: Use shorter excerpts, taught forms, audio before reading and a practical self-check. | Dropped: Conjugation sorting as an outcome and any new clock or writing-verb instruction here.

Prerequisites / reorder: P16 must teach the writing-verb forms if the item is kept. Exact-hour prompts wait for P22.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P21-D1 | pedagogy | `checkpoint-actions/module.md:31`, `checkpoint-actions/activities.yaml:53`, `checkpoint-actions/activities.yaml:164` | The checkpoint introduces the **писати** stem change while also using an untaught clock-time system. | OHO 9, 11 | Move the writing model to L16.3. Retain the morning sequence with already taught time cues. |
| P21-D2 | pedagogy | `checkpoint-actions/module.md:148`, `checkpoint-actions/activities.yaml:206` | The long exchange and infinitive sort let learners complete much of the work without interacting. | OHO 5, 10, 15 | Cut the scene to one request and response. Use a short voice task and a practical written recap. |

#### P22 what-time -> 3 lessons

Lessons:

- L22.1 “Read the hour on a clock” — job: answer what time it is on the hour. From `module.md:92–114`, `act-1` items 1–8 and `act-3` items 1–6. New: hear an hour, select a clock, then say and write it.
- L22.2 “Say when something starts” — job: give a scheduled full-hour time. From `module.md:64–84,145–181,203–217`, `act-2` items 1–8 and `act-4` items 1–6. New: an appointment card, a worked now/at contrast, and an own-voice booking reply.
- L22.3 “Understand minutes and half hours” — job: recover a non-hour time from a model and match it to a clock. From `module.md:116–139,187–201`, plus P11 W4 item 7 and P27 `module.md:163–180`. New: explicitly teach digital minutes and half-hour listening, with a quarter recognition model where it can be heard.

Kept: Clock versus duration, the **о/об** schedule models, and the next-hour half-hour explanation. | Improved: Present the two question jobs separately. Credit the clock-time source at each model. | Dropped: The eight-turn opening as a single required script and minute forms in recap without a hearing task.

Prerequisites / reorder: P11 cardinal numbers and P20 routine verbs. Teach any minute expressions P27 will assess here first.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P22-D1 | pedagogy | `what-time/module.md:22`, `what-time/module.md:90`, `what-time/module.md:145` | The first quizzes arrive before the respective clock and schedule models. | OHO 3–4, 13 | Put each model and an unscored worked clock before the matching drill. |
| P22-D2 | pedagogy | `what-time/module.md:116`, `what-time/activities.yaml:141` | Half and quarter hours appear in prose. The scored items are full-hour recognition, forms or times of day. | OHO 6, 9 and Standard §1.1.1 | Add a short non-hour audio task in L22.3. Recycle only its taught responses later. |

#### P23 days-and-months -> 3 lessons

Lessons:

- L23.1 “Make a plan for a day” — job: identify a weekday and agree on one appointment day. From `module.md:18–45,77–123,191–217`, `act-1` items 1–7 and `act-3` items 1, 3 and 5. New: a worked calendar card, a short scheduling exchange, and a written appointment.
- L23.2 “Say which month or season” — job: place a familiar event in a month or season. From `module.md:126–166,219–233`, `act-2` groups 1–4 and `act-3` items 2, 4 and 6. New: listen and point to a calendar, then say and write a personal or fictional month.
- L23.3 “Give a birthday date” — job: ask the date and answer with a prepared date phrase. From `module.md:49–69,170–185,235–247`. New: a worked month-versus-date contrast, date-card dictation, and a short exchange.

Kept: The calendar and birthday situations and the corrected weekday and month keys. | Improved: Teach each calendar construction before its use, credit any borrowed mnemonic, and make the appointment model audible. | Dropped: Past-tense weekday production and derivational explanation inside the learner lesson.

Prerequisites / reorder: P22 clock and ordinal examples. Model **у/в** in complete example lines here, with broad euphony instruction staying in its later A1 slot.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P23-D1 | pedagogy | `days-and-months/module.md:89`, `days-and-months/module.md:126`, `days-and-months/module.md:170` | Weekday identity, scheduled day, month location, dates and untaught past tense arrive in one lesson. | OHO 2, 9 | Split the calendar jobs and reuse today/tomorrow patterns in the weekday cut. |
| P23-D2 | fact | `days-and-months/module.md:137` | The connections between month names and natural phenomena have no attribution where used. | `search_esum` березень → ЕСУМ vol. 1 p. 171 links birch and cross-references the linden month. The leaf-fall reading also has a witness in the ЕСУМ lookup. | Keep a sourced image mnemonic in L23.2. Leave name history out of the lesson. |
| P23-D3 | pedagogy | `days-and-months/activities.yaml:78`, `days-and-months/module.md:249` | One activity asks for “the safe form” across weekdays, months and seasons without showing the learner which feature is being practised. | OHO 4, 12; `query_pravopys` у-в → §23 conditions the written choice by context. | Separate day, month and season practice. Give context when **у/в** is being assessed. |

#### P24 weather -> 2 lessons

Lessons:

- L24.1 “Describe the weather now” — job: ask about and report current conditions from a picture or a reading. From `module.md:67–121,171–187`, `act-1` items 1–8, `act-2` items 1–6 as shortened, and `act-3` items 1 and 4. New: an audible forecast or observation, a picture choice, and a spoken and written response.
- L24.2 “Say what the weather will be like” — job: give one useful weather line for tomorrow or a known season. From `module.md:15–36,141–195,200–224`, `act-3` item 2. New: one bounded **буде** model and a short forecast-and-plan exchange.

Kept: The rain, snow, wind, sun and numerical temperature phrases. | Improved: Use the credited weather model, separate subjective temperature from the thermometer reading, and give the learner a reason to listen. | Dropped: Past personal sensation and new comparative language in the recap.

Prerequisites / reorder: P11 numbers and P23 calendar words. Keep **буде** as a model weather frame before P26’s invitations.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P24-D1 | pedagogy | `weather/module.md:123`, `weather/activities.yaml:29`, `weather/activities.yaml:97` | Personal sensation and past tense mix with weather reporting. Several prompts require decoding long scenes to identify one weather expression. | OHO 2–4, 15 | Use a simple picture or thermometer cue and one short heard model. Defer the distinct personal-sensation pattern. |
| P24-D2 | pedagogy | `weather/module.md:226` | The recap introduces a comparative-preference question and adds it to the weather job. | OHO 11 | Use a second forecast and a taught seasonal line for the recap. |

#### P25 my-day -> 2 lessons

Lessons:

- L25.1 “Describe a typical day” — job: tell what you do in the morning, afternoon and evening. From `module.md:82–134`, `act-1` groups 1–4, `act-3` items 1–4 and `act-2` items 1–2 and 4–6. New: a short present-tense audio day and a guided day-strip retell.
- L25.2 “Give the time span of a routine” — job: say when an activity starts and ends in a prepared schedule frame. From `module.md:138–185,187–238`, `act-2` item 3 and `act-3` item 3. New: a worked timetable, an own-voice schedule description, and a short written plan.

Kept: The present-tense routines and the time-of-day contrasts. | Improved: Replace the opening with a present-tense exchange. For showering, model the phrase attested in the Ukrainian health textbook and credit it at use. | Dropped: Past/future dialogues as required models and the unrelated medicine, invitation and past-form drills.

Prerequisites / reorder: P20 routine verbs and P22 time. Teach the from/to frame here before P27 asks for it. Move past and general future production to their dedicated lessons.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P25-D1 | pedagogy | `my-day/module.md:25`, `my-day/module.md:52`, `my-day/activities.yaml:151` | Both opening dialogues use later tenses, and the workbook scores a past form in a present-routine lesson. | OHO 2, 3, 9 | Open on the present routine and move the tense items to the future and past lessons. |
| P25-D2 | pedagogy | `my-day/activities.yaml:109`, `my-day/activities.yaml:115`, `my-day/activities.yaml:127` | A “normative form” drill mixes routine, medicine, the clock and an invitation. The keyed shower phrase lacks an equivalent source witness. | OHO 5, 9, 14; `search_text` приймати душ → Воронцова, `6-klas-zdorovia-vorontsova-2023_s0055`. | Keep one taught routine phrase and one person-form contrast. Use the attested shower model or a familiar P20 routine action. |

#### P26 free-time -> 3 lessons

Lessons:

- L26.1 “Say what you do for fun” — job: name an activity you do in your free time. From `module.md:87–153`, `act-1` items 1–8 and `act-3` items 1–4. New: an audio/picture choice for sport, instruments and outings, then a personal answer.
- L26.2 “Say how often” — job: ask and state a clear frequency. From `module.md:62–81,157–211`, `act-2` items 1–2 and 4–6. New: a weekly grid, a worked frequency choice and an own-voice answer.
- L26.3 “Invite someone for the weekend” — job: propose a familiar activity and agree on a day and time. From `module.md:24–44,213–229`, `act-2` item 3. New: a short invitation with a guided time substitution, then a voice reply and a written plan. Introduce a taught weather alternative here if P27 will require it.

Kept: The sports/instrument contrast, the frequency scale, and a real weekend invitation. | Improved: Keep one or two small counting-frequency chunks and teach them with a calendar. Credit the source for any borrowed invitation or listening model. | Dropped: The seven-turn combined opening, extra cultural-place vocabulary, and modal instructions that do not serve the invitation.

Prerequisites / reorder: P19 negative concord, P22 clock time, P23 calendar and P24 weather. Teach an alternative plan here before scoring it in P27.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P26-D1 | pedagogy | `free-time/module.md:24`, `free-time/module.md:189`, `free-time/module.md:213` | Sports, instruments, outings, frequency, invitations and conditional plans all compete for production. | OHO 2, 8, 10; `query_cefr_level` двічі → B1 in PULS. | Cut by job and teach any above-A1 frequency form as a supported chunk before asking for it. |
| P26-D2 | activity key | `free-time/activities.yaml:29` | A day off does not establish that the speaker never works on Sundays. The clue leaves the frequency to inference. | OHO 12–13 | Supply an explicit weekly grid with no Sunday shifts or accept a response supported by a supplied schedule. |

#### P27 checkpoint-time-nature -> 2 lessons

Lessons:

- L27.1 “Read and report a weekly plan” — job: recover days and times from a familiar schedule and report one routine. From `module.md:50–89,120–161,182–200`, `act-1` items 1–3 and 6, `act-2` items 1–2 and 4–6 and `act-3` items 1–4. New: a short schedule dictation and a written reply using previously taught times.
- L27.2 “Agree on an outdoor or indoor plan” — job: use a short forecast to agree on a day, time and activity. From `module.md:16–43,204–222,224–292`, `act-1` items 4–5, `act-2` items 3 and 7 and `act-3` items 5–7 as adapted. New: a four-to-six-turn audio exchange, a guided choice, then an independent spoken and written plan.

Kept: The practical weekend plan, weather contrasts and calendar review. | Improved: Make the two checkpoint tasks depend on actual listening and reuse only recorded prerequisite forms. | Dropped: The “from the time lesson” examples that never appeared there, new nature/location language, and the general future-tense quiz.

Prerequisites / reorder: P22 teaches the minute forms selected for review, P25 the time span, and P26 the invitation and any required alternative. P24 owns the weather frame.

| id | class | where (file:line) | what is wrong | evidence | fix |
|---|---|---|---|---|---|
| P27-D1 | pedagogy | `checkpoint-time-nature/module.md:163`, `checkpoint-time-nature/module.md:208`, `checkpoint-time-nature/activities.yaml:55`, `checkpoint-time-nature/activities.yaml:69` | The recap calls minute forms recycled even though P22 does not teach all of them. It also brings in fresh location and general future forms. | OHO 9, 11; compare P22 `module.md:116–139` and `activities.yaml:141–156`. | Review only the time forms proved in L22.3, and use familiar place and weather lines. |
| P27-D2 | pedagogy | `checkpoint-time-nature/module.md:229`, `checkpoint-time-nature/module.md:285` | A 12-turn example combines transport, weather, routine, frequency, invitation and an alternative, then requires all of them in one written plan. | OHO 8, 10, 11 and Standard §1.4.2 | Make the exchange one decision about when and where to go. Reuse the alternative only if it was practised in P26. |

#### Unresolved Ukrainian items and failed lookups

- **P4/P6/P7 `О́ля`, P6 `Ка́тя`, P6/P7 `його́`** `<!-- VERIFY -->` — OHO workbook examples support these readings in context. The stress oracle or ULIF did not supply the required matching name or pronoun reading. For **його́**, `verify_stress` with lemma **він** remained pending, and `query_ulif` він returned a recorded paradigm build failure. The СУМ-20 mirror shows the genitive form under **він**.
- **P6 `два брати́`** `<!-- VERIFY -->` — ULP 1.6 marks this phrase as printed, ULP 6.211 demonstrates the counted stress shift with **три бра́ти**, and Авраменко’s grade 10 text describes the contrast but the extracted line loses its marks. Settle the exact counted form against a marked source and matching audio before it becomes required.
- **P9/P25 `вкусний`, P9 `вірна відповідь`, P9 `любий олівець`** `<!-- VERIFY -->` — the exact-phrase checks did not settle the legacy rejection as a provenance or calque claim. The style guide distinguishes senses of **вірний**, and the heritage search attests **вірний** and **любий** as Ukrainian lemmas. Keep the positive targets and leave these broad rejections out of the cut.
- **P25 `беру душ`** `<!-- VERIFY -->` — its components are attested, but the phrase searches supplied no reliable exact usage witness. The health textbook supplies **приймати душ**.

The following exact `query_cefr_level` keys returned no indexed level `<!-- VERIFY -->`. These are PULS coverage gaps, including names and function words. Forms and eligibility for a particular lesson can be supported by other evidence.

> вчитель, м'який, Київ, Україна, йотований, роздільно, злити, сім'я, м'ясо, п'ять, дев'ять, ім'я, здоров'я, комп'ютер, бур'ян, цвях, мелодика, ненаголошений, атлас, орган, українська, Марія, з, зі, Канада, Німеччина, Штати, Львів, Одеса, українець, українка, канадієць, канадка, американець, американка, вчителька, пробачити, спасибі, привіт, у, батьків, рік, учителька, Микола, Ілля, Павло, і, темно-зелений, світло-синій, карі, п'ятнадцять, дев'ятнадцять, п'ятдесят, дев'яносто, п'ятсот, пів, оцей, оце, отой, ото, глечик, вчити, вчитися, увечері, нічого, вранці, вмиватися, причісуватися, йти, руханка, п'ятий, дев'ятий, опівдні, п'ятниця, учора, в, взимку, влітку, народження, п'ятнадцятий, іти, вчора, вдень, ввечері, вночі, зарядка, гурток.

`search_heritage` had live dictionary lookups return HTTP 429 on four suspect queries. `query_ulif` reported `empty_visible_article` for **він**. Nine initial `query_sum20` calls were rejected because I passed `query` where the service expected `word`; I retried them with `word`. The first stress and vocabulary-batch decoders missed replies delivered as text. I reread those batches and obtained all 564 stress rows and the exact CEFR results above. `get_chunk_context` returned no context for search-result aliases such as `S7111`; direct `search_text` recovered the relevant full-book passage. The Sources MCP remained reachable.

## Appendix B: audit detail, positions 28-55 (verbatim from a1-23-audit-b.result)

#### P28 euphony -> 3 lessons

Lessons:

- L28.1 “Say where you live smoothly”: choose a practiced **у/в** phrase in a short location exchange; from module.md:18–54, 79–150, act-1 items 1–8 and 10; new: hear the same place in two sound contexts, then record a location answer.
- L28.2 “Join two people or things”: connect familiar nouns with **і/й**; from module.md:56–77, 154–184, act-2 items 1–8; new: a listening contrast and a personal two-item list.
- L28.3 “Say where you came from smoothly”: say taught **з/із/зі** chunks in a departure exchange; from module.md:188–201, 221–249, act-3 items 1, 3, 5–6 and act-4 items 5–6; new: two recorded departures and a short written repair.

Kept: The Kyiv/Lviv contrast and short sound pairs. | Improved: Start with audio and score neutral usage in a specified context. | Dropped: Course opening, repeated tips, and the unrelated afternoon-order exercise.

Prerequisites / reorder: Put L29.1 before L28.1 so the locative chunks have meaning. Put L28.3 after L34.2 and before P35. Treat any company phrases retained there as familiar chunks.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P28-D1 | pedagogy | euphony/module.md:18, :79, :154, :188 | Three sound choices share one teaching pass. Place endings and with/from phrases carry grammatical load before their lessons. | Standard §4.1.7 and OHO 2–3 | Give each contrast its own listening and production task. |
| P28-D2 | language | euphony/module.md:90, :102, :120 | **Максим працює у банку** conflicts with the lesson’s neutral vowel-before-consonant model. The sentence-start rule also suppresses a permitted variant. | `query_pravopys` topic 23 → §23.2.6 models **в** after a vowel before most consonants, and §23.1.2 note 1 permits initial **в** in examples such as **В лісі** | Use **працює в банку** as the neutral model and describe the sentence-start choice as a default. |
| P28-D3 | activity key | euphony/activities.yaml:281–312 | W1 item 4 keys **до мною**, a case mismatch, as the bad sound choice. The learner can pass without applying euphony. | `query_pravopys` topic 25 → §25 gives **зі (зо) мною**; OHO 12–14 | Use a genuine sound contrast with a fixed reading context. |

#### P29 where-is-it -> 2 lessons

Lessons:

- L29.1 “Where is everyone?”: answer **Де?** with a familiar static-place chunk; from module.md:16–43, 68–77, 106–135, act-1 items 1–4 and act-2 items 1–4 and 6; new: hear a location and place a person on a simple map.
- L29.2 “Give a city and street”: give a simple home or work location; from module.md:45–66, 79–102, 150–167, 224–242, act-1 items 5–10, act-2 items 5 and 7–8, and act-4 items 1–6; new: an address card and an exchange based on it.

Kept: The common **в/у** and **на** chunks, including **в Україні**. | Improved: Work from a short exchange and a place card before discussing endings. | Dropped: School-case helper questions, the neighbor’s grammar aside, and direction testing here.

Prerequisites / reorder: The clock lesson gives ordinal time chunks. Teach the floor expression as a fixed address detail before using it, or omit it here. Teach **біля пошти** as a map chunk in P30.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P29-D1 | pedagogy | where-is-it/module.md:21–29, :49–54, :82–87, :136–144; where-is-it/activities.yaml:285–309 | The first exchange has eight turns. Later models add a landmark relation and floor, then the workbook checks a direction contrast before its lesson. | OHO 2, 4, 10; Standard §4.2.3.3 | Use two short location exchanges, teach the address chunks in context, and move the destination contrast to P31. |

#### P30 my-city -> 1 lesson

Lessons: L30.1 “Show someone your neighborhood”: locate useful places on a small map; from module.md:15–80, 83–125, 129–150, 179–200, act-1 items 1–8, act-2 items 1–8, and act-3 items 1 and 3–6; new: listen and label a map, then describe a second map aloud and in writing. Reuse P33’s neighborhood paragraph as a later example.

Kept: The home-area scene and the mini-map output. | Improved: Choose a small set of map places and teach **біля парку** as a whole chunk. | Dropped: Act-4’s hypothetical outing, the disconnected symbols paragraph, and the extra spatial forms from the productive core.

Prerequisites / reorder: P29 supplies static locations. Keep **поруч із площею** and **далеко від дому** at recognition or defer them, since their case patterns are outside this lesson’s job.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P30-D1 | pedagogy | my-city/module.md:77, :129–162; my-city/activities.yaml:147–206 | A static map lesson switches to a hypothetical destination question before P31, while its map list introduces several different case frames. | OHO 2, 3, 5 and 12 | Ask learners to place or locate a real object on the map. Retain one worked landmark relation. |

#### P31 where-to -> 2 lessons

Lessons:

- L31.1 “Say where you’re going”: give a destination with a familiar place noun; from module.md:23–46, 76–123, act-1 items 1–8, act-2 items 1–8 and 10, and act-3 groups 1–2; new: a location-to-destination map task with a spoken and written answer.
- L31.2 “Going on foot or by transport”: choose the movement verb and name the destination; from module.md:18–21, 49–70, 125–162, 175–190, act-2 item 9 and act-4 items 1–6 after repair; new: two audio cues with route cards and a personal errand response.

Kept: The paired static and destination examples and the two short exchanges. | Improved: Start from meaning and use the case term after the contrast. | Dropped: The **бачу кого? що?** detour and past-tense repair in W4 item 4.

Prerequisites / reorder: P29’s static place phrases precede both lessons. Keep **Степане** incidental or use an already taught greeting until P42.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- |
| P31-D1 | pedagogy | where-to/module.md:96–123; where-to/activities.yaml:364 | A direct-object diagnostic interrupts destination practice, and a past-tense event sentence enters the repair set before P48. | OHO 2, 4 and 14; Standard §4.2.3.2.2 | Use the same place on two map cards and move or replace the past-tense item. |
| P31-D2 | activity key | where-to/activities.yaml:223–231 | Act-4 item 6 asks for “by train,” but the keyed Ukrainian only says the speaker is traveling to Odesa. | Prompt and key; OHO 12–13 | Remove “by train” here. Test the train phrase after P32. |

#### P32 transport -> 2 lessons

Lessons:

- L32.1 “Say how you get there”: name the means of travel; from module.md:18–45, 79–121, act-1 items 1–8 and act-3 items 1–6; new: choose a means from a recording and say how you travel.
- L32.2 “Buy a train ticket”: ask for a ticket and understand the key reply; from module.md:49–75, 123–135, act-2 items 1–6 and act-4 item 6 as later passenger practice; new: a mock ticket with one-way/return, price, time and track choice.

Kept: **автобусом**, **на метро**, and the ticket-window exchange. | Improved: Give **квиток до Львова** and **колія третя** as supported chunks. | Dropped: The Boryspil bus number and the before-teaching route-command drill. Move its useful commands to P33.

Prerequisites / reorder: Recycle P22 clock time and P31 destinations. Give price as a supported listening chunk or draw on L39.1 before asking learners to produce new price forms.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P32-D1 | pedagogy | transport/module.md:79–140; transport/activities.yaml:233–274 | The learner must distinguish means, vehicle location, route commands and station language in one pass. W1 grades extended commands before P43. | OHO 2, 3, 9; Standard §3.7 | Keep conveyance and ticket tasks separate. Reuse commands as learned chunks in P33. |
| P32-D2 | fact | transport/module.md:20–29; transport/activities.yaml:16 | A real Boryspil airport is paired with an uncredited bus number seven. The airport’s published Kyiv example identifies route 322. | [Boryspil airport route information](https://kbp.aero/avtobusy-boryspil-kyyiv-boryspil/) | Use a clearly fictional route card with a number on it. |
| P32-D3 | activity key | transport/activities.yaml:343–351 | W4 item 2 conflates following a bus with traveling on it. Its keyed repair also has the learner say twice that they are on the same bus. | The prompt and key; OHO 12–14 | Put **Де ви?** and **Чим ви їдете?** in two separate turns and give a clear scene. |

#### P33 around-the-city -> 1 lesson

Lessons: L33.1 “Ask for and follow directions”: follow a two-step route and give one back; from module.md:23–55, 95–123, 178–205, act-1 items 1–6, act-3 pairs 1–5, and act-6 items 1–2, 4 and 6; new: an unseen second map, recorded instructions, and a partner route note.

Kept: The stranger exchange and straight/right/left contrasts. | Improved: Move the first scored item after the model. Use **до** and the commands as fixed route chunks. | Dropped: The duplicate neighborhood job from this lesson. Move module.md:131–168 and act-5 items 1–4 to P30 for recycling.

Prerequisites / reorder: P30 map words, P31 destination and P32 travel means. Teach and rehearse the fixed commands here before general imperative formation in P43.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P33-D1 | pedagogy | around-the-city/module.md:25–33, :54–55, :131–168 | The first direction drill precedes the dialogue, and a second neighborhood-description job competes with the route. | OHO 3, 9 and 13 | Model a route on a map first and give a worked item. Reuse the neighborhood material with P30. |
| P33-D2 | activity key | around-the-city/activities.yaml:242–268 | Act-6 items 3 and 5 key only **як?** although **чим?** also asks about the means. P32 itself teaches **Чим їдеш? Автобусом.** | transport/module.md:121; OHO 13 | Accept either question where the answer fits, or ask the learner to choose a vehicle on a route map. |

#### P34 where-from -> 2 lessons

Lessons:

- L34.1 “Where are you from?”: exchange country and city of origin; from module.md:29–66, 102–142, act-2 items 1–4 and 6, act-3 items 1–6 after repair, and act-4 pairs 1–7; new: a name badge, guided pair exchange and own answer.
- L34.2 “Where are you coming from?”: report departure from a familiar place; from module.md:68–100, 111–142 and 205–232, act-1 groups 1–3, act-2 item 5, act-4 pair 8, and W6 pair 6; new: a three-point map with one spoken and one written departure.

Kept: Origin versus current home, and **з роботи / зі школи**. | Improved: Provide origin cues for the scored answers and retain a short set of place names. | Dropped: Productive demonym and compass lists. Reuse selected terms in a later identity or geography lesson.

Prerequisites / reorder: P29–33 supply place and direction. Add the P28 **з/із/зі** listening lesson after L34.2 for recycling. Use learner-chosen or source-verified names.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P34-D1 | pedagogy | where-from/module.md:31, :147–205, :228–232 | The first sort tests source before the source dialogue. Demonyms and compass words become a second syllabus, and the recap requires demonyms. | OHO 2, 3, 8 and 11 | Start with the student meeting. Keep country, city and departure as the core of the two lessons. |
| P34-D2 | activity key | where-from/activities.yaml:96–124 | Act-3 items 2–6 use statements such as **Анна ___** that can describe origin or current location. Several alternatives make valid sentences. | Printed stems and options; OHO 13 | Use **Звідки Анна?** or give a badge showing origin and current home separately. |

#### P35 checkpoint-places -> 1 lesson

Lessons: L35.1 “Give someone a city route”: combine location, destination, origin and transport in one familiar map exchange; from module.md:26–57, 65–100, 312–347, act-1 items 1–8 and act-2 items 1–6; new: an unseen map built from old places and a short written route. This is a review lesson. Every retained productive form comes from P28–34.

Kept: The three-question map and the city-note idea. | Improved: Use one short present-tense route, an audio version, and a new map with known language. | Dropped: The grammar reteach, the long Odesa call, and any exercise requiring new Odesa landmarks or later tense forms.

Prerequisites / reorder: After L28.3. Reuse **тут/там** from P30, **туди** from P32, and any **звідти** needed in the review only if it was practiced in L34.2.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P35-D1 | pedagogy | checkpoint-places/module.md:251–301; checkpoint-places/activities.yaml:123–137 | The Odesa dialogue has 13 turns, new landmarks and **була / буде**. Act-4 item 3 adds **випив**. These introduce material before P48–50. | OHO 10–11; P48 and P50 source order | Rebuild the scene with practiced places and present tense. Use act-4 items 1–2 and 4–6 only with a revised, familiar setting. |
| P35-D2 | language | checkpoint-places/module.md:260, :279 | The speaker directly addresses Luka with the dictionary form **Лука**. | `verify_words` words Лука, Луко → masculine given-name nominative and vocative; `query_ulif_records` words Лука → masculine **Лука́ / Луко́** | Use **Луко** if retaining the name, or use a previously taught address. |

#### P36 food-and-drink -> 2 lessons

Lessons:

- L36.1 “Say what’s for breakfast”: identify familiar foods and say what is on a breakfast table; from module.md:38–66, 129–149, 237–246, act-1 pairs 1–16 selectively and act-2 pairs 1–8; new: a picture/audio breakfast menu and a personal breakfast answer.
- L36.2 “Choose a drink with or without something”: state a drink preference with a practiced chunk; from module.md:193–235, 305–329, act-3 items 1–6 after repair; new: an audio choice, a marked order card, and the learner’s own request.

Kept: The breakfast exchange, **Смачного!**, and the high-utility drink chunks. | Improved: Put a small set of food words in each scene and visibly credit the cultural example. | Dropped: The second full menu cycle, extended ingredient and drink inventories, and the long interference list. Reserve the eating/drinking patterns and café service for P37–38.

Prerequisites / reorder: Reuse **Я хочу** from P18. Treat drink modifiers and any changed noun in an early request as fixed chunks until P37. Teach **Олено** later or use an already familiar greeting.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P36-D1 | pedagogy | food-and-drink/module.md:70–133, :137–246, :276–329 | Food naming, meal verbs, preferences, ordering, and several inflection patterns arrive together. The old vocabulary file has 65 entries. | OHO 2, 3 and 8; census P36 | Give each cut one small productive set. Consolidate the meal verbs in P37. |
| P36-D2 | activity key | food-and-drink/activities.yaml:93–99 | Act-3 item 5 accepts **без молока** and rejects **з молока** among the options, but the stem gives no preference cue. It tests which chunk is well formed, rather than a meaningful with/without choice. | Printed item; OHO 12–13 | Give a picture or spoken preference, offer two valid full chunks, and score the meaning. |
| P36-D3 | fact | food-and-drink/module.md:70–102, :371 | The family recipe and cultural claim have no visible source at point of use. Learners can read the ingredient list as a universal recipe. | UNESCO’s inscription documents Ukrainian borscht cooking and multiple versions. [UNESCO](https://ich.unesco.org/en/RL/-01852) | Introduce it as one family’s recipe and credit the cultural claim there. |

#### P37 i-eat-i-drink -> 2 lessons

Lessons:

- L37.1 “Say what people eat and drink”: ask and answer about a meal with practiced verb forms; from module.md:46–85, 94–123, 126–184, act-3 pairs 1–8 and act-4 items 1–8; new: hear and report a person’s meal before giving your own.
- L37.2 “Change the food word when needed”: express a direct object in a familiar meal phrase; from module.md:186–249, 253–276, act-1 items 1–8, act-2 items 1–6, and W4 pairs 1–8; new: a worked label-to-sentence pair and a written lunch note.

Kept: The food transformations and the October repairs that preserve the requested object. | Improved: Teach the verb frames before scoring noun changes. | Dropped: Duplicate form-selection sets and the unrelated service command from active practice.

Prerequisites / reorder: P36 supplies the menu words. L37.1 can use a few object chunks whole before L37.2 teaches the contrast.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P37-D1 | pedagogy | i-eat-i-drink/module.md:87–92, :126–198; i-eat-i-drink/activities.yaml:2–60 | The first drill assesses direct objects before the dedicated presentation, while the module teaches two verb tables and object endings together. | OHO 2, 3 and 13 | Teach and hear the verbs first. Score object changes after a worked contrast. |
| P37-D2 | language | i-eat-i-drink/module.md:273–276, :324 | The prose offers **Я хочу пити** as a correction of a sentence specifically asking for water. The workbook correctly preserves the object. | `query_cefr_level` query пити → verb; `verify_words` words воду → accusative of вода; i-eat-i-drink/activities.yaml:384 | Use **Я хочу воду** for the repair. Teach **Я хочу пити** as its own message. |

#### P38 at-the-cafe -> 2 lessons

Lessons:

- L38.1 “Order at the counter”: order a drink or food and choose here or to go; from module.md:41–81, 110–206, act-1 pairs 2–3 and 7–9, act-2 items 1–8 selectively, and act-4 items 1–6 after the model; new: an audio menu exchange and a personalized order.
- L38.2 “Ask for the bill and pay”: get the bill and specify payment; from module.md:83–108, 214–242 and 252–274, act-1 pairs 1 and 4–6, and act-3 items 2, 3, 5 and 8; new: read a bill, respond to a payment prompt, and write a short café message.

Kept: The two practical exchanges and repaired object items such as **цей борщ** and **цей чай**. | Improved: Shorten to natural turns, model one ordering frame first, and provide different menu and bill cues. | Dropped: The tipping rule, blanket labels for competing café expressions, and culture-quiz items.

Prerequisites / reorder: P37 supplies objects. Recognize before producing prices. Teach the cost forms in L39.1 before expecting new totals here. Keep later-tense service phrases as supported recognition or replace them with already taught frames.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P38-D1 | pedagogy | at-the-cafe/module.md:41–155, :297–323 | Recommendation, ordering, size, takeaway, bill, payment and praise all compete for production. The model also uses future and past before those chapters. | OHO 8–10; P48–50 order | Make one order and one payment lesson. Use a short supported exchange with one customer decision in each. |
| P38-D2 | language | at-the-cafe/module.md:284–295 | A repair table treats preferred wording, unattested forms and attested vocabulary as the same kind of error. | `verify_words` words трубочка → attested; `query_sum20` word трубочка → mirror entry; `search_heritage` query кофе → historical witness. For на винос, `search_style_guide`, `search_text` source_file antonenko-davydovych-yak-my-hovorymo, `search_ua_gec_errors`, and `search_heritage` → no matching verdict. | Teach **із собою**, **соломинка**, and **кава** as the scenario’s models. Keep any repair that checks a taught form and has a defensible key. |
| P38-D3 | fact | at-the-cafe/module.md:105–108, :208–212 | The ten-percent tip and the restaurant-speed generalization have no visible support. | at-the-cafe/resources.yaml:1–14; owner’s credit rule | Cut both claims. Keep the practical check and payment language. |

#### P39 shopping -> 2 lessons

Lessons:

- L39.1 “Ask and recognize the price”: ask the price and select the correct price label; from module.md:136–169 and 109–134, act-1 items 1–8 and act-2 items 1–8; new: spoken price labels and one fictional checkout total.
- L39.2 “Buy a stated quantity”: ask for a product and quantity, then pay; from module.md:40–77, 79–108, 190–223, act-4 items 1–7, and W2 items 1–8; new: a shopping-list task with an audible reply and a written order.

Kept: Singular/plural price contrasts, the repaired shopping contexts, and a few reusable quantity chunks. | Improved: Make availability and quantities refer to a visible list. | Dropped: The optional clothing extension and store trivia from the scored core.

Prerequisites / reorder: Numbers from P11, foods from P36–37, payment from P38. Teach L39.1 just before L38.2 if the café task expects active price talk.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P39-D1 | pedagogy | shopping/module.md:172–228; shopping/activities.yaml:140–215 | Where to shop, degree comparisons, quantity, payment and clothing branch away from the market job. The repaired store quiz is still answerable largely from world knowledge. | OHO 5, 8 and 12 | Make the visible list and price sign drive what the learner asks and buys. |
| P39-D2 | fact | shopping/module.md:58–65 | The buyer requests two kilograms at 35 plus one at 40. The cashier says 75, which prices one kilogram of each. | Listed values give `2 × 35 + 40 = 110`. | Set the total to 110 or change the order to one kilogram of each. |

#### P40 people-around-me -> 2 lessons

Lessons:

- L40.1 “Name a person you see or know”: ask **Кого?** and say one person as a direct object; from module.md:35–64, 128–212, act-1 items 1–8 as recall, act-2 items 1–5, 7–8 and 10, and act-4 pairs 1–8; new: a photo information gap.
- L40.2 “Refer back to someone”: use a taught object pronoun when the listener knows who is meant; from module.md:67–89, 215–228, 242–255, W1 items 1–6 selectively and W6 item 3; new: hear two named people, say who you know, and write one follow-up sentence.

Kept: **брата / маму**, the photo context, and the agreement repairs. | Improved: Use **бачити / знати** for the clean object contrast. | Dropped: Full patronymic production, the wedding-role list, and age/name repairs from this unit.

Prerequisites / reorder: P37 supplies the thing-object contrast. Model **мій брат → мого брата** as a chunk before asking for it. Earlier name and family lessons do not supply a productive patronymic system.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P40-D1 | pedagogy | people-around-me/module.md:67–126, :215–228; people-around-me/activities.yaml:361–367 | Patronymics, wedding vocabulary, a full object-pronoun list, and a perfective introduction promise pile onto singular object marking. | OHO 2, 8 and 9 | Teach noun objects from a photo first, then a short pronoun follow-up. |
| P40-D2 | language | people-around-me/module.md:164–205, :245; people-around-me/activities.yaml:103, :124 | **чекати лікаря** is a useful phrase but a poor diagnostic of accusative. The form can coincide with genitive and the verb has more than one construction. | `query_sum20` word чекати → mirror use with кого, чого and на; Standard §4.3.1 gives **Чекайте на нас!** | Use **бачу лікаря** to demonstrate the case. Present a wait phrase as a whole expression. |

#### P41 checkpoint-food-shopping -> 1 lesson

Lessons: L41.1 “Shop, then order lunch”: complete a short buying and ordering sequence with familiar language; from module.md:65–112, 148–176 and 238–258 selectively, act-2 items 1–10, act-3 items 1–8 after repair, and act-4 pairs 1–8 selectively; new: a second price card and a short spoken and written order. This is review of P36–40. Replace the first-use forms before scoring.

Kept: The market-to-café thread and **борщ / брата** as a quick contrast. | Improved: Cut the story to a small actionable exchange. | Dropped: The 88-entry recap glossary as a learning list, new partitives, and course-preview questions.

Prerequisites / reorder: Review only taught service phrases, quantity chunks and names. Swap the surprise meeting and waiter’s past/future lines for already modeled language.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P41-D1 | pedagogy | checkpoint-food-shopping/module.md:93–95, :139–140, :194–214, :233–257 | The checkpoint adds an introduction construction, partitive examples, vocative **Олено**, and forms such as **візьмемо** before their lessons. W1 also asks about the course. | OHO 5, 10 and 11; checkpoint-food-shopping/activities.yaml:234 | Keep one market-to-café exchange using the taught present, order and payment chunks. |
| P41-D2 | activity key | checkpoint-food-shopping/activities.yaml:152–158 | Act-3 item 4 needs a quantity but gives no amount or unit in the prompt. The intended kilogram comes from convention or memory of the model. | Printed gap and options; OHO 12–13 | Give the quantity on a shopping list or in the seller’s preceding turn. |
| P41-D3 | language | checkpoint-food-shopping/module.md:284–292 | The repair table marks a valid polite question as bad and treats payment in another currency as a language error. | `verify_words` words могли, дати, рахунок → attested; Standard §4.3.1 distinguishes communicative intent and sentence form; the October YAML already adds a concrete ₴ cue at :451 | Keep the concise A1 request as a model. Keep the currency cue if the exercise is about reading a price. |

#### P42 hey-friend -> 2 lessons

Lessons:

- L42.1 “Greet a friend by name”: address someone in a familiar exchange; from module.md:45–80, 118–157, 164–216 selectively, act-2 items 1–8 and act-3 items 1–10 selectively; new: hear a name and respond directly to its bearer.
- L42.2 “Address someone politely”: open an exchange with **пане / пані** and a practiced name; from module.md:219–249, 268–311, W4 groups 1–3 and W5 items 1–8 selectively; new: role cards distinguishing a friend, a stranger and a named adult.

Kept: The about/to contrast and the October register cues. | Improved: Teach a few names per scene and rehearse the whole address. | Dropped: The ending-class quiz as a primary task, unneeded patronymics, and the copied greeting as a distractor.

Prerequisites / reorder: P5–6 introductions and family language. Teach P43 requests after the polite greeting and treat any retained requests here as fixed.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P42-D1 | pedagogy | hey-friend/module.md:43–67, :139–153, :160–249; hey-friend/activities.yaml:175–198 | Sorting precedes hearing the forms. Three ending classes, kinship terms, diminutives and formal names crowd the practical address job. | OHO 3–5, 8 and 10; Standard §4.2.1.1 | Cut familiar and polite address separately. Have learners greet an actual role or name, including in a short written greeting. |

#### P43 please-do-this -> 2 lessons

Lessons:

- L43.1 “Make a polite request”: address a stranger or group and ask them to do one thing; from module.md:35–64, 122–155, 179–199, act-1 items 1–8 selectively, act-4 items 2–3 and 5–6, and W1 items 2, 4 and 6; new: listen and act, then give a new instruction.
- L43.2 “Ask a friend to do something”: use a matching familiar request with a name; from module.md:66–95, 162–177, 229–237, act-2 items 1–8 and W1 items 1, 3 and 5; new: substitute an action on a role card and write a short message.

Kept: The paired **ти / ви** commands and the revised prompts that specify the requested form. | Improved: Give one job and one addressee per turn. | Dropped: Scored **хай**, inclusive imperatives and the sports equipment list. Keep **Ходімо** as a fixed invitation for P51.

Prerequisites / reorder: P42 supplies address. P33’s directions remain practiced chunks and do not require a conjugation lesson earlier.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P43-D1 | pedagogy | please-do-this/module.md:96–119, :201–219; please-do-this/activities.yaml:395–435 | Forms labeled recognition-only become scored repairs. The items require first- and third-person patterns after teaching second-person requests. | OHO 2, 9 and 14; Standard §4.2.4.2 | Score second-person requests. Reuse the fixed invitation later and move productive third-person commands to A2. |
| P43-D2 | language | please-do-this/module.md:166–175, :218 | The table pairs **дивитися → дивись** with the example **Подивись**, and the repair presents **доповідай** as a form of **доповісти** without naming the change of lemma. | `query_pravopys` topic 116 → §116 note 1 identifies **доповідай** as from **доповідати**; `verify_words` words доповідай, доповіж → distinct lemma and aspect | Keep example and source lemma aligned. Drop the specialist repair from A1. |

#### P44 linking-ideas -> 3 lessons

Lessons:

- L44.1 “Add something or offer a choice”: use a short menu or plan to add an item or offer alternatives; from module.md:46–75, 150–172, 197–214, act-1 items 1 and 5–8 and W1 items 1 and 5; new: listen to a choice and make a short list.
- L44.2 “Say what’s different”: link two contrasting facts; from module.md:76–125, 173–196, act-1 items 2–3 and W1 items 2–3; new: compare two people’s schedules with a spoken and written contrast.
- L44.3 “Give a reason”: explain one short decision with **бо** or **тому що**; from module.md:219–256 and 273–292, act-3 items 1–6 after repair and W1 items 4 and 6; new: hear two plausible reasons and give one of your own.

Kept: The food, day and travel settings, and the short reason models. | Improved: Put examples before connectors and practice meaning before punctuation. | Dropped: Terminology-only questions and the scored **щоб**, advanced repair and future-form material.

Prerequisites / reorder: P28 supplies **і/й**. Use known time and weather language for contrasts. Replace the untaught perfective future in the wrap-up with a present-tense plan or move it to P50.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P44-D1 | pedagogy | linking-ideas/module.md:44, :129–256; linking-ideas/activities.yaml:328–338, :376–396 | The first drill spans several relationships before teaching. The workbook then scores past agreement, purpose clauses and other material beyond this cut. | OHO 2–5 and 14; Standard A1 §4.3.2 and A2 §4.4.2 | Teach and practice one relationship per cut. Move scored purpose clauses to A2. |
| P44-D2 | activity key | linking-ideas/activities.yaml:127–168 | Act-3’s key alternates **бо** and **тому що**, though both can express each given reason. The distractors make the intended answer apparent without testing meaning. | Standard §4.3.2 gives both; OHO 12–13 | Accept both or ask which reason belongs to a pictured situation, then let learners supply the connector. |
| P44-D3 | language | linking-ideas/activities.yaml:338, :396–399 | The repeated-**і** repair removes the repetition and presents the single-conjunction style as the only solution. | `query_pravopys` topic 158 → §158 I.2 specifies punctuation with repeated conjunctions | Supply a punctuation-only repair if that is the task. Keep the simplified list as another valid style. |

#### P45 when-and-where -> 1 lesson

Lessons: L45.1 “Confirm where or when”: request or confirm a practical meeting detail using familiar question words and a small set of ready phrases; from module.md:46–110, 150–152, 176–189, 199–223, act-1 items 3, 5–6 and 8 and act-4 items 1 and 3; new: an appointment slip, a recorded clarification and a written confirmation.

Kept: Direct **Де? / Коли?** and a supported **Скажи, коли…** model. | Improved: Teach by comparing actions the learner takes in an exchange. | Dropped: Productive clause classification, generalized **що** reporting, and drills on **відколи**, **поки** and **відтоді**. Give the broader indirect and reported constructions to A2.

Prerequisites / reorder: P19 questions, P22–23 time, P29 place, and P43 **скажи / скажіть**. P47 can reuse the fixed clarification phrases.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P45-D1 | pedagogy | when-and-where/module.md:140–180, :224–254; when-and-where/activities.yaml:63–121, :273–288 | Terminology, indirect questions, fact reporting and later temporal clauses share one lesson and are scored. | Standard A1 §4.3.1 gives ready request models. A2 §4.4.2 explicitly includes embedded place and fact clauses. OHO 2 and 5. | Keep one clarification exchange with fixed phrases. Move the productive grammar to A2. |
| P45-D2 | activity key | when-and-where/activities.yaml:56–62, :231–258 | A bare **Скажи, ___ нове кафе** leaves the intended detail unstated. A plausible exchange could ask where it is or when it opens, given a suitable complete prompt. | OHO 12–13; time items :21 and :42 already model disambiguating replies | Give each prompt a map cue, time cue, or actual reply. |
| P45-D3 | language | when-and-where/module.md:142–150, :195–223 | The explanation calls both earlier clauses equal, including the **бо** reason clause, and blurs linking adverbs with the conjunction **що**. | Standard §4.3.2 identifies **бо** as subordinate. `search_text` query сполучні слова де коли → Волкова/Масло p.184 distinguishes linking words and conjunctions. | Show the practical pairs and their commas. Use the correct distinctions in later teacher notes. |

#### P46 holidays -> 2 lessons

Lessons:

- L46.1 “Write a holiday greeting”: choose an occasion and write a short greeting plus wish; from module.md:52–84, 152–189, act-2 items 1–4 and W1 items 1–5 after repair; new: a worked card, a recorded greeting and an original card.
- L46.2 “Say what your family does on a holiday”: answer one question about a practice with a familiar holiday phrase; from module.md:85–149, 193–224, 231–268, act-3 items 1–6 and act-4 items 1–4 after revision; new: match two short personal recordings to activities, then describe one real or fictional tradition.

Kept: The cards, **Великдень**, and the Ukrainian winter vocabulary with visible sources. | Improved: Use family examples and a credited calendar card. | Dropped: The meta declaration, history digression, and scored recall of recognition-only winter terms.

Prerequisites / reorder: P42 supplies direct address. Keep the greeting and wish constructions whole. Give calendar dates as reference information unless the learner needs them to select a card.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P46-D1 | pedagogy | holidays/module.md:50, :195–249; holidays/activities.yaml:240–270 | The date match-up comes before the calendar and the workbook grades the winter-cycle vocabulary presented as recognition. | OHO 3, 5 and 9; `query_cefr_level` query щедрівка → B1 | Start with a greeting. Use winter vocabulary as supported cultural recognition. |
| P46-D2 | language | holidays/module.md:297–304; checkpoint-communication/module.md:241 | **Ми святкуємо на Різдво** can say when people celebrate. The repair turns the date into the object of the verb without setting the intended meaning. The same table presents a valid Christmas greeting as bad. | `verify_words` words святкуємо, на, різдва → attested; `query_ulif` word різдво → **Різдва** in the paradigm. [State archive greeting](https://tsdahou.archives.gov.ua/2025/12/25/shhaslyvogo-rizdva/) | Specify the meaning in the first item. Accept **Щасливого Різдва!** as an independent greeting. |
| P46-D3 | activity key | holidays/activities.yaml:148–154 | W1 item 2 hangs **щасливого Різдва** after an existing **З**. It teaches rejection through construction of a malformed distractor. | Greeting attestation above; OHO 13 | Test the full greeting, or explicitly target the form after **З**. |
| P46-D4 | fact | holidays/module.md:197–229, :255–272 | The calendar basis and the distinction between the songs are not credited where the learner sees them. The workbook turns a cultural example into an exclusive rule. | The published law and UINP sources support the dates and the identity of **Щедрик** as a щедрівка. [Law text](https://zakononline.ua/documents/show/520158___756009) · [Day of Unity](https://uinp.gov.ua/tegy/den-sobornosti) · [UINP on Shchedryk](https://old.uinp.gov.ua/historyday/13-grudnya-0) | Credit dates on the calendar and the song beside the example. Ask what a named family does in its model. |

#### P47 checkpoint-communication -> 1 lesson

Lessons: L47.1 “Ask for help preparing a greeting”: address a partner, make a known request, clarify one detail and write the card; from module.md:66–94, 150–186 and 220–228 selectively, act-1 items 1–3 and 5, act-2 items 1–4 after revision, act-3 items 2–3 and 6 if already taught, and act-4 pairs 1–6; new: a private role-card detail and the learner’s own message. This reviews P42–46. Use the definite inventory from those cuts.

Kept: The holiday card as a purpose for speaking and writing. | Improved: Use a short exchange with words already taught. | Dropped: The second school-fair scene, the grammar summary and readiness quizzes.

Prerequisites / reorder: Use only requests carried from P43 and clarification phrases retained in P45. Replace **заходьте**, **плакати** and **ярмарок** in scored material unless the build can point to prior practice.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P47-D1 | pedagogy | checkpoint-communication/module.md:68–74, :150–216; checkpoint-communication/activities.yaml:28–48 | The long scenes add a fair, equipment and further requests while reviewing several functions. | OHO 8, 10 and 11; `query_cefr_level` query плакат → B2, ярмарок → B1 | Use known tasks and objects. Keep at most one short clarification inside the card activity. |
| P47-D2 | pedagogy | checkpoint-communication/activities.yaml:251–293 | W3 asks whether the checkpoint introduces grammar and W4 asks learners to identify skill names. | OHO 5 and 11 | Replace with an audible request the learner must follow, then a request and greeting they make themselves. |

#### P48 what-happened -> 2 lessons

Lessons:

- L48.1 “Say what you did yesterday”: choose the regular past form that fits the speaker or subject; from module.md:47–78, 114–154 and 177–209, act-1 pairs 1–8, act-2 items 1–6 selectively, and act-3 items 2–4; new: listen for the actor, answer in your own voice, and write a matching past sentence.
- L48.2 “Say where you were”: use **був / була / було / були** with familiar locations; from module.md:177–185 and 260–281, act-3 item 2 as a model and W2 agreement items selectively; new: explicit paired models and a short location exchange. Preview an already familiar reflexive verb as a fixed past pair before P49.

Kept: The regular gender/number contrast and parallel examples. | Improved: Separate regular formation from the high-frequency **бути** forms. | Dropped: Future repairs and rare stem traps from this lesson.

Prerequisites / reorder: Present verbs and static location come first. A1 Standard §4.2.4.1 includes regular past, selected reflexive forms and past **бути**. A2 expands the verb inventory, including full additional patterns such as **пити**. Keep isolated useful forms as explicit A1 chunks where needed.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P48-D1 | pedagogy | what-happened/module.md:213–241; what-happened/activities.yaml:229–267 | A regular-past lesson scores a future auxiliary and an irregular stem, while a terminology question occupies the first quiz slot. | OHO 2, 5, 9 and 14 | Move the future repair to L50.2 and build regular form practice around who did the action. |
| P48-D2 | language | what-happened/module.md:116–164, :229–237 | “Remove **-ти** and add the ending” is framed broadly, then the model uses **йшов**, reflexives and invariant-looking stems that require more information. | `query_pravopys` topic 115 → §115 covers distinct indicative formations; Standard §4.2.4.1 lists regular, reflexive and **бути** examples | Restrict the recipe to the demonstrated verbs. Show supported fixed pairs for the others. |

#### P49 yesterday -> 1 lesson

Lessons: L49.1 “Tell the order of your day”: tell a short past sequence with one consistent first-person voice; from module.md:27–89, 135–185, 205–289, act-1 items 1–6, act-2 items 1–5 and act-4 items 1–3; new: listen and order a second day, complete a scaffold in your own voice, then write it.

Kept: The time spine and the parallel speaker models. | Improved: Use a few regular verbs and explicitly rehearse any new fixed past pair. | Dropped: The police-witness narrative from the core, plus the metalanguage quiz. The useful emergency report idea belongs to P54.

Prerequisites / reorder: P48 supplies past agreement, **бути**, and one reflexive pair. P25 supplies routine vocabulary. Keep these everyday aspect choices as models. A2 can compare open-ended actions and completed events more systematically.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P49-D1 | pedagogy | yesterday/module.md:12–20, :91–131, :207–268; yesterday/activities.yaml:122–138, :249–312 | The lesson says the verbs are familiar, then asks learners to control several new reflexive, perfective and irregular past pairs, plus a separate witness narrative. | OHO 2, 3 and 9; Standard §4.2.4.1 | Center the sequence task on a few previously modeled verbs. Rehearse any new high-frequency pair before the learner’s own retell. |

#### P50 what-will-happen -> 3 lessons

Lessons:

- L50.1 “Say where you’ll be”: use future **бути** for one familiar place or event; from module.md:101–132 selectively and 139–155, act-1 pairs 1–6; new: an audible appointment/location exchange with the future forms as full utterances.
- L50.2 “Say what you’ll do”: use future **бути** plus one familiar imperfective infinitive; from module.md:33–99, 137–186, 190–259, act-2 items 1–6, act-3 items 1, 3–4, and W6 items 1–7; new: listen to two plans and give a personal one.
- L50.3 “Say what you’ll finish or be able to do”: use a small set of independently modeled perfective future chunks; from module.md:157–160 as the bridge; new: a short result-oriented exchange using Standard examples such as **зможу**, **скажете**, or **прочитають**.

Kept: The compound-future table and the repaired finite-versus-infinitive items. | Improved: Explain the scope of the pattern through the examples, then practice a few A1 perfective chunks separately. | Dropped: The fortune-teller scene and the claim that perfective future is wholly for later.

Prerequisites / reorder: Reuse P48–49 time signals. Put L50.3 before P51’s invitations. A2 expands productive perfective future and aspect contrasts. These cuts need no synthetic imperfective future requirement.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P50-D1 | pedagogy | what-will-happen/module.md:101–132, :157–160, :287–316 | The module meets the compound-future job but defers the Standard’s selected perfective futures wholesale. Its only standalone **бути** context is mixed with a long prediction scene. | Standard §4.2.4.1 lines 710–719; OHO 2 and 10 | Give each of the three patterns a short practical context. |
| P50-D2 | language | what-will-happen/module.md:139–144, :251–276 | “After **буду** use an infinitive” is broader than the compound pattern. The same module contains **будеш щасливий**, with no second verb. | Standard §4.2.4.1; `verify_lemma` lemma сказати → **скажете**, lemma прочитати → perfective future paradigm | State that this pattern uses an imperfective infinitive. Keep standalone **бути** and selected perfectives in their own models. |

#### P51 my-plans -> 2 lessons

Lessons:

- L51.1 “Say when you’ll do it”: give one plan with a day and time; from module.md:38–108, 150–169, 189–215 and 248–264, act-1 items 1–5 and W4 items 1–3 after simplification; new: listen and mark a calendar, then write one dated plan.
- L51.2 “Arrange a time together”: invite someone and accept or decline with one short reply; from module.md:109–141, 170–183, 216–234, act-2 pairs 1–5, act-3 items 2–4, and act-4 groups 3–4; new: two conflicting calendars and a short confirmation message.

Kept: The group-chat decision and polite refusal. | Improved: Distinguish events, actions and availability with examples. | Dropped: Day-order recall, duplicate morphology items and competing invitation formulas from the productive set.

Prerequisites / reorder: P22–23 clock and weekday chunks, P45 clarification, L50.1–3 future forms. Keep invitations as whole phrases. A2 can generalize choices among perfective plans and other aspect patterns.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P51-D1 | pedagogy | my-plans/module.md:23–31, :74–141, :170–183 | The text calls the invitation familiar, then requires several invitation forms and availability replies alongside a calendar lesson. **Давай зустрінемося** also conflicts with P43’s instruction about **давай**. | OHO 8–10; please-do-this/module.md:244–254 | Pick **Ходімо** and one acceptance/refusal pair. Recycle the selected future chunk from P50. |
| P51-D2 | language | my-plans/module.md:48, :107, :176, :222, :278; my-plans/vocabulary.yaml:33–36 | The acceptance phrase uses **з** directly before initial **з**. At :222 it also answers a question about having a plan as if an invitation had already been offered. | `query_pravopys` topic 25 → §25 models **із** before a single initial sibilant; `verify_words` words задоволенням, із → both attested | Use **Із задоволенням!** after an actual invitation. Answer the planning question with a plan. |
| P51-D3 | activity key | my-plans/activities.yaml:280–311 | W6 requires the compound future for plans, yet item 7 correctly leaves **я маю урок** in a present-tense schedule after changing the weekday form. | Printed instruction and correction | Give item 7 a weekday-preposition instruction or use a sentence that targets the compound future. |

#### P52 my-story -> 1 lesson

Lessons: L52.1 “Tell your story in three time frames”: give a past fact, a present fact and a future plan; from module.md:11–20, 33–66, 133–187 and 204–230, act-1 items 2–4, act-2 items 1–5 and act-3 pairs 1–6; new: a short spoken profile and a written three-line profile with a fictional option.

Kept: The **раніше / зараз / далі** timeline and the gender-paired examples. | Improved: Use one short profile, with **народився / народилася** explicitly learned as a pair before use. | Dropped: The extended biographies, specialized travel expressions and “English-style name” aside.

Prerequisites / reorder: P34 origin, P48–50 tense, and P44 reason phrases if the learner adds one.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P52-D1 | pedagogy | my-story/module.md:71–111, :195–202; my-story/activities.yaml:7–13 | The three-time-frame job expands into childhood, reasons, careers and travel. The first exercise uses **був студентом** before the learner has a supported biographical predicate model. | OHO 2, 3 and 10; `query_ulif` word жити → past **жив / жила́** for the simpler frame | Start with one taught past place, one present fact and one plan. Give optional biographical chunks a worked example. |

#### P53 health -> 2 lessons

Lessons:

- L53.1 “Say what hurts”: report one location or symptom and ask for a doctor; from module.md:36–75, 143–217, act-1 items 1–4, act-2 pairs 1–8, and act-4 items 1–3; new: a brief clinician audio prompt, a body/symptom card, an own-voice report and a written intake line.
- L53.2 “Ask for help at a clinic or pharmacy”: ask for a location or communication help and understand the reply; from module.md:77–109, 222–275, act-3 groups 2–3 and W3 items 1–4; new: use a known symptom and request repetition or slower speech. If retaining the allergy disclosure from P54, model it here before any practice.

Kept: **У мене болить…**, **Мені потрібен лікар**, **Мені погано**, and the communication-repair phrases. The temperature, cough and runny-nose models can stay as short, supported symptom chunks. | Improved: Give clinician prompts and answers in a natural sequence. | Dropped: The pill-and-drops shopping basket from the scenario used to teach urgent help.

Prerequisites / reorder: P29 place, P33 directions and P43 polite requests. Teach L53.1 before the emergency call so learners can describe a symptom.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P53-D1 | pedagogy | health/module.md:34–48, :77–121; health/activities.yaml:21–27 | The first scored gap introduces a measured temperature before it is modeled. The main doctor exchange has ten turns, and the pharmacy scene changes the job to selecting products. | OHO 3, 8, 10 and 13; Standard §3.10; `query_cefr_level` query кашель and нежить → A2 inventory | Model one measured symptom before testing it. Retain clinically useful chunks with glosses and rehearse a short report. |
| P53-D2 | pedagogy | health/activities.yaml:112–130, :234–263 | One check has five true answers. The translation activity only selects options, so its title overstates speaking practice. | YAML keys and OHO 3, 12 and 15 | Use an audible question and recorded response. Require the learner to produce one short intake sentence. |
| P53-D3 | language | health/module.md:155–164, :298–305 | The body table glosses **живіт** narrowly as “stomach,” and the repair table marks some usable speech as bad when teaching a preferred chunk. | `verify_words` words голова, болить, є, нежить → attested forms; `verify_stresses` words живіт → **живі́т**. The intended model is explicit in the lesson. | Gloss **живіт** as belly/abdomen in the reporting context. Teach the short symptom frame as the default and use a genuine agreement slip for repair. |

#### P54 emergencies -> 3 lessons

Lessons:

- L54.1 “Ask a bystander to call”: get help, name the incident and ask someone to call; from module.md:98–139, 179–204, 213–226, act-1 items 1–2 and 5–6, act-2 pairs 1–5 and act-4 items 1 and 4; new: choose the request from an incident card and say it aloud.
- L54.2 “Give the dispatcher the incident and location”: report what happened, where and the immediately relevant condition, then answer identity or callback questions; from module.md:46–96, 234–275 and 325–355, act-1 items 3–4, act-3 items 1–6 after replacement, W3 items 1–4 and W4 items 1–3; new: a recorded dispatcher prompt, a fictional address/callback card and a spoken read-back. Use different prompt orders in practice.
- L54.3 “Report a missing passport”: give one routine loss statement and basic details at a police desk; from module.md:140–175 and 259–275, act-4 item 2 only as a distinct theft scenario, W4 items 1–2 and W6 item 4; new: a short reception exchange and a simple practice form. Use the same identity chunks in the new setting.

Kept: **Допоможіть!**, the call and location frames, and the distinction between **Викличте швидку / поліцію** and asking someone to dial. | Improved: Give the exact location or landmark and relevant condition first, complete the callback in the simulation, and respond to the dispatcher’s actual question. | Dropped: A predetermined dispatch outcome, origin as expected call information, and routine pharmacy or passport tasks from the urgent call.

Prerequisites / reorder: P29–34 place, P43 requests, P48 past and P53 symptoms. Reuse P53’s slower-speech, repetition and language-assistance phrases. A short exact address and a usable landmark are separate pieces of information.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P54-D1 | pedagogy | emergencies/module.md:46–96, :140–175, :279–313 | The 11-turn emergency model, walk-up request, police form and pharmacy scenario compete for recall. The first call gives an unfinished callback and combines the actual condition with a low-priority car-damage detail. | OHO 8, 10 and 15; [MOH dispatcher guidance](https://moz.gov.ua/uk/ekstrena-medichna-dopomoga-scho-ce-koli-nadaetsja-chi-potribno-za-nei-platiti) | Model and rehearse one call with a street or landmark, what happened, what the caller can observe, and a complete fictional callback. Keep passport reporting separate. |
| P54-D2 | fact | emergencies/module.md:10–20, :49, :59, :181–189, :231–232; emergencies/resources.yaml:1–8 | The number table lacks a usable point-of-use credit. The model presents a fixed dispatcher greeting and response and tells learners one problem sentence is enough. | DSNS confirms 112, 101, 102, 103 and 104. MOH asks callers to describe condition, give precise location or landmarks and answer follow-up questions. [DSNS contacts](https://bezpeka.dsns.gov.ua/contacts) · [MOH dispatcher guidance](https://moz.gov.ua/uk/ekstrena-medichna-dopomoga-scho-ce-koli-nadaetsja-chi-potribno-za-nei-platiti) | Credit the number table in place. Teach **аварійна газова служба** for 104, use a clear incident cue for each number, and leave the dispatcher’s instructions responsive to the scene. |
| P54-D3 | activity key | emergencies/activities.yaml:99–107 | Act-4 item 3 keys calling **103** from “I don’t have a phone,” without a medical problem in the stem. | Printed stem and key; [DSNS contacts](https://bezpeka.dsns.gov.ua/contacts) | Supply a medical emergency cue before scoring that request. |
| P54-D4 | language | emergencies/module.md:319–323; emergencies/activities.yaml:284–291 | The text marks **паспорта** outright wrong while the repaired workbook already uses an unambiguous wrong form, **паспортом**. | `verify_words` words паспорта, паспорт → **паспорта** has genitive and tagged accusative variant, and **паспорт** has ordinary accusative; `query_ulif` word паспорт → its paradigm gives **паспорт** in the accusative | Keep **Я загубив / загубила паспорт** as the regular model. Use the workbook’s clear mis-case as the scored slip. |

I checked the usable lines in both health modules by function. Keep the bystander requests, incident and injury reports, location and landmark frames, name and callback answers, and slower-speech requests. For gas, a concrete observation such as **Тут пахне газом** gives more information than the service name alone. For injury, retain **Є постраждалий** and **Людина не рухається** as observations when true of the scenario. **Мені погано / Людині погано** can open a report and should lead to a follow-up about the condition. Keep **Мені потрібен лікар**, the pain and allergy statements, and routine pharmacy requests in their respective settings. `verify_words` returned 47/47 in the focused emergency form batch, including **пахне**, **газом**, **викличте**, **подзвоніть**, **потрібна**, **швидка / швидку**, and the communication-repair forms. ULIF corroborated **подзвоніть** and the **поліцейський / поліцейська** paradigm. The National Police provides independent usage evidence for **поліцейська**. [MOH dispatcher guidance](https://moz.gov.ua/uk/ekstrena-medichna-dopomoga-scho-ce-koli-nadaetsja-chi-potribno-za-nei-platiti) · [National Police usage](https://npu.gov.ua/news/politseiska-mama-dvokh-syniv-i-chempionka-ukrainy-z-pauerliftynhu-istoriia-ofitserky-sluzhby-osvitnoi-bezpeky-z-rivnenshchyny)

#### P55 a1-finale -> 2 lessons

Lessons:

- L55.1 “Run an errand in Ukrainian”: complete one short city errand with a second person; from module.md:36–54, 69–88, 107–148 selectively, act-3 pairs 1–9 selectively and W1 items 1–4; new: an unseen familiar map or receipt and a short spoken exchange.
- L55.2 “Tell someone about your day and tomorrow”: send a short message linking one past event, the present and one plan; from module.md:158–197, 267–294, act-1 items 1, 3 and 5–7, act-2 items 1–8 selectively, and W6 items 1–5; new: an own-voice message and a short written version for a real or fictional recipient.

Kept: The one-day storyline, the short transport clarification and the final written model’s time sequence. | Improved: Make both lessons transfer tasks using familiar language and fresh inputs. | Dropped: The course-completion conversation, the A2 preview, and the compulsory ten-sentence retell.

Prerequisites / reorder: Both cuts are review. Reuse P29–33 for city travel, P38–39 for the transaction, P48–52 for the timeline, and P53–54 for a familiar help prompt. Replace **круасан**, **Лавра**, and any new souvenir or route wording in scored content unless it was explicitly taught earlier.

| id | class | where (file:line) | what is wrong | evidence | fix |
| --- | --- | --- | --- | --- | --- |
| P55-D1 | pedagogy | a1-finale/module.md:37–41, :221–253, :279–294; a1-finale/activities.yaml:56–62, :166–174 | New words, course talk and tense labels compete with transfer. The fixed ten-sentence output also stretches a task that can be demonstrated in a short message. | OHO 5, 8, 10–11 and 15; `query_cefr_level` query круасан → A2, Лавра → B2 common-noun reading | Use only the practiced vocabulary in two short tasks, with a scaffold for the learner’s own message. |
| P55-D2 | fact | a1-finale/module.md:69–75 | “One station” is presented for a real metro destination without a starting station. | The city identifies Khreshchatyk as part of the Khreshchatyk–Maidan transfer and describes service by named sections. [Kyiv city metro notice](https://kyivcity.gov.ua/news/u_kiyevi_vidnovleno_rukh_chervonoyu_gilkoyu_metro_pozdi_sliduyut_bez_zupinki_na_stantsiyakh_maydan_nezalezhnosti_khreschatik_dnipro_gidropark_klovska/) | Give a credited map and a named origin, or use a fictional map whose stop count is visible. |

#### Earlier-module snapshot comparison

- **My family, P6.** Use current `origin/main` as the base. `git diff 18e6b86bae origin/main` gives no prose, vocabulary or resource delta here. The current workbook fixes false rejection of **Я маю брата** and tests actual case or agreement slips. Keep those repairs and the bilingual scaffolding. Split the photo, possession and possessive work as needed. In the retained text, `verify_stress` on **ме́не**, **те́бе** and **Ка́тя** points to **мене́**, **тебе́** and **Катя́** in the checked contexts. `query_ulif` word Катя corroborates the latter. See my-family/module.md:3, :26, :53 and my-family/activities.yaml:213–267.
- **Special signs, P3.** Use current prose and repaired activities, and recover the pre-upgrade line-break models at the point where line breaking is taught. The current model distinguishes **я/ю/є** after a vowel, after a consonant and after **ь**, and explains why hearing **[й]** alone cannot determine apostrophe placement. The snapshot’s `module.md:173–190` adds usable prepared transfer examples. Replace any remaining terminology quiz with listening, reading, copying and saying words. `verify_stresses` words Слово́, апо́строф → **Сло́во** and a dual-stress **апо́стро́ф** entry, with `query_sum20` word апостроф corroborating the dual form. See special-signs/module.md:38–69, :105–133, :174–208.
- **Things have gender, P8.** Use current prose and October-repaired activities. The prose, vocabulary and resource files match the snapshot. The current workbook accepts both genders of **собака** and fixes exercises that treated optional **є** as an error. `verify_lemma` lemma собака returns masculine and feminine readings. Keep the useful room objects and move the literary gender diagnostics out of active practice. At things-have-gender/activities.yaml:379, use the translation reading **пере́кладом**. `query_ulif_records` words переклад → **пере́клад** for language translation and **перекла́д** for the mining sense.

#### Unresolved Ukrainian items and failed lookups

- **In-range form or usage, three items.** `<!-- VERIFY -->` **Юкі** as a transliteration without the original name spelling, P34. `<!-- VERIFY -->` **чеклист** as an editorial spelling, P35. VESUM misses that spelling and marks the attested **чекліст / чек-лист** forms colloquial. `<!-- VERIFY -->` **на винос** as a café usage judgment, P38. The requested style and heritage checks returned no matching verdict. The cut can use the attested lesson model **із собою**.
- **PULS coverage, 84 contextualized keys.** `<!-- VERIFY -->` Англія, Андрій, бариста, буханка, в, вважати, ввечері, вдень, вдома, вчитель, вчителька, вчити, вчитися, гей, грн, дістатися, діти, Дніпро, допізна, екстрений, з, зате, здоров'я, зі, і, Іван, із, Італія, іти, й, йти, кав'ярня, Канада, Карпати, касирка, Київ, киянин, киянка, конус, Львів, львів'янин, львів'янка, м'ясний, м'ясо, м'яч, магніт, Максим, Марія, милозвучність, Надія, Німеччина, Одеса, одесит, одеситка, Олена, перевірка, підсумок, Польща, приміряти, продавчиня, рік, Сергій, сітка, соборність, соломинка, США, Тарас, у, Україна, українець, українка, учора, фінал, Франція, Харків, харків'янин, харків'янка, Хрещатик, христовий, Христос, чайові, щедрувати, Яна, Японія. These are level lookups with missing or wrong-sense coverage. The Standard and the taught inventory decide what each cut requires.
- **Snapshot stress, seven items.** `<!-- VERIFY -->` **О́ля**, **Ма́рку**, **Марко́**, **Софі́я**, **його́ / Його́** in the name frames, **ві́тряний**, and **цьо́му**. The stress oracle returned pending or contextually unresolved readings. Review these when regenerating display stress.
- **Sources availability.** `query_grac` returned `unavailable` for the cached concordance of **на винос** and frequency of **чеклист**. The other Sources calls returned lookup outcomes. `web.open` could not load the linked Rada Labor Code page or the legacy police 112 article. The audit used the published law text, UINP, DSNS and MOH pages cited above. The initial local rule lookup, YAML extraction, temporary text views and mistyped Git abbreviation were recovered within the read-only audit.

## Appendix C: driver spot check of audit Ukrainian claims (turn-a1-23, claude-opus-5-5, outside the GPT family of both audits)
Date: 2026-12-07 00:20-00:23Z. Tools: sources MCP verify_stresses (one batch of 13), query_ulif Катя (paradigm), verify_words (one batch of 5).

| claim (audit id) | tool result | verdict |
| --- | --- | --- |
| подру́га wrong, по́друга (A P5-D3) | verify_stresses подруга: ulif ok по́друга | confirmed |
| Звуки́ wrong, Зву́ки (A P7-D3) | verify_stresses звуки: ulif ok зву́ки | confirmed |
| пра́вильний (rule sense) (A P8-D4) | verify_stresses правильний: ambiguous, ulif #1 пра́вильний, #2 прави́льний | confirmed form; sense split per audit's query_ulif |
| пере́клад (translation) (A P8-D4, B snapshot) | verify_stresses переклад: ambiguous пере́клад #1 / перекла́д #2 | confirmed form; sense split per audit |
| пастки́ nom/acc plural (A P8-D4) | verify_stresses пастки: пастки́ Nom/Acc Plur; па́стки Gen Sing | confirmed |
| вмива́ється (A P20-D1) | verify_stresses: ulif ok вмива́ється | confirmed |
| прокидаєся absent (A P20-D1) | verify_words: NOT FOUND | confirmed |
| живі́т (B P53-D3) | verify_stresses: ulif ok живі́т | confirmed |
| мене́, тебе́ (B snapshot P6) | verify_stresses: ulif ok мене́, тебе́ | confirmed |
| сім'я́ family (A P4) | verify_stresses: override сім'я́ | confirmed (seed sense сі́м'я not re-checked) |
| Лука́ masc name, vocative Луко́ (B P35-D2) | verify_stresses: Лука́ Masc PROPN; Луко́ Voc Masc | confirmed |
| собака masc and fem (A P8-D3) | verify_words: noun:anim:m and noun:anim:f | confirmed |
| паспорта also accusative variant (B P54-D4) | verify_words: v_rod and v_zna:var | confirmed |
| задоволенням attested (B P51-D2) | verify_words: found | confirmed (the із rule itself is Pravopys §25, not re-checked) |
| займенники Cyrillic attested (A P5-D2) | verify_words: found | confirmed |
| Ка́тя wrong, Катя́ "corroborated by query_ulif" (B snapshot P6) | verify_stresses Катя: source trie (fallback, not ULIF) Катя́; query_ulif Катя: headword катя́ is an interjection (вигук), a homonym, not the name | REJECTED: homonym error. Name stress stays VERIFY (audit-a lists it unresolved). Tool note: the stress trie gives a wrong reading for this given name. |

Denominator: 16 claims sampled from 24 language defects (A 9, B 15); 15 confirmed, 1 rejected.
