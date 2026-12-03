"""Screenshot every slide in headless Chrome over CDP and measure overflow. Exits non-zero on any layout problem.

Viewport 1920x1080, real wall-clock waits (no virtual time). Writes build/shots/slide-NN.png and three
dark-variant shots, build/shots/dark-slide-NN.png, then prints a per-slide table. A slide with reveal steps
(reveal.js fragments) is stepped to its final state first, so every shot and measurement covers the whole slide.
Charts (bars, dots, graph) are also checked for text that leaves the chart and for solid parts that overlap.

Environment: STEPS=1 also writes slide-NN-step-K.png for each reveal step; DARK_SLIDES=all (or 1,4,7) picks the
dark shots; SHOOT_PORT fixes the DevTools port (default: a free one, so two runs never share a Chrome).
Usage: uv run --no-project --python 3.12 --with websocket-client tools/shoot.py
"""

from __future__ import annotations

import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import websocket  # websocket-client

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "build" / "slides.html"
SHOTS = ROOT / "build" / "shots"
PROFILE = ROOT / ".scratch" / "shoot" / "chrome-profile"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
W, H = 1920, 1080
MIN_FONT = 28
SMALL_OK = ".kicker, .source, .label"  # chrome and labels may be smaller than body text
FOOT_GAP = 24  # px of clear space required between content and the source line
DARK_SLIDES = [1, 2, 3]  # 1-based; clipped to the deck length; DARK_SLIDES=all or =1,4,7 overrides
SETTLE_S = 1.2  # fade transition is 0.4 s; wait well past it
FRAGMENT_S = 0.6  # a fragment fades in over 0.2 s, a lit graph node over 0.4 s
STEPS = os.environ.get("STEPS") == "1"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


PORT = int(os.environ.get("SHOOT_PORT") or free_port())

MEASURE_JS = r"""
(() => {
  const sec = Reveal.getCurrentSlide();
  const sr = sec.getBoundingClientRect();
  const name = el => el.tagName.toLowerCase() + (el.className && typeof el.className === 'string'
      ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const text = el => (el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40);
  const out = {idx: Reveal.getIndices().h, id: sec.dataset.id, scrollH: sec.scrollHeight, clientH: sec.clientHeight,
               scrollW: sec.scrollWidth, clientW: sec.clientWidth, outside: [], inner: [], small: [], minFont: 999,
               footGap: null, chromeOverlap: []};
  for (const el of sec.querySelectorAll('*')) {
    if (el.closest('aside.notes')) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    if (r.left < sr.left - 1 || r.top < sr.top - 1 || r.right > sr.right + 1 || r.bottom > sr.bottom + 1)
      out.outside.push(`${name(el)} [${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}] "${text(el)}"`);
    if (el instanceof SVGElement) {
      // Chart text is drawn 1:1 (no viewBox scaling), so its computed size is its size on the slide.
      if (el.tagName === 'text' && el.textContent.trim() && !el.closest(SMALL_OK_SEL)) {
        const fs = parseFloat(getComputedStyle(el).fontSize);
        out.minFont = Math.min(out.minFont, fs);
        if (fs < MIN_FONT_PX) out.small.push(`svg text ${fs}px "${text(el)}"`);
      }
      continue;
    }
    const cs = getComputedStyle(el);
    if (cs.display !== 'inline' && el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 2)
      out.inner.push(`${name(el)} scrollW ${el.scrollWidth} > ${el.clientWidth} "${text(el)}"`);
    // Vertical: ignore glyph descenders under tight leading; flag clipped content or a spilled extra line.
    const dv = el.scrollHeight - el.clientHeight;
    const clipped = cs.overflowY !== 'visible' && dv > 2;
    if (cs.display !== 'inline' && el.clientHeight > 0 && el !== sec && (clipped || dv > 0.5 * parseFloat(cs.fontSize)))
      out.inner.push(`${name(el)} scrollH ${el.scrollHeight} > ${el.clientHeight} "${text(el)}"`);
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (own && !el.closest(SMALL_OK_SEL)) {
      const fs = parseFloat(cs.fontSize);
      out.minFont = Math.min(out.minFont, fs);
      if (fs < MIN_FONT_PX) out.small.push(`${name(el)} ${fs}px "${text(el)}"`);
    }
  }
  // Charts: text stays inside its chart box; solid parts (labels, tracks, nodes) with different owners never overlap.
  out.chart = [];
  for (const box of sec.querySelectorAll('.chart-box')) {
    const br = box.getBoundingClientRect();
    for (const t of box.querySelectorAll('text')) {
      const r = t.getBoundingClientRect();
      if (r.width && (r.left < br.left - 1 || r.right > br.right + 1 || r.top < br.top - 1 || r.bottom > br.bottom + 1))
        out.chart.push(`text leaves its chart: "${text(t)}" [${Math.round(r.left)},${Math.round(r.top)},${Math.round(r.right)},${Math.round(r.bottom)}]`);
    }
    const solid = [...box.querySelectorAll('[data-solid]')].map(el => ({el, r: el.getBoundingClientRect(), o: el.dataset.owner || ''}));
    for (let i = 0; i < solid.length; i++) for (let j = i + 1; j < solid.length; j++) {
      const a = solid[i], b = solid[j];
      if (a.o && a.o === b.o) continue;
      const dx = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      const dy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      if (dx > 1 && dy > 1) out.chart.push(`overlap: ${name(a.el)} "${text(a.el)}" x ${name(b.el)} "${text(b.el)}"`);
    }
  }
  out.hidden = sec.querySelectorAll('.fragment:not(.visible)').length;
  const foot = sec.querySelector(':scope > footer.source');
  if (foot) {
    const ft = foot.getBoundingClientRect().top;
    let maxB = 0;
    for (const el of sec.querySelectorAll(':scope > *')) {
      if (el === foot || el.tagName === 'ASIDE') continue;
      for (const d of [el, ...el.querySelectorAll('*')]) {
        const r = d.getBoundingClientRect();
        if (r.height) maxB = Math.max(maxB, r.bottom);
      }
    }
    out.footGap = Math.round(ft - maxB);
    const fr = foot.getBoundingClientRect();
    for (const sel of ['.slide-number', '.controls']) {
      const c = document.querySelector('.reveal ' + sel);
      if (!c) continue;
      const cr = c.getBoundingClientRect();
      if (cr.width && !(cr.right < fr.left || cr.left > fr.right || cr.bottom < fr.top || cr.top > fr.bottom))
        out.chromeOverlap.push(sel);
    }
  }
  return JSON.stringify(out);
})()
""".replace("SMALL_OK_SEL", json.dumps(SMALL_OK)).replace("MIN_FONT_PX", str(MIN_FONT))


class CDP:
    def __init__(self, ws_url: str) -> None:
        self.ws = websocket.create_connection(ws_url, timeout=30, suppress_origin=True)
        self.n = 0

    def call(self, method: str, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def js(self, expr: str):  # CDP Runtime.evaluate in the page, not Python eval
        res = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in res:
            raise RuntimeError(f"JS error: {res['exceptionDetails']}")
        return res["result"].get("value")


def wait_for(fn, timeout: float, what: str):
    end = time.time() + timeout
    while time.time() < end:
        try:
            v = fn()
            if v:
                return v
        except Exception:  # noqa: BLE001 - keep polling until timeout
            pass
        time.sleep(0.25)
    raise SystemExit(f"timed out waiting for {what}")


def start_chrome() -> subprocess.Popen:
    if PROFILE.exists():
        shutil.rmtree(PROFILE)
    PROFILE.mkdir(parents=True)
    args = [
        CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={PROFILE}",
        "--no-first-run", "--no-default-browser-check", "--hide-scrollbars", "--disable-extensions",
        "--force-device-scale-factor=1", f"--window-size={W},{H}", "about:blank",
    ]
    return subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def page_ws() -> str:
    def find():
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=2) as r:
            for t in json.load(r):
                if t.get("type") == "page":
                    return t["webSocketDebuggerUrl"]
        return None

    return wait_for(find, 20, "Chrome DevTools endpoint")


def open_deck(cdp: CDP, query: str, slide0: int) -> None:
    cdp.call("Page.navigate", url=f"{DECK.as_uri()}{query}#/{slide0}")
    wait_for(lambda: cdp.js("typeof Reveal !== 'undefined' && Reveal.isReady() && document.fonts.status === 'loaded'"),
             20, "reveal.js ready")
    time.sleep(SETTLE_S)


def goto(cdp: CDP, i: int) -> None:
    cdp.js(f"location.hash = '#/{i}'")
    wait_for(lambda: cdp.js(f"Reveal.getIndices().h === {i}"), 10, f"slide {i}")
    time.sleep(SETTLE_S)


def show_all(cdp: CDP, step_shot=None) -> int:
    """Step through the current slide's reveal steps to the final state; return the number of steps (1 = none).

    step_shot(k) is called on each step's state, the opening state first, when given.
    """
    steps = 1
    if step_shot and cdp.js("Reveal.getCurrentSlide().querySelectorAll('.fragment').length"):
        step_shot(1)
    while cdp.js("Reveal.availableFragments().next"):
        cdp.js("Reveal.nextFragment()")
        time.sleep(FRAGMENT_S)
        steps += 1
        if step_shot:
            step_shot(steps)
    return steps


def shot(cdp: CDP, path: Path) -> None:
    data = cdp.call("Page.captureScreenshot", format="png", captureBeyondViewport=False)["data"]
    path.write_bytes(base64.b64decode(data))


def main() -> int:
    if not DECK.exists():
        print("build/slides.html missing; run make deck", file=sys.stderr)
        return 1
    SHOTS.mkdir(parents=True, exist_ok=True)
    for old in SHOTS.glob("*.png"):
        old.unlink()
    proc = start_chrome()
    problems: list[str] = []
    try:
        cdp = CDP(page_ws())
        cdp.call("Page.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=False)
        open_deck(cdp, "", 0)
        total = cdp.js("Reveal.getTotalSlides()")
        has_notes = cdp.js("!!Reveal.getPlugin('notes')")
        if not has_notes:
            problems.append("notes plugin not registered")
        scale = cdp.js("Reveal.getScale()")
        print(f"{total} slides, reveal scale {scale:.3f}, viewport {W}x{H}, notes plugin {'on' if has_notes else 'MISSING'}\n")
        print(f"{'#':>2}  {'slide':<10} {'scrollH':>7} {'outside':>7} {'inner':>5} {'footGap':>7} {'minFont':>7} {'steps':>5}  status")
        for i in range(total):
            goto(cdp, i)
            step_shot = (lambda k, i=i: shot(cdp, SHOTS / f"slide-{i + 1:02d}-step-{k}.png")) if STEPS else None
            steps = show_all(cdp, step_shot)
            m = json.loads(cdp.js(MEASURE_JS))
            notes_len = cdp.js("(Reveal.getSlideNotes() || '').length")
            shot(cdp, SHOTS / f"slide-{i + 1:02d}.png")
            bad = []
            if m["scrollH"] > H or m["scrollW"] > W:
                bad.append(f"section scroll {m['scrollW']}x{m['scrollH']} > {W}x{H}")
            bad += [f"outside slide: {x}" for x in m["outside"]]
            bad += [f"inner overflow: {x}" for x in m["inner"]]
            bad += [f"font < {MIN_FONT}px: {x}" for x in m["small"]]
            if m["footGap"] is not None and m["footGap"] < FOOT_GAP:
                bad.append(f"content within {m['footGap']}px of the source line")
            bad += [f"{c} overlaps the source line" for c in m["chromeOverlap"]]
            bad += [f"chart: {x}" for x in m["chart"]]
            if m["hidden"]:
                bad.append(f"{m['hidden']} reveal step parts still hidden in the final state")
            if not notes_len:
                bad.append("no speaker notes")
            gap = "-" if m["footGap"] is None else str(m["footGap"])
            print(f"{i + 1:>2}  {m['id']:<10} {m['scrollH']:>7} {len(m['outside']):>7} {len(m['inner']):>5} {gap:>7}"
                  f" {m['minFont']:>7.0f} {steps:>5}  {'ok' if not bad else 'FAIL'}")
            for b in bad:
                print(f"      - {b}")
                problems.append(f"slide {i + 1}: {b}")

        dark_env = os.environ.get("DARK_SLIDES", "")
        dark = range(1, total + 1) if dark_env == "all" else [int(x) for x in dark_env.split(",")] if dark_env else DARK_SLIDES
        for n in [n for n in dark if n <= total]:
            open_deck(cdp, "?theme=dark", n - 1)
            show_all(cdp)
            is_dark = cdp.js("document.documentElement.classList.contains('theme-dark')")
            bg = cdp.js("getComputedStyle(document.body).backgroundColor")
            shot(cdp, SHOTS / f"dark-slide-{n:02d}.png")
            print(f"dark {n:>2}  theme-dark={is_dark} body bg {bg}")
            if not is_dark:
                problems.append(f"dark slide {n}: theme class not applied")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    shots = sorted(p.relative_to(ROOT).as_posix() for p in SHOTS.glob("*.png"))
    print(f"\n{len(shots)} screenshots in build/shots/")
    if problems:
        print(f"\nLAYOUT FAILED ({len(problems)})")
        return 1
    print("no overflow, no off-slide elements, no chart overlaps, body text >= 28px")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
