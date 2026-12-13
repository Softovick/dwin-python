"""Small chart helpers on top of the panel's own widgets.

Two primitives cover most needs:

* real-time curves (display type ``0x20``) are fed with ``write_curve`` - the panel keeps
  a ring buffer per channel, so a host only pushes samples;
* bar charts are drawn by the basic-graphics widget (type ``0x21``), whose command list
  lives at a VP and is executed whenever that VP changes.

Everything here is plain protocol traffic, so it works identically from Python, Go and
Rust and needs no special firmware support.
"""

from __future__ import annotations


def clear(dev, vp: int, box, colour: int = 0x0000) -> None:
    """Fill ``box``: CMD 4 (rectangle), one rect, then the terminator."""
    xs, ys, xe, ye = box
    dev.write_vp(vp, [0xFF00])                  # force a change, otherwise a repeat is a no-op
    dev.write_vp(vp, [0x0004, 1, xs, ys, xe, ye, colour, 0xFF00])


def bars(dev, vp: int, values, box, vmax: int = 100, colour: int = 0x07E0,
         background: int | None = None, gap: int = 2) -> None:
    """Draw a vertical bar chart inside ``box`` (xs, ys, xe, ye).

    Each bar is one rectangle command; the list is rewritten in small groups so it never
    exceeds one 0x82 frame.  Values outside 0..vmax are clamped.
    """
    xs, ys, xe, ye = box
    if background is not None:
        clear(dev, vp, box, background)
    values = list(values)
    if not values:
        return
    width = xe - xs
    slot = max(1, width // len(values))
    origin_y = ys
    height = ye - ys
    rects = []
    for i, value in enumerate(values):
        h = int(max(0, min(vmax, value)) * height / vmax) if vmax else 0
        x0 = xs + i * slot + gap // 2
        x1 = min(xe, xs + (i + 1) * slot - gap // 2) - 1
        y0 = ye - h
        rects.append([0x0004, 1, x0, y0, x1, ye - 1, colour])
    # 7 words per rect; 100 words keeps the command list inside one frame.
    chunk = []
    for rect in rects:
        if len(chunk) + len(rect) + 1 > 100:
            dev.write_vp(vp, chunk + [0xFF00])
            chunk = []
        chunk += rect
    if chunk:
        dev.write_vp(vp, chunk + [0xFF00])


def push(dev, channel: int, values) -> None:
    """Push one sample (or a run) to a curve channel; channels are 0..7."""
    dev.write_curve(1 << (channel & 7), list(values))
