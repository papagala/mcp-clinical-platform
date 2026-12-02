"""The deck as data. tools/build_deck.py renders it; tools/check.py checks it; tools/build_gslides.py publishes it.

DECK holds deck-wide settings. Each slide: id, layout (picks the renderer), kicker, title, layout fields, notes
(speaker notes, plain paragraphs) and sources (label, target). A target is an https URL or a local path. Slides
that state a fact set factual=True and carry a source. Wrap code, commands and file names in `backticks`.

Layouts and their fields are in the slide-deck-builder skill's references/layouts.md. Live-only values stay as
{{PLACEHOLDER}} tokens until a rehearsal run fills them; the first slide's notes list every one.
"""

REPO = "https://github.com/papagala/mcp-clinical-platform/blob/feat/auto-ontology/"

MIMIC = ["MIMIC-IV demo v2.2", "https://physionet.org/content/mimic-iv-demo/2.2/"]
DEFS = ["clinical-definitions.yaml", REPO + "ontology/clinical-definitions.yaml"]
NVIDIA_AO = ["github.com/NVIDIA/auto-ontology", "https://github.com/NVIDIA/auto-ontology"]
HACKATHON = [
    "solo.io: 2026 hackathon winners",
    "https://www.solo.io/blog/celebrating-the-winners-of-the-2026-hackathon-for-mcp-ai-agents",
]

DECK = {
    "title": "Careful Agent, Wrong Number",  # browser tab and Google Slides file name
    "lang": "en-GB",
    "max_slides": 13,  # check.py fails above this
    "max_words": 45,  # visible words per slide, title excluded
}

SLIDES = [
    {
        "id": "cold-open",
        "layout": "statement",
        "kicker": "One SQLite file",
        "title": "Average blood lactate: 2.41, or 356.4?",
        "title_lines": ["Average blood lactate:", "2.41, or 356.4?"],
        "lead": "Two queries over one SQLite file: the MIMIC-IV demo this platform serves, 100 patients. "
        "One number is wrong. Which would your agent return?",
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "Don't explain yet. Read both numbers and ask for hands: who trusts 2.41, who trusts 356.4? "
            "Same file, same SQLite engine, same question.",
            "Both queries are short, readable and careful-looking, and neither of them errors. One is two orders of "
            "magnitude off, and nothing in the stack says which.",
            "The rest of the talk answers one question: how does a careful agent get that wrong, and what fixes it?",
            "- Hands first, explanation later. If someone calls out LDH, smile and say: hold that thought.",
            "LIVE PLACEHOLDERS: {{TERMS_DRAFTED}}, {{COMPILE_MINUTES}}, {{GATEWAY_TOOL_COUNT}}, {{ASK_RACE_RESULT}}, "
            "{{ANSWERABLE_COVERAGE}}, {{MEDICAL_AGENT_ANSWER}}, {{OPS_RESULT}}, {{CONTEXT_ID}}. Fill them from one "
            "rehearsal run: make ports, make ontology-seed, make status, then the demo end to end.",
        ],
        "sources": [MIMIC, DEFS],
    },
    {
        "id": "title",
        "layout": "title",
        "kicker": "MCP · clinical data",
        "title": "Careful Agent, Wrong Number",
        "title_lines": ["Careful Agent,", "Wrong Number"],
        "subtitle": "Access is not understanding: where clinical meaning lives on an MCP platform",
        "chain": ["access", "meaning", "gate"],
        "byline": "Oswaldo Gómez · 5 December 2026",
        "notes": [
            "About a minute.",
            "I'm Oswaldo: lead architect, and a physicist by training, from UNAM. A wrong unit bothers me more than "
            "a wrong model.",
            "Last time this repo was three layers: MCP, kagent, Agent Substrate. That platform was runner-up in the "
            "Building Cool Agents track of Solo.io's 2026 Hackathon for MCP & AI Agents. This talk is what happened "
            "when I stopped trusting its numbers and checked them against the data.",
            "The chain on screen is the whole talk: access, which we had; meaning, which we didn't; and the gate, "
            "which turned out to check something else.",
            "- Say runner-up, Building Cool Agents track. Never winner. Source: solo.io blog, 6 May 2026, on the "
            "federation slide.",
        ],
        "sources": [],
    },
    {
        "id": "reveal",
        "layout": "table",
        "kicker": "The reveal",
        "title": "Nobody hallucinated. The label matched LDH.",
        "columns": ["By label: LIKE '%lactate%'", "By itemid: 50813, 52442, 53154"],
        "rows": [
            ["Rows", "1,437", "758"],
            ["Above 2", "994", "315"],
            ["Average", "356.4", "2.41 mmol/L"],
            ["Also matched", "LDH: 663 rows, in IU/L", "nothing else"],
        ],
        "accent_last": True,
        "factual": True,
        "notes": [
            "About two minutes.",
            "Search lab labels for lactate and lactate dehydrogenase rides along. LDH is a different test, reported "
            "in IU/L: 663 rows, and every one reads above 2. That's 1,437 rows instead of 758, and the average goes "
            "from 2.41 to 356.4.",
            "Nobody hallucinated. Searching labels is what a careful analyst does with an unfamiliar schema. I'm not "
            "claiming every model writes this query every time; I'm claiming it's the reasonable query, and nothing "
            "downstream catches it.",
            "And yes, 356 is obviously wrong, and some of you spotted it. The dangerous ones are the plausible ones; "
            "I'm saving one of those for the demo. The difference isn't intelligence. It's whether anyone wrote "
            "down that lactate means three itemids.",
            "- MIMIC-IV demo data: exploration only, never clinical decisions.",
        ],
        "sources": [MIMIC, DEFS],
    },
    {
        "id": "pattern",
        "layout": "claims",
        "kicker": "The pattern",
        "title": "Every clinical word hides a definition",
        "claims": [
            ["Readmitted in 48 h: 8. In 30 days: 21.", "Windows are choices"],
            ["Died in hospital: 15. Have a death date: 31.", "Two columns, two questions"],
            ["`los`: 3.68 days. `outtime - intime`: 0.014.", "SQLite subtracts strings, silently"],
        ],
        "factual": True,
        "notes": [
            "About two minutes.",
            "Lactate isn't special. Readmission: 8 ICU stays are followed by another within 48 hours, 9 within 72, "
            "21 within 30 days. The window is a definition, not a fact.",
            "Mortality: hospital_expire_flag says 15 of 275 admissions ended in death; dod gives 31 patients, "
            "because it counts deaths after discharge. Two questions, one word. Length of stay: los gives a mean of "
            "3.68 days; outtime minus intime in SQLite subtracts strings and returns 0.014, with no error.",
            "There's one more trap, and it's the plausible kind. I'm saving it for the demo.",
            "- Don't mention race here. It's the live reveal.",
        ],
        "sources": [MIMIC, DEFS],
    },
    {
        "id": "gate-limit",
        "layout": "versus",
        "kicker": "Last talk's gate",
        "title": "The gate checks the SQL is safe, not that it's right",
        "left": ["The gate can check", ["Who wrote the query", "Is it safe to run?", "Did a human approve?"]],
        "right": ["It can't check", ["Is “lactate” lactate?", "Patients or admissions?", "Which window?"]],
        "link": "one approval",
        "note": "Field note: the approval bought a syntax error",
        "factual": True,
        "notes": [
            "About two minutes.",
            "Last time the payoff was the gate: clinical-ops-agent writes raw SQL, execute_mimic_query blocks, and "
            "a human approves in the kagent UI. I still stand by it. Running ungated is a decision, not an oversight.",
            "But the approver sees a block of SQL. They can judge whether it's dangerous, not whether LIKE "
            "'%lactate%' means lactate; nobody at an approval prompt can see that itemid 50954 is LDH. My own field "
            "note from August: the operator's approval bought a syntax error. The agent used a function SQLite "
            "doesn't have and guessed a column name, and the query failed after the human said yes.",
            "That was the lucky failure, because it was loud. The wrong answer runs. A careful agent plus a careful "
            "gate still ships 356.4, so something has to hold the meaning before anyone writes SQL.",
        ],
        "sources": [
            ["commit 0934955", "https://github.com/papagala/mcp-clinical-platform/commit/0934955"],
            ["clinical-ops-agent.yaml", REPO + "deploy/kagent-resources/clinical-ops-agent.yaml"],
        ],
    },
    {
        "id": "context",
        "layout": "claims",
        "kicker": "The critic",
        "title": "The bottleneck is context, not the model",
        "claims": [
            ["BEAVER agent: 10.8% → 30.1%", "GPT-5.2, then oracle schema-linking + hints"],
            ["Enterprise SQL: 16% → 54% over a knowledge graph", "GPT-4, zero-shot"],
            [
                "“With one well-modeled source and a fixed set of questions, direct SQL may be enough.”",
                "NVIDIA's caveat",
            ],
        ],
        "factual": True,
        "notes": [
            "About two minutes.",
            "The obvious objection: wait for a better model. On BEAVER's real warehouses a GPT-5.2 agent scores "
            "10.8%. Give it oracle schema-linking and domain hints, an upper bound rather than something you can "
            "deploy, and it reaches 30.1%. Over a knowledge graph, GPT-4 went from 16% to 54% on enterprise "
            "questions. The model didn't change. Its context did.",
            "Credit NVIDIA for saying the quiet part in their own README: with one well-modelled source and a fixed "
            "set of questions, direct SQL may be enough. This is one source and a small schema, so I'm not arguing "
            "size. I'm arguing clinical concepts: itemids, units, unit of analysis, time windows. And an agent "
            "taking open questions is exactly not the fixed-questions case.",
            "NVIDIA's own test is the one to keep: judge an ontology by the lift it gives the same agent without it.",
            "- If asked about leaderboards: first on BIRD-Interact (Full, Query track, a-interact, Reward* 36.83, as "
            "of 11 November); first on BEAVER Setting 0 by 14.1% to 14.0%, same base model. That's a tie; call it one.",
            "- Running late? Say the title, read the NVIDIA line, move on.",
        ],
        "sources": [
            ["arXiv 2409.02038", "https://arxiv.org/abs/2409.02038"],
            ["arXiv 2311.07509", "https://arxiv.org/abs/2311.07509"],
            NVIDIA_AO,
            ["bird-interact.github.io", "https://bird-interact.github.io/"],
            ["beaverbench.github.io", "https://beaverbench.github.io/#leaderboard"],
        ],
    },
    {
        "id": "draft-certify",
        "layout": "process",
        "kicker": "NVIDIA Auto Ontology",
        "title": "The Auto covers the first draft. People certify the rest.",
        "title_lines": ["The Auto covers the first draft.", "People certify the rest."],
        "steps": [
            ["Draft", "From the schema alone: {{TERMS_DRAFTED}} terms"],
            ["Review", "`clinical-definitions.yaml`, changed by pull request"],
            ["Certify", "5 terms, 8 SQL definitions, via `make\u00a0ontology-seed`"],
        ],
        "caption": "Change clinical meaning with a pull request, not in a prompt.",
        "factual": True,
        "notes": [
            "About two minutes.",
            "NVIDIA Auto Ontology: Apache-2.0, v1.3.0, out on 24 November. It reads a read-only copy, chmod 444, of "
            "the same SQLite file m3 serves, and drafts on its own: {{TERMS_DRAFTED}} terms in {{COMPILE_MINUTES}} "
            "minutes here. In NVIDIA's words, the Auto in the name covers the first draft.",
            "Then a person does the part a machine shouldn't: say what lactate means here, and write the SQL that "
            "computes it. One YAML file, five terms, eight SQL definitions, each run against the file before it was "
            "committed. make ontology-seed attaches them to the drafted terms and certifies them.",
            "Honest detail: certification in Auto Ontology is a flag on terms and attributes, not a review workflow. "
            "The review is the pull request. I wrote these eight and I'm not a clinician; the pull request is where "
            "a clinician signs. It imports and exports Apache Ossie YAML, so the meaning isn't locked in.",
            "- The seed's last line should say 5 certified with 8 reviewed SQL definitions. If it says fewer, say so.",
        ],
        "sources": [NVIDIA_AO, DEFS, ["Apache Ossie", "https://ossie.apache.org/"]],
    },
    {
        "id": "federation",
        "layout": "flow",
        "kicker": "Federation",
        "title": "Meaning became a fourth MCP server, not a new platform",
        "title_lines": ["Meaning became a fourth MCP server,", "not a new platform"],
        "input": ["client", "Claude Code"],
        "verb": "agentgateway",
        "targets_heading": "One /mcp, four servers",
        "targets": [
            "kagent_ agents",
            "m3_ MIMIC-IV",
            "registry_ catalogue",
            "ontology_ meaning",
            "+execute_mimic_query denied",
        ],
        "output": ["tools", "{{GATEWAY_TOOL_COUNT}}"],
        "strip_label": "Built by others",
        "strip": ["Auto Ontology, NVIDIA", "m3, MIT"],
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "Same platform as last time, the one the hackathon named runner-up: Kind and ArgoCD, agentgateway "
            "federating MCP servers behind one /mcp, kagent running agents as Kubernetes objects, m3 serving "
            "MIMIC-IV, agentregistry cataloguing it. Auto Ontology is a fourth server with nine read-only ontology_ "
            "tools. ArgoCD renders NVIDIA's published chart, untouched, plus two additive kustomize patches.",
            "Steal like an artist: the meaning layer is NVIDIA's, and m3 is built and maintained at MIT; I'm a "
            "contributor, not its author. Connecting it was configuration, not engineering, with one exception: "
            "the identity adapter on the next slide.",
            "Missing on purpose: execute_mimic_query is denied at the gateway, so the only way to raw SQL is the "
            "gated agent. Expect kagent 2, m3 5, registry 14, ontology 9; confirm {{GATEWAY_TOOL_COUNT}} live. If "
            "someone asks about the 2026-07-28 spec: none of these four servers speak it yet.",
        ],
        "sources": [
            ["k8s-resources.yaml", REPO + "deploy/agentgateway/k8s-resources.yaml"],
            ["kustomization.yaml", REPO + "deploy/auto-ontology/kustomization.yaml"],
            HACKATHON,
            NVIDIA_AO,
            ["github.com/rafiattrach/m3", "https://github.com/rafiattrach/m3"],
            ["m3 paper, arXiv 2507.01053", "https://arxiv.org/abs/2507.01053"],
        ],
    },
    {
        "id": "identity",
        "layout": "versus",
        "kicker": "Identity",
        "title": "Agents get their own identity, never a borrowed human's",
        "left": ["People", ["OAuth sign-in, NVIDIA's design", "Calls run as that person", "Sidecar on `:3003`"]],
        "right": ["In-cluster agents", ["Own viewer-role account", "Token in a Kubernetes Secret", "Never a borrowed token"]],
        "link": "same image, same tools",
        "note": "Demo caveat: the gateway path uses the agent's account",
        "factual": True,
        "notes": [
            "About 90 seconds.",
            "NVIDIA's MCP server is per-person OAuth by design, and their docs say why: a token for the server "
            "itself would make every caller act as its owner, and nothing in the protocol would reveal it. They're "
            "right, so for people I kept it: their server runs as a sidecar, and I can sign in from Claude Code.",
            "A pod has no browser, and the easy fix is to paste my token into a Secret. Then the agent is me, and the "
            "audit log says I asked. Instead, make ontology-seed creates a viewer-role account for agents, its token "
            "in a Kubernetes Secret, read on every request so it can rotate. Same NVIDIA image, same nine tools; only "
            "the identity layer is swapped. If you run pods with RBAC, you know this pattern: it's a service account.",
            "The sharp question, before someone asks it: the ontology_ tools on the gateway run as that agent "
            "account, so in today's demo I'm calling as the agent too. To be myself, I add NVIDIA's OAuth server on "
            "localhost:3003. NVIDIA put the principle well in October: agents are only as trustworthy as the "
            "boundaries they run within.",
            "- You should be at about minute 15. End of this slide: switch to Claude Code before advancing.",
        ],
        "sources": [
            ["agent_identity.py", REPO + "deploy/auto-ontology/ontology-mcp/agent_identity.py"],
            ["Auto Ontology docs/mcp.md", "https://github.com/NVIDIA/auto-ontology/blob/main/docs/mcp.md"],
            ["oauth-sidecar.yaml", REPO + "deploy/auto-ontology/patches/oauth-sidecar.yaml"],
            ["NVIDIA blog: Agent Toolkit", "https://blogs.nvidia.com/blog/enterprise-platforms-agent-toolkit/"],
        ],
    },
    {
        "id": "demo-trap",
        "layout": "table",
        "kicker": "Live · MIMIC-IV demo",
        "title": "The curated tool counted admissions. We asked about patients.",
        "title_lines": ["The curated tool counted admissions.", "We asked about patients."],
        "columns": ["m3_get_race_distribution", "patient_race_group, certified"],
        "rows": [
            ["Counts", "admissions", "patients, latest admission"],
            ["Black", "17.5%: 48 of 275", "10%: 10 of 100"],
            ["Defined in", "the tool's code", "`clinical-definitions.yaml`"],
        ],
        "accent_last": True,
        "factual": True,
        "notes": [
            "About three and a half minutes, live.",
            "Reach first: /mcp, one endpoint, {{GATEWAY_TOOL_COUNT}} tools under four prefixes. Then ask what share "
            "of patients are Black, and name the tool: m3_get_race_distribution. It says 17.5%. It's a curated tool "
            "and it isn't wrong: it counts 275 admissions, and race is recorded per admission. LIKE 'BLACK%' over "
            "admissions gives a third number, 18.5%. 356 you'd catch. 17.5% you wouldn't.",
            "Then search_terms('race') finds the certified patient_race_group: one row per patient, latest "
            "admission, rolled up. Ten of 100, 10%. ask_question returned {{ASK_RACE_RESULT}} and showed its SQL. "
            "Careful with the claim: the model inside Auto Ontology still wrote that SQL. It's grounded in certified "
            "meaning, and it shows its work.",
            "The tool wasn't wrong. The word patients was undefined.",
            "- Cluster server only, never m3-full, or the gate never fires later.",
            "- Come back to this table after the live run, as the recap.",
            "- Backup if race misbehaves: the lactate question, 356.4 against 2.41.",
        ],
        "sources": [DEFS, MIMIC],
    },
    {
        "id": "demo-refusal",
        "layout": "question",
        "kicker": "Live · refusal",
        "title": "Sometimes the right answer is “this data can't say”",
        "title_lines": ["Sometimes the right answer is", "“this data can't say”"],
        "question": "What ED triage acuity (ESI) did these patients arrive with?",
        "chain": ["question", "check_answerable", "decline"],
        "line": "The ED module isn't in the demo, so the agent says so.",
        "small": "Live: {{ANSWERABLE_COVERAGE}}",
        "factual": True,
        "notes": [
            "About 90 seconds, live.",
            "A grounded agent should also know where the ground ends. Run ontology_check_answerable on the ED triage "
            "question. The emergency department module isn't in the demo dataset; coverage comes back "
            "{{ANSWERABLE_COVERAGE}}, and the answer says what the data can't tell you instead of inventing an ESI "
            "breakdown from something that sounds close.",
            "The opening slide was a wrong number nobody flagged. This is the opposite: no number, and a flag.",
            "- Capture the tool's wording for the recorded fallback.",
        ],
        "sources": [MIMIC],
    },
    {
        "id": "demo-agents",
        "layout": "table",
        "kicker": "Live · two agents",
        "title": "Ground first, gate what's left",
        "columns": ["medical-data-agent", "clinical-ops-agent"],
        "rows": [
            ["Asked", "average blood lactate", "first-day lactate > 2: died in hospital?"],
            ["Own SQL", "none", "only the join is new"],
            ["Gate", "ungated, by design", "`execute_mimic_query` waits"],
            ["Expect", "2.41 mmol/L", "10 of 42 stays"],
        ],
        "factual": True,
        "notes": [
            "About four minutes, live.",
            "Agents share the meaning. Ask medical-data-agent for the average blood lactate. It writes no SQL of its "
            "own: it goes through blood_lactate_mmol_l, and ask_question's model writes the SQL, grounded in that "
            "definition and shown. It answers {{MEDICAL_AGENT_ANSWER}}; expect 2.41 mmol/L. Ungated on purpose: the "
            "meaning was reviewed before the question was asked.",
            "Then clinical-ops-agent: of ICU stays with a first-day lactate above 2 mmol/L, how many died in "
            "hospital? The curated tools can't join that, so it grounds first, reuses the certified "
            "hyperlactatemia_day1 and in_hospital_mortality SQL, names the join as the new part, and calls "
            "execute_mimic_query. Blocked. Approve, and expect 10 of 42, out of 86 stays with a first-day lactate: "
            "{{OPS_RESULT}}.",
            "Last time the approval bought a syntax error. This time it bought a grounded query, and I only had to "
            "read the new part. Same database, same meaning. The gate isn't about how risky the data is; it's about "
            "who wrote the question, and who defined what it means.",
            "- Both calls: kagent_invoke_agent over the gateway. Both agents reach the ontology as its viewer "
            "account, not as me.",
            "- Print the approval link in full: http://localhost:8090/agents/kagent/clinical-ops-agent/chat/"
            "{{CONTEXT_ID}}. A path segment, not ?session=. make approve opens it too.",
            "- If the live number isn't 10 of 42, say so: that delta is exactly what the approver is there to read.",
        ],
        "sources": [
            ["clinical-ops-agent.yaml", REPO + "deploy/kagent-resources/clinical-ops-agent.yaml"],
            ["medical-data-agent.yaml", REPO + "deploy/kagent-resources/medical-data-agent.yaml"],
            DEFS,
        ],
    },
    {
        "id": "close",
        "layout": "claims",
        "kicker": "Three to steal",
        "title": "Start with one file, one account and one gate",
        "claims": [
            ["Change clinical meaning with a pull request, not in a prompt", "One file"],
            ["Give every agent its own identity, never your token", "One account"],
            ["Ground first, gate what's left", "One gate"],
        ],
        "notes": [
            "About 90 seconds.",
            "Access is not understanding: a query that could reach every table still averaged LDH into lactate. So "
            "start small. One file: change clinical meaning with a pull request, not in a prompt; a machine drafts "
            "it, people sign it. One account: every agent gets its own identity, never your token. One gate: ground "
            "first, and gate only what's left, because the gate checks the SQL is safe, not that it's right.",
            "Reach decides what an agent can touch, the gate decides what it may do, and meaning decides what its "
            "words refer to, reviewed like code. You don't need a new platform to start. You need one tool someone "
            "else already built, NVIDIA's here, one file where the meaning lives, and a place to put the gate.",
            "Two point four one. Thank you.",
            "- Stop there and take questions. Over 28 minutes? Skip to the last line.",
            "- MIMIC-IV demo numbers are for exploration only, never clinical decisions.",
        ],
        "sources": [],
    },
]
