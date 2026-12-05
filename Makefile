# MCP Clinical Platform
# Usage: make create && make ports && make ontology-seed && make registry-seed
# The demo itself runs in Claude Code — see index.html
.PHONY: create destroy ports stop status logs registry-seed ontology-seed approve claude-model substrate-status

CLUSTER  := mcp-clinical
NS       := kagent
GWNS     := agentgateway-system
AONS     := auto-ontology
NODE     := $(CLUSTER)-control-plane
# Auto Ontology 1.3.0's default chat model fails structured output on NVIDIA's
# hosted API for long prompts (the top-level guided_json fix, NVIDIA PR #547,
# landed after 1.3.0). These two pass; override in .env. Drop on the next image.
AO_REASONING_MODEL     ?= nvidia/nemotron-3-ultra-550b-a55b
AO_NON_REASONING_MODEL ?= nvidia/nemotron-3.5-super-vl-120b-a12b

# kagent 1.0.1, installed by its own pinned CLI (see deploy/kagent/install.yaml
# for why it is not an ArgoCD app). The CLI also installs Agent Substrate 1.0.0,
# the gVisor sandbox every kagent 1.0 agent runs in. Checksums from the release.
KAGENT_VERSION := 1.0.1
KAGENT         := bin/kagent-$(KAGENT_VERSION)
KAGENT_SHA256_darwin-arm64 := 3df94240b78feac0af6ae1b8fe5c452a68daa72ed41ef0c500015ed03ca9e375
KAGENT_SHA256_darwin-amd64 := f0c4650d4b0fb485ef9146bde94027b0170084da848277651f3f956787622c95
KAGENT_SHA256_linux-amd64  := f188182aaf445e5707ab8d3458f394fa30f875cc1786ec4f12a30b9fa0a8d77f
KAGENT_SHA256_linux-arm64  := a6ec9809094cdab0f3de6f662309f6accfa645cb8d5eec1551469689c73589e5
OS   := $(shell uname -s | tr '[:upper:]' '[:lower:]')
ARCH := $(shell uname -m | sed 's/x86_64/amd64/; s/aarch64/arm64/')
# Kubernetes 1.37 node images (Substrate needs 1.37+) ship with kind v0.33.0.
KIND_MIN := 0.33.0
# Every kagent 1.0 tool call below goes to the controller's own MCP endpoint.
KAGENT_MCP := http://localhost:8083/mcp

-include .env
export

# Kind's node is a container: Docker, or podman when KIND_EXPERIMENTAL_PROVIDER=podman
# (from the shell or .env) or no docker CLI is installed. _cluster asks the node itself.
CTR := $(if $(filter podman,$(subst ",,$(KIND_EXPERIMENTAL_PROVIDER))),podman,$(if $(shell command -v docker 2>/dev/null),docker,podman))
# The port-forwards this repo starts (make stop kills only these).
PF_PATTERN := kubectl port-forward (svc/agentgateway-proxy|svc/kagent-ui|svc/argocd-server|svc/agentregistry|svc/kagent-controller|deploy/frontend)

# --- Main targets ---

create: _prereqs _cluster _kagent _argocd _gateway-api _secrets _deploy _agentgateway _agents
	@echo "\n✅ MCP Clinical Platform is ready!"
	@echo "  next: make ports → make ontology-seed → make registry-seed"
	@echo "  then open index.html and drive the demo from Claude Code\n"

destroy: stop
	@kind delete cluster --name $(CLUSTER) 2>/dev/null || true

registry-seed:
	@./deploy/registry-seed.sh

# Draft → certify. Turns on Auto Ontology's semantic compilation, gives agents
# their own viewer identity, waits for the draft, then applies the reviewed
# definitions in ontology/clinical-definitions.yaml. Needs `make ports`.
ontology-seed:
	@uv run --quiet --no-project --python 3.12 --with pyyaml==6.0.2 deploy/ontology-seed.py

# Find the newest gated tool call awaiting approval and open it. kagent has no
# global approvals inbox: a parked call lives in the chat Session that made it,
# and the UI shows it at /agents/<session_id>/chat. A waiting Session still
# reports RUNTIME_STATE_READY, so this asks for each Session's tasks
# (list_sessions, then list_tasks) and looks for TASK_STATE_INPUT_REQUIRED.
# Checks the five most recent clinical-ops-agent Sessions. kagent lists Sessions
# oldest first, a page at a time, so this reads every page before sorting.
# Needs `make ports`.
approve:
	@command -v jq >/dev/null || { echo "❌ jq not found"; exit 1; }
	@mcp() { curl -s -m 20 $(KAGENT_MCP) -H 'Content-Type: application/json' \
		-H 'Accept: application/json, text/event-stream' \
		-d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"$$1\",\"arguments\":$$2}}" \
		| sed 's/^data: //' | grep '^{' | jq -c '.result.structuredContent // empty' 2>/dev/null; }; \
	ALL=$$(mktemp); trap 'rm -f "$$ALL"' EXIT; TOKEN=""; \
	for page in $$(seq 1 50); do \
		ARGS=$$(jq -cn --arg t "$$TOKEN" '{agent:{namespace:"$(NS)",name:"clinical-ops-agent"},all_states:true,page_size:100} + (if $$t == "" then {} else {page_token:$$t} end)'); \
		PAGE=$$(mcp list_sessions "$$ARGS"); \
		echo "$$PAGE" | jq -c '.sessions[]?' >> "$$ALL" 2>/dev/null; \
		TOKEN=$$(echo "$$PAGE" | jq -r '.next_page_token // empty' 2>/dev/null); \
		[ -n "$$TOKEN" ] || break; \
	done; \
	SIDS=$$(jq -rs 'sort_by(.created_at) | reverse | .[:5][] | .id' "$$ALL" 2>/dev/null); \
	if [ -z "$$SIDS" ]; then \
		echo "❌ no clinical-ops-agent sessions found (is 'make ports' running?)"; exit 1; \
	fi; \
	for SID in $$SIDS; do \
		T=$$(mcp list_tasks "{\"session_id\":\"$$SID\",\"page_size\":100}" \
			| jq -r '[.tasks[] | select(.state == "TASK_STATE_INPUT_REQUIRED")] | last // empty | "\(.task_id)\t\(.user)"'); \
		if [ -n "$$T" ]; then \
			URL="http://localhost:8090/agents/$$SID/chat"; \
			echo "⏸  Approval pending — $$(echo "$$T" | cut -f2 | cut -c1-80)"; \
			echo "   session $$SID, task $$(echo "$$T" | cut -f1)"; \
			echo "   $$URL"; \
			open "$$URL" 2>/dev/null || xdg-open "$$URL" 2>/dev/null || true; \
			exit 0; \
		fi; \
	done; \
	echo "ℹ️  No call is waiting for approval in the last 5 clinical-ops-agent sessions."; \
	echo "   Either no gated tool was called, or its call was already approved, rejected or cancelled."

claude-model:
	@[ -n "$$ANTHROPIC_API_KEY" ] || (echo "❌ ANTHROPIC_API_KEY not set"; exit 1)
	@CLEAN_KEY=$$(echo $$ANTHROPIC_API_KEY | tr -d '"'); \
	kubectl create secret generic kagent-anthropic \
		--from-literal=ANTHROPIC_API_KEY="$$CLEAN_KEY" \
		-n $(NS) --dry-run=client -o yaml | kubectl apply -f -
	@kubectl apply -f deploy/kagent-resources/optional/claude-modelconfig.yaml
	@echo "✅ claude-model ModelConfig applied"
	@echo "   Swap an agent onto Claude with one patch:"
	@echo "   kubectl patch agents.api.kagent.dev clinical-ops-agent -n $(NS) --type=merge \\"
	@echo "     -p '{\"spec\":{\"template\":{\"inline\":{\"modelConfig\":{\"name\":\"claude-model\"}}}}}'"
	@echo "   Existing chat sessions keep the old model; start a new one."

# Agent Substrate is core in kagent 1.0: every agent runs as an actor, a gVisor
# sandbox started from a snapshot and suspended between turns.
substrate-status:
	@echo "\n🧬 Agent Substrate\n"
	@kubectl get workerpools.ate.dev -A --no-headers 2>/dev/null | awk '{printf "  pool    %-30s ready=%s/%s\n", $$2, $$5, $$3}'
	@kubectl get harnesses.api.kagent.dev -n $(NS) --no-headers 2>/dev/null | awk '{printf "  harness %s\n", $$1}'
	@kubectl get agents.api.kagent.dev -n $(NS) --no-headers 2>/dev/null | awk '{printf "  agent   %-30s ready=%s\n", $$1, $$2}'
	@echo ""
	@kubectl get pods -n ate-system --no-headers 2>/dev/null | awk '{printf "  %-50s %s\n", $$1, $$3}'

ports:
	@pkill -f "$(PF_PATTERN)" 2>/dev/null || true
	@sleep 1
	@kubectl port-forward svc/agentgateway-proxy -n $(GWNS) 4000:80 >/dev/null 2>&1 &
	@kubectl port-forward svc/kagent-ui -n $(NS) 8090:8080 >/dev/null 2>&1 &
	@kubectl port-forward svc/argocd-server -n argocd 8080:443 >/dev/null 2>&1 &
	@kubectl port-forward svc/agentregistry -n $(NS) 12121:12121 >/dev/null 2>&1 &
	@kubectl port-forward svc/kagent-controller -n $(NS) 8083:8083 >/dev/null 2>&1 &
	@kubectl port-forward deploy/frontend -n $(AONS) 3000:3000 3003:3003 >/dev/null 2>&1 &
	@sleep 3
	@# Check who listens on each port. A forward whose service isn't up yet exits; one
	@# whose port another program already holds may still listen on the other IP
	@# family, so a request to localhost can reach the wrong program. Say which.
	@if command -v lsof >/dev/null; then DOWN=""; BUSY=""; \
		for p in 4000 8090 8080 12121 8083 3000 3003; do \
			L=$$(lsof -nP -iTCP:$$p -sTCP:LISTEN -Fc 2>/dev/null | sed -n 's/^c//p' | sort -u | paste -sd, -); \
			case "$$L" in kubectl) ;; "") DOWN="$$DOWN $$p";; *) BUSY="$$BUSY $$p($$L)";; esac; \
		done; \
		[ -z "$$DOWN" ] || echo "⚠️  Not forwarded:$$DOWN (service not up yet? make status, then make ports again)"; \
		[ -z "$$BUSY" ] || echo "⚠️  Another program also listens on:$$BUSY. Stop it, then make ports again."; \
		[ -n "$$DOWN$$BUSY" ] || echo "✅ Port-forwards running"; \
	else echo "✅ Port-forwards started (install lsof to have them checked)"; fi
	@echo "  agentgateway MCP: http://localhost:4000/mcp"
	@echo "  kagent UI:        http://localhost:8090"
	@echo "  kagent MCP:       http://localhost:8083/mcp (sessions, tasks, approvals)"
	@echo "  agentregistry UI: http://localhost:12121"
	@AO_USER=$$(kubectl -n $(AONS) get secret auto-ontology-secrets -o jsonpath='{.data.AUTO_ONTOLOGY_ADMIN_EMAIL}' 2>/dev/null | base64 -d); \
	AO_PW=$$(kubectl -n $(AONS) get secret auto-ontology-secrets -o jsonpath='{.data.AUTO_ONTOLOGY_ADMIN_PASSWORD}' 2>/dev/null | base64 -d); \
	echo "  Auto Ontology UI: http://localhost:3000 ($$AO_USER / $$AO_PW)"; \
	echo "  Auto Ontology MCP (humans, OAuth): http://localhost:3003/mcp"
	@ARGOCD_PW=$$(kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' 2>/dev/null | base64 -d); \
	echo "  ArgoCD:           https://localhost:8080 (admin/$$ARGOCD_PW)"
	@COUNT=$$(curl -s -m 3 http://localhost:12121/v0/servers 2>/dev/null | jq -r '.servers | length' 2>/dev/null); \
	if [ "$$COUNT" = "0" ] || [ -z "$$COUNT" ]; then \
		echo "\n  ℹ️  registry catalog is empty → run: make registry-seed"; \
	fi
	@kubectl get secret ontology-agent-token -n $(NS) >/dev/null 2>&1 || \
		echo "  ℹ️  ontology not seeded yet → run: make ontology-seed"

stop:
	@pkill -f "$(PF_PATTERN)" 2>/dev/null || true
	@echo "✅ Stopped"

status:
	@kubectl get pods -n $(NS) --no-headers 2>/dev/null | awk '{printf "  %-50s %s\n", $$1, $$3}'
	@kubectl get pods -n $(GWNS) --no-headers 2>/dev/null | awk '{printf "  %-50s %s\n", $$1, $$3}'
	@kubectl get pods -n $(AONS) --no-headers 2>/dev/null | awk '{printf "  %-50s %s\n", $$1, $$3}'
	@kubectl get pods -n ate-system --no-headers 2>/dev/null | awk '{printf "  %-50s %s\n", $$1, $$3}'
	@echo ""
	@kubectl get agents.api.kagent.dev -n $(NS) --no-headers 2>/dev/null | awk '{printf "  agent %-26s ready=%s\n", $$1, $$2}'
	@kubectl get applications -n argocd --no-headers 2>/dev/null | awk '{printf "  %-20s sync=%-10s health=%s\n", $$1, $$2, $$3}'

logs:
	@kubectl logs -f -n $(NS) -l 'app.kubernetes.io/name=kagent,app.kubernetes.io/component=controller' --prefix &
	@kubectl logs -f -n $(NS) -l 'app.kubernetes.io/name in (m3,agentregistry,ontology)' --prefix --max-log-requests=10

# --- Internal targets ---

_prereqs:
	@command -v kind >/dev/null    || (echo "❌ kind not found"; exit 1)
	@V=$$(kind version | sed -n 's/^kind v\([0-9.]*\).*/\1/p'); \
	if [ "$$(printf '%s\n%s\n' "$(KIND_MIN)" "$$V" | sort -V | head -1)" != "$(KIND_MIN)" ]; then \
		echo "❌ kind v$$V is too old: kagent 1.0 needs Kubernetes 1.37, which needs kind v$(KIND_MIN) or newer"; \
		echo "   upgrade: brew upgrade kind   (or https://kind.sigs.k8s.io/docs/user/quick-start/#installation)"; exit 1; fi
	@command -v $(CTR) >/dev/null  || (echo "❌ $(CTR) not found (Kind runs its node as a container)"; exit 1)
	@command -v curl >/dev/null    || (echo "❌ curl not found"; exit 1)
	@command -v jq >/dev/null      || (echo "❌ jq not found (make approve and make ports need it)"; exit 1)
	@command -v kubectl >/dev/null || (echo "❌ kubectl not found"; exit 1)
	@command -v helm >/dev/null    || (echo "❌ helm not found (the kagent CLI runs it)"; exit 1)
	@case "$$(helm version --short 2>/dev/null)" in v3.*) ;; *) \
		echo "⚠️  helm $$(helm version --short 2>/dev/null) is untested here; the kagent CLI was tested with helm v3.19.2 (brew install helm@3)";; esac
	@command -v uv >/dev/null      || (echo "❌ uv not found (make ontology-seed needs it)"; exit 1)
	@case "$$OPENAI_API_KEY" in ""|*your-key-here*) \
		echo "❌ OPENAI_API_KEY not set in .env — kagent's agents"; exit 1;; esac
	@case "$$NVIDIA_API_KEY" in *your-key-here*) \
		echo "❌ NVIDIA_API_KEY still the placeholder in .env"; exit 1;; \
		nvapi-*|\"nvapi-*) ;; \
		*) echo "❌ NVIDIA_API_KEY not set (nvapi-…, free at build.nvidia.com) — Auto Ontology's models"; exit 1;; esac

_cluster:
	@echo "🏗️  Creating Kind cluster (Kubernetes 1.37)..."
	@kind delete cluster --name $(CLUSTER) 2>/dev/null || true
	@kind create cluster --config deploy/kind/cluster-config.yaml --wait 120s
	@# gVisor needs the cpuset cgroup controller. Rootless podman does not hand it
	@# to containers by default, and every agent would then fail to start.
	@# Substrate's gVisor networking also needs proxy ARP/NDP on the node (lost on node restart).
	@# Kind chose the container runtime itself, so ask which one holds the node.
	@RT=$$(if command -v podman >/dev/null 2>&1 && podman container exists $(NODE) 2>/dev/null; then echo podman; else echo docker; fi); \
	CG=$$($$RT exec $(NODE) cat /sys/fs/cgroup/cgroup.controllers) || { echo "❌ could not run '$$RT exec $(NODE)': is the Kind node running?"; exit 1; }; \
	if ! echo "$$CG" | grep -qw cpuset; then \
		echo "❌ The Kind node has no cpuset cgroup controller: gVisor (every kagent 1.0 agent) cannot start."; \
		echo "   Node controllers: $$CG"; \
		echo "   Rootless podman fix (once per machine), then run make create again:"; \
		echo "   podman machine ssh \"sudo sed -i 's/^Delegate=.*/Delegate=memory pids cpu cpuset io/' /etc/systemd/system/user@.service.d/delegate.conf\" && podman machine stop && podman machine start"; \
		exit 1; fi; \
	$$RT exec $(NODE) sysctl -q -w net.ipv4.conf.all.proxy_arp=1 && \
	$$RT exec $(NODE) sysctl -q -e -w net.ipv6.conf.all.proxy_ndp=1 && \
	echo "   ✅ node ready ($$RT): cpuset delegated, proxy ARP on"

# The pinned kagent CLI, checked against the release's sha256. bin/ is gitignored.
$(KAGENT):
	@mkdir -p bin
	@SHA="$(KAGENT_SHA256_$(OS)-$(ARCH))"; [ -n "$$SHA" ] || { echo "❌ no kagent CLI for $(OS)-$(ARCH)"; exit 1; }; \
	echo "⬇️  kagent CLI v$(KAGENT_VERSION) ($(OS)-$(ARCH))"; \
	curl -fsSL -o $@.tmp https://github.com/kagent-dev/kagent/releases/download/v$(KAGENT_VERSION)/kagent-$(OS)-$(ARCH) && \
	GOT=$$( (shasum -a 256 $@.tmp 2>/dev/null || sha256sum $@.tmp) | cut -d' ' -f1); \
	if [ "$$GOT" != "$$SHA" ]; then echo "❌ kagent CLI checksum mismatch ($$GOT)"; rm -f $@.tmp; exit 1; fi; \
	chmod +x $@.tmp && mv $@.tmp $@

# kagent 1.0.1 + Agent Substrate 1.0.0 + their Postgres, in the order the CLI
# owns (six Helm releases plus CA pools, database logins and signing keys).
# The key reaches the CLI only through the environment, never argv or a file.
# Each Helm release gets 5 min inside the CLI (fixed; the CLI's own --timeout flag
# does not change it); on a slow network an image pull can outlast that.
# Re-running the install picks up where it stopped, so try 3 times.
_kagent: $(KAGENT)
	@echo "🤖 Installing kagent $(KAGENT_VERSION) + Agent Substrate (gVisor)..."
	@for n in 1 2 3; do \
		OPENAI_API_KEY="$$(printf '%s' "$$OPENAI_API_KEY" | tr -d '"')" \
			$(KAGENT) --config deploy/kagent/install.yaml install --namespace $(NS) && break; \
		if [ $$n = 3 ]; then echo "❌ kagent install failed 3 times; see the error above"; exit 1; fi; \
		echo "   ⚠️  attempt $$n failed (see the error above; a slow image pull outlasting Helm's 5 min is the usual cause); retrying..."; \
	done
	@kubectl wait --for=condition=available deployment -n $(NS) --all --timeout=300s >/dev/null
	@echo "   ✅ kagent $(KAGENT_VERSION) installed"

_argocd:
	@echo "📦 Installing ArgoCD..."
	@kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
	@kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
	@kubectl wait --for=condition=available deployment/argocd-server -n argocd --timeout=300s
	@kubectl wait --for=condition=available deployment/argocd-repo-server -n argocd --timeout=300s
	@# deploy/auto-ontology is NVIDIA's Helm chart plus kustomize patches
	@kubectl patch configmap argocd-cm -n argocd --type merge -p '{"data":{"kustomize.buildOptions":"--enable-helm"}}'

_gateway-api:
	@echo "🌐 Installing Gateway API CRDs..."
	@kubectl apply --server-side --force-conflicts -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.5.0/standard-install.yaml

_secrets:
	@# kagent-openai (the OpenAI key) is created by kagent install from .env.
	@# Auto Ontology: the chart's bundled Secret is off, so keys stay out of git.
	@# Model key from .env; passwords and AUTH_SECRET generated per cluster.
	@kubectl create namespace $(AONS) --dry-run=client -o yaml | kubectl apply -f -
	@kubectl get secret auto-ontology-secrets -n $(AONS) >/dev/null 2>&1 || { \
		NV_KEY=$$(echo $$NVIDIA_API_KEY | tr -d '"'); \
		PG_PW=$$(openssl rand -hex 16); \
		kubectl create secret generic auto-ontology-secrets -n $(AONS) \
			--from-literal=DEFAULT_MODELS_API_KEY="$$NV_KEY" \
			--from-literal=REASONING_MODEL="$(AO_REASONING_MODEL)" \
			--from-literal=NON_REASONING_MODEL="$(AO_NON_REASONING_MODEL)" \
			--from-literal=AUTH_SECRET="$$(openssl rand -hex 24)" \
			--from-literal=AUTO_ONTOLOGY_ADMIN_EMAIL=admin@mcp-clinical-platform.dev \
			--from-literal=AUTO_ONTOLOGY_ADMIN_PASSWORD="$$(openssl rand -hex 12)" \
			--from-literal=POSTGRES_USER=auto_ontology \
			--from-literal=POSTGRES_PASSWORD="$$PG_PW" \
			--from-literal=POSTGRES_DATABASE=auto_ontology \
			--from-literal=POSTGRES_HOST=postgres \
			--from-literal=POSTGRES_PORT=5432 \
			--from-literal=INGESTION_SERVICE_URL=http://ingestion-service:3002 \
			--from-literal=CONNECTION_STRINGS=sqlite:////data/mimic_iv_demo.db \
			--dry-run=client -o yaml | kubectl apply -f - >/dev/null; \
		echo "   ✅ auto-ontology-secrets created"; }

_deploy:
	@echo "🚀 Deploying m3 + agentregistry + agentgateway + auto-ontology via ArgoCD..."
	@kubectl apply -f deploy/argocd/
	@# Wait (up to 30 min each) for Synced and Healthy; stop with the reason if an app never gets there.
	@for app in agentgateway-crds agentgateway m3 agentregistry auto-ontology; do \
		echo "   Waiting for $$app..."; \
		for i in $$(seq 1 180); do \
			STATE=$$(kubectl get application $$app -n argocd -o jsonpath='{.status.sync.status}/{.status.health.status}' 2>/dev/null); \
			if [ "$$STATE" = "Synced/Healthy" ]; then echo "   ✅ $$app Synced/Healthy"; break; fi; \
			if [ $$i = 180 ]; then echo "❌ $$app is $$STATE after 30 min. Why: kubectl get application $$app -n argocd -o jsonpath='{.status.conditions}'"; exit 1; fi; \
			sleep 10; \
		done; \
	done

_agentgateway:
	@echo "🌐 Deploying agentgateway Gateway + MCP federation..."
	@kubectl apply -f deploy/agentgateway/k8s-resources.yaml
	@for i in $$(seq 1 60); do \
		READY=$$(kubectl get deployment agentgateway-proxy -n $(GWNS) -o jsonpath='{.status.readyReplicas}' 2>/dev/null); \
		if [ "$$READY" = "1" ]; then echo "   ✅ agentgateway-proxy running"; break; fi; \
		if [ $$i = 60 ]; then echo "❌ agentgateway-proxy not ready after 5 min (kubectl get pods -n $(GWNS))"; exit 1; fi; \
		sleep 5; \
	done

_agents:
	@echo "⏳ Applying the agents..."
	@kubectl get crd agents.api.kagent.dev >/dev/null
	@kubectl apply -f deploy/kagent-resources/
	@# Ready means the agent compiled and its gVisor snapshot was built.
	@kubectl wait --for=condition=Ready agents.api.kagent.dev/medical-data-agent agents.api.kagent.dev/clinical-ops-agent \
		-n $(NS) --timeout=600s
	@echo "   ✅ medical-data-agent + clinical-ops-agent Ready"
