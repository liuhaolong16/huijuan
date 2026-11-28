# -*- coding: utf-8 -*-
"""绘卷 · 机器可读入口（9 个纯函数，供插件 / CI / 其他技能调用）。

**全部惰性导入**：本包被 `import core.digest` 触发时会先执行本文件，
如果这里在模块级 import 子模块（尤其 cli），就会和 tools/* 形成循环导入。
因此每个函数体内再 import —— 也符合「纯函数、无副作用」的要求。
"""
from __future__ import annotations

__version__ = "1.0.0"
__all__ = [
    "probe_env", "next_stage", "build_layout", "check_gates", "compose_prompt",
    "make_taskpack", "export_bundle", "criteria_digest", "lint_scorecard",
]


def probe_env(project: str = "", **kw) -> dict:
    """= doctor：环境探测与降档。"""
    from .env import probe_env as _f
    return _f(project or None, **kw)


def next_stage(project: str) -> dict:
    """当前阶段 + 合法下一步 + 阻塞原因。"""
    from .stage import next_stage as _f
    return _f(project)


def build_layout(breakdown: dict, tpl: dict, project: dict, **kw) -> dict:
    """拆格表 + 模板 → page dict（绝对像素 xyxy）。"""
    from huijuan.tools.layout_compile import build_page
    return build_page(breakdown, tpl, project, **kw)


def check_gates(page: dict, kind: str, layer: str = "all", ctx: dict | None = None) -> dict:
    """跑门禁，返回门表。"""
    from .gates import run_gates
    return run_gates(page, kind, ctx or {}, layer=layer)


def compose_prompt(page: dict, style: dict | None = None) -> dict:
    """双语提示词。"""
    from huijuan.tools.prompt_build import compose_prompt as _f
    return _f(page, style)


def make_taskpack(page: dict, prompt: dict, model_hint: str = "") -> dict:
    """text-only 任务包（job 列表 + 幂等键）。"""
    from huijuan.tools.task_pack import make_jobs
    jobs = make_jobs(page, prompt, model_hint)
    return {"ok": True, "state": "queued_text", "jobs": jobs, "count": len(jobs)}


def export_bundle(project: str, fmt: str = "html") -> dict:
    """导出。M1–M3 只支持 html。"""
    from .cli import EXIT, cmd_export
    from types import SimpleNamespace
    ns = SimpleNamespace(project=project, format=fmt, out=None, json=True)
    code = cmd_export(ns)
    payload = {"ok": code == EXIT["ok"], "format": fmt, "exit_code": code}
    if fmt != "html":
        payload["degraded"] = "png/pdf 需要 [print]/[image] 或外部工具（M5）"
    return payload


def criteria_digest() -> str:
    """判据锁。"""
    from .digest import criteria_digest as _f
    return _f()


def lint_scorecard(gate: dict) -> dict:
    """门表自评：三数自洽 / null 有原因 / override 留痕。"""
    from .gates import lint_scorecard as _f
    return _f(gate)
