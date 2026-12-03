# Build Agents You Can Check

A short talk, written once in `deck/content.py` and rendered as a self-contained browser deck
(`build/slides.html`).

## Run

```sh
make run      # build, then serve on http://127.0.0.1:8765/slides.html (PORT=8766 to change)
make check    # build + static checks + headless Chrome screenshots and overflow measurement
```

`build/slides.html` is one file (reveal.js 6.0.2 and the theme inlined; no network). Add `?theme=dark` for the dark
variant; press `S` for speaker notes, which carry the sources.

Rebuilding replaces every slide, so edit `deck/content.py`, not the slides.

The repo root's `slides.html` is a published copy: after `make check`, run `cp build/slides.html ../slides.html`.

The ontology slide is laid out by [Graphviz](https://graphviz.org/), a graph layout tool: it ranks the boxes left
to right and orders them so no line crosses another. The positions are committed in `deck/graph_layouts.json`, so
building the deck needs no Graphviz. After changing that slide's nodes or edges, run `make layout` (needs
`brew install graphviz` or `apt install graphviz`); the build stops and tells you if you forget.
