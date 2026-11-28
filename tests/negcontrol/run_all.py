# -*- coding: utf-8 -*-
"""负控 8 条：故意写坏的输入必须被判红。

判据固定为「**退出码 + 门表 verdict**」，不允许只看日志文字（计划书 §10.2）。
每条独立跑、独立报；任一条抓不住 → 本脚本退出码 1。

N7（flyer 缺 CTA）/ N8（二维码静区）需 flyer 模板与 qrcheck，属 M5，本轮显式不做。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# 注意：不能再写 `from tests import ...` —— 标准库/site-packages 里也有个 `tests` 包，会抢走这个名字。
_TESTS = Path(__file__).resolve().parent.parent
_ROOT = _TESTS.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_TESTS))
import _fx as fx                                             # noqa: E402

fx.console()
RESULTS = []


def check(nid, ok, detail):
    RESULTS.append((nid, ok, detail))
    print(("  ✓ " if ok else "  ✗ ") + "%s：%s" % (nid, detail))


# ── N1：gutter 10px（阈值 20）→ C3 红 ────────────────────────────────
def n1():
    p = fx.fresh("n1")
    fx.prep(p)
    page = fx.load(p, "pages/p001.json")
    a, b = page["panels"][0]["bbox"], page["panels"][1]["bbox"]
    shift = (b[1] - a[3]) - 10                                  # 现有间距 20 → 压到 10（往上移 10）
    for pn in page["panels"][1:]:
        pn["bbox"] = [pn["bbox"][0], pn["bbox"][1] - shift, pn["bbox"][2], pn["bbox"][3] - shift]
        for el in pn["elements"]:
            el["bbox"] = [el["bbox"][0], el["bbox"][1] - shift, el["bbox"][2], el["bbox"][3] - shift]
    fx.save(p, "pages/p001.json", page)
    code, rep, out, err = fx.gate(p)
    check("N1", fx.verdict(rep, "C3") == "RETRY" and code == 1,
          "gutter 压到 10px → C3=%s exit=%s（%s）" % (fx.verdict(rep, "C3"), code, fx.reason(rep, "C3")[:40]))


# ── N2：60 字塞小气泡 → C6 + U6 红 ──────────────────────────────────
def n2():
    p = fx.fresh("n2")
    fx.prep(p)
    page = fx.load(p, "pages/p001.json")
    long_text = "这是一段故意写得很长的台词用来测试气泡容量到底够不够装下这么多字还有标点符号"
    hit = False
    for pn in page["panels"]:
        for el in pn["elements"]:
            if el.get("text"):
                el["text"]["content"] = long_text[:60]
                el["dialogue"]["content"] = long_text[:60]
                hit = True
                break
        if hit:
            break
    fx.save(p, "pages/p001.json", page)
    code, rep, out, err = fx.gate(p)
    check("N2", fx.verdict(rep, "C6") == "RETRY" and fx.verdict(rep, "U6") == "RETRY" and code == 1,
          "60 字塞小气泡 → C6=%s U6=%s exit=%s" % (fx.verdict(rep, "C6"), fx.verdict(rep, "U6"), code))


# ── N3：不拆格直接写提示词 → 阶段机拒绝 ─────────────────────────────
def n3():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from huijuan.core.stage import check_transition
    r1 = check_transition("P1", "P4", "comic")
    r2 = check_transition("P2", "P7", "comic")
    ok = (not r1["ok"]) and (not r2["ok"]) and "拆格" in r1["reason"]
    check("N3", ok, "P1→P4 %s；P2→P7 %s" % ("非法" if not r1["ok"] else "被放过", "非法" if not r2["ok"] else "被放过"))


# ── N4：未出图却写 done → U1 红 ─────────────────────────────────────
def n4():
    p = fx.fresh("n4")
    fx.prep(p)
    page = fx.load(p, "pages/p001.json")
    page.setdefault("render", {})["state"] = "done"             # 谎报
    fx.save(p, "pages/p001.json", page)
    code, rep, out, err = fx.gate(p)
    check("N4", fx.verdict(rep, "U1") == "RETRY" and code == 1,
          "声称 done 但无图 → U1=%s（%s）" % (fx.verdict(rep, "U1"), fx.reason(rep, "U1")[:40]))


# ── N5：判据 digest 变化 → 旧门表标「已过期」 ────────────────────────
def n5():
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from huijuan.core.digest import criteria_digest, is_stale
    d1, d2 = criteria_digest(), criteria_digest()
    ok = d1 == d2 and is_stale("sha256:" + "0" * 64) is True and is_stale(d1) is False
    check("N5", ok, "digest 稳定=%s；旧 digest 判过期=%s" % (d1 == d2, is_stale("sha256:" + "0" * 64)))


# ── N6：--out 路径穿越 → 拒绝 ───────────────────────────────────────
def n6():
    p = fx.fresh("n6")
    fx.prep(p)
    code, out, err = fx.run("export", "--project", p, "--format", "html", "--out", "../../evil.html")
    ok = code == 2 and "越界" in (err + out)
    check("N6", ok, "--out ../../evil.html → exit=%s（%s）" % (code, (err or out).strip()[:40]))


# ── N9：research-only 模型用于商业稿 → U8 红（E_LICENSE） ────────────
def n9():
    p = fx.fresh("n9")
    fx.prep(p)
    pj = fx.load(p, "project.json")
    pj["commercial"] = True
    pj["render"]["license_class"] = "research-only"
    fx.save(p, "project.json", pj)
    page = fx.load(p, "pages/p001.json")
    page["render"]["license_class"] = "research-only"
    fx.save(p, "pages/p001.json", page)
    code, rep, out, err = fx.gate(p)
    check("N9", fx.verdict(rep, "U8") == "ESCALATE" and "E_LICENSE" in fx.reason(rep, "U8"),
          "research-only 进商业稿 → U8=%s（%s）" % (fx.verdict(rep, "U8"), fx.reason(rep, "U8")[:40]))


# ── N10：字体缺失却不记替代链 → U7 红 ───────────────────────────────
def n10():
    p = fx.fresh("n10")
    fx.prep(p)
    pj = fx.load(p, "project.json")
    pj["fonts"] = ["一个本机不存在的字体ZZZ"]
    pj.pop("font_substitution", None)
    fx.save(p, "project.json", pj)
    code, rep, out, err = fx.gate(p)
    check("N10", fx.verdict(rep, "U7") == "RETRY" and "替代链" in fx.reason(rep, "U7"),
          "缺字体且无替代链 → U7=%s（%s）" % (fx.verdict(rep, "U7"), fx.reason(rep, "U7")[:44]))


# ── N7：传单缺 CTA/联系方式 → P5 红 ──────────────────────────────────
def n7():
    p = fx.fresh("n7", source=fx.EXAMPLES["flyer"])
    fx.prep(p)
    bd = fx.load(p, "breakdown.json")
    bd["items"] = [it for it in bd.get("items") or [] if it.get("role") != "cta"]
    fx.save(p, "breakdown.json", bd)
    spec = fx.load(p, "spec.json")
    spec["items"] = [it for it in spec.get("items") or [] if it.get("role") != "cta"]
    fx.save(p, "spec.json", spec)
    fx.run("layout", "--project", p)
    code, rep, out, err = fx.gate(p)
    check("N7", fx.verdict(rep, "P5") == "RETRY" and code == 1,
          "传单删掉 CTA 条目 → P5=%s（%s）" % (fx.verdict(rep, "P5"), fx.reason(rep, "P5")[:40]))


# ── N8：二维码静区只有 2 模块（阈值 4）→ P6 红 ───────────────────────
def n8():
    p = fx.fresh("n8", source=fx.EXAMPLES["flyer"])
    fx.prep(p)
    bd = fx.load(p, "breakdown.json")
    bd.setdefault("qr", {})["quiet_zone_modules"] = 2
    fx.save(p, "breakdown.json", bd)
    fx.run("layout", "--project", p)
    code, rep, out, err = fx.gate(p)
    check("N8", fx.verdict(rep, "P6") == "RETRY" and "静区" in fx.reason(rep, "P6") and code == 1,
          "静区 2 模块 → P6=%s（%s）" % (fx.verdict(rep, "P6"), fx.reason(rep, "P6")[:44]))


CASES = [("N1", n1), ("N2", n2), ("N3", n3), ("N4", n4), ("N5", n5), ("N6", n6),
         ("N7", n7), ("N8", n8), ("N9", n9), ("N10", n10)]

if __name__ == "__main__":
    print("负控（应红 %d 条，覆盖 comic/poster/flyer 三类）" % len(CASES))
    for nid, fn in CASES:
        try:
            fn()
        except Exception as exc:                                 # noqa: BLE001
            check(nid, False, "执行异常：%s: %s" % (type(exc).__name__, exc))
    bad = [r for r in RESULTS if not r[1]]
    print("\n负控结果：应红 %d，实红 %d，未抓住 %d" % (len(CASES), len(RESULTS) - len(bad), len(bad)))
    sys.exit(0 if not bad else 1)
