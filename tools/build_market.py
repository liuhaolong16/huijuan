# -*- coding: utf-8 -*-
"""产出 WorkBuddy 开放平台专用技能 zip（顶层单目录 + 目录深度 ≤2）。

与 build_dist.py 的区别：
  build_dist.py     → 开发者形态：SKILL.md 在 zip 根，平铺
  build_market.py   → 上架形态：{skill-name}/ 顶层目录，scripts/ 放内核压缩包

目录层级（平台硬约束，1.1.10 起）：平台解析器要求「根目录/二级目录/文件」，
即任何条目路径深度 ≤2。实测 1.1.9 有 92 个文件深度 ≥3（templates 分类目录、
examples 样例目录、scripts/huijuan 内核包），后台上传报「目录层级超限」而
无法生成技能 ID。本版把三类深层实体拍平：
  · templates/comic/strip-4.json → templates/comic__strip-4.json
  · examples/comic-mini/project.json → examples/comic-mini__project.json
  · Python 内核与样例完整树 → scripts/huijuan-core.zip（zip 内部层级不受外层约束）
run.py 启动时把内核 zip 解压到系统临时目录并重映射 --project，功能零删减；
包内文档的路径引用由 build_market.py 按同一张映射表改写，引用闭包门同步校验。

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
import io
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
"""绘卷平台技能包入口：解压内核 zip 到本地临时目录后运行 CLI。

平台只校验外层包目录深度 ≤2，因此 Python 内核以 scripts/huijuan-core.zip
随包。这里把内核解到本地临时目录（系统 temp，进程结束即清理，不外联），
再把该目录加入 sys.path；--project 传入的随包样例名重映射到临时目录中的
完整样例树。功能、三数与源码树逐字一致。
"""
import atexit
import runpy
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE / "huijuan-core.zip"
if not CORE.is_file():
    raise SystemExit("缺少内核包 scripts/huijuan-core.zip")
TMP = Path(tempfile.mkdtemp(prefix="huijuan-core-"))
atexit.register(shutil.rmtree, TMP, ignore_errors=True)
with zipfile.ZipFile(CORE) as zf:
    zf.extractall(TMP)
sys.path.insert(0, str(TMP))

BUILTIN = {"comic-mini", "illust-1", "poster-a3", "flyer-a5"}
args = sys.argv[1:]
for i, arg in enumerate(args):
    if arg != "--project" or i + 1 >= len(args):
        continue
    raw = args[i + 1]
    parts = Path(raw).parts
    if raw in BUILTIN:
        args[i + 1] = str(TMP / "examples" / raw)
    elif "examples" in parts and parts[-1] in BUILTIN:
        args[i + 1] = str(TMP / "examples" / parts[-1])
sys.argv = [sys.argv[0]] + args
runpy.run_module("huijuan", run_name="__main__")
'''

# 目录层级拍平映射：外层条目深度 ≤2，zip 内部层级不受约束。
# 所有改写（文档引用、验货门、引用闭包门）都以此规则为准。
KIND_PREFIXES = ("comic", "illust", "poster", "flyer")
SAMPLE_NAMES = ("comic-mini", "illust-1", "poster-a3", "flyer-a5")


def flat_tpl_name(rel: str) -> str:
    """templates/comic/strip-4.json → comic__strip-4.json。"""
    parts = rel.split("/")
    return "__".join(parts) if len(parts) > 1 else rel


def flat_example_name(rel: str) -> str:
    """examples/comic-mini/project.json → comic-mini__project.json。"""
    parts = rel.split("/")
    return "__".join(parts) if len(parts) > 1 else rel


def rewrite_doc(text: str) -> str:
    """把包内文档里的深层路径引用改写为拍平后名字。"""
    # examples/<name>/<file> → examples/<name>__<file>（先长后短，避免前缀误伤）
    for name in SAMPLE_NAMES:
        text = text.replace("examples/%s/" % name, "examples/%s__" % name)
    # templates/<kind>/<id>.json → templates/<kind>__<id>.json
    for kind in KIND_PREFIXES:
        text = text.replace("templates/%s/" % kind, "templates/%s__" % kind)
    # 内核路径改名：门表阈值真源现在位于 scripts/huijuan-core.zip 内。
    # 写成可核对的具体位置，避免审核员解包后按旧路径找不到而质疑。
    # 带 * 的通配路径由引用闭包门的 PLACEHOLDER_RX 豁免，不会判「缺失」。
    text = text.replace("scripts/huijuan/gates/", "scripts/huijuan-core.zip#huijuan/gates/")
    return text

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
| 目录结构 | 源码树按模块分层（如 `templates/comic/`） | 平台解析器限定目录深度 ≤2，故模板与样例文件名用 `__` 拍平（如 `templates/comic__strip-4.json`）；Python 内核与完整样例树打包为 `scripts/huijuan-core.zip`，`run.py` 启动时解到本地临时目录后运行，功能与三数逐字一致 |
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


def add_file(items, arc, src, override=None):
    # override 为改写后的字节：深层路径拍平后，文档引用必须同步改写。
    items.append((arc, src, override))


def add_dir(items, src_dir, arc_prefix, skip_first=None):
    for p in sorted(src_dir.rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(src_dir)
        if skip_first and rel.parts[0] in skip_first:
            continue
        items.append(("%s/%s" % (arc_prefix, rel.as_posix()), p, None))


def collect():
    """外层条目：每个路径深度 ≤2（根目录 SLUG/ + 二级目录 + 文件）。"""
    items = []
    skill = ROOT / "huijuan" / "skill"

    # SKILL.md 的深层路径引用改写为拍平名，否则引用闭包门会判「缺失」。
    skill_md = rewrite_doc((skill / "SKILL.md").read_text(encoding="utf-8"))
    add_file(items, "%s/SKILL.md" % SLUG, skill / "SKILL.md", override=skill_md.encode("utf-8"))

    # references 全在二级目录，深度 2，原样随包；但正文同理改写路径引用。
    for p in sorted((skill / "references").glob("*.md")):
        text = rewrite_doc(p.read_text(encoding="utf-8"))
        add_file(items, "%s/references/%s" % (SLUG, p.name), p, override=text.encode("utf-8"))

    # templates 拍平：templates/comic/strip-4.json → templates/comic__strip-4.json
    for p in sorted((skill / "templates").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(skill / "templates").as_posix()
        add_file(items, "%s/templates/%s" % (SLUG, flat_tpl_name(rel)), p)

    # examples 拍平：examples/comic-mini/project.json → examples/comic-mini__project.json
    for p in sorted((ROOT / "examples").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(ROOT / "examples").as_posix()
        if any(part in SKIP_EXAMPLE_OUTPUTS for part in rel.split("/")[:-1]):
            continue
        data = p.read_bytes()
        if p.suffix.lower() in (".md", ".json"):
            data = rewrite_doc(data.decode("utf-8")).encode("utf-8")
        add_file(items, "%s/examples/%s" % (SLUG, flat_example_name(rel)), p, override=data)

    # 随包文档引用到的实体契约 / 插件清单必须一并交付。依据：平台审核
    # 「内置文件缺失」判据按包内文档的引用链核对，缺一项即整包驳回
    # （书梦 0.3.1 因 modules/11-deliver.md 引用 examples/README.md 被驳）。
    for name in ("README.md", "CHANGELOG.md", "LICENSE", "NOTICE", "PROVENANCE.md",
                 "COMMERCIAL.md", "SECURITY.md", "SUPPORT.md", "RUNNING.md",
                 "package.json", "huijuan.plugin.json", "huijuan.caps.json"):
        p = ROOT / name
        if not p.is_file():
            continue
        if p.suffix.lower() == ".md":
            add_file(items, "%s/%s" % (SLUG, name), p,
                     override=rewrite_doc(p.read_text(encoding="utf-8")).encode("utf-8"))
        else:
            add_file(items, "%s/%s" % (SLUG, name), p)

    # 11-delivery-contract.md 点名的 CLI 键契约，原本只在源码仓，随包补齐。
    contract = ROOT / "contracts" / "cli.schema.json"
    if contract.is_file():
        add_file(items, "%s/contracts/cli.schema.json" % SLUG, contract)

    if INCLUDE_STORE_IN_MARKET:
        add_dir(items, ROOT / "docs" / "store", "%s/docs/store" % SLUG)
    return items


def kernel_members():
    """内核 zip 条目：Python 内核 + 完整样例树（zip 内部层级不受平台约束）。"""
    out = []
    for p in sorted((ROOT / "huijuan").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        out.append((p.relative_to(ROOT).as_posix(), p))
    for p in sorted((ROOT / "examples").rglob("*")):
        if not p.is_file() or any(x in SKIP_PARTS for x in p.parts):
            continue
        rel = p.relative_to(ROOT).as_posix()
        if any(part in SKIP_EXAMPLE_OUTPUTS for part in rel.split("/")[:-1]):
            continue
        out.append((rel, p))
    return out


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
    # 内核 zip 在内存里构建（内层层级不受平台约束）；不落 dist，避免中间产物
    # 混进 SHA256SUMS 和 Release 资产清单。
    kernel_buf = io.BytesIO()
    with zipfile.ZipFile(kernel_buf, "w", zipfile.ZIP_DEFLATED) as kz:
        for arc, src in kernel_members():
            kz.write(src, arc)

    extra = 4  # scripts/run.py + scripts/huijuan-core.zip + PLATFORM-DELIVERY.md + DEGRADED-BASELINE.json
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("%s/scripts/run.py" % SLUG, RUN_PY)
        z.writestr("%s/scripts/huijuan-core.zip" % SLUG, kernel_buf.getvalue())
        z.writestr("%s/PLATFORM-DELIVERY.md" % SLUG,
                   PLATFORM_DELIVERY_MD.replace("__VERSION__", VER))
        z.write(baseline, "%s/DEGRADED-BASELINE.json" % SLUG)
        for entry in items:
            arc, src, override = entry
            if override is None:
                z.write(src, arc)
            else:
                z.writestr(arc, override)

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
