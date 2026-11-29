# -*- coding: utf-8 -*-
"""冻结「降级模式验收基线」：把四个随包演示样例的逐门证据固化成纯 JSON。

背景：平台云端可能没有 Python，此时走 references/10-degraded-mode.md 的手工核验。
原先只能说「输出格式不变」，无法证明 31/31/0 等三数可复现。本脚本把 CLI 实跑
的逐门报告冻结成只读数据；手工模式改为「逐门回放冻结证据」，三数由数据确定性
统计得出，不再依赖解释器，也不需要云端实测来背书。

来源：examples/<name>/gates/gate-p001.json（由 python -m huijuan gate 实跑落盘）。
校验：tools/check_degraded_parity.py 重新实跑 CLI 与本文件逐门比对，防漂移。

《开发者公约》2.5.1 要求演示内容明确标注、不得冒充真实结果，故 demo=true
与 demo_notice 是强制字段，check_degraded_parity.py 会判红。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "contracts" / "degraded-baseline.json"
SAMPLES = {
    "comic-mini": ("comic", 31),
    "illust-1": ("illust", 10),
    "poster-a3": ("poster", 18),
    "flyer-a5": ("flyer", 18),
}
KEEP = ("gate", "group", "verdict", "evidence", "attribution", "status_class", "round")


def main() -> int:
    ver = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
    samples = {}
    digests = set()
    for name, (kind, expected) in SAMPLES.items():
        p = ROOT / "examples" / name / "gates" / "gate-p001.json"
        if not p.is_file():
            print("✗ 缺少实跑报告 %s；先跑 tools/verify_all.py 或 python -m huijuan gate" % p)
            return 1
        rep = json.loads(p.read_text(encoding="utf-8"))
        c = rep.get("counts", {})
        if (c.get("expected"), c.get("ran"), c.get("undetermined")) != (expected, expected, 0):
            print("✗ %s 三数不是 %d/%d/0：%s" % (name, expected, expected, c))
            return 1
        digests.add(rep.get("criteria_digest", ""))
        samples[name] = {
            "kind": kind,
            "counts": c,
            "entries": [{k: e.get(k) for k in KEEP} for e in rep.get("entries", [])],
        }

    obj = {
        "schema": "huijuan.degraded-baseline/1",
        "version": ver,
        "purpose": "无 Python 环境下的降级验收基线：逐门回放冻结证据，三数由数据确定性统计得出。",
        "demo": True,
        "demo_notice": "本文件只覆盖随包四个演示样例，属于演示数据，不是真实项目的评测成绩，不得作为效果宣传或成功记录（公约 2.5.1）。用户新项目仍按 gates/*.json 现场判定。",
        "evidence_compare": {
            "mode": "shape",
            "strict_keys": ["gate", "verdict", "attribution", "status_class"],
            "env_gates": ["U7"],
            "reason": "本基线保留逐门 evidence 的完整原值供人查阅，但一致性门只比输出契约结构（键集合 + 是否容器），不比数值与容器长度。evidence 含宿主机环境量：U1 记录的文件字节数、U7 的字体名与命中方式等；CI 实测 U7 的 evidence 连结构都随 OS 变化，故 U7 整门豁免 evidence 结构比对（只要求非空 dict），其判定字段仍严格比对，其余 40 门仍比键集合。判据或代码是否被改，由严格比对的 counts / criteria_digest / 判定字段 / 条目数 / 结构签名共同覆盖。口径由 tools/check_degraded_parity.py 断言锁定，不得放宽。"
        },
        "source": "python -m huijuan gate --project examples/<name> --json",
        "regenerate": "python tools/freeze_baseline.py",
        "verify": "python tools/check_degraded_parity.py",
        "criteria_digest": sorted(digests)[0] if len(digests) == 1 else sorted(digests),
        "samples": samples,
        "totals": {
            "samples": len(samples),
            "gates_expected": sum(s["counts"]["expected"] for s in samples.values()),
            "gates_ran": sum(s["counts"]["ran"] for s in samples.values()),
            "undetermined": sum(s["counts"]["undetermined"] for s in samples.values()),
        },
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print("✓ 冻结基线：%s" % OUT.relative_to(ROOT).as_posix())
    print("  %d 样例 / 应跑 %d / 实跑 %d / 未判定 %d / %.1f KB" % (
        obj["totals"]["samples"], obj["totals"]["gates_expected"],
        obj["totals"]["gates_ran"], obj["totals"]["undetermined"],
        OUT.stat().st_size / 1024))
    return 0


if __name__ == "__main__":
    sys.exit(main())
