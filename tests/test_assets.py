from pathlib import Path

import pytest
from PIL import Image

from dwin.adv import icl, image
from dwin.adv.fonts import build_cp1251_font, text_width

HERE = Path(__file__).resolve().parents[1]
TTF = HERE / "demo" / "assets" / "LiberationSans-Regular.ttf"


def test_cp1251_font_has_one_cell_per_byte():
    if not TTF.exists():
        pytest.skip("demo font is not present")
    lib = build_cp1251_font(str(TTF), 14, 16)
    assert len(lib) == 256 * 2 * 16
    assert text_width(lib, "ПРИВЕТ".encode("cp1251"), 14, 16) > 30


def test_icl_roundtrip_keeps_jpeg():
    img = Image.new("RGB", (32, 16), (200, 30, 40))
    jpg = image.encode_optimised(img, quality=80)
    blob = icl.build({3: jpg})
    parsed = icl.parse(blob)
    assert 3 in parsed
    assert Image.open(__import__("io").BytesIO(parsed[3])).size == (32, 16)


def test_image_quality_ladder_refuses_impossible_limit():
    img = Image.new("RGB", (64, 64))
    for x in range(64):
        for y in range(64):
            img.putpixel((x, y), ((x * 7) & 255, (y * 11) & 255, (x * y) & 255))
    with pytest.raises(ValueError):
        image.encode_optimised(img, quality=90, max_bytes=100, min_quality=60)
    data = image.encode_optimised(img, quality=90, max_bytes=5000, min_quality=10)
    assert len(data) <= 5000


def test_icon_shrinks_until_it_fits():
    img = Image.new("RGB", (256, 256), (1, 2, 3))
    data = image.encode_optimised(img, quality=95, max_bytes=900, min_quality=90,
                                  allow_shrink=True)
    assert len(data) <= 900
