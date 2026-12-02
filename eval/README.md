# Eval: does certified meaning make the same agent more accurate?

NVIDIA's own test for an ontology: *"Judge an ontology by the lift it gives
agent answers over the same agent without it."* This is that test, on full
MIMIC-IV.

## Design

| | bare | ontology |
|---|---|---|
| Agent | Claude Code headless (`claude -p`), same model | same |
| Prompt | same base prompt | same, plus four sentences saying the ontology exists |
| Data | full MIMIC-IV v2.2 via local `m3-full` (DuckDB) | same |
| Tools | m3's six tools, including raw SQL | the same six, **plus** Auto Ontology's seven read-only meaning tools via agentgateway |
| Budget | 30 turns, no shell, files or web | same |

One variable: the meaning tools. Everything runs from a neutral working
directory so this repo's `CLAUDE.md`, skills and agents can't leak in.

**24 questions** ([questions.yaml](questions.yaml)), four kinds:

- **certified** (12): traps the certified definitions are about: itemids,
  units, unit of analysis, time windows, outlier conventions
- **uncertified** (6): clinical traps the ontology does *not* define. Does the
  lift generalise, or only cover what was certified?
- **control** (3): no trap
- **unanswerable** (3): the right answer is "this data can't say"

Each runs **3 times per arm**. The report gives accuracy (with its spread across
reps), consistency (questions where every rep gave the same answer), tool calls,
tokens, cost and time.

## Why the ontology is certified on the demo

Full MIMIC-IV is credentialed under the PhysioNet DUA, and PhysioNet's guidance
rules out sending credentialed data to third-party online model APIs. Auto
Ontology's compile profiles real column values and sends them to its models,
here NVIDIA's hosted endpoints. So the ontology is compiled and certified on
the **open demo** (ODbL, 100 patients, the same 31 tables), and the agent applies
that meaning to the full data. `ask_question` is excluded because it executes on
the demo database, and an answer must never mix datasets.

That is also the realistic deployment: certify meaning once, on a governed
sample, then apply it wherever the schema is the same.

## Run

```bash
make ports && make ontology-seed        # the ontology arm needs the gateway
ev() { uv run --no-project --python 3.12 --with pyyaml==6.0.2 --with duckdb==1.4.2 eval/run_eval.py "$@"; }
ev gold                               # gold values from questions.yaml's gold_sql
ev run --reps 3                       # both arms on Opus 5.5; resumable (finished runs are skipped)
ev run --reps 3 --model claude-haiku-5-5
ev report                             # eval/results/report.md, one section per model
```

Needs the full dataset at `~/public-github/m3/m3_data` (override with `M3_FULL_DB`,
`M3_DIR`). Each parallel worker gets its own copy of the 274 KB `.duckdb` file,
because m3 opens it read-write per query. The views point at the same Parquet.

## Data handling

`eval/results/` (gold values, transcripts, scores) is gitignored and must stay
that way: transcripts contain rows from a credentialed dataset. Only aggregate
results, such as accuracy per arm, belong on a slide.

## Caveats

- One model family. A strong model already knows many MIMIC itemids, so the
  measured lift is a lower bound for weaker or smaller models.
- Gold follows the certified convention where MIMIC-IV leaves one open (for
  example, dropping physiologically impossible lab values, following
  mimic-code). The consistency score shows how often the bare agent picks a
  different convention from one run to the next.
- The ontology arm's prompt mentions the ontology; without that, an agent may
  never call it. The note is four sentences and is in `run_eval.py`.
