# MCP Clinical Platform

Federated MCP servers on Kubernetes: kagent (agent orchestration), m3 (MIMIC-IV clinical data), agentregistry, and NVIDIA Auto Ontology (certified clinical meaning), behind a single agentgateway `/mcp` endpoint, deployed via ArgoCD GitOps on Kind.

Backs a talk for **undergraduate students** (deck in `talk/`) on how to build agentic AI: what an agent is, tools over MCP, grounding meaning, guardrails (an agent identity and an approval gate), and how to evaluate an agent. A student should be able to clone this repo, run it and learn from it. Write for that reader.

## Working here

```bash
make create         # Kind + ArgoCD + kagent + m3 + agentgateway + agentregistry + Auto Ontology
make ports          # port-forwards (run before anything else)
make ontology-seed  # agent identity + certify ontology/clinical-definitions.yaml
make registry-seed  # publish this platform (4 servers) into the agentregistry catalog
make status         # pods + ArgoCD app health
make approve        # open the most recent clinical-ops-agent session, if it is parked
make destroy        # tear down
```

`.env` (copy `.env.template`) needs two keys, and `make create` refuses to start if either is missing or still the template placeholder: `OPENAI_API_KEY` (kagent's agents) and `NVIDIA_API_KEY` (`nvapi-…`, free at build.nvidia.com; Auto Ontology's models). The first run on a fresh machine takes ~40 min, mostly serial image pulls (~3 GB), then `make ontology-seed` waits ~45 min for the draft: about an hour and a half the first time. `make create` deletes the cluster first, so expect the pulls and the draft again on every re-run.

`make create` must stay self-contained and idempotent — it's the repo's headline claim. Never make it depend on optional components. Auto Ontology is core, not optional; `make ontology-seed` is a separate step only because it talks to the API through `make ports`.

**The demo is not a make target.** `make` builds and health-checks the platform; the demo itself runs in Claude Code over MCP, guided by `index.html` and the `/demo` skill. Don't add a `demo` or `hitl` target back — driving the demo from a shell script contradicts the argument the demo exists to make.

## Demo output: keep it short

During the demo the audience is reading the screen, not your prose. Report what a tool
returned in one or two lines. No preambles ("I'll invoke the gated agent..."), no
restating the task, no numbered walkthroughs of your own tool calls, no unsolicited
alternatives or caveats. When a gate fires, three lines is enough: which tool was
blocked, the state, and where to approve.

The audience is now students. That changes the vocabulary (gloss a term in a few plain words the first time), not the length.

## Ports

| Service | URL |
|---|---|
| agentgateway MCP | http://localhost:4000/mcp |
| kagent UI | http://localhost:8090 |
| kagent API (task states, `make approve`) | http://localhost:8083 |
| agentregistry UI | http://localhost:12121 |
| Auto Ontology UI (admin login printed by `make ports`) | http://localhost:3000 |
| Auto Ontology MCP for humans (OAuth) | http://localhost:3003/mcp |
| ArgoCD | https://localhost:8080 |

## Transport: stateless, but not the 2026-07-28 core

Two different things get called "stateless". Don't conflate them on a slide.

| | Status |
|---|---|
| **Deployment-stateless** — no `Mcp-Session-Id`, any replica answers | ✅ **yes, today** |
| **`2026-07-28` stateless core** — no handshake, `server/discover`, per-request `_meta` | ❌ no upstream implements it |

What each surface negotiates (probe it, don't guess — `serverInfo` tells you):

| Surface | Revision | Session |
|---|---|---|
| agentgateway `/mcp` (what Claude Code talks to) | `2025-06-18` | none |
| m3 | `2025-06-18` | none |
| ontology adapter `ontology.kagent.svc:3003` (agents, behind the gateway) | `2025-11-25` | none |
| kagent `:8083` | `2025-11-25` | issues one |
| agentregistry `:31313` | `2025-06-18` | issues one |
| NVIDIA's OAuth sidecar `localhost:3003` (humans, **not** behind the gateway) | not probed (401 until sign-in) | stateful |

The gateway exposes **30 tools from 4 servers**: `kagent_*` 2, `m3_*` 5, `registry_*` 14, `ontology_*` 9.

Three settings produce this, and **they must move together**:

- `deploy/agentgateway/k8s-resources.yaml` → `spec.mcp.sessionRouting: Stateless`
- `helm-charts/m3/values.yaml` → `env.statelessHttp: "true"` (→ `FASTMCP_STATELESS_HTTP`)
- `deploy/auto-ontology/ontology-mcp.yaml` → `FASTMCP_STATELESS_HTTP: "true"` on the ontology adapter

A stateless gateway in front of a **stateful** m3 or ontology adapter returns `HTTP 200` with an **empty body** on most calls — it looks like a hung tool, not a config error. If m3 or `ontology_*` tool calls go quiet, check that all three are set.

m3 needs no source change and no image rebuild for this: FastMCP reads `stateless_http` as a global setting. Note the deployed image ships fastmcp **2.13.0.2** / mcp **1.21.0**, not the `2.10.2` in the upstream `uv.lock` — m3's Dockerfile never applies the lockfile, so never quote a fastmcp version from it.

The ontology adapter runs NVIDIA's image (`nvcr.io/nvidia/auto-ontology-mcp:1.3.0`, fastmcp **3.4.7** / mcp **1.29.0**); stateless comes from the env var, not code. NVIDIA's OAuth sidecar is left as NVIDIA ships it, stateful. That is fine only because it is never behind the gateway: humans reach it directly through `make ports`. Don't add it as a gateway target without making it stateless too.

Because m3 is stateless, `kubectl scale deploy m3 -n kagent --replicas=2` is now safe — verified, both replicas serve a cold `tools/call` with no `initialize`. That makes the clinical-ops skill example "Scale the m3 deployment to 2 replicas" in `clinical-ops-agent.yaml` demoable rather than a landmine.

## Datasets: `m3` vs `m3-full` — never both in one answer

Two MCP servers can serve MIMIC-IV, and their numbers differ by three orders of magnitude.

| | `mcp-clinical-platform` (in-cluster `m3`) | `m3-full` (local stdio) |
|---|---|---|
| Data | SQLite, MIMIC-IV demo v2.2 (open, ODbL) — 100 patients, 275 admissions, 140 ICU stays | DuckDB+Parquet, full MIMIC-IV v2.2 (credentialed) — 431,231 admissions |
| Raw SQL | hidden at the gateway; only through `clinical-ops-agent`, where it is **gated** | **ungated** |
| Needs cluster | yes | no |

Auto Ontology reads the **same SQLite file** m3 serves, so `ontology_ask_question` answers belong to the cluster dataset.

**Default to the cluster server.** The demo, `/demo`, and the entire governance story run on it. Only reach for `m3-full` when the user explicitly names it, or when the question genuinely cannot be answered by 100 patients.

Rules:

- **Never mix sources in one answer.** Pick a server, then say which one the numbers came from. A figure without its dataset is worse than no figure.
- **Governance beats must use the cluster path.** `m3-full` is ungated — routing a gated demo through it means the gate silently never fires, which reads as a broken gate.
- **`clinical-analyst` and `clinical-ops` are already pinned** to `mcp__mcp-clinical-platform__*` in their frontmatter and cannot reach `m3-full`. The ambiguity exists only in the top-level conversation.
- To force one server: `/mcp` toggle (no restart), or `enabledMcpjsonServers` in `.claude/settings.local.json` (allowlist, needs restart).
- The committed `.mcp.json` holds only `mcp-clinical-platform`. `m3-full` is set up per machine.

`m3-full` is opt-in and never part of `make create` — full MIMIC-IV is credentialed under the PhysioNet DUA. Never bake it into the published image, and never commit any of it. The one sanctioned place it meets the platform is `eval/` (see Eval).

Two failure modes that look like bugs but aren't:

- m3's query validator is a naive substring scan rejecting `ADMIN`, `KEY`, `AUTH`, `USER`. `LIKE '%Administered%'` is **blocked** — that is not the governance gate.
- The full-dataset `.duckdb` holds views with **absolute** Parquet paths baked in. Move the Parquet tree and every query fails while `get_database_schema` still lists all 31 views.

## Meaning layer: NVIDIA Auto Ontology

The fourth MCP server: clinical terms mapped onto MIMIC-IV columns, with reviewed SQL definitions. *Auto* covers the first draft; people certify the rest.

- **Draft → certify.** Auto Ontology drafts terms, column mappings and joins from the schema on its own. `make ontology-seed` turns compilation on, waits for the draft (~45 min, 31 terms), then certifies `ontology/clinical-definitions.yaml`: 5 terms, 8 SQL definitions. Idempotent.
- **Change clinical meaning with a pull request to `ontology/clinical-definitions.yaml`, not in a prompt.** SQLite dialect. No clinician has signed these definitions yet — say so whenever you call them certified (in the live demo, once, the first time; the `/demo` skill does this).
- **Same data as m3.** `patches/mimic-sqlite.yaml` copies the SQLite file from m3's image into backend and ingestion, `chmod 444`: Auto Ontology can read it and physically cannot change it.
- **NVIDIA's chart, unmodified.** `deploy/auto-ontology/kustomization.yaml` renders the NGC chart and adds three additive patches (`mimic-sqlite`, `oauth-sidecar`, `postgres-connections`) plus one resource (`ontology-mcp.yaml`: the same 9 tools for agents, identity layer swapped in `ontology-mcp/agent_identity.py`). Patch additively; don't fork the chart.
- ArgoCD renders it with `kustomize build --enable-helm`. `make create` sets `kustomize.buildOptions` in `argocd-cm`; without it the app can't render.
- The chart's bundled Secret is off. `make create` builds `auto-ontology-secrets` from `.env` (the NVIDIA key) plus passwords generated per cluster. No key in git.
- Call the public API on `:3000` (Next.js), never FastAPI `:3001` directly — `:3000` is where authentication and permission checks live.

### Identity: agents get their own account

- `make ontology-seed` creates the viewer-role account `clinical-agents@mcp-clinical-platform.dev` and stores its 30-day API token in Secret `kagent/ontology-agent-token`. The adapter reads it per request, so it can rotate. Once the token has stopped working, re-run `make ontology-seed` and it mints a new one; a still-valid token is kept, so to rotate early, delete Secret `kagent/ontology-agent-token` first.
- **Never put a human's token in a Secret.** An agent holding a borrowed token *is* that person in the audit log.
- Every `ontology_*` call through the gateway runs as that agent account, including yours from Claude Code. To call as yourself, use NVIDIA's OAuth server: `claude mcp add --transport http auto-ontology http://localhost:3003/mcp` (401 until sign-in). The sign-in flow has not been rehearsed end to end — rehearse before relying on it.

## Agents

Both are `kagent.dev/v1alpha2` `Agent` CRDs in the `kagent` namespace, in `deploy/kagent-resources/`.

- **`medical-data-agent`** — answers through the certified ontology only: 8 `ontology` tools (all but `check_readiness`), no m3 tools, no raw-SQL tool. It writes no SQL itself; `ask_question` writes SQL grounded in the certified definitions and returns it with the answer. Ungated.
- **`clinical-ops-agent`** — platform SRE for the clinical data plane: K8s tools, m3 (curated reads plus `execute_mimic_query`), and 4 read-only ontology tools (`get_term`, `get_term_sql_attributes`, `get_sql_attribute`, `check_answerable`). `search_terms` is withheld on purpose: it matches term names only, and in rehearsal the agent name-searched "lactate", found nothing and fell back to `LIKE '%lactate%'`. Its prompt: ground in the certified definitions first, reuse their SQL, and name what is new for the approver. **Approval-gated** via `requireApproval`: destructive K8s tools (`k8s_delete_resource`, `k8s_apply_manifest`, `k8s_patch_resource`) and `execute_mimic_query` (LLM-authored SQL over patient records) block until a human approves in the kagent UI.

The contrast between them is the governance story — keep `medical-data-agent` ungated. It is ungated because it has no tool that runs SQL it wrote; don't give it one. `ask_question` (Auto Ontology) writes SQL grounded in the certified definitions and shows it, but that SQL is still model-written and nobody reviews it before it runs. The gate fires per tool (`requireApproval` on `execute_mimic_query`), not on who wrote the SQL or what it means.

**`execute_mimic_query` is hidden at the gateway.** A Deny policy in `deploy/agentgateway/k8s-resources.yaml` drops it from `tools/list` and rejects `call_tool`, so a direct gateway call is not an ungated back door — it doesn't exist. Through the gateway and the two agents, caller-written SQL has one door: `clinical-ops-agent`, which reaches m3 as a Service and hits the gate. Inside the cluster there is no NetworkPolicy, so any workload could still reach the m3 Service directly; that's the next layer. The policy must sit at `spec.policies`; under `targets[].static.policies` agentgateway v1.0.1 accepts it silently and never enforces it. The CEL matches the unprefixed tool name.

### Always give the user a clickable approval URL

When `kagent_invoke_agent` returns `confirmation_requested` / `TASK_STATE_INPUT_REQUIRED`, the call is parked awaiting a human. There is no global approvals inbox — it lives in the chat session that created it. The `context_id` **is** the session id, and it goes in the URL **path**:

```
http://localhost:8090/agents/kagent/<agent-name>/chat/<context_id>
```

Note: a `?session=` query parameter does **not** work — it renders an empty "Start a conversation" pane. It must be a path segment.

Always print the full link. `make approve` opens the most recent `clinical-ops-agent` session if that session is waiting for approval; it doesn't search older sessions, so an older parked call still needs its link.

If you edit `requireApproval`, the Agent CRD enforces a CEL rule: **every entry must also appear in `toolNames`**, or the resource is rejected.

## Eval

`eval/` runs the same agent with and without the ontology: Claude Code headless (`claude -p`), same model, base prompt and turn budget; the ontology arm's prompt adds a short note (`ONTOLOGY_NOTE` in `eval/run_eval.py`): it announces the meaning tools, says their definitions were reviewed and certified, says they were built on a 100-patient sample with SQLite SQL to adapt to DuckDB, and says how `search_terms` and `check_answerable` search and to look clinical words up first (its `search_terms` example names the five certified terms). So two things differ, the meaning tools plus that note — a known confound; say so whenever ontology-arm results are reported. Don't quote a sentence count for the note; describe what it says. See `eval/README.md`.

- **Rows from `m3-full` only; meaning from the ontology.** The ontology arm adds the 7 read-only meaning tools through the gateway. **Never `ask_question`** (nor `check_readiness`): it executes on the demo, and an answer must never mix datasets.
- **Certify on the open demo only.** Auto Ontology's compile profiles real column values and sends them to NVIDIA's hosted models, which are not an approved route for credentialed data. Never point Auto Ontology at full MIMIC-IV. In the ontology arm, `check_answerable` (the only one of the seven ontology tools that calls a model) sends the agent's own question text to NVIDIA's models; in these runs it never carried a query result, but nothing filters it, so keep query results out of it and check the transcripts. The eval's own agent model (Claude through the operator's Claude Code route) does see full-MIMIC query results: run the eval on full data only when that route is approved under the operator's PhysioNet DUA (confirmed for this repo's runs), otherwise run both arms on the demo. Then validate the definitions on the full data: a sample can lack codes the full data uses (the two phenylephrine itemids, 229630 and 229632, have no rows in the demo and were caught only by the full-data run).
- **`eval/results/` is gitignored — never commit it.** Gold values, transcripts and scores contain credentialed rows. Only aggregates, such as accuracy per arm, belong on a slide.
- It runs from a neutral working directory with `--strict-mcp-config`, so this file, the skills and the subagents can't leak in. Keep it that way.

## Layout

```
deploy/
  argocd/            ArgoCD Applications (agentgateway-crds, agentgateway, kagent, m3, agentregistry, auto-ontology)
    optional/        Agent Substrate — opt-in, not applied by make create
  auto-ontology/     NVIDIA's NGC chart via kustomize --enable-helm, plus the agent-facing MCP adapter
    patches/         mimic-sqlite (m3's SQLite, read-only), oauth-sidecar (MCP for humans), postgres-connections (max_connections 300)
    ontology-mcp/    agent_identity.py — the 9 tools under the agents' viewer account
    charts/          local Helm cache, gitignored
  kagent-resources/  Agent + ModelConfig CRDs, applied non-recursively
    optional/        Claude ModelConfig, SandboxAgent, AgentHarness
  agentgateway/      Gateway API resources (Gateway, AgentgatewayBackend, HTTPRoute)
  kind/              cluster config
  ontology-seed.py   make ontology-seed
  registry-seed.sh   make registry-seed
helm-charts/m3/      m3 chart (Service uses appProtocol for MCP discovery)
ontology/            clinical-definitions.yaml — the certified meaning; change it by PR
eval/                agentic eval, with vs without the ontology (results/ gitignored)
talk/                the deck: deck/content.py → talk/build/slides.html, copied to the root slides.html
demo/                lactate_cohort_analysis.ipynb (predates the ontology layer; describes the earlier m3-tools medical-data-agent)
```

`deploy/kagent-resources/optional/` is a subdirectory specifically because `make _agents` applies the parent dir **non-recursively** — that's what keeps optional manifests inert. Don't flatten it.

## Versions

kagent **0.10.0-rc3**, deliberately ahead of stable. 0.9.12 is the latest stable release but its UI has **no working Approve/Reject control** — the HITL rework (PR #2396, merged 2026-08-07) landed after it. On 0.9.12 the runtime blocks correctly but the approval can never be granted, which kills the demo's payoff. Verified: rc3 blocks *and* approves, and a clean `make create` succeeds from zero.

agentgateway v1.0.1 and agentregistry 0.3.3 are pinned deliberately — newer releases exist, but the federation depends on the `AgentgatewayBackend`/`HTTPRoute` shape in `deploy/agentgateway/k8s-resources.yaml`. Working federation beats a version badge; verify federation end to end before bumping either.

Bumping agentgateway was tried and reverted — it buys nothing here. `spec.mcp.sessionRouting` already exists in v1.0.1, and `2026-07-28` is unreachable end to end regardless: kagent's go-sdk caps at `2025-11-25`, and agentregistry at `2025-06-18` with no stateless knob at all.

Auto Ontology **1.3.0**, installed from **NGC**, not from the chart in NVIDIA's git repo: the git chart's `alembicRevision` (`8d94b61ac2f0`) runs ahead of the 1.3.0 images (`caee572fa81c`), so the backend init container waits forever. Bump the chart and the adapter image together, from NGC.

ArgoCD apps `m3` and `auto-ontology` track `targetRevision: feat/auto-ontology`, so the branch deploys from itself. **Switch both back to `HEAD` on merge** (`deploy/argocd/m3-app.yaml`, `deploy/argocd/auto-ontology-app.yaml`), and at the same time drop `-b feat/auto-ontology` from the clone commands in `README.md`, `index.html` and `deep-dive.html`.

If an ArgoCD app ever sits `Unknown/Healthy` on an old revision after a pin change, read `.status.conditions` — a failed `helm pull` leaves the deployed state correct and silently ignores the new pin, so the cluster looks fine while GitOps has actually stopped.

## Model providers

OpenAI is the default for kagent's agents (`OPENAI_API_KEY`, `gpt-4.1-mini`, wired through the kagent chart's `providers` block). An optional Anthropic ModelConfig ships in `deploy/kagent-resources/optional/` for the provider-swap demo — apply with `make claude-model`.

Auto Ontology uses NVIDIA's hosted models (`NVIDIA_API_KEY` → `DEFAULT_MODELS_API_KEY`) for reasoning, embedding and rerank. That is why it only ever compiles the open demo. The one piece of full-data text that reaches those models is the question an eval agent writes into `check_answerable`.

Claude Code connects as an **MCP client** via `.mcp.json`, not as the in-cluster reasoning model.

## Known quirks

- **`check_readiness` false negative.** In Auto Ontology 1.3.0 it reports "no database connection" whenever the connection comes from `CONNECTION_STRINGS` — the only way to add SQLite or DuckDB — even though SQL runs fine. Upstream bug. `medical-data-agent` doesn't get the tool; to check the ontology, ask a real question.
- **`make ports` race on the first `make create`.** If it runs before `agentgateway-proxy` exists, `:4000` returns empty. Re-run `make ports`.
- **`kagent-controller` in `CrashLoopBackOff` after a cold `make create`.** It starts before its `kagent-postgresql` image has pulled and fails its database migration until Postgres answers (about 26 min and 8 restarts in one run). It recovers on its own. `make create`'s wait loops time out quietly and still print ready, so check `make status` before `make ports`.

## Agent Substrate

Opt-in only, via `make substrate`. Requires gVisor (runsc) on the Kind node, which may not work on Docker Desktop/macOS. Core demo must never depend on it.

## Credit

- **NVIDIA Auto Ontology** — Apache-2.0, https://github.com/NVIDIA/auto-ontology.
- **m3** — Al Attrach et al., https://github.com/rafiattrach/m3, MIT licence, arXiv 2507.01053.
- **MIMIC-IV demo v2.2** — open access, ODbL. Full MIMIC-IV is credentialed (CITI training + PhysioNet DUA).
- The hackathon result is **runner-up, Building Cool Agents track** (Solo.io 2026 Hackathon for MCP & AI Agents). Never "winner" or "second place worldwide".
