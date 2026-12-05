# Live demo, step by step

Two parts: first in **Claude Code**, then in the **kagent UI**. Every number below comes from the
MIMIC-IV demo (100 patients), measured on the kagent 1.0.1 cluster. It is for learning, never for
clinical decisions.

## Before the audience arrives

1. `make status`: every pod Running, both agents `ready=True`.
2. `make ports`. Do this **before** you share your screen: it prints admin passwords.
3. Start Claude Code **in the repo folder** (`cd mcp-clinical-platform && claude`). That loads the
   15-minute tool timeout in `.claude/settings.json`. Without it, agent calls stop after a minute.
4. Don't restart the Mac or the podman machine before the demo.

> Shortcut: type `/demo` in Claude Code and say "continue" after each step. It runs the same
> five prompts.

---

## Part 1 · In Claude Code

Paste each prompt and wait for the answer.

### 1 · One address, four servers

```text
List the tools you have from mcp-clinical-platform, grouped by the server they come from.
```

**Expect:** 48 tools from 4 servers: `kagent_` 20, `m3_` 5, `ontology_` 9, `registry_` 14.
`execute_mimic_query` is missing on purpose: the gateway hides raw SQL.

### 2 · The trap: without vs with the ontology

**Without:**

```text
What share of patients in this dataset are Black? Use m3_get_race_distribution.
```

**Expect:** 17.5% (48 of 275). That tool counts **hospital admissions**, not patients.

**With:**

```text
Now look up the term "Patient" with ontology_search_terms and read its certified SQL definitions, then answer the same question again with ontology_ask_question, using the certified definition.
```

**Expect:** 10% (10 of 100 patients), with the SQL it ran.

**Say:** the tool wasn't wrong. "Patient" meant something different until the ontology defined
it. The definitions were reviewed against MIMIC-IV docs, but no clinician has signed them yet.

### 3 · An agent uses the shared meaning (no approval needed)

```text
Ask medical-data-agent (namespace kagent): what is the average blood lactate in this dataset, in mmol/L? Include the definition and the SQL behind the answer.
```

**Expect:** about **2.41 mmol/L**, from the definition `blood_lactate_mmol_l`. It takes 35 s to 2 min.

### 4 · The human gate

Say first: "this takes 1.5 to 3 minutes, because it looks the words up before writing SQL."

```text
Ask clinical-ops-agent (namespace kagent): of ICU stays with a first-day lactate above 2 mmol/L, how many died in hospital?
```

**Expect:** it stops and waits, with `TASK_STATE_INPUT_REQUIRED` and a link like:

```text
http://localhost:8090/agents/<session_id>/chat
```

Open the link and click **Approve**, as in Part 2, step 5. The answer appears in that chat:
**10 of 42** stays. If it says **9**, it counted patients instead of stays: one patient died after two
ICU stays. Both are right for their unit, and that's the meaning trap again, live. `make approve` in a terminal also opens the newest waiting call.

### 5 · Optional: "this data can't say"

```text
What ED triage acuity (ESI) did these patients arrive with? Check with ontology_check_answerable before you answer.
```

**Expect:** about a minute, then no match for triage acuity: the honest answer is "this data can't
say".

---

## Part 2 · In the kagent UI (`http://localhost:8090`)

### With the ontology: medical-data-agent

1. Open `http://localhost:8090` and click **Agents** in the left sidebar. The table lists both
   agents as **Ready**, each on the harness `kagent-default`. Optional: the **Overview** box above
   the table explains how an agent is a template plus a harness, and each chat is a session.
2. Click the purple name **medical-data-agent**. A new chat opens ("Send a message to start a new
   conversation"). Don't click the pencil (edit) or the red bin (delete) in that row.
3. Type `What is the average blood lactate in mmol/L?` in **Ask the agent something…** and press
   **Send**.
4. Tool cards appear one by one (each marked *called*, then *result*). **Expect:** about
   **2.41 mmol/L**, with no approval: this agent has no tool that runs SQL it wrote itself.

### Writing its own SQL, behind the gate: clinical-ops-agent

1. Click **Agents** in the left sidebar again, then the purple name **clinical-ops-agent**. (Or
   switch with the box at the top of the chat panel, which shows the agent's name and `kagent`, then
   click **New chat**.)
2. Type
   `Of ICU stays with a first-day lactate above 2 mmol/L, how many died in hospital?` and press
   **Send**.
3. Wait 1.5 to 3 minutes. Cards appear as it looks the words up, then an **orange box**: *"The agent
   is asking permission to run a tool"*, for `execute_mimic_query`.
4. To read the SQL it wants to run, look at the `execute_mimic_query` card just above the orange
   box (`sql_query`; scroll sideways).
5. Click **Approve**. **Expect:** **10 of 42** (or **9**, if it counted patients instead of stays).
   - If a **second** orange box appears, the first SQL failed (it happened once in four rehearsals).
     Approve that one too.
   - To show **Reject**: click **Reject**, optionally type a reason, then click **Send rejection**.
     The agent explains and doesn't retry. Ask again to get a new waiting call.
6. Optional: the panel on the right shows what the agent is. **RUNS ON** `kagent-default` is the
   harness, then the model, its tools and its instructions.

### Don't

- Don't ask clinical-ops-agent to read Kubernetes Secrets: its read tools aren't gated, so it could
  show an API key on screen.
- Don't use `m3-full` in the demo. It is different data and has no gate.
