# Minimal targets. Python runs through uv with no project; Chrome is the system install.
export UV_PYTHON_DOWNLOADS := never
export UV_NATIVE_TLS := 1
PY := uv run --no-project --python 3.12
GOOGLE := --with google-api-python-client==2.201.0 --with google-auth-oauthlib==1.5.0
PORT := 8765
FONTS := google

.PHONY: run deck check shots gslides-login gslides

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

gslides-login: ## One-time Google sign-in (drive.file and presentations scopes only)
	$(PY) $(GOOGLE) tools/google_auth.py

gslides: ## Publish to Google Slides. ID=<id> updates in place; FROM=<id> copies a themed deck; FONTS=roche; PPTX=1
	$(PY) $(GOOGLE) tools/build_gslides.py --fonts $(FONTS) $(if $(ID),--update $(ID)) $(if $(FROM),--copy-theme-from $(FROM)) $(if $(PPTX),--pptx)
