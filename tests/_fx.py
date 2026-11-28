# -*- coding: utf-8 -*-
"""测试与负控共用的夹具：把样例项目复制到临时目录、跑 CLI、读写 JSON。"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE = ROOT / "examples" / "comic-mini"
EXAMPLES = {k: ROOT / "examples" / v for k, v in {
    "comic": "comic-mini", "illust": "illust-1", "poster": "poster-a3", "flyer": "flyer-a5"}.items()}


def fresh(tag: str = "case", source=None) -> Path:
    """复制样例项目（不带产物），返回临时项目目录。source 可指定其它形态的样例。"""
    d = Path(tempfile.mkdtemp(prefix="huijuan-%s-" % tag))
    dst = d / "proj"
    shutil.copytree(Path(source or EXAMPLE), dst,
                    ignore=shutil.ignore_patterns("pages", "gates", "jobs", "dist"))
    (dst / "pages").mkdir(exist_ok=True)
    (dst / "gates").mkdir(exist_ok=True)
    return dst


def run(*args, cwd=None) -> tuple:
    # 走 `python -m huijuan`（不依赖 bin/ 里的脚本，避免脚本名遮住同名包）
    import os
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    p = subprocess.run([sys.executable, "-m", "huijuan", *[str(a) for a in args]],
                       capture_output=True, cwd=str(cwd or ROOT), env=env)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def prep(project: Path) -> tuple:
    """layout + prompt，返回两次的 (code, out, err)。"""
    return run("layout", "--project", project, "--page", "p001"), run("prompt", "--project", project, "--page", "p001")


def gate(project: Path) -> tuple:
    code, out, err = run("gate", "--project", project, "--page", "p001")
    rep_path = project / "gates" / "gate-p001.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else {}
    return code, rep, out, err


def load(project: Path, rel: str) -> dict:
    return json.loads((project / rel).read_text(encoding="utf-8"))


def save(project: Path, rel: str, obj) -> None:
    p = project / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def verdict(rep: dict, gid: str):
    for e in rep.get("entries", []):
        if e.get("gate") == gid:
            return e.get("verdict")
    return None


def reason(rep: dict, gid: str) -> str:
    for e in rep.get("entries", []):
        if e.get("gate") == gid:
            return str((e.get("evidence") or {}).get("reason", ""))
    return ""


def console():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:                                        # noqa: BLE001
            pass
