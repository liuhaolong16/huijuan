# -*- coding: utf-8 -*-
"""产出 WorkBuddy 开放平台专用技能 zip（顶层单目录，符合官方技能基础结构）。

与 build_dist.py 的区别：
  build_dist.py     → 开发者形态：SKILL.md 在 zip 根，平铺
  build_market.py   → 上架形态：{skill-name}/ 顶层目录，scripts/ 放 Python 内核

提交包边界（对应《开发者公约》2.1.2「不得提交无关材料」）：
  docs/store/ 六份是内部上架材料，只留在仓库，不进平台技能包；
  RUNNING.md 是买方必须看到的运行条件 / 权限 / 数据用途说明，必须随包。
  INCLUDE_STORE_IN_MARKET 恒为 False，由 tools/check_store.py 断言。

产物：dist/huijuan-market-<ver>.zip + 更新 dist/SHA256SUMS（包含 dist 下所有产物）
校验：tools/verify_market.py
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
VER = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
SLUG = "huijuan"
INCLUDE_STORE_IN_MARKET = False
SKIP_PARTS = {"__pycache__", ".git", ".pytest_cache", "node_modules", "dist"}
SKIP_EXAMPLE_OUTPUTS = {"pages", "gates", "dist", "jobs"}
RUN_PY = '''#!/usr/bin/env python3
"""绘卷平台技能包入口：把 scripts 目录加入 sys.path，复用 python -m huijuan。"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
runpy.run_module("huijuan", run_name="__main__")
'''


def add_file(items, arc, src):
    items.append((arc, src))


def add_dir(items, src_dir, arc_prefix, skip_first=None):
    for p in sorted(src_dir.rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(src_dir)
        if skip_first and rel.parts[0] in skip_first:
            continue
        items.append(("%s/%s" % (arc_prefix, rel.as_posix()), p))


def collect():
    items = []
    skill = ROOT / "huijuan" / "skill"

    add_file(items, "%s/SKILL.md" % SLUG, skill / "SKILL.md")
    add_dir(items, skill / "references", "%s/references" % SLUG)
    add_dir(items, skill / "templates", "%s/templates" % SLUG)

    # Python 内核进 scripts/：保留 gates / schemas / core / tools / VERSION 与 skill/templates，
    # 去掉包内重复的 SKILL.md 与 references（顶层已有）。
    for p in sorted((ROOT / "huijuan").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(ROOT / "huijuan")
        if rel.as_posix() in ("skill/SKILL.md",) or rel.parts[:2] == ("skill", "references"):
            continue
        items.append(("%s/scripts/huijuan/%s" % (SLUG, rel.as_posix()), p))

    for p in sorted((ROOT / "examples").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(ROOT / "examples")
        if any(part in SKIP_EXAMPLE_OUTPUTS for part in rel.parts[:-1]):
            continue
        items.append(("%s/examples/%s" % (SLUG, rel.as_posix()), p))

    for name in ("README.md", "CHANGELOG.md", "LICENSE", "NOTICE", "PROVENANCE.md",
                 "COMMERCIAL.md", "SECURITY.md", "SUPPORT.md", "RUNNING.md",
                 "package.json"):
        p = ROOT / name
        if p.is_file():
            add_file(items, "%s/%s" % (SLUG, name), p)

    if INCLUDE_STORE_IN_MARKET:
        add_dir(items, ROOT / "docs" / "store", "%s/docs/store" % SLUG)
    return items


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    DIST.mkdir(exist_ok=True)
    out = DIST / ("huijuan-market-%s.zip" % VER)
    items = collect()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("%s/scripts/run.py" % SLUG, RUN_PY)
        for arc, src in items:
            z.write(src, arc)

    sums = DIST / "SHA256SUMS"
    current, stale = [], []
    for p in sorted(DIST.iterdir()):
        if not p.is_file() or p.name == "SHA256SUMS":
            continue
        # 清单只纳入当前版本产物：dist 里可能残留上一版 zip，混进清单会挂上
        # 一个 release 根本不上传的文件，导致买方拿到对不上号的校验和。
        (current if VER in p.name else stale).append(p)
    lines = ["%s  %s" % (sha256(p), p.name) for p in current]
    sums.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))

    tops = sorted({n.split("/")[0] for n in zipfile.ZipFile(out).namelist()})
    print("✓ 上架包：%s（%d 条目 / %.2f MB）" % (out.name, len(items) + 1, out.stat().st_size / 1024 / 1024))
    print("  顶层目录：%s" % ", ".join(tops))
    for line in lines:
        print("   ", line)
    if stale:
        print("  （忽略 dist 内非当前版本产物：%s）" % ", ".join(p.name for p in stale))
    if tops != [SLUG]:
        print("✗ 顶层目录必须是唯一 %s/" % SLUG)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
