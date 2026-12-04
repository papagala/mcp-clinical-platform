# MCP Clinical Platform

Federated MCP servers on Kubernetes: kagent (agent orchestration), m3 (MIMIC-IV clinical data), agentregistry, and NVIDIA Auto Ontology (certified clinical meaning), behind a single agentgateway `/mcp` endpoint, on Kind. kagent 1.0.1 (with Agent Substrate, the gVisor sandbox its agents run in) is installed by its own pinned CLI; everything else is deployed by ArgoCD GitOps.

Backs a talk for **undergraduate students** (deck in `talk/`) on how to build agentic AI: what an agent is, tools over MCP, grounding meaning, guardrails (an agent identity and an approval gate), and how to evaluate an agent. A student should be able to clone this repo, run it and learn from it. Write for that reader.

## Working here

```bash
make create         # Kind + kagent/Substrate + ArgoCD + m3 + agentgateway + agentregistry + Auto Ontology
make ports          # port-forwards (after make create, before anything else; warns on a failed or contested port)
make ontology-seed  # agent identity + certify ontology/clinical-definitions.yaml
make registry-seed  # publish this platform (4 servers) into the agentregistry catalog
make status         # pods + ArgoCD app health
make approve        # find a parked clinical-ops-agent approval (last 5 sessions) and open it
make destroy        # tear down
```

`.env` (copy `.env.template`) needs two keys, and `make create` refuses to start if either is missing or still the template placeholder: `OPENAI_API_KEY` (kagent's agents) and `NVIDIA_API_KEY` (`nvapi-…`, free at build.nvidia.com; Auto Ontology's models). Measured on an 8 CPU / 14 GiB rootless-podman VM (podman 5.8.2; host a 32 GB, 10-core Apple Silicon Mac, so a 16 GB laptop can't give the VM 14 GiB), clean `make create` from zero took **6 to 22 min** (373 s, 1225 s and 1348 s in three runs); the slowest included an automatic retry of `kagent install` after a slow image pull outlasted Helm's 5-minute window (`make create` tries the install up to 3 times). Pull speed decides most of it. Then `make ontology-seed` waits ~45 min for the draft (46 min measured on kagent 1.0.1: 31 terms drafted at 24 min, the join pass ran to 46). `make create` deletes the cluster first, so expect the pulls and the draft again on every re-run. The pods request 3.4 CPU and 4.9 GiB with both agents idle; the node used about 5 to 6 GB (5.8 GB after `make ontology-seed` and rehearsals).

`make create` must stay self-contained and idempotent — it's the repo's headline claim. Never make it depend on optional components. Auto Ontology is core, not optional; `make ontology-seed` is a separate step only because it talks to the API through `make ports`.

**Agent Substrate is core on this branch, not optional.** kagent 1.0 runs every agent as a Substrate *actor*: a gVisor sandbox started from a snapshot and suspended between turns. There is no way to run a kagent 1.0 agent without it, so `make create` installs it (via `kagent install`) and there is no `make substrate` any more. It brings two host requirements that `make create` checks: kind **v0.33.0+** (for the Kubernetes 1.37 node image Substrate needs) and the **cpuset** cgroup controller on the Kind node. Rootless podman does not delegate cpuset by default; `make create` stops and prints the one-line fix (edit `/etc/systemd/system/user@.service.d/delegate.conf` in the podman VM to `Delegate=memory pids cpu cpuset io`, restart the machine).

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
| kagent MCP (sessions, tasks; `make approve`). Operator only: no gateway in front, so all 27 tools and `tasks/update` (it can approve); never add it to Claude Code | http://localhost:8083/mcp |
| agentregistry UI | http://localhost:12121 |
| Auto Ontology UI (admin login printed by `make ports`) | http://localhost:3000 |
| Auto Ontology MCP for humans (OAuth) | http://localhost:3003/mcp |
| ArgoCD | https://localhost:8080 |

## Transport: stateless; the 2026-07-28 core only on kagent's own endpoint

Two different things get called "stateless". Don't conflate them on a slide.

| | Status |
|---|---|
| **Deployment-stateless** — no `Mcp-Session-Id`, any replica answers | ✅ **yes, today**: the gateway, m3, the ontology adapter and kagent (agentregistry still issues a session) |
| **`2026-07-28` stateless core** — no handshake, `server/discover`, per-request `_meta` | only kagent `:8083` implements it; the gateway does not, so it is unreachable end to end |

Claude Code 2.1.311 first sends `server/discover` at `2026-07-28`, then falls back to `initialize` asking for `2025-11-25` (captured from its own requests). What each surface answers (probe it, don't guess — `serverInfo` tells you):

| Surface | `initialize`, asked for `2025-11-25` | `server/discover` (`2026-07-28`) | Session |
|---|---|---|---|
| agentgateway v1.8.1 `/mcp` (what Claude Code talks to) | `2025-06-18` | method not found (`-32601`) | none |
| m3 | `2025-06-18` | 400, unsupported version | none |
| ontology adapter `ontology.kagent.svc:3003` (agents, behind the gateway) | `2025-11-25` | 400, unsupported version | none |
| kagent 1.0.1 `:8083` | `2025-11-25` | ✅ answers; `supportedVersions` include `2026-07-28` | none |
| agentregistry `:31313` | `2025-11-25` (asked for an unknown revision, it falls back to `2025-06-18`) | 400, unsupported version | issues one |
| NVIDIA's OAuth sidecar `localhost:3003` (humans, **not** behind the gateway) | not probed (401 until sign-in) | not probed | stateful |

The gateway exposes **48 tools from 4 servers**: `kagent_*` 20, `m3_*` 5, `registry_*` 14, `ontology_*` 9. kagent 1.0's `/mcp` has 27 tools; the gateway's Deny hides the 7 that delete state or run code (`delete_session`, `delete_session_checkpoint`, `create_sandbox`, `write_sandbox_file`, `start_sandbox_process`, `kill_sandbox_process`, `delete_sandbox`), alongside m3's `execute_mimic_query`.

Three settings produce this, and **they must move together**:

- `deploy/agentgateway/k8s-resources.yaml` → `spec.mcp.sessionRouting: Stateless`
- `helm-charts/m3/values.yaml` → `env.statelessHttp: "true"` (→ `FASTMCP_STATELESS_HTTP`)
- `deploy/auto-ontology/ontology-mcp.yaml` → `FASTMCP_STATELESS_HTTP: "true"` on the ontology adapter

A stateless gateway in front of a **stateful** m3 or ontology adapter returns `HTTP 200` with an **empty body** on most calls — it looks like a hung tool, not a config error. If m3 or `ontology_*` tool calls go quiet, check that all three are set.

m3 needs no source change and no image rebuild for this: FastMCP reads `stateless_http` as a global setting. Note the deployed image ships fastmcp **2.13.0.2** / mcp **1.21.0**, not the `2.10.2` in the upstream `uv.lock` — m3's Dockerfile never applies the lockfile, so never quote a fastmcp version from it.

The ontology adapter runs NVIDIA's image (`nvcr.io/nvidia/auto-ontology-mcp:1.3.0`, fastmcp **3.4.7** / mcp **1.29.0**); stateless comes from the env var, not code. NVIDIA's OAuth sidecar is left as NVIDIA ships it, stateful. That is fine only because it is never behind the gateway: humans reach it directly through `make ports`. Don't add it as a gateway target without making it stateless too.

Because m3 is stateless, two replicas are safe — verified on kagent 1.0.1: both replicas serve a cold `tools/call` with no `initialize`. But the ArgoCD app `m3` has `selfHeal: true` and the chart pins `replicaCount: 1`, so a bare `kubectl scale deploy m3 -n kagent --replicas=2` (or clinical-ops-agent's "Scale the m3 deployment to 2 replicas") is reverted within seconds, and calls that land on the pod being removed fail with `failed to send message` for a moment. To test two replicas, turn off `selfHeal` on the live `m3` Application first and turn it back on afterwards, or set `replicaCount` in git.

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

Both are `api.kagent.dev/v1alpha3` `Agent` CRDs in the `kagent` namespace, in `deploy/kagent-resources/`, on the `kagent-default` Harness (kagent's Go ADK runtime in a gVisor actor). They use ModelConfig `openai-model` and reach their MCP servers through `RemoteMCPServer`s (`deploy/kagent-resources/mcp-servers.yaml`: `m3`, `ontology`; `kagent-tool-server` comes with the chart). The chart also creates RemoteMCPServer `kagent-api`, kagent's own `/mcp` with all 27 tools: never bind it to these agents, because the gateway's Deny doesn't apply there. Binding a plain Kubernetes Service, as 0.x did, no longer exists.

- **`medical-data-agent`** — answers through the certified ontology only: 8 `ontology` tools (all but `check_readiness`), no m3 tools, no raw-SQL tool. It writes no SQL itself; `ask_question` writes SQL grounded in the certified definitions and returns it with the answer. Ungated.
- **`clinical-ops-agent`** — platform SRE for the clinical data plane: K8s tools, m3 (curated reads plus `execute_mimic_query`), and 4 read-only ontology tools (`get_term`, `get_term_sql_attributes`, `get_sql_attribute`, `check_answerable`). `search_terms` is withheld on purpose: it matches term names only, and in rehearsal the agent name-searched "lactate", found nothing and fell back to `LIKE '%lactate%'`. Its prompt: ground in the certified definitions first, reuse their SQL, and name what is new for the approver. **Approval-gated** via `requireApproval: true`: destructive K8s tools (`k8s_delete_resource`, `k8s_apply_manifest`, `k8s_patch_resource`) and `execute_mimic_query` (LLM-authored SQL over patient records) block until a human approves in the kagent UI. In kagent 1.0 `requireApproval` is a boolean for a whole binding, so each server is bound twice: once with the read tools, once with the gated tools.

The contrast between them is the governance story — keep `medical-data-agent` ungated. It is ungated because it has no tool that runs SQL it wrote; don't give it one. `ask_question` (Auto Ontology) writes SQL grounded in the certified definitions and shows it, but that SQL is still model-written and nobody reviews it before it runs. The gate fires per tool (`requireApproval` on `execute_mimic_query`), not on who wrote the SQL or what it means.

**`execute_mimic_query` is hidden at the gateway.** A Deny policy in `deploy/agentgateway/k8s-resources.yaml` drops it from `tools/list` and rejects `call_tool`, so a direct gateway call is not an ungated back door — it doesn't exist. Through the gateway and the two agents, caller-written SQL has one door: `clinical-ops-agent`, which reaches m3 through its own `RemoteMCPServer` and hits the gate. Two more doors are closed on purpose: every agent runtime gets a `bash` tool by default, which could POST to m3's `/mcp` around the gate, so `deploy/kagent/values.yaml` sets `disableBash` (and `disableAskUser`) for all agents (they keep kagent's built-in file tools: read, write, edit, list, grep, inside their own sandbox); and kagent's `/mcp` can answer an approval over MCP Tasks (`tasks/update`), which the gateway does not forward (`tasks/*` → "failed to send message"). That is a gap in agentgateway v1.8.1, not a policy: it advertises the `io.modelcontextprotocol/tasks` extension, so a version that forwards `tasks/*` would let the caller approve its own gated call. It stays reachable on the port-forwarded `:8083`, like the UI. Two layers are not built yet. No NetworkPolicy protects m3 (Substrate and ArgoCD add their own, none for m3), so any workload in the cluster could still reach the m3 Service directly. And `clinical-ops-agent`'s **ungated** Kubernetes reads run as `kagent-tools`' cluster-admin service account and return Secret data unredacted (checked with a dummy Secret: `k8s_get_resource_yaml` and `k8s_get_resources` returned its base64 value), so whoever can drive that agent can read `kagent-openai`, `auto-ontology-secrets` and `ontology-agent-token` without an approval. Fix after the talk: a tool-server role without `secrets` (kagent-tools `rbac` values, needs a re-install), then re-verify the gated delete. Don't read a real Secret to demonstrate it. The policy must sit at `spec.policies`; under `targets[].static.policies` agentgateway v1.0.1 accepted it silently and never enforced it (not re-tested on v1.8.1, so keep it at `spec.policies`). The CEL matches the unprefixed tool name, and one `in [...]` list covers all eight denied tools.

### Always give the user a clickable approval URL

When `kagent_invoke_agent` returns `state: TASK_STATE_INPUT_REQUIRED`, the call is parked awaiting a human; its `text` says `Please approve or reject the tool call <tool>() ...`. There is no global approvals inbox — it lives in the chat session that created it. The returned `session_id` (equal to `context_id`) goes in the URL **path**:

```
http://localhost:8090/agents/<session_id>/chat
```

The 0.x shape `/agents/kagent/<agent-name>/chat/<id>` renders "There is no page at this address" in 1.0. Always print the full link.

**Claude Code's tool timeout.** One agent turn through `kagent_invoke_agent` takes 30 s to 3 min (measured on kagent 1.0.1: 35 s to 2 min for medical-data-agent, most of it in `ask_question`; 1.5 to 3 min for clinical-ops-agent to park on the gate). Claude Code 2.1.311 gives up on an MCP tool call after about 60 s ("The operation timed out."; the agent keeps running), so `.claude/settings.json` sets `env.MCP_TOOL_TIMEOUT` to `900000` (15 min, matching the gateway's `requestTimeout`). Keep it; verified: without it the call timed out at 61 s, with it a 2 min gated call returned `TASK_STATE_INPUT_REQUIRED`.

`kagent_invoke_agent` takes `{agent: {namespace, name}, message}` for a new chat, or `{session_id, message}` to continue one. A parked session still reports `RUNTIME_STATE_READY`, so the session alone doesn't show a waiting approval: `kagent_list_sessions` (filter by `agent`), then `kagent_list_tasks{session_id}` and look for a task in `TASK_STATE_INPUT_REQUIRED`. `kagent_get_task` needs both `session_id` and `task_id`. `make approve` does this over `:8083/mcp` for the five most recent `clinical-ops-agent` sessions and opens the newest pending one.

## Eval

`eval/` runs the same agent with and without the ontology: Claude Code headless (`claude -p`), same model, base prompt and turn budget; the ontology arm's prompt adds a short note (`ONTOLOGY_NOTE` in `eval/run_eval.py`): it announces the meaning tools, says their definitions were reviewed and certified, says they were built on a 100-patient sample with SQLite SQL to adapt to DuckDB, and says how `search_terms` and `check_answerable` search and to look clinical words up first (its `search_terms` example names the five certified terms). So two things differ, the meaning tools plus that note — a known confound; say so whenever ontology-arm results are reported. Don't quote a sentence count for the note; describe what it says. See `eval/README.md`.

- **Rows from `m3-full` only; meaning from the ontology.** The ontology arm adds the 7 read-only meaning tools through the gateway. **Never `ask_question`** (nor `check_readiness`): it executes on the demo, and an answer must never mix datasets.
- **Certify on the open demo only.** Auto Ontology's compile profiles real column values and sends them to NVIDIA's hosted models, which are not an approved route for credentialed data. Never point Auto Ontology at full MIMIC-IV. In the ontology arm, `check_answerable` (the only one of the seven ontology tools that calls a model) sends the agent's own question text to NVIDIA's models; in these runs it never carried a query result, but nothing filters it, so keep query results out of it and check the transcripts. The eval's own agent model (Claude through the operator's Claude Code route) does see full-MIMIC query results: run the eval on full data only when that route is approved under the operator's PhysioNet DUA (confirmed for this repo's runs), otherwise run both arms on the demo. Then validate the definitions on the full data: a sample can lack codes the full data uses (the two phenylephrine itemids, 229630 and 229632, have no rows in the demo and were caught only by the full-data run).
- **`eval/results/` is gitignored — never commit it.** Gold values, transcripts and scores contain credentialed rows. Only aggregates, such as accuracy per arm, belong on a slide.
- It runs from a neutral working directory with `--strict-mcp-config`, so this file, the skills and the subagents can't leak in. Keep it that way.

## Layout

```
deploy/
  kind/              cluster config (Kubernetes 1.37 node, parallel pulls)
  kagent/            install.yaml + values.yaml for the pinned kagent CLI (kagent + Substrate)
  argocd/            ArgoCD Applications (agentgateway-crds, agentgateway, m3, agentregistry, auto-ontology)
  auto-ontology/     NVIDIA's NGC chart via kustomize --enable-helm, plus the agent-facing MCP adapter
    patches/         mimic-sqlite (m3's SQLite, read-only), oauth-sidecar (MCP for humans), postgres-connections (max_connections 300)
    ontology-mcp/    agent_identity.py — the 9 tools under the agents' viewer account
    charts/          local Helm cache, gitignored
  kagent-resources/  ModelConfig, RemoteMCPServers, the two Agents; applied non-recursively
    optional/        Claude ModelConfig
  agentgateway/      Gateway API resources (Gateway, AgentgatewayBackend, HTTPRoute)
  ontology-seed.py   make ontology-seed
  registry-seed.sh   make registry-seed
bin/                 the pinned kagent CLI, downloaded by make create, gitignored
helm-charts/m3/      m3 chart (Service uses appProtocol for MCP discovery)
ontology/            clinical-definitions.yaml — the certified meaning; change it by PR
eval/                agentic eval, with vs without the ontology (results/ gitignored)
talk/                the deck: deck/content.py → talk/build/slides.html, copied to the root slides.html
demo/                lactate_cohort_analysis.ipynb (predates the ontology layer; describes the earlier m3-tools medical-data-agent)
```

`deploy/kagent-resources/optional/` is a subdirectory specifically because `make _agents` applies the parent dir **non-recursively** — that's what keeps optional manifests inert. Don't flatten it.

## Versions

kagent **1.0.1** with Agent Substrate **1.0.0**, installed by the pinned kagent CLI (`bin/kagent-1.0.1`, downloaded by `make create` and checked against the release's sha256; `bin/` is gitignored). Config in `deploy/kagent/install.yaml`, Helm values in `deploy/kagent/values.yaml`. `kagent install` runs six Helm releases (kagent-crds, substrate-crds, substrate-podcert, substrate-atelet, substrate, kagent) and, between them, imperative steps: CA and JWT signing pools, the bundled Postgres with certificate logins, the RustFS credentials, the `ate.dev/api-access=true` namespace label. **ArgoCD cannot replay those steps, so kagent is the one component not deployed by ArgoCD**; the old `deploy/argocd/kagent-app.yaml` is gone. The OpenAI key reaches the CLI only through the environment and lands in Secret `kagent/kagent-openai` (chart `providers` block). kagent 1.0 needs Kubernetes **1.37+** (PodCertificateRequest and ClusterTrustBundle GA), so the Kind node image is pinned to `kindest/node:v1.37.0` (kind v0.33.0). The CLI shells out to `helm` and `kubectl`: tested with Helm **3.19.2** (`brew install helm` now gives Helm 4, untested; `make create` warns) and kubectl 1.34 (works, warns about skew; 1.36+ recommended). Helm's 5-minute wait per release is hardcoded in the CLI; its `--timeout` flag is a client connection timeout and doesn't change it.

agentgateway **v1.8.1**: bumped from v1.0.1 because Kubernetes 1.37 rejects v1.0.1's `AgentgatewayBackend` and `AgentgatewayPolicy` CRDs ("estimated rule cost exceeds budget by factor of 32.2x"). The `AgentgatewayBackend` shape the federation uses (v1alpha1, `sessionRouting`, `targets[].static`, `spec.policies` Deny) is unchanged in v1.8.1; verified end to end (48 tools, Deny enforced, a gated call parked and approved through it). v1.8.1 also cuts an upstream MCP call off after **10 s** by default (`upstream call timeout`, surfacing as `failed to send message`); even a short agent turn through `kagent_invoke_agent` took 16 s, and `check_answerable`/`ask_question` take longer, so the backend sets `spec.policies.http.requestTimeout: 15m`. Keep it. Any agentgateway bump must also re-test that `tasks/update` (and `tasks/*`) through `:4000` is still rejected: today only the gateway not forwarding them keeps a caller from approving its own call. agentregistry **0.3.3** is pinned deliberately; verify federation end to end before bumping agentgateway or agentregistry.

Auto Ontology **1.3.0**, installed from **NGC**, not from the chart in NVIDIA's git repo: the git chart's `alembicRevision` (`8d94b61ac2f0`) runs ahead of the 1.3.0 images (`caee572fa81c`), so the backend init container waits forever. Bump the chart and the adapter image together, from NGC.

ArgoCD apps `m3` and `auto-ontology` track `targetRevision: feat/auto-ontology`, so the branch deploys from itself — push before relying on a sync. `feat/kagent-1.0` was fast-forwarded into `feat/auto-ontology`; a push to `feat/kagent-1.0` alone no longer reaches ArgoCD. **Switch both back to `HEAD` on merge** (`deploy/argocd/m3-app.yaml`, `deploy/argocd/auto-ontology-app.yaml`), and at the same time drop the `-b <branch>` from the clone commands in `README.md`, `index.html` and `deep-dive.html`.

If an ArgoCD app ever sits `Unknown/Healthy` on an old revision after a pin change, read `.status.conditions` — a failed `helm pull` leaves the deployed state correct and silently ignores the new pin, so the cluster looks fine while GitOps has actually stopped.

## Model providers

OpenAI is the default for kagent's agents (`OPENAI_API_KEY`, `gpt-4.1-mini`, Chat Completions API). `kagent install` writes the key into Secret `kagent-openai` through the chart's `providers` block; ModelConfig `openai-model` in `deploy/kagent-resources/modelconfig.yaml` points both agents at it. An optional Anthropic ModelConfig ships in `deploy/kagent-resources/optional/` for the provider-swap demo — apply with `make claude-model`. A model swap builds a new agent revision; existing chat sessions keep the old one.

Auto Ontology uses NVIDIA's hosted models (`NVIDIA_API_KEY` → `DEFAULT_MODELS_API_KEY`) for reasoning, embedding and rerank. That is why it only ever compiles the open demo. The one piece of full-data text that reaches those models is the question an eval agent writes into `check_answerable`.

Claude Code connects as an **MCP client** via `.mcp.json`, not as the in-cluster reasoning model.

## Known quirks

- **`check_readiness` false negative.** In Auto Ontology 1.3.0 it reports "no database connection" whenever the connection comes from `CONNECTION_STRINGS` — the only way to add SQLite or DuckDB — even though SQL runs fine. Upstream bug. `medical-data-agent` doesn't get the tool; to check the ontology, ask a real question. The gateway's own MCP `instructions` (NVIDIA's text) tell clients to call it before a first question, so don't, in the demo: the `/demo` skill says so, and `.claude/settings.json` no longer pre-allows it.
- **`make ports` race on the first `make create`.** If it runs before `agentgateway-proxy` exists, `:4000` returns empty. Re-run `make ports`.
- **No cpuset on the Kind node.** gVisor needs the cpuset cgroup controller; without it every agent's golden snapshot loops `rebuilding after golden failure` (`mandatory cgroup controller "cpuset" is missing`). `make create` checks `/sys/fs/cgroup/cgroup.controllers` on the node and stops with the fix. A node keeps the controller set it was created with: after fixing the host, re-run `make create`.
- **A restart stops the cluster.** The Kind node container has no restart policy, and Substrate's gVisor networking needs `net.ipv4.conf.all.proxy_arp=1` on the node, which `make create` sets and a restarted node does not keep. README "After a restart" has the recovery commands (`podman start` the node, the two `sysctl` lines, `make ports`); **not rehearsed**. Don't restart the Mac or the podman machine before a demo.

## Agent Substrate

Core on this branch (see "Working here"). Every agent turn runs in a gVisor actor on the `kagent-default` WorkerPool (`ateworker-gvisor:v1.0.0`, systrap platform on arm64); between turns the actor is suspended and resumed from its snapshot. Each actor gets 1 CPU / 1 GiB limits by default (`config.runtimeDefaults`). `make substrate-status` lists the WorkerPool, Harnesses, Agents and the `ate-system` pods. Optional for debugging: `kubectl-ate` v1.0.0 (`kubectl ate get actor -A`).

## Credit

- **NVIDIA Auto Ontology** — Apache-2.0, https://github.com/NVIDIA/auto-ontology.
- **m3** — Al Attrach et al., https://github.com/rafiattrach/m3, MIT licence, arXiv 2507.01053.
- **MIMIC-IV demo v2.2** — open access, ODbL. Full MIMIC-IV is credentialed (CITI training + PhysioNet DUA).
- The hackathon result is **runner-up, Building Cool Agents track** (Solo.io 2026 Hackathon for MCP & AI Agents). Never "winner" or "second place worldwide".
