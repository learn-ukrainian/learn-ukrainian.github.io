# Computer-made Ukrainian voices for A1

## 1. When to use a computer voice

Keep the human recordings. Try Anna Ohoiko’s recordings first, then Wikimedia Commons.
Use a computer voice only for a whole line with no suitable recording by a person.
For a missing single word, follow the [course rules](../../plans/a1-course/README.md)
for words left in print. The site plays static MP3s.

## 2. Order the lines together

Use [Google Gemini speech generation](https://ai.google.dev/gemini-api/docs/speech-generation)
with `gemini-3.8-flash-lite-tts`. The [A1 cast and style instructions](../../plans/a1-course/README.md#computer-voices)
apply across lessons. Keep each person’s voice even when two people say the same words.
Never use HolosTTS for A1. The old lesson 2 generator reproduces a previous edition only.
Have the owner hear a sample before adding a new voice to the cast.

Read the lesson’s exported `recordings`. Send the recording coordinator one UTF-8
`lines.json` array with one object per destination. Use these six fields.

| Field | What to send |
| --- | --- |
| `lesson` | Two-digit lesson number as a string, such as `"07"` |
| `file` | Recording key followed by `.mp3`, such as `"entry-ask.mp3"` |
| `person` | Speaker from the cast table |
| `voice` | That person’s Gemini voice name, with the same capitalisation |
| `style` | The speaker’s opening sentence, any direction for this line and the shared instruction, separated by spaces |
| `text` | Exact `uk` value, including combining acute accents, apostrophes and punctuation |

Check every destination against its play button. Keep the existing file names.
A question and its answer on one button stay together. For identical text, voice and
style, request one take and list every destination. Ask the coordinator to keep completed
takes when resuming an order. Check the first take for the right words, accent and
expression before spending the rest of the batch. Stop if the voice reads the instructions.

Use one continuous take for the whole line. You can cut a line from a longer recording.
Never join separate recordings to make a sentence. For a reading exercise, play the
complete answer after the learner responds so the recording cannot give it away.

## 3. Prepare the files and credits

Match the existing mono MP3 settings and the median speech level in each lesson.
Use `ffprobe` for the format and `scripts.a1_course.sound.measure` for the level, wait,
length and edges. Keep quiet space at both ends so the first and last sounds survive.
Put the files in `site/public/audio/a1/lesson-NN/`.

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
