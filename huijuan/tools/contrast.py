# -*- coding: utf-8 -*-
"""WCAG 2.x 对比度（C8 / P8 用）。纯计算。"""
from __future__ import annotations


def _srgb_to_lin(c: float) -> float:
    c = c / 255.0 if c > 1 else float(c)
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def luminance(color) -> float:
    """支持 '#rrggbb' / [r,g,b] / (r,g,b)。"""
    if isinstance(color, str):
        s = color.lstrip("#")
        if len(s) == 3:
            s = "".join(ch * 2 for ch in s)
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    else:
        r, g, b = [int(v) for v in color[:3]]
    return 0.2126 * _srgb_to_lin(r) + 0.7152 * _srgb_to_lin(g) + 0.0722 * _srgb_to_lin(b)


def ratio(fg, bg) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def check(fg, bg, need=4.5) -> dict:
    r = ratio(fg, bg)
    return {"fg": fg, "bg": bg, "ratio": round(r, 2), "required": need, "ok": r >= need}


if __name__ == "__main__":
    import json
    print(json.dumps(check("#111111", "#ffffff"), ensure_ascii=False, indent=2))
