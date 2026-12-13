"""Default look of a generated screen, and the hook an application uses to replace it.

Nothing here is specific to a demo: `DEFAULT` is the stock dark-blue palette the example
generators draw with, and an application passes its own mapping (or a project's
`project.theme` block) to `load()` to get a different look. The compiler itself only paints
the "updating" page, and reads `bg`/`accent`/`track`/`ink` from the same block.

    from dwin.adv.theme import DEFAULT, load, rgb
    t = load({"bg": "#000000", "accent": "#FFCD00"})
    Image.new("RGB", (480, 320), rgb(t["bg"]))
"""
from pathlib import Path

# Stock palette. Colours are "#RRGGBB"; the extra keys (logo, font, dim ...) are free for
# the application's drawing code - the compiler ignores everything but bg/accent/track/ink.
DEFAULT = {
    "bg": "#0c101e",          # page background
    "bar": "#245c96",         # header and footer strip
    "ink": "#ebebf5",         # primary text
    "title": "#ffffff",       # header title
    "dim": "#96a0be",         # secondary text
    "button": "#2c3e6e",      # button fill
    "button_edge": "#7896d2", # button border
    "accent": "#3ba7ff",      # highlighted values, chart channel 0
    "accent2": "#ffd23b",     # chart channel 1
    "track": "#1c2740",       # empty part of the progress bar
    "rule": "#28385c",        # separator lines
    "frame": "#465a82",       # chart and list outlines
    "field": "#5a78aa",       # text-input outline
    "logo": None,             # PNG drawn in the header, already recoloured for the theme
    "logo_height": 18,
    "font": "LiberationSans-Regular.ttf",
}


def rgb(v) -> tuple:
    """'#RRGGBB' (or an int) to the Pillow RGB tuple."""
    if isinstance(v, int):
        if v <= 0xFFFF:                      # already RGB565, as the compiler stores it
            return (((v >> 11) & 0x1F) * 255 // 31, ((v >> 5) & 0x3F) * 255 // 63,
                    (v & 0x1F) * 255 // 31)
        return ((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF)
    s = str(v).lstrip("#")
    if len(s) != 6:
        raise ValueError(f"colour must be #RRGGBB, got {v!r}")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


def load(theme: dict | None = None, base: Path | None = None) -> dict:
    """DEFAULT overridden by `theme`; paths in the mapping resolve against `base`."""
    t = dict(DEFAULT)
    for key, value in (theme or {}).items():
        t[key] = value
    if t.get("logo") and base is not None:
        t["logo"] = str(base / t["logo"])
    return t
