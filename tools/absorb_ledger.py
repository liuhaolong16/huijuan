# -*- coding: utf-8 -*-
"""W10 吸收台账门：PROVENANCE 的每一行都必须能被审计。

规则（可失败）：
  1. 每条以 `| S` 开头的表格行，列数 ≥ 5
  2. 必须有「许可状态」列且非空
  3. 最后一列（是否复制原文）必须是「否」
  4. 待吸收/未声明来源必须显式标「未声明」，不能留空装成已确认

`--check` 有违规 exit 1；默认只报表。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass


def rows() -> list:
    p = ROOT / "PROVENANCE.md"
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("| S"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            out.append(cells)
    return out


def main() -> int:
    rs = rows()
    bad = []
    if len(rs) < 8:
        bad.append("登记条目 %d < 8" % len(rs))
    for cells in rs:
        sid = cells[0]
        if len(cells) < 5:
            bad.append("%s 列数不足（%d）" % (sid, len(cells)))
            continue
        lic = cells[3]
        copied = cells[-1]
        if not lic:
            bad.append("%s 没写许可状态" % sid)
        if copied != "否":
            bad.append("%s 的「复制原文」不是「否」而是 %r" % (sid, copied))
    if bad:
        print("✗ 吸收台账不合格（%d 条）：" % len(bad))
        for b in bad[:15]:
            print("   -", b)
        return 1
    undeclared = [c[0] for c in rs if "未声明" in c[3]]
    print("✓ 吸收台账：%d 条全部「只吸收思想、未复制原文」；其中 %s 标为许可未声明（已按只留思想处理）"
          % (len(rs), "、".join(undeclared) if undeclared else "无"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
