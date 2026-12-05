"""Render deck/content.py into one self-contained build/slides.html.

Inlines reset.css, reveal.css, the theme, reveal.js and the notes plugin. No external requests.
Usage: uv run --no-project --python 3.12 tools/build_deck.py
"""

from __future__ import annotations

import json
import math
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
CONTENT_W = 1664  # the 1920 px slide minus the 128 px side margins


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
        f'<span class="chip{" more" if t.startswith("+") else ""}">{inline(t)}</span>' for t in s["targets"]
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


HIT = re.compile(r"^[●○]+$")  # a hit-grid cell: one mark per run, ● matched, ○ missed, in run order
HIT_D, HIT_GAP = 40, 16  # px: mark diameter and the gap between marks (theme.css sizes the row to match)


def hit_marks(marks: str) -> str:
    """One run per mark, drawn as SVG circles (filled = matched, ring = missed), so no font decides their size."""
    r, n = HIT_D / 2, len(marks)
    w = n * HIT_D + (n - 1) * HIT_GAP
    circles = "".join(
        f'<circle class="{"hit" if m == "●" else "miss"}" cx="{r + k * (HIT_D + HIT_GAP)}" cy="{r}" r="{r - 2 if m == "○" else r}"/>'
        for k, m in enumerate(marks)
    )
    label = f"{marks.count('●')} of {n} runs matched"
    return f'<svg class="hits" width="{w}" height="{HIT_D}" role="img" aria-label="{label}">{circles}</svg>'


def body_table(s: dict) -> str:
    """Two columns compared row by row. Cells that are all ●/○ marks make a hit grid (one mark per run, row labels
    in serif). With reveal: True the second column (header and cells) comes on the next press."""
    reveal = bool(s.get("reveal"))
    hits = all(HIT.match(a) and HIT.match(b) for _, a, b in s["rows"])
    cell = hit_marks if hits else inline
    second = step_attrs("col2", 2, reveal)
    corner = ""
    if hits and s.get("legend"):  # [matched, missed]: what a filled mark and a ring mean, in the empty corner cell
        corner = "".join(f'<span class="hleg">{hit_marks(m)}{e(t)}</span>' for m, t in zip("●○", s["legend"]))
    head = f'<th class="hcorner">{corner}</th><th>{e(s["columns"][0])}</th><th{second}>{e(s["columns"][1])}</th>'
    rows = "".join(
        f'<tr><th class="label">{e(label)}</th><td>{cell(a)}</td><td{second}>{cell(b)}</td></tr>' for label, a, b in s["rows"]
    )
    cls = "compare" + (" accent-last" if s.get("accent_last") else "") + (" hitgrid" if hits else "")
    return f'<table class="{cls}"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'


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


def step_attrs(classes: str, step: int, reveal: bool, custom: bool = False) -> str:
    """The class attribute (and fragment index) for a part that appears at reveal step `step` (1-based).

    Step 1 is on screen when the slide opens; each later step is one press of the arrow key, as a reveal.js
    fragment. Parts that share a step share a fragment index. Google Slides gets one page per step, so the two
    renderers agree. `custom` keeps the part on screen and only toggles .visible, for a CSS change of state.
    """
    if not reveal or step <= 1:
        return f' class="{classes}"'
    extra = " fragment custom" if custom else " fragment"
    return f' class="{classes}{extra}" data-fragment-index="{step - 2}"'


def reveal_at(s: dict, key: str) -> list[int]:
    """The reveal step of each item in s[key] (bars or process steps): s["reveal_at"] groups them, e.g. [1, 1, 2]
    shows the first two together and the third on the next press; by default each item is its own step."""
    n = len(s[key])
    at = s.get("reveal_at") or list(range(1, n + 1))
    need(len(at) == n and set(at) == set(range(1, max(at) + 1)), s, "reveal_at: one step per item, steps 1..k with no gaps")
    return at


def caption_html(s: dict, attrs: str = ' class="cap"') -> str:
    return f'<p{attrs}>{inline(s["caption"])}</p>' if s.get("caption") else ""


def body_points(s: dict) -> str:
    """Two to four large lines under hairlines, optionally numbered, and an optional quote caption."""
    rows = "".join(
        f'<div class="point">{f"<div class=num>{i}</div>" if s.get("numbered") else ""}<div class="text">{inline(t)}</div></div>'
        for i, t in enumerate(s["points"], 1)
    )
    cls = "points numbered" if s.get("numbered") else "points"
    return f'<div class="{cls}">{rows}</div>{caption_html(s)}'


def body_process(s: dict) -> str:
    """Steps left to right with arrows between the headings and a short line under each.

    With reveal: True the steps appear one at a time; each arrow comes with the step it points to, and the
    caption with the last step.
    """
    n, gap, reveal = len(s["steps"]), 72, bool(s.get("reveal"))
    colw = (CONTENT_W - gap * (n - 1)) / n
    at = reveal_at(s, "steps")
    cells = "".join(
        f'<div{step_attrs("pstep", at[i - 1], reveal)}><div class="phead">{e(name)}</div><div class="ptext">{inline(text)}</div></div>'
        for i, (name, text) in enumerate(s["steps"], 1)
    )
    # Arrows sit in the gaps, outside every column, so no column overflows; each comes with the step it points to.
    arrows = "".join(
        f'<span{step_attrs("parrow", at[i + 1], reveal)} style="left:{(i + 1) * colw + i * gap + 12:.0f}px">{arrow_right(gap - 24)}</span>'
        for i in range(n - 1)
    )
    cap = caption_html(s, step_attrs("cap", max(at), reveal))
    # .pbody centres the row (and caption) in the space between the title and the source line.
    return f'<div class="pbody"><div class="process" style="grid-template-columns: repeat({n}, 1fr)">{cells}{arrows}</div>{cap}</div>'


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


# ---------------------------------------------------------------------------------------------- charts
# bars, dots and graph draw inline SVG at 1:1 (no viewBox scaling), so a font size in theme.css is the size on
# the slide. Text that has to stay clear of another mark carries data-solid (and data-owner: parts with the same
# owner may touch); tools/shoot.py fails a slide where two solid parts overlap or chart text leaves its chart.

# Average advance widths in em, for sizing a label column before the browser lays it out. Generous on purpose;
# shoot.py measures the real text and fails the slide if a label still runs into the plot.
EM = {
    "serif": {"lower": 0.50, "upper": 0.70, "digit": 0.60, "space": 0.26, "other": 0.50},
    "sans": {"lower": 0.53, "upper": 0.68, "digit": 0.58, "space": 0.28, "other": 0.40},
}


def text_w(text: str, size: float, face: str = "serif") -> float:
    em = EM[face]
    kind = lambda c: "lower" if c.islower() else "upper" if c.isupper() else "digit" if c.isdigit() else "space" if c == " " else "other"  # noqa: E731
    return sum(em[kind(c)] for c in text) * size


def body_height(s: dict) -> float:
    """Roughly the height left for a chart between the title and the source line (see .cbody in theme.css)."""
    lines = len(s["title_lines"]) if s.get("title_lines") else max(1, math.ceil(text_w(s["title"], 72) * 1.05 / 1560))
    return 1080 - 104 - 50 - lines * 72 * 1.08 - 64 - 128  # padding, kicker, title lines, title margin, footer room


def need(cond: bool, s: dict, msg: str) -> None:
    if not cond:
        raise SystemExit(f"slide {s.get('id')}: {msg}")


def bar_path(x: float, y: float, w: float, h: float, r: float = 6) -> str:
    """A bar from a square baseline at x to a rounded data end at x + w."""
    r = min(r, w, h / 2)
    return (
        f"M{x:.1f},{y:.1f}H{x + w - r:.1f}A{r:.1f},{r:.1f} 0 0 1 {x + w:.1f},{y + r:.1f}"
        f"V{y + h - r:.1f}A{r:.1f},{r:.1f} 0 0 1 {x + w - r:.1f},{y + h:.1f}H{x:.1f}Z"
    )


BARS = {"label_size": 40, "note_size": 28, "value_gap": 20, "value_room": 230, "label_gap": 56, "thick": 48,
        "tick_gap": 34, "tick_room": 60}  # px; type sizes match theme.css


def body_bars(s: dict) -> str:
    """Two to four horizontal bars on one labelled scale: label (and an optional note under it) on the left, the bar
    from a zero baseline, its value at the end, hairline gridlines at the ticks and their labels under the bars, and
    the axis title (what is counted) under those. No track behind a bar: a track reads as "out of" a maximum.

    With reveal: True the bars appear one at a time, top to bottom (the first is on screen when the slide opens).
    An optional caption sits under the axis title and appears with the last bar.
    """
    bars, sc, g, reveal = s["bars"], s["scale"], BARS, bool(s.get("reveal"))
    n, hi, ticks = len(bars), s["scale"]["max"], s["scale"].get("ticks", [])
    need(2 <= n <= 4, s, f"bars: {n} bars, want 2 to 4")
    need(hi > 0 and all(0 <= b["value"] <= hi for b in bars), s, f"bars: every value must lie in 0..{hi}")
    need(all(0 <= v <= hi for v, _ in ticks), s, "bars: a tick lies outside the scale")
    pitch = 150 if n == 2 else 128 if n == 3 else 108
    widths = [max(text_w(b["label"], g["label_size"]), text_w(b.get("note", ""), g["note_size"], "sans")) for b in bars]
    x0 = round(min(max(max(widths) + g["label_gap"], 200), 800))
    plot = CONTENT_W - x0 - g["value_room"]
    X = lambda v: x0 + plot * v / hi  # noqa: E731
    plot_h = n * pitch
    grid = "".join(f'<line class="bgrid" x1="{X(v):.1f}" y1="0" x2="{X(v):.1f}" y2="{plot_h}"/>' for v, _ in ticks if v)
    labels = "".join(
        f'<text class="btick" x="{X(v):.1f}" y="{plot_h + g["tick_gap"]}" data-solid data-owner="axis">{e(t)}</text>'
        for v, t in ticks
    )
    at = reveal_at(s, "bars")
    rows = []
    for i, b in enumerate(bars):
        cy = i * pitch + pitch / 2
        w = plot * b["value"] / hi
        fill = f'<path class="bfill" d="{bar_path(x0, cy - g["thick"] / 2, w, g["thick"], 4)}"/>' if w > 0 else ""
        note = b.get("note")
        label_y = cy - 20 if note else cy
        note_svg = (f'<text class="bnote" x="0" y="{cy + 26:.1f}" data-solid data-owner="label{i}">{e(note)}</text>'
                    if note else "")
        rows.append(
            f'<g{step_attrs("bar accent" if b.get("accent") else "bar", at[i], reveal)}>'
            f'<text class="blabel" x="0" y="{label_y:.1f}" data-solid data-owner="label{i}">{e(b["label"])}</text>{note_svg}'
            f'{fill}<text class="bvalue" x="{x0 + w + g["value_gap"]:.1f}" y="{cy:.1f}" data-solid data-owner="bar{i}">'
            f'{e(b.get("text", str(b["value"])))}</text></g>'
        )
    height = plot_h + g["tick_room"]
    base = f'<line class="bbase" x1="{x0}" y1="0" x2="{x0}" y2="{plot_h}"/>'
    svg = (
        f'<svg class="chart bars chart-box" width="{CONTENT_W}" height="{height}" viewBox="0 0 {CONTENT_W} {height}"'
        f' overflow="visible">{grid}{base}{labels}{"".join(rows)}</svg>'
    )
    axis = f'<p class="bars-axis" style="margin-left:{x0}px">{inline(s["axis"])}</p>' if s.get("axis") else ""
    return f'<div class="cbody">{svg}{axis}{caption_html(s, step_attrs("cap", max(at), reveal))}</div>'


# r: dot radius; offset: centre of the first dot from the row's centre line; stack: vertical step between runs that
# would overlap; tally: room at the right for "0/3 → 2/3". Three stacked runs reach offset + 2 * stack + r = 41 px
# from the centre line, inside half of a 90 px row, so stacks in neighbouring rows keep a gap.
DOTS = {"label_size": 36, "label_gap": 64, "right": 40, "head": 64, "r": 12, "offset": 13, "stack": 8,
        "axis_room": 64, "tally": 210}
DOT_STYLES = ("muted", "accent")


def stack_levels(xs: list[float], min_dx: float) -> list[int]:
    """A level (0 = nearest the row's centre line) for each dot, so dots of one series that would overlap stack away
    from the centre line instead of moving sideways. Every dot keeps its true x: equal answers sit exactly on top of
    each other's position, and a dot is off the target line only when its answer is."""
    levels = [0] * len(xs)
    placed: list[tuple[float, int]] = []
    for i in sorted(range(len(xs)), key=xs.__getitem__):
        lvl = 0
        while any(abs(xs[i] - x) < min_dx and lv == lvl for x, lv in placed):
            lvl += 1
        levels[i] = lvl
        placed.append((xs[i], lvl))
    return levels


def dot(cls: str, cx: float, cy: float, r: float) -> str:
    # A hollow (muted) dot draws its 4 px ring inside the radius, so both styles have the same outer size.
    rr = r - 2 if cls == "muted" else r
    return f'<circle class="dot {cls}" cx="{cx:.1f}" cy="{cy:.1f}" r="{rr}"/>'


def body_dots(s: dict) -> str:
    """A strip plot: one row per question, every run a dot on a (log) ratio axis, against a target line at 1.

    Series 1 sits just above each row's centre line, series 2 just below. Every dot is drawn at its true value;
    runs that would overlap stack away from the centre line (see stack_levels). Optional per row: "matched":
    [series 1, series 2] runs that matched, shown at the right as "0/3 → 2/3". Optional "axis": a short line naming
    the axis, top left. With reveal: True series 1 opens alone and series 2 (with its legend entry and the tally's
    second number) comes on the next press.
    """
    g, reveal = DOTS, bool(s.get("reveal"))
    series, rows, sc = s["series"], s["rows"], s["scale"]
    need(len(series) == 2 and all(st in DOT_STYLES for _, st in series), s, "dots: series must be two [name, 'muted'|'accent'] pairs")
    need(3 <= len(rows) <= 5, s, f"dots: {len(rows)} rows, want 3 to 5")
    need(all(len(r["values"]) == 2 for r in rows), s, "dots: each row needs one list of values per series")
    lo, hi, log = sc["min"], sc["max"], bool(sc.get("log"))
    need(0 < lo < 1 < hi if log else lo < 1 < hi, s, "dots: the scale must span the target at 1 (and be > 0 when log)")
    ticks = sc.get("ticks", [])
    need(all(lo <= v <= hi for v, _ in ticks), s, "dots: a tick lies outside the scale")
    tally = any("matched" in r for r in rows)
    need(not tally or all(len(r.get("matched", [])) == 2 for r in rows), s, "dots: matched needs two counts on every row")

    x0 = round(min(max(max(text_w(r["label"], g["label_size"]) for r in rows) + g["label_gap"], 240), 760))
    plot = CONTENT_W - x0 - g["right"] - (g["tally"] if tally else 0)

    def X(v: float) -> float:
        v = min(max(v, lo), hi)
        t = (math.log(v) - math.log(lo)) / (math.log(hi) - math.log(lo)) if log else (v - lo) / (hi - lo)
        return x0 + t * plot

    n = len(rows)
    # Rows give way to a 2-line title, but never below the 90 px that three stacked runs per series need.
    row_h = min(110, max(90, int((body_height(s) - g["head"] - g["axis_room"]) / n)))
    top, bottom = g["head"], g["head"] + n * row_h
    height = bottom + g["axis_room"]
    grid = "".join(f'<line class="dgrid" x1="{X(v):.1f}" y1="{top}" x2="{X(v):.1f}" y2="{bottom}"/>' for v, _ in ticks if v != 1)
    axis = f'<line class="daxis" x1="{x0}" y1="{bottom}" x2="{x0 + plot}" y2="{bottom}"/>'
    tick_marks = "".join(f'<line class="daxis" x1="{X(v):.1f}" y1="{bottom}" x2="{X(v):.1f}" y2="{bottom + 10}"/>' for v, _ in ticks)
    tick_text = "".join(
        f'<text class="dtick" x="{X(v):.1f}" y="{bottom + 42}" data-solid>{e(t)}</text>' for v, t in ticks
    )
    target = (
        f'<line class="dtarget" x1="{X(1):.1f}" y1="{top - 10}" x2="{X(1):.1f}" y2="{bottom}"/>'
        f'<text class="dtarget-label" x="{X(1):.1f}" y="{top - 30}" data-solid>{e(s.get("target", ""))}</text>'
    )
    labels, guides, layers, tallies = [], [], [[], []], []
    for i, row in enumerate(rows):
        cy = top + (i + 0.5) * row_h
        labels.append(f'<text class="dlabel" x="0" y="{cy:.1f}" data-solid data-owner="label{i}">{e(row["label"])}</text>')
        if i % 2 == 0:  # a faint band behind every other row groups each row's two series
            guides.append(f'<rect class="dband" x="{x0}" y="{cy - row_h / 2:.1f}" width="{plot}" height="{row_h}"/>')
        guides.append(f'<line class="dguide" x1="{x0}" y1="{cy:.1f}" x2="{x0 + plot}" y2="{cy:.1f}"/>')
        for k, values in enumerate(row["values"]):
            side = -1 if k == 0 else 1  # series 1 stacks up from just above the centre line, series 2 down from below
            xs = [X(v) for v in values]
            for x, lvl in zip(xs, stack_levels(xs, 2 * g["r"] - 2)):
                layers[k].append(dot(series[k][1], x, cy + side * (g["offset"] + lvl * g["stack"]), g["r"]))
        if tally:
            (a, b), runs = row["matched"], [len(v) for v in row["values"]]
            second = f'<tspan{step_attrs("t2", 2, reveal)}> → {b}/{runs[1]}</tspan>'
            tallies.append(
                f'<text class="dtally" x="{CONTENT_W}" y="{cy:.1f}" data-solid data-owner="tally{i}">'
                f'<tspan class="t1">{a}/{runs[0]}</tspan>{second}</text>'
            )
    plot_box = f'<rect class="dplot" x="{x0}" y="{top}" width="{plot}" height="{bottom - top}" data-solid data-owner="plot"/>'
    dots_svg = "".join(f'<g{step_attrs("dseries", k + 1, reveal)}>{"".join(layer)}</g>' for k, layer in enumerate(layers))
    # The axis name sits top left, over the label column, level with the target's label.
    axis_title = f'<text class="daxis-title" x="0" y="{top - 30}" data-solid>{e(s["axis"])}</text>' if s.get("axis") else ""
    svg = (
        f'<svg class="chart dots" width="{CONTENT_W}" height="{height}" viewBox="0 0 {CONTENT_W} {height}" overflow="visible"'
        f'>{plot_box}{"".join(g for g in guides if "dband" in g)}{grid}{"".join(g for g in guides if "dband" not in g)}'
        f'{axis}{tick_marks}{target}{axis_title}{"".join(labels)}{tick_text}'
        f'{"".join(tallies)}{dots_svg}</svg>'
    )
    legend = "".join(
        f'<span{step_attrs("ditem", k + 1, reveal)} data-solid><svg class="swatch" width="36" height="36" aria-hidden="true">'
        f'{dot(style, 18, 18, g["r"])}</svg>{e(name)}</span>'
        for k, (name, style) in enumerate(series)
    )
    return f'<div class="cbody"><div class="dots-box chart-box"><div class="dlegend">{legend}</div>{svg}</div></div>'


LANES = {"size": 32, "pad_x": 28, "chip_h": 80, "gap": 72, "label_h": 60, "lane_gap": 56, "loop_drop": 64,
         "loop_label": 64}  # px; type sizes match theme.css
CHIP_STYLES = ("plain", "muted", "accent")


def lane_steps(lane: dict) -> list[tuple[str, str]]:
    """A step is "text" (plain) or ["text", "muted" | "accent"]."""
    return [(st, "plain") if isinstance(st, str) else (st[0], st[1]) for st in lane["steps"]]


def body_lanes(s: dict) -> str:
    """One to three rows of steps (chips joined by arrows), each with an optional label above it. Columns line up
    across rows (unless "align": False), so two ways of doing the same job can be read step against step. A chip is plain, muted (dashed
    outline: a guess, a step that goes wrong) or accent (the step the ontology adds). An optional loop draws an
    arrow from one chip back to an earlier one under its row, with a short label.

    With reveal: True the rows appear one at a time (the first is on screen when the slide opens); the caption
    comes with the last row.
    """
    g, reveal, lanes = LANES, bool(s.get("reveal")), s["lanes"]
    need(1 <= len(lanes) <= 3, s, f"lanes: {len(lanes)} rows, want 1 to 3")
    rows = [lane_steps(lane) for lane in lanes]
    for row in rows:
        need(2 <= len(row) <= 6 and all(st in CHIP_STYLES for _, st in row), s, "lanes: 2 to 6 steps, styles plain/muted/accent")
    chip_w = lambda text: text_w(text, g["size"], "sans") + 2 * g["pad_x"]  # noqa: E731
    if s.get("align", True):  # one column grid for every row, so steps line up across rows
        ncol = max(len(r) for r in rows)
        cw = [max(chip_w(r[c][0]) for r in rows if c < len(r)) for c in range(ncol)]
        widths = [cw[:len(r)] for r in rows]
    else:  # each row sized to its own steps
        widths = [[chip_w(text) for text, _ in r] for r in rows]
    starts = [[sum(w[:c]) + c * g["gap"] for c in range(len(w))] for w in widths]
    width = max(x[-1] + w[-1] for x, w in zip(starts, widths))
    need(width <= CONTENT_W, s, f"lanes: the steps need {width:.0f} px, more than {CONTENT_W}; shorten them")
    loop = s.get("loop")
    label_h = g["label_h"] if any(lane.get("label") for lane in lanes) else 0
    parts, y = [], 0
    for k, (lane, row) in enumerate(zip(lanes, rows)):
        own = f'data-solid data-owner="lane{k}"'
        out = []
        if lane.get("label"):
            out.append(f'<text class="llabel" x="0" y="{y + 22}" {own}>{e(lane["label"])}</text>')
        cy = y + label_h + g["chip_h"] / 2
        xs, colw = starts[k], widths[k]
        for c, (text, style) in enumerate(row):
            x, w = xs[c], colw[c]
            out.append(f'<g class="lchip {style}"><rect x="{x}" y="{cy - g["chip_h"] / 2}" width="{w}" height="{g["chip_h"]}"'
                       f' rx="16" {own}/><text x="{x + w / 2}" y="{cy}" {own}>{e(text)}</text></g>')
            if c + 1 < len(row):
                a, b = x + w + 12, xs[c + 1] - 12
                out.append(f'<path class="larrow" d="M{a},{cy}H{b}M{b - 12},{cy - 8}L{b},{cy}L{b - 12},{cy + 8}"/>')
        bottom = y + label_h + g["chip_h"]
        if loop and loop.get("lane", 0) == k:
            fx, tx = xs[loop["from"]] + colw[loop["from"]] / 2, xs[loop["to"]] + colw[loop["to"]] / 2
            ly = bottom + g["loop_drop"]
            out.append(f'<path class="larrow" d="M{fx},{bottom + 8}V{ly}H{tx}V{bottom + 10}'
                       f'M{tx - 8},{bottom + 22}L{tx},{bottom + 10}L{tx + 8},{bottom + 22}"/>')
            if loop.get("label"):
                out.append(f'<text class="lloop" x="{(fx + tx) / 2}" y="{ly + 34}" {own}>{e(loop["label"])}</text>')
            bottom = ly + g["loop_label"]
        parts.append(f'<g{step_attrs("lane", k + 1, reveal)}>{"".join(out)}</g>')
        y = bottom + g["lane_gap"]
    height = y - g["lane_gap"]
    svg = (f'<svg class="chart lanes chart-box" width="{CONTENT_W}" height="{height:.0f}" viewBox="0 0 {CONTENT_W} {height:.0f}"'
           f' overflow="visible">{"".join(parts)}</svg>')
    return f'<div class="cbody">{svg}{caption_html(s, step_attrs("cap", len(lanes), reveal))}</div>'


GRAPH_LAYOUTS = ROOT / "deck" / "graph_layouts.json"  # written by tools/graph_layout.py (Graphviz)
NODE_KINDS = ("certified", "drafted", "plain")  # plain: a neutral box, before signed vs draft is introduced


def graph_layout(s: dict) -> dict:
    """The Graphviz layout for this graph slide, checked against the slide's current nodes and edges."""
    sys.path.insert(0, str(ROOT / "tools"))
    from graph_layout import key  # noqa: PLC0415  the same key the layout was written with

    layouts = json.loads(GRAPH_LAYOUTS.read_text()) if GRAPH_LAYOUTS.exists() else {}
    lay = layouts.get(s["id"])
    need(bool(lay) and lay["key"] == key(s), s, "graph: nodes or edges changed since the last layout; run make layout")
    return lay


def graph_steps(s: dict) -> dict:
    """The reveal step of each node. With per-node "step" values the graph grows (each node appears at its step, each
    line once both its ends are on screen); without them, everything is on screen and, with reveal, the certified
    nodes light up on step 2."""
    if any("step" in nd for nd in s["nodes"]):
        return {nd["id"]: nd.get("step", 1) for nd in s["nodes"]}
    return {nd["id"]: 1 for nd in s["nodes"]}


def body_graph(s: dict) -> str:
    """A small node-link diagram, laid out by Graphviz (tools/graph_layout.py): a box per term with its label, and a
    mono sub line (its certified SQL) when it has one, joined by straight lines between the boxes' borders, each
    with an optional short label. An optional caption sits under the graph.

    With reveal: True, either the graph grows by each node's "step", or (no steps) every box opens drafted and one
    press lights up the certified ones.
    """
    reveal = bool(s.get("reveal"))
    nodes, edges = s["nodes"], s.get("edges", [])
    ids = [nd["id"] for nd in nodes]
    need(3 <= len(nodes) <= 12, s, f"graph: {len(nodes)} nodes, want 3 to 12")
    need(len(set(ids)) == len(ids), s, "graph: duplicate node id")
    for nd in nodes:
        need(nd.get("kind") in NODE_KINDS, s, f"graph: node {nd['id']!r} kind must be one of {NODE_KINDS}")
    for ed in edges:
        need(ed[0] in ids and ed[1] in ids, s, f"graph: edge {ed[0]!r}-{ed[1]!r} names an unknown node")
    lay = graph_layout(s)
    steps = graph_steps(s)
    grows = reveal and any("step" in nd for nd in nodes)
    W, H = lay["size"]
    pad = 4  # room for the box outline at the edge of the SVG
    lines = []
    for ed in lay["edges"]:
        k = max(steps[ed["a"]], steps[ed["b"]]) if grows else 1
        label = ""
        if ed.get("label"):
            lx, ly = ed["label_at"]
            label = f'<text class="glink" x="{lx + pad}" y="{ly + pad}" data-solid data-owner="edge-{e(ed["a"])}">{e(ed["label"])}</text>'
        lines.append(f'<g{step_attrs("gline", k, reveal)}><line class="gedge" x1="{ed["from"][0] + pad}" y1="{ed["from"][1] + pad}"'
                     f' x2="{ed["to"][0] + pad}" y2="{ed["to"][1] + pad}"/>{label}</g>')

    def node(nd: dict) -> str:
        p = lay["nodes"][nd["id"]]
        x, y, w, h = p["x"] + pad, p["y"] + pad, p["w"], p["h"]
        own = f'data-solid data-owner="{e(nd["id"])}"'
        sub = nd.get("sub")
        label_y = y - 20 if sub else y
        sub_svg = f'<text class="gsub" x="{x}" y="{y + 24}" {own}>{e(sub)}</text>' if sub else ""
        if grows:
            attrs = step_attrs("gnode " + nd["kind"], steps[nd["id"]], reveal)
        else:
            lit = nd["kind"] == "certified" and reveal
            attrs = step_attrs("gnode " + nd["kind"] + (" lightup" if lit else ""), 2 if lit else 1, reveal, custom=True)
        return (
            f'<g{attrs}><rect x="{x - w / 2}" y="{y - h / 2}" width="{w}" height="{h}" rx="14" {own}/>'
            f'<text class="glabel" x="{x}" y="{label_y}" {own}>{e(nd["label"])}</text>{sub_svg}</g>'
        )

    svg = (f'<svg class="chart graph" width="{W + 2 * pad}" height="{H + 2 * pad}" overflow="visible">'
           f'{"".join(lines)}{"".join(node(nd) for nd in nodes)}</svg>')
    items = []
    for kind, text in s.get("legend", []):
        need(kind in NODE_KINDS, s, f"graph: legend kind {kind!r} must be one of {NODE_KINDS}")
        if grows:
            step = min(steps[nd["id"]] for nd in nodes if nd["kind"] == kind)
        else:
            step = 2 if reveal and kind == "certified" else 1
        items.append((step, f'<span{step_attrs("gitem " + kind, step, reveal)} data-solid><svg class="swatch" width="44" height="32"'
                            f' aria-hidden="true"><rect x="2" y="2" width="40" height="28" rx="8"/></svg>{e(text)}</span>'))
    # Items that are on screen from the start come first, so a later one never leaves a gap in front of them.
    legend = f'<div class="glegend">{"".join(h for _, h in sorted(items, key=lambda t: t[0]))}</div>' if items else ""
    last = max(steps.values()) if grows else (2 if reveal else 1)
    cap = caption_html(s, step_attrs("cap", last, reveal))
    return f'<div class="cbody gbody chart-box">{legend}<div class="gplot">{svg}</div>{cap}</div>'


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
    "bars": body_bars,
    "dots": body_dots,
    "graph": body_graph,
    "lanes": body_lanes,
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
        # ?final opens every slide with all its reveal steps shown (a full-slide preview, as shoot.py captures).
        "fragments:!/[?&]final(&|$)/.test(location.search),"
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
