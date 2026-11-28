# -*- coding: utf-8 -*-
"""判据锁：criteria_digest 与产物哈希。

digest 口径写死在计划书 §6.8，任何实现都不得改成别的算法——
它变了，历史门表就无法判定"判据是否被改过"，返工统计直接失真。
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

CRITERIA_VERSION = "1.0.0"

_GATE_ORDER = ["U", "C", "S", "P"]


def _gates_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "gates"


def load_gates() -> list:
    """按 U→C→S→P 与门号升序读出 41 条判据（只读 gates/*.json）。"""
    out = []
    for grp in _GATE_ORDER:
        p = _gates_dir() / ("%s.json" % grp.lower())
        if not p.exists():
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        for item in data.get("gates", []):
            out.append(item)

    def key(g):
        num = "".join(ch for ch in str(g.get("gate", "")) if ch.isdigit())
        return (str(g.get("group", "")), int(num or 0))

    out.sort(key=key)
    return out


def criteria_digest() -> str:
    """sha256( 每门 "GATE:{threshold json}" 用换行连接 )。"""
    lines = []
    for g in load_gates():
        lines.append("%s:%s" % (g.get("gate"), json.dumps(g.get("threshold", {}), sort_keys=True, ensure_ascii=False)))
    payload = "\n".join(lines).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def criteria_digest_short() -> str:
    return criteria_digest().split(":", 1)[1][:12]


def file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def text_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def gate_count() -> int:
    return len(load_gates())


def is_stale(digest_seen: str) -> bool:
    """旧门表里的 digest 与当前判据不一致 → 判据已过期。"""
    return bool(digest_seen) and digest_seen != criteria_digest()
