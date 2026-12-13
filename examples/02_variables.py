#!/usr/bin/env python3
"""Typed VP access: ints, fixed point, floats and text."""
from dwin import DWIN
from dwin.values import fixed, f32, text_to_words, to_fixed, to_words, words_to_text

with DWIN("auto") as d:
    d.write_vp(0x5001, to_words(1234))
    d.write_vp(0x5002, to_fixed(12.34, 2))
    d.write_vp(0x5004, to_words(1.5, size=4))
    d.write_vp(0x5010, text_to_words("привет", "cp1251"))

    print("u16   ", d.read_vp(0x5001)[0])
    print("fixed ", fixed(d.read_vp(0x5002), 2))
    print("f32   ", f32(d.read_vp(0x5004, 2)))
    print("text  ", words_to_text(d.read_vp(0x5010, 6), "cp1251"))
