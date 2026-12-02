"""Publish deck/content.py as a native Google Slides presentation, then save Google's own thumbnails.

Same source as build/slides.html, so both stay in step. Geometry is laid out on the HTML deck's 1920x1080 grid and
converted to EMU. Every element is a native shape, so the result is editable and can be downloaded as PowerPoint.

Fonts come from deck/theme.py FONTS. "google" works in any account. "roche" needs the Roche Slides theme on the
presentation: either apply it once in Slides and rebuild with --update, or start from a copy of a presentation that
already has it with --copy-theme-from. Without the theme Google renders the Roche fonts as Arial.

Needs the token from tools/google_auth.py (scopes: drive.file, presentations).
Run:  uv run --no-project --python 3.12 --with google-api-python-client==2.201.0 --with google-auth-oauthlib==1.5.0 \
        python tools/build_gslides.py [--update ID | --copy-theme-from ID] [--fonts google|roche] [--pptx] [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from deck.content import DECK, SLIDES  # noqa: E402
from deck.theme import FONTS, THEMES  # noqa: E402

TOKEN = Path.home() / ".config" / "slide-deck-builder" / "google_token.json"
SHOTS = ROOT / "build" / "gslides"
PPTX_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
T = THEMES["light"]
F = dict(FONTS["google"])  # replaced in main() by the chosen preset
EMU_PER_PX = 9144000 / 1920  # a 16:9 Slides page is 9144000 x 5143500 EMU
PT_PER_PX = 0.375  # 720 pt across 1920 px
# Text boxes carry a fixed inner padding (0.1 in left/right, 0.05 in top/bottom) that the API can't change,
# so every box is nudged out by that much to keep text on the HTML deck's grid.
PAD_X, PAD_Y = 19, 10


def rgb(hex_colour: str) -> dict:
    h = hex_colour.lstrip("#")
    return {"red": int(h[0:2], 16) / 255, "green": int(h[2:4], 16) / 255, "blue": int(h[4:6], 16) / 255}


def emu(px: float) -> dict:
    return {"magnitude": round(px * EMU_PER_PX), "unit": "EMU"}


def pt(px: float) -> dict:
    return {"magnitude": round(px * PT_PER_PX, 1), "unit": "PT"}


def est_lines(text: str, size: float, width: float, k: float = 0.47) -> int:
    """Rough wrap estimate: average glyph width is about k * font size for these faces."""
    per_line = max(1, int(width / (size * k)))
    lines, cur = 1, 0
    for word in text.split():
        if cur and cur + 1 + len(word) > per_line:
            lines, cur = lines + 1, len(word)
        else:
            cur += (1 if cur else 0) + len(word)
    return lines


def inline_runs(text: str, extra: dict | None = None) -> list:
    """`backticked` spans become mono runs, matching the HTML deck."""
    out = []
    for i, part in enumerate(re.split(r"`([^`]+)`", text)):
        if part:
            out.append((part, {"font": "mono", "colour": T["ink"]} if i % 2 else dict(extra or {})))
    return out or [("", {})]


class Deck:
    """Collects batchUpdate requests for one slide. Object IDs carry a run number, so --update can create the new
    slides before deleting the old ones (an ID can't be reused in the batch that deletes it)."""

    def __init__(self, run: int = 1) -> None:
        self.reqs: list[dict] = []
        self.count = 0
        self.run = run

    def oid(self, prefix: str) -> str:
        self.count += 1
        return f"{prefix}{self.run}_{self.count:05d}"

    def page(self, slide_id: str) -> None:
        self.reqs.append({"createSlide": {"objectId": slide_id, "slideLayoutReference": {"predefinedLayout": "BLANK"}}})
        self.reqs.append({"updatePageProperties": {
            "objectId": slide_id, "fields": "pageBackgroundFill.solidFill.color",
            "pageProperties": {"pageBackgroundFill": {"solidFill": {"color": {"rgbColor": rgb(T["bg"])}}}}}})

    def _props(self, sl: str, x: float, y: float, w: float, h: float) -> dict:
        return {"pageObjectId": sl, "size": {"width": emu(max(w, 1)), "height": emu(max(h, 1))},
                "transform": {"scaleX": 1, "scaleY": 1, "translateX": round(x * EMU_PER_PX),
                              "translateY": round(y * EMU_PER_PX), "unit": "EMU"}}

    def text(self, sl, x, y, w, h, runs, size, colour=None, font="sans", *, bold=False, italic=False,
             align="START", spacing=100, valign="TOP") -> str:
        """runs: a string, or a list of (text, overrides); overrides may set font/colour/bold/italic/size/link.
        font is a FONTS key (serif, sans, mono), resolved when the request is built."""
        if isinstance(runs, str):
            runs = [(runs, {})]
        full = "".join(r[0] for r in runs)
        oid = self.oid("tx")
        self.reqs.append({"createShape": {"objectId": oid, "shapeType": "TEXT_BOX",
                                          "elementProperties": self._props(sl, x - PAD_X, y - PAD_Y, w + 2 * PAD_X, h + 2 * PAD_Y)}})
        self.reqs.append({"insertText": {"objectId": oid, "text": full, "insertionIndex": 0}})
        base = {"fontFamily": F[font], "fontSize": pt(size),
                "foregroundColor": {"opaqueColor": {"rgbColor": rgb(colour or T["body"])}}, "bold": bold, "italic": italic}
        self.reqs.append({"updateTextStyle": {"objectId": oid, "style": base, "textRange": {"type": "ALL"},
                                              "fields": "fontFamily,fontSize,foregroundColor,bold,italic"}})
        start = 0
        for txt, over in runs:
            end = start + len(txt)
            style, fields = {}, []
            if "font" in over:
                style["fontFamily"] = F[over["font"]]; fields.append("fontFamily")
            if "colour" in over:
                style["foregroundColor"] = {"opaqueColor": {"rgbColor": rgb(over["colour"])}}; fields.append("foregroundColor")
            for key in ("bold", "italic"):
                if key in over:
                    style[key] = over[key]; fields.append(key)
            if "size" in over:
                style["fontSize"] = pt(over["size"]); fields.append("fontSize")
            if "link" in over:  # body colour and underlined: Slides' default link colour is off-palette
                style["link"] = {"url": over["link"]}
                style["foregroundColor"] = {"opaqueColor": {"rgbColor": rgb(T["body"])}}
                style["underline"] = True
                fields += ["link", "foregroundColor", "underline"]
            if fields and end > start:
                self.reqs.append({"updateTextStyle": {"objectId": oid, "style": style, "fields": ",".join(fields),
                                                      "textRange": {"type": "FIXED_RANGE", "startIndex": start, "endIndex": end}}})
            start = end
        self.reqs.append({"updateParagraphStyle": {"objectId": oid, "textRange": {"type": "ALL"},
                                                   "style": {"alignment": align, "lineSpacing": spacing,
                                                             "spaceAbove": {"magnitude": 0, "unit": "PT"},
                                                             "spaceBelow": {"magnitude": 0, "unit": "PT"}},
                                                   "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"}})
        self.reqs.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": {"contentAlignment": valign},
                                                    "fields": "contentAlignment"}})
        return oid

    def _fill_outline(self, fill, outline, weight, dash) -> dict:
        return {
            "shapeBackgroundFill": {"solidFill": {"color": {"rgbColor": rgb(fill)}}} if fill else {"propertyState": "NOT_RENDERED"},
            "outline": ({"outlineFill": {"solidFill": {"color": {"rgbColor": rgb(outline)}}},
                         "weight": pt(weight * 2), "dashStyle": "DASH" if dash else "SOLID"}
                        if outline else {"propertyState": "NOT_RENDERED"}),
        }

    def box(self, sl, x, y, w, h, *, fill=None, outline=None, weight=1.0, dash=False, round_=True) -> str:
        oid = self.oid("bx")
        self.reqs.append({"createShape": {"objectId": oid, "shapeType": "ROUND_RECTANGLE" if round_ else "RECTANGLE",
                                          "elementProperties": self._props(sl, x, y, w, h)}})
        self.reqs.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": self._fill_outline(fill, outline, weight, dash),
                                                    "fields": "shapeBackgroundFill,outline"}})
        return oid

    def label_box(self, sl, x, y, w, h, text, size, colour, font, *, shape="ROUND_RECTANGLE", fill=None,
                  outline=None, weight=1.0, dash=False, align="START", link=None) -> str:
        """A shape with its own text, vertically centred: pills, markers, status notes. link makes the text clickable."""
        oid = self.oid("lb")
        self.reqs.append({"createShape": {"objectId": oid, "shapeType": shape, "elementProperties": self._props(sl, x, y, w, h)}})
        props = self._fill_outline(fill, outline, weight, dash) | {"contentAlignment": "MIDDLE"}
        self.reqs.append({"updateShapeProperties": {"objectId": oid, "shapeProperties": props,
                                                    "fields": "shapeBackgroundFill,outline,contentAlignment"}})
        self.reqs.append({"insertText": {"objectId": oid, "text": text, "insertionIndex": 0}})
        self.reqs.append({"updateTextStyle": {"objectId": oid, "textRange": {"type": "ALL"},
                                              "style": {"fontFamily": F[font], "fontSize": pt(size),
                                                        "foregroundColor": {"opaqueColor": {"rgbColor": rgb(colour)}}},
                                              "fields": "fontFamily,fontSize,foregroundColor"}})
        if link:
            self.reqs.append({"updateTextStyle": {"objectId": oid, "textRange": {"type": "ALL"},
                                                  "style": {"link": {"url": link}, "underline": True,
                                                            "foregroundColor": {"opaqueColor": {"rgbColor": rgb(colour)}}},
                                                  "fields": "link,underline,foregroundColor"}})
        self.reqs.append({"updateParagraphStyle": {"objectId": oid, "textRange": {"type": "ALL"},
                                                   "style": {"alignment": align, "lineSpacing": 100,
                                                             "spaceAbove": {"magnitude": 0, "unit": "PT"},
                                                             "spaceBelow": {"magnitude": 0, "unit": "PT"}},
                                                   "fields": "alignment,lineSpacing,spaceAbove,spaceBelow"}})
        return oid

    def line(self, sl, x1, y1, x2, y2, colour, weight=1.0, arrow=False, both=False) -> str:
        """Horizontal, vertical or down-right lines only: a line runs from its box's top-left to bottom-right."""
        oid = self.oid("ln")
        self.reqs.append({"createLine": {"objectId": oid, "lineCategory": "STRAIGHT",
                                         "elementProperties": self._props(sl, x1, y1, x2 - x1, y2 - y1)}})
        props = {"lineFill": {"solidFill": {"color": {"rgbColor": rgb(colour)}}}, "weight": pt(weight * 2)}
        fields = "lineFill,weight"
        if arrow or both:
            props["endArrow"] = "OPEN_ARROW"
            fields += ",endArrow"
        if both:
            props["startArrow"] = "OPEN_ARROW"
            fields += ",startArrow"
        self.reqs.append({"updateLineProperties": {"objectId": oid, "lineProperties": props, "fields": fields}})
        return oid

    def hline(self, sl, x1, x2, y, colour=None, weight=1.0):
        return self.line(sl, x1, y, x2, y + 0.01, colour or T["hairline"], weight)

    def vline(self, sl, x, y1, y2, colour=None, weight=1.0):
        return self.line(sl, x, y1, x + 0.01, y2, colour or T["hairline"], weight)

    def arrow(self, sl, x1, x2, y, colour=None, both=False):
        return self.line(sl, x1, y, x2, y + 0.01, colour or T["muted"], 1.5, arrow=True, both=both)


# ---------------------------------------------------------------------------------------------- pieces

LEFT, RIGHT, WIDTH = 128, 1792, 1664
GAP = 64  # space between the title block and the content, as in the HTML deck
TITLE_PX, TITLE_PITCH, ONE_LINE_CHARS, MAX_LINE_CHARS = 72, 84, 44, 46


def title_lines(s: dict, one_line: int = ONE_LINE_CHARS) -> list[str]:
    """Explicit breaks, so Google's wrapping never moves the content below: keep short titles on one line, split
    longer ones at the sentence, colon or comma nearest the middle, else at the middle word."""
    if s.get("title_lines"):
        return s["title_lines"]
    t = s["title"]
    if len(t) <= one_line:
        return [t]
    mid = len(t) / 2
    for marks in ((". ",), (": ", ", ")):
        cuts = [m.start() + 1 for mk in marks for m in re.finditer(re.escape(mk), t)]
        cuts = [c for c in cuts if 12 <= c <= len(t) - 12]
        if cuts:
            c = min(cuts, key=lambda c: abs(c - mid))
            return [t[:c].strip(), t[c:].strip()]
    spaces = [m.start() for m in re.finditer(" ", t)]
    c = min(spaces, key=lambda c: abs(c - mid))
    return [t[:c], t[c + 1:]]


def header(d: Deck, sl: str, s: dict) -> int:
    d.text(sl, LEFT, 100, WIDTH, 30, s["kicker"].upper(), 24, T["accent_text"], "sans", bold=True)
    lines = title_lines(s)
    # A line wider than the slide would wrap to a third line and run into the content, so shrink that title instead.
    px = min(TITLE_PX, TITLE_PX * MAX_LINE_CHARS // max(len(ln) for ln in lines))
    pitch = round(TITLE_PITCH * px / TITLE_PX)
    d.text(sl, LEFT, 150, WIDTH, pitch * len(lines), "\n".join(lines), px, T["ink"], "serif", spacing=95)
    return 150 + pitch * len(lines)


def label(d, sl, x, y, text, w=900):
    d.text(sl, x, y, w, 30, text.upper(), 24, T["muted"], "sans", bold=True)


def pill(d, sl, x, y, text, size=30, link=None) -> float:
    while size > 22 and x + len(text) * size * 0.6 + 52 > RIGHT:
        size -= 1
    w = len(text) * size * 0.6 + 52
    d.label_box(sl, x, y, w, 54, text, size, T["ink"], "mono", fill=T["surface"], link=link)
    return x + w


def caption(d, sl, y, text, size=40, width=1500) -> int:
    lines = est_lines(text, size, width, k=0.44)  # serif runs narrower than the sans estimate
    h = round(size * 1.3 * lines)
    d.box(sl, LEFT, y, 4, h, fill=T["accent"], round_=False)
    d.text(sl, LEFT + 28, y - 2, width, h, inline_runs(text), size, T["ink"], "serif", spacing=115)
    return y + h


def footer(d, sl, s, index, total):
    shown = s.get("sources", [])[: s.get("sources_on_slide", 1)]
    if shown:
        d.hline(sl, LEFT, RIGHT, 985)
        runs = [(s.get("sources_label", "Source") + "  ", {"bold": True, "colour": T["ink"]})]
        for i, (lab, target) in enumerate(shown):
            if i:
                runs.append(("  ·  ", {}))
            runs.append((lab, {"link": target} if target.startswith("https://") else {}))
        d.text(sl, LEFT, 1003, 1400, 30, runs, 24, T["body"], "sans")
    if not F["theme_numbers"]:
        d.text(sl, 1592, 1003, 200, 30, f"{index} / {total}", 24, T["muted"], "sans", align="END")
    d.box(sl, 0, 1074, 1920 * index / total, 6, fill=T["accent"], round_=False)


# ---------------------------------------------------------------------------------------------- layouts


def l_title(d, sl, s):
    d.text(sl, LEFT, 250, WIDTH, 30, s["kicker"].upper(), 24, T["accent_text"], "sans", bold=True)
    lines = s.get("title_lines") or [s["title"]]
    d.text(sl, LEFT, 300, WIDTH, 125 * len(lines), "\n".join(lines), 120, T["ink"], "serif", spacing=95)
    y = 300 + 125 * len(lines) + 42
    d.text(sl, LEFT, y, WIDTH, 44, s["subtitle"], 34, T["body"], "sans")
    d.hline(sl, LEFT, LEFT + 120, y + 121, T["accent"], 2)
    if s.get("chain"):
        d.text(sl, LEFT, y + 158, WIDTH, 44, "  →  ".join(s["chain"]), 32, T["ink"], "mono")
    d.text(sl, LEFT, 995, WIDTH, 36, s["byline"], 28, T["muted"], "sans")


def l_statement(d, sl, s):
    d.text(sl, LEFT, 250, WIDTH, 30, s["kicker"].upper(), 24, T["accent_text"], "sans", bold=True)
    lines = s.get("title_lines") or title_lines(s, one_line=30)
    d.text(sl, LEFT, 300, 1500, 106 * len(lines), "\n".join(lines), 96, T["ink"], "serif", spacing=95)
    if s.get("lead"):
        d.text(sl, LEFT, 300 + 106 * len(lines) + 48, 1300, 100, inline_runs(s["lead"]), 38, T["body"], "sans", spacing=115)


def tree_rows(d, sl, rows, x0, y0, step=52):
    """rows: (prefix, name, colour) drawn in mono; returns the x where each row's prefix+name ends."""
    ends = []
    for i, (prefix, name, colour) in enumerate(rows):
        y = y0 + i * step
        runs = [(prefix, {"colour": T["muted"]}), (name, {"colour": colour})]
        d.text(sl, x0, y, 900, 40, runs, 30, T["ink"], "mono")
        ends.append(x0 + (len(prefix) + len(name)) * 18)
    return ends


def l_tree_levels(d, sl, s):
    top = header(d, sl, s) + 60
    ends = tree_rows(d, sl, [(p, n, T["ink"]) for p, n, _, _ in s["tree"]], LEFT, top)
    x_marks = max(ends) + 32
    for i, (_, _, note, marks) in enumerate(s["tree"]):
        y = top + i * 52
        x = x_marks
        for m in marks:
            d.label_box(sl, x, y - 2, 44, 44, m, 26, T["accent_text"], "serif", shape="ELLIPSE",
                        outline=T["accent"], weight=1.5, align="CENTER")
            x += 54
        if note:
            d.text(sl, x + 4, y, 520, 40, inline_runs(note), 30, T["body"], "sans")
    x0 = 1044
    label(d, sl, x0, top - 2, s["levels_heading"], 748)
    y = top + 45
    for n, what, when in s["levels"]:
        d.hline(sl, x0, RIGHT, y)
        d.text(sl, x0, y + 18, 70, 70, n, 64, T["accent_text"], "serif")
        d.text(sl, x0 + 76, y + 42, 670, 40, inline_runs(what), 32, T["ink"], "sans", bold=True)
        d.text(sl, x0 + 76, y + 92, 670, 40, inline_runs(when), 28, T["body"], "sans")
        y += 155
    d.hline(sl, x0, RIGHT, y)


def l_arrows(d, sl, s):
    y = header(d, sl, s) + 64
    lab_w = max(len(row[0]) for row in s["rows"]) * 15 + 24
    for row in s["rows"]:
        d.text(sl, LEFT, y + 1, lab_w, 40, inline_runs(row[0]), 30, T["body"], "sans")
        ax = LEFT + lab_w + 8
        d.arrow(sl, ax, ax + 64, y + 27)
        pill(d, sl, ax + 86, y, row[1], link=row[2] if len(row) > 2 else None)
        y += 76
    y += 56
    halves = s.get("split", [])
    for i, (who, then) in enumerate(halves):
        x = LEFT if i == 0 else 984
        last = i == len(halves) - 1
        d.hline(sl, x, x + 808, y, T["accent"] if last else T["hairline"], 2 if last else 1)
        d.text(sl, x, y + 36, 808, 36, inline_runs(who), 28, T["body"], "sans")
        d.text(sl, x, y + 78, 808, 60, inline_runs(then), 40, T["ink"] if last else T["muted"], "serif")


def l_cards(d, sl, s):
    top = header(d, sl, s)
    if s.get("lead"):
        d.text(sl, LEFT, top + 18, WIDTH, 40, inline_runs(s["lead"]), 32, T["body"], "sans")
    y = top + 108
    cards = s["cards"]
    for r in range(0, len(cards), 4):
        row = cards[r : r + 4]
        h = 80 + 36 * max(est_lines(what, 28, 340) for _, what, _ in row) + 30
        for c, (name, what, cls) in enumerate(row):
            x = LEFT + c * 422
            dim = cls == "dim"
            d.box(sl, x, y, 400, h, fill=None if dim else T["surface"], outline=T["hairline"] if dim else None)
            d.text(sl, x + 30, y + 24, 340, 50, name, 40, T["muted"] if dim else T["ink"], "serif")
            d.text(sl, x + 30, y + 80, 340, h - 100, inline_runs(what), 28, T["body"], "sans", spacing=115)
        y += h + 22


def l_tree_steps(d, sl, s):
    top = header(d, sl, s) + 70
    ends = tree_rows(d, sl, [(p, n, T["ink"]) for p, n, _, _ in s["tree"]], LEFT, top)
    x_count = max(ends) + 2
    for i, (_, _, count, note) in enumerate(s["tree"]):
        y = top + i * 52
        if count:
            d.text(sl, x_count, y - 6, 40, 48, count, 40, T["accent_text"], "serif")
        if note:
            d.text(sl, x_count + 48, y + 2, 900, 40, inline_runs(note), 28, T["body"], "sans")
    y = top + len(s["tree"]) * 52 + 50
    d.hline(sl, LEFT, RIGHT, y)
    label(d, sl, LEFT, y + 33, s["steps_heading"])
    y += 80
    x = LEFT
    for i, cmd in enumerate(s["steps"], 1):
        if i > 1:
            d.arrow(sl, x + 26, x + 90, y + 27)
            x += 116
        d.text(sl, x, y - 4, 40, 48, str(i), 40, T["accent_text"], "serif")
        x = pill(d, sl, x + 36, y, cmd)
    if s.get("result"):
        lab, value = s["result"]
        d.text(sl, LEFT, y + 88, WIDTH, 40, [(lab + "  ", {}), (value, {"font": "mono", "colour": T["ink"]})], 30, T["body"], "sans")


class Shifted:
    """Proxy that moves every element down by dy, for diagrams placed on fixed coordinates under the header."""

    def __init__(self, deck: Deck, dy: float):
        self.deck, self.dy = deck, dy

    def text(self, sl, x, y, *a, **k):
        return self.deck.text(sl, x, y + self.dy, *a, **k)

    def box(self, sl, x, y, *a, **k):
        return self.deck.box(sl, x, y + self.dy, *a, **k)

    def label_box(self, sl, x, y, *a, **k):
        return self.deck.label_box(sl, x, y + self.dy, *a, **k)

    def line(self, sl, x1, y1, x2, y2, *a, **k):
        return self.deck.line(sl, x1, y1 + self.dy, x2, y2 + self.dy, *a, **k)

    def arrow(self, sl, x1, x2, y, *a, **k):
        return self.deck.arrow(sl, x1, x2, y + self.dy, *a, **k)


def l_flow(d, sl, s):
    top = header(d, sl, s)
    if s.get("lead"):
        d.text(sl, LEFT, top + 18, WIDTH, 40, inline_runs(s["lead"]), 32, T["body"], "sans")
    d = Shifted(d, top - 234)
    (ik, iv), (ok, ov) = s["input"], s["output"]
    d.box(sl, LEFT, 397, 430, 142, fill=T["surface"])
    d.text(sl, LEFT + 30, 425, 380, 44, ik, 34, T["ink"], "mono")
    d.text(sl, LEFT + 30, 483, 380, 36, inline_runs(iv), 28, T["body"], "sans")
    d.arrow(sl, 578, 648, 468)
    d.box(sl, 668, 420, 330, 96, outline=T["accent"], weight=2)
    d.text(sl, 668, 448, 330, 44, s["verb"], 34, T["ink"], "mono", align="CENTER")
    d.arrow(sl, 1018, 1088, 468)
    label(d, sl, 1108, 355, s["targets_heading"], 684)
    for i, t in enumerate(s["targets"]):
        r, c = divmod(i, 2)
        x, y = 1108 + c * 205, 398 + r * 66
        if not t.startswith("+"):
            d.box(sl, x, y, 193, 54, fill=T["surface"])
        d.text(sl, x + 18, y + 12, 175, 36, t, 28, T["ink"], "sans")
    d.line(sl, 833, 595, 833.01, 648, T["muted"], 1.5, arrow=True)
    d.box(sl, 532, 659, 602, 140, fill=T["surface"])
    d.text(sl, 532, 687, 602, 44, ok, 34, T["ink"], "mono", align="CENTER")
    d.text(sl, 532, 745, 602, 36, inline_runs(ov), 28, T["body"], "sans", align="CENTER")
    if s.get("strip"):
        runs = [(s.get("strip_label", "").upper() + "   ", {"bold": True, "colour": T["muted"], "size": 24})]
        for i, g in enumerate(s["strip"]):
            runs += ([("  ·  ", {})] if i else []) + inline_runs(g, {"colour": T["ink"]})
        d.text(sl, LEFT, 860, WIDTH, 40, runs, 30, T["body"], "sans")


def l_tree_map(d, sl, s):
    top = header(d, sl, s) + 64
    label(d, sl, LEFT, top, s["tree_heading"], 640)
    rows = [(p, n, T["accent_text"] if hl else T["ink"]) for p, n, _, hl in s["tree"]]
    ends = tree_rows(d, sl, rows, LEFT, top + 50)
    map_x = max(ends) + 60
    label(d, sl, map_x, top, s["map_heading"], RIGHT - map_x)
    src_w = max(len(src) for src, _ in s["map"]) * 18 + 20
    for i, (src, dst) in enumerate(s["map"]):
        y = top + 50 + i * 52
        d.text(sl, map_x, y, src_w, 40, src, 30, T["ink"], "mono")
        d.arrow(sl, map_x + src_w, map_x + src_w + 65, y + 20)
        prose = "/" not in dst
        dx = map_x + src_w + 92
        if prose:
            d.text(sl, dx, y + 2, RIGHT - dx, 40, inline_runs(dst), 30, T["body"], "sans")
        else:
            d.text(sl, dx, y, RIGHT - dx, 40, dst, 30, T["ink"], "mono")
    y = top + 50 + max(len(s["tree"]), len(s["map"])) * 52 + 66
    d.hline(sl, LEFT, RIGHT, y)
    if s.get("status"):
        text = s["status"]
        d.label_box(sl, LEFT, y + 28, len(text) * 14.6 + 60, 52, text, 28, T["body"], "sans", outline=T["muted"], dash=True)


def l_table(d, sl, s):
    top = header(d, sl, s) + 70
    xs = (479, 1135)
    for i, (x, col) in enumerate(zip(xs, s["columns"])):
        accent = s.get("accent_last") and i == len(xs) - 1
        d.text(sl, x, top, 640, 50, col, 40, T["accent_text"] if accent else T["ink"], "serif", italic=bool(accent))
    y = top + 64
    d.hline(sl, LEFT, RIGHT, y, T["ink"])
    for lab, a, b in s["rows"]:
        h = 90 + 40 * (max(est_lines(a, 30, 630), est_lines(b, 30, 657)) - 1)
        d.text(sl, LEFT, y + 34, 330, 30, lab.upper(), 24, T["muted"], "sans", bold=True)
        d.text(sl, xs[0], y + 29, 630, h - 50, inline_runs(a), 30, T["body"], "sans")
        d.text(sl, xs[1], y + 29, 657, h - 50, inline_runs(b), 30, T["body"], "sans")
        y += h
        d.hline(sl, LEFT, RIGHT, y)


def l_spectrum(d, sl, s):
    top = header(d, sl, s) + 60
    label(d, sl, LEFT, top, s["axis"])
    left, right = s["ends"]
    d.text(sl, LEFT, top + 40, 400, 60, left, 46, T["accent_text"], "serif", italic=True)
    d.text(sl, RIGHT - 400, top + 40, 400, 60, right, 46, T["accent_text"], "serif", italic=True, align="END")
    d.arrow(sl, LEFT + len(left) * 22 + 30, RIGHT - len(right) * 22 - 30, top + 70)
    y = top + 133
    n = len(s["stops"])
    colw = (WIDTH - 44 * (n - 1)) / n
    for i, (who, ex) in enumerate(s["stops"]):
        x = LEFT + i * (colw + 44)
        d.hline(sl, x, x + colw, y)
        d.text(sl, x, y + 24, colw, 50, who, 34, T["ink"], "serif")
        d.text(sl, x, y + 84, colw, 140, "\n".join(ex.split(" · ")), 28, T["body"], "sans", spacing=125)
    if s.get("caption"):
        caption(d, sl, y + 265, s["caption"], 36)


def l_claims(d, sl, s):
    y = header(d, sl, s) + 40
    if s.get("claims_heading"):
        label(d, sl, 1452, y, s["claims_heading"], 340)
    y += 40
    for i, (claim, back) in enumerate(s["claims"], 1):
        h = 80 + 48 * est_lines(claim, 40, 1180)
        if i > 1:
            d.hline(sl, LEFT, RIGHT, y)
        d.text(sl, LEFT, y + 34, 70, 64, str(i), 56, T["accent_text"], "serif")
        d.text(sl, LEFT + 102, y + 40, 1180, h - 80, inline_runs(claim), 40, T["ink"], "serif", spacing=110)
        d.text(sl, 1452, y + 48, 340, h - 60, inline_runs(back), 28, T["body"], "sans", spacing=115)
        y += h


def l_summary(d, sl, s):
    y = header(d, sl, s) + 66
    for term, meta, qual in s["rows"]:
        d.hline(sl, LEFT, RIGHT, y)
        d.text(sl, LEFT, y + 18, 290, 60, term, 46, T["ink"], "serif")
        d.text(sl, 428, y + 18, 410, 60, meta, 46, T["accent_text"], "serif", italic=True)
        d.text(sl, 848, y + 32, 944, 40, inline_runs(qual), 30, T["body"], "sans")
        y += 97
    d.hline(sl, LEFT, RIGHT, y)
    if s.get("example_path"):
        y += 66
        label(d, sl, LEFT, y + 6, s.get("example_label", ""), 280)
        d.text(sl, 414, y - 2, 700, 44, s["example_path"], 34, T["ink"], "mono")
        d.text(sl, 414 + len(s["example_path"]) * 20.5 + 30, y + 2, 700, 40, inline_runs(s.get("example_note", "")), 28, T["body"], "sans")


def l_points(d, sl, s):
    y = header(d, sl, s) + GAP - 2
    numbered = s.get("numbered")
    x_text = LEFT + 96 if numbered else LEFT
    for i, text in enumerate(s["points"], 1):
        lines = est_lines(text, 52, RIGHT - x_text)
        h = 62 + 60 * lines
        d.hline(sl, LEFT, RIGHT, y)
        if numbered:
            d.text(sl, LEFT, y + 30, 80, 64, str(i), 56, T["accent_text"], "serif")
        d.text(sl, x_text, y + 26, RIGHT - x_text, 60 * lines, inline_runs(text), 52, T["ink"], "serif", spacing=105)
        y += h
    d.hline(sl, LEFT, RIGHT, y)
    if s.get("caption"):
        caption(d, sl, y + 64, s["caption"])


def l_process(d, sl, s):
    y = header(d, sl, s) + GAP + 24
    n = len(s["steps"])
    gap = 72
    colw = (WIDTH - gap * (n - 1)) / n
    tallest = 0
    for i, (name, text) in enumerate(s["steps"]):
        x = LEFT + i * (colw + gap)
        d.text(sl, x, y, colw, 54, name, 44, T["ink"], "serif")
        if i < n - 1:
            d.arrow(sl, x + colw + 12, x + colw + gap - 12, y + 26)
        d.hline(sl, x, x + colw, y + 76, weight=2)
        lines = est_lines(text, 30, colw)
        d.text(sl, x, y + 100, colw, 42 * lines, inline_runs(text), 30, T["body"], "sans", spacing=115)
        tallest = max(tallest, 42 * lines)
    if s.get("caption"):
        caption(d, sl, y + 100 + tallest + 80, s["caption"])


def l_converge(d, sl, s):
    top = header(d, sl, s) + GAP
    box_w, box_h, pitch, join_x, out_x = 520, 96, 124, 640, 732
    n = len(s["inputs"])
    mids = [top + i * pitch + box_h / 2 for i in range(n)]
    for i, t in enumerate(s["inputs"]):
        d.label_box(sl, LEFT, top + i * pitch, box_w, box_h, t, 32, T["ink"], "sans", fill=T["surface"])
        d.hline(sl, LEFT + box_w, LEFT + join_x, mids[i], T["muted"], 1.5)
    d.vline(sl, LEFT + join_x, mids[0], mids[-1], T["muted"], 1.5)
    mid = (mids[0] + mids[-1]) / 2
    d.arrow(sl, LEFT + join_x, LEFT + out_x - 8, mid)
    d.label_box(sl, LEFT + out_x, mid - 100, WIDTH - out_x, 200, s["outcome"], 46, T["ink"], "serif",
                outline=T["accent"], weight=2)
    phrases = s.get("phrases", [])
    if phrases:
        y = top + (n - 1) * pitch + box_h + 92
        colw = (WIDTH - 44 * (len(phrases) - 1)) / len(phrases)
        for i, p in enumerate(phrases):
            x = LEFT + i * (colw + 44)
            d.hline(sl, x, x + colw, y, weight=2)
            d.text(sl, x, y + 24, colw, 42 * est_lines(p, 32, colw), inline_runs(p), 32, T["ink"], "sans", spacing=115)


def l_versus(d, sl, s):
    top = header(d, sl, s) + GAP
    colw, link_w = (WIDTH - 384) / 2, 384
    rows = max(len(s["left"][1]), len(s["right"][1]))
    for c, (heading, items) in enumerate((s["left"], s["right"])):
        x = LEFT + c * (colw + link_w)
        d.text(sl, x, top, colw, 56, heading, 46, T["ink"], "serif")
        y = top + 78
        d.hline(sl, x, x + colw, y, T["ink"])
        for item in items:
            d.text(sl, x, y + 22, colw, 44, inline_runs(item), 32, T["body"], "sans")
            y += 88
            d.hline(sl, x, x + colw, y)
    mid_y = top + 78 + rows * 88 / 2
    lx = LEFT + colw + 42
    d.text(sl, lx, mid_y - 96, link_w - 84, 76, s.get("link", ""), 28, T["body"], "sans", align="CENTER", valign="BOTTOM")
    d.arrow(sl, lx, lx + link_w - 84, mid_y, T["accent"], both=True)
    if s.get("note"):
        y = top + 78 + rows * 88 + 64
        text = s["note"]
        d.label_box(sl, LEFT, y, len(text) * 14.6 + 60, 52, text, 28, T["body"], "sans", outline=T["muted"], dash=True)


def l_question(d, sl, s):
    y = header(d, sl, s) + GAP - 12
    lines = est_lines(s["question"], 50, 1530)
    h = round(62 * lines)
    d.box(sl, LEFT, y, 4, h + 4, fill=T["accent"], round_=False)
    d.text(sl, LEFT + 32, y - 2, 1530, h, inline_runs(s["question"]), 50, T["ink"], "serif", italic=True, spacing=105)
    y += h + 72
    if s.get("chain"):
        x = LEFT
        for i, step in enumerate(s["chain"]):
            if i:
                d.arrow(sl, x + 22, x + 78, y + 32)
                x += 100
            w = len(step) * 32 * 0.6 + 70  # text-box insets take 38 px of the width
            d.label_box(sl, x, y, w, 64, step, 32, T["ink"], "sans", fill=T["surface"], align="CENTER")
            x += w
        y += 64 + 72
    if s.get("line"):
        d.text(sl, LEFT, y, WIDTH, 52, inline_runs(s["line"]), 42, T["ink"], "serif")
        y += 52 + 18
    if s.get("small"):
        d.text(sl, LEFT, y, WIDTH, 40, inline_runs(s["small"]), 30, T["body"], "sans")


LAYOUTS = {"title": l_title, "statement": l_statement, "arrows": l_arrows, "cards": l_cards,
           "tree-levels": l_tree_levels, "tree-steps": l_tree_steps, "flow": l_flow, "tree-map": l_tree_map,
           "table": l_table, "spectrum": l_spectrum, "claims": l_claims, "summary": l_summary,
           "points": l_points, "process": l_process, "converge": l_converge, "versus": l_versus,
           "question": l_question}


def notes_text(s: dict) -> str:
    text = "\n\n".join(s["notes"])
    if s.get("sources"):
        text += "\n\nSources:\n" + "\n".join(f"- {lab}: {target}" for lab, target in s["sources"])
    return text


# ---------------------------------------------------------------------------------------------- main


def services():
    creds = Credentials.from_authorized_user_info(json.loads(TOKEN.read_text()))
    return (build("slides", "v1", credentials=creds, cache_discovery=False),
            build("drive", "v3", credentials=creds, cache_discovery=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    where = ap.add_mutually_exclusive_group()
    where.add_argument("--update", metavar="ID", help="replace every slide of this presentation (its theme stays)")
    where.add_argument("--copy-theme-from", metavar="ID", help="copy this presentation (to keep its theme), then replace its slides")
    ap.add_argument("--fonts", choices=sorted(FONTS), default=DECK.get("gslides_fonts", "google"))
    ap.add_argument("--pptx", action="store_true", help="also export build/<title>.pptx")
    ap.add_argument("--dry-run", action="store_true", help="build every request and count them; no Google calls")
    args = ap.parse_args()
    F.update(FONTS[args.fonts])
    if args.dry_run:
        for i, s in enumerate(SLIDES, 1):
            d = Deck()
            d.page(f"s{i:02d}")
            LAYOUTS[s["layout"]](d, f"s{i:02d}", s)
            if s["layout"] != "title":
                footer(d, f"s{i:02d}", s, i, len(SLIDES))
            print(f"{i:>2}  {s['id']:<16} {s['layout']:<12} {len(d.reqs):>4} requests")
        return
    if not TOKEN.exists():
        raise SystemExit(f"no Google token at {TOKEN}; run: make gslides-login")
    slides, drive = services()
    title = DECK.get("title") or SLIDES[0]["title"]
    if args.update:
        pid = args.update
    elif args.copy_theme_from:
        pid = drive.files().copy(fileId=args.copy_theme_from, body={"name": title}).execute()["id"]
    else:
        pid = slides.presentations().create(body={"title": title}).execute()["presentationId"]
    pres = slides.presentations().get(presentationId=pid).execute()
    old = [p["objectId"] for p in pres.get("slides", [])]
    if old:
        print(f"replacing {len(old)} existing slides (hand edits in them are lost)")
    runs = [int(m.group(1)) for o in old if (m := re.match(r"r(\d+)_", o))]
    run = max(runs, default=0) + 1

    total = len(SLIDES)
    ids = []
    for i, s in enumerate(SLIDES, 1):
        d = Deck(run)
        d.count = i * 1000
        sl = f"r{run}_s{i:02d}_{re.sub(r'[^A-Za-z0-9_]', '_', s['id'])}"
        ids.append(sl)
        d.page(sl)
        LAYOUTS[s["layout"]](d, sl, s)
        if s["layout"] != "title":
            footer(d, sl, s, i, total)
        slides.presentations().batchUpdate(presentationId=pid, body={"requests": d.reqs}).execute()
    if old:
        slides.presentations().batchUpdate(presentationId=pid, body={"requests": [{"deleteObject": {"objectId": o}} for o in old]}).execute()

    pres = slides.presentations().get(presentationId=pid).execute()
    by_id = {p["objectId"]: p for p in pres["slides"]}
    reqs = []
    for sl, s in zip(ids, SLIDES):
        notes_id = by_id[sl]["slideProperties"]["notesPage"]["notesProperties"]["speakerNotesObjectId"]
        reqs.append({"insertText": {"objectId": notes_id, "text": notes_text(s), "insertionIndex": 0}})
    slides.presentations().batchUpdate(presentationId=pid, body={"requests": reqs}).execute()

    SHOTS.mkdir(parents=True, exist_ok=True)
    for old_png in SHOTS.glob("*.png"):
        old_png.unlink()
    for i, sl in enumerate(ids, 1):
        thumb = slides.presentations().pages().getThumbnail(
            presentationId=pid, pageObjectId=sl, thumbnailProperties_thumbnailSize="LARGE").execute()
        urllib.request.urlretrieve(thumb["contentUrl"], SHOTS / f"slide-{i:02d}.png")
    url = f"https://docs.google.com/presentation/d/{pid}/edit"
    (ROOT / "build" / "gslides-url.txt").write_text(url + "\n")
    print(f"{total} slides -> {url}\nthumbnails in {SHOTS.relative_to(ROOT)}/")
    if args.pptx:
        out = ROOT / "build" / (re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-").lower() + ".pptx")
        out.write_bytes(drive.files().export(fileId=pid, mimeType=PPTX_MIME).execute())
        print(f"PowerPoint copy: {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
