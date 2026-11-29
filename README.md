# 绘卷 huijuan

静态图像与版面链路：**漫画 / 插画 / 海报 / 传单**。
自带 **41 道判据**与 **18 个模板**，零第三方依赖；有插件时升档，没插件也能跑完 P0–P6，产出「提示词 + 版式 + 任务包」。

## 安装（三法）

```bash
# 1) 源码/技能目录直接用（不需要安装）
python -m huijuan --version

# 2) 装成命令
pipx install .        # 或 pip install .

# 3) 只要 Node 入口（技能商店形态）
node bin/huijuan.mjs version     # 不需要 Python；其余命令会转发给 python -m huijuan
```

`doctor` 永远是第一条命令：它报「在哪一档、缺什么、怎么补」，缺东西时退出码 3 但**不阻断**。

## 四类形态（4 个可跑样例）

```bash
python -m huijuan init --name 我的漫画 --kind comic  --template comic/strip-4
python -m huijuan init --name 我的插画 --kind illust --template illust/square-1080
python -m huijuan init --name 我的海报 --kind poster --template poster/a3-portrait
python -m huijuan init --name 我的传单 --kind flyer  --template flyer/a5-portrait
```

`init` 从模板带出画布、dpi、出血、安全距、色彩空间（打印稿默认 300dpi + 3mm 出血 + CMYK，屏幕稿 sRGB）。
`--size` 可省；填了必须与模板画布一致，否则直接拒绝——版面按错尺寸算等于白排。

之后五条命令对四类形态完全一致：

```bash
python -m huijuan spec      --project <项目>
python -m huijuan breakdown --project <项目>     # 漫画出格；单页出「条目+主视觉(+二维码)」
python -m huijuan layout    --project <项目> --page p001
python -m huijuan prompt    --project <项目> --page p001
python -m huijuan gate      --project <项目> --page p001
python -m huijuan render    --project <项目> --page p001 --confirm   # 无执行器 → 任务包
python -m huijuan export    --project <项目> --format html
```

## 一条命令看门禁三数

```bash
python -m huijuan run --project examples/comic-mini   # 应跑 31 / 实跑 31 / 未判定 0
python -m huijuan run --project examples/illust-1    # 应跑 10 / 实跑 10 / 未判定 0
python -m huijuan run --project examples/poster-a3   # 应跑 18 / 实跑 18 / 未判定 0
python -m huijuan run --project examples/flyer-a5    # 应跑 18 / 实跑 18 / 未判定 0
```

## 模板（18 个，纯几何，清单见 `templates/index.json`）

| 类 | 模板 | 画布 |
|---|---|---|
| 漫画 | `comic/strip-4` `strip-6` `strip-8` `page-a4-4` `page-b5-6` | 1080×1920 / 2880 / 3840 / A4@300 / B5@300 |
| 插画 | `illust/square-1080` `portrait-4x5` `wide-16x9` `a4-print` | 方图 / 4:5 / 16:9 / A4 可印 |
| 海报 | `poster/a3-portrait` `a2-portrait` `story-1080x1920` `square-1080` `social-1080x1440` | A3 / A2 / 竖屏 / 方图 / 4:3 社媒 |
| 传单 | `flyer/a5-portrait` `a4-portrait` `dl-card` `trifold-a4-landscape` | A5 / A4 / DL 长条 / 三折页 |

海报与传单模板自带二维码区（静区 4 模块）、CTA 区、页脚；`gate` 的 P5/P6 判这两件事。

## 自测与门（交付前必跑）

```bash
python -m unittest discover -s tests          # 36 项单元测试
python tests/negcontrol/run_all.py            # 10 条负控必须全红（门真的会响）
python tests/acceptance.py                    # 四件交付 + 四形态 + 负控，逐条取证
python tools/budget.py --strict               # 预算：description/入口/SKILL 行数/references
python tools/doc_drift.py                     # 文档数字 == 磁盘事实
python tools/license_scan.py                  # 0 二进制、0 盘符、MIT+NOTICE+PROVENANCE
python tools/templates_index.py --check       # 模板索引未过期
python tools/sync_version.py --check          # 版本四处一致
python tools/check_store.py                   # 上架材料：frontmatter / 断链 / 许可 / 定价
python tools/verify_all.py                    # 一条命令跑完全部门
```

## 目录速览

| 路径 | 作用 |
|---|---|
| `huijuan/` | Python 包（唯一顶级包）：`core` 探测/阶段/合同/门/报告，`tools` 计算，`skill/` 技能内容 |
| `huijuan/gates/*.json` | **唯一阈值来源**（代码零阈值） |
| `huijuan/skill/templates/` | 18 个模板 + 生成的 `index.json` |
| `huijuan/skill/references/` | 判据映射、合同、版式、提示词、模型、印前、字体、许可、接口，以及云端降级模式 |
| `bin/huijuan.mjs` | Node 包装（商店/插件入口；`version` 不需要 Python） |
| `tests/` `examples/` `docs/` | 测试、四个样例、安装与判据说明 |
| `docs/store/` | 上架材料：详情页、来源清单、EULA 草案、发布说明、审核自查、发布 SOP |
| `tools/` | 开发门：预算、漂移、许可、索引、版本、上架校验、上架包构建与验货 |
| `SECURITY.md` `CONTRIBUTING.md` `SUPPORT.md` | 漏洞披露、贡献规则、支持渠道 |

## 开放平台上架版（1.1.10）

`tools/build_market.py` 产出符合官方技能基础结构的 `huijuan-market-1.1.10.zip`（顶层唯一目录 `huijuan/`，`scripts/` 放 Python 内核）；`tools/verify_market.py` 在干净临时目录解压后跑 26 项判据（含四个样例的三数）。**内部上架材料 `docs/store/` 不随平台技能包交付**，`RUNNING.md` 随包写明运行条件、权限与数据用途；`PLATFORM-DELIVERY.md`（平台版专属交付清单）与 `DEGRADED-BASELINE.json`（降级冻结基线）由构建脚本只注入市场包，源码仓无前者成品文件。

1.1.9 把平台资产定价由 ¥9 调整为 ¥6，包内文档与上架材料的价格表述同步；判据、模板、CLI 契约与包内引用闭包零改动。上一版 1.1.8 补齐包内引用闭包：新增 `examples/README.md`（随包样例索引）、随包注入 `contracts/cli.schema.json` 与两份插件清单，并新增 `tools/check_package_refs.py`（27 项）防止「包内文档引用的文件未随包」——与书梦 0.3.1 被判「内置文件缺失」同类。1.1.7 新增的 `DEGRADED-BASELINE.json` 与 `PLATFORM-DELIVERY.md` 仍在包内。功能、41 道判据与 18 个模板与此前版本逐字等价。历史版本说明见 `CHANGELOG.md` 与 `docs/store/04-release-notes.md`。

`SKILL.md` 第 9 节是按需加载导航表，11 篇 `references/` 全部按阶段映射；`tools/verify_skill.py` 按 skill-creator 写完自检清单做 21 项可失败校验（含导航闭环与 80 行上限）。两个形态的 zip 都验：开发者包 `verify_dist.py` 断言双 `SKILL.md` 字节一致，平台包 `verify_market.py` 断言 `name == 顶层目录名`、双份 templates 一致、包内无绝对路径。

付费资产为 **¥6 一次性买断**。它与本仓库**同源同功能**：不删判据、不锁模板、不做 DRM。付费买的是平台云端即用、免配环境、平台 7 天无理由退款、版本维护与商用合规台账，不是功能独占权。提交前逐项核对 `docs/store/05-review-checklist.md`。

## 许可

MIT（见 `LICENSE`，标准 MIT 全文）——MIT 允许销售副本，但不授予独占权；`v1.0.0` 的 MIT 授权永久不可撤回。

权威源码：`https://github.com/liuhaolong16/huijuan`

第三方来源与「只吸收思想、未复制原文」的逐条说明见 `PROVENANCE.md`；不内嵌字体、不提供模型权重。商用授权与付费资产说明见 `COMMERCIAL.md`，销售侧材料见 `docs/store/`（详情页 `01-listing.md`、来源清单 `02-provenance.md`、EULA 草案 `03-license-commercial.md`、发布说明 `04-release-notes.md`、审核自查 `05-review-checklist.md`、发布 SOP `06-publish-sop.md`）。
