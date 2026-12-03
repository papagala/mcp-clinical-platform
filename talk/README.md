# Build Agents You Can Check

A short talk, written once in `deck/content.py` and rendered two ways: a self-contained browser deck
(`build/slides.html`) and native Google Slides.

## Run

```sh
make run      # build, then serve on http://127.0.0.1:8765/slides.html (PORT=8766 to change)
make check    # build + static checks + headless Chrome screenshots and overflow measurement
```

`build/slides.html` is one file (reveal.js 6.0.2 and the theme inlined; no network). Add `?theme=dark` for the dark
variant; press `S` for speaker notes, which carry the sources.

## Google Slides

```sh
make gslides-login                 # once per laptop: scopes drive.file and presentations only
make gslides                       # new presentation in your Drive
make gslides ID=<id>               # replace the slides of an existing one (its theme stays)
make gslides FROM=<id> FONTS=roche # copy a Roche-themed deck, then fill it: Roche fonts, logo, slide numbers
make gslides ID=<id> PPTX=1        # also download build/<title>.pptx
```

Rebuilding replaces every slide, so edit `deck/content.py`, not the slides.

The repo root's `slides.html` is a published copy: after `make check`, run `cp build/slides.html ../slides.html`.
