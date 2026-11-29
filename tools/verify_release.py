# -*- coding: utf-8 -*-
"""发布后资产一致性门：把 GitHub Release 的资产下载回来，与本地 dist 逐件比对。

来源（真实事故）：1.1.3 首次 `gh release create` 传上去的 zip 比本地小
28 字节（173301 vs 173329），下载回来 sha256 与 SHA256SUMS 不符；
`gh release upload --clobber` 重传后才一致。结论：**uploaded 状态不代表
内容一致**，上传后必须下载回来比哈希，且这件事要由脚本判定，不靠人看。

用法：
    python tools/verify_release.py                       # tag 由 VERSION 推导，基准为本地 dist/
    python tools/verify_release.py --tag v1.1.3          # 指定历史 tag
    python tools/verify_release.py --tag v1.1.3 --dist ../_source/verify_v113
        # 复核历史 tag 时用该 tag 下载件作为基准，避免与当前版本产物混比

前置：本机 `gh` 可用且已登录（本脚本不读取、不存储任何凭据）；
      基准目录下已有 SHA256SUMS 与对应产物。
依赖：仅标准库（Python 3.9+）。失败 exit 1，结论打印到 stdout。
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
REPO = "liuhaolong16/huijuan"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_sums(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            out[parts[1].strip().lstrip("*")] = parts[0].lower()
    return out


def main() -> int:
    tag = "v" + (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
    if "--tag" in sys.argv:
        tag = sys.argv[sys.argv.index("--tag") + 1]

    dist = DIST
    if "--dist" in sys.argv:
        cand = Path(sys.argv[sys.argv.index("--dist") + 1])
        dist = cand if cand.is_absolute() else (ROOT / cand).resolve()

    sums_file = dist / "SHA256SUMS"
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), str(detail)))

    ok("基准 SHA256SUMS 存在", sums_file.is_file(), str(sums_file))
    if not sums_file.is_file():
        return report(checks, tag)

    local_sums_raw = sums_file.read_text(encoding="utf-8")
    expected = parse_sums(local_sums_raw)
    ok("清单至少 3 件产物", len(expected) >= 3, "%d 件" % len(expected))
    for name, digest in expected.items():
        p = dist / name
        ok("本地产物存在 " + name, p.is_file(), "")
        if p.is_file():
            ok("本地哈希匹配 " + name, sha256(p) == digest, "%d B" % p.stat().st_size)

    gh = shutil.which("gh")
    ok("gh 可用", bool(gh), gh or "未找到 gh")
    if not gh:
        return report(checks, tag)

    tmp = Path(tempfile.mkdtemp(prefix="huijuan-release-"))
    try:
        r = subprocess.run([gh, "release", "download", tag, "--repo", REPO,
                            "--dir", str(tmp), "--clobber"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok("下载 Release 资产 " + tag, r.returncode == 0,
           (r.stderr or r.stdout).strip().splitlines()[-1][:120] if (r.stderr or r.stdout).strip() else "")
        if r.returncode != 0:
            return report(checks, tag)

        got = {p.name: p for p in tmp.iterdir() if p.is_file()}
        for name, digest in expected.items():
            p = got.get(name)
            ok("远端资产存在 " + name, p is not None, "")
            if not p:
                continue
            lp = dist / name
            ok("字节数一致 " + name, lp.is_file() and p.stat().st_size == lp.stat().st_size,
               "远端 %d / 本地 %d" % (p.stat().st_size, lp.stat().st_size if lp.is_file() else -1))
            ok("远端哈希 == 清单 " + name, sha256(p) == digest, sha256(p)[:12])
            ok("远端哈希 == 本地 " + name, lp.is_file() and sha256(p) == sha256(lp), "")

        remote_sums = got.get("SHA256SUMS")
        ok("远端 SHA256SUMS 与本地逐字一致",
           remote_sums is not None and remote_sums.read_bytes() == sums_file.read_bytes(), "")
        if remote_sums:
            rs = parse_sums(remote_sums.read_text(encoding="utf-8"))
            ok("远端清单条目与本地一致", rs == expected, "%d / %d 条" % (len(rs), len(expected)))
            for name, digest in rs.items():
                p = got.get(name)
                ok("远端自检 " + name, p is not None and sha256(p) == digest, "")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    return report(checks, tag)


def report(checks, tag) -> int:
    failed = [c for c in checks if not c[1]]
    print("绘卷发布资产一致性门（%s，%d 项判据）" % (tag, len(checks)))
    for name, passed, detail in checks:
        print("  %-4s %-40s %s" % ("PASS" if passed else "FAIL", name, detail))
    print("汇总：%d 项，PASS %d / FAIL %d" % (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
