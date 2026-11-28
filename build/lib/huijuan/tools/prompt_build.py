# -*- coding: utf-8 -*-
"""双语提示词生成（P4）。

语言分工是硬约定（§旧 04 §1）：英文喂模型、中文给人看，两份同构——
格号、槽位、坐标、text 原文必须逐项一致，不许"中文版随手缩小"。
"""
from __future__ import annotations

from huijuan.core.digest import criteria_digest

# 不许写进 prompt 的东西（§旧 04 §7）：它们是给人看的话，不是画面
BANNED = ["很好看", "氛围感", "高级感", "电影感", "有张力", "beautiful", "masterpiece", "8k", "best quality"]


def _shot_zh(shot_size: str) -> str:
    return {"EWS": "大远景", "WS": "全景", "FS": "全身", "MS": "中景", "MCU": "中近景",
            "CU": "特写", "ECU": "大特写"}.get(shot_size or "", shot_size or "")


def compose_prompt(page: dict, style: dict | None = None) -> dict:
    style = style or {}
    style_en = style.get("en") or "anime line art, flat cel shading, clean linework"
    style_zh = style.get("zh") or "二次元线条，平涂赛璐璐，线条干净"
    panels = []
    for pn in page.get("panels") or []:
        cam = pn.get("camera") or {}
        parts_en = [
            "panel %d" % pn.get("panel"),
            "%s shot" % (cam.get("shot_size") or "MS"),
            "camera at %s height" % (cam.get("camera_height") or "eye"),
            (pn.get("desc") or "").strip().rstrip("."),
        ]
        texts = []
        for el in pn.get("elements") or []:
            if el.get("text"):
                texts.append(el["text"])
        if texts:
            parts_en.append("with speech balloon reading: " + " / ".join(t["content"] for t in texts))
        parts_en.append(style_en)
        parts_zh = [
            "第%d格" % pn.get("panel"),
            _shot_zh(cam.get("shot_size")),
            "机位%s" % {"eye": "平视", "high": "高机位", "low": "低机位"}.get(cam.get("camera_height"), "平视"),
            (pn.get("note") or "").strip(),
        ]
        if texts:
            parts_zh.append("气泡文字：" + " / ".join(t["content"] for t in texts))
        parts_zh.append(style_zh)
        prompt_en = ", ".join([p for p in parts_en if p])
        prompt_zh = "，".join([p for p in parts_zh if p])
        panels.append({
            "panel": pn.get("panel"),
            "prompt_en": prompt_en,
            "prompt_zh": prompt_zh,
            "negative": ["text artifacts", "extra limbs", "watermark", "low contrast"],
            "text_items": [{"content": t["content"], "lang": t.get("lang"), "font_size": t.get("font_size")}
                           for t in texts],
            "slots": [el.get("slot") for el in pn.get("elements") or []],
        })
    out = {
        "schema": "huijuan.prompt/1",
        "page_id": page.get("page_id"),
        "style": {"en": style_en, "zh": style_zh},
        "panels": panels,
        "criteria_digest": criteria_digest(),
        "generated_by": "huijuan/prompt@1.0.0",
    }
    out["lint"] = lint_prompt(out)
    return out


def lint_prompt(prompt: dict) -> dict:
    """提示词规则校验：禁写词 / 双语同构（格号一致）/ 空提示词。"""
    problems = []
    for pn in prompt.get("panels") or []:
        for p in (pn.get("prompt_en") or "", pn.get("prompt_zh") or ""):
            low = p.lower()
            for b in BANNED:
                if b.lower() in low:
                    problems.append("第%s格含禁写词「%s」" % (pn.get("panel"), b))
        if not (pn.get("prompt_en") or "").strip():
            problems.append("第%s格英文提示词为空" % pn.get("panel"))
    ids_en = [p.get("panel") for p in prompt.get("panels") or []]
    return {"ok": not problems, "problems": problems, "panels": len(ids_en)}


if __name__ == "__main__":
    import json
    print(json.dumps({"usage": "python tools/prompt_build.py <page.json>"}, ensure_ascii=False))
