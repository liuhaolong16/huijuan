# -*- coding: utf-8 -*-
"""版式装配与编译（P3 / P5）。

装配：拆格表 + 模板 → `pages/pNNN.json`（绝对像素 xyxy，落盘真值）。
编译：绝对像素 → 中心化 yxyx（只作输出态，送模型用）。

坐标只允许单向（§旧 03 §2）：归一化 → 绝对像素 → 编译产物。反向换算会累积取整误差。
"""
from __future__ import annotations

Z = {"F": 0, "BG": 1, "S": 3, "TL": 4, "L": 5, "C": 6}


def _area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def _tpl_panel(tpl, panel_no):
    for p in tpl.get("panels") or []:
        if p.get("id") == "P%s" % panel_no:
            return p
    return None


def _slot_box(tpl_panel, slot_id):
    for s in tpl_panel.get("slots") or []:
        if s.get("id") == slot_id:
            return list(s.get("box"))
    return None


def build_page(breakdown: dict, template: dict, project: dict, page_no: int = 1,
               page_id: str | None = None, seed: int | None = None) -> dict:
    """按拆格表把每格塞进模板槽位，产出合法的 page dict。"""
    canvas = {"width": int(project["size"]["width"]), "height": int(project["size"]["height"])}
    canvas_area = max(1, canvas["width"] * canvas["height"])
    panels = []
    for i, item in enumerate(breakdown.get("panels") or [], start=1):
        no = int(item.get("panel") or i)
        tpl_panel = _tpl_panel(template, no)
        if tpl_panel is None:
            raise ValueError("模板 %s 没有第 %d 格（P%d）" % (template.get("id"), no, no))
        box = list(tpl_panel["box"])
        role = item.get("role") or "master"
        elements = [
            {"slot": "F", "z": Z["F"], "type": "panel_frame", "bbox": box,
             "note": "第%d格边框" % no, "desc": "panel frame"},
            {"slot": "BG", "z": Z["BG"], "type": "background",
             "bbox": [box[0] + 4, box[1] + 4, box[2] - 4, box[3] - 4],
             "note": "背景：%s" % (item.get("note") or "")[:20],
             "desc": item.get("desc") or "workshop background",
             "asset_source": item.get("asset_source") or "self"},
        ]
        sbox = _slot_box(tpl_panel, "S")
        if sbox:
            elements.append({"slot": "S", "z": Z["S"], "type": "character", "bbox": sbox,
                             "note": "主体：%s" % item.get("subject_note", "人物"),
                             "desc": item.get("subject_desc") or "main character",
                             "identity": item.get("identity") or "lead",
                             "asset_source": item.get("asset_source") or "self"})
        lines = item.get("dialogue") or []
        if lines:
            cbox = _slot_box(tpl_panel, "C")
            if cbox:
                text = lines[0]
                fs = item.get("font_size") or 30
                elements.append({
                    "slot": "C", "z": Z["C"], "type": "text", "bbox": cbox,
                    "note": "台词：%s" % text[:16],
                    "desc": "speech balloon",
                    "asset_source": item.get("asset_source") or "self",
                    "text": {"content": text, "lang": item.get("lang") or "zh", "font_size": fs},
                    "dialogue": {"speaker": item.get("speaker") or "lead", "content": text,
                                 "speech_rate": item.get("speech_rate") or "mid"},
                })
        cam_in = item.get("camera") or {}
        camera = {
            "shot_size": cam_in.get("shot_size") or item.get("shot_size") or "MS",
            "camera_height": cam_in.get("camera_height") or item.get("camera_height") or "eye",
            "shot_type": cam_in.get("shot_type") or item.get("shot_type") or "normal",
            "eyeline_y": cam_in.get("eyeline_y", item.get("eyeline_y")),
            "horizon_y": cam_in.get("horizon_y", item.get("horizon_y")),
            "motion_dir": cam_in.get("motion_dir", item.get("motion_dir", 0)),
            "surface_count": cam_in.get("surface_count", item.get("surface_count", 3)),
            "depth_layers": cam_in.get("depth_layers", item.get("depth_layers", 2)),
        }
        camera = {k: v for k, v in camera.items() if v is not None}
        panel = {
            "panel": no, "seq": int(item.get("panel") or i),
            "panel_id": "P-%03d" % no,
            "role": role,
            "beat_id": item.get("beat_id") or "B-%02d" % no,
            "essential": role == "master",
            "bbox": box,
            "area_ratio": round(_area(box) / canvas_area, 4),
            "note": item.get("note") or "第%d格" % no,
            "desc": item.get("desc") or "a panel",
            "camera": camera,
            "elements": elements,
        }
        if item.get("pair_intent"):
            panel["pair_intent"] = item["pair_intent"]
        if item.get("rhythm_point"):
            panel["rhythm_point"] = True
        panels.append(panel)

    page = {
        "page_id": page_id or "PG-%02d" % page_no,
        "episode_id": project.get("episode_id") or "EP-01",
        "canvas": canvas,
        "read_direction": project.get("read_direction") or "ltr",
        "coord_space": "abs",
        "bbox_format": "xyxy",
        "summary_caption": breakdown.get("summary_caption") or "a comic page",
        "panels": panels,
    }
    if project.get("render"):
        page["render"] = dict(project["render"])
        if seed is not None:
            page["render"]["seed"] = seed
    return page


# 单页物料：区域角色 → (槽位, 元素类型)
ROLE_SLOT = {
    "visual": ("BG", "background"),
    "title": ("C", "text"),
    "subtitle": ("C_2", "text"),
    "body": ("C_3", "text"),
    "body_2": ("C_4", "text"),
    "cta": ("C_5", "text"),
    "footer": ("C_6", "text"),
    "qr": ("QR", "object"),
    "logo": ("S_2", "object"),
}
TEXT_ROLES = {"title", "subtitle", "body", "body_2", "cta", "footer"}


def _inset(box, ratio=0.06):
    w, h = box[2] - box[0], box[3] - box[1]
    dx, dy = int(w * ratio), int(h * ratio)
    return [box[0] + dx, box[1] + dy, box[2] - dx, box[3] - dy]


def build_single_page(breakdown: dict, template: dict, project: dict, page_no: int = 1,
                      page_id: str | None = None) -> dict:
    """插图/海报/传单：按模板 regions 把「主视觉 + 文字条目 + 二维码」装成一张满版页。

    与漫画的区别：只有一个格（满版，允许出血到负坐标），没有读序与镜头序列。
    """
    w = int(project["size"]["width"])
    h = int(project["size"]["height"])
    bpx = int(template.get("bleed_px") or 0)
    box_full = [-bpx, -bpx, w + bpx, h + bpx] if bpx else [0, 0, w, h]

    visual = breakdown.get("visual") or {}
    items = {}
    for it in breakdown.get("items") or []:
        role = str(it.get("role") or "").strip().lower()
        if not role:
            continue
        items.setdefault(role, []).append(it)

    elements = []
    for reg in template.get("regions") or []:
        role = reg.get("role")
        slot, etype = ROLE_SLOT.get(role, (None, None))
        if not slot:
            continue
        box = list(reg["box"])
        if role == "visual":
            elements.append({"slot": "BG", "z": int(reg.get("z") or 1), "type": "background",
                             "bbox": box,
                             "note": "主视觉：%s" % (breakdown.get("summary_caption") or "")[:20],
                             "desc": visual.get("desc") or "main visual",
                             "asset_source": visual.get("asset_source") or "self"})
            if visual.get("subject_desc"):
                elements.append({"slot": "S", "z": int(reg.get("z") or 1) + 2, "type": "character",
                                 "bbox": _inset(box), "note": "主体",
                                 "desc": visual["subject_desc"],
                                 "identity": visual.get("identity") or "subject",
                                 "asset_source": visual.get("asset_source") or "self"})
            continue
        if role == "qr":
            qr = breakdown.get("qr") or {}
            if not qr:
                continue
            elements.append({"slot": slot, "z": int(reg.get("z") or 11), "type": etype, "bbox": box,
                             "note": "二维码（静区 %s 模块）" % qr.get("quiet_zone_modules"),
                             "desc": "qr code with quiet zone",
                             "asset_source": "self", "qr": dict(qr)})
            continue
        got = items.get(role) or []
        if not got:
            continue
        text = "\n".join(str(x.get("text") or "") for x in got)
        fs = int(got[0].get("size_px") or (reg.get("capacity") or {}).get("font_px") or 28)
        elements.append({"slot": slot, "z": int(reg.get("z") or 6), "type": etype, "bbox": box,
                         "note": "%s：%s" % (role, text.replace("\n", " / ")[:18]),
                         "desc": "text block: %s" % role,
                         "asset_source": "self",
                         "text": {"content": text, "lang": "zh", "font_size": fs}})

    elements.sort(key=lambda e: (e["z"], e["slot"]))
    panel = {
        "panel": 1, "seq": 1, "panel_id": "P-001", "role": "master",
        "beat_id": "B-01", "essential": True, "bbox": box_full,
        "bleed": bool(bpx),
        "area_ratio": 1.0,
        "note": breakdown.get("summary_caption") or "单页物料",
        "desc": visual.get("desc") or "single page artwork",
        "elements": elements,
    }
    page = {
        "page_id": page_id or "PG-%02d" % page_no,
        "episode_id": project.get("episode_id") or "EP-01",
        "canvas": {"width": w, "height": h},
        "read_direction": "ltr",
        "coord_space": "abs", "bbox_format": "xyxy",
        "summary_caption": breakdown.get("summary_caption") or "single page",
        "panels": [panel],
    }
    if project.get("render"):
        page["render"] = dict(project["render"])
    return page


def compile_page(page: dict) -> dict:
    """绝对像素 → 中心化 yxyx（floor 左上 / ceil 右下）。只作输出态。"""
    w, h = int(page["canvas"]["width"]), int(page["canvas"]["height"])
    cx, cy = w / 2.0, h / 2.0
    out = {"page_id": page.get("page_id"), "canvas": {"width": w, "height": h},
           "coord_space": "abs_centralized", "bbox_format": "yxyx", "boxes": []}
    for pn in page.get("panels") or []:
        for el in pn.get("elements") or []:
            x1, y1, x2, y2 = [int(v) for v in el["bbox"]]
            box = [int(round(y1 - cy)), int(round(x1 - cx)), int(round(y2 - cy)), int(round(x2 - cx))]
            out["boxes"].append({"panel": pn.get("panel"), "slot": el.get("slot"),
                                "type": el.get("type"), "bbox": box})
    return out


if __name__ == "__main__":
    import json
    import sys
    print("layout_compile：请用 huijuan layout 命令调用（需要 project.json + 模板）")
    if len(sys.argv) > 1:
        page = json.load(open(sys.argv[1], encoding="utf-8"))
        print(json.dumps(compile_page(page), ensure_ascii=False)[:400])
