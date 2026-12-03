"""Turn Auto Ontology's draft into a certified clinical ontology.

    make ports && make ontology-seed

Idempotent; safe to re-run. In order:

1. Signs in as the bootstrap admin (credentials from the auto-ontology-secrets
   Secret, never from the command line) and mints an admin token that expires after
   one day (expiry is set in whole days), revoked as soon as the seed ends.
2. Turns on semantic compilation. Auto Ontology then drafts the ontology from
   the MIMIC-IV schema on its own — terms, column mappings, joins.
3. Gives in-cluster agents an identity of their own: a viewer-role account
   (not the admin, and never a person's token), whose API token goes into the
   ontology-agent-token Secret that the `ontology` MCP server mounts.
4. Waits for the draft, then applies ontology/clinical-definitions.yaml: each
   reviewed definition is attached to the drafted term for its table, and its
   description and SQL are marked certified.

Talks to the public API on :3000 (Next.js), where authentication and
permissions live — never to FastAPI :3001 directly.
"""

from __future__ import annotations

import base64
import http.cookiejar
import json
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

APP = "http://localhost:3000"
AO_NS = "auto-ontology"
AGENT_NS = "kagent"
AGENT_EMAIL = "clinical-agents@mcp-clinical-platform.dev"
DEFINITIONS = Path(__file__).resolve().parent.parent / "ontology" / "clinical-definitions.yaml"
COMPILE_TIMEOUT_S = 90 * 60


def say(msg: str) -> None:
    print(msg, flush=True)


def fail(msg: str) -> None:
    print(f"❌ {msg}", file=sys.stderr, flush=True)
    raise SystemExit(1)


# --- Kubernetes -------------------------------------------------------------


def kubectl(*args: str, stdin: str | None = None, check: bool = True) -> str:
    result = subprocess.run(
        ["kubectl", *args], input=stdin, capture_output=True, text=True
    )
    if check and result.returncode != 0:
        fail(f"kubectl {' '.join(args[:3])}: {result.stderr.strip()}")
    return result.stdout


def secret_value(namespace: str, name: str, key: str) -> str | None:
    out = kubectl(
        "get", "secret", name, "-n", namespace, "-o", f"jsonpath={{.data.{key}}}",
        check=False,
    )
    return base64.b64decode(out).decode() if out.strip() else None


def put_secret(namespace: str, name: str, values: dict[str, str]) -> None:
    """Create or update a Secret; values travel on stdin, never in argv."""
    manifest = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {"name": name, "namespace": namespace},
        "type": "Opaque",
        "stringData": values,
    }
    kubectl("apply", "-f", "-", stdin=json.dumps(manifest))


# --- HTTP -------------------------------------------------------------------


class Client:
    """One identity against the public API: a session cookie or an API token."""

    def __init__(self, token: str | None = None) -> None:
        self.token = token
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def call(self, method: str, path: str, body: object | None = None, ok: tuple[int, ...] = (200, 201, 202, 204)):
        headers = {"Origin": APP, "Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["x-api-key"] = self.token
        # Retry transient failures: while compilation runs, Postgres can run out
        # of connections and the API answers 500 for a few seconds.
        for attempt in range(6):
            req = urllib.request.Request(APP + path, data=data, method=method, headers=headers)
            try:
                with self.opener.open(req, timeout=60) as resp:
                    status, raw = resp.status, resp.read()
            except urllib.error.HTTPError as exc:
                status, raw = exc.code, exc.read()
            except (urllib.error.URLError, OSError) as exc:
                if attempt == 5:
                    fail(f"{APP} unreachable ({exc}). Is `make ports` running?")
                time.sleep(5 * (attempt + 1))
                continue
            if status < 500 or attempt == 5:
                break
            time.sleep(5 * (attempt + 1))
        payload = json.loads(raw) if raw and raw.strip()[:1] in (b"{", b"[") else raw.decode(errors="replace")
        if status not in ok:
            raise ApiError(method, path, status, payload)
        return status, payload

    def sign_in(self, email: str, password: str) -> None:
        self.call("POST", "/api/auth/sign-in/email", {"email": email, "password": password})

    def mint_token(self, name: str, days: int) -> tuple[str, str]:
        _, payload = self.call("POST", "/api/api-tokens", {"name": name, "expires_in_days": days})
        return payload["token"], payload.get("id", "")


class ApiError(RuntimeError):
    def __init__(self, method: str, path: str, status: int, payload: object) -> None:
        super().__init__(f"{method} {path} → {status}: {str(payload)[:300]}")
        self.status = status


# --- Steps ------------------------------------------------------------------


def wait_for_app() -> None:
    for _ in range(60):
        try:
            with urllib.request.urlopen(APP + "/api/health", timeout=5) as resp:
                if resp.status == 200:
                    return
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(5)
    fail(f"Auto Ontology is not answering on {APP}/api/health. Run `make ports`, then check `make status`.")


def agent_identity(admin: Client) -> None:
    """A viewer account for in-cluster agents, and its token in a Secret."""
    existing = secret_value(AGENT_NS, "ontology-agent-token", "token")
    if existing:
        try:
            Client(existing).call("GET", "/api/terms?limit=1")
            say("   ✅ agent identity already in place (viewer account, token valid)")
            return
        except ApiError:
            say("   ↻ agent token no longer valid — minting a new one")

    password = secret_value(AO_NS, "ontology-agent-login", "password")
    if not password:
        # Saved before the invitation is accepted, so a crash in between can
        # never leave an account nobody knows the password of.
        password = secrets.token_urlsafe(24)
        put_secret(AO_NS, "ontology-agent-login", {"email": AGENT_EMAIL, "password": password})
        _, invite = admin.call(
            "POST", "/api/invitations",
            {"email": AGENT_EMAIL, "name": "Clinical agents (kagent)", "role": "viewer"},
        )
        token = urllib.parse.urlparse(invite["url"]).path.rstrip("/").split("/")[-1]
        Client().call("POST", f"/api/invitations/{token}/accept", {"password": password})
        say(f"   ✅ created viewer account {AGENT_EMAIL}")

    agent = Client()
    agent.sign_in(AGENT_EMAIL, password)
    token, _ = agent.mint_token("kagent agents via ontology MCP", days=30)
    put_secret(AGENT_NS, "ontology-agent-token", {"token": token})
    kubectl("rollout", "restart", "deployment/ontology", "-n", AGENT_NS)
    say("   ✅ agent token stored in Secret kagent/ontology-agent-token (viewer, 30 days)")


def wait_for_compilation(admin: Client) -> None:
    start = time.monotonic()
    last = ""
    while time.monotonic() - start < COMPILE_TIMEOUT_S:
        _, status = admin.call("GET", "/api/semantic-compilation/status")
        _, page = admin.call("GET", "/api/terms?limit=1")
        terms = page.get("total", 0) if isinstance(page, dict) else 0
        line = f"running={status.get('running')} calculated={status.get('calculated')} terms={terms}"
        if line != last:
            say(f"   … {int(time.monotonic() - start) // 60:>2} min  {line}")
            last = line
        if status.get("calculated") and not status.get("running") and terms:
            return
        if status.get("last_failure_at") and not status.get("running"):
            fail(f"Semantic compilation failed at {status['last_failure_at']}. "
                 "See: kubectl logs -n auto-ontology deploy/ingestion")
        time.sleep(20)
    fail(f"Compilation still running after {COMPILE_TIMEOUT_S // 60} min; re-run make ontology-seed to keep waiting.")


def all_terms(client: Client) -> list[dict]:
    terms, skip = [], 0
    while True:
        _, page = client.call("GET", f"/api/terms?skip={skip}&limit=100")
        batch = page.get("terms", [])
        terms.extend(batch)
        skip += len(batch)
        if not batch or skip >= page.get("total", 0):
            return terms


def term_for_table(client: Client, terms: list[dict], table: str) -> dict | None:
    """The drafted term whose tables include `table` — the narrowest one wins."""
    matches = []
    for term in terms:
        _, detail = client.call("GET", f"/api/terms/{term['id']}")
        detail = detail.get("data", detail)  # single-term responses are wrapped
        names = [t.get("name") for t in detail.get("tables", [])]
        if table in names:
            matches.append((len(names), detail))
    return min(matches, key=lambda m: m[0])[1] if matches else None


def certify(admin: Client, definitions: dict) -> tuple[int, int]:
    terms = all_terms(admin)
    certified_terms = certified_attrs = 0
    for entry in definitions["terms"]:
        term = term_for_table(admin, terms, entry["table"])
        if term is None:
            say(f"   ⚠️  no drafted term covers {entry['table']} — skipped")
            continue
        drafted = term.get("name")
        admin.call("PATCH", f"/api/terms/{term['id']}", {
            "name": entry["name"],
            "name_certified": True,
            "description": " ".join(entry["description"].split()),
            "description_certified": True,
        })
        certified_terms += 1
        say(f"   ✅ {entry['table']:<16} → {entry['name']}" + (f"  (drafted as “{drafted}”)" if drafted != entry["name"] else ""))

        _, existing = admin.call("GET", f"/api/terms/{term['id']}/sql-attributes?limit=100")
        by_name = {a["name"]: a for a in _items(existing)}
        for attr in entry.get("sql_attributes", []):
            body = {
                "name": attr["name"],
                "description": " ".join(attr["description"].split()),
                "expression": " ".join(attr["expression"].split()),
                "term_id": term["id"],
                "source": "manual",
            }
            admin.call("POST", "/api/sql-attributes/validate",
                       {"expression": body["expression"], "term_id": term["id"]})
            if attr["name"] in by_name:
                attr_id = by_name[attr["name"]]["id"]
                admin.call("PUT", f"/api/sql-attributes/{attr_id}", body)
            else:
                _, created = admin.call("POST", "/api/sql-attributes", body)
                attr_id = (created.get("data") or created)["id"]
            admin.call("PATCH", f"/api/sql-attributes/{attr_id}", {"certified": True})
            certified_attrs += 1
            say(f"      ✓ {attr['name']}")
    return certified_terms, certified_attrs


def _items(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for key in ("items", "data", "sql_attributes", "attributes"):
            if isinstance(payload.get(key), list):
                return payload[key]
    return []


def main() -> int:
    definitions = yaml.safe_load(DEFINITIONS.read_text())

    say(f"\n🧠 Seeding Auto Ontology → {APP}\n")
    wait_for_app()

    email = secret_value(AO_NS, "auto-ontology-secrets", "AUTO_ONTOLOGY_ADMIN_EMAIL")
    password = secret_value(AO_NS, "auto-ontology-secrets", "AUTO_ONTOLOGY_ADMIN_PASSWORD")
    if not email or not password:
        fail("Secret auto-ontology/auto-ontology-secrets is missing — was the cluster built with `make create`?")

    session = Client()
    session.sign_in(email, password)
    admin_token, admin_token_id = session.mint_token("ontology-seed (temporary)", days=1)
    admin = Client(admin_token)

    try:
        say("1. Semantic compilation")
        # The PUT also triggers a compile run, so only send it when it's off.
        _, flag = admin.call("GET", "/api/configurations/semantic-compilation")
        if isinstance(flag, dict) and flag.get("enabled"):
            say("   ✅ already on")
        else:
            admin.call("PUT", "/api/configurations/semantic-compilation", {"enabled": True})
            say("   ✅ on — Auto Ontology drafts the ontology from the schema")

        say("2. Agent identity")
        agent_identity(admin)

        say("3. Waiting for the draft (first run: roughly 15-45 min of model calls)")
        wait_for_compilation(admin)
        drafted = len(all_terms(admin))
        say(f"   ✅ {drafted} terms drafted from 31 MIMIC-IV tables")

        say(f"4. Certifying {DEFINITIONS.relative_to(DEFINITIONS.parent.parent)}")
        n_terms, n_attrs = certify(admin, definitions)
    finally:
        if admin_token_id:
            session.call("DELETE", f"/api/api-tokens/{admin_token_id}", ok=(200, 204, 404))

    expected = len(definitions["terms"])
    if n_terms < expected:
        fail(f"Only {n_terms} of {expected} definitions found a drafted term to attach to — "
             "see the ⚠️ lines above. The draft is there; nothing was certified for those tables.")
    say(f"\n✅ Ontology ready: {drafted} terms drafted by Auto Ontology, "
        f"{n_terms} certified with {n_attrs} reviewed SQL definitions.")
    say("   Browse it: http://localhost:3000 → Semantic graph   ·   Agents: ontology_* tools on :4000/mcp\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
