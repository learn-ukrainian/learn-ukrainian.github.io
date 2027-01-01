# English meanings: which batch size works best (#14568)

Gemini Neon and GPT Sol each get the same 100 Ukrainian meanings at 25, 50 and 100 meanings per request, and
once all 200 in one request. The table shows, for each model and size, how many answers are missing, doubled,
swapped, empty, wrong or too thin, how often the two models agree, and the tokens and minutes for 1,000 meanings.

## Files

| File | What it is |
| --- | --- |
| `testset.jsonl` | 200 frozen rows: id, word with stress, word class, ONE Ukrainian meaning, its source and reference. SHA-256 in `testset.sha256`; the script refuses an edited file. |
| `picks.tsv` | The chosen words and which meaning to take; `probe freeze` rebuilds `testset.jsonl` from them. |
| `instruction.md` | What the models are told: the check-never-guess, never-through-Russian and "not sure" rules of the tutor prompt, without its persona or teaching modes, and the answer format. |
| `controls.jsonl` | 40 answers settled beforehand from the Ukrainian meaning (19 ok, 16 wrong, 5 thin), planted in the blind sheet to check the reader. |
| `samples/` | Stored sample answers and task records, for the tests and to try the table. |
| `probe.py` | The one script. |

Mix: 45 everyday nouns, 35 verbs with their aspect, 25 adjectives, 15 small words (бо, ж, аж …), 7 pairs
written alike with different stress, 16 words with four or more meanings, 30 idioms from the
«Фразеологічний словник» (table `frazeolohichnyi`) and 20 traps (paronyms, false friends, words a machine
reads as Russian). Meanings come from the ULIF short meaning, else СУМ-20, else ВТС, named on every row;
nothing comes from the old articles, СУМ-11, a Russian source or our old English data. The rows were shuffled
once at freeze time, so every size reads them in the same order. The first 100 hold every kind:
24 nouns, 18 verbs, 18 idioms, 12 words with many meanings, 8 from the stress pairs, 7 small words, 7 adjectives
and 6 traps.

## Requests

| Size | Requests per model | Rows |
| --- | --- | --- |
| 200 | 1 | all 200 |
| 100 | 1 | first 100 |
| 50 | 2 | first 100 |
| 25 | 4 | first 100 |
| 10, only if 25 beats 50 | 10 | first 100 |

That makes 8 requests and 500 meanings per model, 16 requests in all. At an assumed 30,000 tokens of fixed cost
a request (rules, agent prompt, Sources lookups) it comes to about 274,000 tokens per model; size 10 would add
about 312,000 per model. The table reports the real numbers from the task records.

Sizes are compared on the first 100 rows, which every size answers. Rows 101 to 200 of the one large request
have a line of their own. It is only a hint whether answers get worse late in a long batch: the words are others,
with 14 traps instead of 6.

**Choosing the size:** take the largest size whose faults on w001–w100 are fewer than 5 above the best size.
With 100 words a smaller difference can be chance. "25 beats 50" means the same: at least 5 fewer faults.
`faults` adds up missing, swapped, empty, wrong and thin; without the reader's verdicts it lacks the last two.

## Commands

The script starts no task. The lead starts every order, read-only, with the file name without `.md` as the task
ID. The label in `--run` begins every task ID, so answers of two runs cannot be mixed up.

```bash
PROBE=".venv/bin/python -m scripts.atlas.english_batch.probe"
DIR=<folder outside the repository>
$PROBE orders --run 0101a --out "$DIR/orders"          # 16 files; prints the model for each. Size 10: --sizes 10
# start the orders; then copy each task record <task-id>.json and reply <task-id>.result to $DIR/answers
$PROBE table --run 0101a --answers "$DIR/answers"      # the table without the reader's verdicts
$PROBE sheet --run 0101a --answers "$DIR/answers" --out "$DIR"   # blind_sheet.tsv; sheet_key.json is kept back
$PROBE table --run 0101a --answers "$DIR/answers" --verdicts <the reader's filled sheet> --key "$DIR/sheet_key.json"
```

Sol runs at effort `high`; the effort of Neon is part of its model name. An order that failed is started again
with `-2` after its task ID. An answer from another run or model, or without its task record, is named under the
table and not counted. `foreign` counts answer lines for ids that the order did not ask for.

## The reader

`blind_sheet.tsv` joins the answers of all runs for each meaning, without model or size, with the 40
control answers among them. One independent reader fills the `verdict` column with:

- `ok`: right for this meaning and enough for a learner;
- `wrong`: another meaning, a false friend, a literal or Russian reading, or nonsense;
- `thin`: not wrong, but too general or vague to teach this meaning.

The table credits each verdict back to every run that gave that answer and reports how many control answers
the reader judged as settled beforehand.
