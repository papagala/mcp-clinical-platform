"""Static checks on build/slides.html and deck/content.py. Exits non-zero on any failure.

Checks: slide count, no external script/CSS/font requests, no leaked attr_list braces or double-escaped
ampersands, reveal.js and the notes plugin inlined exactly once, every factual slide has a source line and
sourced notes, visible words per slide (title excluded), theme contrast, and optional drift checks (deck/drift.py).
Visible words include chart text drawn in SVG <text> (bars, dots, graph) and every reveal step, as on the final step;
a chart slide whose own labels are missing from the count fails, so the word cap can't silently skip a chart.
Limits come from DECK in deck/content.py: max_slides, max_words.
Usage: uv run --no-project --python 3.12 tools/check.py
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deck.content import DECK, SLIDES  # noqa: E402
from deck.theme import CONTRAST_RULES, THEMES  # noqa: E402

HTML_PATH = ROOT / "build" / "slides.html"
MAX_SLIDES = DECK.get("max_slides", 10)
MAX_WORDS = DECK.get("max_words", 45)
WORD = re.compile(r"[A-Za-z0-9][^\s]*")

failures: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)


# ---------------------------------------------------------------------------------------------- HTML walk


class SlideText(HTMLParser):
    """Collect visible text per top-level <section>, split into title, source and other text."""

    SKIP = {"script", "style"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.slides: list[dict] = []
        self.stack: list[tuple[str, set[str]]] = []
        self.depth_section = 0

    def _classes(self) -> set[str]:
        out: set[str] = set()
        for _, cls in self.stack:
            out |= cls
        return out

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = set((a.get("class") or "").split())
        if tag == "section":
            self.depth_section += 1
            if self.depth_section == 1:
                self.slides.append(
                    {"id": a.get("data-id"), "factual": a.get("data-factual") == "true", "title": "",
                     "source": "", "notes": "", "visible": "", "links": []}
                )
        if tag in ("h1", "h2") and "title" in cls:
            cls.add("__title")
        if tag == "aside" and "notes" in cls:
            cls.add("__notes")
        if tag == "footer" and "source" in cls:
            cls.add("__source")
        if tag == "a" and self.slides and self.depth_section:
            self.slides[-1]["links"].append(a.get("href", ""))
        if tag not in ("br", "img", "meta", "link", "line", "polyline", "path", "input"):
            self.stack.append((tag, cls))

    def handle_startendtag(self, tag, attrs):
        pass  # void/self-closing SVG parts carry no text

    def handle_endtag(self, tag):
        if tag not in {t for t, _ in self.stack} and tag != "section":
            return
        while self.stack:
            t, _ = self.stack.pop()
            if t == tag:
                break
        if tag == "section":
            self.depth_section -= 1

    def handle_data(self, data):
        if not self.slides or not self.depth_section:
            return
        tags = {t for t, _ in self.stack}
        if tags & self.SKIP:
            return
        cls = self._classes()
        s = self.slides[-1]
        if "__notes" in cls:
            s["notes"] += " " + data
        elif "__title" in cls:
            s["title"] += " " + data
        elif "__source" in cls:
            s["source"] += " " + data
        else:
            s["visible"] += " " + data


def words(text: str) -> int:
    return len(WORD.findall(text))


# The text each chart layout draws itself, from deck/content.py, to prove the HTML walk counted the SVG.
CHART_TEXT = {
    "bars": lambda s: [b["label"] for b in s["bars"]] + [b.get("text", str(b["value"])) for b in s["bars"]] + [s.get("axis", "")],
    "dots": lambda s: [r["label"] for r in s["rows"]] + [name for name, _ in s["series"]]
    + [t for _, t in s["scale"].get("ticks", [])] + [s.get("target", ""), s.get("axis", "")],
    "graph": lambda s: [n["label"] for n in s["nodes"]] + [n.get("sub", "") for n in s["nodes"]] + [t for _, t in s.get("legend", [])]
    + [ed[2] for ed in s.get("edges", []) if len(ed) > 2],
    "lanes": lambda s: [lane.get("label", "") for lane in s["lanes"]]
    + [st if isinstance(st, str) else st[0] for lane in s["lanes"] for st in lane["steps"]] + [s.get("loop", {}).get("label", "")],
}


# ---------------------------------------------------------------------------------------------- contrast


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    chans = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------------------------------------------------------------------------------------------- drift


def check_drift(rows: list[str]) -> None:
    """Optional deck/drift.py: def check(fail, rows) compares slide facts with their source (a repo, a file)."""
    if not (ROOT / "deck" / "drift.py").exists():
        rows.append("drift      -     no deck/drift.py; nothing to compare")
        return
    from deck import drift

    drift.check(fail, rows)


# ---------------------------------------------------------------------------------------------- main


def main() -> int:
    if not HTML_PATH.exists():
        print("build/slides.html missing; run make deck", file=sys.stderr)
        return 1
    html = HTML_PATH.read_text()
    rows: list[str] = []

    # External requests: script src, link href, CSS @import / url() / @font-face pointing at http(s).
    ext = []
    ext += re.findall(r"<script[^>]+src\s*=\s*[\"']?(?:https?:)?//[^\"'\s>]+", html, re.I)
    ext += re.findall(r"<link[^>]+href\s*=\s*[\"']?(?:https?:)?//[^\"'\s>]+", html, re.I)
    ext += re.findall(r"@import\s+(?:url\()?\s*[\"']?(?:https?:)?//", html, re.I)
    ext += re.findall(r"url\(\s*[\"']?(?:https?:)?//", html, re.I)
    ext += re.findall(r"<(?:img|iframe|video|audio|source)[^>]+src\s*=\s*[\"']?(?:https?:)?//", html, re.I)
    if ext:
        fail(f"external requests found: {ext[:3]}")
    rows.append(f"external   {'FAIL' if ext else 'ok  '}  script/CSS/font/media requests to http(s): {len(ext)}")

    body = html[html.find("<body>") : html.find("<script>", html.find("<body>"))]
    leaks = re.findall(r"\{ ?\.", body)
    amp = html.count("&amp;amp;")
    if leaks:
        fail(f"leaked attr_list braces in slide markup: {len(leaks)}")
    if amp:
        fail(f"double-escaped ampersands: {amp}")
    rows.append(f"escaping   {'FAIL' if leaks or amp else 'ok  '}  '{{ .' leaks: {len(leaks)}, '&amp;amp;': {amp}")

    n_reveal = html.count("e.Reveal=t()")
    n_notes = html.count("e.RevealNotes=t()")
    if n_reveal != 1 or n_notes != 1:
        fail(f"inlining: reveal.js x{n_reveal}, notes plugin x{n_notes} (want 1 each)")
    rows.append(f"inlining   {'ok  ' if n_reveal == n_notes == 1 else 'FAIL'}  reveal.js x{n_reveal}, notes plugin x{n_notes}")

    parser = SlideText()
    parser.feed(body)
    slides = parser.slides
    if len(slides) > MAX_SLIDES:
        fail(f"slide count {len(slides)} > {MAX_SLIDES}")
    if len(slides) != len(SLIDES):
        fail(f"rendered {len(slides)} sections but content.py has {len(SLIDES)}")
    rows.append(f"count      {'ok  ' if len(slides) <= MAX_SLIDES else 'FAIL'}  {len(slides)} slides (cap {MAX_SLIDES})")

    rows.append("")
    rows.append(f"{'#':>2}  {'slide':<10} {'words':>5}  {'source':<6} notes-src  status")
    for i, s in enumerate(slides, 1):
        visible = words(s["visible"]) + words(s["source"])
        problems = []
        if visible > MAX_WORDS:
            problems.append(f"{visible} words > {MAX_WORDS}")
        has_source = bool(s["source"].strip())  # the footer label can be "Source", "Links", "Open"...
        notes_src = bool(re.search(r"https://\S+|~/\S+|/Users/\S+", s["notes"]))
        if s["factual"] and not (has_source and notes_src):
            problems.append("factual slide without source line and sourced notes")
        src = SLIDES[i - 1] if len(slides) == len(SLIDES) else {}
        if src.get("layout") in CHART_TEXT and words(s["visible"]) < words(" ".join(CHART_TEXT[src["layout"]](src))):
            problems.append("chart text missing from the visible word count")
        for href in s["links"]:
            if not href.startswith("https://"):
                problems.append(f"non-https link {href}")
        for p in problems:
            fail(f"slide {i} ({s['id']}): {p}")
        rows.append(
            f"{i:>2}  {s['id']:<10} {visible:>5}  {'yes' if has_source else '-':<6} {'yes' if notes_src else '-':<9}"
            f"  {'ok' if not problems else 'FAIL: ' + '; '.join(problems)}"
        )
    rows.append("")

    for theme, tokens in THEMES.items():
        for fg, bg, need, use in CONTRAST_RULES:
            ratio = contrast(tokens[fg], tokens[bg])
            ok = ratio >= need
            if not ok:
                fail(f"contrast {theme}: {fg} on {bg} = {ratio:.2f} < {need} ({use})")
            rows.append(f"contrast   {'ok  ' if ok else 'FAIL'}  {theme:<5} {fg:>11} on {bg:<7} {ratio:5.2f} (need {need}) {use}")
    rows.append("")

    check_drift(rows)

    print("\n".join(rows))
    if failures:
        print(f"\nFAILED ({len(failures)}):")
        for f in failures:
            print(f"  - {f}")
        return 1
    print("\nall static checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
