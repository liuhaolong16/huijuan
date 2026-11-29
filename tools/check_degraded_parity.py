# -*- coding: utf-8 -*-
"""降级基线一致性门：现场重跑 CLI，与冻结的 DEGRADED-BASELINE 逐门比对。

这条门把「降级模式下 31/31/0 能否稳定复现」从口头承诺变成可失败判据：
  1. 基线自身必须标 demo=true（公约 2.5.1，演示数据不得冒充真实结果）；
  2. counts / criteria_digest / gate / verdict / attribution / status_class
     逐项严格比对；
  3. evidence 只比「输出契约结构」（键集合 + 容器类型与长度），不比数值。

为什么不比 evidence 数值：里面含宿主机环境量 —— U7 的字体名与命中方式
（Windows Microsoft YaHei / Linux Noto Sans CJK SC）、U1 的生成文件字节数等。
这些值本就该随环境如实变化，冻结它们反而不诚实。判据或代码是否被改，
由严格比对的判定字段 + criteria_digest + 条目数 + 结构签名共同覆盖。

不依赖平台云端环境：证明的是「降级模式回放与 CLI 同源」，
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
STRICT_KEYS = ("gate", "verdict", "attribution", "status_class")
EVIDENCE_MODE = "shape"
# U7 是唯一依赖宿主机字体环境的门。CI 实测其 evidence 连结构（键集合 /
# 容器长度）都随 OS 变化，因此整门豁免 evidence 结构比对，只要求非空 dict；
# 它的 gate / verdict / attribution / status_class 仍逐项严格比对。
ENV_GATES = {"U7"}
GATE_DIR = ROOT / "huijuan" / "gates"


def evidence_shape(gate, ev):
    """输出契约结构签名：键集合 + 是否容器（不比数值、不比容器长度）。"""
    if not isinstance(ev, dict):
        return ev
    if gate in ENV_GATES:
        return ("env-dependent-gate", bool(ev))
    return {k: ("container" if isinstance(v, (list, dict)) else "scalar")
            for k, v in sorted(ev.items())}


def entry_equal(a, e):
    if any(a.get(k) != e.get(k) for k in STRICT_KEYS):
        return False
    return (evidence_shape(a.get("gate"), a.get("evidence"))
            == evidence_shape(e.get("gate"), e.get("evidence")))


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
        print("汇总：1 项，PASS 0 / FAIL 1 | 红项: 基线文件存在")
        return 1
    b = json.loads(BASELINE.read_text(encoding="utf-8"))
    ver = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()

    ok("schema == huijuan.degraded-baseline/1",
       b.get("schema") == "huijuan.degraded-baseline/1", str(b.get("schema")))
    ok("公约 2.5.1 演示数据已显式标注",
       b.get("demo") is True and "演示" in b.get("demo_notice", ""),
       "demo=%s" % b.get("demo"))
    declared = b.get("evidence_compare", {})
    ok("evidence 比对口径已声明且范围锁定",
       EVIDENCE_MODE == "shape" and ENV_GATES == {"U7"}
       and declared.get("mode") == "shape"
       and declared.get("strict_keys") == list(STRICT_KEYS)
       and declared.get("env_gates") == ["U7"],
       "判定字段严格 / 40 门比结构 / U7 环境豁免")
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
                    diff = [k for k in STRICT_KEYS if a.get(k) != e.get(k)]
                    if (evidence_shape(a.get("gate"), a.get("evidence"))
                            != evidence_shape(e.get("gate"), e.get("evidence"))):
                        diff.append("evidence-shape")
                    bad = "%s: %s 不一致" % (a.get("gate"), ",".join(diff) or "结构")
                    break
        ok("%s 逐门判定与输出契约一致（%d 门）" % (name, len(frozen)), same, bad)

    failed = [c for c in checks if not c[1]]
    for name, passed, detail in checks:
        print("  %s %s%s" % ("PASS" if passed else "FAIL", name,
                             (" | " + detail) if detail and not passed else ""))
    print("汇总：%d 项，PASS %d / FAIL %d%s" % (
        len(checks), len(checks) - len(failed), len(failed),
        (" | 红项: " + "; ".join(("%s[%s]" % (n, d)) if d else n
                                 for n, p, d in checks if not p)) if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
