"""Image preparation for DWIN icon/background libraries.

The panel stores baseline JPEGs in a ``DGUS_3`` container.  This module turns a PNG or
JPEG into a JPEG that fits the T5L decoder, with a configurable optimization ladder:
quality first, then (for icons only) a smaller raster.  ``max_bytes`` is the per-image
limit; the caller also checks the 256 KiB flash slot.
"""

from __future__ import annotations

import io

from .icl import JPEG_LIMIT_T5L1, JPEG_LIMIT_T5L2, encode_image

LIMITS = {"t5l1": JPEG_LIMIT_T5L1, "t5l2": JPEG_LIMIT_T5L2}


def limit_for(name: str) -> int:
    try:
        return LIMITS[str(name).lower()]
    except KeyError as exc:
        raise ValueError(f"unknown image limit {name!r}; use t5l1 or t5l2") from exc


def encode_optimised(img, quality: int = 90, max_bytes: int = JPEG_LIMIT_T5L1,
                     min_quality: int = 60, allow_shrink: bool = False) -> bytes:
    """Encode ``img`` as baseline JPEG and, if needed, step quality down to fit.

    ``allow_shrink`` is off for backgrounds (they must stay at the canvas size) and on
    for icons.  The caller gets a clear error instead of an image the panel will reject.
    """
    q = max(1, min(100, int(quality)))
    floor = max(1, min(q, int(min_quality)))
    rgb = img.convert("RGB") if img.mode != "RGB" else img
    while True:
        data = encode_image(rgb, quality=q)
        if len(data) <= max_bytes:
            return data
        if q > floor:
            q = max(floor, q - 5)
            continue
        if not allow_shrink:
            raise ValueError(
                f"JPEG is {len(data)} bytes at quality {q}, limit {max_bytes}; "
                f"lower jpeg_quality, shrink the art or use image_limit: t5l2")
        w, h = rgb.size
        if w <= 16 or h <= 16:
            raise ValueError(f"JPEG still {len(data)} bytes at {w}x{h}, limit {max_bytes}")
        rgb = rgb.resize((max(1, int(w * 0.9)), max(1, int(h * 0.9))))
        q = int(quality)


def load(path, size: tuple[int, int] | None = None):
    """Open an image, optionally resizing it to ``size`` (width, height)."""
    from PIL import Image

    img = Image.open(path)
    img.load()
    if size is not None and img.size != tuple(size):
        img = img.resize(tuple(size))
    return img
