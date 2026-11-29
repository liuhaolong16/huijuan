# -*- coding: utf-8 -*-
"""S3：把绘卷装进开源仓 —— 生成 `aigc-plugin/skills/huijuan/`（技能形态）。

为什么要重新排布而不是整目录复制：插件侧的技能约定是
`skills/<name>/SKILL.md` 在**根**，而源码树把它放在包内（`huijuan/skill/`）以便随 wheel 分发。
本脚本负责这一次映射，产出**自包含、零绝对路径**的技能目录。

不含：`__pycache__`、`.git`、样例产物（pages/gates/dist/jobs/.huijuan）。
"""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
DST_ROOT = Path(os.environ["HUIJUAN_PLUGIN_SKILLS"]) if os.environ.get("HUIJUAN_PLUGIN_SKILLS") else None

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass

MAP = [
    ("huijuan/skill/SKILL.md", "SKILL.md"),
    ("huijuan/skill/references", "references"),
    ("huijuan/skill/templates", "templates"),
    ("huijuan", "huijuan", {"skill"}),                  # 包本身，但不再嵌套 skill/
    ("bin", "bin"),
    ("tests", "tests"),
    ("tools", "tools"),                                 # 开发门：技能目录要能自己跑预算/漂移/许可/分发
    ("contracts", "contracts"),                          # CLI 契约：tests/test_contract.py 要读它
    ("examples", "examples"),
    ("docs", "docs"),
    ("package.json", "package.json"),
    ("LICENSE", "LICENSE"),
    ("NOTICE", "NOTICE"),
    ("PROVENANCE.md", "PROVENANCE.md"),
    ("COMMERCIAL.md", "COMMERCIAL.md"),
    ("README.md", "README.md"),
    ("CHANGELOG.md", "CHANGELOG.md"),
    ("RUNNING.md", "RUNNING.md"),
]
# 只跳真正的垃圾；**不能把 gates/ 写进来**——那是判据表，跳了就会跑出「0 门」
SKIP_ALWAYS = {"__pycache__", ".git", ".pytest_cache"}
# 只在 examples/ 下跳这些：样例的历史产物不该进镜像。
# 注意**不要跳 `.huijuan`**——里面是 `baseline.json`（C9 的输入），跳了会让样例出现 1 条 null。
EXAMPLE_OUTPUTS = {"pages", "gates", "dist", "jobs"}


def copy_item(src: Path, dst: Path, skip_children=(), example: bool = False):
    if src.is_file():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return 1
    n = 0
    for p in sorted(src.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(src).parts
        if any(part in SKIP_ALWAYS for part in rel) or (rel and rel[0] in skip_children):
            continue
        if example and any(part in EXAMPLE_OUTPUTS for part in rel[:-1]):
            continue
        t = dst / Path(*rel)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, t)
        n += 1
    return n


def main() -> int:
    if DST_ROOT is None:
        print("缺少插件技能目录：设 HUIJUAN_PLUGIN_SKILLS=<.../skills>")
        return 1
    dst = DST_ROOT / "huijuan"
    if dst.exists():
        shutil.rmtree(dst)
    total = 0
    for item in MAP:
        rel_src, rel_dst = item[0], item[1]
        skip = item[2] if len(item) > 2 else ()
        s = SRC / rel_src
        if not s.exists():
            print("✗ 源不存在：%s" % rel_src)
            return 1
        n = copy_item(s, dst / rel_dst, skip, example=(rel_src == "examples"))
        total += n
        print("  %-34s → %-24s %3d 文件" % (rel_src, rel_dst, n))
    # 产品侧物料不进开源技能目录（那是卖货用的），避免两处维护
    for junk in ("docs/store",):
        p = dst / junk
        if p.exists():
            shutil.rmtree(p)
    size = sum(p.stat().st_size for p in dst.rglob("*") if p.is_file())
    print("✓ %s：%d 文件 / %.2f MB" % (dst, total, size / 1024 / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
