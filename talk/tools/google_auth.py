"""One-time Google sign-in for publishing decks to Google Slides, with the narrowest scopes that work.

Scopes: drive.file (only files this app creates or opens) and presentations. No Gmail, Chat, Calendar or other
Drive files. The OAuth client comes from GOOGLE_OAUTH_CLIENT_JSON if set, else the Silicon Hitchhiker community's
shared Desktop client, read from its README at a pinned commit; a Desktop client_secret is not confidential
(RFC 8252 section 8.5). One token serves every deck: ~/.config/slide-deck-builder/ with mode 600, never in /tmp or
a shell profile.

Run:  uv run --no-project --python 3.12 --with google-auth-oauthlib==1.5.0 python tools/google_auth.py
"""

import json
import os
import subprocess
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/presentations",
]
TOKEN = Path.home() / ".config" / "slide-deck-builder" / "google_token.json"
README = "repos/roche-innersource/silicon-hitchhiker/contents/demos/google-workspace/README.en.md"
README_REF = "6a12fd7d1bc262cbebfaf2991faad7c666f442ce"


def client_config() -> dict:
    if os.environ.get("GOOGLE_OAUTH_CLIENT_JSON"):
        return json.loads(os.environ["GOOGLE_OAUTH_CLIENT_JSON"])
    text = subprocess.run(
        ["gh", "api", f"{README}?ref={README_REF}", "-H", "Accept: application/vnd.github.raw"],
        capture_output=True, text=True, check=True,
    ).stdout
    line = next(ln.strip() for ln in text.splitlines() if ln.strip().startswith('{"installed"'))
    return json.loads(line)


def main() -> None:
    flow = InstalledAppFlow.from_client_config(client_config(), scopes=SCOPES)
    creds = flow.run_local_server(port=0, open_browser=True, prompt="consent")
    TOKEN.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(TOKEN.parent, 0o700)
    TOKEN.write_text(creds.to_json())
    os.chmod(TOKEN, 0o600)
    print(f"Signed in. Token saved to {TOKEN} (mode 600). Scopes: {', '.join(creds.scopes or SCOPES)}")


if __name__ == "__main__":
    main()
