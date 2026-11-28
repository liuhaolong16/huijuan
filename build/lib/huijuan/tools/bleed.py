# -*- coding: utf-8 -*-
"""出血与安全区几何（P1 / P2 用）。纯几何，无 I/O。"""
from __future__ import annotations


def mm_to_px(mm: float, dpi: int = 300) -> int:
    return int(round(float(mm) / 25.4 * int(dpi)))


def _box(b):
    x1, y1, x2, y2 = [int(v) for v in b]
    return [min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)]


def bleed_ok(box, canvas, bleed_mm) -> dict:
    """判一个框是否四边出画布（出血）且出血量 ≥ 声明值。"""
    b = _box(box)
    w, h = int(canvas[0]), int(canvas[1])
    edges = {
        "left": b[0] <= 0, "top": b[1] <= 0,
        "right": b[2] >= w, "bottom": b[3] >= h,
    }
    all_edges = all(edges.values())
    # 出血量：按最浅的一条边算（四边都得够）
    over = {
        "left": max(0, -b[0]), "top": max(0, -b[1]),
        "right": max(0, b[2] - w), "bottom": max(0, b[3] - h),
    }
    mm = min(over.values()) if all_edges else 0
    return {"bleed_mm": mm, "all_edges": all_edges, "edges": edges, "over_px": over,
            "declared_mm": bleed_mm}


def safe_violations(el_box, panel_box, safe_mm, dpi=300) -> list:
    """元素是否离格边不足安全距（文字/关键元素贴边会被裁）。"""
    safe_px = mm_to_px(safe_mm, dpi)
    e = _box(el_box)
    p = _box(panel_box)
    out = []
    for name, gap in (("left", e[0] - p[0]), ("top", e[1] - p[1]),
                      ("right", p[2] - e[2]), ("bottom", p[3] - e[3])):
        if gap < safe_px:
            out.append({"edge": name, "gap_px": gap, "required_px": safe_px})
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(bleed_ok([-9, -9, 1089, 1929], [1080, 1920], 3), ensure_ascii=False, indent=2))
