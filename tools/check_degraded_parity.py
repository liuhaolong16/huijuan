# -*- coding: utf-8 -*-
"""降级基线一致性门：现场重跑 CLI，与冻结的 DEGRADED-BASELINE 逐门比对。

这条门把「降级模式下 31/31/0 能否稳定复现」从口头承诺变成可失败判据：
  1. 基线自身必须标 demo=true（公约 2.5.1，演示数据不得冒充真实结果）；
  2. 四个样例的三数、逐门 verdict / attribution / status_class 必须与实跑一致；
  3. 任何判据阈值、模板或代码变化导致漂移，本门 exit 1，基线必须重新冻结。

不依赖平台云端环境：证明的是「降级模式回放的证据与 CLI 同源」，
而不是「平台一定装了 Python」。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "contracts" / "degraded-baseline.json"
EXPECT = {"comic-mini": 31, "illust-1": 10, "poster-a3": 18, "flyer-a5": 18}
CMP_KEYS = ("gate", "verdict", "attribution", "status_class", "evidence")
GATE_DIR = ROOT / "huijuan" / "gates"

# 环境相关字段白名单（精确到这里列出的门 + 字段，不得扩大）：
# U7 依赖宿主机字体环境，其 found / substitution 列表里的字体名、命中方式
# 都会随 OS 变化（Windows: Microsoft YaHei / Linux: Noto Sans CJK SC）。
# 判定、三数与 U7 其余 evidence 键不受影响。这里只在「比对」时把这两个
# 列表规范化为「同长度的占位条目」：仍验证字段存在与条数一致，
# 不比具体内容；其余 40 门与 U7 的其它键逐字段严格比对。
HOST_SENSITIVE = {"U7": ("found", "substitution")}


def normalize_evidence(gate, ev):
    """U7 的宿主机字体列表只保留结构（条数），其余原样。"""
    if gate not in HOST_SENSITIVE or not isinstance(ev, dict):
        return ev
    out = dict(ev)
    for key in HOST_SENSITIVE[gate]:
        val = out.get(key)
        if isinstance(val, list):
            out[key] = ["<host-font-entry>"] * len(val)
    return out


def entry_equal(a, e):
    if any(a.get(k) != e.get(k) for k in CMP_KEYS if k != "evidence"):
        return False
    return (normalize_evidence(a.get("gate"), a.get("evidence"))
            == normalize_evidence(e.get("gate"), e.get("evidence")))


def run_gate(name: str):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run(
        [sys.executable, "-m", "huijuan", "gate", "--project", "examples/" + name, "--json"],
        cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
        errors="replace", env=env, timeout=60,
    )
    if r.returncode != 0:
        return None, "exit=%d %s" % (r.returncode, (r.stderr or r.stdout or "")[:120])
    try:
        obj = json.loads(r.stdout)
    except Exception as e:
        return None, "stdout 非 JSON: %s" % e
    return obj.get("report", obj), ""


def main() -> int:
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    ok("基线文件存在", BASELINE.is_file(), str(BASELINE.name))
    if not BASELINE.is_file():
        print("汇总：1 项，PASS 0 / FAIL 1")
        return 1
    b = json.loads(BASELINE.read_text(encoding="utf-8"))
    ver = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()

    ok("schema == huijuan.degraded-baseline/1",
       b.get("schema") == "huijuan.degraded-baseline/1", str(b.get("schema")))
    ok("公约 2.5.1 演示数据已显式标注",
       b.get("demo") is True and "演示" in b.get("demo_notice", ""),
       "demo=%s" % b.get("demo"))
    declared = b.get("host_sensitive_fields", {})
    ok("宿主机差异字段已声明且豁免范围精确",
       HOST_SENSITIVE == {"U7": ("found", "substitution")}
       and declared.get("U7") == ["found", "substitution"],
       "U7 found / substitution 两个列表，只比条数")
    ok("基线版本 == VERSION", b.get("version") == ver, "%s / %s" % (b.get("version"), ver))
    ok("四样例名齐全", sorted(b.get("samples", {})) == sorted(EXPECT),
       ", ".join(sorted(b.get("samples", {}))))

    gates_total = 0
    for p in sorted(GATE_DIR.glob("*.json")):
        g = json.loads(p.read_text(encoding="utf-8"))
        gates_total += len(g.get("gates", []))
    ok("门表 JSON 合计 41 门定义", gates_total == 41, "%d 门" % gates_total)

    t = b.get("totals", {})
    ok("totals 应跑 == 实跑 == 77 且未判定 0",
       (t.get("gates_expected"), t.get("gates_ran"), t.get("undetermined")) == (77, 77, 0),
       "%s/%s/%s" % (t.get("gates_expected"), t.get("gates_ran"), t.get("undetermined")))

    for name, expected in EXPECT.items():
        s = b.get("samples", {}).get(name, {})
        c = s.get("counts", {})
        ok("%s 基线三数 %d/%d/0" % (name, expected, expected),
           (c.get("expected"), c.get("ran"), c.get("undetermined")) == (expected, expected, 0),
           "%s/%s/%s" % (c.get("expected"), c.get("ran"), c.get("undetermined")))
        ok("%s 基线逐门条目数 == 应跑" % name,
           len(s.get("entries", [])) == expected, "%d 条" % len(s.get("entries", [])))

        rep, err = run_gate(name)
        ok("%s 现场实跑 CLI 成功" % name, rep is not None, err)
        if rep is None:
            continue
        live = {k: rep.get(k) for k in ("expected", "ran", "undetermined")}
        ok("%s 实跑 counts == 基线 counts" % name,
           all(rep.get("counts", {}).get(k) == c.get(k) for k in
               ("expected", "ran", "undetermined", "pass", "retry", "escalate", "override")),
           "live=%s" % live)
        ok("%s 实跑 criteria_digest == 基线" % name,
           rep.get("criteria_digest") == b.get("criteria_digest"),
           str(rep.get("criteria_digest", ""))[:24] + "…")

        frozen = s.get("entries", [])
        live_entries = rep.get("entries", [])
        same = len(frozen) == len(live_entries) and all(
            entry_equal(a, e) for a, e in zip(frozen, live_entries)
        )
        bad = ""
        if not same:
            for a, e in zip(frozen, live_entries):
                if not entry_equal(a, e):
                    diff = [k for k in CMP_KEYS
                            if (normalize_evidence(a.get("gate"), a.get(k))
                                if k == "evidence" else a.get(k))
                            != (normalize_evidence(e.get("gate"), e.get(k))
                                if k == "evidence" else e.get(k))]
                    bad = "%s: %s 不一致 (%s)" % (a.get("gate"), ",".join(diff),
                                                  str(a.get("verdict")) + "!=" + str(e.get("verdict")))
                    break
        ok("%s 逐门证据与现场实跑一致（%d 门）" % (name, len(frozen)), same, bad)

    failed = [c for c in checks if not c[1]]
    for name, passed, detail in checks:
        print("  %s %s%s" % ("PASS" if passed else "FAIL", name,
                             (" | " + detail) if detail and not passed else ""))
    print("汇总：%d 项，PASS %d / FAIL %d%s" % (
        len(checks), len(checks) - len(failed), len(failed),
        (" | 红项: " + "; ".join(n for n, p, _ in checks if not p)) if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
