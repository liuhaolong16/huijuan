#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""绘卷 CLI 入口。逻辑在 core/cli.py，本文件只负责把技能根放进 sys.path。

这样 `python bin/huijuan.py ...` 与 `pipx install` 后的 `huijuan ...` 走同一份实现。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
