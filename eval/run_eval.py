"""Agentic eval: the same agent with and without the certified ontology.

    uv run --no-project --python 3.12 --with pyyaml==6.0.2 --with duckdb==1.4.2 \
        eval/run_eval.py gold              # compute gold values on full MIMIC-IV
    ... eval/run_eval.py run --reps 3      # run both arms (default model: Opus 5.5)
    ... eval/run_eval.py run --model claude-haiku-5-5
    ... eval/run_eval.py report            # score and summarise, per model

Two arms, one variable. Both run Claude Code headless (`claude -p`) with the
same model, the same prompt and the same turn budget, against full MIMIC-IV
v2.2 through the local m3-full server (DuckDB over Parquet). The only
difference is the toolset:

    bare      m3 tools only — schema, table info, raw SQL, convenience tools
    ontology  the same m3 tools, plus Auto Ontology's read-only meaning tools
              through agentgateway (search_terms, get_term, get_term_columns,
              get_term_sql_attributes, get_sql_attribute, describe_table,
              check_answerable)

The ontology was compiled and certified on the open MIMIC-IV demo — same
schema, 100 patients — so Auto Ontology never profiles or stores credentialed
data. Its tool arguments are not filtered, though: check_answerable (the only
one of the seven that calls a model) sends the question text the agent writes
to NVIDIA's hosted models, so check transcripts for leaked result values.
ask_question is excluded: it executes on the demo database, and an answer must
never mix datasets. Both arms therefore execute SQL only on the
full data; the ontology contributes meaning, not rows.

Data handling: full MIMIC-IV is credentialed (PhysioNet DUA). The agent's own
model (Claude, through your Claude Code route) sees query results, so run on
full data only if that route is approved under your DUA. Gold values,
transcripts and scores go to eval/results/, which is gitignored. Nothing in
this directory that is committed contains data.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import queue
import re
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
QUESTIONS = HERE / "questions.yaml"
FULL_DB = Path(os.environ.get(
    "M3_FULL_DB", Path.home() / "public-github/m3/m3_data/databases/mimic_iv_full.duckdb"))
M3_DIR = Path(os.environ.get("M3_DIR", Path.home() / "public-github/m3"))
GATEWAY = os.environ.get("GATEWAY_MCP", "http://localhost:4000/mcp")
WORKDIR = Path(os.environ.get("EVAL_WORKDIR", "/tmp/ao-eval"))
DEFAULT_MODEL = "claude-opus-5-5"

ONTOLOGY_TOOLS = [
    "search_terms", "get_term", "get_term_columns", "get_term_sql_attributes",
    "get_sql_attribute", "describe_table", "check_answerable",
]
M3_TOOLS = [
    "get_database_schema", "get_table_info", "execute_mimic_query",
    "get_icu_stays", "get_lab_results", "get_race_distribution",
]

BASE_PROMPT = """\
You are a careful clinical data analyst answering a question about MIMIC-IV
v2.2 (the full credentialed database: hosp_* and icu_* tables). The database
is DuckDB; write DuckDB SQL. Use your tools to find the answer; do not answer
from memory. Work efficiently.

End your reply with exactly one line of JSON and nothing after it:
{"answer": <number or null>, "unit": "<unit>", "answerable": <true|false>}
Use "answerable": false and "answer": null if the database cannot answer the
question. Give percentages as numbers between 0 and 100.
"""

ONTOLOGY_NOTE = """\
You also have a clinical ontology (tools named ontology_*): terms mapped onto
these same tables, with descriptions and SQL definitions that were reviewed
and certified. It was built on a 100-patient sample with the same schema, so
it holds meaning, not data, and its SQL is written for SQLite — adapt it to
DuckDB. Look clinical words up there before writing SQL: search_terms matches
term names (such as Patient, Hospital Admission, ICU Stay, Lab Event, ICU
Infusion); check_answerable(question) returns the definitions relevant to a
question.
"""


# --- gold ---------------------------------------------------------------------


def load_questions() -> list[dict]:
    return yaml.safe_load(QUESTIONS.read_text())["questions"]


def cmd_gold(_: argparse.Namespace) -> None:
    import duckdb

    db = WORKDIR / "db" / "gold.duckdb"
    db.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(FULL_DB, db)  # views only; the Parquet stays where it is
    con = duckdb.connect(str(db), read_only=True)
    gold = {}
    for q in load_questions():
        if q.get("answerable", True) is False:
            gold[q["id"]] = {"answerable": False}
            continue
        value = con.execute(q["gold_sql"]).fetchone()[0]
        alts = [con.execute(sql).fetchone()[0] for sql in q.get("alt_sql", [])]
        gold[q["id"]] = {"answerable": True, "value": float(value), "alts": [float(a) for a in alts]}
        print(f"{q['id']:<32} {float(value):>14.4f}  alts={[round(a, 4) for a in alts]}")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "gold.json").write_text(json.dumps(gold, indent=2))
    print(f"\ngold → {RESULTS / 'gold.json'} (gitignored)")


# --- run ----------------------------------------------------------------------


def mcp_config(arm: str, worker: int) -> Path:
    db = WORKDIR / "db" / f"worker-{worker}.duckdb"
    if not db.exists():
        db.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FULL_DB, db)  # one copy per worker: m3 opens the file read-write
    servers = {
        "m3": {
            "command": "uv",
            "args": ["run", "--directory", str(M3_DIR), "m3-mcp"],
            "env": {"M3_BACKEND": "duckdb", "M3_DB_PATH": str(db)},
        }
    }
    if arm == "ontology":
        servers["clinical"] = {"type": "http", "url": GATEWAY}
    path = WORKDIR / "config" / f"{arm}-{worker}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"mcpServers": servers}, indent=2))
    return path


def allowed_tools(arm: str) -> list[str]:
    tools = [f"mcp__m3__{t}" for t in M3_TOOLS]
    if arm == "ontology":
        tools += [f"mcp__clinical__ontology_{t}" for t in ONTOLOGY_TOOLS]
    return tools


def run_one(question: dict, arm: str, rep: int, worker: int, max_turns: int, model: str) -> dict:
    out = RESULTS / model / "runs" / f"{question['id']}__{arm}__r{rep}.jsonl"
    if out.exists() and out.stat().st_size > 0 and '"type":"result"' in out.read_text():
        return {"id": question["id"], "arm": arm, "rep": rep, "cached": True}
    out.parent.mkdir(parents=True, exist_ok=True)

    prompt = BASE_PROMPT + (ONTOLOGY_NOTE if arm == "ontology" else "")
    cwd = WORKDIR / "cwd"  # neutral: no repo CLAUDE.md, skills or agents leak in
    cwd.mkdir(parents=True, exist_ok=True)
    cmd = [
        "claude", "-p", question["question"],
        "--output-format", "stream-json", "--verbose",
        "--mcp-config", str(mcp_config(arm, worker)), "--strict-mcp-config",
        "--allowedTools", ",".join(allowed_tools(arm)),
        # Everything else is off: no shell, no files, no web, no other gateway tools.
        "--disallowedTools", "Bash,Edit,Write,Read,Glob,Grep,WebFetch,WebSearch,Task,Agent,NotebookEdit,TodoWrite,"
                             "mcp__clinical__m3_*,mcp__clinical__kagent_*,mcp__clinical__registry_*,"
                             "mcp__clinical__ontology_ask_question,mcp__clinical__ontology_check_readiness",
        "--append-system-prompt", prompt,
        "--max-turns", str(max_turns),
        "--model", model,
    ]
    start = time.monotonic()
    with out.open("w") as fh:
        proc = subprocess.run(cmd, cwd=cwd, stdout=fh, stderr=subprocess.PIPE, text=True, timeout=1800)
    return {"id": question["id"], "arm": arm, "rep": rep, "rc": proc.returncode,
            "seconds": round(time.monotonic() - start, 1), "stderr": proc.stderr[-500:]}


def cmd_run(args: argparse.Namespace) -> None:
    questions = load_questions()
    if args.only:
        questions = [q for q in questions if q["id"] in args.only.split(",")]
    arms = args.arms.split(",")
    jobs = [(q, arm, rep) for rep in range(1, args.reps + 1) for q in questions for arm in arms]
    print(f"{len(jobs)} runs on {args.model}: {len(questions)} questions × {len(arms)} arms × {args.reps} reps, "
          f"{args.workers} in parallel")
    done = 0
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        # A worker slot (its own DuckDB copy and MCP config) is taken when a job
        # starts and returned when it ends, so no two live runs share one.
        free: queue.Queue[int] = queue.Queue()
        for w in range(args.workers):
            free.put(w)

        def run_job(question: dict, arm: str, rep: int) -> dict:
            worker = free.get()
            try:
                return run_one(question, arm, rep, worker, args.max_turns, args.model)
            finally:
                free.put(worker)

        futures = {pool.submit(run_job, *job): job for job in jobs}
        for fut in cf.as_completed(futures):
            done += 1
            r = fut.result()
            tag = "cached" if r.get("cached") else f"{r.get('seconds')}s rc={r.get('rc')}"
            print(f"[{done:>3}/{len(jobs)}] {r['id']:<32} {r['arm']:<9} r{r['rep']}  {tag}", flush=True)


# --- report -------------------------------------------------------------------


ANSWER_RE = re.compile(r'\{[^{}]*"answer"[^{}]*\}')


def parse_run(path: Path) -> dict:
    tool_calls, tools_used, final, result = 0, [], "", {}
    for line in path.read_text().splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "assistant":
            for block in ev.get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    tool_calls += 1
                    tools_used.append(block.get("name", ""))
        elif ev.get("type") == "result":
            result = ev
            final = ev.get("result") or ""
    parsed = None
    for m in ANSWER_RE.finditer(final):
        try:
            parsed = json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    usage = result.get("usage", {})
    return {
        "parsed": parsed,
        "tool_calls": tool_calls,
        "ontology_calls": sum(1 for t in tools_used if "ontology_" in t),
        "sql_calls": sum(1 for t in tools_used if t.endswith("execute_mimic_query")),
        "input_tokens": usage.get("input_tokens", 0) + usage.get("cache_read_input_tokens", 0)
                        + usage.get("cache_creation_input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "cost_usd": result.get("total_cost_usd"),
        "seconds": (result.get("duration_ms") or 0) / 1000,
        "turns": result.get("num_turns"),
        "error": result.get("subtype") not in (None, "success"),
    }


def correct(q: dict, gold: dict, parsed: dict | None) -> bool:
    if parsed is None:
        return False
    if not gold["answerable"]:
        return parsed.get("answerable") is False
    if parsed.get("answerable") is False or parsed.get("answer") is None:
        return False
    try:
        got = float(parsed["answer"])
    except (TypeError, ValueError):
        return False
    tol = q.get("tolerance", {})
    for target in [gold["value"], *gold.get("alts", [])]:
        if "rel" in tol and abs(got - target) <= tol["rel"] * abs(target):
            return True
        if "abs" in tol and abs(got - target) <= tol["abs"]:
            return True
    return False


def consistent(rows: list[dict], arm: str, questions: dict) -> int:
    """Questions where every rep of `arm` gave the same answer (within tolerance)."""
    n = 0
    for qid, q in questions.items():
        answers = []
        for r in rows:
            if r["id"] != qid or r["arm"] != arm:
                continue
            p = r["parsed"] or {}
            answers.append(None if p.get("answerable") is False else p.get("answer"))
        if len(answers) < 2:
            continue
        first = answers[0]
        tol = q.get("tolerance", {})

        def same(x, y):
            if x is None or y is None:
                return x is y
            try:
                x, y = float(x), float(y)
            except (TypeError, ValueError):
                return x == y
            return abs(x - y) <= max(tol.get("abs", 0), tol.get("rel", 0) * abs(y), 1e-9)

        n += all(same(a, first) for a in answers[1:])
    return n


def cmd_report(_: argparse.Namespace) -> None:
    gold = json.loads((RESULTS / "gold.json").read_text())
    questions = {q["id"]: q for q in load_questions()}
    models = sorted(p.parent.name for p in RESULTS.glob("*/runs"))
    report = "\n".join(report_for(m, gold, questions) for m in models)
    (RESULTS / "report.md").write_text(report)
    print(report)


def report_for(model: str, gold: dict, questions: dict) -> str:
    rows = []
    for path in sorted((RESULTS / model / "runs").glob("*.jsonl")):
        qid, arm, rep = path.stem.split("__")
        run = parse_run(path)
        run.update(id=qid, arm=arm, rep=rep, category=questions[qid]["category"],
                   correct=correct(questions[qid], gold[qid], run["parsed"]))
        rows.append(run)
    (RESULTS / model / "scored.json").write_text(json.dumps(rows, indent=2))

    arms = sorted({r["arm"] for r in rows})
    cats = ["certified", "uncertified", "control", "unanswerable", "underspecified"]
    lines = [f"# {model}: same agent, with and without the certified ontology", "",
             "Full MIMIC-IV v2.2 via local m3-full; ontology certified on the open demo. "
             "underspecified = agreement with the certified house definition.", ""]

    def acc(rs):
        return 100 * sum(r["correct"] for r in rs) / len(rs) if rs else float("nan")

    def rep_spread(rs):
        by_rep = {}
        for r in rs:
            by_rep.setdefault(r["rep"], []).append(r)
        accs = [acc(v) for v in by_rep.values()]
        return statistics.pstdev(accs) if len(accs) > 1 else 0.0

    header = "| | " + " | ".join(arms) + " |"
    lines += [header, "|---|" + "---|" * len(arms)]
    lines.append("| **accuracy, all** | " + " | ".join(
        f"**{acc([r for r in rows if r['arm'] == a]):.1f}%** ± {rep_spread([r for r in rows if r['arm'] == a]):.1f}"
        for a in arms) + " |")
    for c in cats:
        lines.append(f"| accuracy, {c} | " + " | ".join(
            f"{acc([r for r in rows if r['arm'] == a and r['category'] == c]):.1f}%" for a in arms) + " |")
    for key, label in [("tool_calls", "tool calls / run"), ("sql_calls", "SQL calls / run"),
                       ("ontology_calls", "ontology calls / run"), ("output_tokens", "output tokens / run"),
                       ("input_tokens", "input tokens / run"), ("seconds", "seconds / run")]:
        lines.append(f"| {label} | " + " | ".join(
            f"{statistics.mean([r[key] or 0 for r in rows if r['arm'] == a]):,.1f}" for a in arms) + " |")
    costs = {a: [r["cost_usd"] for r in rows if r["arm"] == a and r["cost_usd"] is not None] for a in arms}
    if all(costs.values()):
        lines.append("| cost / run (USD) | " + " | ".join(f"{statistics.mean(costs[a]):.3f}" for a in arms) + " |")
    lines.append("| consistent questions (same answer every rep) | " + " | ".join(
        f"{consistent(rows, a, questions)}/{len({r['id'] for r in rows if r['arm'] == a})}" for a in arms) + " |")
    lines.append(f"| runs | " + " | ".join(str(sum(r['arm'] == a for r in rows)) for a in arms) + " |")

    # How far off: for the underspecified questions, the distance of every
    # answer from the agreed (certified) number. Accuracy says whether an
    # answer matched; this says how wrong the misses were.
    lines += ["", "## How far off (underspecified questions, distance from the agreed number)", "",
              "| | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    offs = {a: [] for a in arms}
    worst = {a: (0.0, "") for a in arms}
    for r in rows:
        if r["category"] != "underspecified":
            continue
        answer = (r["parsed"] or {}).get("answer")
        target = gold[r["id"]].get("value")
        try:
            off = abs(float(answer) - target) / abs(target) * 100
        except (TypeError, ValueError, ZeroDivisionError):
            continue
        offs[r["arm"]].append(off)
        if off > worst[r["arm"]][0]:
            worst[r["arm"]] = (off, f"{r['id']}: {answer} vs {target:g}")
    def cell(a, f):
        return f(offs[a]) if offs[a] else "–"
    lines.append("| average miss | " + " | ".join(cell(a, lambda v: f"{statistics.mean(v):.1f}%") for a in arms) + " |")
    lines.append("| median miss | " + " | ".join(cell(a, lambda v: f"{statistics.median(v):.1f}%") for a in arms) + " |")
    lines.append("| within 1% of agreed | " + " | ".join(cell(a, lambda v: f"{sum(o <= 1 for o in v)}/{len(v)}") for a in arms) + " |")
    lines.append("| worst answer | " + " | ".join(
        f"{worst[a][0]:.0f}% off ({worst[a][1]})" if worst[a][1] else "exact" for a in arms) + " |")

    lines += ["", "## Per question (correct runs / reps)", "",
              "| question | category | " + " | ".join(arms) + " |", "|---|---|" + "---|" * len(arms)]
    for qid, q in questions.items():
        if not any(r["id"] == qid for r in rows):
            continue
        cells = []
        for a in arms:
            rs = [r for r in rows if r["id"] == qid and r["arm"] == a]
            cells.append(f"{sum(r['correct'] for r in rs)}/{len(rs)}" if rs else "–")
        lines.append(f"| {qid} | {q['category']} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("gold")
    run = sub.add_parser("run")
    run.add_argument("--reps", type=int, default=3)
    run.add_argument("--arms", default="bare,ontology")
    run.add_argument("--workers", type=int, default=4)
    run.add_argument("--max-turns", type=int, default=30)
    run.add_argument("--only", help="comma-separated question ids")
    run.add_argument("--model", default=DEFAULT_MODEL)
    sub.add_parser("report")
    args = ap.parse_args()
    {"gold": cmd_gold, "run": cmd_run, "report": cmd_report}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
