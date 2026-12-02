"""Render deck/content.py into one self-contained build/slides.html.

Inlines reset.css, reveal.css, the theme, reveal.js and the notes plugin. No external requests.
Usage: uv run --no-project --python 3.12 tools/build_deck.py
"""

from __future__ import annotations

import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deck.content import DECK, SLIDES  # noqa: E402
from deck.theme import THEMES  # noqa: E402

REVEAL = ROOT / "vendor" / "reveal.js-6.0.2" / "dist"
OUT = ROOT / "build" / "slides.html"
SOURCES_ON_SLIDE = 1  # the rest go in the speaker notes; override per slide with sources_on_slide


def e(text: str) -> str:
    return escape(text, quote=True)


def inline(text: str) -> str:
    """Escape text and render `backticked` spans in mono."""
    parts = re.split(r"`([^`]+)`", text)
    return "".join(f'<span class="mono">{e(p)}</span>' if i % 2 else e(p) for i, p in enumerate(parts))


def arrow_right(width: int = 72) -> str:
    w = width
    return (
        f'<svg class="arrow" width="{w}" height="24" viewBox="0 0 {w} 24" aria-hidden="true">'
        f'<line x1="0" y1="12" x2="{w - 2}" y2="12" stroke="currentColor" stroke-width="2"/>'
        f'<polyline points="{w - 13},4 {w - 2},12 {w - 13},20" fill="none" stroke="currentColor" stroke-width="2"/>'
        "</svg>"
    )


def arrow_down(height: int = 48) -> str:
    h = height
    return (
        f'<svg class="arrow down" width="24" height="{h}" viewBox="0 0 24 {h}" aria-hidden="true">'
        f'<line x1="12" y1="0" x2="12" y2="{h - 2}" stroke="currentColor" stroke-width="2"/>'
        f'<polyline points="4,{h - 13} 12,{h - 2} 20,{h - 13}" fill="none" stroke="currentColor" stroke-width="2"/>'
        "</svg>"
    )


def is_url(target: str) -> bool:
    return target.startswith("https://")


# ---------------------------------------------------------------------------------------------- layouts


def body_title(s: dict) -> str:
    chain = f" {arrow_right(44)} ".join(f"<span>{e(c)}</span>" for c in s.get("chain", []))
    return (
        f'<div class="kicker">{e(s["kicker"])}</div>'
        f'<h1 class="title">{"<br>".join(e(t) for t in s.get("title_lines", [s["title"]]))}</h1>'
        f'<p class="subtitle">{e(s["subtitle"])}</p>'
        '<div class="rule"></div>'
        f'<div class="chain">{chain}</div>'
        f'<div class="byline">{e(s["byline"])}</div>'
    )


def body_statement(s: dict) -> str:
    return f'<p class="lead">{inline(s["lead"])}</p>' if s.get("lead") else ""


SEGMENTS = {"├── ": "tee", "└── ": "elbow", "│   ": "cont", "    ": "blank"}


def tree_prefix(prefix: str) -> str:
    """Turn a box-drawing prefix into CSS-drawn connector segments, so the lines join between rows."""
    chunks = [prefix[i : i + 4] for i in range(0, len(prefix), 4)]
    return "".join(f'<span class="seg {SEGMENTS[c]}"></span>' for c in chunks)


def markers(marks: str) -> str:
    return "".join(f'<span class="marker">{e(m)}</span>' for m in marks)


def body_tree_levels(s: dict) -> str:
    rows = []
    for prefix, name, note, marks in s["tree"]:
        rows.append(
            f'<div class="t-name">{tree_prefix(prefix)}{e(name)}</div>'
            f'<div class="t-note">{markers(marks)}{inline(note)}</div>'
        )
    tree = f'<div class="tree">{"".join(rows)}</div>'
    levels = "".join(
        f'<div class="level"><div class="num">{e(n)}</div>'
        f'<div><div class="what">{inline(what)}</div><div class="when">{inline(when)}</div></div></div>'
        for n, what, when in s["levels"]
    )
    right = (
        f'<div><div class="label levels-heading">{e(s["levels_heading"])}</div>'
        f'<div class="levels">{levels}</div></div>'
    )
    return f'<div class="cols"><div>{tree}</div>{right}</div>'


def body_arrows(s: dict) -> str:
    def pill(row: list) -> str:  # an optional third item is a URL: the pill becomes a link to open while presenting
        if len(row) > 2:
            return f'<a class="pill link" href="{e(row[2])}" target="_blank" rel="noopener">{e(row[1])}</a>'
        return f'<span class="pill">{e(row[1])}</span>'

    rows = "".join(
        f'<div class="pair-label">{inline(row[0])}</div>{arrow_right(64)}<div>{pill(row)}</div>' for row in s["rows"]
    )
    halves = []
    for i, (who, then) in enumerate(s.get("split", [])):
        cls = "half on" if i == len(s["split"]) - 1 else "half"
        halves.append(f'<div class="{cls}"><div class="who">{inline(who)}</div><div class="then">{inline(then)}</div></div>')
    split = f'<div class="split">{"".join(halves)}</div>' if halves else ""
    return f'<div class="pairs">{rows}</div>{split}'


def body_cards(s: dict) -> str:
    cells = "".join(
        f'<div class="cell {e(cls)}"><div class="name">{e(name)}</div><div class="what">{inline(what)}</div></div>'
        for name, what, cls in s["cards"]
    )
    return f'<div class="grid">{cells}</div>'


def body_tree_steps(s: dict) -> str:
    rows = []
    for prefix, name, count, note in s["tree"]:
        rows.append(
            f'<div class="t-name">{tree_prefix(prefix)}{e(name)}</div>'
            f'<div class="t-count">{e(count)}</div>'
            f'<div class="t-note">{inline(note)}</div>'
        )
    tree = f'<div class="tree">{"".join(rows)}</div>'
    steps = f" {arrow_right(64)} ".join(
        f'<div class="step"><span class="n">{i}</span><span class="pill">{e(cmd)}</span></div>'
        for i, cmd in enumerate(s["steps"], 1)
    )
    result = ""
    if s.get("result"):
        label, value = s["result"]
        result = f'<div class="result">{e(label)} <span class="mono">{e(value)}</span></div>'
    return (
        f'{tree}<div class="steps"><div class="label">{e(s["steps_heading"])}</div>'
        f'<div class="steps-row">{steps}</div>{result}</div>'
    )


def body_flow(s: dict) -> str:
    ik, iv = s["input"]
    ok, ov = s["output"]
    chips = "".join(
        f'<span class="chip{" more" if t.startswith("+") else ""}">{e(t)}</span>' for t in s["targets"]
    )
    flow = (
        '<div class="flow">'
        f'<div class="box"><div class="k">{e(ik)}</div><div class="v">{inline(iv)}</div></div>'
        f"{arrow_right(72)}"
        f'<div class="box verb"><div class="k">{e(s["verb"])}</div></div>'
        f"{arrow_right(72)}"
        f'<div class="targets"><div class="label">{e(s["targets_heading"])}</div><div class="chips">{chips}</div></div>'
        f"{arrow_down(52)}"
        f'<div class="box solid outbox"><div class="k">{e(ok)}</div><div class="v">{inline(ov)}</div></div>'
        "</div>"
    )
    items = '<span class="dot">·</span>'.join(f'<span class="item">{inline(g)}</span>' for g in s.get("strip", []))
    strip = f'<div class="strip"><span class="label">{e(s.get("strip_label", ""))}</span>{items}</div>' if items else ""
    lead = f'<p class="lead">{inline(s["lead"])}</p>' if s.get("lead") else ""
    return f"{lead}{flow}{strip}"


def body_tree_map(s: dict) -> str:
    rows = []
    for prefix, name, tag, hl in s["tree"]:
        name_cls = "hl" if hl else ""
        tag_html = f'<span class="tag">{e(tag)}</span>' if tag else ""
        rows.append(f'<div class="t-name">{tree_prefix(prefix)}<span class="{name_cls}">{e(name)}</span>{tag_html}</div>')
    tree = f'<div><div class="label tree-heading">{e(s["tree_heading"])}</div><div class="tree">{"".join(rows)}</div></div>'
    maps = []
    for src, dst in s["map"]:
        if "/" not in dst:  # prose, not a path
            dst_html = f'<span class="q">{inline(dst)}</span>'
        elif " (" in dst:
            path, rest = dst.split(" (", 1)
            dst_html = f'{e(path)} <span class="q">({e(rest)}</span>'
        else:
            dst_html = e(dst)
        maps.append(f'<div class="from">{e(src)}</div>{arrow_right(64)}<div class="to">{dst_html}</div>')
    right = (
        f'<div><div class="label map-heading">{e(s["map_heading"])}</div>'
        f'<div class="map">{"".join(maps)}</div></div>'
    )
    aside = f'<div class="aside">{inline(s["aside"])}</div>' if s.get("aside") else ""
    status = f'<div class="status">{e(s["status"])}</div>' if s.get("status") else ""
    foot = f'<div class="map-foot">{aside}{status}</div>' if aside or status else ""
    return f'<div class="cols">{tree}{right}</div>{foot}'


def body_table(s: dict) -> str:
    head = "".join(f"<th>{e(c)}</th>" for c in s["columns"])
    rows = "".join(
        f'<tr><th class="label">{e(label)}</th><td>{inline(a)}</td><td>{inline(b)}</td></tr>' for label, a, b in s["rows"]
    )
    cls = "compare accent-last" if s.get("accent_last") else "compare"
    return f'<table class="{cls}"><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table>'


def body_claims(s: dict) -> str:
    parts = [f'<div class="label hd">{e(s.get("claims_heading", ""))}</div>']
    for i, (claim, back) in enumerate(s["claims"], 1):
        if i > 1:
            parts.append('<div class="row-rule"></div>')
        parts.append(f'<div class="num">{i}</div><div class="claim">{inline(claim)}</div><div class="back">{inline(back)}</div>')
    return f'<div class="claims">{"".join(parts)}</div>'


def body_summary(s: dict) -> str:
    rows = "".join(
        f'<div class="summary-row"><div class="term">{e(t)}</div><div class="meta">{e(m)}</div><div class="qual">{inline(q)}</div></div>'
        for t, m, q in s["rows"]
    )
    example = ""
    if s.get("example_path"):
        example = (
            f'<div class="example"><span class="label">{e(s.get("example_label", ""))}</span>'
            f'<span class="path">{e(s["example_path"])}</span><span class="note">{inline(s.get("example_note", ""))}</span></div>'
        )
    return f'<div class="summary">{rows}</div>{example}'


def body_spectrum(s: dict) -> str:
    """One labelled axis with two end terms, equal stops under hairlines, and an optional one-line caption."""
    left, right = s["ends"]
    track = (
        f'<div class="track"><span class="end">{e(left)}</span>'
        f'<div class="line"><span class="bar"></span>{arrow_right(30)}</div>'
        f'<span class="end">{e(right)}</span></div>'
    )

    def examples(ex: str) -> str:  # one item per line, so no separator dangles at a line end
        return "".join(f'<span class="item">{inline(x)}</span>' for x in ex.split(" · "))

    stops = "".join(
        f'<div class="stop"><div class="who">{e(who)}</div><div class="ex">{examples(ex)}</div></div>'
        for who, ex in s["stops"]
    )
    caption = f'<p class="caption">{inline(s["caption"])}</p>' if s.get("caption") else ""
    cols = f"grid-template-columns: repeat({len(s['stops'])}, 1fr)"
    return (
        f'<div class="spectrum"><div class="label axis-label">{e(s["axis"])}</div>{track}'
        f'<div class="stops" style="{cols}">{stops}</div>{caption}</div>'
    )


def caption_html(s: dict) -> str:
    return f'<p class="cap">{inline(s["caption"])}</p>' if s.get("caption") else ""


def body_points(s: dict) -> str:
    """Two to four large lines under hairlines, optionally numbered, and an optional quote caption."""
    rows = "".join(
        f'<div class="point">{f"<div class=num>{i}</div>" if s.get("numbered") else ""}<div class="text">{inline(t)}</div></div>'
        for i, t in enumerate(s["points"], 1)
    )
    cls = "points numbered" if s.get("numbered") else "points"
    return f'<div class="{cls}">{rows}</div>{caption_html(s)}'


def body_process(s: dict) -> str:
    """Steps left to right with arrows between the headings and a short line under each."""
    n, gap = len(s["steps"]), 72
    colw = (1664 - gap * (n - 1)) / n
    cells = "".join(
        f'<div class="pstep"><div class="phead">{e(name)}</div><div class="ptext">{inline(text)}</div></div>'
        for name, text in s["steps"]
    )
    # Arrows sit in the gaps, outside every column, so no column overflows.
    arrows = "".join(
        f'<span class="parrow" style="left:{(i + 1) * colw + i * gap + 12:.0f}px">{arrow_right(gap - 24)}</span>' for i in range(n - 1)
    )
    return f'<div class="process" style="grid-template-columns: repeat({n}, 1fr)">{cells}{arrows}</div>{caption_html(s)}'


CONVERGE = {"box_w": 520, "box_h": 96, "pitch": 124, "join_x": 640, "out_x": 732}  # px from the left margin


def body_converge(s: dict) -> str:
    """Inputs stacked on the left, joined by a bracket into one outcome box; phrases underneath."""
    g = CONVERGE
    n = len(s["inputs"])
    mids = [i * g["pitch"] + g["box_h"] / 2 for i in range(n)]
    top, bottom, mid = mids[0], mids[-1], (mids[0] + mids[-1]) / 2
    height = (n - 1) * g["pitch"] + g["box_h"]
    boxes = "".join(
        f'<div class="cin" style="top:{i * g["pitch"]}px;width:{g["box_w"]}px;height:{g["box_h"]}px">{inline(t)}</div>'
        for i, t in enumerate(s["inputs"])
    )
    lines = "".join(f'<line x1="{g["box_w"]}" y1="{y}" x2="{g["join_x"]}" y2="{y}"/>' for y in mids)
    lines += f'<line x1="{g["join_x"]}" y1="{top}" x2="{g["join_x"]}" y2="{bottom}"/>'
    lines += f'<line x1="{g["join_x"]}" y1="{mid}" x2="{g["out_x"] - 14}" y2="{mid}"/>'
    head = f'<polyline points="{g["out_x"] - 26},{mid - 8} {g["out_x"] - 14},{mid} {g["out_x"] - 26},{mid + 8}"/>'
    svg = f'<svg class="cjoin" width="{g["out_x"]}" height="{height}" aria-hidden="true">{lines}{head}</svg>'
    out_h = 200
    out = f'<div class="cout" style="left:{g["out_x"]}px;top:{mid - out_h / 2}px;height:{out_h}px">{inline(s["outcome"])}</div>'
    phrases = "".join(f'<div class="phrase">{inline(p)}</div>' for p in s.get("phrases", []))
    strip = f'<div class="phrases" style="grid-template-columns: repeat({len(s["phrases"])}, 1fr)">{phrases}</div>' if phrases else ""
    return f'<div class="converge" style="height:{height}px">{boxes}{svg}{out}</div>{strip}'


def two_way_arrow(width: int) -> str:
    w = width
    return (
        f'<svg class="arrow two-way" width="{w}" height="24" viewBox="0 0 {w} 24" aria-hidden="true">'
        f'<line x1="2" y1="12" x2="{w - 2}" y2="12" stroke="currentColor" stroke-width="2"/>'
        f'<polyline points="13,4 2,12 13,20" fill="none" stroke="currentColor" stroke-width="2"/>'
        f'<polyline points="{w - 13},4 {w - 2},12 {w - 13},20" fill="none" stroke="currentColor" stroke-width="2"/>'
        "</svg>"
    )


def body_versus(s: dict) -> str:
    """Two columns of short items with a labelled two-way arrow between them, and an optional dashed note."""
    def col(heading: str, items: list) -> str:
        rows = "".join(f'<div class="vitem">{inline(t)}</div>' for t in items)
        return f'<div class="vcol"><div class="vhead">{e(heading)}</div>{rows}</div>'

    (lh, litems), (rh, ritems) = s["left"], s["right"]
    link = f'<div class="vlink"><div class="vlabel">{e(s.get("link", ""))}</div>{two_way_arrow(300)}</div>'
    note = f'<div class="vnote"><span class="status">{e(s["note"])}</span></div>' if s.get("note") else ""
    return f'<div class="versus">{col(lh, litems)}{link}{col(rh, ritems)}</div>{note}'


def body_question(s: dict) -> str:
    """One prominent question, a short chain of steps, a strong line and an optional smaller line."""
    chain = f" {arrow_right(56)} ".join(f'<span class="cstep">{e(c)}</span>' for c in s.get("chain", []))
    parts = [f'<p class="q">{inline(s["question"])}</p>']
    if chain:
        parts.append(f'<div class="qchain">{chain}</div>')
    if s.get("line"):
        parts.append(f'<p class="qline">{inline(s["line"])}</p>')
    if s.get("small"):
        parts.append(f'<p class="qsmall">{inline(s["small"])}</p>')
    return "".join(parts)


LAYOUTS = {
    "title": body_title,
    "points": body_points,
    "process": body_process,
    "converge": body_converge,
    "versus": body_versus,
    "question": body_question,
    "statement": body_statement,
    "arrows": body_arrows,
    "cards": body_cards,
    "tree-levels": body_tree_levels,
    "tree-steps": body_tree_steps,
    "flow": body_flow,
    "tree-map": body_tree_map,
    "table": body_table,
    "spectrum": body_spectrum,
    "claims": body_claims,
    "summary": body_summary,
}

# ---------------------------------------------------------------------------------------------- slide


def source_line(sources: list, shown: int = SOURCES_ON_SLIDE, label: str = "Source") -> str:
    if not sources:
        return ""
    bits = []
    for name, target in sources[:shown]:
        if is_url(target):
            bits.append(f'<a href="{e(target)}" target="_blank" rel="noopener">{e(name)}</a>')
        else:
            bits.append(f'<span class="src-path">{e(name)}</span>')
    return f'<footer class="source"><span class="src-label">{e(label)}</span>{"<span class=sep>·</span>".join(bits)}</footer>'


def notes_html(s: dict) -> str:
    paras = "".join(f"<p>{e(p)}</p>" for p in s["notes"])
    if s.get("sources"):
        items = "".join(f"<li>{e(label)}: {e(target)}</li>" for label, target in s["sources"])
        paras += f"<p>Sources:</p><ul>{items}</ul>"
    return f'<aside class="notes">{paras}</aside>'


def render_slide(s: dict) -> str:
    layout = s["layout"]
    if layout not in LAYOUTS:
        raise SystemExit(f"slide {s['id']}: unknown layout {layout!r}; known: {', '.join(LAYOUTS)}")
    if layout == "title":
        head = ""
    else:
        sub = f'<span class="title-sub">{inline(s["lead"])}</span>' if layout == "cards" and s.get("lead") else ""
        title = "<br>".join(e(t) for t in s.get("title_lines", [s["title"]]))
        head = f'<div class="kicker">{e(s["kicker"])}</div><h2 class="title">{title}{sub}</h2>'
    body = LAYOUTS[layout](s)
    factual = "true" if s.get("factual") else "false"
    state = ' data-state="is-title"' if layout == "title" else ""
    sources = s.get("sources", [])
    return (
        f'<section class="s-{e(s["id"])} l-{e(layout)}" data-id="{e(s["id"])}" data-factual="{factual}"{state}>'
        f"{head}{body}{source_line(sources, s.get('sources_on_slide', SOURCES_ON_SLIDE), s.get('sources_label', 'Source'))}{notes_html(s)}</section>"
    )


def theme_vars() -> str:
    def block(sel: str, tokens: dict) -> str:
        body = "".join(f"--{k.replace('_', '-')}:{v};" for k, v in tokens.items())
        return f"{sel}{{{body}}}"

    return block(":root", THEMES["light"]) + block("html.theme-dark", THEMES["dark"])


def safe_inline_js(js: str) -> str:
    if "</script" in js.lower():
        raise SystemExit("refusing to inline JS that contains </script")
    return js


def build() -> Path:
    reset = (REVEAL / "reset.css").read_text()
    reveal_css = (REVEAL / "reveal.css").read_text()
    theme_css = (ROOT / "deck" / "theme.css").read_text()
    reveal_js = safe_inline_js((REVEAL / "reveal.js").read_text())
    notes_js = safe_inline_js((REVEAL / "plugin" / "notes.js").read_text())

    slides = "\n".join(render_slide(s) for s in SLIDES)
    init = (
        "Reveal.initialize({width:1920,height:1080,margin:0,minScale:0.1,maxScale:3,center:false,"
        "controls:false,"
        "progress:true,slideNumber:'c/t',hash:true,transition:'fade',transitionSpeed:'fast',"
        "backgroundTransition:'none',plugins:[RevealNotes]});"
    )
    html = f"""<!doctype html>
<html lang="{e(DECK.get("lang", "en-GB"))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(DECK.get("title") or SLIDES[0]["title"])}</title>
<script>if (/[?&]theme=dark(&|$)/.test(location.search)) document.documentElement.classList.add('theme-dark');</script>
<style>{reset}</style>
<style>{reveal_css}</style>
<style>{theme_vars()}
{theme_css}</style>
</head>
<body>
<div class="reveal"><div class="slides">
{slides}
</div></div>
<script>{reveal_js}</script>
<script>{notes_js}</script>
<script>{init}</script>
</body>
</html>
"""
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html)
    return OUT


if __name__ == "__main__":
    path = build()
    print(f"built {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KiB, {len(SLIDES)} slides)")
