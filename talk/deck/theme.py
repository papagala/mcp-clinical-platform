"""Colour tokens for both themes, and the font presets for Google Slides.

build_deck.py turns THEMES into CSS variables; check.py tests their contrast. Light is the default; dark is
selected with ?theme=dark on the URL. accent is for fills and rules (progress bar, markers). accent_text is the
same clay hue, darkened in light mode only, because #D97757 on ivory is about 3:1 and too faint for small text.
"""

THEMES = {
    "light": {
        "bg": "#FAF9F5",
        "surface": "#F0EEE6",
        "ink": "#141413",
        "body": "#3D3D3A",
        "muted": "#6F6E68",
        "hairline": "#E8E6DC",
        "accent": "#D97757",
        "accent_text": "#B5532F",
    },
    "dark": {
        "bg": "#141413",
        "surface": "#262522",
        "ink": "#FAF9F5",
        "body": "#D2D0C8",
        "muted": "#9C9A92",
        "hairline": "#33322E",
        "accent": "#D97757",
        "accent_text": "#D97757",
    },
}

# (foreground token, background token, minimum ratio, what it is used for)
# 4.5 = WCAG AA for normal text; 3.0 = large text (24 px+, or 18.7 px+ bold) and non-text marks.
CONTRAST_RULES = [
    ("ink", "bg", 4.5, "titles"),
    ("body", "bg", 4.5, "body text, source line"),
    ("body", "surface", 4.5, "text in cards"),
    ("ink", "surface", 4.5, "card titles"),
    ("accent_text", "bg", 4.5, "kicker and key words"),
    ("accent_text", "surface", 3.0, "large accent text in cards"),
    ("muted", "bg", 3.0, "large secondary text, slide number (24 px+)"),
    ("muted", "surface", 3.0, "large secondary text in cards"),
    ("accent", "bg", 2.9, "progress bar and decorative rules only (non-essential marks)"),
]

# Google Slides only; the HTML deck uses the system stacks in theme.css. Slides renders any font it doesn't know as
# Arial. "google" uses Google Fonts that exist in every Slides account. "roche" needs the Roche Slides theme applied
# to the presentation first; that theme also draws the logo and the slide number, so the deck skips its own counter.
FONTS = {
    "google": {"serif": "Source Serif 4", "sans": "Inter", "mono": "JetBrains Mono", "theme_numbers": False},
    "roche": {"serif": "Roche Serif", "sans": "Roche Sans", "mono": "JetBrains Mono", "theme_numbers": True},
}
