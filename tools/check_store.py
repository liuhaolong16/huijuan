# -*- coding: utf-8 -*-
"""商店上架门：把 05-review-checklist.md 中机器可判的部分变成可失败判据。

只依赖标准库（Python 3.9+），不引入 PyYAML。
任一判据不通过 exit 1；结论打印到 stdout，逐项明细给人看。

覆盖：frontmatter 必填 / 显示名字符集 / description 长度 / 版本一致 /
     商店材料不断链 / canonical URL / 许可一致 / 价格与付费模式 / 无二进制。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "huijuan" / "skill" / "SKILL.md"
STORE = ROOT / "docs" / "store"
VERSION = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
CANONICAL = "https://github.com/liuhaolong16/huijuan"
BAD_HOST = "example" + ".invalid"          # 拼起来写，避免自己命中占位符检查
REQUIRED = ["name", "display_name", "display_name_en", "description",
            "description_zh", "description_en", "version", "author"]
DISPLAY_RX = re.compile(r"^[\u4e00-\u9fa5A-Za-z0-9-]+$")
STORE_FILES = ["01-listing.md", "02-provenance.md", "03-license-commercial.md",
               "04-release-notes.md", "05-review-checklist.md", "06-publish-sop.md"]
BINARY_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ttf", ".otf", ".woff", ".woff2",
             ".gguf", ".safetensors", ".ckpt", ".zip", ".7z", ".mp4", ".mov", ".wav"}


def frontmatter() -> dict:
    text = SKILL.read_text(encoding="utf-8")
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
            item = s[2:].strip()
            if len(item) >= 2 and item[0] == item[-1] == '"':
                item = item[1:-1]
            out.setdefault(cur + "_items", []).append(item)
    return out


def main() -> int:
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    fm = frontmatter()
    for key in REQUIRED:
        ok("frontmatter 必填 " + key, bool(fm.get(key)), str(fm.get(key, ""))[:40])
    ok("name == 顶层技能目录名", fm.get("name") == "huijuan", fm.get("name", ""))
    ok("version == VERSION", fm.get("version") == VERSION, "%s / %s" % (fm.get("version"), VERSION))
    ok("description <= 240 字符", len(fm.get("description", "")) <= 240,
       "%d 字符" % len(fm.get("description", "")))
    ok("description 含触发词与排除边界",
       "当用户" in fm.get("description", "") and "不适用于" in fm.get("description", ""))
    for key in ("display_name", "display_name_en"):
        v = fm.get(key, "")
        ok("显示名字符集 " + key, bool(v) and bool(DISPLAY_RX.match(v)), v)
    for key in ("examples_zh", "examples_en"):
        ok("案例 >= 3 条 " + key, len(fm.get(key + "_items", [])) >= 3,
           "%d 条" % len(fm.get(key + "_items", [])))

    for name in STORE_FILES:
        ok("商店材料存在 " + name, (STORE / name).is_file())

    # 全量扫引用：不仅扫 README / COMMERCIAL / SKILL.md，也扫 docs/store 内部互引。
    # 带前缀的按前缀定位；裸文件名先按商店材料找、找不到再按 references 找（SKILL.md 导航表用裸名）。
    refs_dir = ROOT / "huijuan" / "skill" / "references"
    sources = [(ROOT / "README.md", "README.md"),
               (ROOT / "COMMERCIAL.md", "COMMERCIAL.md"),
               (SKILL, "SKILL.md")]
    sources += [(p, "docs/store/" + p.name) for p in sorted(STORE.glob("*.md"))]
    for p, label in sources:
        t = p.read_text(encoding="utf-8")
        found = []
        for m in re.finditer(r"(?:(docs/store|references)/)?(\d{2}-[\w.\-]+\.md)", t):
            prefix, name = m.group(1), m.group(2)
            if prefix == "references":
                target = refs_dir / name
            elif prefix == "docs/store" or (STORE / name).is_file():
                target = STORE / name
            else:
                target = refs_dir / name
            found.append((m.group(0), target))
        missing = [ref for ref, target in found if not target.is_file()]
        ok("引用不断链 " + label, not missing,
           "缺失：" + ", ".join(missing[:4]) if missing else "%d 处引用" % len(found))

    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    plugin = json.loads((ROOT / "huijuan.plugin.json").read_text(encoding="utf-8"))
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    ok("pyproject 声明 canonical URL", CANONICAL in pyproject)
    ok("package.json 声明 canonical URL", CANONICAL in json.dumps(pkg, ensure_ascii=False))
    ok("NOTICE 声明 canonical URL", CANONICAL in notice)
    ok("无占位仓库地址", BAD_HOST not in json.dumps(pkg, ensure_ascii=False) and BAD_HOST not in pyproject)
    ok("LICENSE 为 MIT 全文", "MIT License" in license_text)
    ok("package.json license == MIT", pkg.get("license") == "MIT", str(pkg.get("license")))
    ok("plugin.json license.code == MIT", (plugin.get("license") or {}).get("code") == "MIT",
       str((plugin.get("license") or {}).get("code")))
    ok("plugin.json 版本一致", plugin.get("version") == VERSION, "%s / %s" % (plugin.get("version"), VERSION))

    listing = (STORE / "01-listing.md").read_text(encoding="utf-8")
    m = re.search(r"\|\s*价格\s*\|\s*`(\d+)`", listing)
    price = int(m.group(1)) if m else -1
    ok("价格在 1-9999 且为整数", 1 <= price <= 9999, "¥%d" % price)
    ok("付费模式为一次性付费", "一次性付费" in listing and "按月订阅" not in listing)

    # 发布权威产物：CI 自动构建的 wheel 非确定性，SOP 必须写明以本地 dist/ 为准
    # 且给出 --clobber 覆盖动作，否则下一版会再次出现「CI 清单 != 本地清单」。
    sop = (STORE / "06-publish-sop.md").read_text(encoding="utf-8")
    ok("SOP 声明本地 dist/ 为唯一权威产物",
       "唯一权威" in sop and "dist/" in sop and "--clobber" in sop,
       "06-publish-sop.md")

    binaries = [str(p.relative_to(ROOT)) for p in ROOT.rglob("*")
                if p.is_file() and p.suffix.lower() in BINARY_EXT
                and not any(x in p.parts for x in (".git", "dist", "__pycache__", "node_modules"))]
    ok("仓库内无二进制素材", not binaries, ", ".join(binaries[:5]))

    failed = [c for c in checks if not c[1]]
    print("绘卷上架门（%d 项判据）" % len(checks))
    for name, passed, detail in checks:
        print("  %-4s %-38s %s" % ("PASS" if passed else "FAIL", name, detail))
    print("汇总：%d 项，PASS %d / FAIL %d" % (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
