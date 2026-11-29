# -*- coding: utf-8 -*-
"""包内引用闭包门：文档里声明的资源必须真实随包。

来源：书梦 0.3.1 被平台判「内置文件缺失」——modules/11-deliver.md 引用
`examples/README.md（随包样例）`，而资产包内没有该文件。书梦的修法是
「补资源，不删引用」。绘卷此前的 52 项上架门 / 23 项验货门只检查
「清单内文件存在」，不检查「包内文档引用的文件也存在」，属同类盲区。

本门在构建后的市场包上工作（平台审核的就是这份 zip）：
  1. 显式必带清单：随包样例索引、CLI 契约、插件清单、运行说明等
  2. SKILL.md 的 @references/<name>.md 与 11 篇导航表逐篇存在
  3. 包内所有 md 的「路径式资源引用」逐条存在
  4. 豁免清单精确锁定：只放行仓库内开发者工具与模板占位，不得扩大

只依赖标准库（Python 3.9+）。任一判据失败 exit 1。
可用 HUIJUAN_MARKET_ZIP 覆盖包路径（负控用）。
"""
from __future__ import annotations

import os
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VER = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
DEFAULT_ZIP = ROOT / "dist" / ("huijuan-market-%s.zip" % VER)
ZIP = Path(os.environ.get("HUIJUAN_MARKET_ZIP", str(DEFAULT_ZIP)))

SLUG = "huijuan"

# 平台审核会核对的实体资源：缺一项即复核不通过。
MUST_HAVE = [
    "%s/SKILL.md" % SLUG,
    "%s/RUNNING.md" % SLUG,
    "%s/PLATFORM-DELIVERY.md" % SLUG,
    "%s/DEGRADED-BASELINE.json" % SLUG,
    "%s/SECURITY.md" % SLUG,
    "%s/examples/README.md" % SLUG,          # 随包样例（书梦同款驳回点）
    "%s/contracts/cli.schema.json" % SLUG,   # 11-delivery-contract.md 引用
    "%s/huijuan.plugin.json" % SLUG,          # 09-interop.md 引用
    "%s/huijuan.caps.json" % SLUG,            # 09-interop.md 引用
]

# 明确不属于运行时包、由文档标注为「仓库内 / 插件仓 M4」的引用前缀。
# 该清单由本门第 4 组判据锁定，不得扩大。
ALLOW_OUTSIDE = ("tools/", "capabilities/")

# 运行时产物名 / 模板占位，不是静态资源路径。
PLACEHOLDER_RX = re.compile(r"NNN|<[^>]+>|\*|p\d{3}")

# 路径式资源引用：必须含斜杠或属于已登记的随包单文件。
REF_RX = re.compile(r"`([A-Za-z0-9_./-]+\.(?:md|json|mjs))`")
AT_RX = re.compile(r"@references/([A-Za-z0-9_-]+\.md)")
NAV_RX = re.compile(r"^\|\s*[^|]+\|\s*((?:`[^`]+`\s*、?)+)\s*\|", re.M)


def resolve(raw: str, owner: str, names: set):
    """把文档里的相对引用解析为包内条目；命中返回条目，否则 None。"""
    r = raw.lstrip("@")
    # 包根单文件（SKILL.md 的合规声明段直接点名）优先于 references 导航。
    ROOT_FILES = ("SKILL.md", "RUNNING.md", "PLATFORM-DELIVERY.md", "SECURITY.md",
                  "SUPPORT.md", "README.md", "CHANGELOG.md", "COMMERCIAL.md",
                  "PROVENANCE.md", "DEGRADED-BASELINE.json")
    if r.endswith(".md") and "/" not in r and r not in ROOT_FILES:
        r = "references/" + r
    cands = [
        "%s/%s" % (SLUG, r),
        "%s/%s" % (SLUG, r.lstrip("./")),
        r,
    ]
    # owner 所在目录优先（包内 references/*.md 引用同目录文件时）
    owner_dir = owner.rsplit("/", 1)[0] if "/" in owner else SLUG
    cands.insert(0, "%s/%s" % (owner_dir, r))
    for c in cands:
        if c in names:
            return c
    return None


def main() -> int:
    checks = []
    if not ZIP.is_file():
        print("包内引用闭包门：找不到 %s（先跑 tools/build_market.py）" % ZIP)
        return 1

    with zipfile.ZipFile(ZIP) as z:
        names = set(z.namelist())
        # 平台递归加载的是 SKILL.md 及其 @references/ 链；CHANGELOG / README
        # 属人读文档，不作为「必需资源」依据（否则 docs/store 这类明确不进包的
        # 内部材料会被误判）。
        mds = ["%s/SKILL.md" % SLUG] + sorted(
            n for n in names if n.startswith("%s/references/" % SLUG) and n.endswith(".md"))

        # 1. 显式必带清单
        for n in MUST_HAVE:
            checks.append(("随包实体 " + n.replace(SLUG + "/", ""), n in names, n))

        # 2. SKILL.md 的按需加载链 + 导航表
        skill = z.read("%s/SKILL.md" % SLUG).decode("utf-8", "replace")
        at_refs = sorted(set(AT_RX.findall(skill)))
        checks.append(("SKILL.md 声明至少 2 篇按需加载", len(at_refs) >= 2,
                       ", ".join(at_refs)))
        for name in at_refs:
            target = "%s/references/%s" % (SLUG, name)
            checks.append(("按需加载 " + name, target in names, target))

        nav = set()
        for block in NAV_RX.findall(skill):
            for item in re.findall(r"`([^`]+)`", block):
                if item.endswith(".md"):
                    nav.add(item)
        checks.append(("导航表覆盖 11 篇 references", len(nav) == 11,
                       "%d 篇: %s" % (len(nav), ", ".join(sorted(nav)))))
        for name in sorted(nav):
            target = "%s/references/%s" % (SLUG, name)
            checks.append(("导航 " + name, target in names, target))

        # 3. 递归扫描包内所有 md 的路径式资源引用
        refs = {}
        for owner in mds:
            text = z.read(owner).decode("utf-8", "replace")
            for m in REF_RX.finditer(text):
                raw = m.group(1)
                if PLACEHOLDER_RX.search(raw):
                    continue
                if "/" not in raw and raw not in ("SECURITY.md", "SUPPORT.md",
                                                  "RUNNING.md", "PLATFORM-DELIVERY.md",
                                                  "DEGRADED-BASELINE.json"):
                    continue  # 运行时产物名（spec.json / page.json / deliver.md 等）
                if raw.startswith(ALLOW_OUTSIDE):
                    continue  # 仓库内开发者工具，文档已标注
                refs.setdefault((owner, raw), resolve(raw, owner, names))

        missing = [(o, r) for (o, r), hit in refs.items() if hit is None]
        checks.append(("路径式引用全部随包（%d 条）" % len(refs),
                       bool(refs) and not missing,
                       "; ".join("%s:%s" % (o.split("/")[-1], r) for o, r in missing[:6])))

        # 4. 豁免范围锁定
        checks.append(("外部引用豁免范围未扩大",
                       ALLOW_OUTSIDE == ("tools/", "capabilities/"),
                       str(ALLOW_OUTSIDE)))
        checks.append(("随包样例索引标题为「随包样例」",
                       "%s/examples/README.md" % SLUG in names
                       and "随包样例" in z.read("%s/examples/README.md" % SLUG).decode("utf-8", "replace"),
                       "examples/README.md"))

    failed = [c for c in checks if not c[1]]
    print("绘卷包内引用闭包门（%d 项判据）" % len(checks))
    for name, passed, detail in checks:
        print("  %-4s %-44s %s" % ("PASS" if passed else "FAIL", name, detail))
    print("汇总：%d 项，PASS %d / FAIL %d" %
          (len(checks), len(checks) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
