"""The deck as data. tools/build_deck.py renders it; tools/check.py checks it. One file, one source of truth.

DECK holds deck-wide settings. Each slide: id, layout (picks the renderer), kicker, title, layout fields, notes
(speaker notes, plain paragraphs) and sources (label, target). A target is an https URL or a local path. Slides
that state a fact set factual=True and carry a source. Wrap code, commands and file names in `backticks`.

Layouts and their fields are in the slide-deck-builder skill's references/layouts.md, plus four added for this
deck: `bars` (horizontal bars on one labelled scale), `dots` (every run as a dot against the answer key, with an
optional per-row "matched" tally and "axis" name), `graph` (a small node-link diagram laid out by Graphviz; nodes may
carry a reveal "step" so the graph grows) and `lanes` (rows of steps joined by arrows, columns aligned across rows,
an optional loop arrow). A `table` whose cells are all ●/○ marks is a hit grid: one mark per run, in run order,
filled = matched. `"reveal": True` on bars, dots, graph, lanes, process and table slides shows the parts one press
at a time (reveal.js fragments in HTML; one page per step in Google Slides); a table reveals its second column.

v4, for students new to agents: one worked example (ICU readmissions) from start to finish. Bottom line; what an
agent is; predict, then see the problem; the ontology built up from a dictionary (meaning, connections, recipes);
before and after; who writes it; the experiment's method, then its results, failures and trade-offs; human
judgment; your turn. The main talk ends at `your-turn`; everything after it carries the kicker "Appendix".

Colours mean the same thing on every slide: grey is the agent without the ontology, clay is the ontology (its
written definitions, its lookups, and runs that used it). Numbers on the eval slides are aggregates from full
MIMIC-IV v2.2 (credentialed); the ontology itself was built on the open 100-patient demo. Graph nodes and edges are
real ones from ontology/graph.json.
"""

REPO = "https://github.com/papagala/mcp-clinical-platform/blob/feat/auto-ontology/"

MIMIC = ["MIMIC-IV demo v2.2", "https://physionet.org/content/mimic-iv-demo/2.2/"]
MIMIC_FULL = ["MIMIC-IV v2.2, credentialed", "https://physionet.org/content/mimiciv/2.2/"]
DEFS = ["clinical-definitions.yaml", REPO + "ontology/clinical-definitions.yaml"]
EVAL = ["eval/README.md", REPO + "eval/README.md"]
QUESTIONS = ["eval/questions.yaml", REPO + "eval/questions.yaml"]
# The eval's numbers live here, on the speaker's laptop only: eval/results/ is gitignored because it is built from
# credentialed data. Listed in the notes, never first, so the slide footer keeps the public method source.
RESULTS = ["eval/results/report.md, local only (credentialed data, gitignored)", "eval/results/report.md"]
NVIDIA_AO = ["github.com/NVIDIA/auto-ontology", "https://github.com/NVIDIA/auto-ontology"]
ANTHROPIC = ["Anthropic: effective agents", "https://www.anthropic.com/engineering/building-effective-agents"]
MCP = ["modelcontextprotocol.io", "https://modelcontextprotocol.io/"]
M3 = ["github.com/rafiattrach/m3", "https://github.com/rafiattrach/m3"]
M3_PAPER = ["m3 paper, arXiv 2507.01053", "https://arxiv.org/abs/2507.01053"]
# main has no ontology/ or eval/ yet, so the clone target names the branch.
CLONE = [
    "github.com/papagala/mcp-clinical-platform, branch feat/auto-ontology",
    "https://github.com/papagala/mcp-clinical-platform/tree/feat/auto-ontology",
]
HACKATHON = [
    "solo.io: 2026 hackathon results",
    "https://www.solo.io/blog/celebrating-the-winners-of-the-2026-hackathon-for-mcp-ai-agents",
]
GRAPH = ["ontology/graph.json", REPO + "ontology/graph.json"]
MIMIC_CODE = ["github.com/MIT-LCP/mimic-code", "https://github.com/MIT-LCP/mimic-code"]
ONTOLOGY_HTML = ["ontology.html", REPO + "ontology.html"]
SEED = ["ontology-seed.py", REPO + "deploy/ontology-seed.py"]
RUN_EVAL = ["run_eval.py", REPO + "eval/run_eval.py"]

DECK = {
    "title": "Build Agents You Can Check",  # browser tab title
    "lang": "en-GB",
    "max_slides": 37,  # check.py fails above this: 27 main + 10 appendix
    "max_words": 45,  # visible words per slide, title excluded; main slides aim for 25 or fewer
}

# The five vague questions, in the order of the eval report; labels say what is counted, in plain words.
VAGUE = ["ICU readmissions", "Black patients (%)", "Deaths, high blood lactate", "Average blood lactate", "On blood-pressure drugs"]
VAGUE_SHORT = ["ICU readmissions", "Black patients (%)", "Deaths, high lactate", "Average lactate", "On blood-pressure drugs"]
# answer ÷ agreed answer per run, [without, with] the ontology, and the runs that matched, from eval/results/<model>/scored.json (local only)
HAIKU = [
    ([[6.127, 6.127, 6.127], [1.911, 1.0, 1.0]], [0, 2]),
    ([[0.986, 0.986, 0.600], [1.0, 1.0, 0.603]], [2, 2]),
    ([[1.071, 1.071, 1.071], [1.071, 1.0, 1.0]], [0, 2]),
    ([[1.0, 1.0, 1.0], [1.0, 2.115, 1.0]], [3, 2]),
    ([[1.0, 0.961, 0.961], [1.0, 1.0, 1.0]], [1, 3]),
]
OPUS = [
    ([[1.911, 6.127, 6.127], [1.0, 1.0, 1.0]], [0, 3]),
    ([[1.014, 1.014, 1.014], [1.0, 1.0, 1.0]], [3, 3]),
    ([[1.071, 1.073, 0.885], [1.0, 1.0, 1.0]], [0, 3]),
    ([[1.0, 1.0, 1.0], [1.0, 1.0, 1.0]], [3, 3]),
    ([[1.0, 1.0, 0.961], [1.0, 1.0, 1.0]], [2, 3]),
]
READMIT_SCALE = {"max": 25000, "ticks": [[0, "0"], [10000, "10,000"], [20000, "20,000"]]}  # both readmission charts
RATIO_SCALE = {"min": 0.5, "max": 7, "log": True, "ticks": [[0.5, "½× too small"], [1, "1×"], [2, "2×"], [6, "6× too big"]]}


def dot_rows(data: list) -> list:
    return [{"label": label, "values": values, "matched": matched} for label, (values, matched) in zip(VAGUE_SHORT, data)]


SLIDES = [
    # ------------------------------------------------------------------------------------------ opening
    {
        "id": "title",
        "layout": "title",
        "kicker": "Agentic AI · a worked example",
        "title": "Build Agents You Can Check",
        "title_lines": ["Build Agents", "You Can Check"],
        "subtitle": "One question, real hospital records, and an experiment you can repeat.",
        "byline": "Oswaldo Gómez · 5 December 2026",
        "notes": [
            "About 30 seconds. Minute 0.",
            "I'm Oswaldo, a physicist from UNAM in Mexico City turned lead architect. Physics left me one habit: a "
            "wrong unit bothers me more than a wrong model.",
            "Today is one worked example, start to finish: one question about hospital records, an AI agent that "
            "answers it, and an experiment that checks the answer. The question of the talk: when an agent hands you "
            "a number, how do you check it?",
            "- Everything is in one public repo; the link is on the last slide.",
            "- If the hackathon comes up: an earlier version was runner-up in the Building Cool Agents track. Never "
            "'winner'.",
        ],
        "sources": [],
    },
    {
        "id": "bluf",
        "layout": "statement",
        "kicker": "The bottom line",
        "title": "An agent can run a query perfectly and still answer the wrong question",
        "title_lines": ["An agent can run a query perfectly", "and still answer the wrong question"],
        "lead": "Write the meaning down, then test the agent. That's how you build agents you can check.",
        "notes": [
            "About 45 seconds.",
            "The whole talk in one sentence, so you know where we're going. The computer part can be flawless: the "
            "query runs, no error, a clean number. And the number can still answer a different question from the one "
            "you meant.",
            "The fix is two habits: write down what your words mean, somewhere the agent can look them up, and test "
            "how the agent behaves, not just whether its code runs. The rest of the talk is one example and one "
            "experiment.",
            "- Pause.",
        ],
        "sources": [],
    },
    # ------------------------------------------------------------------------------------------ what is an agent?
    {
        "id": "loop",
        "layout": "lanes",
        "kicker": "What is an agent?",
        "title": "An agent is an AI model that uses tools in a loop",
        "lanes": [{"steps": ["Question", "Choose a tool", "Run it", "Read the result", "Answer"]}],
        "loop": {"lane": 0, "from": 3, "to": 1, "label": "not enough yet? choose again"},
        "caption": "Tools plug in through MCP, a standard socket for AI tools.",
        "factual": True,
        "notes": [
            "About a minute.",
            "A chatbot only writes text. An agent can also act: it has tools, and it decides which one to use. Here's "
            "the loop. A question comes in. The model chooses a tool, the tool runs, the model reads what came back, "
            "and then it either answers or goes round again with another tool.",
            "The tools plug in through MCP, the Model Context Protocol. Think of it as a standard socket: someone "
            "builds a tool once, and any agent that speaks MCP can use it.",
            "- If asked: the agents in the experiment are Claude models, from Anthropic, run through Claude Code. The "
            "loop is the same for any model.",
        ],
        "sources": [ANTHROPIC, MCP],
    },
    {
        "id": "tools",
        "layout": "points",
        "kicker": "Our agent",
        "title": "Our agent reads real hospital records with two kinds of tools",
        "points": [
            "The data: MIMIC-IV, de-identified records from a Boston hospital",
            "To look: which tables and columns exist",
            "To ask: run SQL, read the rows back",
        ],
        "caption": "SQL is the language for asking a database a question.",
        "factual": True,
        "notes": [
            "About a minute.",
            "The data is MIMIC-IV: real records of patients at the Beth Israel Deaconess Medical Center in Boston, "
            "de-identified so nobody can be recognised. Researchers use it to study intensive care. It's free once "
            "you've done a short ethics course and signed a data use agreement.",
            "The agent gets two kinds of tools: one to look around, which tables exist and what's in them, and one to "
            "run SQL, the language for asking a database a question, and read the rows back. The tools come from m3, "
            "an open-source MCP server by Rafi Al Attrach and colleagues.",
            "- Don't say 'ontology' yet. It arrives on the dictionary slide.",
        ],
        "sources": [MIMIC_FULL, M3, M3_PAPER],
    },
    # ------------------------------------------------------------------------------------------ the problem
    {
        "id": "predict",
        "layout": "question",
        "kicker": "Predict first",
        "title": "What would you count as an ICU readmission?",
        "question": "A patient leaves intensive care, the ICU. Later they're back in an ICU. When does that count?",
        "small": "Pick your answer before the next slide.",
        "notes": [
            "About a minute, with hands.",
            "Before any numbers, your turn. ICU means intensive care unit, the ward for the sickest patients. "
            "Hospitals track readmissions, patients who leave the ICU and come back, because coming back quickly can "
            "mean they left too early.",
            "So what counts? Back within a day? A week? During the same hospital stay? Any time at all? Take ten "
            "seconds and pick one. Hands up for 'same hospital stay'. Hands up for 'any time later'. Anyone with a "
            "number of hours?",
            "- Pause. Count hands roughly; you'll come back to them two slides on.",
        ],
        "sources": [],
    },
    {
        "id": "same-question",
        "layout": "bars",
        "kicker": "The problem · Claude Opus, a large AI model · full MIMIC-IV",
        "title": "Asked three times, the agent gave two different numbers, and no errors",
        "title_lines": ["Asked three times, the agent gave", "two different numbers, and no errors"],
        "bars": [
            {"label": "Run 1", "value": 6942, "text": "6,942"},
            {"label": "Run 2", "value": 22261, "text": "22,261"},
            {"label": "Run 3", "value": 22261, "text": "22,261"},
        ],
        "scale": READMIT_SCALE,
        "axis": "ICU readmissions counted · data tools only · every query ran without an error",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Now the agent. The same question, 'How many ICU readmissions are there?', asked three separate times on "
            "the full MIMIC-IV database. The model is Claude Opus 5.5, Anthropic's large model, with only the two "
            "kinds of tools you just saw.",
            "Run one: 6,942. - Press. Run two: 22,261. - Press. Run three: 22,261. Every query ran. No error, no "
            "warning. If you'd only seen one run, you'd have no reason to doubt it.",
            "So which is right? Hold that thought.",
            "- If asked: the small model, Haiku, said 22,261 all three times. Consistent isn't the same as right.",
        ],
        "sources": [EVAL, MIMIC_FULL, RESULTS],
    },
    {
        "id": "meanings",
        "layout": "bars",
        "kicker": "The problem · full MIMIC-IV",
        "title": "Each number fits a different, reasonable meaning of “readmission”",
        "title_lines": ["Each number fits a different, reasonable", "meaning of “readmission”"],
        "bars": [
            {"label": "Back in ICU, any time later", "note": "runs 2 and 3", "value": 22261, "text": "22,261"},
            {"label": "Back in ICU, same hospital visit", "note": "run 1", "value": 6942, "text": "6,942"},
            {"label": "Back in ICU within 48 hours", "note": "the definition we wrote down", "value": 3633,
             "text": "3,633", "accent": True},
        ],
        "scale": READMIT_SCALE,
        "axis": "ICU readmissions counted",
        "reveal_at": [1, 1, 2],  # both runs' meanings, then the written one
        "reveal": True,
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "Here's what the agent actually counted. Runs two and three counted any later ICU stay, at any time: "
            "22,261. Run one counted only a return during the same hospital visit: 6,942. Both are reasonable "
            "readings. Remember your hands a minute ago: you didn't agree either.",
            "- Pause. Then press for the last bar.",
            "The clay bar is the definition we wrote down before running anything: back in an ICU within 48 hours of "
            "leaving it. 3,633. Why 48 hours? It's a choice; 72 hours or 30 days are also used, and give other "
            "counts. Nobody can compute the right answer until somebody chooses the meaning.",
            "So the SQL was fine every time. What was missing was the meaning, and the agent filled the gap itself, "
            "differently each time.",
            "- One press per bar. From here on, clay always means the written-down meaning.",
        ],
        "sources": [DEFS, EVAL, MIMIC_FULL, RESULTS],
    },
    # ------------------------------------------------------------------------------------------ the fix, built up
    {
        "id": "dictionary",
        "layout": "process",
        "kicker": "The fix, step 1 of 3",
        "title": "An ontology starts like a dictionary: a word and its written meaning",
        "title_lines": ["An ontology starts like a dictionary:", "a word and its written meaning"],
        "steps": [
            ["Word", "“ICU readmission”"],
            ["Meaning", "back in an ICU within 48 hours of leaving it"],
        ],
        "caption": "A dictionary is where the idea starts, not where it ends.",
        "factual": True,
        "notes": [
            "About 40 seconds.",
            "Now the word I've been holding back: ontology. It sounds grand, so start with a dictionary: a word and "
            "one meaning, written down where everyone, people and agents, can look it up.",
            "But a dictionary is only the starting analogy. An ontology adds two things a dictionary doesn't have, "
            "and both matter to an agent.",
        ],
        "sources": [DEFS],
    },
    {
        "id": "connections",
        "layout": "graph",
        "kicker": "The fix, step 2 of 3",
        "title": "It also records how things connect",
        # Three real terms and two real links from ontology/graph.json, labelled in plain words. Neutral boxes: the
        # signed-or-draft distinction comes later, with Auto Ontology.
        "nodes": [
            {"id": "patient", "label": "Patient", "kind": "plain"},
            {"id": "admission", "label": "Hospital Admission", "kind": "plain"},
            {"id": "icustay", "label": "ICU Stay", "kind": "plain"},
        ],
        "edges": [["patient", "admission", "has"], ["admission", "icustay", "has"]],
        "ranksep": 220,  # px between boxes: three boxes should fill more of the slide
        "caption": "So “back in ICU” means a later ICU stay of the same patient.",
        "factual": True,
        "notes": [
            "About 45 seconds.",
            "First addition: connections. A patient can have several hospital admissions; an admission can include "
            "several ICU stays. Written down like this, it's a map the agent can read.",
            "The readmission definition needs that map: 'back in an ICU' means a later ICU stay that belongs to the "
            "same patient. Without the map the agent has to guess how the tables join, and joining on the wrong "
            "column is a classic way to get a confident wrong number.",
            "- These three come from our real ontology. We'll see more of it soon.",
        ],
        "sources": [GRAPH, DEFS],
    },
    {
        "id": "recipe",
        "layout": "process",
        "kicker": "The fix, step 3 of 3",
        "title": "And each meaning comes with a tested recipe the agent can run",
        "title_lines": ["And each meaning comes with a tested", "recipe the agent can run"],
        "steps": [
            ["Word", "“ICU readmission”"],
            ["Meaning", "back in ICU within 48 h"],
            ["Recipe (SQL)", "`icu_readmission_48h`"],
            ["Table", "`icu_icustays`"],
        ],
        "caption": "Meanings, connections and recipes, written down: that's an ontology.",
        "reveal_at": [1, 1, 2, 2],  # the dictionary part, then what an ontology adds
        "reveal": True,
        "factual": True,
        "notes": [
            "About 50 seconds.",
            "Second addition: a recipe. The meaning points to one piece of SQL, called icu_readmission_48h, that "
            "computes it over one table, icu_icustays. Someone wrote it once and tested it; every agent reuses it, "
            "adapting it to its own database if it must, instead of inventing its own.",
            "So the definition for the rest of the talk: an ontology is a written map of what your words mean, how "
            "things connect, and the tested rules that compute them. The dictionary was just the way in.",
            "- One press per step.",
        ],
        "sources": [DEFS],
    },
    {
        "id": "before-after",
        "layout": "lanes",
        "kicker": "Before and after",
        "title": "With an ontology, the agent looks the word up instead of guessing",
        "title_lines": ["With an ontology, the agent looks", "the word up instead of guessing"],
        "lanes": [
            {"label": "Without the ontology",
             "steps": ["Question", ["Guess the meaning", "muted"], ["Write new SQL", "muted"], "Run it", "Answer"]},
            {"label": "With the ontology",
             "steps": ["Question", ["Look the word up", "accent"], ["Reuse its recipe", "accent"], "Run it", "Answer"]},
        ],
        "caption": "The agent is told to look words up first. Told, not forced.",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "The loop from before, both ways. Without an ontology, the agent guesses what the word means, writes new "
            "SQL from scratch, runs it and answers. That guess is where our runs parted ways.",
            "- Press.",
            "With the ontology, two steps change: it looks the word up, gets the written meaning and its recipe, and "
            "reuses the recipe. In our setup that's seven lookup tools, plus a short note in the agent's instructions "
            "saying: look words up first.",
            "Told, not forced: the agent can still skip the lookup. Keep that in mind; it explains a failure later.",
            "- Dashed grey steps are guesses; clay steps come from the ontology.",
        ],
        "sources": [EVAL, RUN_EVAL, NVIDIA_AO],
    },
    {
        "id": "central-result",
        "layout": "table",
        "kicker": "Before and after · Claude Opus · full MIMIC-IV · one question",
        "title": "With the ontology, all three runs used our 48-hour meaning: 3,633",
        "title_lines": ["With the ontology, all three runs used", "our 48-hour meaning: 3,633"],
        "columns": ["Without the ontology", "With the ontology"],
        "rows": [
            ["Run 1", "6,942", "3,633"],
            ["Run 2", "22,261", "3,633"],
            ["Run 3", "22,261", "3,633"],
        ],
        "accent_last": True,
        "reveal": True,
        "factual": True,
        "notes": [
            "About 45 seconds.",
            "Back to our question: same model, same database, three new runs, now with the ontology. - Press. 3,633, "
            "three times: the written definition, every run.",
            "But careful. That's one question, one model, three runs: an anecdote, not evidence. To know whether the "
            "ontology really helps, we need a fair test. First, though: who writes these definitions?",
            "- Pause.",
            "- Optional live demo here, about five minutes: switch to Claude Code and run /demo. Watch the agent look "
            "a word up before it writes SQL, then the human approval gate. Cluster server only, never m3-full.",
        ],
        "sources": [EVAL, MIMIC_FULL, RESULTS],
    },
    # ------------------------------------------------------------------------------------------ who writes it?
    {
        "id": "auto-ontology",
        "layout": "process",
        "kicker": "Who writes the ontology?",
        "title": "NVIDIA Auto Ontology writes the first draft; a person signs what matters",
        "title_lines": ["NVIDIA Auto Ontology writes the first", "draft; a person signs what matters"],
        "steps": [
            ["Reads", "every table: 31"],
            ["Drafts", "one term per table, in about 45 min"],
            ["A person", "checks and signs: 5 terms, 8 recipes"],
            ["Agents", "look the signed terms up"],
        ],
        "caption": "Built on MIMIC-IV's free 100-patient sample, the demo.",
        "reveal_at": [1, 1, 2, 2],  # what the machine does, then what the person does
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Writing all this by hand is slow, so a machine drafts it. NVIDIA Auto Ontology is free and open source. "
            "Point it at a database: it reads every table and drafts a term for each, with a description, its "
            "columns and the joins between tables. Ours read 31 tables and drafted 31 terms on its own, in about 45 "
            "minutes. It drafted no recipes: it learns those from past queries, and this database had none.",
            "Then a person does the part a machine shouldn't: decide what the words mean here. So far that person is "
            "me. I wrote and signed five terms with eight recipes, four of them under ICU Stay, in one file that "
            "changes by pull request, not in a prompt. Auto Ontology calls a signed term 'certified'.",
            "We built it on MIMIC-IV's free demo: 100 patients, open to anyone, so no credentialed record went into "
            "it.",
            "- One press per step.",
        ],
        "sources": [NVIDIA_AO, DEFS, SEED, MIMIC],
    },
    {
        "id": "graph",
        "layout": "graph",
        "kicker": "Our ontology · MIMIC-IV demo, 100 patients",
        "title": "Our ontology has 31 terms; a person signed 5",
        # Real terms and real links from ontology/graph.json: the 5 certified terms, 3 drafted neighbours, and the 7
        # links that join them as a tree. Links that only repeat a path (ICU Stay to Patient, already joined through
        # Hospital Admission) are left out. The graph grows: the three terms the audience already knows, then the
        # other two signed terms the test asks about, then the drafts. Graphviz places the boxes
        # (tools/graph_layout.py); the positions live in deck/graph_layouts.json, so run `make layout` after any
        # change to these nodes or edges.
        "nodes": [
            {"id": "patient", "label": "Patient", "kind": "certified", "step": 1},
            {"id": "admission", "label": "Hospital Admission", "kind": "certified", "step": 1},
            {"id": "transfer", "label": "Patient Transfer", "kind": "drafted", "step": 3},
            {"id": "icustay", "label": "ICU Stay", "kind": "certified", "sub": "icu_readmission_48h", "step": 1},
            {"id": "labevent", "label": "Lab Event", "kind": "certified", "step": 2},
            {"id": "chart", "label": "ICU Chartevent", "kind": "drafted", "step": 3},
            {"id": "infusion", "label": "ICU Infusion", "kind": "certified", "step": 2},
            {"id": "labitem", "label": "Laboratory Test Item", "kind": "drafted", "step": 3},
        ],
        "edges": [
            ["patient", "admission"],
            ["admission", "transfer"],
            ["admission", "icustay"],
            ["admission", "labevent"],
            ["icustay", "chart"],
            ["icustay", "infusion"],
            ["labevent", "labitem"],
        ],
        "legend": [["certified", "signed by a person"], ["drafted", "machine draft"]],
        "caption": "Signed by me, not a clinician. 8 of the 31 shown.",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "In an ontology, a word is called a term. Our real ontology, growing. First the three you know: patient, admission and ICU stay, with the "
            "readmission recipe inside. - Press. Two more signed terms: lab results, where blood lactate lives, and "
            "ICU infusions, where the blood-pressure drugs are. Our test asks about both. - Press. And the drafts: the "
            "other 23 drafts look like these grey ones, written by the machine and checked by nobody.",
            "One honest line: I signed these after checking them against MIMIC-IV's documentation and the "
            "community's shared SQL, but I'm not a clinician, and no clinician has signed them yet. Before anyone uses "
            "this for real decisions, one should.",
            "- ontology.html in the repo root draws all 31 terms; it opens as a local file.",
        ],
        "sources": [GRAPH, NVIDIA_AO, DEFS, MIMIC, ONTOLOGY_HTML],
    },
    # ------------------------------------------------------------------------------------------ the experiment
    {
        "id": "data",
        "layout": "versus",
        "kicker": "The experiment · the data",
        "title": "We built the ontology on a small sample and tested on the full records",
        "title_lines": ["We built the ontology on a small sample", "and tested on the full records"],
        "left": ["MIMIC-IV demo", ["275 hospital admissions", "100 patients, free and open", "the ontology was built here"]],
        "right": ["Full MIMIC-IV", ["431,231 hospital admissions", "needs training and a data agreement", "the agent was tested here"]],
        "link": "same tables",
        "factual": True,
        "notes": [
            "About 45 seconds.",
            "Two versions of the same database. The demo has 100 patients and is open to anyone: that's where we "
            "built and signed the ontology. The full database has 431,231 hospital admissions, about 1,600 times the "
            "demo's 275, and needs a short ethics course and a data use agreement: that's where we tested the agent.",
            "Why split them? While it drafts, Auto Ontology sends samples of the data to NVIDIA's hosted models, and "
            "the agreement doesn't allow that for the full records. And testing on far more data is a tougher exam: "
            "anything the sample lacks shows up. Remember that for my mistake.",
            "- Every numeric slide says which version its numbers come from.",
        ],
        "sources": [MIMIC, MIMIC_FULL, NVIDIA_AO],
    },
    {
        "id": "method",
        "layout": "process",
        "kicker": "The experiment",
        "title": "A fair test: write the answers first, then add the ontology",
        "steps": [
            ["Answer key", "written first"],
            ["29 questions", "24 clear, 5 vague"],
            ["The change", "ontology tools, plus a note"],
            ["3 runs each", "Haiku (small) and Opus (large)"],
        ],
        "caption": "Vague: “How many ICU readmissions?” Clear: spells out “within 48 hours”",
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "How do you test an agent fairly? Like any experiment. Step one: write the answer key before you run "
            "anything, here from our written definitions. Otherwise you're tempted to accept whatever comes back.",
            "Step two: the questions. 24 are clear: they spell the meaning out. 5 are vague, the way a busy clinician "
            "actually asks, like 'How many ICU readmissions are there?'. The vague ones are where meaning matters.",
            "Step three: add the ontology, and keep the model, questions, instructions and turn budget the same. "
            "One version gets the seven ontology lookup tools. Strictly, two things change: the tools, and a short note "
            "in the instructions telling the agent to use them. So any improvement belongs to the tools and the note "
            "together. That's a known weakness of this test, and I'd rather say it than hide it.",
            "Step four: run every question three times, because agents don't give the same answer every time. And "
            "test two models: Haiku, Anthropic's small, cheap one, and Opus, the large one.",
            "- Clear versus vague, a real pair: vague is 'How many ICU readmissions are there?'; clear is 'How many "
            "ICU stays were followed by another ICU stay of the same patient that began within 48 hours of this "
            "stay's ICU discharge?'.",
        ],
        "sources": [EVAL, QUESTIONS, RUN_EVAL, MIMIC_FULL],
    },
    # ------------------------------------------------------------------------------------------ results
    {
        "id": "results",
        "layout": "bars",
        "kicker": "Results · 5 vague questions × 3 runs · full MIMIC-IV",
        "title": "With the ontology, both models matched our answer key more often",
        "title_lines": ["With the ontology, both models matched", "our answer key more often"],
        "bars": [
            {"label": "Haiku", "value": 6, "text": "6 of 15"},
            {"label": "Haiku + ontology", "value": 11, "text": "11 of 15", "accent": True},
            {"label": "Opus", "value": 8, "text": "8 of 15"},
            {"label": "Opus + ontology", "value": 15, "text": "15 of 15", "accent": True},
        ],
        "scale": {"max": 15, "ticks": [[0, "0"], [5, "5"], [10, "10"], [15, "15"]]},
        "axis": "runs that matched, of 15 · the key is the ontology's own definitions",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute. Predictions first.",
            "The vague questions. Five questions, three runs each: 15 runs per version. That's 15 tries at five "
            "questions, not 15 different questions.",
            "Haiku without the ontology matched our answer key in 6 of the 15 runs. Predict: with it? - Press. 11 of "
            "15.",
            "Opus without: 8 of 15. Predict again. - Press. 15 of 15: every run, on these five questions. That's not "
            "a promise about other questions; it's what happened on these.",
            "Notice what this measures. On these five, the answer key is our written definition, and that's exactly "
            "what the ontology holds. So it tests whether the agent uses the meaning it's given, not whether the "
            "meaning is medically right. And 'with the ontology' means the tools plus a short note telling the agent "
            "about them; this test can't separate the two.",
            "Steadiness too: with the ontology, Opus gave the same answer on all three runs for all five questions, "
            "up from two. Haiku went the other way: one of five, down from three.",
            "- Say 'matched our answer key', never 'accurate'.",
        ],
        "sources": [EVAL, MIMIC_FULL, RESULTS, QUESTIONS],
    },
    {
        "id": "hits",
        "layout": "table",
        "kicker": "Results · Haiku · full MIMIC-IV",
        "title": "Haiku, question by question: better on three, the same on one, worse on one",
        "title_lines": ["Haiku, question by question: better on", "three, the same on one, worse on one"],
        "columns": ["Haiku", "Haiku + ontology"],
        # one mark per run, in run order: ● matched the answer key, ○ missed (eval/results/<model>/scored.json, local only)
        "rows": [
            [VAGUE[0], "○○○", "○●●"],
            [VAGUE[1], "●●○", "●●○"],
            [VAGUE[2], "○○○", "○●●"],
            [VAGUE[3], "●●●", "●○●"],
            [VAGUE[4], "●○○", "●●●"],
        ],
        "legend": ["matched", "missed"],
        "accent_last": True,
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "The small model, one row per vague question, one mark per run, in order. Filled means it matched our "
            "answer key. Haiku alone: 6 of 15.",
            "- Press: with the ontology.",
            "11 of 15. Better on readmissions, high-lactate deaths and blood-pressure drugs; the same on the share of "
            "Black patients, which our key counts once per patient, from their latest admission; worse on average lactate. It still missed four: one readmission run said 6,942; one "
            "high-lactate run said 21.86% against our 20.41%; one share-of-Black run divided by all patients, 7.85%; "
            "and the lactate run, which is the next slide.",
            "It only helps if the agent opens it: Opus fetched the definition in all 15 runs; Haiku in 7, and two of "
            "its four misses came when the lookup timed out.",
            "- Lactate is a blood test that rises when tissues lack oxygen. Blood-pressure drugs are vasopressors, "
            "'pressors' on the ward.",
        ],
        "sources": [EVAL, MIMIC_FULL, RESULTS, QUESTIONS, RUN_EVAL],
    },
    {
        "id": "worse",
        "layout": "lanes",
        "kicker": "Results · a failure · Haiku + ontology · full MIMIC-IV",
        "title": "The lookup missed: “lactate” is filed under “Lab Event”",
        "align": False,  # two different stories, not the same steps done two ways
        "lanes": [
            {"label": "All three runs",
             "steps": ["Search “lactate”", ["Not found: it’s under “Lab Event”", "muted"], ["Recipe never opened", "muted"]]},
            {"label": "Run 2 only",
             "steps": [["Kept impossible values", "muted"], "Average 4.78, not 2.26 mmol/L"]},
        ],
        "caption": "Why only run 2 skipped the clean-up, we don't know.",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Why did the ontology make lactate worse? We can see what happened; we can't see why. In all three runs, "
            "Haiku searched the ontology for 'lactate'. That search matches term names only, and the lactate recipe "
            "lives inside the term 'Lab Event', so it found nothing, and the agent never opened the recipe. The "
            "recipe drops impossible values.",
            "- Press.",
            "In two of the three runs Haiku dropped the impossible values on its own anyway, as it did in all three "
            "runs without the ontology. In run 2 it didn't: a few impossible values, data-entry errors, pulled the "
            "average from 2.26 to 4.78 mmol/L.",
            "Why that run and not the others? We don't know: same model, same instructions, a different choice. With "
            "three runs per version, one miss can be chance. What we can fix is the lookup: Auto Ontology has a tool "
            "that finds recipes by meaning, check_answerable, and none of the three runs called it.",
            "- Say 'we don't know' out loud. It's the most scientific sentence in the talk.",
        ],
        "sources": [EVAL, RESULTS, DEFS, MIMIC_FULL],
    },
    {
        "id": "clear",
        "layout": "bars",
        "kicker": "Results · 24 clear questions × 3 runs · full MIMIC-IV",
        "title": "On clear questions, the ontology changed almost nothing",
        "bars": [
            {"label": "Haiku", "value": 71, "text": "71 of 72"},
            {"label": "Haiku + ontology", "value": 72, "text": "72 of 72", "accent": True},
            {"label": "Opus", "value": 72, "text": "72 of 72"},
            {"label": "Opus + ontology", "value": 72, "text": "72 of 72", "accent": True},
        ],
        "scale": {"max": 72, "ticks": [[0, "0"], [24, "24"], [48, "48"], [72, "72"]]},
        "axis": "runs that matched, of 72: 24 questions, 3 runs each",
        "reveal_at": [1, 2, 1, 2],  # both models without, then both with: predict first
        "reveal": True,
        "factual": True,
        "notes": [
            "About 45 seconds. Prediction first.",
            "Predict: on the 24 clear questions, the ones that spell the meaning out, how much will the ontology help?",
            "- Press through.",
            "Hardly at all. Haiku already matched the answer key 71 times out of 72; its one miss counted stays that "
            "began in the medical ICU and ended in the surgical one as medical. With the ontology, 72. Opus: 72 both "
            "ways.",
            "Why? These models already know MIMIC: its tables, its documentation and the community's shared SQL are "
            "all public. When the question spells out the meaning, there's nothing left to guess. I'd have bet on a "
            "big lift here, and lost. Measure before you build.",
        ],
        "sources": [EVAL, QUESTIONS, MIMIC_FULL, RESULTS],
    },
    {
        "id": "cost",
        "layout": "bars",
        "kicker": "Results · the trade-off · full MIMIC-IV",
        "title": "Runs took 11 to 14 times longer; Claude's cost rose at most 6 cents a run",
        "title_lines": ["Runs took 11 to 14 times longer;", "Claude's cost rose at most 6 cents a run"],
        "bars": [
            {"label": "Haiku", "value": 10.4, "text": "10 s"},
            {"label": "Haiku + ontology", "value": 140.5, "text": "141 s", "accent": True},
            {"label": "Opus", "value": 17.6, "text": "18 s"},
            {"label": "Opus + ontology", "value": 196.2, "text": "196 s", "accent": True},
        ],
        "scale": {"max": 200, "ticks": [[0, "0"], [50, "50 s"], [100, "100 s"], [150, "150 s"], [200, "200 s"]]},
        "axis": "average seconds per run · cost per run: Haiku $0.004 → $0.005, Opus $0.14 → $0.20",
        "factual": True,
        "notes": [
            "About 50 seconds.",
            "The price. Each run took 11 to 14 times longer: Haiku from 10 seconds to about two and a third minutes, "
            "Opus from 18 seconds to over three. Where did it go? Next slide.",
            "Money moved much less: Haiku from about $0.004 to $0.005 a run, Opus from $0.14 to $0.20. That's "
            "Claude's bill only; NVIDIA's calls ran on a free key and aren't counted.",
            "Matching went up on the vague questions; speed went down, partly because of how we ran the test: next "
            "slide. Report both: that's what makes a result believable.",
        ],
        "sources": [EVAL, NVIDIA_AO, RESULTS],
    },
    {
        "id": "time",
        "layout": "bars",
        "kicker": "Results · Opus + ontology · full MIMIC-IV",
        "title": "The extra time went to one tool: check_answerable",
        "title_lines": ["The extra time went to one tool:", "check_answerable"],
        # Wall time of each run split into Claude's own time (the API) and batches of tool calls, each batch charged
        # to its slowest tool, so the parts add up: `python eval/run_eval.py report`, "Where the time went".
        "bars": [
            {"label": "Claude thinking", "value": 14.6, "text": "15 s"},
            {"label": "check_answerable", "value": 178.9, "text": "179 s", "accent": True},
            {"label": "Everything else", "value": 2.7, "text": "3 s"},
        ],
        "scale": {"max": 200, "ticks": [[0, "0"], [50, "50 s"], [100, "100 s"], [150, "150 s"], [200, "200 s"]]},
        "axis": "average seconds per run",
        "caption": "It answers one call at a time; we ran four agents at once.",
        "factual": True,
        "notes": [
            "About 50 seconds.",
            "Where did the time go? Not into thinking: Claude's own time barely moved, 16 seconds without the "
            "ontology, 15 with it. Almost all of it was waiting for one of the seven lookup tools, check_answerable, "
            "about three to four minutes a call. It's the only one that calls NVIDIA's hosted models; the other six "
            "are plain database reads that answer in under a second.",
            "Why so slow? Auto Ontology answers these checks one at a time, by design, and we ran four agents at "
            "once, so they queued. Claude Code gives up on a tool that's silent for five minutes: 27 of Haiku's 45 "
            "calls and 10 of Opus's 78 came back as errors. Our test setup made the tool look worse than it is, and "
            "we only found out by looking. The rerun goes one agent at a time.",
            "Haiku's runs that never called it took 10 seconds, as fast as without the ontology. Did the call buy "
            "anything? For Haiku on the vague questions: 7 of 10 runs matched when it called it, 4 of 5 when it "
            "didn't. Far too few runs to say. Opus called it every time, so there we can't tell at all.",
            "- Haiku looks the same: 9 seconds thinking, 129 waiting, 2 for the rest. The fastest call took 37 seconds; "
            "an idle call hasn't been timed yet.",
        ],
        "sources": [RUN_EVAL, EVAL, NVIDIA_AO, RESULTS],
    },
    {
        "id": "rerun",
        "layout": "bars",
        "kicker": "Results · rerun · Haiku · full MIMIC-IV",
        "title": "Rerun one agent at a time: Haiku with the ontology matched 14 of 15",
        "title_lines": ["Rerun one agent at a time: Haiku with", "the ontology matched 14 of 15"],
        # Round 2, pre-registered in eval/README.md: a fresh cluster, --workers 1, the 5 vague questions x 3 runs.
        # From eval/results/round2/report.md (local only).
        "bars": [
            {"label": "Haiku", "value": 6, "text": "6 of 15"},
            {"label": "Haiku + ontology", "value": 14, "text": "14 of 15", "accent": True},
            {"label": "+ a checker agent", "value": 13, "text": "13 of 15", "accent": True},
        ],
        "scale": {"max": 15, "ticks": [[0, "0"], [5, "5"], [10, "10"], [15, "15"]]},
        "axis": "runs that matched, of 15: 5 questions × 3",
        "caption": "A checker: 3× the cost, 2× the time, no more matches.",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "So I reran it, written down beforehand: a fresh cluster, one agent at a time, Haiku only, the five "
            "vague questions. No lookup failed this time: zero of ten, against 27 of 45 before.",
            "Without the ontology: 6 of 15, the same as before. - Press. With it: 14 of 15, up from 11. Runs took "
            "62 seconds, not 141: about five times the bare run, not fourteen. Same answer on every run for four of "
            "the five questions, up from one.",
            "- Press. And the idea from the break: three small agents in a row, one looks the words up, one "
            "answers, one checks. 13 of 15: no better. It cost three times as much and took twice as long. What it "
            "did do: its worst answer was 6% off, where the plain version's worst was 111%. Fewer big mistakes, not "
            "more matches.",
            "Fifteen runs is small: one run either way is noise. The prompt note is still there, and the 24 clear "
            "questions weren't rerun.",
        ],
        "sources": [EVAL, RESULTS, RUN_EVAL],
    },
    # ------------------------------------------------------------------------------------------ human judgment
    {
        "id": "my-mistake",
        "layout": "process",
        "kicker": "Human judgment · full MIMIC-IV",
        "title": "Testing the agent also caught my mistake",
        "steps": [
            ["I signed", "blood-pressure drugs, on 100 patients"],
            ["The test", "agent without ontology, full data"],
            ["It disagreed", "counted two more drug IDs"],
            ["Who was right?", "the agent: a one-line fix"],
        ],
        "caption": "Sign on a sample; check on the full data.",
        "reveal_at": [1, 1, 2, 3],  # what I did, the disagreement (ask who was right), the answer
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "My favourite result isn't about the agent. My signed definition of blood-pressure drugs, the ones that "
            "push blood pressure up, listed the same five drug ID numbers as the widely copied community list. On the full "
            "data, the agent without the ontology also counted phenylephrine under two newer IDs, 229630 and "
            "229632.",
            "- Pause. Ask: who was right? Then press.",
            "It was right; I was wrong. I'd checked my definition on the 100-patient demo, where those two codes have "
            "no rows. The fix was one line of SQL. Evaluating the agent evaluated me too, which is why a person still "
            "has to read the disagreements, not just the score.",
            "- Say the two codes aloud. People remember the speaker's own mistake.",
        ],
        "sources": [
            DEFS,
            EVAL,
            ["commit 8b3bce6", "https://github.com/papagala/mcp-clinical-platform/commit/8b3bce6"],
            MIMIC_CODE,
        ],
    },
    {
        "id": "validate",
        "layout": "process",
        "kicker": "Human judgment · checking an ontology",
        "title": "The tool checks the SQL; people check the meaning",
        # Auto Ontology's "Validate SQL" parses the expression and checks every table and column against the catalog;
        # "The SQL is never executed" (auto_ontology/server/sql_utils.py, validate_sql). ontology-seed.py calls it on
        # each definition before marking it certified.
        "steps": [
            ["Auto Ontology", "parses the SQL; never runs it"],
            ["A person", "reviews it in a pull request"],
            ["An experiment", "tests agents against an answer key"],
            ["Full data", "reruns it on every record"],
        ],
        "reveal_at": [1, 2, 2, 2],  # what the tool checks, then what only people and tests can
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "How do you know a definition is any good? Four checks, and only the first is automatic. Auto Ontology "
            "checks each recipe before it's certified: the SQL parses and names a table it knows. It never runs it. "
            "So it tells you the recipe is well formed, not that it means the right thing.",
            "- Press. The rest is people. A person reads the meaning in a pull request, a proposed change others "
            "review before it's accepted: is 'within 48 hours' what we mean? I ran every recipe on the demo before committing it. Then an experiment: agents with and without "
            "the ontology, scored against an answer key written first. NVIDIA's own advice is the same: judge an "
            "ontology by the lift it gives an agent over the same agent without it.",
            "Last, run the definitions on all the data, not just the sample: the check that just caught me.",
            "- If asked: in Auto Ontology each term shows pending, partial or certified; make ontology-seed sets the "
            "flags from our reviewed file.",
        ],
        "sources": [NVIDIA_AO, SEED, DEFS],
    },
    {
        "id": "limits",
        "layout": "points",
        "kicker": "What this shows, and what it doesn't",
        "title": "A small test, scored against our own definitions",
        "points": [
            "Matching our answer key is not medical truth",
            "5 vague questions, 3 runs each: a small sample",
            "The ontology version also got a prompt note",
            "No clinician has signed the definitions yet",
        ],
        "factual": True,
        "notes": [
            "About 50 seconds.",
            "Before you quote any of this, four limits. One: we measured agreement with our own written definitions, "
            "not clinical correctness. Two: five vague questions, three runs each, is small; one run can swing a "
            "result. Three: the ontology version changed two things, the tools and a note in the prompt, so we can't "
            "separate them. Four: the definitions were signed by me, not by a clinician.",
            "None of this makes the result wrong. It makes it a first experiment, which is exactly what you can now "
            "improve on.",
        ],
        "sources": [EVAL, DEFS],
    },
    # ------------------------------------------------------------------------------------------ your turn
    {
        "id": "your-turn",
        "layout": "points",
        "kicker": "Your turn",
        "title": "Write one meaning down, then test your agent",
        "points": [
            "Write one word's meaning and expected answer",
            "Ask 5 questions, 3 runs each, with and without it",
            "Read every disagreement: `github.com/papagala/mcp-clinical-platform`, branch `feat/auto-ontology`",
        ],
        "numbered": True,
        "caption": "A perfect query can still answer the wrong question.",
        "factual": True,
        # The footer credits the data and the clinical tools behind the talk; NVIDIA is credited on the fix slides.
        "sources_label": "Thanks",
        "sources_on_slide": 2,
        "notes": [
            "About a minute. Then questions.",
            "A challenge for this week. One: pick one word in a dataset you care about, and write down what it means "
            "and the answer you expect, before you ask any agent. Two: ask five questions, three runs each, with and "
            "without your definition. Three: read every disagreement. The repo has the ontology and the eval, on "
            "the branch feat/auto-ontology. The run without the ontology needs no cluster, "
            "only the free MIMIC-IV demo, so start there on a small laptop.",
            "And the sentence to take home: an agent can run a query perfectly and still answer the wrong question. "
            "Write the meaning down, and test the behaviour.",
            "Thank you to PhysioNet for MIMIC-IV, to Rafi Al Attrach and his co-authors for m3, the tool my agents "
            "query it through, and to NVIDIA for Auto Ontology. The MIMIC-IV demo is open; full MIMIC-IV needs CITI "
            "training and a PhysioNet data use agreement. Either way, it's for learning, never for clinical "
            "decisions. Thank you.",
            "- If asked what running the platform takes: branch feat/auto-ontology, then make create, make ports, "
            "make ontology-seed. About an hour and a half the first time; tested on a VM with 8 CPUs and 14 GiB, smaller is untested; an OpenAI key "
            "with billing set up, a free NVIDIA key, and an MCP client.",
            "- ontology.html in the repo root draws all 31 terms; it opens as a local file.",
            "- Clone command for the chat: git clone -b feat/auto-ontology "
            "https://github.com/papagala/mcp-clinical-platform.git",
            "- About minute 25, or 30 with the demo. Stop here; the appendix is for questions.",
        ],
        "sources": [
            ["MIMIC-IV, PhysioNet", "https://physionet.org/content/mimiciv/2.2/"],
            ["m3, Al Attrach et al.", "https://arxiv.org/abs/2507.01053"],
            CLONE,
            ONTOLOGY_HTML,
            MIMIC,
            NVIDIA_AO,
            ["README: requirements", REPO + "README.md"],
        ],
    },
    # ------------------------------------------------------------------------------------------ Appendix
    {
        "id": "appendix",
        "layout": "statement",
        "kicker": "Appendix",
        "title": "The details, for questions",
        "lead": "Wiring · identity · gate · refusal · Opus in detail · how far off · scoring · data route",
        "notes": [
            "Only if asked. Don't present these in order; jump to the one the question needs.",
        ],
        "sources": [],
    },
    {
        "id": "a-wiring",
        "layout": "flow",
        "kicker": "Appendix · MCP, one plug standard for tools",
        "title": "One URL, four MCP servers, 48 tools",
        "input": ["Claude Code", "`.mcp.json`: one URL"],
        "verb": "agentgateway",
        "targets_heading": "Four servers",
        "targets": [
            "`kagent_` agents",
            "`m3_` MIMIC-IV demo",
            "`registry_` catalogue",
            "`ontology_` meaning",
        ],
        "output": ["tools", "48, raw SQL hidden"],
        "strip_label": "Built by others",
        "strip": ["m3, Al Attrach et al.", "Auto Ontology, NVIDIA", "kagent, agentgateway, agentregistry"],
        "factual": True,
        "notes": [
            "About 80 seconds.",
            "MCP, the Model Context Protocol, is a plug standard for AI tools: a server describes its tools, any MCP "
            "client can discover and call them, and nobody writes glue for each pair. Claude Code is my client, and "
            "its whole configuration is one URL in .mcp.json.",
            "Behind that URL, agentgateway federates four MCP servers into 48 tools: kagent 20, m3 5, registry 14, "
            "ontology 9; the prefix on each tool's name says who owns it. Some are hidden on purpose: "
            "execute_mimic_query, raw SQL over patient records, so through the gateway the only way to it is an "
            "agent with a human gate; and kagent's tools that delete sessions or run code in sandboxes.",
            "m3 is the work of Rafi Al Attrach and his co-authors; the meaning layer is NVIDIA's; kagent, "
            "agentgateway and agentregistry are other people's too. Connecting each was configuration, not "
            "engineering. Before you write a tool, look for the one someone already built.",
            "- If asked: inside the cluster there's no NetworkPolicy yet, so a workload there could still reach m3 "
            "directly. That's the next layer.",
        ],
        "sources": [
            MCP,
            [".mcp.json", REPO + ".mcp.json"],
            ["k8s-resources.yaml", REPO + "deploy/agentgateway/k8s-resources.yaml"],
            M3,
            M3_PAPER,
            NVIDIA_AO,
            ["github.com/kagent-dev/kagent", "https://github.com/kagent-dev/kagent"],
            ["github.com/agentgateway/agentgateway", "https://github.com/agentgateway/agentgateway"],
            ["github.com/agentregistry-dev/agentregistry", "https://github.com/agentregistry-dev/agentregistry"],
            HACKATHON,
        ],
    },
    {
        "id": "a-identity",
        "layout": "points",
        "kicker": "Appendix · guardrails",
        "title": "Agents get an identity of their own",
        "points": [
            "A read-only login just for agents",
            "Never your personal token",
            "Logs name the agent's account, not a person",
        ],
        "factual": True,
        "notes": [
            "About 45 seconds.",
            "An agent on a server can't open a browser to log in, so the easy fix is to paste in your own token. Then "
            "the agent is you, and the logs say you asked. Instead, make ontology-seed creates a read-only account "
            "just for agents and keeps its token in a Kubernetes Secret.",
            "Honest bit: it's one account, shared by both agents and every call through the gateway, mine from Claude "
            "Code included, so the logs can't tell them apart yet. To call as myself, I sign in to NVIDIA's own "
            "server instead.",
        ],
        "sources": [
            ["agent_identity.py", REPO + "deploy/auto-ontology/ontology-mcp/agent_identity.py"],
            SEED,
            ["Auto Ontology docs/mcp.md", "https://github.com/NVIDIA/auto-ontology/blob/main/docs/mcp.md"],
        ],
    },
    {
        "id": "a-gate",
        "layout": "process",
        "kicker": "Appendix · guardrails",
        "title": "A human gate pauses chosen tools",
        "steps": [
            ["Agent asks", "to run `execute_mimic_query`"],
            ["Gate pauses", "nothing runs yet"],
            ["A person", "clicks Approve"],
            ["It runs", "judged safe, not\u00a0correct"],
        ],
        "factual": True,
        "notes": [
            "About 45 seconds.",
            "kagent's requireApproval, set on an agent's tool binding, pauses those tools until someone clicks "
            "Approve. clinical-ops-agent can run SQL it wrote, so execute_mimic_query waits. medical-data-agent can't run SQL it wrote, so it's ungated, by "
            "decision, not oversight. Its ask_question does have Auto Ontology write SQL from the certified "
            "definitions and run it, unreviewed: the gate is per tool, not per query.",
            "The approver can judge whether SQL is safe to run, not whether it's right: I once approved a query and "
            "it still failed, on a syntax error.",
        ],
        "sources": [
            ["clinical-ops-agent.yaml", REPO + "deploy/kagent-resources/clinical-ops-agent.yaml"],
            ["commit 0934955", "https://github.com/papagala/mcp-clinical-platform/commit/0934955"],
        ],
    },
    {
        "id": "a-refusal",
        "layout": "question",
        "kicker": "Appendix · the refusal · MIMIC-IV demo",
        "title": "Sometimes the right answer is “this data can't say”",
        "title_lines": ["Sometimes the right answer is", "“this data can't say”"],
        "question": "What urgency score (ESI) did triage give these patients on arrival?",
        "chain": ["question", "check_answerable", "decline"],
        "factual": True,
        "notes": [
            "About 30 seconds. Slide only: don't run it live.",
            "ESI is the urgency score a triage nurse gives on arrival, and this dataset has no triage records. No "
            "triage data here, so the agent says so instead of inventing an answer. In rehearsal, check_answerable "
            "came back with coverage 0.5: it matched 'patients' and found nothing for triage. Treat that score as a "
            "hint: it counts column mappings only.",
            "In the eval, on full MIMIC-IV, both models declined all three unanswerable questions every run, with or "
            "without the ontology, so the refusal isn't something the ontology added in this test.",
        ],
        "sources": [MIMIC, QUESTIONS, RESULTS],
    },
    {
        "id": "a-opus",
        "layout": "table",
        "kicker": "Appendix · Opus · full MIMIC-IV",
        "title": "Opus in detail, on these 29 questions",
        "columns": ["Opus", "Opus + ontology"],
        "rows": [
            ["Vague questions", "8 of 15", "15 of 15"],
            ["Clear questions", "72 of 72", "72 of 72"],
            ["Same answer every run", "26 of 29", "29 of 29"],
            ["Seconds per run", "18", "196"],
            ["Cost per run", "$0.14", "$0.20"],
        ],
        "accent_last": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Opus 5.5, Anthropic's large model, same experiment. Clear questions: 72 of 72 both ways. Vague ones: 8 "
            "of 15 without the ontology, 15 of 15 with it, and the same answer on every run of every question, 29 of "
            "29 instead of 26.",
            "The cost: about 11 times slower, and about 40% more Claude cost. And Haiku cost $0.004 a run "
            "against Opus's $0.14, about 35 times cheaper. Try the small model first.",
            "- If asked for overall numbers: Opus 92% to 100%, Haiku 88.5% to 95.4%, all 29 questions, three runs "
            "each.",
        ],
        "sources": [EVAL, RESULTS, MIMIC_FULL],
    },
    {
        "id": "a-how-far",
        "layout": "dots",
        "kicker": "Appendix · Opus · full MIMIC-IV",
        "title": "Average distance from the answer key: 77% without the ontology, 0% with it",
        "title_lines": ["Average distance from the answer key:", "77% without the ontology, 0% with it"],
        "series": [["Opus run", "muted"], ["Opus + ontology run", "accent"]],
        "target": "answer key",
        "axis": "answer ÷ answer key",
        "scale": RATIO_SCALE,
        "rows": dot_rows(OPUS),
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Matching tells you whether an answer agreed. This tells you how far off it was. Each dot is one run, at "
            "its answer divided by the answer key; the numbers on the right are the runs that matched. The title "
            "is the average distance from the agreed number over all 15 runs of the vague five, matches included.",
            "Without the ontology, Opus's readmission answers were up to six times too big, from SQL that ran without "
            "an error; almost all of the 77% is the readmission question. Some misses were small: the high-lactate "
            "answers were 7 to 12% off and one pressor count was 4% low. Those are the dangerous ones, because nobody "
            "questions a number that looks right. With the ontology, every one of the 15 answers was within 1% of "
            "the agreed number.",
            "- The eval prints this: eval/run_eval.py report, section 'How far off'.",
        ],
        "sources": [EVAL, RESULTS, MIMIC_FULL],
    },
    {
        "id": "a-haiku-runs",
        "layout": "dots",
        "kicker": "Appendix · Haiku · full MIMIC-IV",
        "title": "Average distance from the answer key: 107% without the ontology, 17% with it",
        "title_lines": ["Average distance from the answer key:", "107% without the ontology, 17% with it"],
        "series": [["Haiku run", "muted"], ["Haiku + ontology run", "accent"]],
        "target": "answer key",
        "axis": "answer ÷ answer key",
        "scale": RATIO_SCALE,
        "rows": dot_rows(HAIKU),
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute. The same runs as the hit grid, shown as how far off each one was.",
            "Each dot is one run. Its position is answer divided by the answer key. Right is too big, left too small; "
            "on this scale, half and double sit the same distance from the line. The title's percentages measure it "
            "differently, as the gap divided by the key, so double counts as 100% off and half as 50%. Runs that "
            "gave the same answer stack on top of each other.",
            "- Pause. Then press: the ontology version.",
            "Without the ontology, all three readmission runs sat at six times our number, and almost all of the "
            "107% is that one question. With it, two of the three came back to the line. The 17% left is four "
            "misses: 6,942 readmissions, one high-lactate run 7% high, one share-of-Black run 40% low, and one "
            "average lactate twice too big. Better, not perfect.",
        ],
        "sources": [EVAL, RESULTS, MIMIC_FULL],
    },
    {
        "id": "a-method",
        "layout": "process",
        "kicker": "Appendix · scoring · full MIMIC-IV",
        "title": "How each run was scored",
        "steps": [
            ["29 questions", "24 clear, 5 vague; an answer key"],
            ["One change", "with vs without ontology tools"],
            ["Three runs each", "same answer every\u00a0time?"],
            ["Count the cost", "seconds, dollars, tool\u00a0calls"],
        ],
        "caption": "Caveat: the ontology version's prompt adds a note.",
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "The agent is Claude Code, run from a script, one question at a time, on full MIMIC-IV. Each run ends with "
            "one line of JSON, the number or answerable: false, and run_eval.py checks it within a tolerance: exact "
            "for six counts, within 0.5 to 3% for most other numbers, within 0.1 to 1 point for percentages and averages. 29 questions: 12 "
            "on certified concepts, 6 traps the ontology doesn't define, 3 controls, 3 unanswerable, 5 vague.",
            "Clear versus vague, a real pair: vague is 'How many ICU readmissions are there?'; clear is 'How many ICU "
            "stays were followed by another ICU stay of the same patient that began within 48 hours of this stay's "
            "ICU discharge?'.",
            "One change: m3's six tools, raw SQL included, against the same six plus seven ontology lookup tools. "
            "Same model, same base prompt, same 30-turn budget. The confound: the ontology version's prompt adds a "
            "short note that announces the tools, says they're reviewed and certified, names the five "
            "certified terms and tells the agent to look words up first, so any lift belongs to the tools and the "
            "note together.",
            "And the limits, said plainly: agreement with our definition, not medical truth; 15 runs per cell on the "
            "vague questions; and the answer key was corrected once, when the agent proved me wrong.",
            "- Say 'version', not 'arm'.",
        ],
        "sources": [EVAL, QUESTIONS, RUN_EVAL, MIMIC_FULL],
    },
    {
        "id": "a-data-route",
        "layout": "arrows",
        "kicker": "Appendix · the data route",
        "title": "Know where every row goes before an agent reads it",
        "title_lines": ["Know where every row goes", "before an agent reads it"],
        "rows": [
            ["Full MIMIC-IV", "my laptop only"],
            ["Query results", "Claude, a route my data use agreement allows"],
            ["The ontology", "built on the open demo"],
            ["NVIDIA's models", "question text only"],
        ],
        "factual": True,
        "notes": [
            "About a minute.",
            "Full MIMIC-IV is credentialed, so I traced every hop. The database ran on my laptop. The model is "
            "hosted, so query results went to Claude, through my Claude Code route, which I confirmed is approved "
            "under my PhysioNet data use agreement. Check yours before you do this.",
            "The ontology was compiled and certified on the open demo, so Auto Ontology never profiled or stored "
            "credentialed data. What did reach NVIDIA's models was the agent's own question text, through "
            "check_answerable, and in these runs it never carried a query result. The slides show only dataset-level "
            "numbers, never a patient's row.",
        ],
        "sources": [MIMIC_FULL, EVAL, MIMIC, NVIDIA_AO],
    },
]
