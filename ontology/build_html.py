"""Build ontology.html from ontology/graph.json and ontology/ontology.template.html.

    python3 ontology/build_html.py

Python 3.12, standard library only. The page is self-contained: CSS, script and
data are inlined, so it makes no network request and works opened as file://.
Re-run after `ontology/export_graph.py` refreshes graph.json.

The template carries a few {{COUNT}} placeholders, computed here from the data
so the prose can never drift from the graph, and one __GRAPH_JSON__ slot for
the data itself.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAPH = HERE / "graph.json"
TEMPLATE = HERE / "ontology.template.html"
OUT = HERE.parent / "ontology.html"


def counts(graph: dict) -> dict[str, str]:
    terms, links = graph["terms"], graph["links"]
    defs = [d for t in terms for d in t.get("sql_attributes", [])]
    linked = {end for link in links for end in (link["source"], link["target"])}
    values = {
        "N_TERMS": len(terms),
        "N_TABLES": len({table for t in terms for table in t.get("tables", [])}),
        "N_CERT": sum(1 for t in terms if t["certified"]["name"] and t["certified"]["description"]),
        "N_DEFS": sum(1 for d in defs if d.get("certified")),
        "N_DRAFT_DEFS": sum(1 for d in defs if not d.get("certified")),
        "N_LINKS": len(links),
        "N_COLS": sum(len(t.get("columns", [])) for t in terms),
        "N_UNLINKED": sum(1 for t in terms if t["id"] not in linked),
    }
    out = {key: str(value) for key, value in values.items()}
    out["SOURCE"] = graph.get("source", "")
    return out


def escape_html(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main() -> int:
    graph = json.loads(GRAPH.read_text(encoding="utf-8"))
    html = TEMPLATE.read_text(encoding="utf-8")

    values = counts(graph)
    for key, value in values.items():
        html = html.replace("{{" + key + "}}", escape_html(value))
    leftover = sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", html)))
    if leftover:
        print(f"unfilled placeholders in the template: {', '.join(leftover)}", file=sys.stderr)
        return 1

    if html.count("__GRAPH_JSON__") != 1:
        print("the template needs exactly one __GRAPH_JSON__ slot", file=sys.stderr)
        return 1
    # Inside <script>, "</" could close the tag early; "<\/" is the same JSON string.
    payload = json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = html.replace("__GRAPH_JSON__", payload)

    if re.search(r"""<(?:script|link|img|iframe)\b[^>]*\b(?:src|href)\s*=\s*["']?https?:""", html, re.I):
        print("the page must not load anything over the network", file=sys.stderr)
        return 1

    OUT.write_text(html, encoding="utf-8")
    summary = ", ".join(f"{k.lower()}={v}" for k, v in values.items() if k != "SOURCE")
    print(f"wrote {OUT.relative_to(HERE.parent)} ({len(html) // 1024} KiB): {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
