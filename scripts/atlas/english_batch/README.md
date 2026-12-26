# English meanings: which batch size works best (#14568)

Gemini Neon and GPT Sol each get the same 200 Ukrainian meanings at 10, 25, 50, 100 and 200 meanings per
request. The table shows, for each model and size, how many answers are missing, doubled, swapped, empty,
wrong or too thin, how often the two models agree, and the tokens and minutes for 1,000 meanings.

## Files

| File | What it is |
| --- | --- |
| `testset.jsonl` | 200 frozen rows: id, word with stress, word class, ONE Ukrainian meaning, its source and reference. SHA-256 in `testset.sha256`; the script refuses an edited file. |
| `picks.tsv` | The chosen words and which meaning to take; `probe freeze` rebuilds `testset.jsonl` from them. |
| `instruction.md` | What the models are told: the check-never-guess, never-through-Russian and "not sure" rules of the tutor prompt, without its persona or teaching modes, and the answer format. |
| `controls.jsonl` | 40 answers settled beforehand from the Ukrainian meaning (19 ok, 16 wrong, 5 thin), planted in the blind sheet to check the reader. |
| `samples/` | Stored sample answers and records for the dry run and the tests. |
| `probe.py` | The one script. |

Mix: 45 everyday nouns, 35 verbs with their aspect, 25 adjectives, 15 small words (бо, ж, аж …), 7 pairs
written alike with different stress, 16 words with four or more meanings, 30 idioms from the
«Фразеологічний словник» (table `frazeolohichnyi`) and 20 traps (paronyms, false friends, words a machine
reads as Russian). Meanings come from the ULIF short meaning, else СУМ-20, else ВТС, named on every row;
nothing comes from the old articles, СУМ-11, a Russian source or our old English data. The rows were shuffled
once at freeze time, so every size reads them in the same order.

## Requests

| Size | Requests per model | Rows |
| --- | --- | --- |
| 200 | 1 | all 200 |
| 100 | 2 | all 200 |
| 50 | 4 | all 200 |
| 25 | 4 | first 100 |
| 10 | 10 | first 100 |

That makes 21 requests and 800 meanings per model, 42 requests in all. The prompts themselves come to about
59,000 tokens per model. Each request also carries the harness's fixed cost (rules, agent prompt, any
Sources lookups); at an assumed 30,000 tokens a request the total is about 690,000 tokens per model and
1.4 million for both. This is a rough figure: lookups can raise it, most of all at size 10, where the fixed
cost comes ten times. The table reports the real numbers from the task records.

## Commands

```bash
PY=.venv/bin/python
OUT=<run directory outside the repository>
$PY -m scripts.atlas.english_batch.probe plan
# one command per run; each starts its requests as read-only dispatch tasks, waits, stores the replies
# and prints the table. Runs of more than 15 minutes belong in a detached session.
for model in neon sol; do
  for size in 200 100 50 25 10; do
    $PY -m scripts.atlas.english_batch.probe run --model "$model" --size "$size" --label <unique label> --out "$OUT"
  done
done
$PY -m scripts.atlas.english_batch.probe sheet --out "$OUT"   # blind_sheet.tsv for the reader, sheet_key.json kept back
$PY -m scripts.atlas.english_batch.probe table --out "$OUT" --verdicts <the reader's filled sheet>
```

Neon runs with `--agent agy --agy-account b`, Sol with `--agent codex --codex-account b-sub --effort high`,
both `--mode read-only`. `run ... --dry-run` passes `--dry-run` to the dispatcher and scores `samples/`
instead of live replies.

## The reader

`blind_sheet.tsv` joins the answers of all runs for each meaning, without model or size, with the 40
control answers among them. One independent reader fills the `verdict` column with:

- `ok`: right for this meaning and enough for a learner;
- `wrong`: another meaning, a false friend, a literal or Russian reading, or nonsense;
- `thin`: not wrong, but too general or vague to teach this meaning.

The table credits each verdict back to every run that gave that answer and reports how many control answers
the reader judged as settled beforehand.
