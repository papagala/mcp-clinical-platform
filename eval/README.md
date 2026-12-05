# Eval: does certified meaning make the same agent more accurate?

NVIDIA's own test for an ontology: *"Judge an ontology by the lift it gives
agent answers over the same agent without it: higher accuracy, with fewer tool
calls and tokens."* This runs that test on full MIMIC-IV. The accuracy half
held, on the underspecified questions; the efficiency half did not: with the
ontology, runs used more tool calls and more tokens, and were 11–14× slower.

## Design

| | bare | ontology |
|---|---|---|
| Agent | Claude Code headless (`claude -p`), same model | same |
| Prompt | same base prompt | same, plus a short note (`ONTOLOGY_NOTE` in [run_eval.py](run_eval.py)): it announces the meaning tools, says their definitions were reviewed and certified, says they were built on a 100-patient sample with SQLite SQL to adapt to DuckDB, and says how `search_terms` and `check_answerable` search and to look clinical words up first. Its `search_terms` example names the five certified terms (Patient, Hospital Admission, ICU Stay, Lab Event, ICU Infusion). |
| Data | full MIMIC-IV v2.2 via local `m3-full` (DuckDB) | same |
| Tools | m3's six tools, including raw SQL | the same six, **plus** Auto Ontology's seven read-only meaning tools via agentgateway |
| Budget | 30 turns, no shell, files or web | same |

Two things differ: the meaning tools, and the short note that announces them
(a known confound; see Caveats). Everything runs from a neutral working
directory so this repo's `CLAUDE.md`, skills and agents can't leak in.

**29 questions** ([questions.yaml](questions.yaml)), five kinds:

- **certified** (12): traps the certified definitions are about: itemids,
  units, unit of analysis, time windows, outlier conventions
- **uncertified** (6): clinical traps the ontology does *not* define. Does the
  lift generalise, or only cover what was certified?
- **control** (3): no trap
- **unanswerable** (3): the right answer is "this data can't say"
- **underspecified** (5): asked the way a clinician would, with the definition
  left open. Gold is the certified house definition, so these measure agreement
  with it, not truth, and the report keeps them separate.

Each runs **3 times per arm**. The report gives accuracy (with its spread across
reps), consistency (questions where every rep gave the same answer), tool calls,
tokens, cost and time.

## Why the ontology is certified on the demo

Full MIMIC-IV is credentialed under the PhysioNet DUA, which prohibits sharing
the data with third parties, including through model APIs.
[PhysioNet's guidance](https://physionet.org/news/post/gpt-responsible-use)
names a few hosted services as acceptable under conditions: Azure OpenAI with
human review opted out, Amazon Bedrock, Gemini on Vertex AI, and Anthropic
Claude. NVIDIA's hosted endpoints are not among them, and Auto Ontology's
compile profiles real column values and sends them to its models, here those
NVIDIA endpoints. So the ontology is compiled and certified on
the **open demo** (ODbL, 100 patients, the same 31 tables), and the agent applies
that meaning to the full data. `ask_question` is excluded because it executes on
the demo database, and an answer must never mix datasets.

A practical pattern under the DUA: certify meaning on an open sample with the
same schema, then validate it against the full data, because a sample can lack
codes the full data uses. The phenylephrine itemids are the example: 229630
and 229632 have no rows in the demo, so the first certified vasopressor
definition missed them, and only the full-data run caught it.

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

## How far off

Accuracy says whether an answer matched; the report's *How far off* section says how wrong the misses were: for each underspecified question, the distance of every answer from the agreed number (average, median, within 1%, worst). On the runs behind this repo: Opus 5.5 averaged 77% off without the ontology and 0% with it; the worst answer was 22,261 ICU readmissions against an agreed 3,633.

## Where the time went

The ontology arm runs 11 to 14 times longer. The report's *Where the time went* section splits each run's wall time into Claude's own time (the model API) and the tool calls. One model response can ask for several tools at once, so each batch of calls is charged to its slowest kind of tool, and the parts add up to the wall time. On the runs behind this repo, Claude's own time barely moved (Opus 5.5: 15.5 s → 14.6 s; Haiku 5.5: 8.2 s → 9.3 s). Nearly all the extra went to `check_answerable`, the one ontology tool that calls NVIDIA's hosted models: 178.9 s a run for Opus, 128.8 s for Haiku, about 3 to 4 minutes per call. Haiku runs that never called it took 10.4 s, the same as without the ontology (the 9 Opus runs that skipped it were easy control questions, so their 8.8 s says little).

Much of that wait was this harness, not the tool. Auto Ontology runs these checks one at a time (`_run_lock` in `auto_ontology/server/metadata/service.py`: retrieval runs "are not safe to run in parallel"), and the eval ran 4 agents at once, so calls queued. Claude Code cuts off a tool that sends nothing for 300 s, and the backend sometimes answered HTTP 500 instead: **27 of Haiku's 45 calls and 10 of Opus's 78 came back as errors**, most after waiting the full 300 s (the report's *check_answerable calls that failed* row). The fastest call took 37 s. A call on an idle backend has not been timed; round 2 runs one agent at a time and will show it.

## Round 2 (planned, written before it ran): a small workflow

Haiku with the ontology matched the house definition on 11 of 15 vague runs, against 15 of 15 for Opus. Its misses
were meaning lookups that never happened and clean-ups it skipped. Can a small workflow close the gap without the
large model?

**Arm `workflow`** (Haiku 5.5): three `claude -p` agents in a row, the plan, do, check shape of a Claude Code
workflow, written as plain code in `run_eval.py` so the harness is fixed and readable.

1. **Look up**: the seven meaning tools only. It returns the relevant definitions, quoted, with their SQL. It
   answers nothing and sees only the question.
2. **Answer**: the ontology arm's tools and prompt, plus the brief. It shows its final SQL.
3. **Check**: the same tools. Given the question, the brief and that reply, it checks the SQL applies every
   definition, fixes and reruns it if not, and gives the answer that is scored.

Only the look-up agent may call `check_answerable`, the slow tool and the only one that sends text to NVIDIA's
models, so query results never reach it. Time, cost, tokens and turns are summed over the three agents.

**Controls, rerun the same day on the same cluster**: Haiku bare and Haiku + ontology. A new cluster re-drafts the
uncertified terms, so round 1's runs are not a fair control.

**One agent at a time** (`--workers 1`). In round 1, four parallel runs queued on Auto Ontology's one-at-a-time
lock and most of Haiku's `check_answerable` calls failed (see *Where the time went*). Running one at a time removes
that artefact from every arm, so round 2's Haiku + ontology is also a cleaner rerun of round 1's.

**Primary outcome**: runs matching the house definition on the 5 vague questions × 3 runs, `workflow` against
`ontology`. **Secondary**: accuracy on the 24 clear questions (no loss expected), consistency, time and cost per run.

**What this cannot show**: the workflow changes more than one thing (three calls, more compute, more prompts),
and it was designed after reading round 1's Haiku misses, so it is exploratory: 15 vague runs can suggest, not
establish. Report it as such.

```bash
mkdir -p eval/results/round2 && cp eval/results/gold.json eval/results/round2/
EVAL_RESULTS=$PWD/eval/results/round2 ev run --reps 3 --workers 1 --model claude-haiku-5-5 \
    --arms bare,ontology,workflow --only u01_icu_readmissions,u02_black_share,u03_high_lactate_mortality,u04_average_lactate,u05_pressor_patients
EVAL_RESULTS=$PWD/eval/results/round2 ev run --reps 3 --workers 1 --model claude-haiku-5-5 \
    --arms bare,ontology,workflow   # then the other 24; finished runs are skipped
EVAL_RESULTS=$PWD/eval/results/round2 ev report
```

### Round 2 results (5 Dec 2026)

Haiku 5.5, the 5 vague questions × 3 runs, one agent at a time (`--workers 1`), on a fresh kagent 1.0.1 cluster
whose ontology was re-drafted and re-certified from the same file. The 24 clear questions were not rerun.

| Haiku | bare | ontology | workflow |
|---|---|---|---|
| runs matching the house definition | 6/15 | **14/15** | 13/15 |
| questions with the same answer every run | 1/5 | 4/5 | 4/5 |
| average miss / worst miss | 86% / 513% | 7.6% / 111% | 0.6% / 6% |
| seconds per run | 11.8 | 61.5 | 120.3 |
| cost per run (USD) | 0.007 | 0.008 | 0.023 |
| `check_answerable` calls that failed | – | 0/10 | 0/16 |

- With one agent at a time, no `check_answerable` call failed, and Haiku + ontology rose from round 1's 11/15 to
  14/15, at about 5× the bare run's time instead of 14×.
- **Primary outcome: the workflow did not beat the ontology arm** (13/15 vs 14/15, within noise at 15 runs). It
  cost about 3× and took about 2× as long. Its misses were smaller (worst 6% off vs 111%; the ontology arm's
  worst was the average-lactate run that kept impossible values, as in round 1), so the check step reduced big
  errors rather than adding matches.
- Same caveats as round 1: the prompt note differs between arms, and 15 runs per arm can suggest, not establish.

## Data handling

**The eval agent's own model sees full-MIMIC query results.** Both arms run on
Claude through the operator's Claude Code route (the run logs show which:
`provider` in each transcript's result event), so aggregates and any sample rows
a tool returns go to that model. Running the eval on full MIMIC-IV is only
allowed if that route is approved under your PhysioNet DUA; for the runs behind
this repo's numbers, the operator confirmed it is. If yours isn't, run both arms
on the open demo instead.

**Auto Ontology was compiled and certified on the open demo only**, so it never
profiled or stored credentialed data. One channel does carry text from the
full-data runs to NVIDIA's hosted models: in the ontology arm,
`check_answerable` sends the question the agent writes to Auto Ontology, which
passes it to NVIDIA's models. It is the only one of the seven ontology tools
that calls a model; the other six are plain database reads inside the cluster.
The agent has already seen full-MIMIC results when it writes that question, and
nothing filters it. In these runs it never carried a query result: across 123
`check_answerable` calls, the arguments were question text, and none contained
a value from an earlier tool result (checked in the transcripts). If you change
the model or the prompt, check yours again, or run the ontology arm on the
demo.

`eval/results/` (gold values, transcripts, scores) is gitignored and must stay
that way: transcripts contain rows from a credentialed dataset. Only aggregate
results, such as accuracy per arm, belong on a slide.

## Caveats

- One model family. A strong model already knows many MIMIC itemids, which
  limits how much lift there is to find on well-posed questions. Models weaker
  than Haiku 5.5 were not tested.
- Gold follows the certified convention where MIMIC-IV leaves one open (for
  example, dropping physiologically impossible lab values, following
  mimic-code). The consistency score shows how often the bare agent picks a
  different convention from one run to the next.
- The ontology arm's prompt mentions the ontology; without that, an agent may
  never call it. The note (`ONTOLOGY_NOTE` in `run_eval.py`) does more than
  announce the tools: it says their definitions were reviewed and certified,
  that they were built on a 100-patient sample with SQLite SQL to adapt to
  DuckDB, and how `search_terms` and `check_answerable` search, and it tells the
  agent to look words up first. Because `search_terms` matches names only, its
  example list, which is exactly the five certified terms, is a real hint. All
  ontology-arm runs used this version of the note. So any lift belongs to the
  tools and the note together.
