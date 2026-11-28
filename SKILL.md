---
name: huijuan
version: "1.1.0"
description: 绘卷 · 静态图像与版面链路（漫画格序 / 单图插图 / 海报 / 传单）。当用户要做漫画页或条漫、单张插画、活动海报、宣传单/三折页，需要拆格与读序、排页与版式、信息层级与 CTA、出血安全区与二维码合规、写双语出图提示词、判断这一版能不能过（41 道门）、或把静态物料交给动态影像线时使用。它是静态图像侧唯一入口：先立三张合同（规格书/拆格表/门表），再按 P0–P9 推进；阈值只在 gates/*.json；判不了记 null 且不算绿。无插件也能跑完 P0–P6 并产出「提示词+版式+任务包」，插件只提升像素与交互。不做小说正文（novel-*），不做视频/配音/剪辑（huimeng）。
---

# 绘卷 · huijuan（静态图像与版面）

> 一句话：**先把三张合同钉死，再按 P0–P9 推进；阈值只在 `gates/*.json`；判不了记 `null`，不假绿；没出图不许写「已生成」。**

## 1. Scope（三区）

**触发**
- 漫画页 / 条漫 / 页漫：拆格、定读序、排页、跨格与出血、每格提示词。
- **单图插图（illust）**：一张主视觉 + 可选标题；不强制文案层级。
- **海报（poster）**：主标题/副标题/正文/CTA/二维码/页脚的层级、出血与印前参数。
- **传单（flyer）**：信息密度、CTA 必在位、二维码静区、三折页分栏。
- 「这版能不能过」「哪里不行」「凭什么说不行」——41 道门逐条给证据。
- 把静态物料交给 `huimeng`（要动、要声时）。

**不触发**
- 小说正文 / 世界书 / 角色卡 / 伏笔 → `novel-*`。
- 视频 / 配音 / 剪辑 / 时间轴 → `huimeng`。
- 纯排版工具（字体排版、封面文案润色）→ 设计类工具。
- 读图判画面美感：本技能只判**数据与几何**，不看像素说"好看"。

**可澄清（先问再动）**
- `kind` 未定（漫画/插图/海报/传单）→ 先问，别默认漫画。
- 物料尺寸未定 → 问要 A3 还是社媒方图/竖图；模板与画布**绑定**，选错会拒绝初始化。
- 许可未定（`license_class`）→ 问清是否商用（`research-only` 模型不能进商业稿）。

## 2. 输入契约

| 类 | 内容 |
|---|---|
| 必填 | `project`（项目目录）、`kind` |
| 可选 | `template`、`read_direction`（漫画）、`license_class`、`plugin` |

**缺省假设**（产出里要标「默认假设，需人确认」）：标题/受众/条目文字；打印稿默认 300dpi + 3mm 出血；屏幕稿默认 sRGB 无出血。

## 3. 阶段机 P0–P9

| 阶段 | 产物 | 退出门 |
|---|---|---|
| P0 立项 | `project.json` | kind/size/template/license 齐，且 size 与模板画布一致 |
| P1 规格 | `spec.json` | 合同校验通过（含 hierarchy；印刷稿含 dpi/items/contrast_pairs） |
| P2 拆格/分栏 | `breakdown.json` | 漫画：格数固定；单页：items + visual +（海报/传单）qr |
| P3 版式 | `pages/pNNN.json` | 漫画 C3 几何；单页 P1/P2 出血与安全区 |
| P4 提示词 | `pages/pNNN.prompt.json` | 提示词自检通过 |
| P5 编译 | `pages/pNNN.compiled.json` | 坐标单调、无负宽高 |
| P6 门禁 | `gates/gate-pNNN.json` | 无 RETRY/ESCALATE 才可进 P7 |
| P7 出图 | 图像 或 `jobs/*.jsonl` | 产物可读 + 渲染声明齐 |
| P8 导出 | `dist/*` | U1–U5 过 |
| P9 交付 | `deliver.md` | 三数齐（应跑/实跑/未判定） |

**非法越级**（`core/stage.py` 硬拦）：`P1→P4`、`P2→P7`、`P6 未过→P8`、`P7 无产物却写已完成`。

## 4. 命令表（11 条；本轮 9 条真实现 + `run`/`guide`）

| 命令 | 关键参数 | 产物 | 无插件时 |
|---|---|---|---|
| `doctor` | `--json` | `env.json` + 摘要 | 报 standalone 与缺失项（exit 3） |
| `init` | `--name --kind [--template] [--size]` | `project.json` + 目录 | 完整；size 与模板不符即拒绝 |
| `spec` | `--project` | `spec.json` | 完整（按 kind 生成层级/条目/对比对） |
| `breakdown` | `--project` | `breakdown.json` 骨架 | 完整（内容由人写） |
| `layout` | `--page` | `pages/pNNN.json` + `.compiled.json` | 完整（漫画走格；单页走区域） |
| `prompt` | `--page` | `pages/pNNN.prompt.json` | 完整 |
| `gate` | `--layer --override` | 门表 json + md | 完整（纯计算） |
| `render` | `--confirm` | 图像 或 `jobs/*.jsonl` | `state=queued_text`（exit 0/4） |
| `export` | `--format` | `dist/*` | 只 html；png/pdf 降级 exit 3 |
| `plugin` / `serve` | — | — | **M4**，调用返回 exit 2 |

`render` 的 `--confirm` 语义与插件侧一致：**不传只 dryRun，绝不发请求**。

## 5. 模板（17 个，纯几何、不含文案）

| 类 | 模板 | 画布 |
|---|---|---|
| 漫画 | `comic/strip-4` `strip-6` `strip-8` `page-a4-4` `page-b5-6` | 1080×1920 / 2880 / 3840 / 2480×3508 / 2079×2953 |
| 插图 | `illust/square-1080` `portrait-4x5` `wide-16x9` `a4-print` | 1080² / 1080×1350 / 1920×1080 / 2480×3508（300dpi+出血） |
| 海报 | `poster/a3-portrait` `a2-portrait` `story-1080x1920` `square-1080` | A3/A2 300dpi（3mm 出血）/ 两条社媒 |
| 传单 | `flyer/a5-portrait` `a4-portrait` `dl-card` `trifold-a4-landscape` | A5/A4/DL 300dpi（3mm 出血）/ 三折页 |

单页模板用 `regions`（visual/title/subtitle/body/body_2/cta/footer/qr），漫画模板用 `panels`。
区域 → 槽位：`visual→BG(+S)`、`title→C`、`subtitle→C_2`、`body→C_3`、`body_2→C_4`、`cta→C_5`、`footer→C_6`、`qr→QR`。

## 6. 门摘要（41 道，四组）

| 组 | 条数 | 管什么 | 跑哪些形态 |
|---|---|---|---|
| U1–U8 | 8 | 产物可读、尺寸、分辨率、色彩、透明、文字溢出、字体、素材许可 | 全部 |
| C1–C15 | 15 | 漫画面：语义几何、单格单次、版面几何、读序、归属、容量、格序、可读、漂移、槽位、z 序、渲染声明、主镜、强调、格对 | comic |
| S1–S8 | 8 | 序列镜头：景别档差、眼线、地平线、焦点、动势、轴向、空间感、视角 | comic ≥2 格 |
| P1–P10 | 10 | 物料：出血、安全区、层级、主标题、CTA、二维码、字号、对比度、色彩声明、密度 | poster/flyer（illust 只 P7/P8） |

裁剪：`comic≥2格 = 31`、`comic 单格 = 23`、`illust = 10`、`poster/flyer = 18`。
**交付必须显示「应跑 N / 实跑 N / 未判定 M」，不许只报「全绿」。**

## 7. 交付四件

1. `pages/pNNN.json`（绝对像素 xyxy，出血为负）+ `pages/pNNN.compiled.json`（中心化 yxyx）。
2. `pages/pNNN.prompt.json`（双语同构，英文喂模型；单页物料把条目文字带进 `text_items`）。
3. `gates/gate-pNNN.json` + `.md`（逐门证据 + 三数 + 判不了清单）。
4. `deliver.md`（三数 + mode + `ai_generated` + digest）。

命名：`pages/p001.json` / `pages/p001.prompt.json` / `gates/gate-p001.json` / `dist/{project}-{kind}-v{n}.{ext}`。
**项目内路径一律相对项目根**，不写本机绝对路径。

## 8. 边界（八条）

1. 不做小说正文、世界书、角色卡、伏笔（`novel-*`）。
2. 不做视频、配音、剪辑、时间轴（`huimeng`）。
3. 不自建版式编辑器；只出几何 + 判据。
4. 不内嵌字体、模型权重、素材。
5. 不做色彩管理实测（只做参数与判据，ICC/打样由人）。
6. 不代签版权：素材必须有 `asset_source`，缺失即 U8 红。
7. 不伪造证据：没跑过不写「已验证」，没产物不写「已生成」。
8. 不把插件当必需品：无插件环境必须能跑完 P0–P6。

## 9. 机器可读入口

`core/__init__.py` 导出 9 个纯函数：`probe_env` / `next_stage` / `build_layout` / `check_gates` /
`compose_prompt` / `make_taskpack` / `export_bundle` / `criteria_digest` / `lint_scorecard`。

## 10. 判据版本

- `criteria_digest = sha256("\n".join(f"{gate}:{json.dumps(threshold, sort_keys=True)}"))`，当前值：`python tools/digest.py`。
- 改阈值 = 改判据 → 版本 +0.0.1 → 旧门表全部标「判据已过期」→ CHANGELOG 记明改了哪条、从多少到多少。
- **agent 不得自行改阈值**；要改先提，走 `gates/README.md`。

## 11. 当前范围与缺口

已实现：四类形态全链（漫画 31 / 插图 10 / 海报 18 / 传单 18 门全判定）、17 个模板、4 个样例项目、
10 条负控（漫画 gutter、气泡溢出、越级、谎报出图、路径穿越、传单缺 CTA、二维码静区、许可、字体）。
未做：`plugin`/`serve` 与插件 handler（M4）、`export pdf/png`（需 `[print]`/`[image]` 或插件）、CI（M6）、
真实出图实测（本机无执行器 → 只出任务包）。
