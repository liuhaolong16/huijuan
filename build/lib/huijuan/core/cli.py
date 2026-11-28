# -*- coding: utf-8 -*-
"""绘卷 CLI（唯一入口的实现在这里，bin/huijuan.py 只做壳）。

命令 11 条：doctor / init / spec / breakdown / layout / prompt / render / gate / export /
plugin / serve。M1–M3 真实现 9 条（含便于验收的 run）；plugin 与 serve 返回 2 并明说 M4。

退出码语义（§3.5）：0 全绿 / 1 门红 / 2 用法错 / 3 环境缺（已降级）/ 4 插件不可用（已降级）/ 5 内部错误。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import contracts, digest, env, gates, report, stage
from huijuan.tools import font_probe, layout_compile, prompt_build, task_pack

SKILL_VERSION = env.SKILL_VERSION

DEFAULT_TEMPLATE = {"comic": "comic/strip-4", "illust": "illust/square-1080",
                    "poster": "poster/a3-portrait", "flyer": "flyer/a5-portrait"}

# 非漫画的文案层级：按画布宽度取比例，跨尺寸自动缩放（P3/P4/P7 就靠它）
HIER_RATIO = {
    "comic": [(1, "title", 0.055), (2, "subtitle", 0.033), (3, "body", 0.022)],
    "illust": [(1, "title", 0.060), (2, "body", 0.030)],
    # 层级必须单调递减，否则 P3（梯度 ≥1.4×）必红；CTA 不参与层级，字号由模板区域给
    "poster": [(1, "title", 0.075), (2, "subtitle", 0.040), (3, "body", 0.026)],
    "flyer": [(1, "title", 0.075), (2, "subtitle", 0.040), (3, "body", 0.026)],
}
MEDIA_ITEM_ROLES = {"poster": ["title", "subtitle", "body", "cta", "footer"],
                    "flyer": ["title", "subtitle", "body", "cta", "footer"],
                    "illust": ["title"]}

EXIT = {"ok": 0, "gate": 1, "usage": 2, "env": 3, "plugin": 4, "internal": 5}
# 组合命令（run）在 --json 下必须只输出**一个** JSON 对象，
# 否则下游 json.loads 会 "Extra data"；子步骤的打印在这里被静音。
SILENT = False


# ───────────────────────────── 小工具 ─────────────────────────────
def _out(obj, as_json, human_lines):
    if SILENT:
        return
    if as_json:
        print(json.dumps(obj, ensure_ascii=False, indent=2))
    else:
        for line in human_lines:
            print(line)


def _die(msg, code=EXIT["usage"]):
    print("错误：" + msg, file=sys.stderr)
    return code


def _project(args) -> Path:
    return env.project_root(getattr(args, "project", None))


def _load(path: Path):
    return env.read_json(path)


def _page_no(name: str) -> int:
    if not name:
        return 1
    s = str(name).strip().lower()
    if s.startswith("p"):
        s = s[1:]
    if not s.isdigit():
        raise ValueError("页 id 只能是 p001 这种形态：%r" % name)
    return int(s)


def _page_stem(no: int) -> str:
    return "p%03d" % no


def _safe_rel(project: Path, rel: str) -> Path:
    """任何相对路径都要落在项目根内（N6 路径穿越）。"""
    return env.ensure_inside(project, project / rel)


def _template(project_json: dict) -> dict:
    tid = project_json.get("template") or DEFAULT_TEMPLATE.get(project_json.get("kind"), "comic/strip-4")
    path = env.skill_root() / "templates" / (tid + ".json")
    data = _load(path)
    if not data:
        raise FileNotFoundError("找不到模板 %s（%s）" % (tid, path.name))
    return data


def _signature(page: dict, tpl: dict) -> dict:
    w, h = page["canvas"]["width"], page["canvas"]["height"]
    filled = 0
    for pn in page.get("panels") or []:
        for el in pn.get("elements") or []:
            b = el.get("bbox") or [0, 0, 0, 0]
            filled += max(0, b[2] - b[0]) * max(0, b[3] - b[1])
    return {"panels": len(page.get("panels") or []), "gutter": tpl.get("gutter_px"),
            "margin": tpl.get("margin_px"), "aspect": round(w / h, 4) if h else 0,
            "density": round(filled / max(1, w * h), 4)}


def _ctx(project: Path, page: dict, pj: dict, spec: dict, tpl: dict, bd: dict) -> dict:
    """组装门判定需要的外部材料。"""
    stem = _page_stem(_page_no(str(page.get("page_id") or "PG-01").replace("PG-", "")))
    arts = [project / "pages" / (stem + ".json")]
    prompt_path = project / "pages" / (stem + ".prompt.json")
    if prompt_path.exists():
        arts.append(prompt_path)
    for ext in (".png", ".jpg", ".jpeg"):
        p = project / "pages" / (stem + ext)
        if p.exists():
            arts.append(p)
    baseline = None
    if pj.get("baseline"):
        baseline = _load(project / pj["baseline"])
    elif (project / ".huijuan" / "baseline.json").exists():
        baseline = _load(project / ".huijuan" / "baseline.json")
    return {
        "project": pj, "spec": spec, "template": tpl, "breakdown": bd,
        "baseline": baseline, "artifacts": arts,
        "fonts": font_probe.probe_fonts(pj.get("fonts") or None),
        "signature": _signature(page, tpl),
        "kind": pj.get("kind"),
    }


def _run_record(project: Path, stage_id: str, extra=None) -> dict:
    rec = _load(project / ".huijuan" / "run.json") or {}
    rec.update({"schema": "huijuan.run/1", "project": str(project.name), "stage": stage_id,
                "criteria_digest": digest.criteria_digest(), "mode": rec.get("mode", "standalone")})
    rec.setdefault("pages", {})
    if extra:
        rec.update(extra)
    env.write_json(project / ".huijuan" / "run.json", rec)
    return rec


# ───────────────────────────── 命令实现 ─────────────────────────────
def cmd_doctor(args) -> int:
    e = env.probe_env(args.project, args.plugin, args.no_plugin, args.allow_remote)
    if args.project:
        env.write_json(_project(args) / ".huijuan" / "env.json", e)
    lines = [
        "绘卷 doctor · v%s" % SKILL_VERSION,
        "  python   : %s（%s）" % (e["python"], e["platform"]),
        "  mode     : %s" % e["mode"],
        "  plugin   : %s" % ("已握手" if e["plugin"].get("found") else "未找到（standalone）"),
        "  降级     : %s" % (", ".join("%s→%s(%s)" % (d["cap"], d["to"], d["reason"]) for d in e["degradations"]) or "无"),
        "  字体     : 探测 %d，缺 %s" % (e["fonts"]["probed"], "、".join(e["fonts"]["missing"]) or "无"),
    ]
    for m in e.get("missing") or []:
        lines.append("  · " + m)
    _out(e, args.json, lines)
    return env.env_exit_code(e)


def cmd_init(args) -> int:
    target = Path(args.dir or args.name).resolve()
    if target.exists() and any(target.iterdir()) and not args.force:
        return _die("目标目录非空：%s（要覆盖加 --force）" % target)
    kind = args.kind
    tpl_id = args.template or DEFAULT_TEMPLATE.get(kind, "comic/strip-4")
    tpl_path = env.skill_root() / "templates" / (tpl_id + ".json")
    if not tpl_path.exists():
        return _die("模板不存在：%s（现有见 templates/）" % tpl_id)
    tpl = _load(tpl_path) or {}
    tw = int((tpl.get("canvas") or {}).get("width") or 0)
    th = int((tpl.get("canvas") or {}).get("height") or 0)
    if args.size:
        try:
            w, h = [int(v) for v in str(args.size).lower().split("x")]
        except ValueError:
            return _die("--size 要写成 1080x1920")
        if (w, h) != (tw, th):
            return _die("模板 %s 绑定画布 %dx%d，与 --size %dx%d 不符（换模板或改 --size）"
                        % (tpl_id, tw, th, w, h))
    else:
        w, h = tw, th
    bleed = float(tpl.get("bleed_mm") or 0)
    dpi = int(tpl.get("dpi") or (300 if bleed else 72))
    print_media = bleed > 0 or dpi >= 300
    pj = {
        "schema": "huijuan.project/1", "name": args.name, "kind": kind,
        "size": {"width": w, "height": h},
        "medium": "strip" if (kind == "comic" and h > w * 1.4) else
                  ("page" if kind == "comic" else "single"),
        "template": tpl_id,
        "read_direction": args.read_direction,
        "episode_id": "EP-01",
        "license_class": "apache",
        "delivery": "html",
        "colorspace": "CMYK" if print_media else "sRGB",
        "has_alpha": False,
        "commercial": False,
        "margin_px": int(tpl.get("margin_px") or 40),
        "bleed_mm": bleed,
        "safe_mm": float(tpl.get("safe_mm") or 0),
        "dpi": dpi,
        "fonts": ["思源黑体"],
        "root_relative": True,
    }
    chk = contracts.check_project(pj)
    if not chk["ok"]:
        return _die("project.json 不合 schema：%s" % "; ".join(chk["errors"][:4]))
    env.write_json(target / "project.json", pj)
    for d in ("pages", "gates", "jobs", "dist", ".huijuan"):
        (target / d).mkdir(parents=True, exist_ok=True)
    _run_record(target, "P0", {"kind": kind})
    _out({"ok": True, "project": str(target), "project_json": pj}, args.json,
         ["已初始化：%s" % target,
          "  kind=%s size=%dx%d template=%s %s" % (kind, w, h, tpl_id,
                                                  ("印刷稿（%d dpi / 出血 %.1fmm）" % (dpi, bleed)) if print_media else "屏幕稿"),
          "  下一步：huijuan spec --project %s" % target.name])
    return EXIT["ok"]


def cmd_spec(args) -> int:
    project = _project(args)
    pj = _load(project / "project.json")
    if not pj:
        return _die("没有 project.json：先 init")
    w = pj["size"]["width"]
    kind = pj.get("kind", "comic")
    tpl = _load(env.skill_root() / "templates" / (pj.get("template") or DEFAULT_TEMPLATE[kind] + ".json")) or {}
    hierarchy = [{"level": lv, "role": role, "size_px": max(12, int(w * ratio)),
                  **({"text": args.title or pj.get("name", "标题")} if lv == 1 else {})}
                 for lv, role, ratio in HIER_RATIO.get(kind, HIER_RATIO["comic"])]
    spec = {
        "schema": "huijuan.spec/1",
        "title": args.title or pj.get("name", "未命名"),
        "kind": kind,
        "size": dict(pj["size"]),
        "audience": args.audience or "默认受众（需人确认）",
        "hierarchy": hierarchy,
        "constraints": [],
        "license_class": pj.get("license_class", "apache"),
        "deliverables": ["html"],
        "colorspace": pj.get("colorspace", "sRGB"),
        "dpi": int(pj.get("dpi") or tpl.get("dpi") or 72),
    }
    if kind != "comic":
        roles = MEDIA_ITEM_ROLES.get(kind, ["title"])
        spec["items"] = [{"role": r, "level": i + 1,
                          "text": "待填：%s（%s）" % (r, "一句话说清这行要传达什么")}
                         for i, r in enumerate(roles)]
        spec["contrast_pairs"] = [
            {"role": "title", "fg": "#111111", "bg": "#FFFFFF", "large": True},
            {"role": "body", "fg": "#222222", "bg": "#FFFFFF"},
        ]
    chk = contracts.check_spec(spec)
    if not chk["ok"]:
        return _die("spec 不合 schema：%s" % "; ".join(chk["errors"][:4]))
    env.write_json(project / "spec.json", spec)
    _run_record(project, "P1")
    _out({"ok": True, "spec": spec}, args.json,
         ["已写 spec.json（%s，层级 %d 级%s）" % (kind, len(hierarchy),
                                             "，含 %d 条物料条目" % len(spec.get("items") or []) if kind != "comic" else ""),
          "  标题/受众/条目文字都是默认值，需人确认",
          "  下一步：huijuan breakdown --project %s" % project.name])
    return EXIT["ok"]


def cmd_breakdown(args) -> int:
    project = _project(args)
    pj = _load(project / "project.json")
    if not pj:
        return _die("没有 project.json：先 init")
    kind = pj.get("kind", "comic")
    tpl = _template(pj)
    if kind == "comic":
        n = len(tpl.get("panels") or [])
        panels = []
        for i in range(1, n + 1):
            panels.append({
                "panel": i, "role": "master" if i == 1 else "bridge",
                "beat_id": "B-%02d" % i,
                "note": "待补：谁+在哪+做什么+这格的作用+关键道具",
                "desc": "panel %d: to be written" % i,
                "shot_size": ["FS", "MS", "CU", "WS"][(i - 1) % 4],
                "camera_height": "eye",
                "shot_type": "normal",
                "dialogue": [],
                "slot_kind": "S+C",
            })
        bd = {"schema": "huijuan.breakdown/1", "kind": kind, "panels": panels,
              "summary_caption": "to be written"}
    else:
        roles = MEDIA_ITEM_ROLES.get(kind, ["title"])
        bd = {
            "schema": "huijuan.breakdown/1", "kind": kind,
            "summary_caption": "待填：一句话说清这张物料的任务（给谁看、要他做什么）",
            "visual": {
                "desc": "待填：主视觉的英文描述（场景/光/材质）",
                "subject_desc": "待填：主体（人物或产品）的英文描述",
                "identity": "subject", "asset_source": "self",
            },
            "items": [{"role": r, "level": i + 1, "text": "待填：%s 文案" % r}
                      for i, r in enumerate(roles)],
        }
        if kind in ("poster", "flyer"):
            bd["qr"] = {"modules": 25, "quiet_zone_modules": 4, "ecc": "M",
                        "payload": "https://example.invalid/REPLACE_ME"}
    chk = contracts.check_breakdown(bd)
    if not chk["ok"]:
        return _die("breakdown 不合 schema：%s" % "; ".join(chk["errors"][:4]))
    env.write_json(project / "breakdown.json", bd)
    _run_record(project, "P2")
    what = ("%d 格" % len(bd["panels"])) if kind == "comic" else ("%d 条文案 + 主视觉" % len(bd["items"]))
    _out({"ok": True, "kind": kind, "summary": what}, args.json,
         ["已写 breakdown.json 骨架（%s）。文案/描述必须人写 —— 这里不编内容。" % what,
          "  下一步：huijuan layout --project %s" % project.name])
    return EXIT["ok"]


def cmd_layout(args) -> int:
    project = _project(args)
    pj = _load(project / "project.json")
    bd = _load(project / "breakdown.json")
    if not pj or not bd:
        return _die("缺 project.json 或 breakdown.json")
    spec = _load(project / "spec.json") or {}
    # 装配前先把两份合同验一遍：手写的 breakdown/spec 不能绕过 schema（否则字段漂移没人发现）
    for name, data, fn in (("breakdown", bd, contracts.check_breakdown),
                           ("spec", spec, contracts.check_spec)):
        if not data:
            continue
        chk = fn(data)
        if not chk["ok"]:
            return _die("%s 不合 schema：%s" % (name, "; ".join(chk["errors"][:5])))
    try:
        tpl = _template(pj)
        if pj.get("kind", "comic") == "comic":
            page = layout_compile.build_page(bd, tpl, pj, page_no=_page_no(args.page))
        else:
            page = layout_compile.build_single_page(bd, tpl, pj, page_no=_page_no(args.page))
    except Exception as exc:                                      # noqa: BLE001
        return _die("装配失败：%s" % exc)
    chk = contracts.check_page(page)
    if not chk["ok"]:
        return _die("page.json 不合 schema：%s" % "; ".join(chk["errors"][:5]))
    stem = _page_stem(_page_no(args.page))
    env.write_json(project / "pages" / (stem + ".json"), page)
    compiled = layout_compile.compile_page(page)
    env.write_json(project / "pages" / (stem + ".compiled.json"), compiled)
    _run_record(project, "P5", {"pages": {stem: {"stage": "P5"}}})
    _out({"ok": True, "page": page["page_id"], "panels": len(page["panels"]),
          "boxes": len(compiled["boxes"])}, args.json,
         ["已写 pages/%s.json 与 %s.compiled.json（%d 格 / %d 个框）" % (stem, stem, len(page["panels"]), len(compiled["boxes"])),
          "  下一步：huijuan prompt --project %s" % project.name])
    return EXIT["ok"]


def cmd_prompt(args) -> int:
    project = _project(args)
    pj = _load(project / "project.json")
    stem = _page_stem(_page_no(args.page))
    page = _load(project / "pages" / (stem + ".json"))
    if not pj or not page:
        return _die("缺 project.json 或 pages/%s.json（先 layout）" % stem)
    pr = prompt_build.compose_prompt(page, pj.get("style") or {})
    env.write_json(project / "pages" / (stem + ".prompt.json"), pr)
    _run_record(project, "P4", {"pages": {stem: {"stage": "P4"}}})
    lint = pr.get("lint") or {}
    _out({"ok": lint.get("ok", True), "prompt": pr, "lint": lint}, args.json,
         ["已写 pages/%s.prompt.json（%d 格）" % (stem, len(pr["panels"])),
          "  提示词自检：%s" % ("通过" if lint.get("ok") else "; ".join(lint.get("problems") or [])),
          "  下一步：huijuan gate --project %s" % project.name])
    return EXIT["ok"] if lint.get("ok") else EXIT["gate"]


def cmd_gate(args) -> int:
    project = _project(args)
    pj = _load(project / "project.json")
    spec = _load(project / "spec.json") or {}
    bd = _load(project / "breakdown.json") or {}
    stem = _page_stem(_page_no(args.page))
    page = _load(project / "pages" / (stem + ".json"))
    if not pj or not page:
        return _die("缺 project.json 或 pages/%s.json（先 layout）" % stem)
    tpl = _template(pj)
    ctx = _ctx(project, page, pj, spec, tpl, bd)
    overrides = {}
    for raw in (getattr(args, "override", None) or []):
        if "=" not in raw:
            return _die("--override 要写成 门号=理由")
        k, v = raw.split("=", 1)
        overrides[k.strip().upper()] = v.strip()
    rep = gates.run_gates(page, pj.get("kind", "comic"), ctx,
                          layer=getattr(args, "layer", None) or "all", overrides=overrides)
    env.write_json(project / "gates" / ("gate-%s.json" % stem), rep)
    env.write_text(project / "gates" / ("gate-%s.md" % stem), report.render_gate_md(rep))
    score = gates.lint_scorecard(rep)
    c = rep["counts"]
    bad = c["retry"] + c["escalate"]
    _out({"ok": bad == 0, "report": rep, "scorecard": score}, args.json,
         ["门表 · %s（%s）" % (rep["page"], ",".join(rep["layers"])),
          "  应跑 %d / 实跑 %d / 未判定 %d" % (c["expected"], c["ran"], c["undetermined"]),
          "  PASS %d / RETRY %d / ESCALATE %d / override %d" % (c["pass"], c["retry"], c["escalate"], c["override"]),
          "  自评：%s" % ("自洽" if score["ok"] else "; ".join(score["problems"])),
          "  门表：gates/gate-%s.json（人读 gate-%s.md）" % (stem, stem)]
         + [("  ✗ %s %s：%s" % (e["gate"], e["verdict"], (e.get("evidence") or {}).get("reason", "")))
            for e in rep["entries"] if e["verdict"] in ("RETRY", "ESCALATE")][:8])
    return EXIT["ok"] if bad == 0 else EXIT["gate"]


def cmd_render(args) -> int:
    project = _project(args)
    pj = _load(project / "project.json")
    stem = _page_stem(_page_no(args.page))
    page = _load(project / "pages" / (stem + ".json"))
    pr = _load(project / "pages" / (stem + ".prompt.json"))
    if not pj or not page:
        return _die("缺 project.json 或 pages/%s.json" % stem)
    if not pr:
        return _die("缺 pages/%s.prompt.json（先 prompt）" % stem)
    envp = env.probe_env(str(project), args.plugin, args.no_plugin)
    if envp["mode"] == "plugin":
        mode = "plugin"
    elif any(x["id"] == "comfyui" and x["ok"] for x in envp["executors"]):
        mode = "local"
    else:
        mode = "text-only"
    jobs = task_pack.make_jobs(page, pr, (page.get("render") or {}).get("model_hint", ""))
    if not args.confirm:
        _out({"ok": True, "dryRun": True, "mode": mode, "jobs": len(jobs)}, args.json,
             ["dryRun：要真的提交请加 --confirm（不会先发请求）",
              "  预计 %d 个任务，mode=%s" % (len(jobs), mode)])
        return EXIT["ok"]
    if mode == "text-only":
        path = task_pack.write_jobs(project, jobs)
        _run_record(project, "P7", {"pages": {stem: {"stage": "P7", "render_state": "queued_text"}}})
        _out({"ok": True, "mode": mode, "state": "queued_text", "jobs": len(jobs),
              "task_pack": str(path.relative_to(project))}, args.json,
             ["没有执行器 → 已产出任务包 jobs/%s.jsonl（%d 条，state=queued_text）" % (page["page_id"], len(jobs)),
              "  注意：**没有出图**。这份只是任务包，不能当成品交付，也不许在交付里写「已完成」。"])
        return EXIT["plugin"] if args.require_image else EXIT["ok"]
    return _die("M1–M3 只实现了 text-only 出图（%s 档留待 M4）" % mode, EXIT["plugin"])


def cmd_export(args) -> int:
    project = _project(args)
    pj = _load(project / "project.json")
    if not pj:
        return _die("没有 project.json")
    fmt = args.format or "html"
    if fmt != "html":
        print("降级：--format %s 需要 [print]/[image] 或外部工具；M5 才实现。当前只支持 html。" % fmt,
              file=sys.stderr)
        return EXIT["env"]
    out_rel = args.out or ("dist/%s-%s-v1.html" % (pj.get("name", "project"), pj.get("kind", "comic")))
    out = _safe_rel(project, out_rel)                            # N6 路径穿越
    pages = sorted((project / "pages").glob("*.json")) if (project / "pages").is_dir() else []
    pages = [p for p in pages if not p.name.endswith((".prompt.json", ".compiled.json"))]
    gate_files = sorted((project / "gates").glob("gate-*.json")) if (project / "gates").is_dir() else []
    html = ["<!doctype html><meta charset='utf-8'><title>%s</title>" % pj.get("name"),
            "<style>body{font:14px/1.6 system-ui;margin:24px;background:#111;color:#eee}"
            "table{border-collapse:collapse}td,th{border:1px solid #333;padding:4px 8px}</style>",
            "<h1>%s · %s</h1>" % (pj.get("name"), pj.get("kind")),
            "<p>criteria_digest: <code>%s</code></p>" % digest.criteria_digest()]
    for g in gate_files:
        rep = _load(g) or {}
        c = rep.get("counts") or {}
        html.append("<h2>%s 门表</h2><p>应跑 %s / 实跑 %s / 未判定 <b>%s</b></p>" % (
            rep.get("page"), c.get("expected"), c.get("ran"), c.get("undetermined")))
    html += ["<h2>页</h2><ul>"] + ["<li>%s</li>" % p.stem for p in pages] + ["</ul>"]
    env.write_text(out, "\n".join(html))
    _out({"ok": True, "format": "html", "out": str(out.relative_to(project))}, args.json,
         ["已导出 %s（HTML 联系表 + 门表摘要）" % out.relative_to(project)])
    return EXIT["ok"]


def cmd_run(args) -> int:
    """验收用：在已有 spec/breakdown 的项目上把 layout→prompt→gate→deliver 跑完。"""
    project = _project(args)
    global SILENT
    prev, SILENT = SILENT, bool(args.json)      # --json 下子步骤静音，只留最后那一个对象
    try:
        for step in (cmd_layout, cmd_prompt, cmd_gate):
            code = step(args)
            if code not in (EXIT["ok"],):
                if args.stop_on_fail:
                    return code
    finally:
        SILENT = prev
    pj = _load(project / "project.json") or {}
    reports = []
    for g in sorted((project / "gates").glob("gate-*.json")):
        reports.append(_load(g))
    if reports:
        text = report.build_deliver(pj.get("name", project.name), pj.get("kind", "comic"), reports,
                                    mode=(_load(project / ".huijuan" / "run.json") or {}).get("mode", "standalone"))
        env.write_text(project / "deliver.md", text)
        _run_record(project, "P9")
        c = reports[0]["counts"]
        _out({"ok": True, "deliver": "deliver.md", "counts": c}, args.json,
             ["交付清单：deliver.md", "  应跑 %d / 实跑 %d / 未判定 %d" % (c["expected"], c["ran"], c["undetermined"])])
    return EXIT["ok"]


def cmd_guide(args) -> int:
    print("""绘卷 huijuan v%s · 静态图像与版面链路（漫画 / 插图 / 海报 / 传单）

常用：
  huijuan doctor                     环境与插件探测（无插件会降级到 text-only，不报错）
  huijuan init --name 我的漫画 --kind comic --size 1080x1920
  huijuan spec --project 我的漫画
  huijuan breakdown --project 我的漫画      # 出骨架，note/desc/台词由人写
  huijuan layout --project 我的漫画 --page p001
  huijuan prompt --project 我的漫画 --page p001
  huijuan gate --project 我的漫画 --page p001
  huijuan render --project 我的漫画 --page p001 --confirm   # 无执行器 → 任务包
  huijuan export --project 我的漫画 --format html

铁的规矩：阈值只在 gates/*.json；判不了记 null（null 不是绿）；没出图不许写「已生成」。
M1–M3 范围：9 条命令 + 41 门 + 5 个漫画模板；plugin/serve、海报/传单模板属 M4/M5。
""" % SKILL_VERSION)
    return EXIT["ok"]


def cmd_not_yet(args) -> int:
    return _die("该命令属 M4（插件联动 / 本地预览），M1–M3 未实现：%s" % args.cmd, EXIT["usage"])


# ───────────────────────────── 解析器 ─────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="huijuan", description="绘卷 · 静态图像与版面链路")
    p.add_argument("--json", action="store_true", help="机器可读输出")
    p.add_argument("--version", action="version", version="huijuan " + SKILL_VERSION)
    sub = p.add_subparsers(dest="cmd")

    d = sub.add_parser("doctor", help="环境与插件探测")
    d.add_argument("--project")
    d.add_argument("--plugin")
    d.add_argument("--no-plugin", action="store_true")
    d.add_argument("--allow-remote", action="store_true")
    d.add_argument("--json", action="store_true")

    i = sub.add_parser("init", help="初始化项目")
    i.add_argument("--name", required=True)
    i.add_argument("--kind", default="comic", choices=["comic", "illust", "poster", "flyer"])
    i.add_argument("--size", default=None, help="不填则用模板画布尺寸（模板与画布绑定，填了必须一致）")
    i.add_argument("--template")
    i.add_argument("--dir")
    i.add_argument("--read-direction", default="ltr", choices=["ltr", "rtl", "ttb"])
    i.add_argument("--force", action="store_true")
    i.add_argument("--json", action="store_true")

    s = sub.add_parser("spec", help="写规格书")
    s.add_argument("--project")
    s.add_argument("--title")
    s.add_argument("--audience")
    s.add_argument("--json", action="store_true")

    b = sub.add_parser("breakdown", help="拆格/分栏（出骨架）")
    b.add_argument("--project")
    b.add_argument("--page", default="p001")
    b.add_argument("--json", action="store_true")

    lay = sub.add_parser("layout", help="版式装配 + 编译")
    lay.add_argument("--project")
    lay.add_argument("--page", default="p001")
    lay.add_argument("--json", action="store_true")

    pr = sub.add_parser("prompt", help="双语提示词")
    pr.add_argument("--project")
    pr.add_argument("--page", default="p001")
    pr.add_argument("--json", action="store_true")

    g = sub.add_parser("gate", help="跑门禁")
    g.add_argument("--project")
    g.add_argument("--page", default="p001")
    g.add_argument("--layer", default="all", choices=["all", "u", "c", "s", "p"])
    g.add_argument("--override", action="append", help="门号=理由")
    g.add_argument("--json", action="store_true")

    r = sub.add_parser("render", help="提交出图（无执行器出任务包）")
    r.add_argument("--project")
    r.add_argument("--page", default="p001")
    r.add_argument("--confirm", action="store_true")
    r.add_argument("--require-image", action="store_true")
    r.add_argument("--plugin")
    r.add_argument("--no-plugin", action="store_true")
    r.add_argument("--json", action="store_true")

    e = sub.add_parser("export", help="导出")
    e.add_argument("--project")
    e.add_argument("--format", default="html", choices=["html", "png", "pdf", "pdf-print"])
    e.add_argument("--out")
    e.add_argument("--json", action="store_true")

    run = sub.add_parser("run", help="验收链：layout→prompt→gate→deliver")
    run.add_argument("--project")
    run.add_argument("--page", default="p001")
    run.add_argument("--json", action="store_true")
    run.add_argument("--stop-on-fail", action="store_true")

    sub.add_parser("guide", help="用法")
    for name in ("plugin", "serve"):
        q = sub.add_parser(name, help="M4 才实现")
        q.add_argument("rest", nargs="*")
    return p


HANDLERS = {
    "doctor": cmd_doctor, "init": cmd_init, "spec": cmd_spec, "breakdown": cmd_breakdown,
    "layout": cmd_layout, "prompt": cmd_prompt, "gate": cmd_gate, "render": cmd_render,
    "export": cmd_export, "run": cmd_run, "guide": cmd_guide,
    "plugin": cmd_not_yet, "serve": cmd_not_yet,
}


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return EXIT["usage"]
    handler = HANDLERS.get(args.cmd)
    if handler is None:                                          # pragma: no cover
        return _die("未知命令：%s" % args.cmd)
    try:
        return handler(args)
    except ValueError as exc:
        return _die(str(exc))
    except FileNotFoundError as exc:
        return _die("缺文件：%s" % exc)
    except Exception as exc:                                     # noqa: BLE001
        print("内部错误：%s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        return EXIT["internal"]


if __name__ == "__main__":                                       # pragma: no cover
    sys.exit(main())
