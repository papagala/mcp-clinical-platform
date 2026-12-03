# Minimal targets. Python runs through uv with no project; Chrome is the system install.
export UV_NATIVE_TLS := 1
PY := uv run --no-project --python 3.12
PORT := 8765

.PHONY: run deck check shots layout

deck: ## Render build/slides.html from deck/content.py
	$(PY) tools/build_deck.py

run: deck ## Build, then serve build/ locally (override the port with make run PORT=8766)
	@if lsof -nP -iTCP:$(PORT) -sTCP:LISTEN >/dev/null 2>&1; then echo "port $(PORT) is busy; try: make run PORT=8766"; exit 1; fi
	@echo "Open http://127.0.0.1:$(PORT)/slides.html  (dark: ?theme=dark, speaker notes: press S)"
	$(PY) -m http.server $(PORT) --bind 127.0.0.1 --directory build

check: deck ## Static checks, then screenshots and overflow measurement
	$(PY) tools/check.py
	$(PY) --with websocket-client tools/shoot.py

shots: deck ## Screenshots and overflow measurement only
	$(PY) --with websocket-client tools/shoot.py

layout: ## Lay out graph slides with Graphviz into deck/graph_layouts.json (commit the result)
	$(PY) tools/graph_layout.py
