"""Export the live ontology as ontology/graph.json, for ontology.html.

    make ports && make ontology-seed
    uv run --no-project --python 3.12 ontology/export_graph.py

Reads through the public API as the agents' own viewer account (the token in
Secret kagent/ontology-agent-token), so it sees exactly what an agent sees.
Writes metadata only — terms, descriptions, certification flags, the tables
and columns each term maps to, certified SQL, and the links between terms.
No rows. Auto Ontology's drafted descriptions can still quote a few values it
profiled from the open MIMIC-IV demo (ODbL).
"""

from __future__ import annotations

import base64
import json
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

APP = "http://localhost:3000"
OUT = Path(__file__).resolve().parent / "graph.json"


def token() -> str:
    proc = subprocess.run(
        ["kubectl", "get", "secret", "ontology-agent-token", "-n", "kagent", "-o", "jsonpath={.data.token}"],
        capture_output=True, text=True,
    )
    if proc.returncode != 0 or not proc.stdout:
        raise SystemExit(f"No agent token yet: run `make ontology-seed` first. ({proc.stderr.strip()})")
    return base64.b64decode(proc.stdout).decode()


def get(path: str, tok: str):
    req = urllib.request.Request(APP + path, headers={"x-api-key": tok, "Accept": "application/json"})
    for attempt in range(5):  # the API can 500 briefly while compilation holds connections
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.load(resp)
            return body.get("data", body) if isinstance(body, dict) else body
        except urllib.error.HTTPError as exc:
            if exc.code < 500 or attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))


def items(payload) -> list[dict]:
    if isinstance(payload, list):
        return payload
    for key in ("items", "data", "attributes", "sql_attributes", "column_attributes"):
        if isinstance(payload, dict) and isinstance(payload.get(key), list):
            return payload[key]
    return []


def main() -> int:
    tok = token()
    graph = get("/api/exploration/semantic-graph?limit=500", tok)
    listed, skip = {}, 0
    while True:  # /api/terms caps limit at 100
        page = get(f"/api/terms?skip={skip}&limit=100", tok)
        batch = page.get("terms", [])
        listed.update({t["id"]: t for t in batch})
        skip += len(batch)
        if not batch or skip >= page.get("total", 0):
            break

    terms = []
    for node in graph["nodes"]:
        tid = node["id"]
        detail = get(f"/api/terms/{tid}", tok)
        columns = items(get(f"/api/terms/{tid}/column-attributes?limit=100", tok))
        sql = items(get(f"/api/terms/{tid}/sql-attributes?limit=100", tok))
        meta = listed.get(tid, {})
        terms.append({
            "id": tid,
            "name": node.get("name"),
            "description": node.get("description") or "",
            "certified": {
                "name": bool(meta.get("name_certified") or detail.get("name_certified")),
                "description": bool(meta.get("description_certified") or detail.get("description_certified")),
            },
            "tables": sorted({t.get("name") for t in detail.get("tables", []) if t.get("name")}),
            "columns": [
                {"name": c.get("name"), "description": c.get("description") or "",
                 "certified": bool(c.get("certified"))}
                for c in columns
            ],
            "sql_attributes": [
                {"name": a.get("name"), "description": a.get("description") or "",
                 "expression": a.get("expression") or a.get("sql") or "", "certified": bool(a.get("certified"))}
                for a in sql
            ],
            "related": node.get("relationship_count", 0),
        })

    links = [
        {"source": l["source"], "target": l["target"], "types": l.get("relationship_types", [])}
        for l in graph["links"]
    ]
    OUT.write_text(json.dumps({
        "source": "Auto Ontology 1.3.0 over the MIMIC-IV demo v2.2 (open, ODbL), via the agents' viewer account",
        "terms": sorted(terms, key=lambda t: t["name"] or ""),
        "links": links,
    }, indent=1) + "\n")
    certified = sum(t["certified"]["description"] for t in terms)
    print(f"{len(terms)} terms ({certified} certified), {len(links)} links → {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
