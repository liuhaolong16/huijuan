# -*- coding: utf-8 -*-
"""预算门：把「技能越写越蠢」的四类膨胀变成可失败判据。

四组（口径来自 Anthropic 官方 500 行 + 本项目实测）：
  [1] description 字符数        ≤240   —— 每轮常驻，最贵
  [2] 入口层字节（SKILL + references 合计） ≤ 60 KB —— 一次任务里真读的量
  [3] SKILL.md 行数             ≤500（官方）；>80 记 house 警告（本项目更严）
  [4] 单个 references 文件行数   ≤500 —— 超过就该拆索引

用法：
  python tools/budget.py            # 表格，只报
  python tools/budget.py --strict   # 任一违规 exit 1（门的形态）
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass

from huijuan.core.env import skill_root                  # noqa: E402

LIMITS = {
    "desc_chars": 240,
    "entry_bytes": 60 * 1024,
    "skill_lines": 500,
    "skill_lines_house": 80,
    "ref_lines": 500,
}


def _lines(p: Path) -> int:
    return len(p.read_text(encoding="utf-8").splitlines())


def measure() -> dict:
    root = skill_root()
    skill = root / "SKILL.md"
    if not skill.exists():
        return {"ok": False, "errors": ["找不到 SKILL.md：%s" % skill]}
    text = skill.read_text(encoding="utf-8")
    head = text.split("---")[1] if text.startswith("---") else ""
    desc = ""
    for line in head.splitlines():
        if line.startswith("description:"):
            desc = line.split(":", 1)[1].strip()
            break
    refs = sorted((root / "references").glob("*.md"))
    entry_bytes = skill.stat().st_size + sum(p.stat().st_size for p in refs)
    rows = []
    viol = []

    def add(group, name, value, limit, unit="", hard=True):
        bad = value > limit
        rows.append((group, name, value, limit, unit, bad))
        if bad and hard:
            viol.append("%s: %s %s%s > %s%s" % (group, name, value, unit, limit, unit))

    add("[1] 常驻", "description", len(desc), LIMITS["desc_chars"], " 字符")
    add("[2] 入口", "SKILL+references", entry_bytes, LIMITS["entry_bytes"], " B")
    add("[3] SKILL", "行数（官方）", _lines(skill), LIMITS["skill_lines"], " 行")
    # house 阈值只警告，不判红
    rows.append(("[3] SKILL", "行数（house 建议）", _lines(skill), LIMITS["skill_lines_house"], " 行",
                 _lines(skill) > LIMITS["skill_lines_house"]))
    for p in refs:
        add("[4] references", p.name, _lines(p), LIMITS["ref_lines"], " 行")
    return {"ok": not viol, "errors": viol, "rows": rows, "desc_chars": len(desc),
            "entry_bytes": entry_bytes, "refs": len(refs)}


def main() -> int:
    r = measure()
    if "rows" not in r:
        for e in r["errors"]:
            print("✗", e)
        return 1
    print("绘卷预算（%s）" % skill_root())
    for group, name, value, limit, unit, bad in r["rows"]:
        mark = "✗" if bad else "✓"
        print("  %s %-12s %-22s %8s%-4s 上限 %s%s" % (mark, group, name, value, unit, limit, unit))
    print("汇总：description %d 字符 / 入口 %d B / references %d 份 → %s"
          % (r["desc_chars"], r["entry_bytes"], r["refs"], "通过" if r["ok"] else "违规 %d 条" % len(r["errors"])))
    if "--strict" in sys.argv:
        return 0 if r["ok"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
