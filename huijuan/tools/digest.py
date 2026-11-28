# -*- coding: utf-8 -*-
"""判据 digest 的独立入口（与 core/digest.py 同源，不复制算法）。"""
from __future__ import annotations

import json
import sys

from huijuan.core.digest import criteria_digest, gate_count, load_gates


def summary() -> dict:
    return {"criteria_digest": criteria_digest(), "gate_count": gate_count(),
            "groups": {g: sum(1 for x in load_gates() if x.get("group") == g) for g in ("U", "C", "S", "P")}}


if __name__ == "__main__":
    if "--gates" in sys.argv:
        print(json.dumps(load_gates(), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(summary(), ensure_ascii=False, indent=2))
