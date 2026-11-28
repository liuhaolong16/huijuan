# -*- coding: utf-8 -*-
"""版本单一真源：`huijuan/VERSION` 是唯一可改的地方。

它同步到三处，任何一处与真源不符即 `--check` 失败（exit 1）：
  1. `pyproject.toml` 的 `version = "x.y.z"`
  2. `package.json` 的 `"version": "x.y.z"`
  3. `huijuan/skill/SKILL.md` front-matter 的 `version: "x.y.z"`

为什么必须这样：版本散落三处时，发出去的包、装的 skill、文档上写的版本
会各说各话，售后无法定位；而"哪个是真的"只能靠人记，迟早错。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = ROOT / "huijuan" / "VERSION"


def read_version() -> str:
    return VERSION_FILE.read_text(encoding="utf-8").strip()


def plan(v: str) -> list:
    """返回 [(文件, 旧串, 新串)]；找不到锚点即报错（不静默跳过）。"""
    out = []

    py = ROOT / "pyproject.toml"
    t = py.read_text(encoding="utf-8")
    m = re.search(r'^version\s*=\s*"([^"]+)"', t, re.M)
    if not m:
        raise SystemExit("pyproject.toml 里找不到 version 行")
    out.append((py, m.group(0), 'version = "%s"' % v))

    pkg = ROOT / "package.json"
    d = json.loads(pkg.read_text(encoding="utf-8"))
    old = '"version": %s' % json.dumps(d.get("version", ""), ensure_ascii=False)
    d["version"] = v
    out.append((pkg, old, '"version": %s' % json.dumps(v)))

    skill = ROOT / "huijuan" / "skill" / "SKILL.md"
    s = skill.read_text(encoding="utf-8")
    m2 = re.search(r'^version:\s*"([^"]+)"', s, re.M)
    if not m2:
        raise SystemExit("SKILL.md front-matter 里找不到 version")
    out.append((skill, m2.group(0), 'version: "%s"' % v))
    return out


def apply(changes: list) -> None:
    for path, old, new in changes:
        t = path.read_text(encoding="utf-8")
        if new in t and old != new:
            # 已经是目标值（例如 package.json 需要重写整文件）
            pass
        if path.suffix == ".json":
            d = json.loads(t)
            d["version"] = read_version()
            path.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        else:
            path.write_text(t.replace(old, new, 1), encoding="utf-8", newline="\n")


def check() -> int:
    v = read_version()
    bad = []
    for path, old, _new in plan(v):
        t = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            cur = json.loads(t).get("version")
            if cur != v:
                bad.append("%s: %s ≠ %s" % (path.relative_to(ROOT), cur, v))
        else:
            cur = re.search(r'version\s*[:=]\s*"([^"]+)"', t)
            cur = cur.group(1) if cur else None
            if cur != v:
                bad.append("%s: %s ≠ %s" % (path.relative_to(ROOT), cur, v))
    if bad:
        print("版本不一致：")
        for b in bad:
            print("  ✗", b)
        print("修法：python tools/sync_version.py")
        return 1
    print("版本一致：%s（VERSION / pyproject / package.json / SKILL.md）" % v)
    return 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    changes = plan(read_version())
    apply(changes)
    print("已同步到 %d 处：" % len(changes))
    for p, _o, _n in changes:
        print("  -", p.relative_to(ROOT))
    sys.exit(check())
