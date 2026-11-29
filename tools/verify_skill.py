# -*- coding: utf-8 -*-
"""技能自检门：把 skill-creator「写完自检清单」变成可失败判据。

只依赖标准库（Python 3.9+），不引入 PyYAML。任一判据不通过 exit 1；
逐项明细打印到 stdout，CI 里可直接定位挂在哪一条。

覆盖九组：
  1. name 合法（ASCII kebab-case）且等于发布形态的顶层目录名
  2. description 写清「何时用 / 何时不用」
  3. 主指令六块齐全（何时使用 / 何时不要使用 / 前置 / 步骤 / 判据 / 验收）
  4. 步骤里没有「进行适当处理」这类空话
  5. 有可量化、可执行的验收断言
  6. SKILL.md 与 references 内无本机绝对路径、协议串、凭据字样
  7. references 导航闭环：引用的都存在，存在的都被导航（无孤儿）
  8. SKILL.md ≤ 80 行（house 阈值，此处作硬判据）
  9. frontmatter version == VERSION

注意：源树的 SKILL.md 位于 huijuan/skill/，打包后顶层目录是 huijuan/；
「name == 目录名」按发布形态判定，并由 verify_market.py 在 zip 内二次确认。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "huijuan" / "skill" / "SKILL.md"
REFS = ROOT / "huijuan" / "skill" / "references"
VERSION = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
SLUG = "huijuan"
MAX_LINES = 80

# 敏感串一律拼接构造，避免本文件被 tools/license_scan.py 自指命中。
BAD_STRINGS = [
    "C" + ":\\",
    "/" + "Users/",
    "/" + "home/",
    "file" + "://",
]
CRED_MARKERS = ["sk-", "ghp_", "PRIVATE KEY", "BEGIN RSA", "api_key =", "secret ="]
VAGUE = ["进行适当处理", "酌情", "视情况而定", "适当调整", "必要时处理", "合理处理", "自行判断"]
SIX_BLOCKS = ["何时使用", "何时不要使用", "前置", "步骤", "判据", "验收"]

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass


def frontmatter(text: str) -> dict:
    if not text.startswith("---"):
        raise SystemExit("SKILL.md 缺少 YAML frontmatter")
    head = text.split("---", 2)[1]
    out, cur = {}, None
    for line in head.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if len(val) >= 2 and val[0] == val[-1] == '"':
                val = val[1:-1]
            out[key] = val
            cur = key
        elif s.startswith("- ") and cur:
            item = s[2:].strip().strip('"')
            out.setdefault(cur + "_items", []).append(item)
    return out


def section(text: str, start: str, end: str) -> str:
    """取两个二级标题之间的正文，找不到返回空串（判据会失败）。"""
    i = text.find(start)
    if i < 0:
        return ""
    j = text.find(end, i + len(start))
    return text[i: j if j > 0 else len(text)]


def main() -> int:
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), str(detail)))

    text = SKILL.read_text(encoding="utf-8")
    fm = frontmatter(text)
    lines = len(text.splitlines())

    name = fm.get("name", "")
    ok("name 为 ASCII kebab-case", bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)), name)
    ok("name == 发布形态顶层目录名", name == SLUG, "%s / %s" % (name, SLUG))
    ok("frontmatter version == VERSION", fm.get("version") == VERSION,
       "%s / %s" % (fm.get("version"), VERSION))

    desc = fm.get("description", "")
    ok("description 写清何时用", "当用户" in desc, "%d 字符" % len(desc))
    ok("description 写清何时不用", "不适用于" in desc)
    ok("description <= 240 字符", len(desc) <= 240, "%d 字符" % len(desc))

    for block in SIX_BLOCKS:
        ok("主指令六块 · " + block, bool(re.search(r"^#{1,3}[^\n]*" + block, text, re.M)))

    step_sec = section(text, "## 5.", "## 6.")
    accept_sec = section(text, "## 7.", "## 8.")
    ok("步骤段无空话", not [w for w in VAGUE if w in step_sec],
       ", ".join(w for w in VAGUE if w in step_sec))
    ok("步骤段有真实命令", "python " in step_sec and "--project" in step_sec)
    ok("验收段有可量化断言", "31/31/0" in accept_sec and "三数" in accept_sec)

    blob = text + "\n".join(p.read_text(encoding="utf-8") for p in sorted(REFS.glob("*.md")))
    hits = [b for b in BAD_STRINGS if b in blob] + [c for c in CRED_MARKERS if c in blob]
    ok("正文与 references 无路径/凭据串", not hits, ", ".join(hits[:5]))

    on_disk = sorted(p.name for p in REFS.glob("*.md"))
    cited = set(re.findall(r"\d{2}-[\w.\-]+\.md", text))
    ok("references 目录非空", len(on_disk) >= 1, "%d 篇" % len(on_disk))
    ok("引用的 references 都存在", not [c for c in cited if c not in on_disk],
       ", ".join(sorted(c for c in cited if c not in on_disk)))
    orphans = [n for n in on_disk if n not in cited]
    ok("无未被导航的孤儿 references", not orphans, ", ".join(orphans))
    ok("SKILL.md 有按需加载导航表", "按需加载" in text and len(cited) == len(on_disk),
       "导航 %d / 磁盘 %d" % (len(cited), len(on_disk)))
    ok("SKILL.md <= %d 行" % MAX_LINES, lines <= MAX_LINES, "%d 行" % lines)

    failed = [c for c in checks if not c[1]]
    print("绘卷技能自检（skill-creator 清单，%d 项判据）" % len(checks))
    for cname, passed, detail in checks:
        print("  %-4s %-36s %s" % ("PASS" if passed else "FAIL", cname, detail[:60]))
    print("汇总：%d 项，PASS %d / FAIL %d" % (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
