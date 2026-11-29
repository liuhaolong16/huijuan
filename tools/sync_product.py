# -*- coding: utf-8 -*-
"""S4：三仓同步 —— 开源仓（本仓）→ 产品仓（`D:\\AIGC\\huijuan`）。

规则（与任务书 S4 对齐，两处按本项目实际改写）：
- 取「技能形态」：SKILL.md + 模块 + 数据 + 知识。
- **不取**：`bin/`、`tests/`、根 `tools/`（开发用一键门）、位图、第三方原文。
  注：`huijuan/tools/` 是**运行期计算模块**（容量/出血/对比度/二维码），不是开发工具，必须随包。
- 目标目录布局按商店/插件习惯摊平：`SKILL.md`、`references/`、`templates/` 放根；
  包内 `huijuan/skill/` 只作为源码树形态，同步时映射到根。
- 写出 `manifest.json`：逐文件 sha256 + 聚合哈希；`--check` 用它比对真源。

判据（可失败）：
- 产品仓内容哈希 == 开源仓子集哈希（不一致 exit 1）
- 形态包 ≤5 MB（超了 exit 1）
- 无第三方未声明项（由 PROVENANCE 与 license_scan 保证；此处只查文件清单里有没有意外的大件）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
# 产品仓路径必须由调用方给（`--dest` 或 HUIJUAN_PRODUCT_DIR）：
# 代码里写死盘符会违反 path-leak 门，也让别人无法复用这个脚本。
DST = Path(os.environ.get("HUIJUAN_PRODUCT_DIR", "")) if os.environ.get("HUIJUAN_PRODUCT_DIR") else None

try:                                    # Windows 控制台默认 GBK，✓/✗ 会直接抛 UnicodeEncodeError
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:                       # noqa: BLE001
    pass

# (源相对路径, 目标相对路径)；目录会递归
SELECT = [
    ("huijuan/skill/SKILL.md", "SKILL.md"),
    ("huijuan/skill/references", "references"),
    ("huijuan/skill/templates", "templates"),
    ("huijuan/core", "huijuan/core"),
    ("huijuan/tools", "huijuan/tools"),
    ("huijuan/gates", "huijuan/gates"),
    ("huijuan/schemas", "huijuan/schemas"),
    ("huijuan/VERSION", "huijuan/VERSION"),
    ("contracts", "contracts"),
    ("huijuan/__init__.py", "huijuan/__init__.py"),
    ("huijuan/__main__.py", "huijuan/__main__.py"),
    ("LICENSE", "LICENSE"),
    ("NOTICE", "NOTICE"),
    ("COMMERCIAL.md", "COMMERCIAL.md"),
    ("RUNNING.md", "RUNNING.md"),
    ("PROVENANCE.md", "PROVENANCE.md"),
    ("README.md", "README.md"),
    ("CHANGELOG.md", "CHANGELOG.md"),
    ("docs", "docs"),
    ("examples", "examples"),
]
EXCLUDE_SUFFIX = {".pyc", ".png", ".jpg", ".jpeg", ".webp", ".ttf", ".otf", ".woff", ".woff2",
                  ".gguf", ".safetensors", ".zip", ".mp4"}
EXCLUDE_PARTS = {"__pycache__", ".git", ".pytest_cache"}
# 样例只带输入（project/spec/breakdown/baseline），不带历史产物
EXAMPLE_OUTPUTS = {"pages", "gates", "dist", "jobs"}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def walk(rel_dst: str, src_path: Path, example: bool = False) -> list:
    """返回 [(相对目标路径, 源文件)]。"""
    out = []
    if src_path.is_file():
        return [(rel_dst, src_path)]
    for p in sorted(src_path.rglob("*")):
        if not p.is_file():
            continue
        if any(part in EXCLUDE_PARTS for part in p.parts):
            continue
        if p.suffix.lower() in EXCLUDE_SUFFIX:
            continue
        rel = p.relative_to(src_path).parts
        if example and any(part in EXAMPLE_OUTPUTS for part in rel[:-1]):
            continue
        sub = p.relative_to(src_path).as_posix()
        out.append(((rel_dst + "/" + sub).lstrip("/"), p))
    return out


def collect() -> list:
    items = []
    for rel_src, rel_dst in SELECT:
        s = SRC / rel_src
        if not s.exists():
            raise SystemExit("同步清单里的源不存在：%s" % rel_src)
        items.extend(walk(rel_dst, s, example=(rel_src == "examples")))
    # 产品仓自己的 4 份物料不进哈希（它们由产品侧维护，见 docs/store/）
    items = [(d, p) for d, p in items if not d.startswith("docs/store/")]
    return items


def aggregate(items: list) -> str:
    lines = ["%s  %s" % (d, sha(p)) for d, p in sorted(items)]
    return "sha256:" + hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def write_product(items: list) -> dict:
    if DST is None:
        raise SystemExit("缺少产品仓路径：传 --dest <目录> 或设 HUIJUAN_PRODUCT_DIR")
    DST.mkdir(parents=True, exist_ok=True)
    for d, p in items:
        t = DST / d
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, t)
    files = {d: sha(p) for d, p in items}
    total = sum((DST / d).stat().st_size for d in files)
    manifest = {
        "schema": "huijuan.product-manifest/1",
        "source": str(SRC),
        "aggregate": aggregate(items),
        "files": dict(sorted(files.items())),
        "count": len(files),
        "bytes": total,
    }
    (DST / "manifest.json").write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    return manifest


def check(items: list) -> int:
    if DST is None:
        raise SystemExit("缺少产品仓路径：传 --dest <目录> 或设 HUIJUAN_PRODUCT_DIR")
    mf = DST / "manifest.json"
    if not mf.exists():
        print("✗ 产品仓没有 manifest.json：先跑 --write")
        return 1
    man = json.loads(mf.read_text(encoding="utf-8"))
    bad = []
    if man.get("aggregate") != aggregate(items):
        bad.append("聚合哈希不一致：产品 %s ≠ 真源 %s" % (man.get("aggregate", "")[:24], aggregate(items)[:24]))
    src_files = {d: sha(p) for d, p in items}
    for d, h in src_files.items():
        if man["files"].get(d) != h:
            bad.append("文件不一致或缺失：%s" % d)
    for d in man["files"]:
        if d not in src_files:
            bad.append("产品仓多出文件（真源没有）：%s" % d)
    mb = man.get("bytes", 0) / 1024 / 1024
    if mb > 5:
        bad.append("形态包 %.2f MB > 5 MB" % mb)
    if bad:
        print("✗ 产品仓与真源不一致（%d 条）：" % len(bad))
        for b in bad[:12]:
            print("   -", b)
        print("   修法：python tools/sync_product.py --write")
        return 1
    print("✓ 产品仓 == 真源子集：%d 文件 / %.2f MB / %s" % (man["count"], mb, man["aggregate"][:24]))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", help="产品仓目录（也可用 HUIJUAN_PRODUCT_DIR）")
    ap.add_argument("--write", action="store_true", help="写产品仓")
    ap.add_argument("--check", action="store_true", help="比对哈希（默认）")
    a = ap.parse_args()
    if a.dest:
        globals()["DST"] = Path(a.dest)
    items = collect()
    if a.write:
        man = write_product(items)
        print("✓ 已同步到 %s：%d 文件 / %.2f MB / %s"
              % (DST, man["count"], man["bytes"] / 1024 / 1024, man["aggregate"][:24]))
        sys.exit(0)
    sys.exit(check(items))
