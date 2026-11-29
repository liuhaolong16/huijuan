# -*- coding: utf-8 -*-
"""路径无关门：代码/模板/示例/文档里不许出现本机绝对路径。

豁免：`tests/fixtures/`（夹具可持本机路径）与本文件自身（必须写出被扫的正则）。
license-scan: ignore ← 本文件是**规则表**，必然含 `/Users/`、`file://` 字样；
许可扫描对它的豁免在此显式声明（会打印「豁免 N 个」，不静默跳过）。
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Windows CI 的 stdout 默认是 cp1252，打印中文命中信息会抛 UnicodeEncodeError
# 并被上层误判成「门没过」。自身先把输出固定为 UTF-8，不依赖调用方环境变量。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass
PATTERNS = [
    # 只认「盘符 + 反斜杠 + ≥2 个路径字符」；否则正则转义（`\s*`、`\d+`）会被误报成绝对路径
    (re.compile(r"[A-Za-z]:\\[A-Za-z0-9_.\-]{2,}"), "Windows 盘符路径"),
    (re.compile(r"/Users/"), "macOS 家目录"),
    (re.compile(r"/home/"), "Linux 家目录"),
    (re.compile(r"file://"), "file:// 协议"),
]
TEXT_EXT = {".py", ".json", ".md", ".toml", ".txt", ".yml", ".yaml"}
SKIP_DIRS = {".git", "__pycache__", ".huijuan", "pages", "gates", "jobs", "dist",
             "fixtures", "build", ".pytest_cache", "node_modules"}
# 运行时生成的产物不是源码，且都在 .gitignore 里；扫描它们会把 CI 工作目录
# 的绝对路径误判成「源码泄漏」。build/ 是 setuptools 的包副本，同理跳过。
SKIP_FILES = {"deliver.md", "run.json", "baseline.json"}
SELF = Path(__file__).resolve()
# 自指豁免：扫描器本身必须写规则串；豁免必须显形计数，不许静默跳过
WAIVER = "path-leak: ignore"


class TestPathLeak(unittest.TestCase):
    def test_无绝对路径(self):
        hits = []
        waived = []
        for p in ROOT.rglob("*"):
            if not p.is_file() or p.suffix.lower() not in TEXT_EXT:
                continue
            if p.resolve() == SELF or p.name in SKIP_FILES or any(part in SKIP_DIRS for part in p.parts):
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            if WAIVER in text:
                waived.append(str(p.relative_to(ROOT)))
                continue
            for rx, why in PATTERNS:
                m = rx.search(text)
                if m:
                    hits.append("%s: %s → %r" % (p.relative_to(ROOT), why, text[max(0, m.start() - 20):m.end() + 20]))
        if waived:
            print("豁免 %d 个自指文件（显式声明 %r）：%s" % (len(waived), WAIVER, ", ".join(waived)))
        self.assertEqual(hits, [], "命中绝对路径：\n" + "\n".join(hits[:10]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
