"""Page previews: what the panel shows once the runtime wrote the default language.

The background goes through the same image library as the firmware; the text widgets are
drawn on top from the project's own font library, advancing like the kernel (each glyph is
trimmed to its ink columns). Values, bars and curves are runtime data and keep their
frames only, and widgets that use the kernel font (`lib: 0`, `encode: 2`) are skipped -
that font lives in the panel.
"""
from __future__ import annotations

from pathlib import Path

from . import icl
from .fonts import read_glyph


def render(project, out_dir) -> list[Path]:
    """Write `<out_dir>/page<id>.png` for every page that has a background."""
    from PIL import Image

    from .build import build_all

    files = build_all(project)
    blobs = []
    for icl_id in (project.background_icl, project.background_icl2):
        if icl_id:
            blob = files.get(f"{icl_id:02d}_background.icl")
            if blob:
                blobs.append(blob)
    if not blobs:
        return []
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    pages_seen = set()
    for blob in blobs:
      for page_id, jpeg in sorted(icl.parse(blob).items()):
        if page_id in pages_seen:
            continue
        pages_seen.add(page_id)
        page = next((p for p in project.pages if p.id == page_id), None)
        if page is None:
            continue
        img = Image.open(__import__("io").BytesIO(jpeg)).convert("RGB")
        if img.size != (project.width, project.height):
            img = img.resize((project.width, project.height))
        draw = img.load()
        for widget in page.display:
            _text(project, widget, draw)
        path = out_dir / f"page{page_id}.png"
        img.save(path)
        written.append(path)
    return written


def _text(project, widget: dict, draw) -> None:
    if widget.get("type") != "text":
        return
    text = _string(project, widget)
    if not text:
        return
    lib, cell = _font(project, widget)
    if lib is None:
        return
    data = text.encode("cp1251", errors="replace")
    pen = int(widget.get("x", 0))
    top = int(widget.get("y", 0))
    colour = _rgb(widget.get("color", "#ffffff"))
    for code in data:
        if code == 0x20:
            pen += 5
            continue
        rows = read_glyph(lib, code, *cell)
        cols = [x for x in range(cell[0]) if any(row[x] for row in rows)]
        if not cols:
            pen += 1
            continue
        first, last = cols[0], cols[-1]
        for y, row in enumerate(rows):
            for x in range(first, last + 1):
                if row[x]:
                    draw[pen + x - first, top + y] = colour
        pen += last - first + 2


def _string(project, widget: dict) -> str:
    key = widget.get("lang")
    if key is not None:
        return project.languages.get(project.lang_default, {}).get(key, "")
    if "vp" in widget:
        value = project.variables.get(_num(widget["vp"]))
        return value if isinstance(value, str) else ""
    return ""


def _font(project, widget: dict):
    lib_id = _num(widget.get("lib", 0))
    if lib_id == 0 or _num(widget.get("encode", 0)) == 2:
        return None, (16, 16)
    width = _num(widget.get("size", 16))
    cell = (width, _num(widget.get("size_y", width)))
    for spec in project.font_specs:
        if _num(spec.get("id", 0)) == lib_id and spec.get("file"):
            return Path(spec["file"]).read_bytes(), cell
    return None, cell


def _num(value) -> int:
    if isinstance(value, str):
        return int(value, 0)
    return int(value)


def _rgb(word) -> tuple[int, int, int]:
    if isinstance(word, str):
        s = word.lstrip("#")
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (word >> 11) & 0x1F, (word >> 5) & 0x3F, word & 0x1F
    return r << 3 | r >> 2, g << 2 | g >> 4, b << 3 | b >> 2
