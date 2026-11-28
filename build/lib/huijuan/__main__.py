# -*- coding: utf-8 -*-
"""`python -m huijuan` 入口（Node 包装与 Python 直接调用共用同一个 CLI）。"""
import sys

from .core.cli import main

if __name__ == "__main__":
    sys.exit(main())
