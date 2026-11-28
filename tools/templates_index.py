# -*- coding: utf-8 -*-
"""模板索引：`templates/index.json` 由磁盘生成，文档只许引用索引。

为什么要有它：本轮实测过「文档写 17 个模板、磁盘上 18 个」的漂移。
模板数量/画布/区域数这类数字一旦手写在 SKILL 或 README 里，迟早对不上；
生成物 + `--check` 是唯一能长期保持一致的做法。

用法：
  python tools/templates_index.py            # 生成/覆盖 index.json
  python tools/templates_index.py --check    # 与磁盘比对，不一致 exit 1
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass

from huijuan.core.env import skill_root                  # noqa: E402

INDEX = "index.json"


def build() -> dict:
    tdir = skill_root() / "templates"
    items = []
    for p in sorted(tdir.glob("*/*.json")):
        if p.name == INDEX:
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        rel = p.relative_to(tdir).as_posix()
        items.append({
            "id": d.get("id") or rel.replace(".json", ""),
            "kind": d.get("kind"),
            "path": rel,
            "canvas": d.get("canvas"),
            "dpi": d.get("dpi"),
            "bleed_mm": d.get("bleed_mm"),
            "panels": len(d.get("panels") or []),
            "regions": len(d.get("regions") or []),
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16],
        })
    by_kind = {}
    for it in items:
        by_kind[it["kind"]] = by_kind.get(it["kind"], 0) + 1
    return {
        "schema": "huijuan.templates-index/1",
        "count": len(items),
        "by_kind": dict(sorted(by_kind.items())),
        "templates": items,
    }


def main() -> int:
    idx_path = skill_root() / "templates" / INDEX
    fresh = build()
    if "--check" in sys.argv:
        if not idx_path.exists():
            print("✗ 缺少 templates/index.json：先跑 python tools/templates_index.py")
            return 1
        old = json.loads(idx_path.read_text(encoding="utf-8"))
        if old == fresh:
            print("✓ 模板索引与磁盘一致：%d 个（%s）" % (fresh["count"], fresh["by_kind"]))
            return 0
        old_ids = {t["id"]: t for t in old.get("templates", [])}
        new_ids = {t["id"]: t for t in fresh["templates"]}
        diff = []
        for k in sorted(set(old_ids) | set(new_ids)):
            if k not in new_ids:
                diff.append("磁盘缺：%s" % k)
            elif k not in old_ids:
                diff.append("索引缺：%s" % k)
            elif old_ids[k] != new_ids[k]:
                diff.append("字段变了：%s" % k)
        print("✗ 模板索引过期（%d 处）：" % len(diff))
        for d in diff[:12]:
            print("   -", d)
        print("   修法：python tools/templates_index.py")
        return 1
    idx_path.write_text(json.dumps(fresh, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
    print("✓ 已写 %s：%d 个（%s）" % (idx_path.relative_to(ROOT), fresh["count"], fresh["by_kind"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
