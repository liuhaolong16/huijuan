#!/usr/bin/env python
"""版本一致性门：pyproject / plugin.json / CHANGELOG 三处版本必须一致。

为什么需要它：CHANGELOG 已发到 1.1.0，而 pyproject 与 plugin.json 还停在 1.0.0——
"发布记录"与"包元数据"脱钩，装出来的包会自报旧版本。这条门把三者钉在一起。

用法：`python tools/check_version.py`（一致 exit 0，不一致 exit 1 并打印差异）
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_RE = re.compile(r"^##\s+(\d+\.\d+\.\d+)", re.M)


def read_pyproject() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    m = re.search(r"^\s*version\s*=\s*\"([^\"]+)\"", text, re.M)
    return m.group(1) if m else ""


def read_plugin_json() -> str:
    data = json.loads((ROOT / "huijuan.plugin.json").read_text(encoding="utf-8"))
    return str(data.get("version", ""))


def read_changelog_latest() -> str:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = VERSION_RE.search(text)
    return m.group(1) if m else ""


def main() -> int:
    versions = {
        "pyproject.toml": read_pyproject(),
        "huijuan.plugin.json": read_plugin_json(),
        "CHANGELOG.md(最新)": read_changelog_latest(),
    }
    missing = [k for k, v in versions.items() if not v]
    if missing:
        print("FAIL 版本读不到：" + ", ".join(missing))
        return 1
    unique = set(versions.values())
    if len(unique) == 1:
        print("OK 版本一致：" + unique.pop())
        return 0
    print("FAIL 版本不一致：")
    for name, value in versions.items():
        print("  " + name + " = " + value)
    return 1


if __name__ == "__main__":
    sys.exit(main())
