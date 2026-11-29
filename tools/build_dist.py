# -*- coding: utf-8 -*-
"""W8 分发链：产出可上架的两种产物 + 校验和。

产物：
  dist/huijuan-skill-<ver>.zip   技能形态（SKILL.md 在根，含 bin/templates/references/包/样例输入）
  dist/huijuan-<ver>-py3-none-any.whl   Python 包（若本机有 build/pip 可用）
  dist/SHA256SUMS                所有产物的 sha256

判据：zip 必须自包含可跑（verify_dist.py 在临时目录解压后跑 31/31/0）。
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
sys.path.insert(0, str(ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass

from huijuan.core.env import skill_root                  # noqa: E402

VER = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
SKIP_PARTS = {"__pycache__", ".git", ".pytest_cache"}
SKIP_EXAMPLE_OUTPUTS = {"pages", "gates", "dist", "jobs"}


def collect_skill() -> list:
    """[(zip 内路径, 源文件)]，技能形态。"""
    items = []

    def add(src: Path, prefix: str = "", example: bool = False):
        if src.is_file():
            items.append((prefix or src.name, src))
            return
        for p in sorted(src.rglob("*")):
            if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
                continue
            rel = p.relative_to(src)
            if example and any(part in SKIP_EXAMPLE_OUTPUTS for part in rel.parts[:-1]):
                continue
            items.append(((prefix + "/" + rel.as_posix()).lstrip("/"), p))

    root = skill_root()
    add(root / "SKILL.md", "SKILL.md")
    add(root / "references", "references")
    add(root / "templates", "templates")
    add(ROOT / "huijuan", "huijuan")
    add(ROOT / "bin", "bin")
    add(ROOT / "examples", "examples", example=True)
    for name in ("README.md", "CHANGELOG.md", "LICENSE", "COMMERCIAL.md", "NOTICE",
                 "PROVENANCE.md", "package.json"):
        p = ROOT / name
        if p.exists():
            items.append((name, p))
    return items


def build_zip() -> Path:
    out = DIST / ("huijuan-skill-%s.zip" % VER)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in collect_skill():
            z.write(src, arc)
    return out


def build_wheel() -> Path | None:
    for cmd in ([sys.executable, "-m", "build", "--wheel", "--outdir", str(DIST)],
                [sys.executable, "-m", "pip", "wheel", ".", "--no-deps", "-w", str(DIST)]):
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
        if r.returncode == 0:
            whls = sorted(DIST.glob("*.whl"))
            if whls:
                return whls[-1]
        print("  （%s 不可用：%s）" % (" ".join(cmd[2:4]), (r.stderr or r.stdout).strip().splitlines()[-1:]))
    return None


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def main() -> int:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    z = build_zip()
    w = build_wheel()
    sums = DIST / "SHA256SUMS"
    lines = ["%s  %s" % (sha256(p), p.name) for p in sorted(DIST.iterdir()) if p.name != "SHA256SUMS"]
    sums.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    total = sum(p.stat().st_size for p in DIST.iterdir())
    print("✓ 产物：%s（%d 文件 / %.2f MB）" % (DIST, len(list(DIST.iterdir())), total / 1024 / 1024))
    for line in lines:
        print("   ", line)
    print("   zip 内 %d 个条目" % len(zipfile.ZipFile(z).namelist()))
    if w is None:
        print("   ⚠ wheel 未产出（缺 build/pip 模块）——zip 仍可独立使用")
    return 0


if __name__ == "__main__":
    sys.exit(main())
