# -*- coding: utf-8 -*-
"""W8 验货：把 dist 里的技能 zip 解到临时目录，用「干净环境」跑一遍。

验三件（任一失败 exit 1）：
  1. SHA256SUMS 与 dist 实际文件一致
  2. 解压后 `python -m huijuan --version` 与 VERSION 一致
  3. 解压后 `run --project examples/comic-mini` 出「31/31/0」

为什么要解压再跑：在仓库里跑永远能找到 templates/gates；只有解压后的形态
才能暴露「忘了打某个目录」这类问题（本轮已经踩过一次）。
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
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
        return ["缺少 dist/SHA256SUMS（先跑 python tools/build_dist.py）"]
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
    env["PYTHONPATH"] = str(cwd)
    return subprocess.run([sys.executable, "-m", "huijuan", *[str(a) for a in args]],
                          cwd=str(cwd), env=env, capture_output=True, text=True)


def main() -> int:
    bad = check_sums()
    if bad:
        for b in bad:
            print("✗", b)
        return 1
    zips = sorted(DIST.glob("huijuan-skill-*.zip"))
    if not zips:
        print("✗ dist 里没有技能 zip")
        return 1
    z = zips[-1]
    print("验货对象：%s（%.2f MB）" % (z.name, z.stat().st_size / 1024 / 1024))
    with tempfile.TemporaryDirectory(prefix="hj-dist-") as td:
        with zipfile.ZipFile(z) as zf:
            names = zf.namelist()
            zf.extractall(td)
        root = Path(td)
        need = ["SKILL.md", "huijuan/VERSION", "huijuan/gates/u.json",
                "templates/index.json", "bin/huijuan.mjs", "LICENSE", "PROVENANCE.md"]
        missing = [n for n in need if n not in names]
        if missing:
            print("✗ zip 缺关键条目：", missing)
            return 1
        # 开发者形态故意保有两份 SKILL.md（顶层入口 + 包内运行时副本），
        # 但必须字节一致，否则「解析到的说明」与「跑起来的版本」会分叉。
        top_skill, inner_skill = root / "SKILL.md", root / "huijuan" / "skill" / "SKILL.md"
        if not inner_skill.is_file() or top_skill.read_bytes() != inner_skill.read_bytes():
            print("✗ 顶层 SKILL.md 与包内副本字节不一致")
            return 1
        ver_file = (root / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
        r = run(root, "--version")
        if r.returncode != 0 or ver_file not in (r.stdout + r.stderr):
            print("✗ 解压后 --version 失败：%s / %s" % (r.stdout.strip(), r.stderr.strip()[:200]))
            return 1
        r = run(root, "run", "--project", root / "examples" / "comic-mini", "--json")
        try:
            obj = json.loads(r.stdout)
        except Exception:                               # noqa: BLE001
            print("✗ 解压后 run 未返回 JSON：%s / %s" % (r.stdout[:300], r.stderr[:300]))
            return 1
        c = obj["counts"]
        if (c["expected"], c["ran"], c["undetermined"]) != (31, 31, 0):
            print("✗ 解压后 run 三数不对：%s" % c)
            return 1
        print("✓ 解压后：version %s；comic-mini 应跑 %d / 实跑 %d / 未判定 %d"
              % (ver_file, c["expected"], c["ran"], c["undetermined"]))
        print("✓ 校验和 %d 行全部一致；zip %d 个条目" % (
            len([l for l in (DIST / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]),
            len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
