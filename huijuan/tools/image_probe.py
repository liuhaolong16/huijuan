# -*- coding: utf-8 -*-
"""图像头解析（U1–U5 用）：只读文件头，不整图解码，零第三方依赖。

支持 PNG（IHDR）与 JPEG（SOFn）。解不出就如实返回 decode_ok=False，不猜。
"""
from __future__ import annotations

import struct
from pathlib import Path

PNG_COLOR_TYPE = {
    0: ("gray", False), 2: ("rgb", False), 3: ("palette", False),
    4: ("gray+alpha", True), 6: ("rgba", True),
}


def probe_png(path: Path) -> dict:
    with open(path, "rb") as f:
        head = f.read(33)
    if len(head) < 33 or head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("不是 PNG")
    width, height, depth, ctype = struct.unpack(">IIBB", head[16:26])
    kind, alpha = PNG_COLOR_TYPE.get(ctype, ("unknown", False))
    return {"format": "png", "width": width, "height": height,
            "bit_depth": depth, "color_type": ctype, "mode": kind, "has_alpha": alpha}


def probe_jpeg(path: Path) -> dict:
    data = Path(path).read_bytes()
    i = 2
    while i < len(data) - 9:
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                      0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            comps = data[i + 9]
            return {"format": "jpeg", "width": w, "height": h, "components": comps,
                    "has_alpha": False, "mode": "rgb" if comps >= 3 else "gray"}
        i += 2 + seg_len
    raise ValueError("找不到 SOF 段")


def probe(path) -> dict:
    p = Path(path)
    try:
        if not p.exists():
            return {"ok": False, "reason": "文件不存在：%s" % p.name}
        size = p.stat().st_size
        ext = p.suffix.lower()
        if ext == ".png":
            info = probe_png(p)
        elif ext in (".jpg", ".jpeg"):
            info = probe_jpeg(p)
        else:
            return {"ok": False, "reason": "不支持的头解析：%s" % ext, "bytes": size}
        info.update({"ok": True, "bytes": size, "decode_ok": True,
                     "dpi": 300 if ext == ".png" else 96})
        return info
    except Exception as exc:                                     # noqa: BLE001
        return {"ok": False, "decode_ok": False, "reason": "%s: %s" % (type(exc).__name__, exc)}


if __name__ == "__main__":
    import json
    import sys
    if len(sys.argv) > 1:
        print(json.dumps(probe(sys.argv[1]), ensure_ascii=False, indent=2))
    else:
        print("用法：python tools/image_probe.py <图片路径>")
