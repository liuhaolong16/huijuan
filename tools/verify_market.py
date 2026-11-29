# -*- coding: utf-8 -*-
"""上架包验货：把平台 zip 解到干净临时目录，按买方环境跑一遍。

验五件（任一失败 exit 1）：
  1. SHA256SUMS 与 dist 实际文件一致
  2. zip 顶层唯一目录 {skill-name}/，关键条目齐全
  3. frontmatter 必填字段齐全、显示名字符集合规
  4. scripts/run.py 能报出版本（平台云端无 pip 安装时的入口）
  5. 四个样例的「应跑 / 实跑 / 未判定」三数全部符合预期
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SLUG = "huijuan"
EXPECTED = {
    "comic-mini": (31, 31, 0),
    "illust-1": (10, 10, 0),
    "poster-a3": (18, 18, 0),
    "flyer-a5": (18, 18, 0),
}
REQUIRED = ["name", "display_name", "display_name_en", "description",
            "description_zh", "description_en", "version", "author"]
NEED = ["SKILL.md", "scripts/run.py", "scripts/huijuan/VERSION",
        "scripts/huijuan/gates/u.json", "templates/index.json", "LICENSE",
        "NOTICE", "PROVENANCE.md", "references/10-degraded-mode.md",
        "references/11-delivery-contract.md", "docs/store/01-listing.md"]
DISPLAY_RX = re.compile(r"^[\u4e00-\u9fa5A-Za-z0-9-]+$")

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def check_sums() -> list:
    bad = []
    sums = DIST / "SHA256SUMS"
    if not sums.exists():
        return ["缺少 dist/SHA256SUMS"]
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        h, name = line.split("  ", 1)
        p = DIST / name
        if not p.exists():
            bad.append("清单里的文件不存在：%s" % name)
        elif sha256(p) != h:
            bad.append("校验和不符：%s" % name)
    return bad


def run(cwd: Path, *args):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, "scripts/run.py", *[str(a) for a in args]],
                          cwd=str(cwd), env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def main() -> int:
    bad = check_sums()
    if bad:
        for b in bad:
            print("✗", b)
        return 1
    zips = sorted(DIST.glob("huijuan-market-*.zip"))
    if not zips:
        print("✗ dist 里没有平台专用 zip（先跑 python tools/build_market.py）")
        return 1
    z = zips[-1]
    print("验货对象：%s（%.2f MB）" % (z.name, z.stat().st_size / 1024 / 1024))

    with tempfile.TemporaryDirectory(prefix="hj-market-") as td:
        with zipfile.ZipFile(z) as zf:
            names = zf.namelist()
            zf.extractall(td)
        tops = sorted({n.split("/")[0] for n in names})
        if tops != [SLUG]:
            print("✗ 顶层目录必须唯一：%s，实际 %s" % (SLUG, tops))
            return 1
        root = Path(td) / SLUG
        missing = [n for n in NEED if (SLUG + "/" + n) not in names]
        if missing:
            print("✗ zip 缺关键条目：", missing)
            return 1

        head = (root / "SKILL.md").read_text(encoding="utf-8").split("---", 2)[1]
        keys = set(re.findall(r"^([A-Za-z_][A-Za-z0-9_]*):", head, re.M))
        lack = [k for k in REQUIRED if k not in keys]
        if lack:
            print("✗ frontmatter 缺字段：", lack)
            return 1
        dm = re.search(r"^display_name:\s*(.+)$", head, re.M)
        dme = re.search(r"^display_name_en:\s*(.+)$", head, re.M)
        for label, m in (("display_name", dm), ("display_name_en", dme)):
            v = m.group(1).strip() if m else ""
            if not v or not DISPLAY_RX.match(v):
                print("✗ %s 字符集不合规：%r" % (label, v))
                return 1

        ver = (root / "scripts" / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
        r = run(root, "--version")
        if r.returncode != 0 or ver not in (r.stdout + r.stderr):
            print("✗ scripts/run.py --version 失败：%s / %s" % (r.stdout.strip(), r.stderr.strip()[:300]))
            return 1

        for name, want in EXPECTED.items():
            r = run(root, "run", "--project", root / "examples" / name, "--json")
            try:
                c = json.loads(r.stdout)["counts"]
                got = (c["expected"], c["ran"], c["undetermined"])
            except Exception:                           # noqa: BLE001
                print("✗ %s 未返回可解析 JSON：%s / %s" % (name, r.stdout[:300], r.stderr[:300]))
                return 1
            if got != want:
                print("✗ %s 三数 %s，期望 %s" % (name, got, want))
                return 1
        print("✓ 顶层 %s/；frontmatter %d 字段；显示名合规" % (SLUG, len(REQUIRED)))
        print("✓ 解压后 version %s；四个样例三数全部符合预期" % ver)
        print("✓ 校验和 %d 行一致；zip %d 个条目" % (
            len([l for l in (DIST / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]),
            len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
