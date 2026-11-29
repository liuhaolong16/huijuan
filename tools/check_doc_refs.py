# -*- coding: utf-8 -*-
"""文档命令可执行性门：Markdown 里写的 `python tools/xxx.py` 必须真实存在。

来源：1.1.3 只修了 CHANGELOG 开头的死指针，`docs/gates-howto.md` 的
「重算 criteria_digest（python tools/digest.py）」仍在教用户跑一个不存在
的脚本。同类问题必须由门覆盖，不能靠人逐文件找。

判定范围：所有 .md 中的 `python tools/<name>.py`（含 `python3`）。
叙述历史错误时的写法请去掉 `python ` 前缀（写成 `tools/digest.py`），
这样既保留事实记录，又不会被当成可执行命令。

只依赖标准库（Python 3.9+）。任一判据不通过 exit 1。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CMD_RX = re.compile(r"\bpython3?\s+tools/([A-Za-z0-9_-]+\.py)\b")
TOOLS = ROOT / "tools"


def main() -> int:
    files = sorted(p for p in ROOT.rglob("*.md")
                   if not any(x in p.parts for x in (".git", "dist", "__pycache__", "node_modules")))
    cmds = {}
    for p in files:
        for lineno, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            for name in CMD_RX.findall(line):
                cmds.setdefault(name, []).append((p.relative_to(ROOT).as_posix(), lineno))

    checks = []
    for name in sorted(cmds):
        exists = (TOOLS / name).is_file()
        where = ", ".join("%s:L%d" % w for w in cmds[name][:4])
        checks.append(("命令存在 tools/" + name, exists, where))

    # 没有命令也算异常：说明正则或文档结构被改坏，门形同虚设
    checks.append(("扫到至少 1 条文档命令", bool(cmds), "%d 条 / %d 个 md" % (len(cmds), len(files))))

    failed = [c for c in checks if not c[1]]
    print("绘卷文档命令门（%d 条命令 / %d 项判据）" % (len(cmds), len(checks)))
    for name, passed, detail in checks:
        print("  %-4s %-42s %s" % ("PASS" if passed else "FAIL", name, detail))
    print("汇总：%d 项，PASS %d / FAIL %d" % (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
