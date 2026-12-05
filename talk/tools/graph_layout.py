"""Lay out every graph slide with Graphviz, so no line crosses another or runs behind a label.

Graphviz's dot is a layered layout engine: it puts the boxes in ranks, left to right, and orders each rank to cut
crossings. Each box gets the size its text needs (the same estimate the deck builders use), so the layout keeps
room for every label. The result goes to deck/graph_layouts.json, which you commit: building the deck reads it and
needs no Graphviz. The builders refuse a graph slide whose nodes or edges changed since the last layout.

Run after you change a graph slide:  make layout   (needs Graphviz: brew install graphviz, or apt install graphviz)
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deck.content import SLIDES  # noqa: E402

OUT = ROOT / "deck" / "graph_layouts.json"
# px on the 1920 x 1080 grid. A box is its text plus padding; a term with a sub line (its certified SQL) is taller.
NODE = {"label_size": 30, "sub_size": 28, "pad_x": 30, "h": 72, "h_sub": 112}
GAPS = {"nodesep": 80, "ranksep": 120}  # between boxes in one rank; between ranks
FIT = {"w": 1664, "h": 560}  # the most a graph may take: the content width, and the body under a two-line title
EM = {"lower": 0.53, "upper": 0.68, "digit": 0.58, "space": 0.28, "other": 0.40}  # sans, as in build_deck.py
MONO_EM = 0.62
LINK_SIZE = 28  # line labels, as .glink in theme.css


def text_w(text: str, size: float) -> float:
    kind = lambda c: "lower" if c.islower() else "upper" if c.isupper() else "digit" if c.isdigit() else "space" if c == " " else "other"  # noqa: E731
    return sum(EM[kind(c)] for c in text) * size


def box_size(nd: dict) -> tuple[float, float]:
    w = text_w(nd["label"], NODE["label_size"])
    if nd.get("sub"):
        w = max(w, len(nd["sub"]) * MONO_EM * NODE["sub_size"])
    return round(w + 2 * NODE["pad_x"]), NODE["h_sub"] if nd.get("sub") else NODE["h"]


def key(s: dict) -> str:
    """What the layout depends on. The builders recompute it and stop if the slide changed after the last layout."""
    parts = [[nd["id"], nd["label"], nd.get("sub", "")] for nd in s["nodes"]] + [list(e) for e in s["edges"]]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


def ranksep(s: dict) -> float:
    """The gap between ranks: wide enough for the longest line label (drawn above the line's middle)."""
    labels = [ed[2] for ed in s["edges"] if len(ed) > 2]
    return max([s.get("ranksep", GAPS["ranksep"])] + [text_w(lab, LINK_SIZE) + 80 for lab in labels])


def dot_source(s: dict) -> str:
    # Graphviz sizes are in inches and positions in points (1/72 in): sizes in px / 72 give positions in px.
    inch = lambda px: f"{px / 72:.4f}"  # noqa: E731
    lines = [
        "graph G {",
        f"  graph [rankdir=LR, splines=line, nodesep={inch(GAPS['nodesep'])}, ranksep={inch(ranksep(s))}, pad=0];",
        '  node [shape=box, fixedsize=true, label=""];',
    ]
    for nd in s["nodes"]:
        w, h = box_size(nd)
        lines.append(f'  "{nd["id"]}" [width={inch(w)}, height={inch(h)}];')
    lines += [f'  "{ed[0]}" -- "{ed[1]}";' for ed in s["edges"]]
    return "\n".join(lines + ["}"])


def layout(s: dict) -> dict:
    out = subprocess.run(["dot", "-Tjson"], input=dot_source(s), capture_output=True, text=True, check=True).stdout
    g = json.loads(out)
    _, _, W, H = (float(v) for v in g["bb"].split(","))
    if W > FIT["w"] or H > FIT["h"]:
        raise SystemExit(f"slide {s['id']}: the layout is {W:.0f} x {H:.0f} px, more than {FIT['w']} x {FIT['h']}: "
                         "fewer nodes, shorter labels, or smaller GAPS")
    flip = lambda x, y: [round(x, 1), round(H - y, 1)]  # noqa: E731  Graphviz's y runs up; the slide's runs down
    names = [o["name"] for o in g["objects"]]
    nodes = {}
    for o in g["objects"]:
        x, y = (float(v) for v in o["pos"].split(","))
        nodes[o["name"]] = {"x": flip(x, y)[0], "y": flip(x, y)[1],
                            "w": round(float(o["width"]) * 72), "h": round(float(o["height"]) * 72)}
    labels = {(ed[0], ed[1]): ed[2] for ed in s["edges"] if len(ed) > 2}
    edges = []
    for e in g.get("edges", []):
        pts = [flip(*(float(v) for v in p.split(","))) for p in e["pos"].split()]
        # splines=line: the first and last points are where the line leaves and meets each box's border
        ed = {"a": names[e["tail"]], "b": names[e["head"]], "from": pts[0], "to": pts[-1]}
        if (ed["a"], ed["b"]) in labels:  # a short label just above the line's middle
            ed["label"] = labels[(ed["a"], ed["b"])]
            ed["label_at"] = [round((pts[0][0] + pts[-1][0]) / 2, 1), round((pts[0][1] + pts[-1][1]) / 2 - 26, 1)]
        edges.append(ed)
    return {"key": key(s), "size": [round(W), round(H)], "nodes": nodes, "edges": edges}


def main() -> None:
    if not shutil.which("dot"):
        raise SystemExit("Graphviz not found: brew install graphviz, or apt install graphviz")
    graphs = {s["id"]: layout(s) for s in SLIDES if s.get("layout") == "graph"}
    OUT.write_text(json.dumps(graphs, indent=1) + "\n")
    for sid, g in graphs.items():
        print(f"laid out {sid}: {len(g['nodes'])} boxes, {len(g['edges'])} lines, {g['size'][0]} x {g['size'][1]} px")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
