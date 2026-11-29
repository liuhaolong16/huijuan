# -*- coding: utf-8 -*-
"""版本漂移门：`docs/store/` 等随包交付文档里的「当前版本声明」必须等于 VERSION。

为什么单独设门：`sync_version.py` 只同步 VERSION / pyproject / package.json /
SKILL.md 四处；1.1.3 发布时靠手工同步上架材料，结果已发布的市场包里
`03-license-commercial.md` 标的仍写 1.1.2、`04-release-notes.md` 标题仍写
1.1.2，而 42 项上架门与 17 项总检全绿。凡是「人记得改」的位置，迟早会漏。

规则：
  A. 锚点：明确声明当前版本的 5 处，捕获值必须 == VERSION，且锚点必须存在。
  B. 正文：扫描范围内的普通正文行（非表格 / 非标题 / 非代码）里出现
     形如 X.Y.Z 的版本号，若 != VERSION 且该行不含历史叙述标记，即判红。
     历史叙述（对照表、CHANGELOG 引用、"相对 / 上一版 / 等价"）不判红。

只依赖标准库（Python 3.9+）。任一判据不通过 exit 1。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
VER_RX = re.compile(r"\b(\d+\.\d+\.\d+)\b")
HISTORY_RX = re.compile(
    r"相对|历史|存档|上一版|上一轮|等价|首跑|均如此|不回溯|"
    r"CHANGELOG|修掉的|此前的|原写|改为|从\s*\d|见\s*`|归档"
)
# 《开发者公约》的条款号（2.1.2 / 2.2.1 等）与版本号同为 X.Y.Z，
# 会被正文扫描误判成旧版本。只在「行内含公约/条款」且「值以 2–9 开头」时跳过，
# 真实的 1.x.y 旧版本号仍会判红。
CLAUSE_RX = re.compile(r"公约|条款")

# (相对路径, 正则, 说明)；允许多个匹配，全部必须 == VERSION
ANCHORS = [
    ("docs/store/01-listing.md", r"\|\s*version\s*\|\s*`([^`]+)`", "详情页 version 字段"),
    ("docs/store/05-review-checklist.md", r"`version`\s*=\s*`([^`]+)`", "审核清单 version 断言"),
    ("docs/store/06-publish-sop.md", r"huijuan-market-(\d+\.\d+\.\d+)\.zip", "SOP 上架包文件名"),
    ("docs/store/04-release-notes.md", r"^#\s*Release Notes\s*·\s*绘卷\s*(\d+\.\d+\.\d+)", "随包 Release Notes 标题"),
    ("README.md", r"^##\s*开放平台上架版（(\d+\.\d+\.\d+)）", "README 上架版标题"),
]

SCAN = sorted((ROOT / "docs" / "store").glob("*.md")) + [
    ROOT / "README.md",
    ROOT / "docs" / "gates-howto.md",
]


def main() -> int:
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), str(detail)))

    for rel, pattern, label in ANCHORS:
        p = ROOT / rel
        text = p.read_text(encoding="utf-8") if p.is_file() else ""
        found = re.findall(pattern, text, re.M)
        ok("锚点存在 " + label, bool(found), "%s 命中 %d 处" % (rel, len(found)))
        for v in found:
            ok("锚点版本 == VERSION " + label, v == VERSION, "%s / %s" % (v, VERSION))

    for p in SCAN:
        if not p.is_file():
            ok("扫描文件存在 " + p.name, False, str(p.relative_to(ROOT)))
            continue
        rel = p.relative_to(ROOT).as_posix()
        bad = []
        for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            s = line.strip()
            # 表格行 / 标题行 / 代码块行属于历史对照或命令示例，不按「当前版本声明」判
            if s.startswith("|") or s.startswith("#") or s.startswith("```"):
                continue
            if HISTORY_RX.search(line):
                continue
            for v in VER_RX.findall(line):
                if v != VERSION:
                    if CLAUSE_RX.search(line) and re.match(r"^[2-9]\.", v):
                        continue
                    bad.append("L%d %s" % (lineno, v))
        ok("正文无旧版本 " + rel, not bad, ", ".join(bad[:5]) if bad else "0 处漂移")

    failed = [c for c in checks if not c[1]]
    print("绘卷版本漂移门（VERSION=%s，%d 项判据）" % (VERSION, len(checks)))
    for name, passed, detail in checks:
        print("  %-4s %-42s %s" % ("PASS" if passed else "FAIL", name, detail))
    print("汇总：%d 项，PASS %d / FAIL %d" % (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
