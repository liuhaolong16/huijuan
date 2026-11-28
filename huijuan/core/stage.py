# -*- coding: utf-8 -*-
"""阶段机 P0–P9：当前阶段推断、合法下一步、非法越级拦截。

原则（计划书 §5.4）：越级就是把最贵的错放到出图之后才发现。
判定依据**产物存在性优先于状态文件**（§5.8）——run.json 说"做完了"但产物不在，一律回退。
"""
from __future__ import annotations

from pathlib import Path

from .env import read_json

STAGES = ["P0", "P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9"]

STAGE_NAME = {
    "P0": "立项", "P1": "规格", "P2": "拆格/分栏", "P3": "版式", "P4": "提示词",
    "P5": "编译", "P6": "门禁", "P7": "出图", "P8": "导出", "P9": "交付",
}

# 每个阶段"进入它需要具备的产物"（相对项目根，None = 无要求）
STAGE_ARTIFACTS = {
    "P0": ["project.json"],
    "P1": ["spec.json"],
    "P2": ["breakdown.json"],
    "P3": ["pages"],           # 目录内有 pNNN.json
    "P4": ["pages/prompt"],    # pNNN.prompt.json
    "P5": ["pages/compiled"],  # pNNN.compiled.json
    "P6": ["gates"],           # gate-pNNN.json
    "P7": ["pages/image_or_jobs"],
    "P8": ["dist"],
    "P9": ["deliver.md"],
}

ALLOWED = {
    "P0": ["P1"],
    "P1": ["P2", "P3"],        # P1→P3：illust 可直跳版式
    "P2": ["P3"],
    "P3": ["P4"],
    "P4": ["P5"],
    "P5": ["P6"],
    "P6": ["P7"],
    "P7": ["P8"],
    "P8": ["P9"],
    "P9": [],
}

# 明确非法（哪怕中间产物"看起来"存在）：把最容易被跳的关键几对写死并说明理由
FORBIDDEN = {
    ("P1", "P4"): "没拆格就写提示词（P2 被跳过）",
    ("P2", "P7"): "没版式就出图（P3–P6 被跳过）",
    ("P1", "P6"): "没拆格/版式就跑门禁（门要判的东西还不存在）",
    ("P0", "P3"): "没规格书就排版（画幅与读序未定）",
    ("P6", "P8"): "门禁未过就导出交付",
}


def _has_pages(project: Path, suffix: str) -> bool:
    d = project / "pages"
    return d.is_dir() and any(p.name.endswith(suffix) for p in d.iterdir() if p.is_file())


def stage_evidence(project) -> dict:
    """按产物存在性给出每个阶段的证据（True/False）。"""
    project = Path(project)
    return {
        "P0": (project / "project.json").exists(),
        "P1": (project / "spec.json").exists(),
        "P2": (project / "breakdown.json").exists(),
        "P3": _has_pages(project, ".json") and not _only_prompt(project),
        "P4": _has_pages(project, ".prompt.json"),
        "P5": _has_pages(project, ".compiled.json"),
        "P6": (project / "gates").is_dir() and any((project / "gates").glob("gate-*.json")),
        "P7": _has_pages(project, ".png") or ((project / "jobs").is_dir() and any((project / "jobs").glob("*.jsonl"))),
        "P8": (project / "dist").is_dir() and any((project / "dist").iterdir()) if (project / "dist").is_dir() else False,
        "P9": (project / "deliver.md").exists(),
    }


def _only_prompt(project: Path) -> bool:
    d = project / "pages"
    if not d.is_dir():
        return True
    plain = [p for p in d.iterdir() if p.suffix == ".json" and not p.name.endswith(".prompt.json")
             and not p.name.endswith(".compiled.json")]
    return not plain


def current_stage(project) -> str:
    ev = stage_evidence(project)
    cur = "P0"
    for st in STAGES:
        if ev.get(st):
            cur = st
        else:
            break
    return cur


def next_stage(project) -> dict:
    """当前阶段 + 合法下一步 + 阻塞原因（人读）。"""
    project = Path(project)
    ev = stage_evidence(project)
    cur = current_stage(project)
    pj = read_json(project / "project.json") or {}
    kind = pj.get("kind", "comic")
    allowed = list(ALLOWED.get(cur, []))

    if cur == "P1" and kind in ("illust",):
        allowed = ["P3"]                       # illust 直跳
    if cur == "P6":
        blocked = _gate_blocked(project)
        if blocked:
            allowed = []                        # 门禁有红 → 不许进 P7
            return {"stage": cur, "stage_name": STAGE_NAME[cur], "allowed_next": [],
                    "blocked_reason": blocked, "evidence": ev}
    if cur == "P7" and not ev["P7"]:
        return {"stage": cur, "stage_name": STAGE_NAME[cur], "allowed_next": [],
                "blocked_reason": "P7 声称出图但没有产物（不许写「已生成」）", "evidence": ev}
    if cur == "P9" and not ev["P9"]:
        allowed = []
    return {"stage": cur, "stage_name": STAGE_NAME[cur], "allowed_next": allowed,
            "blocked_reason": "" if allowed or cur == "P9" else "缺该阶段产物", "evidence": ev}


def _gate_blocked(project: Path) -> str:
    """读全部门表：有 RETRY / ESCALATE 即不许进 P7。"""
    gates_dir = project / "gates"
    if not gates_dir.is_dir():
        return "没有门表：先跑 gate"
    bad = []
    for p in sorted(gates_dir.glob("gate-*.json")):
        rep = read_json(p) or {}
        for e in rep.get("entries", []):
            if e.get("verdict") in ("RETRY", "ESCALATE"):
                bad.append("%s:%s=%s" % (p.stem, e.get("gate"), e.get("verdict")))
    return ("门禁未过：" + ",".join(bad[:6])) if bad else ""


def check_transition(cur: str, nxt: str, kind: str = "comic") -> dict:
    """非法越级判定。返回 {ok, reason}。"""
    if (cur, nxt) in FORBIDDEN:
        return {"ok": False, "reason": FORBIDDEN[(cur, nxt)]}
    if cur not in STAGES or nxt not in STAGES:
        return {"ok": False, "reason": "未知阶段 %s→%s" % (cur, nxt)}
    if nxt < cur:
        return {"ok": True, "reason": "回退重做（允许，但要重跑下游）"}
    allowed = ALLOWED.get(cur, [])
    if cur == "P1" and kind == "illust":
        allowed = ["P3"]
    if nxt not in allowed:
        return {"ok": False, "reason": "%s→%s 非法；%s 之后只能到 %s" % (cur, nxt, cur, allowed or "（终点）")}
    return {"ok": True, "reason": ""}
