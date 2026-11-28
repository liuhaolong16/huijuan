# -*- coding: utf-8 -*-
"""二维码几何（P6）。**不生成二维码图像**，只判几何是否可扫。

三条判据都来自印刷常识：静区不足 4 模块必然扫不出；边长太小（<20mm 或 <120px）
在手机上对不上焦；单模块小于 2px 时打印会糊成一团。
"""
from __future__ import annotations


def mm_from_px(v: float, dpi: int = 300) -> float:
    return round(float(v) / int(dpi) * 25.4, 2)


def check(qr: dict, box, dpi: int = 300) -> dict:
    """qr: {modules, quiet_zone_modules}；box: [x1,y1,x2,y2]（那一个二维码元素的框）。"""
    modules = int(qr.get("modules") or 0)
    qz = int(qr.get("quiet_zone_modules") or 0)
    x1, y1, x2, y2 = [int(v) for v in box]
    side_px = min(x2 - x1, y2 - y1)
    side_mm = mm_from_px(side_px, dpi)
    total_modules = modules + 2 * qz
    module_px = round(side_px / total_modules, 2) if total_modules else 0
    return {
        "modules": modules, "quiet_zone_modules": qz,
        "side_px": side_px, "side_mm": side_mm,
        "module_px": module_px,
        "quiet_zone_mm": round(qz * module_px, 2),
        "ecc": qr.get("ecc"),
        "payload_declared": bool(qr.get("payload")),
    }


def verdicts(geo: dict, min_modules: int = 4, min_side_mm: float = 20,
             min_side_px: int = 120, min_module_px: float = 2.0) -> list:
    bad = []
    if geo["quiet_zone_modules"] < min_modules:
        bad.append("静区 %d 模块 < %d（扫不出）" % (geo["quiet_zone_modules"], min_modules))
    if geo["side_mm"] < min_side_mm:
        bad.append("边长 %.1fmm < %.0fmm" % (geo["side_mm"], min_side_mm))
    if geo["side_px"] < min_side_px:
        bad.append("边长 %dpx < %dpx" % (geo["side_px"], min_side_px))
    if geo["module_px"] < min_module_px:
        bad.append("单模块 %.2fpx < %.1fpx（打印会糊）" % (geo["module_px"], min_module_px))
    return bad


if __name__ == "__main__":
    import json
    print(json.dumps(check({"modules": 25, "quiet_zone_modules": 4}, [0, 0, 283, 283]), ensure_ascii=False, indent=2))
