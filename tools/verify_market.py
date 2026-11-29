# -*- coding: utf-8 -*-
"""上架包验货：把平台 zip 解到干净临时目录，按买方环境跑一遍。

验十一组（任一失败 exit 1），共 21 项判据：
  1. SHA256SUMS 与 dist 实际文件一致
  2. zip 顶层唯一目录 {skill-name}/，关键条目齐全（含全部 references）
  3. frontmatter 必填字段齐全、name == 顶层目录名、显示名字符集合规
  4. frontmatter version == 包内内核 VERSION
  5. zip 内有且仅有一个 SKILL.md
  6. SKILL.md 导航了全部 references（渐进式披露闭环）
  7. 顶层 templates/ 与内核 templates/ 逐文件字节一致（防双份漂移，拍平映射）
  8. 包内所有条目路径深度 ≤2（平台「根目录/二级目录/文件」硬约束）
  9. 包内无本机绝对路径、协议串、密钥字样、缓存目录
 10. scripts/run.py 能报版本且重复调用输出一致（幂等）
 11. 四个样例的「应跑 / 实跑 / 未判定」三数全部符合预期
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SLUG = "huijuan"
EXPECTED = {
    "comic-mini": (31, 31, 0),
    "illust-1": (10, 10, 0),
    "poster-a3": (18, 18, 0),
    "flyer-a5": (18, 18, 0),
}
REQUIRED = ["name", "display_name", "display_name_en", "description",
            "description_zh", "description_en", "version", "author"]
NEED = ["SKILL.md", "scripts/run.py", "scripts/huijuan-core.zip",
        "templates/index.json", "LICENSE",
        "NOTICE", "PROVENANCE.md", "COMMERCIAL.md", "RUNNING.md",
        "PLATFORM-DELIVERY.md", "DEGRADED-BASELINE.json"]
NEED += ["references/" + p.name for p in sorted((ROOT / "huijuan" / "skill" / "references").glob("*.md"))]
DISPLAY_RX = re.compile(r"^[\u4e00-\u9fa5A-Za-z0-9-]+$")
TEXT_EXT = {".py", ".md", ".json", ".toml", ".yml", ".yaml", ".mjs", ".txt"}
# 敏感串拼接构造，避免本文件被 tools/license_scan.py 自指命中。
BAD_STRINGS = ["C" + ":\\", "/" + "Users/", "/" + "home/", "file" + "://"]
CRED_MARKERS = ["sk-", "ghp_", "PRIVATE KEY", "api_key =", "secret ="]

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                       # noqa: BLE001
    pass


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest()


def check_sums() -> list:
    bad = []
    sums = DIST / "SHA256SUMS"
    if not sums.exists():
        return ["缺少 dist/SHA256SUMS"]
    for line in sums.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        h, name = line.split("  ", 1)
        p = DIST / name
        if not p.exists():
            bad.append("清单里的文件不存在：%s" % name)
        elif sha256(p) != h:
            bad.append("校验和不符：%s" % name)
    return bad


def run(cwd: Path, *args):
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run([sys.executable, "scripts/run.py", *[str(a) for a in args]],
                           cwd=str(cwd), env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")


def tree_bytes(base: Path) -> dict:
    if not base.is_dir():
        return {}
    return {p.relative_to(base).as_posix(): p.read_bytes()
            for p in sorted(base.rglob("*")) if p.is_file()}


def main() -> int:
    bad = check_sums()
    if bad:
        for b in bad:
            print("✗", b)
        return 1
    zips = sorted(DIST.glob("huijuan-market-*.zip"))
    if not zips:
        print("✗ dist 里没有平台专用 zip（先跑 python tools/build_market.py）")
        return 1
    z = zips[-1]
    print("验货对象：%s（%.2f MB）" % (z.name, z.stat().st_size / 1024 / 1024))

    with tempfile.TemporaryDirectory(prefix="hj-market-") as td:
        with zipfile.ZipFile(z) as zf:
            names = zf.namelist()
            zf.extractall(td)
        root = Path(td) / SLUG
        checks = []

        def ok(name, cond, detail=""):
            checks.append((name, bool(cond), str(detail)))

        tops = sorted({n.split("/")[0] for n in names})
        ok("顶层目录唯一且为 %s/" % SLUG, tops == [SLUG], ", ".join(tops))
        missing = [n for n in NEED if (SLUG + "/" + n) not in names]
        ok("关键条目齐全（含 %d 篇 references）" % len([n for n in NEED if n.startswith("references/")]),
           not missing, ", ".join(missing[:5]))

        skill_text = (root / "SKILL.md").read_text(encoding="utf-8")
        head = skill_text.split("---", 2)[1]
        keys = set(re.findall(r"^([A-Za-z_][A-Za-z0-9_]*):", head, re.M))
        ok("frontmatter 8 个必填字段齐全", not [k for k in REQUIRED if k not in keys],
           ", ".join(k for k in REQUIRED if k not in keys))

        fm_name = re.search(r"^name:\s*(\S+)", head, re.M)
        ok("name == zip 顶层目录名", bool(fm_name) and fm_name.group(1) == SLUG,
           fm_name.group(1) if fm_name else "缺失")

        fm_ver = re.search(r'^version:\s*"([^"]+)"', head, re.M)
        with zipfile.ZipFile(root / "scripts" / "huijuan-core.zip") as kz:
            kernel_ver = kz.read("huijuan/VERSION").decode("utf-8").strip()
        ok("frontmatter version == 内核 VERSION",
           bool(fm_ver) and fm_ver.group(1) == kernel_ver,
           "%s / %s" % (fm_ver.group(1) if fm_ver else "缺失", kernel_ver))

        for label, pat in (("display_name", r"^display_name:\s*(.+)$"),
                           ("display_name_en", r"^display_name_en:\s*(.+)$")):
            m = re.search(pat, head, re.M)
            v = m.group(1).strip() if m else ""
            ok("显示名字符集 " + label, bool(v) and bool(DISPLAY_RX.match(v)), v)

        ok("zip 内有且仅有一个 SKILL.md", len([n for n in names if n.endswith("/SKILL.md") or n == "SKILL.md"]) == 1,
           str(len([n for n in names if n.endswith("SKILL.md")])))

        on_disk = sorted(p.name for p in (root / "references").glob("*.md"))
        cited = set(re.findall(r"\d{2}-[\w.\-]+\.md", skill_text))
        orphans = [n for n in on_disk if n not in cited]
        ok("SKILL.md 导航了全部 references", not orphans and len(on_disk) >= 1,
           "%d 篇 / 未导航 %s" % (len(on_disk), ", ".join(orphans[:5])))

        # 目录层级门（平台硬约束）：根目录/二级目录/文件，任何条目深度 >2 即驳回。
        # 1.1.9 实测 92 个深度 ≥3 文件导致后台「目录层级超限」无法生成技能 ID。
        deep = [n for n in names if not n.endswith("/") and len(n.split("/")) - 1 > 2]
        ok("包内目录深度全部 ≤2（平台硬约束）", not deep,
           "%d 个超限，如 %s" % (len(deep), ", ".join(deep[:3])))

        # 双份模板：外层拍平 comic__strip-4.json ↔ 内核 zip 内 comic/strip-4.json。
        top_tpl = tree_bytes(root / "templates")
        inner_tpl = {}
        with zipfile.ZipFile(root / "scripts" / "huijuan-core.zip") as kz:
            prefix = "huijuan/skill/templates/"
            for n in kz.namelist():
                if n.startswith(prefix) and not n.endswith("/"):
                    inner_tpl["__".join(n[len(prefix):].split("/"))] = kz.read(n)
        ok("双份 templates 字节一致（拍平映射）", bool(top_tpl) and top_tpl == inner_tpl,
           "%d / %d 个文件" % (len(top_tpl), len(inner_tpl)))

        text_blob = []
        for p in sorted(root.rglob("*")):
            if p.is_file() and p.suffix.lower() in TEXT_EXT:
                try:
                    text_blob.append(p.read_text(encoding="utf-8"))
                except UnicodeDecodeError:
                    pass
        blob = "\n".join(text_blob)
        hits = [b for b in BAD_STRINGS if b in blob] + [c for c in CRED_MARKERS if c in blob]
        ok("包内无绝对路径 / 协议串 / 凭据", not hits, ", ".join(hits[:5]))
        caches = [n for n in names if "__pycache__" in n or n.endswith(".pyc")]
        ok("包内无缓存与字节码", not caches, ", ".join(caches[:5]))

        store_files = [n for n in names if n.startswith(SLUG + "/docs/store/")]
        ok("提交包不含内部上架材料 docs/store/", not store_files,
           "%d 个" % len(store_files))
        rpath = root / "RUNNING.md"
        rtext = rpath.read_text(encoding="utf-8") if rpath.is_file() else ""
        rkw = ("运行条件", "权限", "默认不外联", "数据保留", "收费")
        ok("运行与数据用途说明随包且要素齐全", all(k in rtext for k in rkw),
           "RUNNING.md %d 字 / 缺 %s" % (len(rtext), ",".join(k for k in rkw if k not in rtext)))

        ppath = root / "PLATFORM-DELIVERY.md"
        ptext = ppath.read_text(encoding="utf-8") if ppath.is_file() else ""
        pkw = ("必要性", "实际差异", "收费范围", "商用合规台账", "版本维护", "演示数据")
        ok("平台版专属交付清单随包且要素齐全（公约 2.3.2/2.6.2/2.5.1）",
           all(k in ptext for k in pkw),
           "%d 字 / 缺 %s" % (len(ptext), ",".join(k for k in pkw if k not in ptext)))

        bpath = root / "DEGRADED-BASELINE.json"
        try:
            b = json.loads(bpath.read_text(encoding="utf-8")) if bpath.is_file() else {}
        except Exception:                               # noqa: BLE001
            b = {}
        ok("冻结降级基线随包且演示数据已标注（2.5.1）",
           b.get("demo") is True and b.get("schema") == "huijuan.degraded-baseline/1"
           and "演示" in b.get("demo_notice", ""), str(b.get("schema", "")))
        bcounts = {n: (s.get("counts", {}).get("expected"),
                       s.get("counts", {}).get("ran"),
                       s.get("counts", {}).get("undetermined"))
                   for n, s in b.get("samples", {}).items()}
        ok("冻结基线四样例三数与 CLI 期望一致",
           bcounts == EXPECTED and b.get("totals", {}).get("undetermined") == 0,
           "%d 个样例" % len(bcounts))

        # 平台「内置文件缺失」判据：包内文档引用的资源必须真实存在。
        ref_must = ["examples/README.md", "contracts/cli.schema.json",
                    "huijuan.plugin.json", "huijuan.caps.json", "SECURITY.md"]
        ok("包内文档引用资源均已随包（内置文件缺失）",
           all((root / f).is_file() for f in ref_must),
           "缺 %s" % ",".join(f for f in ref_must if not (root / f).is_file()))
        readme = (root / "examples" / "README.md")
        ok("随包样例索引标题为「随包样例」",
           readme.is_file() and "随包样例" in readme.read_text(encoding="utf-8", errors="replace"),
           str(readme.name))

        r1 = run(root, "--version")
        r2 = run(root, "--version")
        out1, out2 = (r1.stdout + r1.stderr), (r2.stdout + r2.stderr)
        ok("scripts/run.py --version 可用", r1.returncode == 0 and kernel_ver in out1,
           out1.strip()[:60])
        ok("scripts/run.py 重复调用输出一致", out1 == out2)

        for name, want in EXPECTED.items():
            r = run(root, "run", "--project", root / "examples" / name, "--json")
            try:
                c = json.loads(r.stdout)["counts"]
                got = (c["expected"], c["ran"], c["undetermined"])
            except Exception:                           # noqa: BLE001
                print("✗ %s 未返回可解析 JSON：%s / %s" % (name, r.stdout[:300], r.stderr[:300]))
                return 1
            ok("样例三数 " + name, got == want, "%s / 期望 %s" % (got, want))

        failed = [c for c in checks if not c[1]]
        print("上架包验货（%d 项判据）" % len(checks))
        for cname, passed, detail in checks:
            print("  %-4s %-38s %s" % ("PASS" if passed else "FAIL", cname, detail[:70]))
        print("汇总：%d 项，PASS %d / FAIL %d" % (len(checks), len(checks) - len(failed), len(failed)))
        if failed:
            return 1
        print("✓ 校验和 %d 行一致；zip %d 个条目" % (
            len([l for l in (DIST / "SHA256SUMS").read_text(encoding="utf-8").splitlines() if l.strip()]),
            len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
