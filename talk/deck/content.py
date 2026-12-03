"""The deck as data. tools/build_deck.py renders it; tools/check.py checks it. One file, one source of truth.

DECK holds deck-wide settings. Each slide: id, layout (picks the renderer), kicker, title, layout fields, notes
(speaker notes, plain paragraphs) and sources (label, target). A target is an https URL or a local path. Slides
that state a fact set factual=True and carry a source. Wrap code, commands and file names in `backticks`.

Layouts and their fields are in the slide-deck-builder skill's references/layouts.md, plus three added for this
deck: `bars` (horizontal bar comparison), `dots` (every run as a dot against the agreed answer, with an optional
per-row "matched" tally and "axis" name) and `graph` (a small node-link diagram). A `table` whose cells are all
●/○ marks is a hit grid: one mark per run, in run order, filled = matched. `"reveal": True` on bars, dots, graph,
process and table slides shows the parts one press at a time (reveal.js fragments in HTML; one page per step in
Google Slides); a table reveals its second column.

v3: bottom line first, then What? (the problem), So what? (the fix and the evidence), Now what? (your turn). The
main talk ends at `your-turn`; everything after it carries the kicker "Appendix" and is for questions.

Numbers on the eval slides are aggregates from full MIMIC-IV v2.2 (credentialed). Graph nodes and edges are real
ones from ontology/graph.json; x, y are 0..1 within the body area, laid out by hand.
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
    "solo.io: 2026 hackathon winners",
    "https://www.solo.io/blog/celebrating-the-winners-of-the-2026-hackathon-for-mcp-ai-agents",
]
GRAPH = ["ontology/graph.json", REPO + "ontology/graph.json"]
ONTOLOGY_HTML = ["ontology.html", REPO + "ontology.html"]
SEED = ["ontology-seed.py", REPO + "deploy/ontology-seed.py"]
RUN_EVAL = ["run_eval.py", REPO + "eval/run_eval.py"]

DECK = {
    "title": "Build Agents You Can Check",  # browser tab title
    "lang": "en-GB",
    "max_slides": 22,  # check.py fails above this: 11 main + 11 appendix
    "max_words": 45,  # visible words per slide, title excluded; main slides aim for 25 or fewer
}

# The five vague questions, in the order of chart-data.json; labels say what is counted, in plain words.
VAGUE = ["ICU readmissions", "Black patients (%)", "Deaths, high blood lactate", "Average blood lactate", "On blood-pressure drugs"]
VAGUE_SHORT = ["ICU readmissions", "Black patients (%)", "Deaths, high lactate", "Average lactate", "On blood-pressure drugs"]
# answer ÷ agreed answer per run, [without, with] the ontology, and the runs that matched, from chart-data.json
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
READMIT_SCALE = {"max": 25000, "ticks": [[0, "0"], [10000, "10,000"], [20000, "20,000"]]}  # slides 3 and 4 share it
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
        "subtitle": "An agent is an AI model that uses tools. Here: real hospital records, MIMIC-IV.",
        "byline": "Oswaldo Gómez · 5 December 2026",
        "notes": [
            "About 45 seconds. Minute 0.",
            "I'm Oswaldo, a physicist from UNAM in Mexico City turned lead architect. Physics left me one habit: a "
            "wrong unit bothers me more than a wrong model.",
            "One word before we start. An agent, for today, is an AI model that can use tools: here, it writes and "
            "runs its own database queries on real hospital records, from a dataset called MIMIC-IV. So the question "
            "of the talk is simple: when an agent hands you a number, how do you check it?",
            "- Everything is in one public repo; the link is on the last slide.",
            "- If the hackathon comes up: an earlier version was runner-up in the Building Cool Agents track. Never "
            "'winner'.",
        ],
        "sources": [],
    },
    {
        "id": "bluf",
        "layout": "bars",
        "kicker": "Bottom line · Haiku, a small AI model · full MIMIC-IV",
        "title": "Give an AI agent a dictionary, and vague questions get the agreed answer nearly twice as often",
        "title_lines": ["Give an AI agent a dictionary,", "and vague questions get the agreed", "answer nearly twice as often"],
        "bars": [
            {"label": "Haiku", "value": 6, "text": "6 of 15"},
            {"label": "Haiku + dictionary", "value": 11, "text": "11 of 15", "accent": True},
        ],
        "scale": {"max": 15, "ticks": [[0, "0"], [5, "5"], [10, "10"], [15, "15"]]},
        "axis": "runs, of 15, that matched the answer we wrote down first",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute. Bottom line first.",
            "I gave an AI agent a dictionary: a short list of what our words mean, each with the query that computes "
            "it. Then I asked it five vague questions, the way a busy clinician actually asks, three times each: 15 "
            "runs. Before asking, I wrote down the answer each question should get under our definitions. Without "
            "the dictionary, 6 of the 15 runs matched it; with it, 11.",
            "The change was the dictionary: its lookup tools, plus a short note in the prompt telling the agent to "
            "use them. Five questions, three runs each, so a small test, scored against our definition.",
            "The agent is Claude Haiku 5.5, Anthropic's small, cheap model. The data is MIMIC-IV: real, "
            "de-identified records from a Boston hospital, about 430,000 admissions, free for research once you're "
            "credentialed. The rest of the talk is why that matters, how it works, and what it costs.",
            "- Pause.",
            "- Say 'agreed', never 'accurate': agreed means the definition we wrote down beforehand, not medical "
            "truth.",
            "- If asked where to check the numbers: they're aggregates from eval/results/, which stays on my laptop "
            "because it's built from credentialed rows. eval/README.md has the method and the commands.",
        ],
        "sources": [EVAL, MIMIC_FULL, RESULTS],
    },
    # ------------------------------------------------------------------------------------------ What? the problem
    {
        "id": "same-question",
        "layout": "bars",
        "kicker": "The problem · Opus, a large AI model · full MIMIC-IV",
        "title": "Ask “How many ICU readmissions?” three times, get two answers",
        "title_lines": ["Ask “How many ICU readmissions?”", "three times, get two answers"],
        "bars": [
            {"label": "Run 1", "value": 6942, "text": "6,942"},
            {"label": "Run 2", "value": 22261, "text": "22,261"},
            {"label": "Run 3", "value": 22261, "text": "22,261"},
        ],
        "scale": READMIT_SCALE,
        "axis": "ICU readmissions counted · every query ran without an error",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Same agent, same question, three runs: how many ICU readmissions are there? ICU is the intensive care "
            "unit. This one is Opus 5.5, Anthropic's large model, with no dictionary. 6,942 on the first run, 22,261 "
            "on the next two. Every query ran without an error.",
            "So which one is right? Hold that thought.",
            "- One press per bar.",
            "- The small model, Haiku, said 22,261 all three times: consistent, and six times our number.",
        ],
        "sources": [EVAL, MIMIC_FULL, DEFS, RESULTS],
    },
    {
        "id": "words",
        "layout": "bars",
        "kicker": "The problem · full MIMIC-IV",
        "title": "Each answer was right, for a different meaning of “readmission”",
        "title_lines": ["Each answer was right, for a different", "meaning of “readmission”"],
        "bars": [
            {"label": "Back in ICU, any time later", "note": "runs 2 and 3", "value": 22261, "text": "22,261"},
            {"label": "Back in ICU, same hospital visit", "note": "run 1", "value": 6942, "text": "6,942"},
            {"label": "Back in ICU within 48 hours", "note": "the meaning we wrote down first", "value": 3633,
             "text": "3,633", "accent": True},
        ],
        "scale": READMIT_SCALE,
        "axis": "ICU readmissions counted",
        "reveal": True,
        "factual": True,
        "notes": [
            "About 90 seconds, with hands.",
            "None of those queries is wrong. Each one answered a slightly different question. Back in intensive care "
            "at any point later gives 22,261: that's what runs 2 and 3 counted. Back in the ICU during the same "
            "hospital visit gives 6,942: run 1.",
            "Hands up: who'd put 22,261 in a report? 6,942? Which one is right?",
            "- Pause. Then press for the last bar.",
            "Back in an ICU within 48 hours of leaving it gives 3,633. That's our agreed definition: a meaning someone "
            "chose and wrote down before anyone asked, so everyone who asks counts the same thing. 48 hours is a "
            "choice; 72 hours or 30 days give different counts. The word hid the choice, and the agent made it for "
            "us, differently each time.",
            "- One press per bar. Ask for hands before the last one.",
        ],
        "sources": [DEFS, EVAL, MIMIC_FULL, RESULTS],
    },
    # ------------------------------------------------------------------------------------------ So what? the fix
    {
        "id": "dictionary",
        "layout": "process",
        "kicker": "The fix",
        "title": "An ontology is a dictionary for your data",
        "steps": [
            ["Word", "“readmission”"],
            ["Meaning", "back in ICU within\u00a048\u00a0h"],
            ["Recipe (SQL)", "`icu_readmission_48h`"],
            ["Table", "`icu_icustays`"],
        ],
        "reveal": True,
        "factual": True,
        "notes": [
            "About 75 seconds.",
            "Ontology sounds grand. Think of it as a dictionary for your data: the dictionary from the first slide. A "
            "normal dictionary tells you what a word means. This one also tells you which table to read and the exact "
            "recipe that computes it.",
            "So 'readmission' points to one meaning, back in an ICU within 48 hours. That meaning points to one "
            "recipe, icu_readmission_48h, over one table, icu_icustays. SQL is the language you use to ask a "
            "database; the recipe is the exact SQL, tested once, reused every time. The agent is told to look the "
            "word up before it writes anything, instead of guessing.",
            "- One press per step. From here on I'll use the real word: ontology. Same thing as the dictionary.",
        ],
        "sources": [DEFS, NVIDIA_AO],
    },
    {
        "id": "auto-ontology",
        "layout": "process",
        "kicker": "The fix",
        "title": "NVIDIA's open-source Auto Ontology drafts the dictionary; a person signs it",
        "title_lines": ["NVIDIA's open-source Auto Ontology", "drafts the dictionary; a person signs it"],
        "steps": [
            ["Auto Ontology", "reads every table"],
            ["Drafts", "one term each"],
            ["A person", "signs key terms"],
            ["Agents", "are told to look up first"],
        ],
        "reveal": True,
        "factual": True,
        "notes": [
            "About 75 seconds.",
            "Writing a dictionary by hand is tedious, so a machine drafts it. NVIDIA Auto Ontology is free and open "
            "source, Apache-2.0. You point it at a database; it reads every table and drafts a term for each: what "
            "it means, and which columns and SQL compute it. On the MIMIC-IV demo it read 31 tables and drafted 31 "
            "terms on its own, in about 45 minutes. In NVIDIA's words: the Auto in the name covers the first draft.",
            "Then a person does the part a machine shouldn't: decide what the words mean here. So far that person is "
            "me. I signed five terms with eight SQL definitions, in one YAML file you change by pull request, not in "
            "a prompt. Auto Ontology calls a signed term 'certified'. I checked them against the MIMIC-IV docs and "
            "mimic-code, but I'm not a clinician, and no clinician has signed them yet.",
            "Last step: agents are told to look words up first. Told, not forced; you'll see that matters.",
            "- One press per step.",
        ],
        "sources": [NVIDIA_AO, DEFS, SEED],
    },
    {
        "id": "graph",
        "layout": "graph",
        "kicker": "MIMIC-IV demo, 100 patients",
        "title": "8 of our 31 terms: 5 signed, 3 drafts",
        # Real terms and real links from ontology/graph.json: the 5 certified terms, 3 drafted neighbours, and the 7
        # links that join them as a tree. Links that only repeat a path (ICU Stay to Patient, already joined through
        # Hospital Admission) are left out. Graphviz places the boxes (tools/graph_layout.py); the positions live in
        # deck/graph_layouts.json, so run `make layout` after any change to these nodes or edges.
        "nodes": [
            {"id": "patient", "label": "Patient", "kind": "certified"},
            {"id": "admission", "label": "Hospital Admission", "kind": "certified"},
            {"id": "transfer", "label": "Patient Transfer", "kind": "drafted"},
            {"id": "icustay", "label": "ICU Stay", "kind": "certified", "sub": "icu_readmission_48h"},
            {"id": "labevent", "label": "Lab Event", "kind": "certified"},
            {"id": "chart", "label": "ICU Chartevent", "kind": "drafted"},
            {"id": "infusion", "label": "ICU Infusion", "kind": "certified"},
            {"id": "labitem", "label": "Laboratory Test Item", "kind": "drafted"},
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
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Here's a slice of ours: 8 of the 31 terms. Grey boxes are drafts the machine wrote and nobody has "
            "checked. Then the clay ones light up: the five I signed. Inside ICU Stay is the recipe from the "
            "dictionary slide, icu_readmission_48h.",
            "Read it left to right. A line means the machine found that two tables join: a patient has hospital "
            "admissions; an admission has ICU stays and lab results; an ICU stay has infusions. Nearly everything in "
            "a hospital hangs off a patient. Graphviz, a graph layout tool, placed the boxes. This was built on the "
            "open demo, 100 patients, so no credentialed record ever went into it.",
            "- Press once: drafts first, then the signed terms.",
            "- Optional live demo here, about five minutes: switch to Claude Code and run /demo. Watch the agent look "
            "a word up before it writes SQL, then the human gate. Cluster server only, never m3-full. Back on the "
            "slides by minute 13.",
        ],
        "sources": [GRAPH, NVIDIA_AO, DEFS, MIMIC],
    },
    # ------------------------------------------------------------------------------------------ So what? the evidence
    {
        "id": "hits",
        "layout": "table",
        "kicker": "Evidence · Haiku · full MIMIC-IV",
        "title": "Vague questions: better on three, same on one, worse on one",
        "title_lines": ["Vague questions: better on three,", "same on one, worse on one"],
        "columns": ["Haiku", "Haiku + ontology"],
        # one mark per run, in run order: ● matched the agreed answer, ○ missed (chart-data.json, *_matched)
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
            "About two minutes. Minute 13 with the demo, minute 8 without.",
            "Now the test, and the data changes size. The ontology was built on the open demo, 100 patients; the "
            "test runs on full MIMIC-IV, about 430,000 admissions, with the same tables. Same model, same questions, "
            "one change: the ontology. Strictly two changes: the lookup tools, and a short note telling the agent to "
            "use them.",
            "Each row is one of the five vague questions; each mark is one run, in order. Filled means it matched the "
            "answer we wrote down first. Haiku on its own: 6 of 15.",
            "- Pause. Then press: the ontology version.",
            "With the ontology: 11 of 15. Better on readmissions, high-lactate deaths and blood-pressure drugs; the "
            "same on the share of Black patients; worse on average lactate. It still missed 4 of 15: one readmission "
            "run said 6,942; one high-lactate run said 21.86% against our 20.41%; one average-lactate run kept "
            "impossible values, 4.78 against 2.26; one share-of-Black run divided by all patients, 7.85%.",
            "It only helps if the agent opens it: Opus fetched the definition in all 15 runs and matched 15; Haiku "
            "fetched it in 7, and two of its four misses came when the lookup timed out.",
            "- One honest wrinkle, if there's time: the small model didn't get steadier. With the ontology, only one "
            "of the five vague questions gave the same answer on all three runs, against three without. Opus went "
            "from 26 of 29 consistent to 29 of 29.",
            "- Fairness, if asked about the pressor misses: the two misses without the ontology used the standard "
            "five-item list, which was my own first definition until the eval corrected me. Missing our line doesn't "
            "mean wrong medicine.",
            "- Lactate is a blood test that rises when tissues lack oxygen. Blood-pressure drugs are vasopressors, "
            "'pressors' on the ward.",
            "- Say 'matched our definition', never 'accuracy': the agreed answer is our house choice, not medical "
            "truth. Small sample too: 15 runs per version. How far off each run was is in the appendix.",
        ],
        "sources": [EVAL, MIMIC_FULL, RESULTS, QUESTIONS, RUN_EVAL],
    },
    {
        "id": "clear",
        "layout": "bars",
        "kicker": "Evidence · Haiku · full MIMIC-IV",
        "title": "Clear questions didn't need the ontology",
        "bars": [
            {"label": "Haiku", "value": 71, "text": "71 of 72"},
            {"label": "Haiku + ontology", "value": 72, "text": "72 of 72", "accent": True},
        ],
        "scale": {"max": 72, "ticks": [[0, "0"], [24, "24"], [48, "48"], [72, "72"]]},
        "axis": "runs that matched: 24 clear questions, 3 runs each",
        "factual": True,
        "notes": [
            "About a minute.",
            "A clear question spells out what it means. The vague one was 'How many ICU readmissions are there?'. The "
            "clear one reads: 'How many ICU stays were followed by another ICU stay of the same patient that began "
            "within 48 hours of this stay's ICU discharge?'. Its length is the point.",
            "On the 24 clear questions, tricky ones included, Haiku was already right 71 times out of 72 without the "
            "ontology. It missed once, on the MICU count: 15,127 instead of 15,898, after splitting stays by the unit "
            "they started and ended in. With the ontology: 72 of 72. No real change.",
            "Even the small model already knows MIMIC: its schema, its docs and mimic-code, the community's shared "
            "SQL, are all public. I'd have bet on a big lift here, and lost. Measure before you build.",
        ],
        "sources": [EVAL, QUESTIONS, MIMIC_FULL, RESULTS],
    },
    {
        "id": "cost",
        "layout": "bars",
        "kicker": "Evidence · Haiku · full MIMIC-IV",
        "title": "It costs time, not money: each run took about 14 times longer",
        "title_lines": ["It costs time, not money:", "each run took about 14 times longer"],
        "bars": [
            {"label": "Haiku", "value": 10.4, "text": "10 s"},
            {"label": "Haiku + ontology", "value": 140.5, "text": "141 s", "accent": True},
        ],
        "scale": {"max": 150, "ticks": [[0, "0"], [50, "50 s"], [100, "100 s"], [150, "150 s"]]},
        "axis": "average seconds per run · Claude cost per run: $0.004 → $0.005",
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Ten seconds a run became two and a bit minutes, on average. Why? One of the seven lookup tools, "
            "check_answerable, asks NVIDIA's hosted models: tens of seconds a call, minutes when calls queue. The "
            "other six are plain database reads. In dollars it barely moved, from about $0.004 to $0.005 a run. That's "
            "Claude's bill only; NVIDIA's hosted calls ran on a free key and aren't counted.",
            "NVIDIA's own test reads: judge an ontology by the lift it gives agent answers over the same agent "
            "without it, with fewer tool calls and tokens. Here the lift held, on the vague questions. The 'fewer' "
            "part didn't: more tool calls and much longer runs. Report both; that's what makes a result believable.",
        ],
        "sources": [EVAL, NVIDIA_AO, RESULTS],
    },
    # ------------------------------------------------------------------------------------------ Now what?
    {
        "id": "your-turn",
        "layout": "points",
        "kicker": "Now what?",
        "title": "Your turn: write the meaning down first, then test it",
        "points": [
            "Clone `github.com/papagala/mcp-clinical-platform`, branch `feat/auto-ontology`",
            "Write one definition",
            "Test: five questions, three runs",
        ],
        "numbered": True,
        "factual": True,
        # The footer credits the data and the clinical tools behind the talk; NVIDIA is credited on the fix slides.
        "sources_label": "Thanks",
        "sources_on_slide": 2,
        "notes": [
            "About 90 seconds. Then questions.",
            "Three things to try this week. One: clone the repo, on the branch feat/auto-ontology; that's where the "
            "ontology and the eval live. Two: write down what one word means in your data, and change it by pull "
            "request, not in a prompt. Three: write the agreed answers first, then ask five questions, three runs "
            "each. Three needs no cluster, so start there on a smaller laptop. You'll learn more from the "
            "disagreements than from the scores.",
            "Thank you to PhysioNet for MIMIC-IV, to Rafi Al Attrach and his co-authors for m3, the tool my agents "
            "query it through, and to NVIDIA for Auto Ontology. The MIMIC-IV demo is open; full MIMIC-IV needs CITI "
            "training and a PhysioNet data use agreement. Either way, it's for learning, never for clinical "
            "decisions. Thank you.",
            "- If asked what running it takes: branch feat/auto-ontology, then make create, make ports, make "
            "ontology-seed. About an hour and a half the first time; a 16 GB laptop is the floor; an OpenAI key with "
            "billing set up, a free NVIDIA key, and an MCP client.",
            "- ontology.html in the repo root draws all 31 terms; it opens as a local file.",
            "- Clone command for the chat: git clone -b feat/auto-ontology "
            "https://github.com/papagala/mcp-clinical-platform.git",
            "- About minute 20. Stop here; the appendix is for questions.",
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
        "lead": "Wiring · identity · gate · refusal · Opus · how far off · method · data route · my\u00a0mistake",
        "notes": [
            "Only if asked. Don't present these in order; jump to the one the question needs.",
        ],
        "sources": [],
    },
    {
        "id": "a-wiring",
        "layout": "flow",
        "kicker": "Appendix · MCP, one plug standard for tools",
        "title": "One URL, four MCP servers, 30 tools",
        "input": ["Claude Code", "`.mcp.json`: one URL"],
        "verb": "agentgateway",
        "targets_heading": "Four servers",
        "targets": [
            "`kagent_` agents",
            "`m3_` MIMIC-IV demo",
            "`registry_` catalogue",
            "`ontology_` meaning",
        ],
        "output": ["tools", "30, raw SQL hidden"],
        "strip_label": "Built by others",
        "strip": ["m3, Al Attrach et al.", "Auto Ontology, NVIDIA", "kagent, agentgateway, agentregistry"],
        "factual": True,
        "notes": [
            "About 80 seconds.",
            "MCP, the Model Context Protocol, is a plug standard for AI tools: a server describes its tools, any MCP "
            "client can discover and call them, and nobody writes glue for each pair. Claude Code is my client, and "
            "its whole configuration is one URL in .mcp.json.",
            "Behind that URL, agentgateway federates four MCP servers into 30 tools: kagent 2, m3 5, registry 14, "
            "ontology 9; the prefix on each tool's name says who owns it. One tool is hidden on purpose: "
            "execute_mimic_query, raw SQL over patient records, so through the gateway the only way to it is an "
            "agent with a human gate.",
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
            "Logs name the agent, not you",
        ],
        "factual": True,
        "notes": [
            "About 45 seconds.",
            "An agent on a server can't open a browser to log in, so the easy fix is to paste in your own token. Then "
            "the agent is you, and the logs say you asked. Instead, make ontology-seed creates a read-only account "
            "just for agents and keeps its token in a Kubernetes Secret.",
            "Honest bit: it's one account, shared by both agents and the gateway, so the logs can't tell them apart "
            "yet.",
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
            "kagent's requireApproval pauses a named tool until someone clicks Approve. clinical-ops-agent can run "
            "SQL it wrote, so execute_mimic_query waits; medical-data-agent has no such tool, so it's ungated, by "
            "decision, not oversight.",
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
        "kicker": "Appendix · Opus 5.5 · full MIMIC-IV",
        "title": "The large model matched every time with the ontology",
        "title_lines": ["The large model matched", "every time with the ontology"],
        "columns": ["Opus", "Opus + ontology"],
        "rows": [
            ["Vague questions", "8 of 15", "15 of 15"],
            ["Clear questions", "72 of 72", "72 of 72"],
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
            "The cost: about 11 times slower, and about 40% more on Claude tokens. And Haiku cost $0.004 a run "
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
        "title": "Average distance from the agreed answer: 77% without the ontology, 0% with it",
        "title_lines": ["Average distance from the agreed answer:", "77% without the ontology, 0% with it"],
        "series": [["Opus run", "muted"], ["Opus + ontology run", "accent"]],
        "target": "agreed answer",
        "axis": "answer ÷ agreed answer",
        "scale": RATIO_SCALE,
        "rows": dot_rows(OPUS),
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Matching tells you whether an answer agreed. This tells you how far off it was. Each dot is one run, at "
            "its answer divided by the agreed answer; the numbers on the right are the runs that matched. The title "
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
        "title": "Average distance from the agreed answer: 107% without the ontology, 17% with it",
        "title_lines": ["Average distance from the agreed answer:", "107% without the ontology, 17% with it"],
        "series": [["Haiku run", "muted"], ["Haiku + ontology run", "accent"]],
        "target": "agreed answer",
        "axis": "answer ÷ agreed answer",
        "scale": RATIO_SCALE,
        "rows": dot_rows(HAIKU),
        "reveal": True,
        "factual": True,
        "notes": [
            "About a minute. The same runs as the hit grid, shown as how far off each one was.",
            "Each dot is one run. Its position is answer divided by agreed answer. Right is too big, left too small; "
            "half and double are the same distance. Runs that gave the same answer stack on top of each other.",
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
        "kicker": "Appendix · the method · full MIMIC-IV",
        "title": "To evaluate an agent, change one thing",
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
            "for simple counts, 1 or 2% for most others, a few tenths of a point for percentages. 29 questions: 12 "
            "on certified concepts, 6 traps the ontology doesn't define, 3 controls, 3 unanswerable, 5 vague.",
            "Clear versus vague, a real pair: vague is 'How many ICU readmissions are there?'; clear is 'How many ICU "
            "stays were followed by another ICU stay of the same patient that began within 48 hours of this stay's "
            "ICU discharge?'.",
            "One change: m3's six tools, raw SQL included, against the same six plus seven ontology lookup tools. "
            "Same model, same base prompt, same 30-turn budget. The confound: the ontology version's prompt adds a "
            "short three-sentence note that announces the tools, says they're reviewed and certified, names the five "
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
            "check_answerable, and in these runs it never carried a query result. The slides show aggregates only.",
        ],
        "sources": [MIMIC_FULL, EVAL, MIMIC, NVIDIA_AO],
    },
    {
        "id": "a-my-mistake",
        "layout": "process",
        "kicker": "Appendix · my mistake · full MIMIC-IV",
        "title": "The eval tested me too",
        "steps": [
            ["Certify", "blood-pressure drugs, on 100 patients"],
            ["Evaluate", "agent without ontology, full data"],
            ["Surprise", "agent found two codes I missed"],
            ["Fix", "one SQL line, one\u00a0commit"],
        ],
        "caption": "Certify on a sample. Validate on the full data.",
        "factual": True,
        "notes": [
            "About 50 seconds.",
            "My certified vasopressor definition, the drugs that push blood pressure up, listed the same five itemids "
            "as the widely copied mimic-code list. On full MIMIC-IV, the agent without the ontology also counted "
            "phenylephrine under two newer itemids, 229630 and 229632. It was right; I was wrong.",
            "I'd certified on the 100-patient demo, where those two have no rows. The fix was one changed line of "
            "SQL, commit 8b3bce6, and the demo count didn't change. Let the eval argue with you: it's the cheapest "
            "reviewer you'll ever have.",
            "- Say the two itemids aloud. People remember the speaker's own mistake.",
        ],
        "sources": [
            DEFS,
            EVAL,
            ["commit 8b3bce6", "https://github.com/papagala/mcp-clinical-platform/commit/8b3bce6"],
            ["github.com/MIT-LCP/mimic-code", "https://github.com/MIT-LCP/mimic-code"],
        ],
    },
]
