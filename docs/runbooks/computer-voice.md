# Computer-made Ukrainian voices for A1

## 1. When to use a computer voice

Keep the human recordings. Try Anna Ohoiko’s recordings first, then Wikimedia Commons.
Use a computer voice for a whole line or phrase when no suitable human recording is available.
For a single word, put its file stem, exact stressed text and computer speaker in the lesson’s
`voices.tsv`. Give the reason in `original` or `reason` using `none exists`, `wrong stress` or
`unclear vowel`. The word needs the same sound run as a line and measured vowels in its receipt.
The [course rules](../../plans/a1-course/README.md) cover words left in print.

## 2. Order a whole conversation

Use [Google Gemini speech generation](https://ai.google.dev/gemini-api/docs/speech-generation)
with `gemini-3.8-flash-tts` for two speakers in one take. Use `gemini-3.8-flash-lite-tts`
for a standalone phrase or word. The two older preview models retire on 30 January 2027.
Use the current models for every new order. The [A1 cast and style instructions](../../plans/a1-course/README.md#computer-voices)
apply across lessons. Keep each person’s voice even when two people say the same words.
Never use HolosTTS for A1. The old lesson 2 generator reproduces a previous edition only.
Have the owner hear a sample before adding a new voice to the cast.

Read the lesson’s exported `recordings`. Send the coordinator each conversation as one
ordered scene, with both speakers and their voices. Keep every turn in the same request.
For standalone recordings send a UTF-8 `lines.json` array with one object per destination.
Use these six fields for each line.

| Field | What to send |
| --- | --- |
| `lesson` | Two-digit lesson number as a string, such as `"07"` |
| `file` | Recording key followed by `.mp3`, such as `"entry-ask.mp3"` |
| `person` | Speaker from the cast table |
| `voice` | That person’s Gemini voice name, with the same capitalisation |
| `style` | The speaker’s opening sentence, any direction for this line and the shared instruction, separated by spaces |
| `text` | Exact `uk` value, including combining acute accents, apostrophes and punctuation |

Check every destination against its play button. Keep the existing file names.
A question and its answer on one button stay together. A button that repeats a turn uses
the same file as that turn. Ask the coordinator to keep completed
takes when resuming an order. Check the first take for the right words, accent and
expression before spending the rest of the batch. Stop if the voice reads the instructions.

Cut each line from the same raw take at the pauses between turns. Keep each phrase
in a single file. Never join separate recordings to make a sentence. For a reading exercise, play the
complete answer after the learner responds so the recording cannot give it away.

## 3. Prepare the files and credits

Match the existing mono MP3 settings and the median speech level in each lesson.
Use `ffprobe` for the format and `scripts.a1_course.sound.measure` for the level, wait,
length and edges. Keep quiet space at both ends so the first and last sounds survive.
Put the files in `site/public/audio/a1/lesson-NN/`.

Fill `plans/a1-course/recordings.tsv` after installing the MP3s. For a conversation, use
the coordinator’s `recorded.jsonl` with the raw take’s name, model, date (`at`), SHA-256,
`way` set to `one take`, voices, scene and lines. Each line gives its file stem, speaker
and style. Select the take you used, for example

```sh
.venv/bin/python -m scripts.a1_course.recordings add recorded.jsonl --take lesson-04-shop-1.wav
```

The command records `conversation` and the same raw checksum on every line of that take.
If the page plays the whole MP3, add its own row with way `conversation`, its file checksum,
and the model and raw checksum of that take.
For each standalone file add the site-relative path, MP3 SHA-256, model, voice, date,
`phrase` or `list`, instruction and raw SHA-256 in the register’s column order.
Replace the row when you replace the file. Check the names with
`.venv/bin/python -m scripts.a1_course.recordings list`.

In `lesson.ts`, set `voice` to `computer-` followed by the voice name and `source` to
`https://ai.google.dev/gemini-api/docs/speech-generation`. Update any matching
`voices.tsv` rows. In the same credit paragraph, say “computer-made voice”, link to the
source and list only the voices heard on the page. For example, “Some of the sentences are read
by two computer-made voices from [Google Gemini](https://ai.google.dev/gemini-api/docs/speech-generation),
called Leda and Puck.”
Keep the human credits and their licences intact.

## 4. Check each take

For a first check, put a tab-separated list beside the audio in scratch. Use one row per
file without a header. Give its relative path, exact stressed text, speaker and source URL.
Run from the checkout with `out` set to that scratch directory.

```sh
.venv/bin/python -m scripts.a1_course.vowels "$out/list.tsv" --facts "$out/heard.jsonl" --page "$out/doubts.html"
```

Read every result. A successful exit can include doubts. Send the coordinator one second
list containing just the wrong and doubtful takes, with the reasons alongside the list.
Check the replacements again. Never carry a listening decision or a stress exception
over to new audio. Only a person who has listened can mark a file as heard.

Build the site and have the sound reviewer renew the [course receipts](../../plans/a1-course/README.md)
on the designated machine. Set `lesson` to the lesson number.

```sh
npm --prefix site run build:shell
.venv/bin/python -m scripts.a1_course.check "$lesson" --receipts --page "$out/doubts.html"
.venv/bin/python -m scripts.a1_course.check "$lesson"
```

Have a fluent speaker listen for natural rhythm and clear questions. Request a fresh take
if a line sounds sad or flat. The voice should sound warm and alive. Play every changed
line on the lesson page at phone and desktop widths. Confirm the button plays the right
words, that the credits match, and that no recording cuts off. Follow the
[page version procedure](page-versions.md) for a published lesson.
