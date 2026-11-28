# -*- coding: utf-8 -*-
"""绘卷（huijuan）· 静态图像与版面链路。

唯一顶级包。对外只暴露两类东西：
1. `--json` CLI 契约（`huijuan <cmd> --json`），供插件/商店/第三方适配；
2. 9 个纯函数（见 `core/__init__.py`）。

版本只有一个真源：本包内 `VERSION` 文件。pyproject / SKILL front-matter /
插件清单都由 `tools/sync_version.py` 同步，不许各写各的。
"""
from __future__ import annotations

from pathlib import Path

__all__ = ["__version__", "VERSION"]

VERSION = "1.1.0"

_pkg = Path(__file__).resolve().parent
_vf = _pkg / "VERSION"
if _vf.exists():
    VERSION = _vf.read_text(encoding="utf-8").strip()

__version__ = VERSION
