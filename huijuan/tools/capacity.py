# -*- coding: utf-8 -*-
"""文字容量估算（U6 / C6 / P4 用）。

为什么要自己算：`[image]` 未必装，而"这段字塞不塞得下"是出图前就必须拦的事。
宽度用字符类别近似（CJK/全角 1em、ASCII 0.5em、标点 0.5em），结果标 `approx=true`，
不假装是排版引擎的精确值。
"""
from __future__ import annotations

CJK_RANGES = (
    (0x1100, 0x115F), (0x2E80, 0xA4CF), (0xAC00, 0xD7A3),
    (0xF900, 0xFAFF), (0xFE30, 0xFE6F), (0xFF00, 0xFF60), (0xFFE0, 0xFFE6),
)


def char_em(ch: str) -> float:
    """单字符宽度（以字号为 1em）。"""
    o = ord(ch)
    if ch in " \t":
        return 0.25
    if ch in "\n":
        return 0.0
    for lo, hi in CJK_RANGES:
        if lo <= o <= hi:
            return 1.0
    if ch.isdigit():
        return 0.55
    if ch.isalpha():
        return 0.5
    return 0.5


def text_width_px(text: str, font_size: int) -> float:
    return sum(char_em(c) for c in text) * max(1, font_size)


def estimate_overflow(text: str, font_size: int, box) -> dict:
    """返回 {est_width, box_width, est_lines, overflow_ratio, approx}。

    overflow_ratio = 需要的总面积 / 框面积 - 1（<0 表示富余）。
    """
    x1, y1, x2, y2 = [int(v) for v in box]
    box_w = max(1, x2 - x1)
    box_h = max(1, y2 - y1)
    fs = max(1, int(font_size or 1))
    tw = text_width_px(text, fs)
    lines = max(1, int(tw / box_w) + (1 if tw % box_w else 0))
    need_area = box_w * lines * fs * 1.2          # 行高按 1.2 倍字号
    ratio = need_area / (box_w * box_h) - 1
    return {
        "text": text[:24],
        "est_width": round(tw, 1),
        "box_width": box_w,
        "est_lines": lines,
        "overflow_ratio": round(max(0.0, ratio), 4),
        "approx": True,
    }


def load_ratio(chars: int, font_size: int, panel_box) -> float:
    """C6 装载率：字符数 × 字号折算面积 ÷ 格面积（无量纲，跨尺寸可比）。"""
    x1, y1, x2, y2 = [int(v) for v in panel_box]
    area = max(1, (x2 - x1) * (y2 - y1))
    return (chars * max(1, font_size) ** 2) / area


if __name__ == "__main__":                       # 单点可跑（§7.1）
    import json
    print(json.dumps(estimate_overflow("这是一句十二个字的台词内容测试", 28, [0, 0, 200, 160]),
                     ensure_ascii=False, indent=2))
