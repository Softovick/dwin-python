"""Widget tables for 13.bin and 14.bin.

The tables are generated from the vendor manual (``T5L DGUS II`` chapters 6-7) and
installed next to this module as ``widgets.json``. They list every documented widget,
its record size and the byte offset of every field, so the YAML compiler can accept all
28 display and 13 touch control types without a hand written constructor per type.
"""

from __future__ import annotations

import json
from functools import lru_cache
from importlib.resources import files


@lru_cache(maxsize=1)
def tables() -> dict:
    raw = files("dwin.spec").joinpath("widgets.json").read_text(encoding="utf-8")
    return json.loads(raw)


def display_types() -> dict[str, dict]:
    return tables()["display"]


def touch_types() -> dict[str, dict]:
    return tables()["touch"]


def display_type(name: str | int) -> tuple[str, dict]:
    """Resolve a display type by YAML name, alias or numeric code."""
    table = display_types()
    if isinstance(name, int):
        for key, entry in table.items():
            if entry["code"] == name:
                return key, entry
        raise ValueError(f"unknown display type code 0x{name:02X}")
    key = str(name)
    key = DISPLAY_ALIASES.get(key, key)
    if key not in table:
        known = ", ".join(sorted(table))
        raise ValueError(f"unknown display type {name!r}; known: {known}")
    return key, table[key]


def touch_type(name: str | int) -> tuple[str, dict]:
    """Resolve a touch type by YAML name, alias or numeric code."""
    table = touch_types()
    if isinstance(name, int):
        for key, entry in table.items():
            if entry["code"] == name:
                return key, entry
        raise ValueError(f"unknown touch type code 0x{name:04X}")
    key = str(name)
    key = TOUCH_ALIASES.get(key, key)
    if key not in table:
        known = ", ".join(sorted(table))
        raise ValueError(f"unknown touch type {name!r}; known: {known}")
    return key, table[key]


DISPLAY_ALIASES = {
    "icon": "variable_icon",
    "animation": "animation_icon",
    "slider": "slider_display",
    "artistic": "artistic_variables",
    "animation_icon": "animation_icon",
    "rotation": "icon_rotation",
    "page_transition": "icon_page_tran",
    "overlay": "icon_overlay",
    "batch_icon": "batch_variable_icon",
    "data": "data_variables",
    "text": "text_display",
    "rtc": "rtc_display_text",
    "watch": "rtc_display_watch",
    "hex": "hex_data",
    "scroll": "text_scroll",
    "window": "data_window",
    "dgus_text": "dgusii_text",
    "roll": "roll_character",
    "gtf": "gtf_icon_font",
    "curve": "real_time_curves",
    "graphics": "basic_graphics",
    "bar": "process_bar",
    "zone": "zone_scrolling",
    "qr": "qr_code",
    "transmit": "data_transmit",
    "video": "video",
}

TOUCH_ALIASES = {
    "key": "key",
    "return_key": "return_key_code",
    "input": "data_input",
    "text_input": "ascii_text_input",
    "gbk": "gbk_input",
    "inc": "incremental_adjustment",
    "incremental": "incremental_adjustment",
    "drag": "drag_adjustment",
    "popup": "popup_menu",
    "sync": "synchrodata_return",
    "rotation": "rotation_adjustment",
    "slide_adjust": "sliding_adjustment",
    "slide": "page_sliding",
    "icon_select": "slide_icon_sel",
    "bit": "bit_button",
}
