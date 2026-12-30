# The word list of the A1+ course

The list has 1,505 words for the 114 lessons of the accepted outline: 1,053 to use and 452 to understand.
It is a draft until the independent Ukrainian review approves it. The findings of the first round are worked in.

| File | What it holds |
| --- | --- |
| [`words-by-lesson.md`](words-by-lesson.md) | The readable page. Written from the tables; do not edit it. |
| `words.tsv` | One row a word: where it is new, where it returns, meaning, stress, level, sources, doubts. |
| `lessons.tsv` | The outline: number, unit, title, example sentence, lesson or review, and what it teaches. |
| `standard-exceptions.tsv` | Words of the State Standard's lists that are not in the course, each with the reason. |
| `check_words.py` | Checks the list. `--self-test` plants errors that must be caught. `--page` writes the page. |

## How the words were chosen

1. Every word of the topic and intention lists of the State Standard 2024 for A1. The 79 word forms left out
   are headings of the Standard, names in its examples, and `прибори`, which VESUM does not recommend
   (the course has `столові прилади`).
2. The A1 words of PULS that fit a lesson situation: 861 of its 962 A1 entries are covered. The rest are mostly
   school and grammar terms, second forms of a word already taught, and words that no lesson situation needs.
3. Words the lesson situations need, compared by frequency in GRAC. 69 words to use are B1 or B2 in PULS.

No textbook's word list was copied. Only totals were compared: a common A1 minimum list has 1,001 words,
one A1 textbook has 1,656.

## Rules of the table

- **Returns.** A word to use returns in at least three later lessons: the unit review, soon after it is new,
  and again in a later unit with the same topic. A script planned this, so a lesson writer may swap a return for
  a better place as long as the check still passes. The words of unit 14 have too few lessons left. They are
  marked `A2`: they return at the start of A2.
- **Load.** A lesson brings back at most 44 words, a review at most 77 (Unit 4, because of the hundreds).
  Most need only one line of practice.
- **By ear.** In lessons 1-6 a word with a letter not yet taught is marked `ear`. The learner hears it first.
- **Closed sets.** The table marks the lessons that teach numbers, days, months or hours. A set is
  taught whole, so these lessons may have more words to use than the others.
- **Forms.** `lemma` is the VESUM headword when the course teaches another form (`відчинено`, `навушники`).
  `also` has the feminine, a second form, or a plural the learner needs at once (`діти`, `люди`, `очі`).
- **Two words, one spelling.** `мати` ("mother", "to have") and `ніж` ("knife", "than") have two rows each.
- **Verb pairs.** `verb impf` and `verb pf` carry the aspect. The English does not say "once" or "often" for it.

## Sources

- VESUM: every word and every second form. ULIF: stress, and the short meaning where it has one.
- ULIF gives the short meaning of 140 words. The others were looked up in СУМ-20, then in ВТС, in that order;
  `meaning_source` says which one has the word; the script does not compare the senses. When it is not ULIF,
  `ulif_entry` is cited for the stress only and `ulif_gloss` is empty.
- The English was compared with two Ukrainian-English dictionaries.
- Stress that ULIF does not give comes from the project's stress oracle, the orthoepic dictionary or СУМ-20.
- ULIF allows two stresses for 24 words of the list. The list takes the project's override (`та́кож`, `за́вжди`), else
  the first form in the orthoepic dictionary (`ді́вчина`, `че́рга`). Six words are not in it and keep both marks:
  `ко́штува́ти`, `смі́ття́`, `ма́бу́ть`, `за́три́мка`, `зали́ши́ти`, `виши́ва́нка`. Both stresses are correct.
- Антоненко-Давидович: `знаходитися` ("to be situated") and `відкривати`, `закривати` (a door) were
  taken out for this reason. The course teaches `відчиняти` and `зачиняти`. `відкрити` and `закрити` are to
  understand, for a suitcase, eyes or an account.
- Better words were taken for `вид` (`краєвид`), `відправлятися` (`вирушати`) and `жарко` (`спекотно`).

## Doubts

| Word | Doubt |
| --- | --- |
| `вай-фай` | VESUM and PULS have it, but no source gives its stress, so none is marked. To read only. <!-- VERIFY --> |

`поліціянт` is colloquial (СУМ-20). `поліцейський` and `поліцейська`, the official forms, stand beside it: VESUM marks
them as bad, but the law and PULS use `поліцейський`, so the learner must recognise them. To speak, the learner uses
`поліція`. The A2 of this row is the PULS level of `поліцейський`; PULS does not have `поліціянт`.

## Rules for the text

- **The reader is a grown-up.** The text uses the normal term and explains it once in a plain sentence: a syllable is a
  *syllable*, with `склад` beside it, never a "beat". No nursery words, no pet names for letters, no cheering.
- **Handwriting and italics are taught from Lesson 1, never optional.** Every A1 lesson that brings new letters teaches
  their handwriting and shows them in italics, because printed italics have the shapes of handwriting (`т`, `и`, `п`, `д`,
  `г`) and learners who never wrote by hand struggle to read them (Anna Ohoiko teaches handwriting from the start too).
  The block `guide` stands directly before a handwriting practice, after one short paragraph. For each letter it shows
  where the pen starts, the order and direction of the strokes, the height against the lines, the join with the next
  letter and one usual mistake beside the right form. Two or three joined words follow. The practice and the teaching
  part link to each other (`guided: true`).
- **A letter is taught in the form of the Ukrainian school.** Compare it with a Ukrainian copybook, name the copybook in the
  plan of the lesson, and draw the letter yourself. Then `letterStrokes.ts` gets the form and `letterGuides.ts` the arrows and
  the texts; the lesson only names its letters: `letterGuides('П', 'Р')`.
- **Conversations.** Follow [Dialogues](../../docs/best-practices/dialogues.md). Mark actions where they happen.

## What is checked in each lesson

The `teaches` column in [lessons.tsv](lessons.tsv) selects the checks and the teacher's questions.
It follows the [outline](outline.md). A lesson can have several entries separated by semicolons.
For example, lesson 29 has `conversation; grammar: accusative of things`. Lesson 26 has `review`.
The lesson plan gives the details. Of 114 lessons, 93 are ordinary lessons, 14 are reviews and
seven teach letters or handwriting.

| The lesson teaches | What to check |
| --- | --- |
| All lessons | Can a beginner solve each exercise with the words and forms taught so far? Check the key, feedback, spelling, stress, dictionary forms and possible Russianisms. Check the language and length against the unit. The word table schedules later practice. |
| Grammar | Show one new point in a situation before explaining it. Have learners use it in sentences. Look for forms taught too early. |
| Conversation | Read the [whole scene](../../docs/best-practices/dialogues.md). Keep the right form of address. Give the learner a turn. |
| A closed set | Include every member and practise each by ear and in writing, including those met earlier. |
| Letters or handwriting | Check example words, handwriting, italics and the letters needed for each exercise. |
| Review | Introduce no words or grammar. Bring back the unit's words and grammar. Finish with the task the unit promised. |

Give the main passage the section ID `main-text`. The check counts Ukrainian words in its prose and
dialogue lines, including one-letter words. Lesson 1 uses its original `hello` section. The five
length bands come from the outline. The share of Ukrainian letters in the lesson prose is printed
for guidance. Units 1–6 keep English directions, units 4–6 have bilingual teaching headings and familiar
instructions switch to Ukrainian from unit 7. The teacher judges the explanations against the unit.

A `closed set` entry names the members by their `word` in `words.tsv`. A `TypeWords` dictation
can cover both listening and writing. The check uses the dictionary readings of inflected answers.
Run the course checker and the teacher’s automatic checks before the reading. The teacher receives the questions for the selected kinds,
the unit sequence, and the grammar and words taught earlier.

## Computer voices

Keep recordings by people. Look first for Anna Ohoiko, then on Wikimedia Commons.
When no suitable human recording serves, use [Google Gemini TTS](https://ai.google.dev/gemini-api/docs/speech-generation).
In lessons 1–9, give each person one voice and one model for the whole lesson. Use both for every conversation and single line, including the part marked “You”.
From lesson 10 on, keep the same voice and model whenever a person returns. Record the choice in [persons.tsv](persons.tsv) with the first lesson it applies to and a sample file under `site/public`. Leave a choice open until the listening test settles it.
Never use `gemini-3.8-flash-lite-tts` or `gemini-3.1-flash-tts-preview` for a person in the story. The reader says single words and phrases in Leda’s voice on `gemini-3.1-flash-tts-preview`.
The storyteller uses Leda. A person must check Leda’s lines in the text, where the check cannot tell the reader from someone in the story.
Nazar is Achird and Olha has a voice made for this course, both on `gemini-3.8-flash-tts`. The credit of such a voice says “made for this course”; the registers carry its identifier. Gacrux sounds like a man on the 3.8 models.
Order each whole conversation in one take. With one speaker, `gemini-2.5-flash-preview-tts` sometimes reads the directions aloud. Order two takes of a single line on that model.
Gacrux usually sounds like a man beside Puck, as in lessons 1, 2 and 9. She sounds right beside Leda or Sulafat.
In a scene with Gacrux, use Leda or Sulafat for an unnamed “You”, visitor or child. Use Leda for an unnamed “You” speaking to Puck.
When Nina must speak with Andrii, order three whole takes and have the listener choose.
[Google lists 30 January 2027](https://aistudio.google.com/docs/deprecations#audio-preview-models) as the earliest shutdown for the 2.5 preview TTS models.

To tell two people in a scene apart with your eyes closed, choose voices at least three semitones
apart or a man and a woman. Gacrux is 6.5 semitones below Leda. Zephyr and Leda have the same pitch.
Use a new voice only after the course owner has heard a sample. Add the choice to `persons.tsv`
before ordering a batch. Each line should sound warm and alive. Request another take if it
sounds sad or flat, even if the words and stress pass. Never use HolosTTS for A1.

| Person | Start the style instruction with this sentence |
| --- | --- |
| Storyteller | Tell a warm, lively story, pointing out a small discovery to a friend. |
| Olena | Speak with a bright, playful smile as you show a friend what you see. |
| Nina | Sound curious and eager, as if exploring a picture with a friend. |
| Dad | Speak with a warm, gently amused smile as you look at a family photo together. |
| Mariia | Sound friendly and interested as you work something out with a classmate. |
| Andrii | Sound cheerful and encouraging as you share a discovery with a classmate. |
| Mum | Speak warmly as you help someone in the family. |
| Exercises | Speak clearly and encouragingly to a beginner. |
| Magazine editor, Olha | Speak with warm interest as you meet someone new. |
| Nazar, other named men | Speak warmly and clearly in keeping with the scene. |
| Vira, Nina Melnyk | Speak with friendly interest as you get to know someone. |

Read the scene to identify the speaker. If the line needs a particular delivery, add a
short cue after the opening sentence, such as “Greet a friend you’re delighted to see”
or “Ask with a hint of surprise.” Finish with the shared instruction below.

> Speak natural standard Ukrainian, clearly and a little slowly for beginners. Keep the marked stress. Let questions rise on the word in focus and statements fall. Pause briefly between sentences. Say only the supplied text.

Follow the [ordering instructions](../../docs/runbooks/computer-voice.md#2-order-a-whole-conversation) to prepare the scene or `lines.json`.
Use the [listening checklist](../../docs/runbooks/computer-voice.md#4-check-each-take) before installation. Keep the lesson’s spelling, stress marks and punctuation
in a separate text field. For a question and its answer on one button, one reader says both with a short pause.

Keep a `recordings.tsv` beside `voices.tsv` in the plan folder for the lesson that owns the MP3.
After installing the files, run `.venv/bin/python -m scripts.a1_course.recordings add recorded.jsonl --take TAKE.wav`
for each chosen take. It registers standalone phrases, whole conversations and their cut lines.
Write a two-speaker credit as `computer-Leda and computer-Puck`, in speaking order, in the lesson data and any matching
`voices.tsv` row. Find the recordings of one model with `list --model NAME`.
Before ordering, read the learner’s part aloud. Does it use the words the title and picture
promise and the lesson just taught? A greeting and thanks alone won’t practise asking for a drink.

### A conversation in one take

1. Number the raw takes `NAME-1.wav`, `NAME-2.wav` and so on. The cutter treats a standalone phrase as one line.
2. `python -m scripts.a1_course.takes JOBS.json FOLDER OUT` cuts every take. It needs the letter model that the sound check uses, in the cache of the machine.
3. The model hears when each letter of the known text is spoken. The cut lies in the longest quiet between two lines, never in a pause inside a line.
4. `OUT/lesson-NN/` gets the whole take as `conversation-NAME.mp3` and each line as `FILE.mp3`: 24 kHz, 96 kbit/s, speech at −19 dB, one gain for the whole take, up to 60 ms of its own quiet before a line and 200 ms after it. Nothing is joined, stretched or faded.
5. A take is refused, writes no file and is recorded again when a line or word is missing, doubled or too much, a line is much too short or long, a woman clearly speaks for a man or a man for a woman, or less than 100 ms of quiet lies between two lines. Nobody repairs it by hand.
6. `OUT/takes.jsonl` says for each take: ok, refused or unclear, why, the cuts, how sure each cut is (0 to 1), the middle pitch of each line, and in `listen` what a person should hear again.
7. Prefer the good take with fewer doubts and surer cuts unless the ordering rules call for the listener to choose. Use `--take NAME=2` to choose by hand. Refused takes are never used. An unclear take needs a listener’s approval and manual selection.
8. `--listen DIR` packs the takes in use for a listener, up to seven files in a pack, with `lines.md`, which also names the doubts. `--check-cuts` draws `OUT/cuts-1.png` and so on: look at them once.
9. The program cannot tell two women apart, and it does not judge the tune. Before anybody listens, run `.venv/bin/python -m scripts.a1_course.pairs JOBS.json OUT TAKE.wav`: it says whether two women or two men sound different enough. A man who plays a boy sounds like a woman: it only names such lines for the listener.
10. The limits were set on 47 drafts of 27 December 2026: it refused the 7 that a listener had found wrong, called 1 unclear and passed 39. In copies of the good ones it found every line taken out (40 of 40) and every line said twice (40 of 40). Of 120 lines in talks of a man and a woman it called 2 unclear and refused none; said by the other person it would refuse 107 of them, call 12 unclear and miss 1. Each talk was judged by weights found without it.

## How a lesson is made

The exact ordered workflow and its proof records live in [`plans/workflow/a1.json`](../workflow/a1.json). A step without
its record stops any step that depends on it. Removing a step or making it optional requires a link to the owner's decision.

Owner readings and workflow decisions link one full GitHub comment URL (`#issuecomment-<ID>` or `#discussion_r<ID>`)
with an explicit non-negated owner approval line naming the page and fingerprint (or workflow file and step). Because
automated workers currently post under the same GitHub login as the owner, `scripts/review/teacher_read.py` rejects
GitHub App posts and agent-attributed comment bodies, but full login-level separation would require a separate bot
account. To stamp `sound_check_run` provenance in `receipt.json`, the reviewer runs `--receipts` on the configured
main server (`LEARN_UKRAINIAN_SERVER_ROLE=main-server`).

| Step | Who |
| --- | --- |
| 1. Gather the sources for the unit in `sources/unit-NN.md`, using its two-digit number | course planner |
| 2. Plan what the lesson teaches, what learners already know and what comes next | course planner |
| 3. Write the text and exercises and build the hidden page using the site's exercise types | Claude Opus |
| 4. Edit the English and tone, propose any Ukrainian changes and record the edits in the lesson's `edit-notes.md` | Astra |
| 5. Run every check that fits what this lesson teaches with `scripts/a1_course/check.py` and `scripts/review/teacher_read.py check-a1`, then repair what the checks find | the writer |
| 6. Try Anna Ohoiko's free recordings first, then Wikimedia Commons, then our own computer voice. Check the sound. A model given only a transcript cannot count as a listener. | sound worker |
| 7. Read the finished page as a teacher, section by section, using the private tutor instructions, lesson plan and phone images | Gemini Neon |
| 8. Check the Ukrainian against the dictionaries | Sol |
| 9. Repair each confirmed problem from both readings or record evidence for declining it in `plans/teacher-reads/` | page worker |
| 10. Check each repair again until the problem is resolved | the reader who raised the point |
| 11. Review the finished page as a learner on a phone and computer, try every exercise right and wrong, play every recording and give the independent review of record | a different Gemini Neon reviewer |
| 12. Freeze and publish the lesson after the final reading, once all publication checks pass | publisher |
| 13. Check the public page and record the result with `record-live` | Gemini Neon |
| 14. Read the lesson after it goes public | the owner |

For step 7, `scripts/review/teacher_read.py prepare --parts` writes one order for each group of
sections. Each order includes every exercise item, tiled phone pictures, the plan, prior and next lessons and standing decisions. Ask whether a heading or English explanation could
be mistaken for a grammar term or mislead a beginner. In spoken exercises, check the learner’s turns
against the title and picture. Does the learner actually say the new words, or only greet someone
and thank them? Report doubts about the plan separately. Sound is checked
in step 6. Only the fingerprint of the private tutor instructions goes in the repository.

Before step 12, CI checks the teacher record and the sound receipt.
If the owner needs to decide a question about lesson content, add an unchecked item to the lesson ticket to hold
publication, route it through `claude-cto` and close it once the owner answers. Clear `owner_question` in the
teacher record once the answer is in. Notes in `about_plan` go on the list for the next edition of the plan
and do not hold publication.
The publisher checks open conditions with a fresh copy of the issue, PR and all pages of review threads.
`gh pr view` omits threads. A missing list stops publication, and an empty list means there are no threads.
Set `issue` and `pr` to their numbers and `out` to a private scratch directory outside the checkout.

```bash
set -e
gh issue view "$issue" --json title,body > "$out/issue.json"
gh pr view "$pr" --json number,title,body,headRefOid,reviews,comments,files > "$out/pr-fields.json"
gh api graphql --paginate -F pr="$pr" -f query='
  query($pr: Int!, $endCursor: String) {
    repository(owner: "learn-ukrainian", name: "learn-ukrainian.github.io") {
      pullRequest(number: $pr) {
        reviewThreads(first: 100, after: $endCursor) {
          nodes { isResolved path }
          pageInfo { hasNextPage endCursor }
        }
      }
    }
  }' --jq '.data.repository.pullRequest.reviewThreads.nodes' > "$out/thread-pages.json"
jq -e --slurpfile pages "$out/thread-pages.json" '
  if ($pages | length) > 0 and all($pages[]; type == "array")
  then . + {reviewThreads: ($pages | add)}
  else error("Missing review thread data") end
' "$out/pr-fields.json" > "$out/pr.json"
.venv/bin/python -m scripts.review.teacher_read check-conditions \
  --pr-json "$out/pr.json" --linked-issues
```

**Replacing even one word recording** makes step 6 and every later step outdated, even when the text
fingerprint stays the same. Run `.venv/bin/python -m scripts.a1_course.check N --receipts` for lesson N.
The new receipt records `sound_recorded_at` and renews only step 6. Repeat steps 7–13 in order.
Record the new teacher reading time with `--recorded-at`. A lesson on the
pre-check list must leave that list when its sound changes. The live check for a previous publication
stays on file until the new page is public. Check the new page then and record the result with `record-live`.

**The final review** comes after all repairs. The reviewer goes through the built page like a learner, at 390 and 1440 px:
reads all of it, does every exercise once right and once wrong, plays every sound and looks at every picture. A reviewer
without a browser gets pictures of every part, the sound files with their words, and the results of the exercises from a
browser run. The review answers four questions: what would a learner stumble over, what is wrong, what is dull or childish,
and may the page go on. When something changes afterwards, the reviewer looks at that part again.

A person judges whether a lesson is good. The machine finds the mistakes that can be described.
**When a reader finds such a mistake, it becomes a check in the same week**, with a planted fault in
`tests/a1_course` that proves it.

```bash
npm --prefix site run build:shell
.venv/bin/python -m scripts.a1_course.check      # every lesson; add a number for one
```

The browser part is `npm --prefix site exec playwright test e2e/a1-lessons.spec.ts`; CI runs it with the other
browser tests. At 390 and 1440 px, by day and by night, it finds a cover without a picture, a word that is cut,
covered or outside the screen, a lost picture, pale letters, labels in another language and errors of the page. It
does each exercise once right and once wrong.

The command prints one line for each fault. CI runs it after each build of the site. It finds
a lesson by its folder `site/src/data/a1/lessons/lesson-NN` and its page `a1/lesson-NN` (or hidden `preview/a1-lesson-NN`).

| Checked | Rules |
| --- | --- |
| Text | no production notes, no descriptions of sounds, no orders outside an exercise, no Ukrainian directions in units 1-6, no syllable called a beat |
| Course | title and number as in `lessons.tsv`; complete letter cards; only letters already met |
| Exercises | one right answer, a key that agrees with the recording, feedback for each answer, no answer shown before |
| Handwriting | a teaching part directly before each practice of joined letters, with every letter that is practised alone and two or three words |
| Links | each link and video opens (outside addresses are asked once, with `--receipts`); a letter card has the video of its own letter |
| Sound | credit the source and licence on the page and name computer voices; each phrase plays one unbroken file; no file is silent, cut, joined, late or much louder than its neighbours; up to five words may stay in print with a reason in `voices.tsv` |
| Sounds | each recording clearly says its word: no і for и, no и for і or е, no а for a weak о, no hard ґ for г, no soft consonant before е or и, no missing end; two words that an exercise asks to tell apart by ear differ clearly and are said by one speaker |
| Conversations | each line has one recording that holds the whole line, so none is glued from several and none stays only in print. The check reads the speaker on the page and the model in the file’s `recordings.tsv`. Each person keeps one voice and model in the lesson and follows `persons.tsv` from lesson 10. Two people of one conversation have two voices, the learner’s part too, and two of the same sex must also sound different. The pitch of one person does not jump by more than six semitones. A conversation has a speaker in the first cell, is a `talk` exercise, or stands without names in an exercise as a question and an answer |
| Ukrainian | each form is in VESUM, each stress is one the dictionaries give, no Russianism; the words `words.tsv` gives this lesson, and none it gives a later one, unless an earlier lesson with new letters gave exactly that form with its meaning on a letter card, a word card or in a word list; a position such as “at the end” is no meaning |
| Stress in a sentence | the stress the phrase asks for: `у ме́не` but `мене́ зва́ти`, `два бра́ти` but `брати́`. Where the phrase moves the stress, the lesson prints the mark at least once |

**New recordings.** A lesson checked by number, revised or given a new receipt may play only Anna Ohoiko’s
recordings from her site, the publisher’s own unchanged PodorozhiUA files listed by SHA-256 in `PODOROZHI_WHOLE`
(`scripts/a1_course/sound.py`), a person’s recording on Wikimedia Commons whose row in `voices.tsv` gives the file page
(`original`), the `speaker` and the address of the `licence`, or takes dated 28 December 2026 or later. This includes borrowed sounds and first-line
cards. In the file’s own `recordings.tsv`, name the model, voice, date, method, instruction and raw take, and
match the published file’s SHA-256. For up to seven words or phrases in one voice, `recordings add` registers
each line’s `targets` such as `lesson-04/hello.mp3`. Use `--lesson 04` to limit the writes. One button plays one
unbroken recording. CI keeps the earlier rule only for an unchanged lesson with the same receipt.

**One take.** In a conversation of two or more turns, each computer line comes from the same raw take.
Cut at the pauses between turns. A button that repeats a line uses its file. If only computer voices say the
line in the conversations of the page, the button may also play a recording by a person. A human recording needs
no row in the register. A learner repeating the partner’s file keeps the partner’s pitch.

**A file that nothing plays.** Each file in a lesson’s sound folder is played by that lesson or by the built page of
another one, so check after a build of the whole site.

**Older editions.** Each row of `KNOWN_FAULTS` in `scripts/a1_course/conversation.py` gives the day,
reason, counts by rule and edition printed in the footer. The check prints each fault. One more stops
the lesson. A lower count prints a note. Remove the row with the next edition, which starts at zero.

**Joins.** The check reads the recording’s declared parts and measures the longest run of digital
silence inside the sound. At 24 kHz, four consecutive 5 ms frames below 0.000003 RMS between active
frames fail. An active frame exceeds 1.26% of the peak sample. The sound receipt stores `gap_ms`
for the exact file. A plain check measures older files whose receipts lack that field.

For a whole conversation, run `python -m scripts.a1_course.check N --receipts --raw-dir FOLDER` with
the original WAV and `recorded.jsonl` in that folder. The check repeats the cuts and allows up to 700 ms
of digital silence only where the raw take has the same pause at a cut between lines. It records the
position, length and raw checksum in the receipt. CI checks the pauses against the MP3 and both
checksums against `recordings.tsv`. The 20 ms rule still applies inside lines and in every other file.
The check joins raw runs of any length across samples of magnitude at most 2 in 16-bit audio,
limits the whole pause to 20–700 ms and allows the MP3 one extra 5 ms frame at either edge. It also joins them across at
most 20 ms whose samples have a magnitude of at most 16: a few tiny samples split the silence of some raw takes.
The cutter’s point lies in the pause or at most 50 ms beside it.

**The pitch** is the middle of all voiced moments of a line. A question or an exclamation may lie two semitones higher than
a statement, which is about how much higher Leda, Puck and Zephyr read questions. What is left may be six semitones. This
was set on 27 December 2026 with lessons 1 to 10, where a person says two or more whole lines in one conversation 31 times:

| Person | Two lines farthest apart | Left |
| --- | --- | ---: |
| Lesson 8, Andrii | «А це?» 149 Hz, «Хто це?» 316 Hz | 13.0 |
| Lesson 9, the boy | «А де кіт?» 147 Hz, «Це кіт!» 270 Hz | 10.5 |
| Lesson 8, Mariia | «Це моя́ ма́ма.» 181 Hz, «Це мій та́то.» 268 Hz | 6.8 |
| Lesson 4, Andrii, also as the learner’s part | «Хліб, будь ла́ска.» 107 Hz, «Дя́кую! До поба́чення!» 177 Hz | 6.7 |
| Lesson 2, Olena, read by Anna Ohoiko, so surely one person | «Будь ла́ска!» 169 Hz, «Приві́т!» 233 Hz | 5.6 |
| Lesson 10, Andrii | «А прі́звище?» 166 Hz, «До́брий ве́чір! Як вас зва́ти?» 228 Hz | 5.5 |
| Everybody else | | 0.1 to 4.3 |

A line with less than 0.15 seconds of voice is not measured. The check hears a jump, not whether a voice is pleasant or
fits the scene.

**Two people, two voices.** For two computer voices of the same sex in one conversation the check compares the middle
pitches and the colour of the voices (`scripts/a1_course/pairs.py`). The voices number is 0 when the two differ no more than one voice
does from line to line. The three colour axes were fitted from 1,627 lines by nine women, excluding the test scenes, and the
fitting calculation lives outside this repository. The limits follow four scenes that the owner of the course heard on
29 December 2026:

| Scene | Semitones apart | Voices | The owner heard |
| --- | ---: | ---: | --- |
| Lesson 9, guest book | 1.5 | 0.37 | two women |
| Lesson 9, loose card | 1.1 | −0.8 | one woman |
| Lesson 3, photo | 0.4 | −0.8 | one woman |
| Lesson 5, magazine | 0.0 | −0.6 | one woman |

The course check refuses less than 1 semitone or a voices number of 0 or less. A new take needs at least 1.5 semitones and a
voices number above 0.3, with no jump of more than six semitones within one person. Where a person says only one line, only
the pitch decides. Without a pitch difference, the course check prints a notice when there is only a single-line colour
comparison and reports a fault when colour is missing too. A good result never replaces the listener.

`OLD_SCENES` lists two previously published scenes by the checksum of their line files. The check prints a notice for
lesson 5’s “A copy to take home” (`074c17e7dd349544`) and lesson 9’s “The boy’s questions” (`a3eef5fe0720bcc9`). Each exception applies
to those exact files until the next edition of its lesson. Other failing scenes can pass when `HEARD` records the date
the owner heard those exact files.

CI has no dictionaries. So the writer runs the check with `--receipts`: it asks VESUM and the stress sources and
writes their answers to `lessons/lesson-NN/receipt.json`, which is committed with the lesson. When the Ukrainian on
the page changes, the receipt is old and the check fails until it is renewed.

With `--receipts` two free models also listen once to each new recording, on this machine; lesson 1 takes about a
minute and a half. The first knows letters and no words. It compares the recording with the word and with every spelling
that is one sound away. For и and і the vowel is also measured, and compared with the і of the same speaker.
In a conversation the check compares each и with the measured і of every voice named for the recording
and uses the shortest distance. If any voice lacks a measured і, a person must listen to the recording with и.
Achird, Umbriel and Olha’s voice have no stored reference for і. The check can learn the median of the two resonances
from at least three measured stressed і in that voice’s individual recordings. A whole conversation
cannot supply those measurements. Until then, a line or conversation with и needs a listener.
Recordings without a measured і:

A row in `ACCEPTED_WITHOUT_I` in `scripts/a1_course/vowels.py` requires a person to listen to the whole take and accept it.
The row covers the exact file and words. Remove it as soon as the voice has a measured і. For a conversation, remove it
once all its voices have a measured і. The two values in each pair are the vowel resonances in Bark, at the indicated
position in the words without punctuation or stress marks, counting spaces from 1. The raw take starts with SHA-256
`979f83bcb30`. The six lines and the conversation match the encoded samples of that take.

| File | SHA-256 begins | Printed | Position and resonances | Proof |
| --- | --- | --- | --- | --- |
| Lesson 10, `library-welcome.mp3` | `fbb9065b4d05` | До́брий ве́чір! Як вас зва́ти? | 11 і (4.15, 11.33), 25 и (4.64, 11.63) | The raw take matches byte for byte after encoding, and a person listened to the whole take and accepted it, 29 December 2026. |
| Lesson 10, `library-olha.mp3` | `299eb5874741` | До́брий ве́чір! Мене́ зва́ти О́льга. | 5 и (4.55, 12.38), 11 і (4.37, 12.44), 23 и (4.92, 12.42) | The raw take matches byte for byte after encoding, and a person listened to the whole take and accepted it, 29 December 2026. |
| Lesson 10, `library-surname.mp3` | `9c3ba16a5088` | А прі́звище? | 5 і (3.45, 13.00) | The raw take matches byte for byte after encoding, and a person listened to the whole take and accepted it, 29 December 2026. |
| Lesson 10, `library-melnyk.mp3` | `473fd970b02e` | Ме́льник. | 2 е (5.73, 13.69), 6 и (3.88, 13.04) | The raw take matches byte for byte after encoding, and a person listened to the whole take and accepted it, 29 December 2026. |
| Lesson 10, `library-nazar.mp3` | `0295015cd801` | О́льга Ме́льник? Я теж Ме́льник! Мене́ зва́ти Наза́р. | 12 и (4.30, 12.40), 26 и (3.90, 11.73), 38 и (4.04, 10.80) | The raw take matches byte for byte after encoding, and a person listened to the whole take and accepted it, 29 December 2026. |
| Lesson 10, `library-nice.mp3` | `7788cbe4986a` | Ду́же приє́мно! | 8 и (3.42, 14.48) | Before є, и comes near і as in `NEAR_Y`. The raw take matches byte for byte after encoding, and a person listened to the whole take and accepted it, 29 December 2026. |
| Lesson 10, `conversation-lesson-10-library.mp3` | `5e894c0f1bb3` | До́брий ве́чір! Як вас зва́ти? До́брий ве́чір! Мене́ зва́ти О́льга. А прі́звище? Ме́льник. О́льга Ме́льник? Я теж Ме́льник! Мене́ зва́ти Наза́р. Ду́же приє́мно! | 11 і (4.15, 11.33), 25 и (4.64, 11.63), 31 и (4.61, 12.48), 49 и (4.94, 12.41), 61 і (3.45, 13.02), 73 и (3.92, 13.03), 87 и (4.37, 12.49), 101 и (3.92, 11.82), 113 и (3.96, 10.93), 128 и (3.50, 14.44) | The raw take matches byte for byte after encoding, and a person listened to the whole take and accepted it, 29 December 2026. |

There are two results:

- **Wrong** stops the lesson: the fault names the file, the word and what was heard. Take another recording.
- **Doubtful** stops it until a person has listened; `--page doubts.html` writes a page that plays each one. After
  listening, the person adds `"listened": true` to that recording in the receipt. This does not settle a wrong one.

Lesson 1 was public before this check. It stands on the list `WAITING` in `scripts/a1_course/check.py`: its result is
printed as “not passed” and fails nothing while its text, recordings and receipt stay as they are. After
any change the whole check counts, and the entry can go. The list only gets shorter; a new entry is for the owner of the
course to decide.

How far to trust it (25 December 2026, `scripts/a1_course/vowels.py`):

| 74 recordings the check had not met, by three speakers | Stopped |
| --- | --- |
| With another word | 74 of 74 |
| With a word wrong by one sound: і for и, и for і, а for о, є for е, or an end that is missing | 186 of 189; the other 3 doubtful |
| With и asked for and е said, mostly in weak syllables, where the two are close by nature | 13 of 45; 20 doubtful |
| With their own word | 6: five say more than their label, and in «родина» the и is measured as і |

Before that, with 589 recordings it was set on, it stopped 21: «Київ» without its end, and 20 of Halia Raptova, whose
stressed и is mostly nearly her і. It stopped none of the 350 of Anna Ohoiko. So take a word with и from Anna.
It does not hear an unnatural tune or a strange voice.

A word that ends in a vowel or in в, й, л, м, н or р is doubtful when its last sound fades within 40 ms, because a cut one
does so too. A computer voice often ends that fast by itself. Its recording counts as whole when at least 150 ms of the quiet
room follow the very last sound, also a weak one after a pause. Silence that was added later does not count: it is
digital zero. In 60 Google recordings for lessons 5, 8 and 9, 17 had such a fast end: 16 of them had 180 ms or more, and one
had 120 ms and needs a listener. Six takes that were really cut had 0 to 50 ms, and with 200 ms of silence added 20 to 70 ms.

For a line cut from a computer conversation, `--receipts --raw-dir FOLDER` can also prove a fast end.
The cutter must reproduce the registered MP3 from the registered WAV. At least 150 ms before the cut and 20 ms
after it must be continuously quiet in that take (10 ms frames, 40 dB below its loudest frame). The note gives
both lengths and the cut time. CI checks the signed times and both checksums. We set the rules on lessons 1, 4,
6 and 8 and tested them on other recordings from lessons 2, 3, 5, 7, 9 and 10, including Anna Ohoiko, Commons
and computer voices. Each trial compares two readings of real speech or cuts a line short. Only the last rule
settled at least half the right examples and let no wrong one through. The other three still need a listener
unless a row below already settles them. A wrong verdict stands, except for the files in `MISHEARD_SURE`.

| Measurement tried | Right examples settled | Wrong examples let through | Use it? |
| --- | ---: | ---: | --- |
| Loudness, pitch and length of the first two vowels of «дя́кую», tested against words stressed on the second vowel | 9 of 17 | 2 of 131 | No |
| Voice before and during the closure of final т, tested against д | 34 of 42 | 2 of 12 | No |
| Resonances of weak final о against the speaker’s own о and а, tested against weak а | 7 of 36 | 1 of 63 | No |
| Quiet in the raw take around a fast end, tested against cuts inside speech | 5 of 10 | 0 of 94 | Yes |

The second model hears the stress. A stress on another syllable is only ever doubtful, because the model also knows many
words: of 322 single words by Anna Ohoiko and on Commons with the right stress, it doubts 16, such as «таксі́» and
«дя́кувати». Of 26 wrong stresses that were put on recordings it had not met, it found 25. That it listens and does not
only guess was tried with 60 pairs of syllables that make no word: the same letters, once with the first and once with
the second stressed. Its answer moved the right way in 58 pairs. It hears a stress only where the page marks one.

**Which check may order a recording.** A doubt of any check orders nothing. `scripts/a1_course/hearing.py` holds a test set
with known answers in `scripts/a1_course/hearing/` and works out from it how often each way of checking is right:

```bash
.venv/bin/python -m scripts.a1_course.hearing table              # missed faults and false alarms of each way
.venv/bin/python -m scripts.a1_course.hearing order LIST.json    # refuse a request list with an unproven line
```

A way may say “wrong” only when it gives at most 2 false alarms in 100 right words and finds at least 95 of 100 wrong ones.
**No way reaches this** (29 December 2026, 443 clips), so no check may order a recording and the owner’s ear decides:

| Way | Right stress called wrong | Wrong stress found | Right «о» called «а» | «а» for «о» found |
| --- | --- | --- | --- | --- |
| Listening model, four equal answers | 5 of 156 | 93 of 137 | 6 of 34 | 27 of 27 |
| Length, loudness and pitch | 24 of 151 | 120 of 135 | – | – |
| Stress or letter model of today | 6 of 148 | 109 of 148 | 1 of 34 | 19 of 27 |
| Listening model and today’s model together | 1 of 157 | 79 of 157 | 1 of 29 | 14 of 22 |

Four times “right” from the listening model is no full proof either: it said so about 11 of the 137 words with a wrong stress.
“Not sure” never orders a recording. It goes on a list for the owner’s ear. Run `order` on each request list before it is
passed on. Each line names the recording, what is wrong and the proof, or says that it was never recorded. The program also
counts the lines recorded again for each lesson.

The doubt of the stress model is only a note, which `--receipts` prints, and nobody has to listen when the file is in this table and, by its
SHA-256, in `MISHEARD` in `scripts/a1_course/vowels.py`, and the model hears exactly the stress that the table names. If the
model mishears a second stress in the same file, that one stands in `MISHEARD_ALSO` and has its own row here. A new
cut of the same recording is another file and needs its own row.

Recordings the stress model mishears:

| File | SHA-256 begins | Printed | It hears | By | What the sound shows |
| --- | --- | --- | --- | ---: | --- |
| Lesson 2, `diakuiu.mp3`, Anna Ohoiko; the owner of the course listened | `e4aff973c3c9` | дя́кую | дяку́ю | 24.5 | the recording of the next row, cut a little shorter |
| Lesson 4, `diakuiu.mp3`, Anna Ohoiko | `937cf731e43d` | дя́кую | дяку́ю | 24.4 | −17 and −23 dB, 258 and 165 Hz |
| Lesson 4, `diakuiu-do-pobachennia.mp3`, Anna Ohoiko, the same recording | `6ade1bd0acae` | дя́кую | дяку́ю | 21.7 | −17 and −23 dB, 258 and 165 Hz |
| Lesson 5, `thanks.mp3`, Anna Ohoiko, «Ду́же дя́кую!» | `976c5e41883c` | дя́кую | дяку́ю | 22.6 | −17 and −22 dB, 198 and 162 Hz |
| Lesson 6, `thanks.mp3`, Anna Ohoiko | `f59b168a8ac5` | дя́кую | дяку́ю | 25.3 | −14 and −20 dB, 258 and 167 Hz |
| Lesson 6, `warm.mp3`, Anna Ohoiko, «Ду́же дя́кую!» | `98687dea7b15` | дя́кую | дяку́ю | 28.1 | −16 and −22 dB, 198 and 163 Hz |
| Lesson 12, `yaka-mova.mp3`, computer voice, «Яка́ це мо́ва?» | `35bac9190e2f` | яка́ | я́ка | 31.6 | −15 and −14 dB, 219 and 291 Hz; the second is almost twice as long |
| Lesson 12, `which.mp3`, [Anna Ohoiko](https://www.ukrainianlessons.com/ph-essential/), «Яки́й? Яка́? Яке́? Які́?» | `64804dc0b0b0` | яка́ | я́ка | 14.1 | −13 and −16 dB, 205 and 186 Hz; the second is more than twice as long |
| Lesson 15, `zoshyt.mp3`, [Anna Ohoiko](https://www.ukrainianlessons.com/ph-education/) | `233c983cfd6b` | зо́шит | зоши́т | 4.6 | −13.6 and −22.7 dB, 188 and 186 Hz |
| Lesson 17, `zoshyt.mp3`, [Anna Ohoiko](https://www.ukrainianlessons.com/ph-education/) | `59130733e7f6` | зо́шит | зоши́т | 8.5 | −13.3 and −22.4 dB, 188 and 186 Hz |
| Lesson 18, `simia.mp3`, [Anna Ohoiko](https://www.ukrainianlessons.com/ph-essential/), “family” | `fd971241a8c9` | сім'я́ | сі́м'я | 32.3 | −16.8 and −21.0 dB, 254 and 158 Hz |
| Lesson 20, `and-brother.mp3`, computer voice Leda, «А в те́бе є брат?» | `1efc67153af0` | те́бе | тебе́ | 32.6 | −15.5 and −16.4 dB, 232 and 216 Hz; 110 and 115 ms; first resonance 582 and 466 Hz |
| Lesson 20, `lesia-q.mp3`, computer voice Zephyr, «Ле́ся. А в те́бе є сестра́?» | `c39df6896101` | те́бе | тебе́ | 31.3 | −14.4 and −15.1 dB, 246 and 229 Hz; 130 and 110 ms; first resonance 515 and 437 Hz |
| Lesson 20, `and-sister.mp3`, computer voice Zephyr, «А в те́бе є сестра́?» | `36277912a27c` | те́бе | тебе́ | 27.0 | −15.1 and −15.9 dB, 213 and 188 Hz; 145 and 110 ms; first resonance 592 and 523 Hz |
| Lesson 20, `ask-brother.mp3`, computer voice Leda, «У те́бе є брат?» | `dc3719180aa5` | те́бе | тебе́ | 30.9 | −15.6 and −15.9 dB, 242 and 229 Hz; 130 and 125 ms; first resonance 535 and 450 Hz |
| Lesson 20, `ask-sister.mp3`, computer voice Leda, «У те́бе є сестра́?» | `9f1ac95ae439` | те́бе | тебе́ | 26.4 | −14.6 and −15.8 dB, 229 and 222 Hz; 115 and 120 ms; first resonance 595 and 475 Hz |
| Lesson 20, `ask-cat.mp3`, computer voice Leda, «У те́бе є кіт?» | `9f8651131494` | те́бе | тебе́ | 25.9 | −15.9 and −17.0 dB, 232 and 216 Hz; 125 and 130 ms; first resonance 560 and 462 Hz |
| Lesson 20, `ask-photo.mp3`, computer voice Leda, «У те́бе є фо́то?» | `8588a8a95428` | те́бе | тебе́ | 27.1 | −14.2 and −18.3 dB, 222 and 155 Hz; 155 and 125 ms; first resonance 682 and 516 Hz |
| Lesson 20, `car-q.mp3`, computer voice Zephyr, «У те́бе є маши́на?» | `b31227747680` | те́бе | тебе́ | 27.4 | −14.8 and −16.2 dB, 216 and 205 Hz; 135 and 110 ms; first resonance 512 and 455 Hz |
| Lesson 20, `nina-sister.mp3`, computer voice Zephyr, «У ме́не є сестра́.» | `e15baeebe63e` | ме́не | мене́ | 30.3 | −14.2 and −13.9 dB, 208 and 296 Hz; 195 and 135 ms; first resonance 745 and 379 Hz |
| Lesson 20, `only-sister.mp3`, computer voice Zephyr, «У ме́не є ті́льки сестра́.» | `a79aa582dcfa` | ме́не | мене́ | 30.8 | −16.5 and −15.3 dB, 320 and 302 Hz; 145 and 110 ms; first resonance 627 and 375 Hz |
| Lesson 20, `nina-photo.mp3`, computer voice Zephyr, «У ме́не є фо́то.» | `205abbe411cd` | ме́не | мене́ | 32.2 | −18.3 and −14.1 dB, 225 and 302 Hz; 200 and 130 ms; first resonance 711 and 382 Hz |
| Lesson 20, `have-brother.mp3`, computer voice Leda, «У ме́не є брат.» | `8e1c2366f796` | ме́не | мене́ | 32.6 | −20.3 and −15.4 dB, 167 and 258 Hz; 170 and 135 ms; first resonance 919 and 478 Hz |
| Lesson 20, `have-sister.mp3`, computer voice Leda, «У ме́не є сестра́.» | `83b169cdba7b` | ме́не | мене́ | 32.6 | −19.2 and −15.5 dB, 160 and 250 Hz; 165 and 145 ms; first resonance 909 and 444 Hz |
| Lesson 20, `ends-4759.mp3`, computer voice Zephyr, «чоти́ри, сім, п'ять, де́в'ять» | `76f312b36c05` | де́в'ять | дев'я́ть | 3.3 | −11.3 and −21.2 dB, 320 and 140 Hz; 180 and 130 ms; first resonance 565 and 439 Hz |
| Lesson 20, `ends-7459.mp3`, computer voice Zephyr, «сім, чоти́ри, п'ять, де́в'ять» | `f7e48932f6c1` | де́в'ять | дев'я́ть | 5.5 | −11.4 and −20.3 dB, 333 and 142 Hz; 170 and 195 ms; first resonance 500 and 421 Hz |
| Lesson 21, `yomu.mp3`, [UnconcernedCape on Commons](https://commons.wikimedia.org/wiki/File:LL-Q8798_(ukr)-UnconcernedCape-йому.wav) | `109c05259a39` | йому́ | йо́му | 20.1 | −19.3 and −14.8 dB, 117 and 129 Hz; 65 and 153 ms |
| Lesson 5, `editor-diakuiu.mp3`, computer voice | `b252d6cb76b1` | дя́кую | дяку́ю | 25.6 | −13.1 and −20.1 dB, 235 and 167 Hz; 220 and 90 ms |
| Lesson 5, `mariia-thanks.mp3`, computer voice, «Ду́же дя́кую!» | `778a38e312f4` | дя́кую | дяку́ю | 26.8 | −17.3 and −24.5 dB, 229 and 170 Hz; 150 and 80 ms |
| Lesson 9, `mariia-thanks.mp3`, the same recording, a little louder | `7796c4721ca2` | дя́кую | дяку́ю | 26.8 | −16.9 and −24.1 dB, 229 and 170 Hz; 150 and 80 ms |
| Lesson 9, `nina-thanks.mp3`, computer voice, «Ду́же дя́кую!» | `3005f18d0feb` | дя́кую | дяку́ю | 28.4 | −12.8 and −19.6 dB, 219 and 163 Hz; 180 and 90 ms |
| Lesson 9, `dobre-a-ty-yak.mp3`, computer voice, «До́бре, дя́кую! А ти як?» | `bbf80fc54306` | дя́кую | дяку́ю | 20.9 | −15.5 and −18.8 dB, 296 and 205 Hz; 180 and 100 ms |
| Lesson 8, `moie-misto-kyiv.mp3`, computer voice, «Моє́ мі́сто — Ки́їв.» | `bc5bc8737224` | ки́їв | киї́в | 23.1 | −14.7 and −24.6 dB, 302 and 151 Hz; 120 and 70 ms |
| Lesson 8, `dobranich.mp3`, computer voice | `eca8b149c7ab` | добра́ніч | до́браніч | 22.8 | −16.2 and −18.0 dB, 232 and 229 Hz; 120 and 320 ms |
| Lesson 9, `dobranich.mp3`, the same recording, a little quieter | `06b71be9723a` | добра́ніч | до́браніч | 23.2 | −16.4 and −18.2 dB, 232 and 229 Hz; 120 and 320 ms |
| Lesson 10, `dobranich.mp3`, the same recording, a little louder | `33c2b84ab27f` | добра́ніч | до́браніч | 22.5 | −15.5 and −17.3 dB, 232 and 229 Hz; 120 and 320 ms |
| Lesson 10, `tak-diakuiu.mp3`, computer voice, «Так, дя́кую!» | `fb04b592ca31` | дя́кую | дяку́ю | 29.8 | −11.0 and −19.0 dB, 372 and 182 Hz; 120 and 70 ms |
| Lesson 10, `normalno-diakuiu.mp3`, computer voice, «Норма́льно, дя́кую!» | `bba3b6b068a3` | дя́кую | дяку́ю | 24.5 | −15.3 and −19.7 dB, 356 and 205 Hz; 210 and 90 ms |
| Lesson 12, `kyiv-zephyr.mp3`, computer voice | `02fa9d192ebe` | ки́їв | киї́в | 22.7 | −12.7 and −18.5 dB, 327 and 145 Hz; 140 and 110 ms |
| Lesson 13, `thanks-goodbye.mp3`, computer voice, «Так, дя́кую! До поба́чення!» | `f3054dffed7c` | дя́кую | дяку́ю | 27.4 | −14.3 and −17.1 dB, 286 and 165 Hz; 300 and 90 ms |
| Lesson 15, `without.mp3`, computer voice Leda, «Це зо́шит?» | `851941cc9903` | зо́шит | зоши́т | 15.5 | −14.5 and −18.2 dB, 254 and 216 Hz; 155 and 70 ms |
| Lesson 15, `mynotebook.mp3`, computer voice Zephyr, «Це мій зо́шит.» | `36745219e0c2` | зо́шит | зоши́т | 2.9 | −11.8 and −25.9 dB, 174 and 180 Hz; 115 and 50 ms |
| Lesson 16, `eitherOne.mp3`, computer voice Zephyr, «Зо́шит або́ словни́к, будь ла́ска.» | `f6a129da3c3c` | зо́шит | зоши́т | 3.0 | −11.6 and −15.3 dB, 205 and 314 Hz; 115 and 85 ms |
| Lesson 16, `thanksNina.mp3`, computer voice Zephyr, «Дя́кую!» | `460280e78a73` | дя́кую | дяку́ю | 26.6 | −11.7 and −18.7 dB, 235 and 167 Hz; 215 and 90 ms |
| Lesson 17, `normalno-diakuiu.mp3`, computer voice Leda, «Норма́льно, дя́кую!» | `41bcfe9d6aa6` | дя́кую | дяку́ю | 24.1 | −15.6 and −19.9 dB, 356 and 203 Hz; 210 and 165 ms |
| Lesson 7, `thanks-open.mp3`, computer voice Leda, «Дя́кую! Кафе́ відчи́нено?» | `11bf68d069ac` | дя́кую | дяку́ю | 28.2 | −14.3 and −18.4 dB, 308 and 174 Hz; 240 and 160 ms |
| Lesson 4, `diakuiu-do-pobachennia.mp3`, computer voice Puck, «Дя́кую! До поба́чення!» | `ec7831af34fe` | дя́кую | дяку́ю | 25.2 | −16.4 and −22.3 dB, 262 and 208 Hz; 210 and 40 ms |
| Lesson 4, `mariia-bye.mp3`, computer voice Leda, «Дя́кую! Бува́й!» | `67e85e89596c` | дя́кую | дяку́ю | 28.3 | −17.2 and −16.0 dB, 308 and 246 Hz; 265 and 60 ms |
| Lesson 1, `kyiv.mp3` | `932050249fb7` | ки́їв | киї́в | 21.9 | A blind listener heard «ки́їв». ULIF entry 13603 gives ки́їв here. Peak measurements for the two vowels in the order printed and misheard are -15.3 and -19.1 dB, 185 and 155 ms, 340 and 186 Hz. |
| Lesson 2, `guest-thanks.mp3` | `b50ea2f11e96` | дя́кую | дяку́ю | 22.8 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -14.9 and -18.7 dB, 185 and 90 ms, 172 and 86 Hz. |
| Lesson 2, `welcome-thanks.mp3` | `4e291fc23174` | дя́кую | дяку́ю | 28.5 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -13.3 and -18.8 dB, 175 and 95 ms, 176 and 95 Hz. |
| Lesson 3, `conversation-lesson-03-photo.mp3` | `27857d50e822` | дмитро́ | дми́тро | 2.6 | A blind listener heard «дмитро́». ULIF entry 61948 gives дмитро́ here. Peak measurements for the two vowels in the order printed and misheard are -17.7 and -20.6 dB, 100 and 75 ms, 235 and 168 Hz. |
| Lesson 3, `dmytro.mp3` | `487005f96465` | дмитро́ | дми́тро | 17.7 | A blind listener heard «дмитро́». ULIF entry 61948 gives дмитро́ here. Peak measurements for the two vowels in the order printed and misheard are -21.4 and -15.9 dB, 195 and 130 ms, 168 and 281 Hz. |
| Lesson 3, `ni-tse-ne-dmytro.mp3` | `b9c346e17ce3` | дмитро́ | дми́тро | 4.9 | A blind listener heard «дмитро́». ULIF entry 61948 gives дмитро́ here. Peak measurements for the two vowels in the order printed and misheard are -21.0 and -21.0 dB, 115 and 65 ms, 150 and 167 Hz. |
| Lesson 3, `tse-dmytro.mp3` | `043219986a67` | дмитро́ | дми́тро | 11.7 | A blind listener heard «дмитро́». ULIF entry 61948 gives дмитро́ here. Peak measurements for the two vowels in the order printed and misheard are -19.1 and -16.1 dB, 165 and 105 ms, 190 and 271 Hz. |
| Lesson 3, `tse-pavlo-question.mp3` | `3784ec150ca3` | павло́ | па́вло | 3.6 | A blind listener heard «павло́». ULIF entry 152208 gives павло́ here. Peak measurements for the two vowels in the order printed and misheard are -17.2 and -16.5 dB, 185 and 75 ms, 113 and 129 Hz. |
| Lesson 4, `diakuiu-do-pobachennia.mp3` | `a5b6b8e777e0` | дя́кую | дяку́ю | 24.5 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -15.3 and -16.2 dB, 95 and 65 ms. |
| Lesson 5, `conversation-lesson-05-table.mp3` | `b5db7bdde879` | дя́кую | дяку́ю | 19.4 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -14.0 and -15.6 dB, 115 and 75 ms, 246 and 208 Hz. |
| Lesson 5, `diakuvaty.mp3` | `7a6d04e2dbc9` | дя́кувати | дякува́ти | 20.0 | A blind listener heard «дя́кувати». ULIF entry 66678 gives дя́кувати here. Peak measurements for the two vowels in the order printed and misheard are -11.9 and -18.9 dB, 145 and 80 ms, 333 and 163 Hz. |
| Lesson 5, `editor-diakuiu.mp3` | `979df41e9b40` | дя́кую | дяку́ю | 21.4 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -15.5 and -17.6 dB, 135 and 80 ms, 136 and 119 Hz. |
| Lesson 5, `mariia-thanks.mp3` | `ad821288c6ef` | дя́кую | дяку́ю | 23.2 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -14.0 and -15.6 dB, 115 and 75 ms, 246 and 208 Hz. |
| Lesson 5, `povtorit.mp3` | `81d39c7f1a08` | повторі́ть | повто́ріть | 5.8 | A blind listener heard «повторі́ть». ULIF entry 170470 gives повторі́ть here. Peak measurements for the two vowels in the order printed and misheard are -16.6 and -18.0 dB, 125 and 85 ms, 254 and 198 Hz. |
| Lesson 5, `zhyvu-leda.mp3` | `9127cbd7df52` | живу́ | жи́ву | 14.3 | A blind listener heard «живу́». ULIF entry 70870 gives живу́ here. Peak measurements for the two vowels in the order printed and misheard are -18.4 and -15.0 dB, 215 and 145 ms, 182 and 340 Hz. |
| Lesson 2, `conversation-lesson-02-welcome.mp3` | `7e210d7d881f` | дя́кую | дяку́ю | 20.2 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -13.3 and -18.8 dB, 175 and 95 ms, 176 and 95 Hz. |
| Lesson 4, `conversation-lesson-04-shop.mp3` | `34e83cc20634` | дя́кую | дяку́ю | 25.4 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -15.4 and -16.2 dB, 105 and 65 ms. |
| Lesson 4, `conversation-lesson-04-shop.mp3` | `8b0e926d9b91` | дя́кую | дяку́ю | 19.9 | Its line `diakuiu-do-pobachennia.mp3` comes from the same take. A listening model heard «дя́кую» there in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 4, `diakuiu-do-pobachennia.mp3` | `f824aef5e5f9` | дя́кую | дяку́ю | 20.9 | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 4, `mariia-thanks.mp3` | `7c8c6d1bcdbc` | дя́кую | дяку́ю | 23.7 | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 4, `conversation-lesson-04-street.mp3` | `46608b617e61` | дя́кую | дяку́ю | 19.6 | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 4, `assistant-day.mp3` | `b5e65092bfa5` | до́брий | добри́й | 6.2 | This row rests on measurements; no listening answer confirms it. In `conversation-lesson-04-shop.mp3`, from the same take, the stress model hears this word right by 12.6. The loudest 50 ms windows for о and и start at 150 and 270 ms and measure −14.5 and −17.1 dBFS; the pitch rises from 239 to 296 Hz only after them, towards «день». A person heard the whole conversation and named no fault. ULIF entry 10 gives до́брий here. |
| Lesson 6, `conversation-lesson-06-call.mp3` | `f099c84ee9cf` | добра́ніч | добрані́ч | 8.1 | A blind listener heard «добра́ніч». Peak measurements for the two vowels in the order printed and misheard are -14.9 and -45.2 dB, 85 and 95 ms. |
| Lesson 9, `conversation-lesson-09-visitor.mp3` | `e6d9f9a3d04c` | дя́кую | дяку́ю | 18.3 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `dobre-a-ty-yak.mp3` | `cecbf0a76558` | дя́кую | дяку́ю | 21.0 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `is-this-kyiv.mp3` | `a1d3613b87a4` | ки́їв | киї́в | 23.0 | A blind listener heard «ки́їв». ULIF entry 13603 gives ки́їв here. |
| Lesson 9, `visitor-thanks.mp3` | `bf06315d9fb5` | дя́кую | дяку́ю | 24.4 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 10, `conversation-lesson-10-names.mp3` | `1d76559c3c85` | оле́на | о́лена | 6.7 | A blind listener heard «оле́на». |
| Lesson 10, `dobranich.mp3` | `9cf86026c86d` | добра́ніч | добрані́ч | 23.9 | A blind listener heard «добра́ніч». Peak measurements for the two vowels in the order printed and misheard are -15.3 and -20.3 dB, 165 and 120 ms, 296 and 163 Hz. |
| Lesson 10, `nina-kovalenko.mp3` | `20c33ca43566` | ні́на | ніна́ | 4.0 | A blind listener heard «ні́на». |
| Lesson 10, `normalno-diakuiu.mp3` | `d23bbeebc3f8` | дя́кую | дяку́ю | 22.5 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 10, `tak-diakuiu.mp3` | `22d34860664f` | дя́кую | дяку́ю | 23.6 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 10, `yii-olena.mp3` | `cd1e4abbe95d` | оле́на | о́лена | 11.2 | A blind listener heard «оле́на». |
| Lesson 2, `conversation-lesson-02-glass-of-juice.mp3` | `752b187010ff` | дя́кую | дяку́ю | 18.2 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. Peak measurements for the two vowels in the order printed and misheard are -14.9 and -18.7 dB, 195 and 90 ms, 176 and 86 Hz. |
| Lesson 6, `goodnight-andrii.mp3` | `dcfcd01efd71` | добра́ніч | до́браніч | 5.5 | A blind listener heard «добра́ніч». ULIF entry 62121 gives добра́ніч here. Peak measurements for the two vowels in the order printed and misheard are -16.7 and -15.3 dB, 85 and 55 ms. |
| Lesson 6, `yes-goodnight.mp3` | `e2ded787f784` | добра́ніч | добрані́ч | 13.7 | A blind listener heard «добра́ніч». ULIF entry 62121 gives добра́ніч here. Peak measurements for the two vowels in the order printed and misheard are -14.9 and -45.1 dB, 85 and 95 ms. |
| Lesson 8, `kyiv-stolytsia.mp3` | `bde9894fb446` | ки́їв | киї́в | 23.9 | A blind listener heard «ки́їв». ULIF entry 13603 gives ки́їв here. Peak measurements for the two vowels in the order printed and misheard are -18.6 and -12.5 dB, 225 and 145 ms, 152 and 314 Hz. |
| Lesson 8, `moie-misto-kyiv.mp3` | `b2b609096d64` | ки́їв | киї́в | 20.1 | A blind listener heard «ки́їв». ULIF entry 13603 gives ки́їв here. Peak measurements for the two vowels in the order printed and misheard are -19.3 and -27.1 dB, 170 and 190 ms, 211 and 158 Hz. |
| Lesson 9, `conversation-lesson-09-friend.mp3` | `3b217cbd75e4` | дя́кую | дяку́ю | 22.2 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `mariia-thanks.mp3` | `93a0b724e962` | дя́кую | дяку́ю | 20.5 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `nina-thanks.mp3` | `5d3163b56720` | дя́кую | дяку́ю | 23.2 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 10, `conversation-lesson-10-desk.mp3` | `f7d2098a970e` | дя́кую | дяку́ю | 20.0 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 10, `conversation-lesson-10-fence.mp3` | `6051e01077d1` | дя́кую | дяку́ю | 20.6 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. |
| Lesson 10, `nina-melnyk-sulafat.mp3` | `c8b355e2227e` | ні́на | ніна́ | 2.9 | A blind listener heard «ні́на». ULIF entry 137993 gives ні́на here. |
| Lesson 4, `mariia-thanks.mp3` | `bb9d90952b87` | дя́кую | дяку́ю | 23.6 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. The loudest 50 ms windows for я and у start at 178 and 368 ms and measure −15.2 and −19.8 dBFS, 184 and 190 Hz. |
| Lesson 4, `conversation-lesson-04-street.mp3` | `5226d96c10e1` | дя́кую | дяку́ю | 18.1 | A blind listener heard «дя́кую». ULIF entry 66678 gives дя́кую here. The loudest 50 ms windows for я and у start at 8818 and 9008 ms and measure −15.2 and −19.8 dBFS, 184 and 190 Hz. |
| Lesson 10, `imia.mp3`, [Anna Ohoiko](https://www.ukrainianlessons.com/plural-of-ukrainian-nouns-special-forms/) | `4b67e5ae504c` | ім'я́ | і́м'я | 3.0 | A blind listener heard «ім’я́». ULIF entry 89864 gives only ім’я́. |
| Lesson 1, `strangers-you-introduce.mp3` | `0717c6f2c114` | оле́на | о́лена | — | A listening model heard «Оле́на» in 4 of 4 answers; its controls were right. ULIF entry 147206 gives оле́на here. |
| Lesson 1, `conversation-lesson-01-strangers.mp3` | `db9750a31f29` | оле́на | о́лена | — | Its line `strangers-you-introduce.mp3` comes from the same take. A listening model heard «Оле́на» there in 4 of 4 answers; its controls were right. ULIF entry 147206 gives оле́на here. |
| Lesson 2, `welcome-thanks.mp3` | `568840c72433` | дя́кую | дяку́ю | — | A listening model heard «дя́кую» in 8 of 8 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 2, `conversation-lesson-02-welcome.mp3` | `264965679fc2` | дя́кую | дяку́ю | — | Its line `welcome-thanks.mp3` comes from the same take. A listening model heard «дя́кую» there in 8 of 8 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 5, `magazine-editor-magazine.mp3` | `b763f5dcc4aa` | дя́кую | дяку́ю | — | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 5, `magazine-mariia-leave.mp3` | `6d4a14341281` | дя́кую | дяку́ю | — | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 5, `conversation-lesson-05-magazine.mp3` | `b4bb7f8e88e0` | дя́кую | дяку́ю | — | Its lines `magazine-editor-magazine.mp3` and `magazine-mariia-leave.mp3` come from the same take. A listening model heard «дя́кую» in 4 of 4 answers for each; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 5, `conversation-lesson-05-magazine.mp3` | `b4bb7f8e88e0` | живете́ | живе́те | — | Its line `magazine-editor-home.mp3` comes from the same take and alone raises no doubt about this stress. ULIF entry 70870 gives живете́ here. |
| Lesson 6, `yes-goodnight.mp3` | `93e549dc083c` | добра́ніч | до́браніч | — | A listening model heard «добра́ніч» in 4 of 4 answers; its controls were right. ULIF entry 62121 gives добра́ніч here. |
| Lesson 6, `goodnight-andrii.mp3` | `6d61fe90d559` | добра́ніч | добрані́ч | — | A listening model heard «добра́ніч» in 4 of 4 answers; its controls were right. ULIF entry 62121 gives добра́ніч here. |
| Lesson 6, `conversation-lesson-06-call.mp3` | `61ff32d89b02` | добра́ніч | добрані́ч | — | Its lines `yes-goodnight.mp3` and `goodnight-andrii.mp3` come from the same take. A listening model heard «добра́ніч» in 4 of 4 answers for each; its controls were right. ULIF entry 62121 gives добра́ніч here. |
| Lesson 6, `phone-andrii-thanks.mp3` | `92ac5672099c` | дя́кую | дяку́ю | — | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 6, `conversation-lesson-06-phone.mp3` | `780e57f4b4a0` | дя́кую | дяку́ю | — | Its line `phone-andrii-thanks.mp3` comes from the same take. A listening model heard «дя́кую» there in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 7, `cafe-mariia-directions-thanks.mp3` | `963d2632ad86` | дя́кую | дяку́ю | — | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 7, `cafe-mariia-door-thanks.mp3` | `1ba763bfb58c` | дя́кую | дяку́ю | — | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 7, `conversation-lesson-07-cafe.mp3` | `d595e6540ca3` | дя́кую | дяку́ю | — | Its lines `cafe-mariia-directions-thanks.mp3` and `cafe-mariia-door-thanks.mp3` come from the same take. A listening model heard «дя́кую» in 4 of 4 answers for each; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 7, `two-doors-mariia-thanks.mp3` | `0697bbcac685` | дя́кую | дяку́ю | — | A listening model heard «дя́кую» in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 7, `conversation-lesson-07-two-doors.mp3` | `103d3266a0da` | дя́кую | дяку́ю | — | Its line `two-doors-mariia-thanks.mp3` comes from the same take. A listening model heard «дя́кую» there in 4 of 4 answers; its controls were right. ULIF entry 66678 gives дя́кую here. |
| Lesson 8, `dobranich.mp3` | `7888d35f3f6b` | добра́ніч | добрані́ч | — | A listening model heard «добра́ніч» in 4 of 4 answers; its controls were right. ULIF entry 62121 gives добра́ніч here. |
| Lesson 8, `moie-misto-kyiv.mp3` | `802c4da4e641` | ки́їв | киї́в | — | A listening model heard «Ки́їв» in 4 of 4 answers; its controls were right. ULIF entry 13603 gives ки́їв here. |
| Lesson 8, `kyiv-stolytsia.mp3` | `21bf3a3893cc` | ки́їв | киї́в | — | A listening model heard «Ки́їв» in 12 of 12 answers; its controls were right. ULIF entry 13603 gives ки́їв here. |
| Lessons 6 and 8, `imia.mp3`, Anna Ohoiko | `bada96635a30` | ім'я́ | і́м'я | 2.4 | A recording of a person, the teacher Anna Ohoiko. ULIF entry 89864 gives only ім'я́. |
| Lesson 9, `delivery-mariia-thanks.mp3` | `cda5ac692921` | дя́кую | дяку́ю | 19.9 | This row rests on measurements; no listening answer confirms it. The loudest 25 ms of я and у measure −17.2 and −21.7 dBFS, 173 and 174 Hz; 140 and 110 ms. The first is louder and longer, at the same pitch. ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `conversation-lesson-09-delivery.mp3` | `1ecf96435d3e` | дя́кую | дяку́ю | 17.9 | Its line `delivery-mariia-thanks.mp3` comes from the same take and is proven above. ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `guest-book-nina-bus.mp3` | `e64e798ded6e` | дя́кую | дяку́ю | 22.1 | This row rests on measurements; no listening answer confirms it. The loudest 25 ms of я and у measure −14.9 and −20.1 dBFS, 134 and 128 Hz; 115 and 90 ms. The first is louder, longer and a little higher. ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `conversation-lesson-09-guest-book.mp3` | `3acb7daedf48` | дя́кую | дяку́ю | 19.7 | Its line `guest-book-nina-bus.mp3` comes from the same take and is proven above. ULIF entry 66678 gives дя́кую here. |
| Lesson 9, `guest-book-nina-kyiv.mp3` | `9f8b776b105f` | ки́їв | киї́в | 23.5 | The owner of the course listened and accepted it. ULIF entry 13603 gives ки́їв here. |
| Lesson 9, `guest-book-mariia-kyiv.mp3` | `e763a560ad88` | ки́їв | киї́в | 23.8 | The owner of the course listened to this exact file and accepted it. A listening model heard «Ки́їв» in only 4 of 16 answers, and it judged the accepted line above in the same way. ULIF entry 13603 gives ки́їв here. |
| Lesson 9, `conversation-lesson-09-guest-book.mp3` | `3acb7daedf48` | ки́їв | киї́в | 23.5, 20.6 | Its lines `guest-book-nina-kyiv.mp3` and `guest-book-mariia-kyiv.mp3` come from the same take. The owner of the course listened to both and accepted them. ULIF entry 13603 gives ки́їв here. |

ULIF entry 87918 gives only зо́шит. For this word the measurements use 50 ms windows starting at 220 and 470 ms in
lesson 15 and at 190 and 440 ms in lesson 17.

For `simia.mp3` the 50 ms windows start at 260 and 500 ms. The first vowel is louder and higher in pitch.
Anna gives “family” and “simiá” beside `65_simia.mp3`. ULIF entry 216277 gives сім'я́ (родина, “family”)
and entry 13609 gives сі́м'я (насіння, “seed”).

After a preposition the stress of мене́ and тебе́ moves to the first syllable: ULIF gives «мене́, до ме́не» and «тебе́, до те́бе»
in its entries for я and ти, and Правопис 2019, § 108, gives the same. So these rows hold only for the phrase with a
preposition («у ме́не», «в те́бе»), and without one the course prints мене́ and тебе́.

In the files of lesson 20 the first vowel has the stress. The first resonance shows how open a vowel is: a stressed «е» is more
open. In `ends-4759` and `ends-7459` the first vowel is 9 to 10 dB louder and about 180 Hz higher. In `ask-photo`, `and-sister`,
`lesia-q` and `car-q` it is longer, louder, higher and more open. In `ask-brother`, `ask-sister`, `ask-cat` and `and-brother` it is
louder, higher and more open, and about as long. In `nina-sister`, `only-sister`, `nina-photo`, `have-brother` and `have-sister`
it is longer and much more open, 627 to 919 Hz against 375 to 478 Hz. There the tone may rise on the second vowel, as in Anna Ohoiko’s own
«у ме́не» (741 and 453 Hz; 110 and 65 ms).

In `yomu.mp3` of lesson 21 loudness and pitch are those of the loudest 50 ms of each vowel. The second vowel is more than twice as long as the first, 4.5 dB louder and
higher. ULIF prints no forms of він and воно; Правопис 2019, § 108, gives йому́.

The 13 files of lessons 5, 8, 9, 10, 12 and 13 have loudness and pitch of the loudest 50 ms of each vowel; its length is the
time within 10 dB of its loudest moment, up to the next sound. In «дя́кую» and «Ки́їв» the first vowel is louder, higher and
longer. In «добра́ніч» the numbers are those of о and а: the two are nearly equal in loudness and pitch, and the а is more than
two and a half times as long. ULIF entry 62121 gives only добра́ніч, and entry 13603 gives Ки́їв for the city.

In «Ки́їв — столи́ця.» (lessons 8 and 9) and «Це Ки́їв?» (lesson 9) the second vowel is as loud as the first or louder, and higher.
That may be the tune of the sentence, but it is no proof, so these three files have no row.

In the three computer recordings of lessons 4 and 7 the first vowel of «дя́кую» is longer and higher. In two it is also louder;
in `mariia-bye.mp3` the second is 1.2 dB louder, but the first is more than four times as long.

In «дя́кую» the first vowel is louder and higher, so the stress is on it. In «яка́» the second is much longer, in the first
file also higher and louder, and ULIF gives яка́ as the only stress. The model makes the same mistake in one more right
recording: `Uk-дякую.ogg` by Halia Raptova on Commons (−14 and −21 dB, 193 and 174 Hz). In ULIF дя́кую is “thank you”; дяку́ю belongs to another verb, дякува́ти “to be a church
cantor”. A new row needs ULIF and one proof from the sound: the measured loudness and pitch of the file, a controlled
listening as described below the table of the letter model, or, for a whole conversation, its line from the same take that is
proven so or raises no doubt about this stress. For a recording by Anna
Ohoiko the link to her page and the only stress that ULIF gives are enough, because the course trusts her stress.
If ULIF gives two entries with different stresses, the English meaning beside the recording on Anna Ohoiko’s own page
must match exactly one of them for that entry’s stress to count as “the only stress” here.

In the same `which.mp3` the и of «який» measures 0.4 Bark from her і. The й after it pulls it there, and the word is right.
`NEAR_Y` in `scripts/a1_course/vowels.py` names this file by its SHA-256, so the check prints a note and no person has to listen.
Two lines of a computer voice stand there too. In «До́бре, дя́кую! А ти як?» (lesson 9, `dobre-a-ty-yak.mp3`) the и of «ти» begins
1.8 Bark from the і of the same voice and comes as near as 0.3 only where the й of «як» begins. In «Я живу́ в Ки́єві.» (lesson 5,
`mariia-city.mp3`) the и of «Ки́єві» begins at 1.3 and comes to 0.1 at the й of «є». In both the first model finds и e⁹ times
more likely than і.

In lesson 17 `host-kyiv.mp3`, computer voice Zephyr, says «Я з Кана́ди. Я живу́ в Ки́єві.» The и of «Ки́єві» measures 0.6 Bark
from her і. The є after it pulls it there, and the word is right. This file is in `NEAR_Y` too.

Three more lines of a computer voice are in `NEAR_Y`. In lesson 11 the и of «Ки́єв-» begins 3.4 Bark from Leda’s і in `olena-home.mp3`,
«Я з Украї́ни. Я живу́ в Ки́єві.», and 2.4 in `z-kyieva.mp3`, «Я з Ки́єва.» It comes to 0.1 and 0.2 only where the й of «є» begins.
In lesson 4, `andrii-hi.mp3`, «Приві́т! До́бре. А ти як?», the и of «ти» begins 2.0 Bark from Puck’s і and comes no nearer than 0.9 before
the «я» of «як». In all three the first model finds и more than e⁹ times more likely than і.

Near vowels confirmed by listening:

| File | SHA-256 begins | Printed | Letter position (counting spaces, starting from 1) | Proof |
| --- | --- | --- | ---: | --- |
| Lesson 1, `kyiv.mp3` | `932050249fb7` | Ки́їв | 2 | 0.66 Bark from і. A blind listener heard и. |
| Lesson 2, `conversation-lesson-02-glass-of-juice.mp3` | `752b187010ff` | Приві́т! Приві́т! Сік? Так, будь ла́ска! Дя́кую! Будь ла́ска! | 3 | 0.45 Bark from і. A blind listener heard и. |
| Lesson 3, `conversation-lesson-03-names.mp3` | `5f66f240e811` | Як тебе́ зва́ти? Мене́ зва́ти Ні́на. Ду́же приє́мно! | 24 | 0.52 Bark from і. A blind listener heard и. |
| Lesson 3, `conversation-lesson-03-selfie.mp3` | `d0e4cdb45417` | Три, два, оди́н! А де кіт? Він там! | 3 | 0.62 Bark from і. A blind listener heard и. |
| Lesson 3, `mene-zvaty-nina.mp3` | `0867d3c46d7f` | Мене́ зва́ти Ні́на. | 10 | 0.50 Bark from і. A blind listener heard и. |
| Lesson 4, `conversation-lesson-04-street.mp3` | `46608b617e61` | Приві́т! Як спра́ви? Приві́т! До́бре. А ти як? До́бре! А де Ві́ра? Вона́ там, де банк. Дя́кую! | 34 | 0.4 Bark from і. Each line alone, cut from the same take, raises no doubt about its и. |
| Lesson 5, `kyievi.mp3` | `975808aaabbb` | Ки́єві | 2 | 0.59 Bark from і. A blind listener heard и. |
| Lesson 7, `conversation-lesson-07-wrong-door.mp3` | `fde64fd3b7c2` | Це вхід? Ні, це ви́хід. Вхід там. | 16 | 0.54 Bark from і. A blind listener heard и. |
| Lesson 8, `kyiv-stolytsia.mp3` | `bde9894fb446` | Ки́їв — столи́ця. | 2 | 0.20 Bark from і. A blind listener heard и. |
| Lesson 8, `kyiv-stolytsia.mp3` | `bde9894fb446` | Ки́їв — столи́ця. | 10 | 0.23 Bark from і. A blind listener heard и. |
| Lesson 10, `conversation-lesson-10-desk.mp3` | `f7d2098a970e` | До́брий ве́чір! Як вас зва́ти? До́брий ве́чір! Мене́ зва́ти Ні́на. А прі́звище? Моє́ прі́звище — Ковале́нко. Ні́на Ковале́нко? Так, дя́кую! | 49 | 0.50 Bark from і. A blind listener heard и. |
| Lesson 8, `moie-misto-kyiv.mp3` | `b2b609096d64` | Моє́ мі́сто — Ки́їв. | 12 | 0.80 Bark from і. A blind listener heard и. |
| Lesson 9, `conversation-lesson-09-family-photo.mp3` | `9b9ad19003d1` | До́брий день! Мене́ зва́ти Марі́я. До́брий день! Мене́ зва́ти … Повторі́ть, будь ла́ска. Мене́ зва́ти Ні́на. А хто це? Це моя́ ма́ма. | 83 | 0.50 Bark from і. A blind listener heard и. |
| Lesson 9, `family-nina.mp3` | `e21e22d59bd0` | Мене́ зва́ти Ні́на. | 10 | 0.45 Bark from і. A blind listener heard и. |
| Lesson 9, `is-this-kyiv.mp3` | `a1d3613b87a4` | Це Ки́їв? | 5 | 0.47 Bark from і. A blind listener heard и. |
| Lesson 9, `mene-zvaty-nina.mp3` | `93a07a1220e9` | Мене́ зва́ти Ні́на. | 10 | 0.41 Bark from і. A blind listener heard и. |
| Lesson 10, `conversation-lesson-10-fence.mp3` | `6051e01077d1` | Приві́т! Як спра́ви? Приві́т! Норма́льно, дя́кую! А ти як? До́бре! Бува́й! Бува́й! | 44 | 0.63 Bark from і. A blind listener heard и. |
| Lesson 10, `conversation-lesson-10-coffee.mp3` | `6f7d460a6d2a` | Приві́т! Як тебе́ зва́ти? Мене́ зва́ти Андрі́й. Ду́же приє́мно! Мене́ зва́ти Ні́на. | 3 | 0.596 Bark from і. A blind listener heard и. |
| Lesson 5, `kyievi.mp3` | `8f40b4bc0bdb` | Ки́єві | 2 | 0.3 Bark from і. A listening model heard «и» in 4 of 4 answers; its controls were right. |
| Lesson 5, `magazine-mariia-kyiv.mp3` | `e2ba8a87c850` | Я живу́ в Ки́єві. | 11 | 0.6 Bark from і. A listening model heard «и» in 4 of 4 answers; its controls were right. |
| Lesson 5, `conversation-lesson-05-magazine.mp3` | `b4bb7f8e88e0` | До́брий день! Як вас зва́ти? До́брий день! Повторі́ть, будь ла́ска. Як вас зва́ти? Мене́ зва́ти Марі́я. Де ви живете́? Я живу́ в Ки́єві. Дя́кую! Ось журна́л. Ду́же дя́кую! До поба́чення! До поба́чення! | 112 | 0.1 Bark from і. Its line `magazine-mariia-kyiv.mp3` comes from the same take. A listening model heard «и» there in 4 of 4 answers; its controls were right. |
| Lesson 8, `moie-misto-kyiv.mp3` | `802c4da4e641` | Моє́ мі́сто — Ки́їв. | 12 | 0.2 Bark from і. A listening model heard «и» in 4 of 4 answers; its controls were right. |
| Lesson 8, `kyiv-stolytsia.mp3` | `21bf3a3893cc` | Ки́їв — столи́ця. | 2 | 0.7 Bark from і. A listening model heard «и» in 4 of 4 answers; its controls were right. |
| Lesson 3, `door-nina-name.mp3` | `0164ebe4cfcb` | Мене́ зва́ти Ні́на. | 10 | 0.36 Bark from і. A listening model heard «и» in «зва́ти» in 4 of 4 answers; its controls were right. |
| Lesson 8, `conversation-lesson-08-family.mp3` | `0506d2e78fb9` | Хто це? Це моя́ ма́ма. А це? Це мій та́то. А де ти? Ось я! А це мій кіт! | 43 | 0.7 Bark from і. Each line alone, cut from the same take, raises no doubt about its и. |
| Lesson 1, `conversation-lesson-01-strangers.mp3` | `db9750a31f29` | До́брий день! До́брий день! Мене́ зва́ти Оле́на. Як вас зва́ти? Мене́ зва́ти Іва́н. Ду́же приє́мно! | 64 | 0.29 Bark from і. Its line `strangers-ivan-name.mp3` comes from the same take. A listening model heard «и» in «зва́ти» there in 4 of 4 answers; its controls were right. |
| Lesson 3, `conversation-lesson-03-door.mp3` | `145cc0d2383a` | Хто там? Це Ві́ра! Приві́т! Приві́т! Як тебе́ зва́ти? Мене́ зва́ти Ні́на. Ду́же приє́мно! | 54 | 0.22 Bark from і. Its line `door-nina-name.mp3` comes from the same take. A listening model heard «и» in «зва́ти» there in 4 of 4 answers; its controls were right. |
| Lesson 9, `guest-book-nina-second-answer.mp3` | `3579c4927f53` | Мене́ зва́ти Ні́на. | 10 | 0.2 Bark from і. This row rests on a measurement; no listening answer confirms it. The letter model finds и here e⁸·⁰ times likelier than і. |
| Lesson 9, `guest-book-nina-kyiv.mp3` | `9f8b776b105f` | Це Ки́їв? | 5 | 0.1 Bark from і. The owner of the course listened and accepted it. |
| Lesson 9, `guest-book-mariia-kyiv.mp3` | `e763a560ad88` | Так, це Ки́їв. | 9 | 1.0 Bark from і. The owner of the course listened to this exact file and accepted it. The letter model finds и here e⁸·² times likelier than і. |
| Lesson 9, `conversation-lesson-09-guest-book.mp3` | `3acb7daedf48` | До́брий день! Мене́ зва́ти Марі́я. Як вас зва́ти? До́брий день! Повторі́ть, будь ла́ска. Мене́ зва́ти Ні́на. Ду́же приє́мно! Це Ки́їв? Так, це Ки́їв. А хто це? Це моя́ ма́ма. Дя́кую! До поба́чення! До поба́чення! | 85 | 0.2 Bark from і. Its line `guest-book-nina-second-answer.mp3` comes from the same take and is proven above. |
| Lesson 9, `conversation-lesson-09-guest-book.mp3` | `3acb7daedf48` | До́брий день! Мене́ зва́ти Марі́я. Як вас зва́ти? До́брий день! Повторі́ть, будь ла́ска. Мене́ зва́ти Ні́на. Ду́же приє́мно! Це Ки́їв? Так, це Ки́їв. А хто це? Це моя́ ма́ма. Дя́кую! До поба́чення! До поба́чення! | 109 | 0.1 Bark from і. Its line `guest-book-nina-kyiv.mp3` comes from the same take and is proven above. |
| Lesson 9, `conversation-lesson-09-guest-book.mp3` | `3acb7daedf48` | До́брий день! Мене́ зва́ти Марі́я. Як вас зва́ти? До́брий день! Повторі́ть, будь ла́ска. Мене́ зва́ти Ні́на. Ду́же приє́мно! Це Ки́їв? Так, це Ки́їв. А хто це? Це моя́ ма́ма. Дя́кую! До поба́чення! До поба́чення! | 121 | 0.6 Bark from і. Its line `guest-book-mariia-kyiv.mp3` comes from the same take and is proven above. |
| Lesson 9, `conversation-lesson-09-desk.mp3` | `7639e234aea4` | Як спра́ви? До́бре! А ти як? | 20 | 0.6 Bark from і. Its line `desk-mariia-return.mp3` comes from the same take and alone raises no doubt about its и. |

In the five files of lessons 15 to 17 with a computer voice the first vowel is louder and longer, measured over 25 ms. A vowel lasts here
while it stays within 10 dB of its loudest moment. In `eitherOne.mp3` the voice rises before «або́», so the pitch says nothing about the stress there.

The first model, which knows letters, sometimes hears another sound in a right recording. If the recording is in the next
table and in `MISHEARD_SOUND` in `scripts/a1_course/vowels.py`, and the model is not sure, its doubt is only a note. A sure
verdict still stops the lesson, except for the files of its own table below. A new row needs one
proof that the file has the sound of the page: a measurement, a controlled listening as described below the table, or, for a
whole conversation, its line from the same take that is proven so or raises no such doubt.

Recordings the letter model mishears:

| File | SHA-256 begins | Printed | It hears | By | What the sound shows |
| --- | --- | --- | --- | ---: | --- |
| Lesson 15, `ask.mp3`, computer voice Leda, «Чи це мій зо́шит?» | `178c8f0d6f3b` | чи це мій зошит | чи це мій зошид | 0.6 | −72 dB before the т, −19 dB in the vowel |
| Lesson 15, `deny.mp3`, computer voice Zephyr, «Ні, це не зо́шит.» | `80c89afe0193` | ні це не зошит | ні це не зошид | 0.1 | −60 dB before the т, −28 dB in the vowel |
| Lesson 15, `without.mp3`, computer voice Leda, «Це зо́шит?» | `851941cc9903` | це зошит | це зошид | 1.7 | −61 dB before the т, −18 dB in the vowel |
| Lesson 17, `de-zoshyt.mp3`, computer voice Zephyr, «Де зо́шит?» | `5cf2eaba886b` | де зошит | де зошид | 1.1 | −105 dB before the т, −17 dB in the vowel |
| Lesson 17, `de-foto.mp3`, computer voice Zephyr, «Де фо́то?» | `70d24c3aebbe` | де фото | де фота | 0.3 | the last о has its resonances at 429 and 1108 Hz; the а of the same voice at 721 to 820 and 1740 to 1799 Hz |
| Lesson 10, `pryvit-leda.mp3`, computer voice Leda, «Приві́т!» | `bda53eec8555` | привіт | прівіт | 0.1 | the и is 1.13 Bark from the voice’s і and 1.23 from the і of the same word; the limit is 0.6, or 1.0 with the stress |
| Lesson 10, `yak-vas-puck.mp3`, computer voice Puck, «Як вас зва́ти?» | `64b4cedc5389` | як вас звати | і як вас звати | −8.4 | one й of about 120 ms before the а, with no dip in loudness; a person’s accepted recording of the line has about 100 ms, another line of this voice about 130 ms |
| Lesson 1, `olha.mp3` | `1162cc20c9d6` | ольга | ойь га | -1.6 | A blind listener heard «О́льга». By -1.6, away 1.76. |
| Lesson 1, `teatr.mp3` | `396c1eb7f35b` | театр | тиатр | -4.4 | A blind listener heard «Теа́тр». By -4.4, away 0.78. |
| Lesson 1, `vowel-e.mp3` | `3e5d03e8b8f4` | е | ее | -3.9 | A blind listener heard «Е́». By -3.9, away 0.78. |
| Lesson 1, `vowel-i.mp3` | `01e4c4ab1f48` | і | іі | -5.0 | A blind listener heard «І́». By -5.0, away 1.01. |
| Lesson 1, `vowel-o.mp3` | `50ce9dc43a04` | о | е | -0.2 | A blind listener heard «О́». By -0.2, away 2.23. |
| Lesson 1, `vowel-u.mp3` | `95512a3f2b3c` | у | уну | 0.0 | A blind listener heard «У́». By 0.0, away 1.34. |
| Lesson 2, `conversation-lesson-02-glass-of-juice.mp3` | `752b187010ff` | привіт привіт сік так будь ласка дякую будь ласка | привід привіт сік так будь ласка дякую будь ласка | 0.5 | A blind listener heard «Приві́т! Приві́т! Сік? Так, будь ла́ска. Дя́кую. Будь ла́ска.». By 0.5, away 0.02. |
| Lesson 2, `guest-hi.mp3` | `28dbb40b605a` | привіт | привід | 1.2 | A blind listener heard «Приві́т». By 1.2, away 0.20. |
| Lesson 2, `olena-hi.mp3` | `f85d178c55c4` | привіт | привід | 3.6 | A blind listener heard «Приві́т». By 3.6, away 0.61. |
| Lesson 2, `olena-mum-is-here.mp3` | `b7e313960ba3` | мама тут а тато там | мама тут а тата там | 3.9 | A blind listener heard «Ма́ма тут, а та́то там.». By 3.9, away 0.25. |
| Lesson 3, `pryvit-leda.mp3` | `ff4777adcaae` | привіт | привід | 2.2 | A blind listener heard «Приві́т». By 2.2, away 0.36. |
| Lesson 3, `vira-nice.mp3` | `8f96fa4859f0` | дуже приємно | дуже приємна | 1.0 | A blind listener heard «Ду́же приє́мно». By 1.0, away 0.08. |
| Lesson 5, `quiet-nice.mp3` | `3903a76b0d34` | дуже приємно | дуже приємна | 1.4 | A blind listener heard «Ду́же приє́мно». By 1.4, away 0.12. |
| Lesson 1, `vowel-y.mp3` | `46bc19d38511` | и | ∅ | -2.0 | A blind listener heard «И́». By -2.0, away 0.00. |
| Lesson 3, `conversation-lesson-03-message.mp3` | `b0549ecfc505` | привіт ти де | привід ти де | 0.2 | A blind listener heard «Приві́т! Ти де́?». By 0.2, away 0.01. |
| Lesson 6, `goodnight-andrii.mp3` | `dcfcd01efd71` | добраніч | добреенч | -2.8 | A blind listener heard «Добра́ніч.». By -2.8, away 0.87. |
| Lesson 6, `this-cafe.mp3` | `80be86e24c6e` | це кафе | це каф | 1.1 | A blind listener heard «Це кафе́.». By 1.1, away 0.16. |
| Lesson 8, `kafe.mp3` | `c6d4ac153741` | кафе | каф | 1.3 | A blind listener heard «Кафе́.». By 1.3, away 0.32. |
| Lesson 9, `a-de-kit.mp3` | `4e3e901f1093` | а де кіт | а де кід | 0.3 | A blind listener heard «А де́ кі́т?». By 0.3, away 0.04. |
| Lesson 9, `boy-what.mp3` | `e5b1a29572f5` | що це | о це | 0.7 | A blind listener heard «Що́ це?». By 0.7, away 0.14. |
| Lesson 10, `duzhe-pryiemno-zephyr.mp3` | `bd445358c447` | дуже приємно | дуже приємна | 2.7 | A blind listener heard «Ду́же приє́мно.». By 2.7, away 0.23. |
| Lesson 10, `moie-prizvyshche.mp3` | `17cc02c5a066` | моє прізвище коваленко | моє прізвище коваленка | 2.6 | A blind listener heard «Моє́ прі́звище — Ковале́нко.». By 2.6, away 0.12. |
| Lesson 10, `pryvit-leda.mp3` | `4561592abf0d` | привіт | привід | 2.8 | A blind listener heard «Приві́т!». By 2.8, away 0.47. |
| Lesson 2, `conversation-lesson-02-olena-parents.mp3` | `a38540e459ef` | це мама а це тато мама тут а тато там | це мама а це тато мама тут а тата там | 1.0 | A blind listener heard «Це ма́ма, а це та́то. Ма́ма ту́т, а та́то та́м.». By 1.0, away 0.05. |
| Lesson 6, `conversation-lesson-06-two-photos.mp3` | `78d801fa2881` | що це це борщ а хто це це я де телефон тут | що це це борщ а хто це ци я де телефон тут | 3.0 | A blind listener heard «Що́ це? Це бо́рщ. А хто́ це? Це я́! Де телефо́н? Ту́т.». By 3.0, away 0.26. |
| Lesson 8, `moie-misto-kyiv.mp3` | `b2b609096d64` | моє місто київ | моє міста київ | 3.4 | A blind listener heard «Моє́ мі́сто — Ки́їв.». By 3.4, away 0.25. |
| Lesson 9, `conversation-lesson-09-friend.mp3` | `3b217cbd75e4` | привіт як справи добре дякую а ти як добре | привід як справи добре дякую а ти як добре | 0.4 | A blind listener heard «Приві́т! Як спра́ви? До́бре, дя́кую. А ти́ як? До́бре!». By 0.4, away 0.01. |
| Lesson 9, `ni-tse-ne-kit.mp3` | `f9954db28b85` | ні це не кіт це сік | ні це не кід це сік | 0.1 | A blind listener heard «Ні́, це не кі́т, це сі́к.». By 0.1, away 0.01. |
| Lesson 10, `conversation-lesson-10-fence.mp3` | `6051e01077d1` | привіт як справи привіт нормально дякую а ти як добре бувай бувай | привіт як справи привід нормально дякую а ти як добре бувай бувай | 1.0 | A blind listener heard «Приві́т! Як спра́ви? Приві́т! Норма́льно, дя́кую. А ти́ як? До́бре. Бува́й! Бува́й!». By 1.0, away 0.02. |
| Lesson 10, `conversation-lesson-10-glad.mp3` | `83f9493f997d` | дуже приємно я дуже радий | дуже приємна я дуже радий | 3.2 | A blind listener heard «Ду́же приє́мно. Я ду́же ра́дий.». By 3.2, away 0.29. |
| Lesson 4, `andrii-hi.mp3` | `37536e6d3960` | привіт добре а ти як | привід добре а ти як | 0.3 | A blind listener heard «Приві́т! До́бре. А ти́ я́к?». By 0.3, away 0.03. |
| Lesson 4, `conversation-lesson-04-street.mp3` | `5226d96c10e1` | привіт як справи привіт добре а ти як добре а де віра вона там де банк дякую | привід як справи привіт добре а ти як добре а де віра вона там де банк дякую | 0.3 | A blind listener heard both greetings as «Приві́т!». By 0.3, away 0.01. |
| Lesson 3, `vira-vira-pavlo.mp3` | `f2c93b737702` | це павло | це павла | — | A listening model heard «Павло́» in 4 of 4 answers; its controls were right. |
| Lesson 3, `door-vira-pleased.mp3` | `3dd60f89d684` | дуже приємно | дуже приємна | — | A listening model heard «приє́мно» in 4 of 4 answers; its controls were right. |
| Lesson 5, `magazine-editor-home.mp3` | `2e724f0c7803` | де ви живете | де ви живети | — | A listening model heard «живете́» in 4 of 4 answers; its controls were right. |
| Lesson 7, `two-doors-mariia-open.mp3` | `6444732d03b3` | кафе відчинено | кафе відчинена | — | A listening model heard «відчи́нено» in 4 of 4 answers; its controls were right. |
| Lesson 8, `conversation-lesson-08-family.mp3` | `0506d2e78fb9` | хто це це моя мама а це це мій тато а де ти ось я а це мій кіт | хто це це моя мама а це це мій тато а де ти ось я а це мій кід | — | Each line alone, cut from the same take, is heard with the right sounds. |
| Lesson 3, `door-nina-welcome.mp3` | `a0505b980cb5` | привіт | привід | — | A listening model heard a voiceless [т], and the «и» too, in 4 of 4 answers; its controls were right. |
| Lesson 3, `conversation-lesson-03-door.mp3` | `145cc0d2383a` | хто там це віра привіт привіт як тебе звати мене звати ніна дуже приємно | хто там це віра привід привіт як тебе звати мене звати ніна дуже приємно | — | Its line `door-nina-welcome.mp3` comes from the same take. A listening model heard a voiceless [т] there in 4 of 4 answers; its controls were right. |
| Lesson 6, `red-patch-mariia-borshch.mp3` | `928cb4f63fe4` | це борщ | це боршть | — | A listening model heard «борщ», not «борт», in 4 of 4 answers; its controls were right. |
| Lesson 9, `bowl-nina-borshch.mp3` | `949388e67c70` | це борщ | це борть | -2.1 | By -2.1, away 1.12. A blind listener heard «борщ», not «борть», in 16 of 16 answers; its controls were right. The voice stops at 760 ms. From 820 to 920 ms follows a loud voiceless [ш], −31 to −21 dBFS above 2 kHz and −46 dBFS or less below 450 Hz. Then come a closure of about 70 ms and the noise of [ч]. «Борть» has no [ш]. Anna Ohoiko’s `borshch.mp3` of lesson 1 shows the same three steps. |
| Lesson 9, `conversation-lesson-09-guest-book.mp3` | `3acb7daedf48` | добрий день мене звати марія як вас звати добрий день повторіть будь ласка мене звати ніна дуже приємно це київ так це київ а хто це це моя мама дякую до побачення до побачення | добрий день мене звати марія як вас звати добрий день повторіть будь ласка мене звати ніна дуже приємна це київ так це київ а хто це це моя мама дякую до побачення до побачення | 3.6 | Its line `guest-book-mariia-pleased.mp3` comes from the same take. The owner of the course listened and accepted it. |
| Lesson 10, `library-nice.mp3` | `7788cbe4986a` | дуже приємно | дуже приємна | 0.6 | Distance 0.05. The same words in the whole conversation are recognised as printed, and a person listened to the whole take and accepted it, 29 December 2026. |

A «д» keeps the voice while the mouth is closed. Before this «т» the sound falls to silence, so the consonant is «т».
In the table, ∅ means that the model wrote no letters. In both tables “—” under “By” means that the listening result came
without that number.
In `yak-vas-puck.mp3` no spelling with one other sound fits better than the printed one, so “By” is below zero. The doubt comes from the extra «і» that
the model writes: 0.71 for each letter, just over the limit of 0.7.

The listening model of these rows hears one clip at a time and answers a closed question four times or more, with the
answers in another order each time. It never sees the expected answer. Recordings that were wrong on purpose are its
controls. This is a controlled listening. A row may also rest on a blind listener, as the older rows do. A row for a whole
conversation rests on its line, which is cut from the same take.

Recordings the sure letter model mishears:

| File | SHA-256 begins | Printed | It hears | By | What the sound shows |
| --- | --- | --- | --- | ---: | --- |
| Lesson 3, `vira-vira-pleased.mp3` | `a190e16d81bf` | дуже приємно | дуже приємна | — | A listening model heard [о] in «приє́мно» in 4 of 4 answers; its controls were right. |
| Lesson 5, `iryna-editor-pleased.mp3` | `1a1c1f7f5bb2` | дуже приємно | дуже приємна | — | A listening model heard [о] in «приє́мно» in 4 of 4 answers; its controls were right. |
| Lesson 9, `guest-book-mariia-pleased.mp3` | `6e5e11652fed` | дуже приємно | дуже приємна | 5.6 | The owner of the course listened and accepted it. |

The letter model calls «приє́мно» in these recordings of computer voices «приємна» and is sure. For the first two a listening model that doesn’t know the
expected word heard the [о] every time, and heard [а] in every «приємна» that was wrong on purpose. `MISHEARD_SURE` in
`scripts/a1_course/vowels.py` names exactly these files. A sure verdict on any other file stands.

Words whose vowels cannot be measured:

| File | SHA-256 begins | Printed | Proof |
| --- | --- | --- | --- |
| Lesson 3, `nina.mp3`, also in lesson 9 | `7d40b344423c` | Ні́на | The letter model finds «ніна» e⁵·⁸ times likelier than any spelling one sound away. No resonance can be measured, so nothing else speaks for or against its vowels. |

A computer word with «и» or «і» otherwise needs a measured vowel. `UNMEASURED` in `scripts/a1_course/vowels.py` names this
file by its SHA-256. The letters and the stress of the file are still checked.

Fast endings confirmed by listening or by the raw take:

| File | SHA-256 begins | Printed | Fade | Proof |
| --- | --- | --- | ---: | --- |
| Lesson 1, `vowel-o.mp3` | `50ce9dc43a04` | о | 40 ms | A blind listener heard the whole end of «О́». |
| Lesson 4, `assistant-goodbye.mp3` | `bab0ebc0a45c` | До поба́чення! | 40 ms | The raw take has the same end: it falls below −50 dBFS and stays there for its last 90 ms, and the file keeps all of it. |
| Lesson 4, `conversation-lesson-04-shop.mp3` | `8b0e926d9b91` | До́брий день! До́брий день! Хліб, будь ла́ска. Це все? І сік. Ось хліб, а ось сік. Дя́кую! До поба́чення! До поба́чення! | 40 ms | The raw take has the same end: it falls below −50 dBFS and stays there for its last 90 ms, and the file keeps all of it. |
| Lesson 5, `conversation-lesson-05-table.mp3` | `b5db7bdde879` | До́брий день! Як вас зва́ти? До́брий день! Повторі́ть, будь ла́ска. Як вас зва́ти? Мене́ зва́ти Марі́я. Я живу́ в Ки́єві. Дя́кую! Ось, будь ла́ска. Ду́же дя́кую! До поба́чення! Будь ла́ска. До поба́чення! | 40 ms | A blind listener heard the whole end of «До́брий де́нь! Як ва́с зва́ти? До́брий де́нь! Повторі́ть, будь ла́ска. Як ва́с зва́ти? Мене́ зва́ти Марі́я. Я живу́ в Ки́єві. Дя́кую! О́сь, будь ла́ска. Ду́же дя́кую! До поба́чення! Будь ла́ска. До поба́чення!». |
| Lesson 5, `ya-zhyvu-v.mp3` | `6fa268c23ee0` | Я живу́ в … | 20 ms | A blind listener heard the whole end of «Я живу́ в». |
| Lesson 5, `zhyvu-leda.mp3` | `9127cbd7df52` | живу́ | 30 ms | A blind listener heard the whole end of «Живу́.». |
| Lesson 1, `vowel-u.mp3` | `95512a3f2b3c` | у | 40 ms | A blind listener heard the whole end of «У́». |
| Lesson 3, `conversation-lesson-03-next-vira.mp3` | `36a2938cb57b` | А де Ві́ра? Вона́ там. | 40 ms | A blind listener heard the whole end of «А де́ Ві́ра? Вона́ та́м.». |
| Lesson 5, `editor-goodbye.mp3` | `f8ed20b26730` | До поба́чення! | 40 ms | A blind listener heard the whole end of «До поба́чення.». |
| Lesson 3, `conversation-lesson-03-door.mp3` | `145cc0d2383a` | Хто там? Це Ві́ра! Приві́т! Приві́т! Як тебе́ зва́ти? Мене́ зва́ти Ні́на. Ду́же приє́мно! | 40 ms | The raw take is quiet for about 490 ms after the last word, from 10,240 to 10,730 ms. The same end passes in the line `door-vira-pleased.mp3`. |
| Lesson 3, `vira-vira-him.mp3` | `cc4a4eb473be` | Так, це він. | 40 ms | A listening model heard the whole [н] in 4 of 4 answers. It named both clips with a cut end each time. |
| Lesson 7, `cafe-mariia-door-thanks.mp3` | `1ba763bfb58c` | Дя́кую! | 30 ms | In the raw take the last sound falls by 9, 16, 27, 40 and 47 dB below the loudest moment in steps of 10 ms. Then 140 ms of quiet follow and the take ends, so the cutter removed no sound. |
| Lesson 7, `conversation-lesson-07-cafe.mp3` | `d595e6540ca3` | До́брий день! Це вхід? До́брий день! Ні, це ви́хід. Вхід там. Ще зачи́нено. Дя́кую! Будь ла́ска! Дя́кую! | 30 ms | It ends with the line of the row above, from the same take. In the raw take the last sound falls by 9, 16, 27, 40 and 47 dB below the loudest moment in steps of 10 ms. Then 140 ms of quiet follow and the take ends, so the cutter removed no sound. |
| Lesson 6, `this-cafe.mp3` | `8f192523b146` | Це кафе́. | 40 ms | In the raw take the last е falls to the noise of the room. About 200 ms of that noise follow, then about half a second of digital silence. |

A recording whose raw take begins with its first sound. `WHOLE_STARTS` in `scripts/a1_course/sound.py` names each file by its
SHA-256, so a new cut or another file is refused again. Every other check still applies.

| File | SHA-256 begins | First words | Edge | Proof |
| --- | --- | --- | ---: | --- |
| Lesson 10, `library-welcome.mp3` | `fbb9065b4d05` | До́брий ве́чір! | −22.4 dB | The raw take already sounds at its first sample, so the cutter removed nothing. The voiced hold of the first [д] lasts 55 ms. In 29 other takes of this scene it lasts between 35 and 220 ms. |
| Lesson 10, `conversation-lesson-10-library.mp3` | `5e894c0f1bb3` | До́брий ве́чір! | −23.4 dB | The whole take. It begins with the line of the row above. |

A computer word needs a row in the lesson’s `voices.tsv` with the file stem, exact text, speaker
and a reason in `original` or `reason` (`none exists`, `wrong stress` or `unclear vowel`).
The sound reviewer must run `--receipts` for the word. The receipt must contain measured vowels when the word contains «и» or «і»,
unless `UNMEASURED` names this very file by its SHA-256 together with the word. The word in the receipt may differ from the
word in the lesson data by capitals and by one closing full stop or exclamation mark. For a bare vowel it may be the label of
the button, “Play the vowel А”. A question mark, “…” or repeated marks make another text.

A word left in print gets a row in the lesson's `voices.tsv`: the word in the column `text`, `no recording`
in the column `speaker`, the reason in the column `original`. The check then doesn't ask for its sound and prints the word and
the reason at each run. It refuses a listen button that plays such a word, more than five such words in a lesson, a row of
several words, two rows for one form and a row without a reason. Each form of a word on the page needs its own row. «В» and
«у» do too: a recording or a row of one says nothing about the other.

In a lesson with `everyWordAloud`, this exception covers only the named word. Every phrase on the
`aloud` list needs its own recording. In other lessons an exercise item and a letter card may then stand in print without a recording, if the line that would play has such a
word: «Кафе́ відчи́нено?» has no recording when «відчи́нено» has none. A letter follows the word of its card. The item
must be solvable from print. If an exercise has such an item, no text of that exercise may tell the learner to listen,
also when other items of it play: not its heading, its instruction, a question, an option, a hint, a label or the
feedback. A question needs the word in the question, the right option or the picture, not only in the feedback. A word
to type needs a prompt with its meaning, not “Word 3”. An exercise about stress always needs its recordings. For every
other line a missing recording stays a fault.

For any other list of recordings: `.venv/bin/python -m scripts.a1_course.vowels list.tsv --page doubts.html`.

A link that refuses the machine but opens for a person gets `"opened": true`,
and the video of a letter also its `"title"`.

What the check needs: the lesson stands in `<main>` with its title as the `h1`; exercises have the heading
"Exercise N. Name"; the lesson's word list is in `section id="words"`;
`lesson.ts` exports `recordings`, file name to `{ source }`. A new exercise type needs a rule in
`scripts/a1_course/exercises.py`; without one the check fails.

With `everyWordAloud: true` in the lesson's data, each Ukrainian word or phrase on the page gets a play button by itself if a
recording in `sounds` has exactly the same words; a question and a statement are different, and a sentence is never put together
from words. If two recordings have the same words, the one with the same final mark plays, otherwise the first one in `sounds`.
A phrase that the speaker leaves open, such as «Мене́ зва́ти …», gets its button if the recording's text ends with “…” too;
otherwise the page takes the “…” for a gap to fill, and the list below does not name it.
A choice of an answer gets its button only after the learner has answered. So does every statement of a `true-false` exercise
in which not all statements have a recording: otherwise the button could tell which ones are true.
To see which texts still have no recording, run `.venv/bin/python -m scripts.a1_course.aloud 3`; with `--json` it prints the
same list as data.

A table with speakers, a `talk` exercise and an `order` exercise can also name one recording of the whole conversation:
`conversation: { url, text }`, where `text` is all of its lines. The page then shows the button “Play the conversation” above the
lines; in an `order` exercise it comes only after the learner has found the right order.
The single-take check follows that button. Two tables in one part can use separate takes or share one.
Without whole-conversation playback, the check groups table lines by part as before.
For a speaking exercise, #14959 passes the lesson's `conversation` setting through to the rendered
`DialogueBox`. The single-take check skips a talk when that rendered setting is `false`. The lines of the speaker
“You” may be silent there, because the learner says them. Every other line still needs its recording.

**The lines come first.** A learner meets each line of a conversation alone, with its own sound button, and only then the
button for the whole. A lesson gets this order with `linesFirst: true` in its data: the button then stands below its table.
When one recording spans several tables, put `conversation` on the last of them. The check (`scripts/a1_course/pieces.py`)
compares the recording with the lines before the button once from left to right and names each line that is missing there or
has no sound button of its own before the button. A `talk` exercise follows the same rule, also when its button plays line
after line: its lines have their buttons before it, and its recording says nothing beyond them. Whether each line also has
its English before the button is a question for the closing reading. When every lesson has the switch, it goes and this
order stays.
