---
name: huijuan
display_name: 绘卷-海报条漫排版与印前检查
display_name_en: Huijuan-Poster-Comic-Layout-Print-Check
description: "条漫分格、页漫排页、插画版式、海报设计、传单三折页——当用户要拆格排读序、定版式算出血安全区、查二维码静区与CTA、逐条判定这版能不能过时使用；面向漫画插画创作者与电商活动运营，41 道可失败判据逐条给证据，交付双语出图提示词、规格书、版式参数与可执行任务包。不适用于出图、视频剪辑、剧本正文与审美评判。"
description_zh: "条漫分格、页漫排页、插画版式、海报设计、传单三折页——面向漫画插画创作者与电商活动运营：把静态画面与版面拆成 41 道可失败判据、18 个模板，交付双语出图提示词、版式参数与可执行任务包；判不了记 null，不假绿。不适用于出图、视频剪辑与审美评判。"
description_en: "Panel planning, page layout, illustration format, poster design, trifold flyers — for comic and illustration creators and campaign ops: 41 falsifiable gates and 18 templates deliver bilingual image prompts, layout specs and executable task packs, with honest nulls. Not for image generation, video editing or aesthetics calls."
examples_zh:
  - "帮我给 4 格条漫排读序，逐格写双语出图提示词，再跑一遍判据"
  - "这张 A3 海报的二维码静区和 CTA 合规吗？逐门给证据"
  - "做一张 A5 三折页传单，算出血与安全区，输出可交给执行的任务包"
examples_en:
  - "Plan panel reading order for a 4-panel comic and run all gates"
  - "Check QR quiet zone and CTA on this A3 poster, gate by gate"
  - "Build an A5 trifold flyer with bleed and safe-area numbers"
version: "1.1.12"
author: "liuhaolong16"
---

# 绘卷 · huijuan（静态画面与版面）

**先钉三张合同（规格书/拆格表/门表），再按 P0–P9 推进；判不了记 `null`，不假绿。**

## 1. 何时使用

- 用户说「帮我排分镜／拆格／定读序」「跨格出血怎么算」「这版能不能过？凭什么？逐条给证据」时加载。
- 用户问「海报／插画／传单的版式合规吗」「二维码静区够不够」「CTA 放哪里」「印前出血多少」时加载。
- 交给下游（出片/印刷/剪辑）时只交产物与契约。四类形态：`comic` / `illust` / `poster` / `flyer`。

## 2. 何时不要使用

| 请求 | 去哪 |
|---|---|
| 视频、配音、剪辑、运镜、时间轴 | 绘梦 |
| 小说正文、剧本、分集 | 小说线 |
| 判「画面好不好看」/ 用审美替代判据 | 交人；只判数据与几何，门红就是红 |

## 3. 前置与降级

1. 输入四件，缺一件就问：`kind`、画布（模板定）、`license_class`（`research-only` 不进商业稿）、是否商用。
2. 入口二选一：平台包 `python scripts/run.py <cmd>`；已安装包 `python -m huijuan <cmd>`。都不可用按 `@references/10-degraded-mode.md` 手工核验。
3. `doctor` 永远第一条；退出码 3 是环境降级，不阻断，P0–P6 仍可跑完。

## 4. 三条红线

不许假绿（`null` 不是通过，交付固定给「应跑 / 实跑 / 未判定」三数）；不许假「已生成」（无执行器时 `render` 只产 `state=queued_text` 任务包）；不许跨项目写（产物落在项目根内，越界直接拒绝）。

## 5. 步骤

`init → spec → breakdown → layout → prompt → gate → render → export`；`run` 一条命令看三数，收尾看 `examples/comic-mini/deliver.md`（四样例同名文件在各自目录）。
命令：`python scripts/run.py <cmd> --project <项目> --page p001`（子命令见 `guide`；随包样例索引见 `examples/README.md`）。
卡住时看 `gate` 的 `attribution`：`layout` 改坐标、`param` 改参数、`asset` 换素材、`structure` 回拆格表。

## 6. 判据（阈值只在 JSON，代码零阈值）

- 41 门四组：U 8 · C 15 · S 8 · P 10；按形态裁剪：漫画 ≥2 格 31、单格 23、插画 10、海报/传单 18。
- 阈值真源：平台包 `scripts/huijuan/gates/*.json`、开发者包 `huijuan/gates/*.json`；`frozen` 越阈即红、`provisional` 记 null 给差值、`uncalibrated` 恒 null。
- 改阈值 = 改判据：版本 `+0.0.1` → 旧门表标过期 → CHANGELOG 记明。**agent 不得自行改阈值。**

## 7. 输出契约与验收

固定交付清单（三数、逐门证据、未判定原因、`ai_generated: true`）、CLI 退出码与 JSON 键契约见 `@references/11-delivery-contract.md`；缺三数即不合格。
四样例期望：漫画 31/31/0、插画 10/10/0、海报 18/18/0、传单 18/18/0；未判定非 0 如实报出，不得抹平。

## 8. 许可与来源

MIT。源码可免费获取；平台版与开源版同源、功能零删减，付费买的是免配环境的即用交付、版本维护与商用合规台账，平台侧能力按平台规则执行。平台包专属交付清单见 `PLATFORM-DELIVERY.md`（源码仓不含此成品文件），逐项列明必要性与实际差异。运行条件、权限与数据用途见 `RUNNING.md`；无 Python 时的冻结逐门证据见包根 `DEGRADED-BASELINE.json`，用法见 `references/10-degraded-mode.md`；来源见 `PROVENANCE.md`；不含字体、模型权重与第三方原文。

## 9. 按需加载（references/）

只按当前阶段读，不要一次全读；下表 11 篇覆盖全部 references，路径相对包根 `references/`。

| 阶段 / 问题 | 读哪篇 |
|---|---|
| P0 三张合同、跨系统对接 | `01-contracts.md`、`09-interop.md` |
| 版式几何、判据、拆格 | `02-layout-system.md`、`05-gates.md` |
| 提示词、模型、字体 | `03-prompt-rules.md`、`04-models.md`、`07-typography.md` |
| 印前参数、许可来源 | `06-print.md`、`08-licensing.md` |
| 云端无 Python、输出契约 | `10-degraded-mode.md`、`11-delivery-contract.md` |
