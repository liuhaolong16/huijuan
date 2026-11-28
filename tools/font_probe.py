# -*- coding: utf-8 -*-
"""字体探测与替代链（U7 用）。**只探测、不内嵌**（字体许可风险，§7.4）。

三平台字体目录分别探测，不假设字体名；找不到不静默用默认字体——
调用方必须把替代链写进 `substitution[]`，否则 U7 判红。
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

SUBSTITUTION = {
    "思源黑体": ["Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", "PingFang SC", "sans-serif"],
    "思源宋体": ["Noto Serif CJK SC", "Source Han Serif SC", "SimSun", "Songti SC", "serif"],
}
DEFAULT_WANTED = ["思源黑体", "思源宋体"]

# 字体族名 ≠ 文件名：Windows 上雅黑是 msyh.ttc、宋体是 simsun.ttc、苹方是 PingFang.ttc。
# 只按族名匹配会永远报「缺字体」，所以这里给每个候选补文件名别名。
FILE_ALIASES = {
    "Microsoft YaHei": ["msyh", "msyhl", "msyhbd"],
    "SimSun": ["simsun"],
    "Noto Sans CJK SC": ["notosanscjk", "notosanssc", "notosanscjk-regular"],
    "Noto Serif CJK SC": ["notoserifcjk", "notoserifsc"],
    "Source Han Sans SC": ["sourcehansans"],
    "Source Han Serif SC": ["sourcehanserif"],
    "PingFang SC": ["pingfang"],
    "Songti SC": ["songti"],
}


def font_dirs() -> list:
    if sys.platform.startswith("win"):
        windir = os.environ.get("WINDIR") or (os.environ.get("SystemRoot") or "C:" + os.sep + "Windows")
        dirs = [Path(windir) / "Fonts"]
        local = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"
        if local.parent.exists():
            dirs.append(local)
    elif sys.platform == "darwin":
        dirs = [Path("/System/Library/Fonts"), Path("/Library/Fonts"), Path.home() / "Library" / "Fonts"]
    else:
        dirs = [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"),
                Path.home() / ".local/share/fonts", Path.home() / ".fonts"]
    return [d for d in dirs if d.exists()]


def _installed_names() -> set:
    names = set()
    for d in font_dirs():
        try:
            for f in d.iterdir():
                if f.is_file():
                    names.add(f.name.casefold())
        except OSError:
            continue
    return names


def _match(chain: list, names: set):
    for cand in chain:
        keys = [cand] + FILE_ALIASES.get(cand, [])
        for key in keys:
            k = key.casefold().replace(" ", "")
            if not k:
                continue
            for n in names:
                if k in n.replace(" ", ""):
                    return cand
    return None


def probe_fonts(wanted=None) -> dict:
    wanted = wanted or DEFAULT_WANTED
    names = _installed_names()
    found, missing = [], []
    for want in wanted:
        chain = SUBSTITUTION.get(want, [])
        hit = _match([want] + chain, names)
        if hit:
            found.append({"want": want, "hit": hit, "how": "exact" if hit == want else "substitute"})
        else:
            missing.append(want)
    return {"probed": len(wanted), "missing": missing, "found": found,
            "dirs": [str(d) for d in font_dirs()]}


def substitution_chain(font_name: str) -> list:
    return SUBSTITUTION.get(font_name, ["sans-serif"])


if __name__ == "__main__":
    import json
    print(json.dumps(probe_fonts(), ensure_ascii=False, indent=2))
