# -*- coding: utf-8 -*-
"""任务包生成（text-only 档，P7）。

红线（计划书 §3.1 / §硬约束 4）：**没出图就不许写「已生成」**。
没有执行器时这里产出 `jobs/*.jsonl`，每条 `state=queued_text`，退出码 0。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from huijuan.core.digest import text_sha256


def job_id(page_id: str, panel: int, prompt_sha: str) -> str:
    """幂等键：同一页同一格同一提示词 → 同一个 job_id（重跑不重复入队）。"""
    raw = "%s|%s|%s" % (page_id, panel, prompt_sha)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def make_jobs(page: dict, prompt: dict, model_hint: str = "") -> list:
    by_panel = {p.get("panel"): p for p in prompt.get("panels") or []}
    jobs = []
    for pn in page.get("panels") or []:
        pr = by_panel.get(pn.get("panel")) or {}
        text = pr.get("prompt_en") or ""
        sha = text_sha256(text)
        jobs.append({
            "schema": "huijuan.job/1",
            "job_id": job_id(str(page.get("page_id")), int(pn.get("panel") or 0), sha),
            "page": str(page.get("page_id")),
            "panel": int(pn.get("panel") or 0),
            "prompt_sha": sha,
            "prompt": text,
            "size": (page.get("render") or {}).get("size") or "",
            "model_hint": model_hint or (page.get("render") or {}).get("model_id") or "",
            "state": "queued_text",
            "attempts": 0,
        })
    return jobs


def write_jobs(project_dir, jobs: list) -> Path:
    d = Path(project_dir) / "jobs"
    d.mkdir(parents=True, exist_ok=True)
    page = jobs[0]["page"] if jobs else "page"
    p = d / ("%s.jsonl" % page)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        for j in jobs:
            f.write(json.dumps(j, ensure_ascii=False) + "\n")
    return p


def read_jobs(path) -> list:
    out = []
    p = Path(path)
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


if __name__ == "__main__":
    print("task_pack：请用 huijuan render 命令调用（无执行器时产任务包）")
