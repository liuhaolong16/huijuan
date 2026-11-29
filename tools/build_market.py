# -*- coding: utf-8 -*-
"""产出 WorkBuddy 开放平台专用技能 zip（顶层单目录，符合官方技能基础结构）。

与 build_dist.py 的区别：
  build_dist.py     → 开发者形态：SKILL.md 在 zip 根，平铺
  build_market.py   → 上架形态：{skill-name}/ 顶层目录，scripts/ 放 Python 内核

提交包边界（对应《开发者公约》2.1.2「不得提交无关材料」）：
  docs/store/ 六份是内部上架材料，只留在仓库，不进平台技能包；
  RUNNING.md 是买方必须看到的运行条件 / 权限 / 数据用途说明，必须随包。
  INCLUDE_STORE_IN_MARKET 恒为 False，由 tools/check_store.py 断言。

平台版专属交付（对应 2.3.2 收费范围、2.6.2「说明必要性及实际差异」）：
  PLATFORM-DELIVERY.md 由本脚本生成并只写进市场包，源码仓不存在同名成品文件，
  因此「平台版」相对「源码版」有可解包核对的实体差异，而不只是价格不同。
  DEGRADED-BASELINE.json 是 tools/freeze_baseline.py 冻结的四样例逐门证据，
  让无 Python 环境下的降级判定可确定性回放（一致性门 check_degraded_parity.py）。

产物：dist/huijuan-market-<ver>.zip + 更新 dist/SHA256SUMS（包含 dist 下所有产物）
校验：tools/verify_market.py
"""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
VER = (ROOT / "huijuan" / "VERSION").read_text(encoding="utf-8").strip()
SLUG = "huijuan"
INCLUDE_STORE_IN_MARKET = False
SKIP_PARTS = {"__pycache__", ".git", ".pytest_cache", "node_modules", "dist"}
SKIP_EXAMPLE_OUTPUTS = {"pages", "gates", "dist", "jobs"}
RUN_PY = '''#!/usr/bin/env python3
"""绘卷平台技能包入口：把 scripts 目录加入 sys.path，复用 python -m huijuan。"""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
runpy.run_module("huijuan", run_name="__main__")
'''

# 只写进市场包、源码仓不存在同名成品：让「同源不同交付」成为可解包核对的事实。
# __VERSION__ 在打包时替换为 huijuan/VERSION，避免版本锚点手写漂移。
PLATFORM_DELIVERY_MD = '''# 平台版交付清单 · 绘卷 __VERSION__

> 本文件只随 WorkBuddy 开放平台付费技能包交付，源码仓库不含此成品文件。
> 它是 ¥6 一次性付费所对应的交付内容之一，面向购买者长期保留，不是审核专用材料。

## 1. 分开交付的必要性

两者是同一作品的两种交付形态，功能与判据完全同源：41 道判据、18 个模板、CLI 契约逐字一致，平台版不删减任何功能，也不提供功能独占权。

**必要性**：源码仓库面向自行克隆、自行装配 Python 环境、自行跟进版本与整理许可台账的开发者；平台包面向在 WorkBuddy 内直接装载、由平台分发与更新、需要一份随包可查的商用合规台账的使用者。两者部署形态不同，不是把同一服务拆成两份占位资产——平台上本开发者只有这一个绘卷资产。

## 2. 实际差异（解包即可逐项核对）

| 项 | 源码仓库（MIT，免费） | 平台付费包（¥6） |
|---|---|---|
| 获取方式 | 自行 clone / 下载 Release | 平台内直接装载，无需命令行 |
| 环境装配 | 自行准备 Python 3.9+、处理包路径 | 预构建 `scripts/run.py` 入口，随包即跑 |
| 运行说明 | 分散在 README / docs | 随包 `RUNNING.md`：运行条件、权限、默认不外联、数据用途与保留安排 |
| 无 Python 环境 | 需自行阅读判据源码 | 随包 `DEGRADED-BASELINE.json`：四个演示样例的冻结逐门证据，可确定性回放 |
| 商用合规台账 | 需自行从 PROVENANCE / NOTICE / LICENSE 汇总 | 随包本文件第 4 节汇总，随版本更新 |
| 版本维护 | 自行跟进 tag 与 CHANGELOG | 随包 `CHANGELOG.md`，版本号与 Release tag 对应 |

差异集中在装订、说明、台账与维护，**不含任何功能差异**。`DEGRADED-BASELINE.json` 与 `PLATFORM-DELIVERY.md` 是源码包中没有的实体文件。

## 3. 收费范围与对应交付

¥6 为一次性买断，购买后永久使用，无订阅、无按次计费。对应三项可核对的交付：

1. **免配环境的即用交付**：预构建技能包、`scripts/run.py` 入口、`RUNNING.md` 运行说明。
2. **版本维护**：判据阈值与模板随版本更新，`CHANGELOG.md` 随包，版本号与 GitHub Release tag 一一对应。
3. **商用合规台账**：本文件第 4 节，逐条列明来源与许可档位。

核心判据判定与任务包生成不另收费。使用核心服务不需要任何外部账号、安装、订阅或站外操作；`render` 的出图执行器是可选增强，用户自行接入第三方执行器的费用与本资产无关。平台提供的云端运行与 7 天无理由退款属于平台规则，不是本资产另行收费的内容。

## 4. 商用合规台账

- 代码许可：MIT（`LICENSE` 全文），允许商用、复制与再分发，保留版权声明即可。
- 第三方来源：逐条见 `PROVENANCE.md` 与 `NOTICE`，均为「只吸收思想、未复制原文」，未镜像第三方文本；`NOTICE` 声明 canonical 仓库地址。
- 不含字体文件、模型权重、第三方原文与图片素材；字体采用替代链 `font_substitution`，不随包分发字体二进制。
- AI 生成内容标识固定为 `ai_generated: true`，不提供关闭项。
- 判据是工程约束，不构成法律意见，也不保证平台过审。

## 5. 版本维护记录

- 当前版本：`__VERSION__`，对应 GitHub Release tag `v__VERSION__`。
- 判据阈值只存于 `scripts/huijuan/gates/*.json`，代码里零硬编码阈值；`criteria_digest` 用于确认门表未被改动。
- `DEGRADED-BASELINE.json` 由 `tools/freeze_baseline.py` 从 CLI 实跑冻结，并由一致性门逐门比对，判据或代码变化会触发基线重冻，不会静默漂移。判定字段与 `criteria_digest` 严格比对；`evidence` 含宿主机环境量，按基线 `evidence_compare` 只比输出契约结构、不比数值；U7 整门豁免结构比对。
- 缺陷与反馈见 `SUPPORT.md`，安全漏洞见 `SECURITY.md`；反馈走平台渠道或仓库 Issues。

## 6. 演示数据标注

`examples/` 下四个样例与 `DEGRADED-BASELINE.json` 都是**演示数据**，用于说明输出契约与降级回放方式，不是真实项目的评测成绩，不得作为效果宣传或成功记录。三数（应跑 / 实跑 / 未判定）在演示样例上为 31/31/0、10/10/0、18/18/0、18/18/0；用户自己的项目按同一套门表现场判定，结果取决于输入。判不了记 `null`，`null` 不算通过。

## 7. 声明

源码按 MIT 许可免费获取：https://github.com/liuhaolong16/huijuan 。付费购买的是上述装订、维护与台账，不是功能独占权；平台版与开源版同源、功能零删减。本产品不含模型权重，不直接产出像素，`render` 只生成任务包。
'''


def add_file(items, arc, src):
    items.append((arc, src))


def add_dir(items, src_dir, arc_prefix, skip_first=None):
    for p in sorted(src_dir.rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(src_dir)
        if skip_first and rel.parts[0] in skip_first:
            continue
        items.append(("%s/%s" % (arc_prefix, rel.as_posix()), p))


def collect():
    items = []
    skill = ROOT / "huijuan" / "skill"

    add_file(items, "%s/SKILL.md" % SLUG, skill / "SKILL.md")
    add_dir(items, skill / "references", "%s/references" % SLUG)
    add_dir(items, skill / "templates", "%s/templates" % SLUG)

    # Python 内核进 scripts/：保留 gates / schemas / core / tools / VERSION 与 skill/templates，
    # 去掉包内重复的 SKILL.md 与 references（顶层已有）。
    for p in sorted((ROOT / "huijuan").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(ROOT / "huijuan")
        if rel.as_posix() in ("skill/SKILL.md",) or rel.parts[:2] == ("skill", "references"):
            continue
        items.append(("%s/scripts/huijuan/%s" % (SLUG, rel.as_posix()), p))

    for p in sorted((ROOT / "examples").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(ROOT / "examples")
        if any(part in SKIP_EXAMPLE_OUTPUTS for part in rel.parts[:-1]):
            continue
        items.append(("%s/examples/%s" % (SLUG, rel.as_posix()), p))

    # 随包文档引用到的实体契约 / 插件清单必须一并交付。依据：平台审核
    # 「内置文件缺失」判据按包内文档的引用链核对，缺一项即整包驳回
    # （书梦 0.3.1 因 modules/11-deliver.md 引用 examples/README.md 被驳）。
    for name in ("README.md", "CHANGELOG.md", "LICENSE", "NOTICE", "PROVENANCE.md",
                 "COMMERCIAL.md", "SECURITY.md", "SUPPORT.md", "RUNNING.md",
                 "package.json", "huijuan.plugin.json", "huijuan.caps.json"):
        p = ROOT / name
        if p.is_file():
            add_file(items, "%s/%s" % (SLUG, name), p)

    # 11-delivery-contract.md 点名的 CLI 键契约，原本只在源码仓，随包补齐。
    contract = ROOT / "contracts" / "cli.schema.json"
    if contract.is_file():
        add_file(items, "%s/contracts/cli.schema.json" % SLUG, contract)

    if INCLUDE_STORE_IN_MARKET:
        add_dir(items, ROOT / "docs" / "store", "%s/docs/store" % SLUG)
    return items


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    DIST.mkdir(exist_ok=True)
    out = DIST / ("huijuan-market-%s.zip" % VER)
    items = collect()
    baseline = ROOT / "contracts" / "degraded-baseline.json"
    if not baseline.is_file():
        print("✗ 缺少降级基线 %s；先跑 python tools/freeze_baseline.py" % baseline.name)
        return 1
    extra = 3  # scripts/run.py + PLATFORM-DELIVERY.md + DEGRADED-BASELINE.json
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("%s/scripts/run.py" % SLUG, RUN_PY)
        z.writestr("%s/PLATFORM-DELIVERY.md" % SLUG,
                   PLATFORM_DELIVERY_MD.replace("__VERSION__", VER))
        z.write(baseline, "%s/DEGRADED-BASELINE.json" % SLUG)
        for arc, src in items:
            z.write(src, arc)

    sums = DIST / "SHA256SUMS"
    current, stale = [], []
    for p in sorted(DIST.iterdir()):
        if not p.is_file() or p.name == "SHA256SUMS":
            continue
        # 清单只纳入当前版本产物：dist 里可能残留上一版 zip，混进清单会挂上
        # 一个 release 根本不上传的文件，导致买方拿到对不上号的校验和。
        (current if VER in p.name else stale).append(p)
    lines = ["%s  %s" % (sha256(p), p.name) for p in current]
    sums.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))

    tops = sorted({n.split("/")[0] for n in zipfile.ZipFile(out).namelist()})
    print("✓ 上架包：%s（%d 条目 / %.2f MB）" % (out.name, len(items) + extra, out.stat().st_size / 1024 / 1024))
    print("  顶层目录：%s" % ", ".join(tops))
    for line in lines:
        print("   ", line)
    if stale:
        print("  （忽略 dist 内非当前版本产物：%s）" % ", ".join(p.name for p in stale))
    if tops != [SLUG]:
        print("✗ 顶层目录必须是唯一 %s/" % SLUG)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
