# -*- coding: utf-8 -*-
"""门引擎：41 道门的实现、门组裁剪、判决合成。

三条硬纪律（计划书 §5.2 / §6.7）：
1. **阈值只在 `gates/*.json`**：本文件通过 `T()` 读，绝不内联数字。
2. `null` ≠ PASS：判不了就 null 并写 reason，由 report 单独计数。
3. 红警不可静默降级：override 在 CLI 层写入并留痕。

`ctx` 里放判定需要的外部材料：project / spec / template / baseline / fonts / artifacts。
"""
from __future__ import annotations

from pathlib import Path

from .digest import load_gates
from .env import read_json
from .report import build_gate_report

GATES = {g["gate"]: g for g in load_gates()}


# ───────────────────────────── 基础工具 ─────────────────────────────
def T(gate: str, key: str, default=None):
    """读某门的阈值项。缺键抛 KeyError —— 阈值必须显式定义，不许悄悄用默认值。"""
    th = GATES[gate]["threshold"]
    if key not in th:
        raise KeyError("判据 %s 缺阈值项 %s" % (gate, key))
    return th[key]


def _panels(page):
    return page.get("panels") or []


def _box(el_or_panel):
    b = el_or_panel.get("bbox")
    return [int(v) for v in b] if b else [0, 0, 0, 0]


def _area(b):
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def _inter(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    if x2 <= x1 or y2 <= y1:
        return None
    return [x1, y1, x2, y2]


def _inside(inner, outer):
    return inner[0] >= outer[0] and inner[1] >= outer[1] and inner[2] <= outer[2] and inner[3] <= outer[3]


def _canvas(page):
    c = page.get("canvas") or {}
    return int(c.get("width", 0)), int(c.get("height", 0))


def _elements(page):
    out = []
    for pn in _panels(page):
        for el in pn.get("elements") or []:
            out.append((pn, el))
    return out


def _judge(gate, ok, evidence, fail_verdict=None):
    """按 status_class 合成判决：frozen 越阈 → on_fail；provisional 越阈 → null。"""
    meta = GATES[gate]
    if ok:
        ev = dict(evidence)
        if meta["status_class"] == "provisional":
            ev.setdefault("calibration", "provisional")
        return "PASS", ev
    ev = dict(evidence)
    if meta["status_class"] == "provisional":
        ev.setdefault("reason", "超出暂定阈值；该门未标定，不判红（记录差值供标定）")
        ev.setdefault("calibration", "provisional")
        return "null", ev
    if meta["status_class"] == "uncalibrated":
        ev.setdefault("reason", "连续量未标定，只统计不判红")
        return "null", ev
    return (fail_verdict or meta["on_fail"]), ev


def _null(reason, **extra):
    ev = {"reason": reason}
    ev.update(extra)
    return "null", ev


# ───────────────────────────── U 组（8） ─────────────────────────────
def gate_U1(page, ctx):
    arts = ctx.get("artifacts") or []
    if not arts:
        return _null("没有可判产物（P6 阶段至少应有 page.json 与 prompt.json）")
    rows, total, ok = [], 0, True
    for a in arts:
        p = Path(a)
        if not p.exists():
            rows.append({"file": p.name, "exists": False})
            ok = False
            continue
        size = p.stat().st_size
        total += size
        decodable = True
        if p.suffix == ".json":
            decodable = read_json(p) is not None
        rows.append({"file": p.name, "exists": True, "bytes": size, "decode_ok": decodable})
        ok = ok and size > 0 and decodable
    basis = "image" if any(str(a).lower().endswith((".png", ".jpg", ".jpeg", ".webp")) for a in arts) else "declared"
    # N4：声称 done 却没有图像产物 —— 这就是「未出图却写已生成」，必须红
    render = page.get("render") or {}
    if render.get("state") == "done" and basis != "image":
        return GATES["U1"]["on_fail"], {"files": rows, "bytes": total, "decode_ok": ok,
                                        "basis": basis,
                                        "reason": "render.state=done 但没有任何图像产物（不许写「已生成」）"}
    v, ev = _judge("U1", ok, {"files": rows, "bytes": total, "decode_ok": ok, "basis": basis})
    return v, ev


def gate_U2(page, ctx):
    w, h = _canvas(page)
    pj = ctx.get("project") or {}
    dw, dh = int((pj.get("size") or {}).get("width", 0)), int((pj.get("size") or {}).get("height", 0))
    if not dw or not dh:
        return _null("project.json 未声明 size，无法比对")
    px_diff = max(abs(w - dw), abs(h - dh))
    ratio_diff = max(abs(w - dw) / dw, abs(h - dh) / dh)
    ok = px_diff <= T("U2", "px_tolerance") and ratio_diff <= T("U2", "ratio_tolerance")
    return _judge("U2", ok, {"declared": [dw, dh], "actual": [w, h],
                             "px_diff": px_diff, "ratio_diff": round(ratio_diff, 5)})


def gate_U3(page, ctx):
    w, h = _canvas(page)
    min_side = min(w, h)
    mode = "print" if ctx.get("kind") in ("poster", "flyer") else "screen"
    if mode == "screen":
        ok = min_side >= T("U3", "screen_min_side")
        return _judge("U3", ok, {"min_side": min_side, "mode": mode, "basis": "declared"})
    dpi = int((ctx.get("spec") or {}).get("dpi") or 0)
    if not dpi:
        return _null("print 产物需声明 dpi（spec.dpi），当前未声明")
    ok = dpi >= T("U3", "print_dpi_min")
    return _judge("U3", ok, {"dpi": dpi, "min_side": min_side, "mode": mode})


def gate_U4(page, ctx):
    cs = ((page.get("render") or {}).get("colorspace")
          or (ctx.get("project") or {}).get("colorspace")
          or (ctx.get("spec") or {}).get("colorspace"))
    mode = "print" if ctx.get("kind") in ("poster", "flyer") else "screen"
    if not cs:
        return _null("未声明色彩空间（render.colorspace / project.colorspace）")
    need = T("U4", "print" if mode == "print" else "screen")
    return _judge("U4", cs == need, {"colorspace": cs, "required": need, "basis": "declared"})


def gate_U5(page, ctx):
    alpha = (page.get("render") or {}).get("has_alpha")
    if alpha is None:
        alpha = (ctx.get("project") or {}).get("has_alpha")
    if alpha is None:
        return _null("未声明 has_alpha（render.has_alpha / project.has_alpha）")
    want_no_alpha = T("U5", "white_bg_no_alpha")
    ok = (not alpha) if want_no_alpha else True
    return _judge("U5", ok, {"has_alpha": bool(alpha), "basis": "declared",
                             "background": (ctx.get("project") or {}).get("colorspace", "sRGB")})


def gate_U6(page, ctx):
    from huijuan.tools.capacity import estimate_overflow
    rows, worst = [], 0.0
    for pn, el in _elements(page):
        items = []
        if el.get("text"):
            t = el["text"]
            items.append({"content": t.get("content", ""), "font_size": t.get("font_size", 0), "box": _box(el)})
        if el.get("dialogue"):
            d = el["dialogue"]
            fs = (el.get("text") or {}).get("font_size") or 28
            items.append({"content": d.get("content", ""), "font_size": fs, "box": _box(el)})
        for it in items:
            r = estimate_overflow(it["content"], it["font_size"], it["box"])
            rows.append(dict(r, panel=pn.get("panel"), slot=el.get("slot")))
            worst = max(worst, r["overflow_ratio"])
    if not rows:
        return "PASS", {"items": 0, "overflow_ratio": 0.0, "note": "本页无文字项"}
    ok = worst <= T("U6", "overflow_ratio_max")
    return _judge("U6", ok, {"items": rows, "worst_overflow": round(worst, 4),
                             "est_width": rows[0].get("est_width"), "box_width": rows[0].get("box_width")})


def gate_U7(page, ctx):
    fonts = ctx.get("fonts") or {}
    missing = list(fonts.get("missing") or [])
    sub = (ctx.get("project") or {}).get("font_substitution")
    subtitle = "已记录替代链" if sub else ""
    ok = (not missing) or bool(sub)
    ev = {"declared": (ctx.get("project") or {}).get("fonts") or [],
          "found": fonts.get("found") or [],
          "substitution": sub or [],
          "embedded": None,
          "note": subtitle}
    if missing and not sub:
        ev["reason"] = "缺字体且未记录替代链：%s" % ",".join(missing)
        return GATES["U7"]["on_fail"], ev
    return "PASS", ev


def gate_U8(page, ctx):
    commercial = bool((ctx.get("project") or {}).get("commercial") or (ctx.get("spec") or {}).get("commercial"))
    rows, bad, lic_bad = [], [], []
    for pn, el in _elements(page):
        # 格框 F 是几何结构，不是素材 —— 判它缺 asset_source 是误判（本轮实测）
        if el.get("type") == "panel_frame" or el.get("slot") == "F":
            continue
        src = el.get("asset_source")
        rows.append({"slot": el.get("slot"), "panel": pn.get("panel"), "asset_source": src})
        if not src:
            bad.append("%s/%s" % (pn.get("panel"), el.get("slot")))
    lic = ((page.get("render") or {}).get("license_class")
           or (ctx.get("project") or {}).get("license_class"))
    forbidden = T("U8", "commercial_forbidden")
    if commercial and lic in forbidden:
        lic_bad.append(lic)
    ev = {"asset_source": rows, "license_class": lic, "commercial": commercial,
          "missing_source": bad[:10], "license_violation": lic_bad}
    if lic_bad:
        ev["reason"] = "E_LICENSE：%s 模型用于商业稿" % lic
        return "ESCALATE", ev
    if bad:
        ev["reason"] = "缺 asset_source 的元素：%s" % ",".join(bad[:6])
        return GATES["U8"]["on_fail"], ev
    return "PASS", ev


# ───────────────────────────── C 组（15） ─────────────────────────────
def gate_C1(page, ctx):
    words = {"LEFT": "L", "RIGHT": "R", "TOP": "T", "BOTTOM": "B", "ABOVE": "T", "BELOW": "B"}
    checked, mismatch = 0, []
    for pn, el in _elements(page):
        desc = (el.get("desc") or "").upper()
        dirs = [v for k, v in words.items() if k in desc]
        if not dirs:
            continue
        pb = _box(pn)
        b = _box(el)
        cx = (b[0] + b[2]) / 2.0
        cy = (b[1] + b[3]) / 2.0
        midx = (pb[0] + pb[2]) / 2.0
        midy = (pb[1] + pb[3]) / 2.0
        checked += 1
        for d in set(dirs):
            bad = (d == "L" and cx > midx) or (d == "R" and cx < midx) or \
                  (d == "T" and cy > midy) or (d == "B" and cy < midy)
            if bad:
                mismatch.append({"panel": pn.get("panel"), "slot": el.get("slot"), "says": d})
    return _judge("C1", not mismatch, {"checked": checked, "mismatch": len(mismatch), "detail": mismatch[:6]})


def gate_C2(page, ctx):
    """同格不得把同一角色写两遍（旧 G13 的绝对像素宽已废弃：跨画布不可迁移）。"""
    dup, widths = [], []
    for pn in _panels(page):
        chars = [e for e in pn.get("elements") or [] if e.get("type") == "character"]
        names = []
        for e in chars:
            ident = (e.get("identity") or "").strip()
            b = _box(e)
            widths.append(b[2] - b[0])
            if ident:
                names.append(ident)
        for n in set(names):
            if names.count(n) > 1:
                dup.append(n)
    ok = not dup
    ev = {"dup_subjects": sorted(set(dup)), "char_bbox_w": widths[:8]}
    if dup:
        ev["reason"] = "同格重复描述：%s" % ",".join(sorted(set(dup))[:4])
    return _judge("C2", ok, ev)


def gate_C3(page, ctx):
    """版面几何：格不重叠、纵向间距达标、气泡尺寸按**比例**判（不按绝对像素）。"""
    tpl = ctx.get("template") or {}
    gmin = T("C3", "gutter_min_px")
    wlo, whi = T("C3", "bubble_w_ratio")
    hlo, hhi = T("C3", "bubble_h_ratio")
    panels = _panels(page)
    overlaps, gaps = [], []
    for i in range(len(panels)):
        for j in range(i + 1, len(panels)):
            a, b = _box(panels[i]), _box(panels[j])
            if panels[i].get("bleed") or panels[j].get("bleed"):
                continue
            if _inter(a, b):
                overlaps.append([panels[i].get("panel"), panels[j].get("panel")])
    for i in range(len(panels) - 1):
        a, b = _box(panels[i]), _box(panels[i + 1])
        if abs(a[0] - b[0]) < 8 and abs(a[2] - b[2]) < 8:
            gaps.append(b[1] - a[3])
    gutter_min = min(gaps) if gaps else (tpl.get("gutter_px") or gmin)
    bubble_bad = []
    for pn, el in _elements(page):
        if el.get("type") != "text" or el.get("slot") not in ("C", "C_2", "C_3"):
            continue
        pb = _box(pn)
        ew, eh = max(1, pb[2] - pb[0]), max(1, pb[3] - pb[1])
        b = _box(el)
        rw, rh = (b[2] - b[0]) / ew, (b[3] - b[1]) / eh
        if not (wlo <= rw <= whi) or not (hlo <= rh <= hhi):
            bubble_bad.append({"panel": pn.get("panel"), "slot": el.get("slot"),
                               "w_ratio": round(rw, 3), "h_ratio": round(rh, 3)})
    ok = not overlaps and gutter_min >= gmin and not bubble_bad
    ev = {"gutter_min_px": gutter_min, "required": gmin, "overlaps": overlaps,
          "bubble_ratio": bubble_bad[:4], "over_by": max(0, gmin - gutter_min),
          "bubble_range": {"w": [wlo, whi], "h": [hlo, hhi]}}
    if overlaps:
        ev["reason"] = "格重叠：%s" % overlaps[:3]
    elif gutter_min < gmin:
        ev["reason"] = "格间距 %d < %d" % (gutter_min, gmin)
    elif bubble_bad:
        ev["reason"] = "气泡尺寸比例越界：%s" % bubble_bad[:2]
    return _judge("C3", ok, ev)


def gate_C4(page, ctx):
    rd = page.get("read_direction")
    if rd not in ("rtl", "ltr", "ttb"):
        return GATES["C4"]["on_fail"], {"reason": "read_direction 缺失或非法：%r" % rd, "read_direction": rd}
    seqs = [p.get("seq") for p in _panels(page)]
    inversions = sum(1 for i in range(len(seqs) - 1) if seqs[i] is not None and seqs[i + 1] is not None and seqs[i + 1] < seqs[i])
    ok = inversions <= T("C4", "inversions_max")
    return _judge("C4", ok, {"read_direction": rd, "inversions": inversions, "seq": seqs})


def gate_C5(page, ctx):
    multi, missing = [], []
    seen = {}
    for pn in _panels(page):
        for el in pn.get("elements") or []:
            slot = el.get("slot")
            if not slot:
                missing.append(pn.get("panel"))
                continue
            key = slot
            seen.setdefault(key, []).append(pn.get("panel"))
    for slot, owners in seen.items():
        if len(owners) > 1 and "cross_panel" not in str(owners):
            # 同名槽在不同格里是合法的（F/S/C 每格各一份），只有同格重复才判红
            per_panel = {}
            for p in owners:
                per_panel[p] = per_panel.get(p, 0) + 1
            dup = [p for p, n in per_panel.items() if n > 1]
            if dup:
                multi.append({"slot": slot, "panels": dup})
    ok = not multi and not missing
    return _judge("C5", ok, {"elements": len(_elements(page)), "multi_owner": multi[:6], "missing": missing[:6]})


def gate_C6(page, ctx):
    """文字容量（计划书 §6.3 口径：溢出率 = 0）。装载率只作附加证据。

    旧包 G17 用"装载率 ≤12%（暂定）"，那是**暂定上限**；计划书把 C6 定为
    「气泡/旁白容量 vs 字数，溢出率 = 0」，与 U6 分工：C6 判气泡内文字、U6 判通用文本。
    """
    from huijuan.tools.capacity import estimate_overflow, load_ratio
    lim = T("C6", "overflow_ratio_max")
    lr_lim = T("C6", "load_ratio_max")
    worst_ov, worst_lr, panel_ov, panel_lr = 0.0, 0.0, None, None
    for pn in _panels(page):
        chars, fss = 0, []
        for el in pn.get("elements") or []:
            content = (el.get("text") or {}).get("content") or (el.get("dialogue") or {}).get("content")
            if not content:
                continue
            fs = (el.get("text") or {}).get("font_size") or 28
            r = estimate_overflow(content, fs, _box(el))
            if r["overflow_ratio"] > worst_ov:
                worst_ov, panel_ov = r["overflow_ratio"], pn.get("panel")
            chars += len(content)
            fss.append(fs)
        if chars:
            lr = load_ratio(chars, max(fss or [28]), _box(pn))
            if lr > worst_lr:
                worst_lr, panel_lr = lr, pn.get("panel")
    ok = worst_ov <= lim and worst_lr <= lr_lim
    ev = {"panel": panel_ov or panel_lr, "overflow_ratio": round(worst_ov, 4),
          "load_ratio": round(worst_lr, 4), "load_panel": panel_lr,
          "limit": lim, "load_limit": lr_lim}
    if worst_ov > lim:
        ev["reason"] = "第 %s 格气泡文字溢出（溢出率 %.2f > %.2f）" % (panel_ov, worst_ov, lim)
    elif worst_lr > lr_lim:
        ev["reason"] = "第 %s 格装载率 %.3f > %.3f" % (panel_lr, worst_lr, lr_lim)
    return _judge("C6", ok, ev)


def gate_C7(page, ctx):
    nums = [p.get("panel") for p in _panels(page)]
    expected = list(range(1, len(nums) + 1))
    ambiguous = []
    if sorted(n for n in nums if isinstance(n, int)) != expected:
        ambiguous.append({"panels": nums, "why": "格号不连续或重复"})
    return _judge("C7", not ambiguous, {"panels": nums, "ambiguous": len(ambiguous), "detail": ambiguous[:2]})


def gate_C8(page, ctx):
    w, _h = _canvas(page)
    scale = (w / 1080.0) if w else 1.0
    fs_min = T("C8", "font_size_min_px_1080") * scale
    clipped, small, contrast_rows = [], [], []
    for pn, el in _elements(page):
        txt = (el.get("text") or {}).get("content")
        if not txt:
            continue
        fs = (el.get("text") or {}).get("font_size") or 0
        if fs < fs_min:
            small.append({"panel": pn.get("panel"), "slot": el.get("slot"), "font_size": fs})
        if not _inside(_box(el), _box(pn)):
            clipped.append({"panel": pn.get("panel"), "slot": el.get("slot")})
        contrast_rows.append({"panel": pn.get("panel"), "slot": el.get("slot"),
                              "contrast": (el.get("text") or {}).get("contrast")})
    declared = [c["contrast"] for c in contrast_rows if c["contrast"] is not None]
    worst_contrast = min(declared) if declared else None
    contrast_ok = True if worst_contrast is None else worst_contrast >= T("C8", "contrast_min")
    ok = not small and not clipped and contrast_ok
    ev = {"min_font_px": round(fs_min, 1), "small": small[:4], "clipped": clipped[:4],
          "contrast": worst_contrast if worst_contrast is not None else "not_declared"}
    if small:
        ev["reason"] = "字号 %s 低于下限 %.1f" % (small[:2], fs_min)
    elif clipped:
        ev["reason"] = "文字框越出该格：%s" % clipped[:2]
    elif not contrast_ok:
        ev["reason"] = "对比度 %.2f 低于 %.1f" % (worst_contrast, T("C8", "contrast_min"))
    return _judge("C8", ok, ev)


def gate_C9(page, ctx):
    base = ctx.get("baseline")
    if not base:
        return _null("没有上一话基线（project.baseline），跨集漂移判不了")
    cur = ctx.get("signature") or {}
    prev = base.get("signature") or base
    keys = [k for k in set(list(cur.keys()) + list(prev.keys())) if k in ("panels", "gutter", "margin", "aspect", "density")]
    if not keys:
        return _null("签名缺可比字段（panels/gutter/margin/aspect/density）")
    diff = 0.0
    for k in keys:
        a, b = cur.get(k), prev.get(k)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and b:
            diff += abs(a - b) / max(abs(b), 1e-9)
    dist = diff / len(keys)
    ok = dist <= T("C9", "drift_max")
    return _judge("C9", ok, {"signature": cur, "baseline": prev, "distance": round(dist, 4),
                             "limit": T("C9", "drift_max")})


def gate_C10(page, ctx):
    tpl = ctx.get("template")
    if not tpl:
        return _null("没有模板，槽位闭集无从比对")
    missing, extra = [], []
    tpl_panels = {p.get("id"): {s.get("id") for s in p.get("slots") or []} for p in tpl.get("panels") or []}
    for pn in _panels(page):
        pid = "P%s" % pn.get("panel")
        want = tpl_panels.get(pid)
        if want is None:
            extra.append({"panel": pid, "why": "模板没有这个格"})
            continue
        used = {el.get("slot") for el in pn.get("elements") or []}
        for s in used:
            if s not in want:
                extra.append({"panel": pid, "slot": s})
        if "F" not in used:
            missing.append({"panel": pid, "slot": "F"})
    ok = not missing and not extra
    return _judge("C10", ok, {"template_slots": {k: sorted(v) for k, v in tpl_panels.items()},
                              "missing": missing[:6], "extra": extra[:6]})


def gate_C11(page, ctx):
    conflicts = []
    for pn in _panels(page):
        zs = []
        for el in pn.get("elements") or []:
            z = el.get("z")
            zs.append((el.get("slot"), z))
        known = [(s, z) for s, z in zs if z is not None]
        for i in range(len(known) - 1):
            if known[i][1] > known[i + 1][1]:
                conflicts.append({"panel": pn.get("panel"), "a": known[i], "b": known[i + 1]})
    ok = len(conflicts) <= T("C11", "conflicts_max")
    return _judge("C11", ok, {"panels": len(_panels(page)), "conflicts": conflicts[:6],
                              "conflicts_count": len(conflicts)})


def gate_C12(page, ctx):
    required = T("C12", "required")
    render = page.get("render") or {}
    missing = [k for k in required if render.get(k) in (None, "")]
    ok = len(missing) <= T("C12", "missing_max")
    ev = {"missing": missing, "render": render}
    if missing:
        ev["reason"] = "render 缺字段：%s" % ",".join(missing)
    return _judge("C12", ok, ev)


def gate_C13(page, ctx):
    masters = [p for p in _panels(page) if p.get("role") == "master"]
    w, h = _canvas(page)
    canvas_box = [0, 0, w, h]
    cropped = []
    for p in _panels(page):
        if p.get("bleed"):
            continue
        if not _inside(_box(p), canvas_box):
            cropped.append(p.get("panel"))
    ok = len(masters) >= T("C13", "master_min_per_page") and not cropped
    ev = {"master_count": len(masters), "cropped": cropped[:6]}
    if not masters:
        ev["reason"] = "本页没有 master 格"
    elif cropped:
        ev["reason"] = "格越出画布（非出血）：%s" % cropped[:4]
    return _judge("C13", ok, ev)


def gate_C14(page, ctx):
    need = T("C14", "emphasis_area_min")
    best = 0.0
    rows = []
    for pn in _panels(page):
        pa = _area(_box(pn)) or 1
        for el in pn.get("elements") or []:
            if el.get("type") in ("character", "object"):
                r = _area(_box(el)) / pa
                rows.append({"panel": pn.get("panel"), "slot": el.get("slot"), "ratio": round(r, 3)})
                best = max(best, r)
    ok = best >= need
    ev = {"emphasis_count": len(rows), "area_ratio": round(best, 3), "required": need}
    if not ok:
        ev["reason"] = "强调元素面积占比 %.3f < %.3f" % (best, need)
    return _judge("C14", ok, ev)


def gate_C15(page, ctx):
    pairs = [p for p in _panels(page) if p.get("pair_intent")]
    ok = len(pairs) >= T("C15", "pair_min")
    ev = {"pair_intent": [p.get("pair_intent") for p in pairs],
          "human_review": "sample" if pairs else "none"}
    if not ok:
        ev["reason"] = "相邻格并置意图未声明（需人复核）"
    return _judge("C15", ok, ev)


# ───────────────────────────── S 组（8） ─────────────────────────────
def _shots(page):
    return [(p.get("panel"), ((p.get("camera") or {}).get("shot_size"))) for p in _panels(page)]


def gate_S1(page, ctx):
    shots = [s for _p, s in _shots(page) if s]
    if len(shots) < 2:
        return _null("页内不足 2 格有景别，序列门不适用")
    order = ["EWS", "WS", "FS", "MS", "MCU", "CU", "ECU"]
    idx = [order.index(s) for s in shots if s in order]
    steps = [idx[i + 1] - idx[i] for i in range(len(idx) - 1)]
    run, max_run = 1, 1
    for i in range(len(shots) - 1):
        if shots[i] == shots[i + 1]:
            run += 1
            max_run = max(max_run, run)
        else:
            run = 1
    ok = max_run <= T("S1", "same_shot_run_max")
    ev = {"shots": shots, "steps": steps, "same_run": max_run}
    if not ok:
        ev["reason"] = "同景别连续 %d 格 > %d" % (max_run, T("S1", "same_shot_run_max"))
    return _judge("S1", ok, ev)


def _spread(page, key):
    vals = [(p.get("panel"), (p.get("camera") or {}).get(key)) for p in _panels(page)]
    vals = [(pid, v) for pid, v in vals if isinstance(v, (int, float))]
    if len(vals) < 2:
        return None, vals
    return max(v for _p, v in vals) - min(v for _p, v in vals), vals


def gate_S2(page, ctx):
    delta, vals = _spread(page, "eyeline_y")
    if delta is None:
        return _null("眼线数据不足（需 ≥2 格有 camera.eyeline_y）")
    h = _canvas(page)[1]
    ratio = delta / h if h else 1
    ok = ratio <= T("S2", "eyeline_delta_max_ratio")
    return _judge("S2", ok, {"eyeline_y": vals, "delta": round(delta, 2), "ratio": round(ratio, 4),
                             "limit": T("S2", "eyeline_delta_max_ratio")})


def gate_S3(page, ctx):
    delta, vals = _spread(page, "horizon_y")
    if delta is None:
        return _null("地平线数据不足（需 ≥2 格有 camera.horizon_y）")
    h = _canvas(page)[1]
    ratio = delta / h if h else 1
    ok = ratio <= T("S3", "horizon_delta_max_ratio")
    return _judge("S3", ok, {"horizon_y": vals, "delta": round(delta, 2), "ratio": round(ratio, 4),
                             "limit": T("S3", "horizon_delta_max_ratio")})


def gate_S4(page, ctx):
    lo, hi = T("S4", "focus_area")
    rows = []
    for pn in _panels(page):
        pa = _area(_box(pn)) or 1
        ratios = [_area(_box(el)) / pa for el in pn.get("elements") or []
                  if el.get("type") in ("character", "object")]
        if ratios:
            rows.append({"panel": pn.get("panel"), "focus_ratio": round(max(ratios), 3)})
    if not rows:
        return _null("没有可估计焦点的元素（character/object）")
    bad = [r for r in rows if not (lo <= r["focus_ratio"] <= hi)]
    ok = not bad
    ev = {"panels": rows, "out_of_range": bad}
    if bad:
        ev["reason"] = "焦点占比越界：%s（区间 %s–%s）" % (bad[:2], lo, hi)
    return _judge("S4", ok, ev)


def gate_S5(page, ctx):
    vals = [(p.get("panel"), (p.get("camera") or {}).get("motion_dir")) for p in _panels(page)]
    vals = [(pid, v) for pid, v in vals if isinstance(v, (int, float))]
    if len(vals) < 2:
        return _null("动势数据不足（需 ≥2 格有 camera.motion_dir）")
    limit = T("S5", "angle_max_deg")
    conflicts = []
    for i in range(len(vals) - 1):
        d = abs(vals[i + 1][1] - vals[i][1]) % 360
        d = min(d, 360 - d)
        if d > limit:
            conflicts.append({"panels": [vals[i][0], vals[i + 1][0]], "delta_deg": round(d, 1)})
    ok = len(conflicts) <= T("S5", "conflict_max")
    ev = {"motion_dirs": vals, "conflicts": conflicts[:4]}
    if not ok:
        ev["reason"] = "相邻格动势夹角超 %.0f°：%s" % (limit, conflicts[:2])
    return _judge("S5", ok, ev)


def gate_S6(page, ctx):
    breaks = []
    for pn in _panels(page):
        ab = (pn.get("camera") or {}).get("axis_break") or {}
        if ab.get("allowed") and not ab.get("reason"):
            breaks.append(pn.get("panel"))
    ok = len(breaks) <= T("S6", "axis_breaks_max")
    return _judge("S6", ok, {"shot_types": [(p.get("panel"), (p.get("camera") or {}).get("shot_type")) for p in _panels(page)],
                             "axis_breaks": breaks})


def gate_S7(page, ctx):
    rows, bad = [], []
    for pn in _panels(page):
        cam = pn.get("camera") or {}
        dl = cam.get("depth_layers")
        sc = cam.get("surface_count")
        rows.append({"panel": pn.get("panel"), "depth_layers": dl, "surface_count": sc})
        if dl is not None and dl < T("S7", "depth_layers_min"):
            bad.append({"panel": pn.get("panel"), "depth_layers": dl})
    if not rows or all(r["depth_layers"] is None for r in rows):
        return _null("没有 depth_layers 数据")
    ok = not bad
    ev = {"depth_layers": rows, "surface_count": rows[0].get("surface_count")}
    if bad:
        ev["reason"] = "前中后景层数不足 2：%s" % bad[:4]
    return _judge("S7", ok, ev)


_HEIGHT = {"low": -1.0, "eye": 0.0, "high": 1.0}


def gate_S8(page, ctx):
    vals = [(p.get("panel"), ((p.get("camera") or {}).get("camera_height"))) for p in _panels(page)]
    vals = [(pid, v) for pid, v in vals if v in _HEIGHT]
    if len(vals) < 2:
        return _null("机位高度数据不足（需 ≥2 格有 camera.camera_height）")
    nums = [_HEIGHT[v] for _p, v in vals]
    span = max(nums) - min(nums)
    ok = (span / 2.0) <= T("S8", "height_delta_max_ratio")
    dutch = [p.get("panel") for p in _panels(page) if (p.get("camera") or {}).get("shot_type") == "dutch"]
    if dutch:
        ok = False
    ev = {"camera_height": vals, "delta": span, "dutch_panels": dutch, "limit": T("S8", "height_delta_max_ratio")}
    if dutch:
        ev["reason"] = "出现荷兰角（%s），机位角度一致性需人工确认" % dutch[:3]
    elif not ok:
        ev["reason"] = "机位高度跨度 %.2f 超出上限" % span
    return _judge("S8", ok, ev)


# ───────────────────────────── P 组（10） ─────────────────────────────
def gate_P1(page, ctx):
    from huijuan.tools.bleed import bleed_ok
    pj = ctx.get("project") or {}
    dpi = int(pj.get("dpi") or 300)
    bleeds = []
    for pn in _panels(page):
        bleeds.append(bleed_ok(_box(pn), _canvas(page), pj.get("bleed_mm")))
    need = T("P1", "bleed_mm_min")
    # bleed_ok 给的是像素；判据是毫米 —— 必须换算，否则 12px 会被当成 12mm
    def px_to_mm(px):
        return round(px / dpi * 25.4, 2)
    worst_mm = min((px_to_mm(b["bleed_mm"]) for b in bleeds), default=0)
    edges_ok = all(b["all_edges"] for b in bleeds) if bleeds else False
    ok = worst_mm >= need and edges_ok
    ev = {"bleed_mm": worst_mm, "edges": [b["edges"] for b in bleeds][:4],
          "required": need, "dpi": dpi}
    if not ok:
        ev["reason"] = "出血 %smm < %smm 或四边不齐" % (worst_mm, need)
    return _judge("P1", ok, ev)


def gate_P2(page, ctx):
    from huijuan.tools.bleed import safe_violations
    pj = ctx.get("project") or {}
    safe = pj.get("safe_mm") or T("P2", "safe_mm_min")
    viol = []
    for pn, el in _elements(page):
        # 格框本身贴着格边，不是"内容贴边" —— 判它越安全区是误判
        if el.get("type") == "panel_frame" or el.get("slot") == "F":
            continue
        viol.extend(safe_violations(_box(el), _box(pn), safe, pj.get("dpi") or 300))
    ok = not viol
    ev = {"safe_mm": safe, "violations": viol[:6]}
    if viol:
        ev["reason"] = "文字/关键元素越安全区：%s" % viol[:3]
    return _judge("P2", ok, ev)


def gate_P3(page, ctx):
    h = (ctx.get("spec") or {}).get("hierarchy") or []
    if len(h) < 2:
        return _null("规格书层级不足 2 级")
    sizes = [x.get("size_px", 0) for x in h]
    ratios = [sizes[i] / max(sizes[i + 1], 1) for i in range(len(sizes) - 1)]
    ok = min(ratios) >= T("P3", "hierarchy_ratio_min")
    ev = {"sizes": sizes, "ratios": [round(r, 2) for r in ratios]}
    if not ok:
        ev["reason"] = "层级梯度 %.2f < %.2f" % (min(ratios), T("P3", "hierarchy_ratio_min"))
    return _judge("P3", ok, ev)


def gate_P4(page, ctx):
    from huijuan.tools.capacity import estimate_overflow
    h = (ctx.get("spec") or {}).get("hierarchy") or []
    if not h:
        return _null("规格书没有层级，主标题无从判")
    title = h[0]
    box_w = _canvas(page)[0] - 2 * int((ctx.get("project") or {}).get("margin_px") or 40)
    r = estimate_overflow(title.get("text") or "标题", title.get("size_px") or 48, [0, 0, box_w, 10 ** 6])
    lines = r["est_lines"]
    ok = lines <= T("P4", "title_lines_max")
    ev = {"lines": lines, "weight": title.get("weight", "bold")}
    if not ok:
        ev["reason"] = "主标题估计 %d 行 > %d" % (lines, T("P4", "title_lines_max"))
    return _judge("P4", ok, ev)


def gate_P5(page, ctx):
    items = (ctx.get("spec") or {}).get("items") or (ctx.get("breakdown") or {}).get("items") or []
    roles = " ".join(str(x.get("role", "")) for x in items).lower()
    has_cta = any(k in roles for k in ("cta", "contact", "qr", "联系", "二维码"))
    kind = ctx.get("kind")
    if kind == "poster" and not T("P5", "poster_when_declared"):
        return _null("poster 未声明要判 CTA")
    ok = has_cta or kind != "flyer"
    ev = {"cta": has_cta, "declared": kind == "flyer"}
    if not ok:
        ev["reason"] = "flyer 缺 CTA/联系方式条目"
    return _judge("P5", ok, ev)


def gate_P6(page, ctx):
    """二维码合规：静区模块数、边长（mm 与 px）、单模块像素（打印可扫性）。"""
    from huijuan.tools.qrcheck import check as qr_check, verdicts as qr_verdicts
    qrs = [(pn, el) for pn, el in _elements(page) if el.get("qr") or el.get("slot") == "QR"]
    if not qrs:
        return _null("本页没有二维码（物料未声明扫码入口）")
    dpi = int((ctx.get("spec") or {}).get("dpi")
              or (ctx.get("project") or {}).get("dpi") or 300)
    rows, problems = [], []
    for pn, el in qrs:
        geo = qr_check(el.get("qr") or {}, _box(el), dpi)
        bad = qr_verdicts(geo, T("P6", "quiet_zone_modules_min"),
                          T("P6", "side_mm_min"), T("P6", "side_px_min"))
        rows.append(dict(geo, panel=pn.get("panel")))
        problems.extend(bad)
    ok = not problems
    ev = {"quiet_zone": rows, "side_mm": [r["side_mm"] for r in rows],
          "module_px": [r["module_px"] for r in rows], "problems": problems[:4], "dpi": dpi}
    if problems:
        ev["reason"] = "；".join(problems[:3])
    return _judge("P6", ok, ev)


def gate_P7(page, ctx):
    h = (ctx.get("spec") or {}).get("hierarchy") or []
    if not h:
        return _null("规格书没有层级，字号无从判")
    mode = "print" if ctx.get("kind") in ("poster", "flyer") else "screen"
    dpi = int((ctx.get("spec") or {}).get("dpi") or (ctx.get("project") or {}).get("dpi") or 72)
    rows, bad = [], []
    for x in h:
        px = int(x.get("size_px") or 0)
        # 印刷判 pt（px → pt 要除 dpi），屏幕判 px —— 这两个单位混了就会全红/全绿
        val = round(px * 72.0 / dpi, 1) if mode == "print" else px
        need = T("P7", "print_body_pt_min") if mode == "print" else T("P7", "screen_px_min")
        rows.append({"role": x.get("role"), "level": x.get("level"), "value": val, "unit": "pt" if mode == "print" else "px"})
        if val < need and int(x.get("level", 1)) > 1:
            bad.append(rows[-1])
    ok = not bad
    ev = {"rows": rows, "mode": mode, "dpi": dpi, "required": T("P7", "print_body_pt_min") if mode == "print" else T("P7", "screen_px_min")}
    if bad:
        ev["reason"] = "正文字号低于下限：%s" % [(b["role"], b["value"], b["unit"]) for b in bad]
    return _judge("P7", ok, ev)


def gate_P8(page, ctx):
    pairs = (ctx.get("spec") or {}).get("contrast_pairs") or []
    if not pairs:
        return _null("未声明文字/背景色对，对比度判不了（工具已有，缺输入）")
    from huijuan.tools.contrast import ratio
    worst, rows = 999.0, []
    for p in pairs:
        r = ratio(p.get("fg"), p.get("bg"))
        need = T("P8", "contrast_large_min") if p.get("large") else T("P8", "contrast_body_min")
        rows.append({"role": p.get("role"), "ratio": round(r, 2), "required": need})
        if r < need:
            worst = min(worst, r)
    ok = worst == 999.0
    ev = {"pairs": rows, "worst": (round(worst, 2) if not ok else None),
          "required": T("P8", "contrast_body_min")}
    if not ok:
        ev["reason"] = "对比度不足：%s" % [r for r in rows if r["ratio"] < r["required"]][:3]
    return _judge("P8", ok, ev)


def gate_P9(page, ctx):
    cs = ((page.get("render") or {}).get("colorspace")
          or (ctx.get("project") or {}).get("colorspace")
          or (ctx.get("spec") or {}).get("colorspace"))
    if ctx.get("kind") not in ("poster", "flyer"):
        return _null("非印刷物料，色彩声明不适用")
    ok = cs == T("U4", "print")
    ev = {"colorspace": cs, "required": T("U4", "print"), "declared": bool(cs)}
    if not ok:
        ev["reason"] = "印刷稿色彩空间应为 %s，实际 %s" % (T("U4", "print"), cs)
    return _judge("P9", ok, ev)


def gate_P10(page, ctx):
    """信息密度：条目数 ≤ 上限；留白按**实际文字估算面积**算，不按文本框面积。

    按框算会把「一行字占满整条横幅」当成糊满，窄幅传单会恒红——那是判据量错对象。
    """
    from huijuan.tools.capacity import estimate_overflow
    items = (ctx.get("spec") or {}).get("items") or (ctx.get("breakdown") or {}).get("items") or []
    n = len(items)
    limit = T("P10", "flyer_items_max")
    w, h = _canvas(page)
    canvas_area = max(1, w * h)
    covered = 0.0
    for pn, el in _elements(page):
        if el.get("type") in ("panel_frame", "background") or el.get("slot") in ("F", "BG"):
            continue
        box = _box(el)
        clipped = _intersect_or_empty(box, [0, 0, w, h])
        if el.get("text"):
            t = el["text"]
            r = estimate_overflow(t.get("content") or "", t.get("font_size") or 24, box)
            est = (r["est_lines"] * t.get("font_size", 24) ** 2 * 1.2
                   * max(1, min(box[2] - box[0], r["est_width"])))
            covered += min(est, _area(box))
        else:
            covered += _area(clipped)
    whitespace = max(0.0, 1 - covered / canvas_area)
    ok = n <= limit and whitespace >= T("P10", "whitespace_min_ratio")
    ev = {"items": n, "whitespace_ratio": round(whitespace, 3), "limit": limit,
          "covered_ratio": round(covered / canvas_area, 3),
          "required_whitespace": T("P10", "whitespace_min_ratio")}
    if not ok:
        ev["reason"] = ("条目 %d>%d " % (n, limit) if n > limit else "") + \
                       ("留白 %.2f<%.2f" % (whitespace, T("P10", "whitespace_min_ratio")) if whitespace < T("P10", "whitespace_min_ratio") else "")
    return _judge("P10", ok, ev)


def _intersect_or_empty(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    return [x1, y1, x2, y2] if x2 > x1 and y2 > y1 else [0, 0, 0, 0]


IMPLEMENTED = {
    "U1": gate_U1, "U2": gate_U2, "U3": gate_U3, "U4": gate_U4, "U5": gate_U5,
    "U6": gate_U6, "U7": gate_U7, "U8": gate_U8,
    "C1": gate_C1, "C2": gate_C2, "C3": gate_C3, "C4": gate_C4, "C5": gate_C5,
    "C6": gate_C6, "C7": gate_C7, "C8": gate_C8, "C9": gate_C9, "C10": gate_C10,
    "C11": gate_C11, "C12": gate_C12, "C13": gate_C13, "C14": gate_C14, "C15": gate_C15,
    "S1": gate_S1, "S2": gate_S2, "S3": gate_S3, "S4": gate_S4, "S5": gate_S5,
    "S6": gate_S6, "S7": gate_S7, "S8": gate_S8,
    "P1": gate_P1, "P2": gate_P2, "P3": gate_P3, "P4": gate_P4, "P5": gate_P5,
    "P6": gate_P6, "P7": gate_P7, "P8": gate_P8, "P9": gate_P9, "P10": gate_P10,
}


# ───────────────────────────── 裁剪与执行 ─────────────────────────────
def trim_layers(kind: str, panel_count: int) -> list:
    """§6.6 门组裁剪。返回要跑的组（小写）。"""
    if kind == "comic":
        if panel_count >= 2:
            return ["u", "c", "s"]
        return ["u", "c"]                      # 单格：S 组不适用（8 门不计入应跑）
    if kind == "illust":
        return ["u", "p"]                      # 只跑 P7/P8（见 gates_for）
    if kind in ("poster", "flyer"):
        return ["u", "p"]
    return ["u"]


def gates_for(kind: str, page: dict, layer: str = "all") -> list:
    panels = len(_panels(page))
    groups = trim_layers(kind, panels)
    ids = [gid for gid, meta in GATES.items() if meta["group"].lower() in groups]
    if kind == "illust":
        ids = [g for g in ids if g.startswith("U") or g in ("P7", "P8")]
    ids.sort(key=lambda x: (x[0], int("".join(ch for ch in x if ch.isdigit()) or 0)))
    if layer and layer != "all":
        ids = [g for g in ids if g.startswith(layer.upper())]
    return ids


def run_gates(page: dict, kind: str, ctx: dict | None = None, layer: str = "all",
              overrides: dict | None = None) -> dict:
    """跑一遍门，返回门表（dict）。"""
    ctx = dict(ctx or {})
    ctx.setdefault("kind", kind)
    ids = gates_for(kind, page, layer)
    entries = []
    for gid in ids:
        fn = IMPLEMENTED.get(gid)
        meta = GATES.get(gid) or {}
        if fn is None:
            entries.append({"gate": gid, "group": meta.get("group", gid[0]), "verdict": "null",
                            "evidence": {"reason": "该门尚未实现（M1–M3 范围外）"},
                            "attribution": meta.get("attribution", ""),
                            "status_class": meta.get("status_class", "")})
            continue
        try:
            verdict, ev = fn(page, ctx)
        except Exception as exc:                                # noqa: BLE001 - 单门异常不得拖垮整表
            verdict, ev = "null", {"reason": "判定异常：%s: %s" % (type(exc).__name__, exc)}
        entry = {"gate": gid, "group": meta.get("group", gid[0]), "verdict": verdict,
                 "evidence": ev, "attribution": meta.get("attribution", ""),
                 "status_class": meta.get("status_class", ""), "round": 1}
        if overrides and gid in overrides:
            entry["override"] = {"why": overrides[gid], "who": "user", "at": ""}
        entries.append(entry)
    layers = sorted({g[0].lower() for g in ids})
    report = build_gate_report(str(page.get("page_id") or "p001"), kind, entries, layers,
                               overrides=[{"gate": k, "why": v, "who": "user", "at": ""} for k, v in (overrides or {}).items()])
    if kind == "comic" and len(_panels(page)) < 2:
        report["notes"] = ["S 组 8 门不适用（单格页无序列），未计入应跑"]
    return report


def lint_scorecard(report: dict) -> dict:
    """门表自评：三数是否自洽、null 是否有原因、override 是否留痕。"""
    c = report.get("counts") or {}
    problems = []
    if c.get("expected") != c.get("ran"):
        problems.append("应跑 %s ≠ 实跑 %s" % (c.get("expected"), c.get("ran")))
    nulls = [e for e in report.get("entries", []) if e.get("verdict") == "null"]
    if len(nulls) != c.get("undetermined"):
        problems.append("未判定计数 %s ≠ null 条目 %d" % (c.get("undetermined"), len(nulls)))
    no_reason = [e["gate"] for e in nulls if not (e.get("evidence") or {}).get("reason")]
    if no_reason:
        problems.append("null 没写原因：%s" % ",".join(no_reason))
    return {"ok": not problems, "problems": problems, "nulls": len(nulls)}
