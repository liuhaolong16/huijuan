# -*- coding: utf-8 -*-
"""许可与素材扫描：卖之前必须过的那道门。

path-leak: ignore  ← 本文件必须写绝对路径的**规则串**（盘符/家目录/file://），
license-scan: ignore ← 本文件也是**第三方镜像标记**的规则表，会命中自己；
两处自指豁免都在此显式声明，测试会把它计入「豁免 N 个」而不是静默跳过。

查五件（任一命中 exit 1）：
  1. 二进制/素材混入（png/jpg/webp/ttf/otf/gguf/safetensors/zip/mp4）
  2. 绝对路径（盘符 / 家目录 / file://）—— 会影响可移植与隐私
  3. `LICENSE` 不是 MIT、或缺 `NOTICE`
  4. 缺 `PROVENANCE.md` 或登记条目 < 8 行（来源台账没写）
  5. references/ 里出现「镜像/逐字/转载第三方」这类标记（暗示搬了原文）

豁免：`tests/fixtures/**`（测试夹具）与 `.git`/`__pycache__`。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass

from huijuan.core.env import skill_root                  # noqa: E402

BINARY_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ttf", ".otf", ".woff", ".woff2",
              ".gguf", ".safetensors", ".ckpt", ".zip", ".7z", ".mp4", ".mov", ".wav"}
ABS_PATTERNS = [
    (re.compile(r"[A-Za-z]:\\[A-Za-z0-9_.\-]{2,}"), "Windows 盘符路径"),
    (re.compile(r"/Users/[A-Za-z]"), "macOS 家目录"),
    (re.compile(r"/home/[A-Za-z]"), "Linux 家目录"),
    (re.compile(r"file://"), "file:// 协议"),
]
MIRROR_MARKERS = ["逐字镜像", "全文转载", "拷贝自第三方", "vendored verbatim", "mirrored from"]
# dist/ 是构建产物；tests/ 不跳（测试里的夹具文本也可能是泄漏源），只靠显式 marker 豁免
SKIP_PARTS = {"__pycache__", ".git", "fixtures", ".pytest_cache", "dist", "node_modules"}


def walk(root: Path):
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_PARTS for part in p.parts):
            continue
        yield p


def main() -> int:
    # 扫**仓库根**而不是 skill_root：两种分发布局（源码树 / 技能目录）下
    # skill_root 指向不同层，只扫它会让源码树里的代码逃过检查（曾经就是这样）。
    root = ROOT
    problems = []

    for p in walk(root):
        rel = p.relative_to(root)
        if p.suffix.lower() in BINARY_EXT:
            problems.append("二进制/素材混入：%s（%d B）" % (rel, p.stat().st_size))

    text_ext = {".py", ".json", ".md", ".toml", ".txt", ".yml", ".yaml", ".mjs"}
    waived = []
    for p in walk(root):
        if p.suffix.lower() not in text_ext:
            continue
        try:
            t = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        # 自指豁免：扫描器自己的规则表必然包含它要查的字样
        if "license-scan: ignore" in t:
            waived.append(str(p.relative_to(root)))
            continue
        for rx, why in ABS_PATTERNS:
            m = rx.search(t)
            if m:
                problems.append("%s：%s → %r" % (p.relative_to(root), why, t[max(0, m.start() - 10):m.end() + 10]))
        for mk in MIRROR_MARKERS:
            if mk in t:
                problems.append("%s：出现第三方镜像标记「%s」" % (p.relative_to(root), mk))

    lic = (ROOT / "LICENSE")
    if not lic.exists():
        problems.append("缺少 LICENSE")
    else:
        lt = lic.read_text(encoding="utf-8")
        if "MIT License" not in lt:
            problems.append("LICENSE 不是 MIT 文本（售卖前必须明确）")
    if not (ROOT / "NOTICE").exists():
        problems.append("缺少 NOTICE")
    prov = ROOT / "PROVENANCE.md"
    if not prov.exists():
        problems.append("缺少 PROVENANCE.md（来源台账）")
    else:
        rows = [l for l in prov.read_text(encoding="utf-8").splitlines() if l.strip().startswith("| S")]
        if len(rows) < 8:
            problems.append("PROVENANCE.md 登记条目过少：%d（至少 8 条）" % len(rows))

    if problems:
        print("✗ 许可/素材扫描未通过（%d 条）：" % len(problems))
        for x in problems[:20]:
            print("   -", x)
        return 1
    print("✓ 许可/素材扫描通过：0 二进制、0 盘符、MIT + NOTICE + PROVENANCE（%d 条来源）%s"
          % (len([l for l in prov.read_text(encoding="utf-8").splitlines() if l.strip().startswith("| S")]),
             ("；自指豁免 %d 个：%s" % (len(waived), ", ".join(waived))) if waived else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
