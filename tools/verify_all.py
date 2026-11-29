# -*- coding: utf-8 -*-
"""交付前总检：一条命令跑完全部门，打印逐项 PASS/FAIL。

为什么要有它：单条命令跑 8 次门、人眼看 8 个 exit code 容易漏。
这里逐项显示退出码与耗时，任何一项非 0 就整体 exit 1。

用法：python tools/verify_all.py           # 全量
      python tools/verify_all.py --fast    # 只跑门（不跑 acceptance/dist）
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass

FAST = "--fast" in sys.argv
PY = sys.executable
BASE = [
    ("单元测试（41 项）", [PY, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"]),
    ("负控 10 条必须全红", [PY, "tests/negcontrol/run_all.py"]),
    ("验收四形态+交付+互证", [PY, "tests/acceptance.py"]),
    ("预算门", [PY, "tools/budget.py", "--strict"]),
    ("文档漂移门", [PY, "tools/doc_drift.py"]),
    ("许可/素材扫描", [PY, "tools/license_scan.py"]),
    ("吸收台账门", [PY, "tools/absorb_ledger.py", "--check"]),
    ("模板索引未过期", [PY, "tools/templates_index.py", "--check"]),
    ("版本四处一致", [PY, "tools/sync_version.py", "--check"]),
    ("CLI 契约测试", [PY, "-m", "unittest", "discover", "-s", "tests", "-p", "test_contract.py"]),
    ("上架材料门", [PY, "tools/check_store.py"]),
    ("降级基线与 CLI 逐门一致", [PY, "tools/check_degraded_parity.py"]),
    ("随包文档版本漂移", [PY, "tools/check_version_drift.py"]),
    ("文档命令可执行性", [PY, "tools/check_doc_refs.py"]),
    ("技能自检（skill-creator 清单）", [PY, "tools/verify_skill.py"]),
]
SLOW = [
    # build_dist 会清空 dist，必须排在 build_market 之前；verify_market 再验两遍产物。
    ("打包 + 校验和", [PY, "tools/build_dist.py"]),
    ("解压后验货（31/31/0）", [PY, "tools/verify_dist.py"]),
    ("平台专用包 + 校验和", [PY, "tools/build_market.py"]),
    ("上架包干净环境验货", [PY, "tools/verify_market.py"]),
    ("包内引用闭包（内置文件缺失）", [PY, "tools/check_package_refs.py"]),
]
EXTRA = [
    ("产品仓 == 真源子集", [PY, "tools/sync_product.py", "--check"], "HUIJUAN_PRODUCT_DIR"),
]

steps = BASE + ([] if FAST else SLOW) + EXTRA
env = dict(os.environ)
env["PYTHONIOENCODING"] = "utf-8"
rows = []
failed = 0
for entry in steps:
    name, cmd = entry[0], entry[1]
    need = entry[2] if len(entry) > 2 else None
    if need and not env.get(need):
        rows.append((name, "SKIP", 0.0, "未设 %s" % need))
        continue
    t0 = time.time()
    # 子进程输出必须显式 UTF-8：Windows 默认按 GBK 解码，会在读线程里抛 UnicodeDecodeError
    r = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    dt = time.time() - t0
    ok = r.returncode == 0
    tail = (r.stdout or r.stderr).strip().splitlines()
    rows.append((name, "PASS" if ok else "FAIL", dt, tail[-1] if tail else ""))
    if not ok:
        failed += 1

print("绘卷交付总检（%s）" % ("fast" if FAST else "full"))
for name, state, dt, tail in rows:
    print("  %-4s %-24s %6.1fs  %s" % (state, name, dt, tail[:90]))
print("汇总：%d 项，PASS %d / FAIL %d / SKIP %d"
      % (len(rows), sum(1 for r in rows if r[1] == "PASS"), failed,
         sum(1 for r in rows if r[1] == "SKIP")))
sys.exit(1 if failed else 0)
