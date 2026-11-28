# -*- coding: utf-8 -*-
"""门表 / 返修单 / 交付清单的渲染（md 给人读、json 给机器读）。

三条纪律写在代码里（计划书 §6.7）：
1. `null` ≠ PASS：未判定数量必须单独出现，不许汇总成全绿。
2. 不许用"看起来不错"替代判据：每条都带 evidence（哪怕 evidence 是 human_review）。
3. 红警不可静默降级：override 必须留痕并单独计数。
"""
from __future__ import annotations

from datetime import datetime, timezone

from .digest import criteria_digest

SCHEMA_GATE = "huijuan.gate/1"


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def build_gate_report(page_id: str, kind: str, entries: list, layers: list, overrides=None) -> dict:
    counts = {"expected": len(entries), "ran": len(entries), "undetermined": 0,
              "pass": 0, "retry": 0, "escalate": 0, "override": 0}
    for e in entries:
        v = e.get("verdict")
        if v == "PASS":
            counts["pass"] += 1
        elif v == "RETRY":
            counts["retry"] += 1
        elif v == "ESCALATE":
            counts["escalate"] += 1
        else:
            counts["undetermined"] += 1
        if e.get("override"):
            counts["override"] += 1
    return {
        "schema": SCHEMA_GATE,
        "page": page_id,
        "kind": kind,
        "criteria_digest": criteria_digest(),
        "locked_at": _now(),
        "layers": layers,
        "counts": counts,
        "entries": entries,
        "overrides": overrides or [],
    }


def render_gate_md(report: dict) -> str:
    c = report["counts"]
    lines = [
        "# 门表 · %s（%s）" % (report["page"], report["kind"]),
        "",
        "| 项 | 值 |",
        "|---|---|",
        "| 应跑 | %d |" % c["expected"],
        "| 实跑 | %d |" % c["ran"],
        "| 未判定（null） | **%d** |" % c["undetermined"],
        "| PASS | %d |" % c["pass"],
        "| RETRY | %d |" % c["retry"],
        "| ESCALATE | %d |" % c["escalate"],
        "| override | %d |" % c["override"],
        "| criteria_digest | `%s` |" % report["criteria_digest"],
        "| 判据层 | %s |" % ",".join(report["layers"]),
        "",
        "> 未判定不是通过。下面是逐条证据；判不了的门在「判决」列写 `null` 并在证据里给原因。",
        "",
        "| 门 | 组 | 判决 | 归因 | 证据（摘要） |",
        "|---|---|---|---|---|",
    ]
    for e in report["entries"]:
        ev = _ev_summary(e.get("evidence") or {})
        lines.append("| %s | %s | %s | %s | %s |" % (
            e.get("gate"), e.get("group"), e.get("verdict"), e.get("attribution", ""), ev))
    und = [e for e in report["entries"] if e.get("verdict") not in ("PASS", "RETRY", "ESCALATE")]
    if und:
        lines += ["", "## 判不了清单（%d 条）" % len(und), ""]
        for e in und:
            lines.append("- **%s** %s：%s" % (e.get("gate"), e.get("name", ""),
                                              (e.get("evidence") or {}).get("reason", "未给原因")))
    if report.get("overrides"):
        lines += ["", "## override 留痕", ""]
        for o in report["overrides"]:
            lines.append("- %s：%s（%s，%s）" % (o.get("gate"), o.get("why"), o.get("who"), o.get("at")))
    return "\n".join(lines) + "\n"


def _ev_summary(ev: dict, limit=110) -> str:
    parts = []
    for k, v in ev.items():
        if k in ("reason",):
            continue
        parts.append("%s=%s" % (k, v))
    s = "; ".join(parts) or ("原因：" + str(ev.get("reason", "")))
    return s if len(s) <= limit else s[: limit - 1] + "…"


def repair_list(report: dict) -> list:
    """返修单：只收非 PASS 的，按归因分组（§旧 06：按归因分派，不按红数排队）。"""
    out = []
    for e in report["entries"]:
        v = e.get("verdict")
        if v == "PASS":
            continue
        out.append({
            "gate": e.get("gate"), "verdict": v, "attribution": e.get("attribution", ""),
            "reason": (e.get("evidence") or {}).get("reason", ""),
            "look_at": _look_at(e.get("gate", "")),
        })
    order = {"structure": 0, "layout": 1, "asset": 2, "param": 3}
    out.sort(key=lambda x: (order.get(x["attribution"], 9), str(x["gate"])))
    return out


_LOOK = {
    "C1": "每格 desc 里的方位词与 bbox 是否对得上",
    "C2": "有没有同一角色在格描述与人物项各写一遍",
    "C3": "格间距 / 气泡尺寸 / 是否越界（改坐标，不必重画）",
    "C4": "read_direction 与 panels 数组顺序",
    "C5": "每个元素是否只挂一个 panel+slot",
    "C6": "台词字数与该格面积",
    "C7": "格号是否连续、读序是否要推断",
    "C8": "字号下限与气泡对比度",
    "C9": "与上一话签名差在哪一项",
    "C10": "模板槽位是否漏填或多填",
    "C11": "每格 z 是否单调、有无跨格争同层",
    "C12": "render 五字段是否齐",
    "C13": "每页是否至少一个 master",
    "C14": "强调元素面积占比",
    "C15": "相邻格并置意义（人复核）",
    "U6": "文本框容量 vs 字数",
    "U7": "字体是否命中或已记替代链",
    "U8": "asset_source 与 license_class",
}


def _look_at(gate: str) -> str:
    return _LOOK.get(gate, "看该门的 evidence 与判据原文")


def build_deliver(project_name: str, kind: str, reports: list, mode: str, extra=None) -> str:
    """交付清单：三数必须在最显眼处（应跑 / 实跑 / 未判定）。"""
    exp = sum(r["counts"]["expected"] for r in reports)
    ran = sum(r["counts"]["ran"] for r in reports)
    und = sum(r["counts"]["undetermined"] for r in reports)
    retry = sum(r["counts"]["retry"] for r in reports)
    esc = sum(r["counts"]["escalate"] for r in reports)
    lines = [
        "# 交付清单 · %s（%s）" % (project_name, kind),
        "",
        "## 门禁三数",
        "",
        "| 项 | 值 |",
        "|---|---|",
        "| 应跑 | **%d** |" % exp,
        "| 实跑 | **%d** |" % ran,
        "| 未判定 | **%d** |" % und,
        "| RETRY | %d |" % retry,
        "| ESCALATE | %d |" % esc,
        "",
    ]
    if und:
        lines.append("> 有 %d 门判不了（见各页门表「判不了清单」）。**未判定不是通过**，交付时须说明原因。" % und)
        lines.append("")
    lines += [
        "## 生产条件",
        "",
        "- mode: `%s`" % mode,
        "- ai_generated: true（发布方按平台要求标注）",
        "- criteria_digest: `%s`" % (reports[0]["criteria_digest"] if reports else criteria_digest()),
        "",
    ]
    if extra:
        lines += ["## 说明", ""] + ["- " + x for x in extra] + [""]
    lines += ["## 各页", "", "| 页 | 应跑 | 实跑 | 未判定 | 门表 |", "|---|---|---|---|---|"]
    for r in reports:
        c = r["counts"]
        lines.append("| %s | %d | %d | %d | gates/gate-%s.json |" % (r["page"], c["expected"], c["ran"], c["undetermined"], r["page"]))
    return "\n".join(lines) + "\n"
