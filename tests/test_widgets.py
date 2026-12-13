import pytest

from dwin.adv import display, record, spec, touch
from dwin.adv.build import color

COLOR = color("#ffffff")


def test_every_documented_widget_packs():
    for name in spec.display_types():
        rec = record.pack_display(name, {"type": name, "vp": 0x5000, "x": 1, "y": 2,
                                         "box": [0, 0, 10, 10], "text": "x"})
        assert len(rec) == 32
        assert rec[0] == 0x5A
    for name in spec.touch_types():
        rec = record.pack_touch(name, {"type": name, "vp": 0x5000,
                                       "area": [0, 0, 10, 10]})
        sizes = {e["size"] for e in [spec.touch_types()[name]]}
        assert len(rec) in sizes
    key = record.pack_touch("key", {"type": "key", "area": [1, 2, 3, 4],
                                    "key": 0x31, "page": 5})
    assert len(key) == 16 and key[0x0A:0x0C] == b"\x00\x05"


def test_generic_and_typed_records_match():
    assert record.pack_display("data", {
        "type": "data", "vp": 0x5000, "x": 10, "y": 20, "color": "#ffffff",
        "size": 24, "digits": 5, "decimals": 2, "var_type": 1, "align": "right",
        "zeros": True, "unit": "kg", "lib": 30,
    }) == display.Display.data(0x5000, 10, 20, COLOR, font_size=24, digits=5,
                               decimals=2, var_type=1, align="right", zeros=True,
                               unit="kg", lib=30)
    assert record.pack_display("text", {
        "type": "text", "vp": 0x5000, "x": 10, "y": 20, "color": "#ffffff",
        "box": [0, 0, 100, 30], "length": 20, "size": 14, "size_y": 16,
        "lib": 30, "encode": 0, "spacing": True,
    }) == display.Display.text(0x5000, 10, 20, COLOR, (0, 0, 100, 30), length=20,
                               font_x=14, font_y=16, font_id=30, encode=0, spacing=True)
    assert record.pack_display("variable_icon", {
        "type": "icon", "vp": 0x5000, "x": 1, "y": 2, "min": 0, "max": 100,
        "icon": (3, 9, 48), "layer": 0, "filter": 0,
    }) == display.Display.icon(0x5000, 1, 2, 0, 100, 3, 9, 48, mode=0, layer=0,
                               filter_set=0)
    assert record.pack_display("process_bar", {
        "type": "bar", "vp": 0x5000, "box": [2, 3, 100, 50], "fg": "#00ff00",
        "bg": "#202020", "border": "#ffffff", "min": 0, "max": 100,
        "direction": "right", "report_percent": True, "vp_rt": 0x5001,
    }) == display.Display.bar(0x5000, (2, 3, 100, 50), fg=COLOR if False else 0x07E0,
                               bg=0x2104, border=0xFFFF, v_min=0, v_max=100,
                               direction="right", report_percent=True, vp_rt=0x5001)
    assert record.pack_touch("return_key_code", {
        "type": "return_key", "area": [1, 2, 3, 4], "vp": 0x5000, "key": 0x31,
        "vp_mode": 1, "hold": 5, "auto_upload": True, "page": 7,
    }) == touch.Touch.return_key(0, [1, 2, 3, 4], 0x5000, 0x31, vp_mode=1,
                                 hold_10ms=5, auto_upload=True, page=7)


def test_unknown_property_is_rejected():
    with pytest.raises(ValueError, match="unknown properties"):
        record.pack_display("data", {"type": "data", "vp": 0x5000, "typo": 1})


def test_text_font_slots_follow_encode_mode():
    rec = record.pack_display("text", {"type": "text", "vp": 1, "lib": 30,
                                       "encode": 0, "box": [0, 0, 10, 10]})
    assert rec[0x18] == 0 and rec[0x19] == 30       # font0_id / font1_id
    rec = record.pack_display("text", {"type": "text", "vp": 1, "lib": 30,
                                       "encode": 2, "box": [0, 0, 10, 10]})
    assert rec[0x18] == 30 and rec[0x19] == 30


def test_text_uses_font1_and_keeps_font0_zero():
    from dwin.adv.display import Display
    rec = Display.text(0x5000, 1, 2, 0xFFFF, (1, 2, 90, 30), 10,
                       font_x=14, font_y=16, font_id=30, encode=0)
    assert rec[24] == 0, "Font0_ID must be zero in encode mode 0"
    assert rec[25] == 30, "the library goes into Font1_ID"
