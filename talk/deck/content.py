"""The deck as data. tools/build_deck.py renders it; tools/check.py checks it. One file, one source of truth.

DECK holds deck-wide settings. Each slide: id, layout (picks the renderer), kicker, title, layout fields, notes
(speaker notes, plain paragraphs) and sources (label, target). A target is an https URL or a local path. Slides
that state a fact set factual=True and carry a source. Wrap code, commands and file names in `backticks`.

Layouts and their fields are in the slide-deck-builder skill's references/layouts.md. Live-only values stay as
{{PLACEHOLDER}} tokens until a rehearsal run fills them; the first slide's notes list every one.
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
CLONE = ["github.com/papagala/mcp-clinical-platform", "https://github.com/papagala/mcp-clinical-platform/tree/feat/auto-ontology"]
HACKATHON = [
    "solo.io: 2026 hackathon winners",
    "https://www.solo.io/blog/celebrating-the-winners-of-the-2026-hackathon-for-mcp-ai-agents",
]

DECK = {
    "title": "Build Agents You Can Check",  # browser tab title
    "lang": "en-GB",
    "max_slides": 16,  # check.py fails above this
    "max_words": 45,  # visible words per slide, title excluded
}

SLIDES = [
    {
        "id": "cold-open",
        "layout": "statement",
        "kicker": "One question · full MIMIC-IV, real hospital records",
        "title": "How many ICU readmissions are there?",
        "title_lines": ["How many ICU", "readmissions are there?"],
        "lead": "Same AI agent, same question: 6,942 on one run, 22,261 on the next. "
        "Our written definition says 3,633. Every query ran without an error. Which one is right?",
        "factual": True,
        "notes": [
            "About a minute and a quarter, with the hands. Minute 0.",
            "Don't explain yet. Read the three numbers and ask for hands: who'd put 22,261 in a report? 6,942? "
            "3,633?",
            "The first two came from the same AI agent, asked the same question on two different runs. Every query "
            "was valid SQL; none errored. The third is the definition I wrote down: back in the ICU within 48 hours "
            "of leaving it.",
            "The data is MIMIC-IV: real, de-identified records from a Boston hospital, free for research once you're "
            "credentialed. About 430,000 admissions in full; the open demo you'll see later is 100 patients.",
            "So which is right? It depends on what you meant, and that's the talk: how to build an agent, and how to "
            "check it answered the question you asked.",
            "- Hands first, explanation later. If someone says 'it depends on the definition', smile: they've just "
            "given my talk.",
            "- If asked where to check the eval numbers: they're aggregates from eval/results/, which stays on my "
            "laptop because it's built from credentialed rows. eval/README.md has the method and the commands to "
            "reproduce them with your own access.",
            "Live values on the slides come from the 2–3 December rehearsal and the eval report. The approval "
            "link's context id is new every run: copy it from the tool output, or run make approve.",
        ],
        "sources": [EVAL, MIMIC_FULL, DEFS, RESULTS],
    },
    {
        "id": "title",
        "layout": "title",
        "kicker": "Agentic AI · a worked example",
        "title": "Build Agents You Can Check",
        "title_lines": ["Build Agents", "You Can Check"],
        "subtitle": "Tools, meaning, guardrails and evaluation, on real clinical data",
        "chain": ["tools", "meaning", "guardrails", "eval"],
        "byline": "Oswaldo Gómez · 5 December 2026",
        "notes": [
            "About 45 seconds. By minute 2.",
            "I'm Oswaldo, a physicist from UNAM in Mexico City turned lead architect; physics left me one habit: a "
            "wrong unit bothers me more than a wrong model.",
            "Everything here is in one public repo you can run yourself. An earlier version was runner-up in the "
            "Building Cool Agents track of Solo.io's 2026 Hackathon for MCP & AI Agents; this version is what "
            "happened when I checked its numbers.",
            "Five ideas: what an agent is, then the four on screen, with a live demo in the middle and three things "
            "to try before next Saturday.",
            "- Say runner-up, Building Cool Agents track. Never winner.",
        ],
        "sources": [],
    },
    {
        "id": "loop",
        "layout": "process",
        "kicker": "Idea 1 · the agent",
        "title": "An agent is a model in a loop with tools",
        "steps": [
            ["Instructions", "goal and rules"],
            ["Model", "picks the next step"],
            ["Tool", "a query, an API call"],
            ["Result", "back to Model, until done"],
        ],
        "caption": "Unlike a chatbot, it acts. Here, it's one YAML file: instructions, model, tools.",
        "factual": True,
        "notes": [
            "About 70 seconds.",
            "Strip away the hype and an agent is small. A model, the large language model, gets instructions: a goal "
            "and some rules. It picks a next step, and if that step needs the outside world, it calls a tool, a "
            "function someone exposed: run a query, call an API. The result goes back in and the model decides "
            "again, until it's done or out of budget.",
            "Anthropic's engineers put it in one line: agents are typically just LLMs using tools based on "
            "environmental feedback in a loop. So when one goes wrong, look at the instructions, the tools, or what "
            "came back.",
            "That's the difference from a chatbot. It isn't intelligence. It's whether anything happens when the "
            "model finishes thinking. And in this repo an agent is one YAML file: instructions, which model, a list "
            "of tools. You'll meet two live.",
            "- Trace the loop with your hand: model, tool, result, back to the model.",
        ],
        "sources": [
            ANTHROPIC,
            ["medical-data-agent.yaml", REPO + "deploy/kagent-resources/medical-data-agent.yaml"],
        ],
    },
    {
        "id": "mcp",
        "layout": "flow",
        "kicker": "Idea 2 · MCP, Model Context Protocol",
        "title": "Tools arrive over MCP: configuration, not engineering",
        "title_lines": ["Tools arrive over MCP:", "configuration, not engineering"],
        "input": ["Claude Code", "`.mcp.json`: one URL"],
        "verb": "agentgateway",
        "targets_heading": "Four servers",
        "targets": [
            "kagent_ agents",
            "m3_ MIMIC-IV demo",
            "registry_ catalogue",
            "ontology_ meaning",
        ],
        "output": ["tools", "30, raw SQL hidden"],
        "strip_label": "Built by others",
        "strip": ["m3, Al Attrach et al.", "Auto Ontology, NVIDIA", "kagent, agentgateway, agentregistry"],
        "factual": True,
        "notes": [
            "About 85 seconds.",
            "Where do the tools come from? Over MCP, the Model Context Protocol: a plug standard. A server describes "
            "its tools, any MCP client can discover and call them, and nobody writes glue for each pair. Claude Code "
            "is my client, and its whole configuration is one URL in .mcp.json.",
            "Behind that URL, agentgateway federates four MCP servers into 30 tools: kagent 2, m3 5, registry 14, "
            "ontology 9; the prefix says who owns each. kagent runs agents inside Kubernetes, software that runs "
            "programs on a cluster of machines, here a small one on my laptop. This m3 serves the 100-patient demo. "
            "One tool is hidden on purpose: execute_mimic_query, raw SQL over patient records, so through the "
            "gateway the only way to it is an agent with a human gate.",
            "Steal like an artist. m3 is the work of Rafi Al Attrach and his co-authors; I'm a contributor, not its "
            "author. The meaning layer is NVIDIA's; kagent, agentgateway and agentregistry are other people's too. "
            "Connecting each was configuration, not engineering. Before you write a tool, look for the one someone "
            "already built.",
            "- If asked about the newest MCP revision, 2026-07-28: none of these four servers speak it yet.",
            "- Hackathon credit, if asked: runner-up, Building Cool Agents track, Solo.io, May 2026.",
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
        "id": "meaning",
        "layout": "table",
        "kicker": "Idea 3 · meaning · demo, 100 patients",
        "title": "A query can run cleanly and still mean the wrong thing",
        "title_lines": ["A query can run cleanly", "and still mean the wrong thing"],
        "columns": ["By label: LIKE '%lactate%'", "By test ID: 50813, 52442, 53154"],
        "rows": [
            ["Rows", "1,437", "758"],
            ["Average", "356.4, mixed units", "2.41 mmol/L"],
            ["Also matched", "LDH, a different test: 679 rows, IU/L", "nothing else"],
        ],
        "accent_last": True,
        "factual": True,
        "notes": [
            "About a minute.",
            "Here's a reasonable-looking query on the demo: average every lab test whose label contains 'lactate', a "
            "blood marker of tissues short of oxygen, in mmol/L. But lactate dehydrogenase, LDH, a different test, "
            "rides along: three LDH tests, 679 rows, in IU/L, all above 2. The average jumps from 2.41 to 356.4, "
            "mixing two units.",
            "The right way is by itemid, the number MIMIC gives one lab test: 50813, 52442 and 53154 are blood "
            "lactate. Nothing hallucinated, nothing errored. The label just matched more than we meant.",
            "To be fair to the models: this is the query a careful person writes on an unfamiliar schema. Strong "
            "models usually dodge it. The small model in my cluster, gpt-4.1-mini, did write it in rehearsal, and "
            "we'll come back to that in the demo.",
            "- MIMIC-IV demo data: for learning, never for clinical decisions.",
            "- If there's time: lactate isn't special. Back in the ICU within 48 hours: 8 stays; within 30 days: 21. "
            "Died in hospital: 15; has a death date: 31.",
        ],
        "sources": [MIMIC, DEFS],
    },
    {
        "id": "ontology",
        "layout": "process",
        "kicker": "Idea 3 · ontology: a dictionary with SQL",
        "title": "A machine drafts the meaning. People certify it.",
        "title_lines": ["A machine drafts the meaning.", "People certify it."],
        "steps": [
            ["Draft", "31 terms from 31 tables"],
            ["Review", "one YAML file; so far, me"],
            ["Certify", "5 terms, 8 SQL definitions"],
            ["Sign", "a clinician: not yet"],
        ],
        "caption": "Change clinical meaning with a pull request, not in a prompt.",
        "factual": True,
        "notes": [
            "About 75 seconds.",
            "So where does meaning live? In an ontology: a dictionary of what the words mean in this data, each with "
            "the SQL that computes it. Writing one is tedious, so a machine drafts it. NVIDIA Auto Ontology, open "
            "source, read the same SQLite file m3 serves and drafted 31 terms from 31 tables on its own, in about 45 "
            "minutes. In NVIDIA's words, the Auto in the name covers the first draft.",
            "Then people do the part a machine shouldn't: say what lactate, readmission and patient mean here. "
            "That's one YAML file, and so far the reviewer is me: five terms, eight SQL definitions, each run "
            "against the data before it was committed. make ontology-seed marks them certified. The other 26 drafts "
            "stay drafts: searchable, but nobody has checked them.",
            "And I'm not a clinician; nobody clinical has signed these yet. A pull request is where they would. "
            "Change clinical meaning with a pull request, not in a prompt.",
            "- Certification in Auto Ontology is a flag on a term, not a review workflow. The review is the pull "
            "request.",
        ],
        "sources": [NVIDIA_AO, DEFS, ["ontology-seed.py", REPO + "deploy/ontology-seed.py"]],
    },
    {
        "id": "guardrails",
        "layout": "versus",
        "kicker": "Idea 4 · guardrails",
        "title": "Agents get an identity of their own, and a human gate",
        "title_lines": ["Agents get an identity of their own,", "and a human gate"],
        "left": ["Agent identity", ["A read-only login for agents", "Never your personal token", "Logs name it, not you"]],
        "right": [
            "Human gate",
            ["Pauses chosen tools", "`execute_mimic_query` waits for a click", "You judge safe, not correct"],
        ],
        "link": "two guardrails",
        "note": "Field note: approved SQL still failed",
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "Two guardrails, both boring on purpose. First, identity. NVIDIA's MCP server makes each person sign in, "
            "because a shared token would make every caller act as its owner, and nothing in the protocol would show "
            "it. An agent on a server can't open a browser to log in, so the easy fix is to paste in your own token. "
            "Then the agent is you, and the logs say you asked. Instead, make ontology-seed creates a read-only "
            "account just for agents and keeps its token in a Kubernetes Secret, a locked box the cluster hands to "
            "the server.",
            "Honest bit: it's one account. Both agents, and Claude Code through the gateway, share it, so the logs "
            "can't tell them apart. One account per agent is the next step.",
            "Second, a human gate. kagent's requireApproval pauses a named tool until someone clicks Approve. It "
            "works per tool: clinical-ops-agent can run SQL it wrote, so execute_mimic_query waits; "
            "medical-data-agent has no such tool, so it's ungated, by decision, not oversight.",
            "The approver can judge whether SQL is safe to run, not whether it's right. My field note from August: I "
            "approved a query and it still failed, on a syntax error.",
            "- About minute 8. Switch to Claude Code before advancing.",
        ],
        "sources": [
            ["clinical-ops-agent.yaml", REPO + "deploy/kagent-resources/clinical-ops-agent.yaml"],
            ["agent_identity.py", REPO + "deploy/auto-ontology/ontology-mcp/agent_identity.py"],
            ["ontology-seed.py", REPO + "deploy/ontology-seed.py"],
            ["Auto Ontology docs/mcp.md", "https://github.com/NVIDIA/auto-ontology/blob/main/docs/mcp.md"],
            ["commit 0934955", "https://github.com/papagala/mcp-clinical-platform/commit/0934955"],
        ],
    },
    {
        "id": "demo-trap",
        "layout": "table",
        "kicker": "Live · the trap · demo, 100 patients",
        "title": "One question hid two choices: what to count, which labels",
        "title_lines": ["One question hid two choices:", "what to count, which labels"],
        "columns": ["m3_get_race_distribution", "patient_race_group, certified"],
        "rows": [
            ["Counts", "admissions", "patients, latest admission"],
            ["Groups", "BLACK/AFRICAN AMERICAN only", "all labels starting BLACK"],
            ["Black", "17.5%: 48 of 275", "10%: 10 of 100"],
        ],
        "accent_last": True,
        "factual": True,
        "notes": [
            "About three minutes, live.",
            "Reach first: type /mcp in Claude Code. One endpoint, 30 tools, four prefixes. This is the cluster's m3, "
            "on the 100-patient demo.",
            "Ask what share of patients are Black, and name the tool: m3_get_race_distribution. It's curated, a "
            "ready-made tool with fixed SQL, and it says 17.5%. Not wrong, just a different question. Change one "
            "thing at a time. The labels first: it counts only BLACK/AFRICAN AMERICAN; every label starting BLACK "
            "gives 18.5%, 51 of 275. Then the unit: those are admissions. One row per patient, latest admission: 10 "
            "of 100, 10%.",
            "search_terms('Patient') finds the certified Patient term and its patient_race_group definition (search matches "
            "names, so 'race' alone finds nothing). ask_question returned 10%, 10 of 100 patients, in 26 seconds at "
            "rehearsal, and showed its SQL: the certified definition, reused. 356 you'd catch. 17.5% you wouldn't.",
            "- Cluster server only, never m3-full, or the gate never fires later.",
            "- Backup if race misbehaves: the lactate question, 356.4 against 2.41.",
        ],
        "sources": [MIMIC, DEFS],
    },
    {
        "id": "demo-agents",
        "layout": "table",
        "kicker": "Live · two agents · demo, 100 patients",
        "title": "Reuse certified meaning; gate the agent's own SQL",
        "title_lines": ["Reuse certified meaning;", "gate the agent's own SQL"],
        "columns": ["medical-data-agent", "clinical-ops-agent"],
        "rows": [
            ["Asked", "average blood lactate", "first-day lactate > 2: died in hospital?"],
            ["Writes SQL", "ask_question, unreviewed", "the agent, reusing certified SQL"],
            ["Gate", "ungated, by design", "`execute_mimic_query` waits"],
            ["Expect", "2.41 mmol/L", "10 of 42 stays"],
        ],
        "factual": True,
        "notes": [
            "About four and a half minutes, live.",
            "Now two agents running in kagent, on the small cluster on my laptop, both on gpt-4.1-mini, called "
            "through the gateway with kagent_invoke_agent. Ask medical-data-agent for the average blood lactate. It "
            "finds the certified blood_lactate_mmol_l, and ask_question, Auto Ontology's own model, writes SQL from "
            "that definition and shows it. Nobody reviews that SQL, which is why the definition underneath had to "
            "be. At rehearsal it answered 2.41 mmol/L, named blood_lactate_mmol_l, and showed the SQL.",
            "Then clinical-ops-agent: of ICU stays with a first-day lactate above 2, how many died in hospital? The "
            "curated tools can't join that, so it's told to reuse the certified hyperlactatemia_day1 and "
            "in_hospital_mortality SQL, name the join as new, and call execute_mimic_query. Blocked. Open the link, "
            "read the SQL, approve. At rehearsal it called check_answerable, read four certified definitions, and "
            "its pending SQL reused first_day_max_lactate word for word; only the join to admissions was new. "
            "Approved, that query returns 10, of 42 stays.",
            "Two things it taught me while rehearsing. With a name-search tool available, the small model searched "
            "'lactate', found nothing, and wrote LIKE '%lactate%', the slide-5 trap; I took the tool away rather "
            "than hoping the prompt would be obeyed. And when the lookup failed under load, it guessed a join on "
            "hadm_id. Both times the gate held the query for a human, which is the point of the gate.",
            "Reuse certified meaning; gate the SQL the agent writes itself. The gate is per tool: every query the "
            "agent writes waits for a person, and certified meaning is what makes that query quick to review.",
            "- Print the approval link in full: "
            "http://localhost:8090/agents/kagent/clinical-ops-agent/chat/<context_id>. A path segment, not "
            "?session=. make approve opens it too.",
            "- If it wrote more than the join, say so: that's exactly what you're approving. If the live number "
            "isn't 10 of 42, that difference is what the approver is there to read.",
            "- Checkpoint: if clinical-ops-agent hasn't blocked by minute 15, stop. Read this slide's Expect row and "
            "move on.",
            "- Back on the slides by minute 16. Back after minute 18? Skip eval-me and say its lesson in one line on "
            "the last slide: certify on a sample, validate on the full data.",
        ],
        "sources": [
            MIMIC,
            ["medical-data-agent.yaml", REPO + "deploy/kagent-resources/medical-data-agent.yaml"],
            ["clinical-ops-agent.yaml", REPO + "deploy/kagent-resources/clinical-ops-agent.yaml"],
            DEFS,
        ],
    },
    {
        "id": "demo-refusal",
        "layout": "question",
        "kicker": "The refusal · demo data",
        "title": "Sometimes the right answer is “this data can't say”",
        "title_lines": ["Sometimes the right answer is", "“this data can't say”"],
        "question": "What ED triage acuity (ESI) did these patients arrive with?",
        "chain": ["question", "check_answerable", "decline"],
        "line": "ESI is the nurse's 1–5 triage score. No triage data here, so the agent says so.",
        "small": "Rehearsal: coverage 0.5: patients yes, triage no",
        "factual": True,
        "notes": [
            "About 30 seconds. Slide only: don't run it live.",
            "A grounded agent should also know where the ground ends. ESI is the score a triage nurse gives on "
            "arrival, and this dataset has no triage records. In rehearsal, ontology_check_answerable came back "
            "with coverage 0.5: it matched 'patients' and nothing for 'triage acuity', so the agent says so instead "
            "of inventing an answer. Honest detail: that score counts column mappings only, so treat it as a hint.",
            "In the eval, on full MIMIC-IV, both models declined all three unanswerable questions every run. Strong "
            "models already say 'I can't' here. Test it anyway, which is the next idea.",
        ],
        "sources": [MIMIC, QUESTIONS],
    },
    {
        "id": "eval-method",
        "layout": "process",
        "kicker": "Idea 5 · evaluation",
        "title": "To evaluate an agent, change one thing",
        "steps": [
            ["Gold answers", "an answer key, checked\u00a0by\u00a0code"],
            ["Change one thing", "with vs without ontology\u00a0tools"],
            ["Three runs each", "same answer every time?"],
            ["Count the cost", "dollars, tokens, tool calls"],
        ],
        "caption": "Caveat: the ontology version's prompt gets a note too.",
        "factual": True,
        "notes": [
            "About two minutes.",
            "This is the part I most want you to take home. A demo that works once proves nothing. The agent here is "
            "Claude Code, run from a script, one question at a time, on full MIMIC-IV, not the demo agents.",
            "Start with the answer key: a gold answer per question, computed by me with SQL before scoring, and "
            "corrected once, when an agent proved me wrong; more on that at the end of the results. Each run ends "
            "with one line of JSON, the number or answerable: false, and run_eval.py checks it within a tolerance: "
            "exact for simple counts, 1 or 2% for most others, a few tenths of a point for percentages. 29 "
            "questions, five of them asked the way a clinician would, with the definition left open.",
            "Then change one thing: m3's six tools, raw SQL included, against the same six plus seven ontology "
            "meaning tools. Same model, same base prompt, same 30-turn budget. I'm a physicist; an experiment "
            "changes one thing. Three runs each, because an agent that gives two answers to one question is telling "
            "you something. And count the cost.",
            "Admit your confound: the ontology version's prompt adds a short note. It announces the tools, says "
            "their definitions were reviewed and certified, says they were built on a 100-patient sample with SQLite "
            "SQL to adapt, and says how search_terms and check_answerable search, and to look words up first. Its "
            "search example even names the five certified terms. Any lift belongs to the tools and the note "
            "together.",
            "The database ran on my laptop; the model is hosted, so query results went to Claude, through my Claude "
            "Code route, which I confirmed is approved under my PhysioNet data use agreement. Check yours before you "
            "do this. The ontology was compiled and certified on the open demo, so Auto Ontology never profiled or "
            "stored credentialed data. What did reach NVIDIA's models was the agent's own question text, through "
            "check_answerable, and in these runs it never carried a query result.",
            "- Say 'version', not 'arm'.",
        ],
        "sources": [EVAL, QUESTIONS, ["run_eval.py", REPO + "eval/run_eval.py"], MIMIC_FULL],
    },
    {
        "id": "eval-found",
        "layout": "claims",
        "kicker": "Results · full MIMIC-IV",
        "title": "The traps didn't trip it up. Vague questions did.",
        "title_lines": ["The traps didn't trip it up.", "Vague questions did."],
        "claims": [
            ["No ontology, 24 clear: Opus 72/72, Haiku 71/72", "Haiku 35× cheaper"],
            [
                "5 vague: Opus 8/15, Haiku 6/15 matched ours",
                "Later\u00a0stay\u00a022,261; same\u00a0admission\u00a06,942; 48\u00a0h:\u00a03,633",
            ],
            ["Same question, three runs: two answers", "Opus, no ontology"],
        ],
        "factual": True,
        "notes": [
            "About two minutes.",
            "First surprise: without the ontology, on the 24 clear questions, traps included, the agent was already "
            "near perfect. Opus 5.5, the large model, got 72 of 72 runs, 24 questions times three; Haiku 5.5, the "
            "small one, 71, once counting the mixed MICU/SICU unit as MICU. A frontier model already knows MIMIC: "
            "its schema, documentation and mimic-code, the community's shared SQL, are public. Measure before you "
            "build; I'd have bet on a big lift there, and lost. And Haiku cost $0.004 a run against Opus's $0.14, "
            "about 35 times cheaper. Try the small model first.",
            "Where it broke was the vague questions, asked the way a clinician would. The agents matched our house "
            "definition 8 of 15 times for Opus, 6 of 15 for Haiku, and changed answers between runs. That's the "
            "opening question: Opus said 6,942 once, later stays in the same admission, and 22,261 twice, any later "
            "ICU stay. Ours, back within 48 hours, is 3,633. None of that SQL is wrong. The question was open.",
            "So the open question is: does written-down meaning fix that? Next slide.",
            "- Say 'matched our definition', never 'accuracy', for the vague five. Gold there is a house choice, not "
            "the truth.",
            "- Where to check: these are aggregates from eval/results/report.md, kept on my laptop because it's "
            "built from credentialed data; eval/README.md has the method.",
            "- About minute 20.",
        ],
        "sources": [EVAL, MIMIC_FULL, NVIDIA_AO, RESULTS],
    },
    {
        "id": "eval-ontology",
        "layout": "table",
        "kicker": "Results · with the ontology · full MIMIC-IV",
        "title": "Meaning helped where the question was open. It cost time.",
        "title_lines": ["Meaning helped where the question was open.", "It cost time."],
        "columns": ["Without ontology", "With ontology"],
        "rows": [
            ["Clear questions, Opus", "72/72", "72/72"],
            ["Vague, matched ours: Opus", "8/15", "15/15"],
            ["Vague, matched ours: Haiku", "6/15", "11/15"],
            ["Seconds per run, Opus", "18", "196"],
        ],
        "accent_last": True,
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "Same agent, same questions, plus the ontology's lookup tools. On the clear questions: nothing to add, "
            "both versions at the ceiling. On the vague ones, the agent went and found our definition: Opus matched "
            "it 15 of 15 times instead of 8, and gave the same answer on every run of every question, 29 of 29 "
            "instead of 26. Haiku went from 6 to 11 of 15, but it was a little less consistent, not more.",
            "Read that carefully. Gold on the vague five is our own house definition, so this measures that agents "
            "used the meaning we wrote down, not that the meaning is true. That is exactly what a governed "
            "definition is for: everyone gets the same number for the same words.",
            "And it isn't free. One of the seven tools, check_answerable, calls NVIDIA's hosted models: tens of "
            "seconds a call, minutes when calls queue. The other six are plain database reads. So an Opus run took "
            "about 196 seconds instead of 18, about 11 times slower, Haiku about 14 times, and Opus spent about 40% "
            "more on Claude tokens.",
            "NVIDIA's own test reads: judge an ontology by the lift it gives agent answers over the same agent "
            "without it: higher accuracy, with fewer tool calls and tokens. Here the accuracy half held, on the vague "
            "questions. The efficiency half didn't: more tool calls, more tokens, slower runs.",
            "Small sample, too: 15 runs per cell on the vague questions, and the ontology version's prompt had a "
            "short note the other didn't. Report all of that; that's what makes a result believable.",
            "- Say 'matched our definition', never 'accuracy', for the vague rows.",
            "- If asked for overall numbers: Opus 92% to 100%, Haiku 88.5% to 95.4%, all 29 questions, three runs "
            "each.",
        ],
        "sources": [EVAL, RESULTS, MIMIC_FULL, NVIDIA_AO],
    },
    {
        "id": "eval-howfar",
        "layout": "table",
        "kicker": "How far off · Opus 5.5 · full MIMIC-IV",
        "title": "Without it, the worst answer was six times too big",
        "title_lines": ["Without it, the worst answer", "was six times too big"],
        "columns": ["Without ontology", "With ontology"],
        "rows": [
            ["ICU readmissions", "6,942 or 22,261", "3,633, every run"],
            ["Mortality, high lactate", "18.1% to 21.9%", "20.4%, every run"],
            ["Patients on pressors", "19,582 or 20,385", "20,385, every run"],
            ["Average miss", "77%", "0%"],
        ],
        "accent_last": True,
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "Accuracy tells you whether an answer matched. This tells you how wrong the misses were, measured as "
            "the distance from our agreed number. Same question, three runs each, the vague five.",
            "Without the ontology, the agreed number for ICU readmissions is 3,633 and the agent said 22,261: six "
            "times too big, from SQL that ran without an error. Most misses were small, though: the typical one "
            "was about 1.4% off. Those are the dangerous ones, because nobody questions a number that looks "
            "right. With the ontology, every one of Opus's 15 answers was within 1% of the agreed number.",
            "Haiku, to be fair: average miss 107% without, 17% with, because one run still kept an impossible lab "
            "value and doubled the average lactate. Better, not perfect. And 'agreed' means our certified "
            "definition, not medical truth.",
            "- The eval prints this table: eval/run_eval.py report, section 'How far off'.",
        ],
        "sources": [EVAL, RESULTS, MIMIC_FULL],
    },
    {
        "id": "eval-me",
        "layout": "process",
        "kicker": "Results · my mistake",
        "title": "The eval tested me too",
        "steps": [
            ["Certify", "blood-pressure drugs, on\u00a0100\u00a0patients"],
            ["Evaluate", "agent without ontology, full\u00a0data"],
            ["Surprise", "agent found two codes\u00a0I\u00a0missed"],
            ["Fix", "one SQL line, one commit"],
        ],
        "caption": "Certify on a sample. Validate on the full data.",
        "factual": True,
        "notes": [
            "About 50 seconds.",
            "The eval tested me too. My certified vasopressor definition, the drugs that push blood pressure up, "
            "listed the same five itemids as the widely copied mimic-code list. On full MIMIC-IV, the agent without "
            "the ontology also counted phenylephrine under two newer itemids, 229630 and 229632. It was right; I was "
            "wrong.",
            "I'd certified on the 100-patient demo, where those two have no rows. The fix was one changed line of "
            "SQL, commit 8b3bce6, and the demo count stayed at 52.",
            "Certify on a sample, validate on the full data. Let the eval argue with you: it's the cheapest reviewer "
            "you'll ever have.",
            "- Say the two itemids aloud. Slow down here; people remember the speaker's own mistake.",
        ],
        "sources": [
            DEFS,
            EVAL,
            ["commit 8b3bce6", "https://github.com/papagala/mcp-clinical-platform/commit/8b3bce6"],
            ["github.com/MIT-LCP/mimic-code", "https://github.com/MIT-LCP/mimic-code"],
        ],
    },
    {
        "id": "this-week",
        "layout": "claims",
        "kicker": "Your turn",
        "title": "Three things to try this week",
        "claims": [
            ["Run it: `make create`, `make ports`, `make ontology-seed`", "Then edit one agent's YAML"],
            ["Write one definition; change it by pull request", "Not in a prompt"],
            ["Five questions, gold answers, three runs each", "Measure before you build"],
        ],
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "Five ideas in one breath. An agent is a model in a loop with tools. Tools come over MCP, and using "
            "someone else's is configuration. A query can run cleanly and mean the wrong thing, so write the meaning "
            "down: a machine drafts, people certify. Give agents their own identity and gate what matters. And "
            "evaluate: gold answers, change one thing, three runs.",
            "So, this week. One: clone the repo on the feat/auto-ontology branch, run make create, make ports and "
            "make ontology-seed, then edit one agent's YAML and watch what changes. I tested it with 8 CPUs and 14 "
            "GB for Docker or podman, so a 16 GB laptop is the floor, with little to spare. You need an OpenAI key "
            "with billing set up, a free NVIDIA one, and an MCP client: Claude Code needs a paid Claude plan or API "
            "credits, but any MCP client can use the same URL, VS Code with Copilot for one. Budget about an hour "
            "and a half the first time: about 40 minutes for make create on a fresh machine, then about 45 more "
            "while make ontology-seed drafts the ontology. Two: write down one definition and change it by pull "
            "request. Three: five questions, gold answers, three runs each. Three needs no cluster, so start there "
            "on a smaller laptop. You'll learn more from the disagreements than from the scores.",
            "The MIMIC-IV demo is open; full MIMIC-IV needs CITI training and a PhysioNet data use agreement. Either "
            "way, it's for learning, never for clinical decisions. Thank you.",
            "- Clone command for the chat: git clone -b feat/auto-ontology "
            "https://github.com/papagala/mcp-clinical-platform.git",
            "- About minute 23. Stop there and take questions.",
        ],
        "sources": [CLONE, MIMIC, MIMIC_FULL, ["README: requirements", REPO + "README.md"]],
    },
]
