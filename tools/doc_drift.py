# -*- coding: utf-8 -*-
"""文档漂移门：文档里写的数字必须等于磁盘上的事实。

本轮已实测过一次漂移（文档 17 个模板 / 磁盘 18 个）。
这里把「文档说了什么数 → 实际是多少」逐条对账，任一不符 exit 1。

对账项：
  门数 41 · 模板数 18 · 负控 10 · 样例 4 · SKILL 行数（不上限，只报）
  以及 CHANGELOG 顶部版本 == VERSION
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass

from huijuan.core.digest import gate_count               # noqa: E402
from huijuan.core.env import skill_root                  # noqa: E402


def actuals() -> dict:
    root = skill_root()
    idx = json.loads((root / "templates" / "index.json").read_text(encoding="utf-8"))
    neg = (ROOT / "tests" / "negcontrol" / "run_all.py").read_text(encoding="utf-8")
    m = re.search(r"CASES\s*=\s*\[(.*?)\]", neg, re.S)
    neg_count = len(re.findall(r'\(\s*"N\d+"', m.group(1))) if m else -1
    examples = len([p for p in (ROOT / "examples").iterdir() if p.is_dir()])
    ver = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
    return {"gates": gate_count(), "templates": idx["count"], "negcontrols": neg_count,
            "examples": examples, "version": ver}


def claim(text: str, patterns) -> int:
    """按候选正则抽出文档声明的数字；抽不到返回 -1。

    注意：正则里允许有「纯文字分支」（如「四个可跑样例」），那时 group(1) 为 None，
    不能直接 int()；跳过继续试下一个候选。
    """
    for rx in patterns:
        m = re.search(rx, text)
        if not m:
            continue
        if m.group(1) is None:
            continue
        return int(m.group(1))
    return -1


def main() -> int:
    a = actuals()
    checks = []
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    skill = (skill_root() / "SKILL.md").read_text(encoding="utf-8")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")

    # (名称, 文档里的声明, 实际)
    checks.append(("门数", claim(skill, [r"(\d+)\s*门四组", r"(\d+)\s*道判据"]), a["gates"]))
    checks.append(("门数(README)", claim(readme, [r"(\d+)\s*道判据"]), a["gates"]))
    checks.append(("模板数(README)", claim(readme, [r"(\d+)\s*个模板"]), a["templates"]))
    checks.append(("负控数(README)", claim(readme, [r"(\d+)\s*条负控"]), a["negcontrols"]))
    checks.append(("样例数(README)", claim(readme, [r"四个可跑样例|(\d+)\s*个可跑样例"]), a["examples"]))
    top_ver = re.search(r"^##\s*([0-9]+\.[0-9]+\.[0-9]+)", changelog, re.M)
    checks.append(("CHANGELOG 顶部版本", int(top_ver.group(1).replace(".", "")) if top_ver else -1,
                   int(a["version"].replace(".", ""))))

    bad = []
    for name, said, real in checks:
        if said < 0:
            bad.append("%s：文档里找不到该声明（漂移或漏写）" % name)
        elif said != real:
            bad.append("%s：文档写 %s，实际 %s" % (name, said, real))
    if bad:
        print("✗ 文档漂移（%d 条）：" % len(bad))
        for b in bad:
            print("   -", b)
        return 1
    print("✓ 文档与磁盘一致：门 %d / 模板 %d / 负控 %d / 样例 %d / 版本 %s"
          % (a["gates"], a["templates"], a["negcontrols"], a["examples"], a["version"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
