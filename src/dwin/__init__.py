"""DWIN DGUS II display toolkit.

    from dwin import DWIN
    with DWIN("/dev/ttyUSB0") as d:
        d.write_vp(0x5001, [123])
        print(d.version(), d.resolution())
"""

from .client import DWIN, Event, TouchEvent
from .protocol import DWINError, DWINProtocolError, DWINTimeout
from .values import decode, fixed, text_to_words, to_words, words_to_text

__all__ = [
    "DWIN", "Event", "TouchEvent", "DWINError", "DWINProtocolError", "DWINTimeout",
    "to_words", "decode", "fixed", "text_to_words", "words_to_text",
]
