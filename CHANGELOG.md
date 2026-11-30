# CHANGELOG · huijuan

criteria_digest 由 `huijuan/core/digest.py` 生成（`huijuan report` 与产物页会带）。**改阈值必须记在这里**（改了多少、为什么）。

## 1.1.12（2026-11-30）· 简介改为关键词矩阵（零功能改动）

**触发**：用户提供一份同类技能的介绍文案（图片/视频生成类），问能否模仿其写法。其结构是「搜索词矩阵」——同义词、场景词、平台词、模型名全铺开，目的是搜什么都能命中。

**能学与不能学**：`description` 是路由字段，铺场景词能提高触发面，这个结构值得学。但竞品堆的是「文生图 / 去水印 / Sora / Kling」等生成类词，绘卷是判据/检查类，只产提示词与逐门证据、不产像素——照搬即描述与功能不符，人工抽检会驳。故只铺绘卷真实能力的场景词（条漫分格 / 页漫排页 / 插画版式 / 海报设计 / 传单三折页 / 二维码静区 / 出血安全区 / CTA）+ 交付词（双语提示词 / 规格书 / 证据 / 任务包），不碰生成词。

**改动**：

| 项 | 1.1.11 | 1.1.12 |
|---|---|---|
| `description` | 124 字符，`当用户需要…` 句式 | **152 字符，场景词矩阵前置；保留「当用户 / 不适用于」门禁词** |
| `description_zh` | 77 字符 | **125 字符，同结构** |
| `description_en` | 169 字符 | **326 字符，同结构** |
| 详情页正文 | 无关键词覆盖段 | **新增「覆盖这些场景」一行 + 不产出像素的边界说明** |
| 上架材料 | `01-listing.md` 三字段 | 同步；版本号锚点全链路 1.1.12 |

**门禁复核**：`check_store.py:70` `≤240` 绿（152）；`check_store.py:72-73` 触发词双绿（起草时竞品式开头曾把「当用户 / 不适用于」换掉会判红，已嵌回）；`check_store.py:147-152` 公约 2.2.3 服务对象与交付结果双绿。三字段与包内 `SKILL.md`、上架材料 `01-listing.md` 逐字一致。

功能、41 道判据 / 18 模板 / CLI 契约 / 四样例三数 / 引用闭包 27/27 / 目录深度 ≤2 全部零改动。

## 1.1.11（2026-11-30）· 市场展示名改人话（零功能改动）

**触发**：用户在开放平台配置页看到预填的「绘卷-静态版面与印前判据」，判断「不吸引客户且不能体现功能」。复核后确认：问题不是没体现功能，而是用了目标客户（漫画插画创作者、电商活动运营）不搜的行业术语；预览卡片的的三条「试试这样问我」已把功能讲清，但标题没帮上忙。

**为什么不能退回短名**：公约 2.2.1 禁止纯品牌词「绘卷」，`tools/check_store.py:141-145` 强制显示名含 `判据|分镜|版式|印前|排版|合规|校验` 之一，字符集限中英文数字连字符。新名在合规框架内改成人话。

| 项 | 1.1.10 | 1.1.11 |
|---|---|---|
| `display_name` | 绘卷-静态版面与印前判据 | **绘卷-海报条漫排版与印前检查** |
| `display_name_en` | Huijuan-Layout-Print-Gates | **Huijuan-Poster-Comic-Layout-Print-Check** |
| 上架材料 | 01-listing / 05-review-checklist / 06-publish-sop 三处 | 同步新名 |
| 后台指引 | 06-publish-sop 仍写「填 `9`，不填 `9.00`」 | **修为「填 `6`，不填 `6.00`」**（1.1.9 改价漏网点） |

命名依据：含「排版」「印前」双关键词过 2.2.1 门禁；「海报条漫」是高频搜索场景，覆盖创作者与运营两类客户；「检查」比「判据」通俗且仍保留专业感；与三条随包示例提示词完全对齐。

**零改动**：41 道判据 / 18 模板 / CLI 契约 / 四样例三数 / 目录深度 ≤2 / 包内引用闭包 27/27 / 定价 ¥6 全部不变。1.1.10 及更早版本段保留当时显示名原文，不回溯改写。

## 1.1.10（2026-11-30）· 目录层级拍平（修复平台上传「目录层级超限」，零功能改动）

**触发**：用户在开放平台后台首次上传 `huijuan-market-1.1.9.zip`，配置技能阶段解析失败：「目录层级超限 —— Skill 包仅支持两级目录结构（根目录/二级目录/文件），请调整目录嵌套」。此前 1.1.5–1.1.9 只在 GitHub 发布，从未经过平台解析器，这道结构性缺陷一直未被触发。实测 1.1.9 包内 **92 个文件深度 ≥3**：`templates/<kind>/<id>.json` 18 个、`examples/<name>/*` 18 个、Python 内核 `scripts/huijuan/**` 47 个（含重复的 `skill/templates/**` 18 个，最深 6 层）。

**修复**（源码树与其它分发形态零改动，只改 market 包构建）：
- 模板拍平：`templates/comic/strip-4.json` → `templates/comic__strip-4.json`；样例拍平：`examples/comic-mini/project.json` → `examples/comic-mini__project.json`。外层包所有条目深度 ≤2（实测 15 个深度1 + 55 个深度2，超限 0）。
- Python 内核与完整样例树打包为 `scripts/huijuan-core.zip`（深度 2）。`run.py` 启动时解压到系统临时目录（本地、进程结束清理、不外联），`--project` 的样例名重映射到临时目录中的完整样例树；原型与正式包均实测四样例三数 31/10/18/18 逐字一致。
- 包内文档的路径引用由构建脚本按同一映射表改写：`examples/<name>/<file>` → `examples/<name>__<file>`、`templates/<kind>/<id>` → `templates/<kind>__<id>`、`scripts/huijuan/gates/` → `scripts/huijuan-core.zip#huijuan/gates/`。引用闭包门 27/27 保持绿，不回到「内置文件缺失」。
- `PLATFORM-DELIVERY.md` 差异表新增「目录结构」一行，说明拍平映射与内核压缩包，供审核解包逐项核对。

**新门与验收**：`verify_market.py` 新增「包内目录深度全部 ≤2」判据（25 → 26 项），版本从内核 zip 读取，双份模板按拍平映射比对（19/19 字节一致）。验货门 **26/26**、引用闭包 **27/27**、上架 **53/53**、版本漂移 **19/19**。

## 1.1.9（2026-11-30）· 平台资产定价 ¥9 → ¥6（零功能改动）

**触发**：用户在首次提交前把定价改为 ¥6。开放平台规则是「付费方式一经发布不可修改、免费资产不能转付费」，资产尚未提交，故此时改价无需撤架或改镜像绕行。

**一致性风险与处理**：¥9 不只在后台输入框，还写死在随包文档与构建注入模板里。若后台填 6、包内写 9，人工抽检必然追问「6 元买到的和文档不一致」。本版把**当前有效**的价格表述全部改为 ¥6：

- 随包侧：`tools/build_market.py` 注入的 `PLATFORM-DELIVERY.md`（3 处）、随包 `RUNNING.md`、`README.md`。
- 上架侧：`COMMERCIAL.md`（3 处）、`docs/store/01-listing.md` 价格字段 `9` → `6` 与对照表、`03-license-commercial.md`、`06-publish-sop.md`（含后台操作指引）。
- 定价理由重写：`01-listing.md` 原句「与 4 款技能各 ¥9 对齐」不再成立，改为「低于同类技能实测价位（4 款各 ¥9，5 笔 / ¥44.55 / 30 天 90 次调用，2026-11-18），冷启动以更低门槛验证过审→收款→提现链路」，公开数据保留为参照而非对齐依据。
- 版本标识全链路 1.1.8 → 1.1.9：`VERSION` / `pyproject.toml` / `package.json` / `SKILL.md` / `huijuan.plugin.json` / 冻结基线 / 5 处上架材料锚点。

**边界**：历史版本条目（本文件 1.1.8 及更早、`docs/store/04-release-notes.md` 的历史段、`docs/release-notes-v1.1.3.md`）保留当时的 ¥9 原文，不回溯改写；那是历史事实不是当前报价。**41 道判据 / 18 模板 / CLI 契约 / 四样例三数 / 包内引用闭包 27/27 全部零改动**。

## 1.1.8（2026-11-30）· 补齐包内引用闭包（修复「内置文件缺失」类驳回，零功能改动）

同日书梦 0.3.1 被开放平台判「资产包缺少必需资源 1 项：随包样例」，评级「内置文件缺失」。根因是包内文档引用了 `examples/README.md`，而该文件未随包交付。绘卷此前 52 项上架门 / 23 项验货门只校验「清单内文件存在」，不校验「包内文档引用的文件存在」，属同类盲区。本版按同一口径修复，**41 道判据 / 18 模板 / CLI 契约 / 四样例三数 / ¥9 买断零改动**。

### 补齐的随包实体
- 新增 `examples/README.md`（标题即「随包样例」）：四样例目录、形态与三数索引，明确是演示冻结证据、不是真实项目成绩。
- `contracts/cli.schema.json`（`11-delivery-contract.md:35` 引用）、`huijuan.plugin.json` 与 `huijuan.caps.json`（`09-interop.md:7-10` 引用）由构建脚本注入市场包；`09-interop.md` 补明 `capabilities/` 属插件仓 M4，不在本包内。

### 修正的引用
- `SKILL.md:50` 裸 `deliver.md` → `examples/comic-mini/deliver.md`，`examples/` → `examples/README.md`，让引用可解析、可核对。
- `11-delivery-contract.md:35` 补「平台包内已随包交付，路径相对包根」。

### 新增的门（先红后绿 + 负控）
- `tools/check_package_refs.py`（27 项）：显式必带清单、`SKILL.md` 的 `@references/` 链与 11 篇导航、包内文档的 17 条路径式引用逐条核对包内实体，豁免范围（`tools/`、`capabilities/`）由门自身锁定。
- 补齐前实测 21/27（6 项红）；补齐后 27/27。四项负控：删 `examples/README.md` 24/27、删 `cli.schema.json` 25/27、删 `huijuan.plugin.json` 26/27、删 `11-delivery-contract.md` 25/27，均 `exit 1` 后还原转绿。
- `verify_market.py` 23 → 25 项（干净解压后核对 5 份引用资源 + 随包样例索引标题）；`check_store.py` 52 → 53 项（断言闭包门接入总检）；`verify_all.py` 20 → 21 项（新增闭包门）。

## 1.1.7（2026-11-29）· 降级基线与平台版实体交付（零功能改动）

功能与此前版本逐字等价：41 道判据、18 个模板、CLI 契约、退出码、四样例三数、¥9 买断全部未改。本版把两个「只能口头解释」的审核风险改造成包内可验证的事实。

### 新增
- **降级模式三数可确定性复现**：`tools/freeze_baseline.py` 从 `python -m huijuan gate` 实跑导出 `contracts/degraded-baseline.json`（46.6 KB / 4 样例 / 77 门 / 未判定 0，头部 `demo: true` 与演示数据说明，对应公约 2.5.1）；`tools/check_degraded_parity.py` 重跑 CLI 逐门比对（32 项）；`references/10-degraded-mode.md` 加「第 0 步：先读冻结基线」，随包样例走冻结回放、用户新项目才按门表判定。
- **平台版专属实体交付**：`tools/build_market.py` 注入 `PLATFORM-DELIVERY.md`（只写进市场包，源码仓无同名成品），写明必要性、逐项实际差异、收费范围、商用台账、版本维护与演示数据标注；对应公约 2.3.2 / 2.6.2。
- **2.6.2 必要性与实际差异**：`01-listing.md` 新增对照表与必要性段落；`COMMERCIAL.md` 表格去掉把「云端运行能力由平台提供 / 7 天无理由退款」误列为资产差异的两行旧措辞，改由两个实体文件承载差异。

### 修正
- 复查公约 2.1.1 原文：只要求主体信息真实、有效、及时更新，**并未要求包内 `author` 与后台认证主体显示名逐字一致**；`05-review-checklist.md` 两条过严自查项与 `01-listing.md` 展示信息表一并更正，撤掉「认证后可能要发版改 author」的伪触发条件。
- `05-review-checklist.md` 的「随包 `docs/store/`」改为「仓库内」，与 1.1.6 起提交包已剔除该目录的事实一致。
- **CI 跨平台假阳性**：release 流水线在 Ubuntu 上 `check_degraded_parity.py` 报 27/31 FAIL，定位为 U7 字体门 `evidence` 如实记录宿主机实际命中的字体名（Windows `Microsoft YaHei` / Linux `Noto Sans CJK SC`）；判定与三数不受影响，仅字符串不同。修复：一致性门改为「判定字段逐项严格比对 + evidence 只比输出契约结构」。`counts` / `criteria_digest` / `gate` / `verdict` / `attribution` / `status_class` / 条目数严格比对；`evidence` 只比键集合与是否容器，不比数值和容器长度 —— 因为其中含 U7 字体名、U1 文件字节数等宿主机环境量；CI 实测 U7 的 evidence 连结构都随 OS 变化，故 U7 整门豁免结构比对（只要求非空 dict），其判定字段仍严格锁定。基线新增 `evidence_compare` 口径声明与 `env_gates: ["U7"]`，第 32 条判据锁定该口径，汇总行列出红项名与差异键便于 CI 定位。负控验证判定字段或结构被改仍会判红。

### 复核
- 门数：上架门 48 → 52、平台包验货 20 → 23、全量总检 19 → 20；新增一致性门 32 项。
- 法律标的 `03-license-commercial.md` 与版本号解耦，本次升版一字未改。

## 1.1.6（2026-11-29）· 按开放平台《开发者公约》整改上架材料（零功能改动）

功能与此前版本等价：41 道判据、18 个模板、CLI 契约、退出码、四样例三数、¥9 买断均未改动。本版只处理「技术门全绿但公约语义条款未对齐」。

### 修正
- **公约 2.2.1 名称不体现具体任务**：`display_name` 由品牌词「绘卷」改为「绘卷-静态版面与印前判据」，英文名同步为 `Huijuan-Layout-Print-Gates`（保留连字符、无空格与标点）。
- **公约 2.2.3 简介缺服务对象与交付结果**：`description` / `description_zh` / `description_en` 三字段补齐服务对象、核心能力、适用场景、主要交付结果；`01-listing.md` 详情页文案同步。
- **公约 2.1.2 / 2.3.2 / 2.8.2 缺运行与数据说明**：新增随包 `RUNNING.md`，写明运行条件与依赖、权限与写入范围、默认不外联（远程端点需显式 `--allow-remote`）、数据类别 / 用途 / 接收方 / 保留安排、测试方式、收费与额外费用。
- **公约 2.1.2「不得提交无关材料」**：`tools/build_market.py` 不再把 `docs/store/` 六份内部上架材料塞进平台技能包；仓库保留，`COMMERCIAL.md` 与 `01-listing.md` 改为指向仓库而非包内。原 `01-listing.md` 自标「内部，不进展示页」却随包交付的自相矛盾一并消除。
- **公约 2.3.2 / 2.5.1 付费标的措辞**：`COMMERCIAL.md` / `SKILL.md` / `01-listing.md` 不再把平台提供的云端运行、7 天无理由退款列为本资产另行出售的内容，统一为「免配环境的即用交付 + 版本维护 + 商用合规台账」。
- **公约 2.2.2 图形图标**：`05-review-checklist.md` / `06-publish-sop.md` 补「后台上传图形图标、非纯文字、不与同开发者其它资产重复」的勾选项与排障项（图标不进包）。
- **判据固化**：`tools/check_store.py` 43 → 48 项（新增 5 条公约语义判据）；`tools/verify_market.py` 18 → 20 项（新增 2 条包内容判据）。新增判据先在破坏后的基线上实测会红，再还原转绿。

### 复核
- 全量总检项数不变（19 项）；`verify_release.py` 仍作为发布后独立门。
- 法律标的 `03-license-commercial.md` 与版本号解耦，本次升版一字未改。
- **门的假阳性修复**：`check_version_drift.py` 的正文扫描把《开发者公约》条款号（如 2.2.1）当成旧版本号。现仅当「行内含公约/条款」且「匹配值以 2–9 开头」时跳过；真实旧版本号 `1.x.y` 仍判红，不削弱原判据。

## 1.1.5（2026-11-29）· 发布权威产物约定与镜像同步（零功能改动）

功能与此前版本等价：41 道判据、18 个模板、CLI 契约、退出码、¥9 买断均未改动。

### 修正
- **发布 SOP 缺「权威产物」定义**：`06-publish-sop.md` 原只写「上传后下载比对哈希」，没写以哪一份产物为基准。上一版发布时自动流水线构建的 wheel 与本地差 30 字节（113782 B vs 113812 B），两个 zip 字节一致——wheel 非确定性构建导致 CI 的 `SHA256SUMS` 与本地清单必然不符。现于第 3 节明确「本地 `dist/` 为唯一权威产物」，第 7 节给出四件 `--clobber` 覆盖动作，并与「已对外发布的版本不热更新」明确区分。
- **判据固化**：`check_store.py` 新增 1 项（42 → 43），断言 SOP 同时含「唯一权威」「dist/」「--clobber」；`05-review-checklist.md` 补两条发布后勾选项。
- **两处镜像同步**：产品仓用 `sync_product.py --write` 重建真源子集与 manifest（由 `HUIJUAN_PRODUCT_DIR` 指定）；插件技能目录用项目自带的 `make_plugin_mirror.py` 重建（由 `HUIJUAN_PLUGIN_SKILLS` 指定）。两者此前停留在旧版本，`sync_product --check` 会报漂移，本次同步后该门由 SKIP 转 PASS。两处均只覆盖绘卷自身文件，不改各自 git 历史、不触碰同仓其它技能。

### 复核
- 新增判据先在旧 SOP 基线上实测会红，再转绿。
- 全量总检项数不变（19 项）；`verify_release.py` 仍作为发布后独立门。

## 1.1.4（2026-11-29）· 随包文档收口与发布校验固化（零功能改动）

功能与此前版本等价：41 道判据、18 个模板、CLI 契约、退出码、¥9 买断均未改动。本版只处理「门禁全绿但交付物自相矛盾」。

### 修正
- **随包版本漂移**：已发布的市场包内，`docs/store/03-license-commercial.md` 标的仍写「绘卷 1.1.2 技能包」、`04-release-notes.md` 标题仍为 1.1.2。前者改为与版本号解耦的「以平台上架的当前版本为准」，后者更新为当前版并把旧版归入历史段落。
- **根因**：`sync_version.py` 只同步四处，`check_store.py` 只查 frontmatter 与 plugin.json，随包 `docs/store/` 正文靠手工同步。新增 `tools/check_version_drift.py`：5 个当前版本锚点必须等于 `VERSION`，普通正文里出现非当前版本且非历史叙述即判红。
- **同类死指针**：1.1.3 只修了本文件开头的指针，`docs/gates-howto.md` 仍教用户执行不存在的 `tools/digest.py`。改为 `huijuan report`；新增 `tools/check_doc_refs.py` 断言文档里的 `python tools/<name>.py` 全部真实存在。
- **发布事故固化**：1.1.3 首次上传的 zip 比本地小 28 字节，重传后才一致。新增 `tools/verify_release.py`，把 Release 资产下载回来逐件比对字节数与 sha256，并写入 `06-publish-sop.md` 第 7 节；结论从「交接文件里的一句话」变成可失败门。

### 复核
- 新增两门均先在旧基线上实测会红（版本漂移 17/19、命令门 12/13），修完必须转绿。
- 全量总检 17 → 19 项；`verify_release.py` 作为发布后独立门，不进总检（需已发布的 tag 与网络）。

## 1.1.3（2026-11-29）· 文档指针修正（零功能改动）

功能与 1.1.2 等价：41 道判据、18 个模板、CLI 契约、退出码、¥9 买断均未改动。

### 修正
- 本文件开头原写「criteria_digest 恒见 `tools/digest.py`」——**该文件不存在**。真实实现是 `huijuan/core/digest.py` 的 `criteria_digest()`，由 `huijuan report` 与产物页输出。改为指向真实实现，不再给读者一条走不通的命令。
- 三副本（真源 / 插件镜像 / 产品仓）按 1.1.3 重同步；`make_plugin_mirror --check` 与 `sync_product --check` 均 0 漂移。

### 复核
- `verify_all` 全绿；`doc_drift` 一致（门 41 / 模板 18 / 负控 10 / 样例 4 / 版本 1.1.3）。
- 本版不改任何阈值，`frozen` 门表与上一版逐字相同。


## 1.1.2（2026-11-29）· CI 全绿修复（跨平台确定性）

功能与 1.1.1 等价：41 道判据、18 个模板、CLI 契约、¥9 买断零改动。本版修的是「CI 从未全绿」这一历史问题——1.0.0 / 1.1.0 / 1.1.1 的流水线均为 failure，上一轮靠手动挂 Release 掩盖了它。

### 三类根因（均有 CI 日志证据）
- **Python 3.9 兼容**：`Path.write_text(..., newline=...)` 是 3.10+ API，项目却声明 `requires-python >=3.9`；CI 的 windows/3.9 报 `TypeError: write_text() got an unexpected keyword argument 'newline'`，连锁导致 8 个单测 FAIL 与 `KeyError: 'entries'`（门表没写出来）。共 **10 处**改为 `write_bytes(text.encode("utf-8"))`，落盘恒为 LF；用 AST 扫描全仓确认 0 处残留。
- **U7 判据随宿主机漂移**：`comic-mini` 样例声明了 `font_substitution`，另三个样例没声明 → Ubuntu 无中文字体时报 `U7 RETRY：缺字体且未记录替代链：思源黑体`，ubuntu/3.12 与 3.13 的单测和验收各挂 3 项。给 `illust-1` / `poster-a3` / `flyer-a5` 补替代链（schema 已定义该字段），判据在任意宿主机结果一致；负控 N10 会主动 `pop` 该字段，仍 10/10 全红。
- **路径泄漏门误扫运行时产物**：`tests/test_path_leak.py` 把 CI 工作目录写进的生成物当源码扫，windows/3.12 与 3.13 的验收报「路径泄漏 0 命中」。跳过 `build/`、`deliver.md`、`run.json`、`baseline.json` 等运行时产物（均在 .gitignore 内），并让 `tests/acceptance.py` 在失败时转发命中详情，便于定位。

### 其他
- 字体探测 `font_dirs()` 仍只扫顶层，未改动：U7 的正确用法是项目声明替代链，不该靠探测宿主机字体保证确定性。
- `ubuntu/3.9` 的 `actions/setup-python@v5` 失败属 GitHub 侧工具缓存下载问题，非项目缺陷，如实记录。
- 全仓版本同步 1.1.2；发布说明、审核清单、SOP、README 与交付报告同步。

## 1.1.1（2026-11-29）· 技能结构与验货加固

功能与 1.1.0 等价：41 道判据、18 个模板、CLI 契约与退出码零改动。本版只补「渐进式披露」与验货覆盖，不触碰阈值。

### 技能结构（skill-creator 写完自检清单）
- `SKILL.md` 新增「9. 按需加载」导航表：11 篇 references 全部按阶段映射到触发场景，孤儿引用清零（1.1.0 仅导航 2 篇）。
- 修正阈值路径表述：平台包为 `scripts/huijuan/gates/*.json`、开发者包为 `huijuan/gates/*.json`；三条红线压缩为一行，容纳新章节后 SKILL.md 仍为 79 行（house ≤80）。
- 新增 `tools/verify_skill.py`：把 name/目录名、触发与排除、主指令六块、步骤无空话、量化验收、无路径凭据、references 导航闭环、80 行上限、版本一致变成 21 项可失败判据；接入 `verify_all.py` 与 CI。

### 验货与打包加固
- `tools/verify_market.py` 由 5 项扩为 10 组判据：新增 name == 顶层目录、frontmatter 版本 == 内核 VERSION、zip 内唯一 SKILL.md、11 篇 references 齐全且全被导航、双份 templates 字节一致、包内无绝对路径/凭据/缓存、run.py 幂等。
- `tools/check_store.py` 新增 docs/store 内部互引扫描（共 9 个来源文件），判据 36 → 42 项；裸文件名按「商店材料 → references」两级解析，避免误报。
- `tools/build_market.py` 的 SHA256SUMS 只纳入当前版本产物，防止 dist 残留的旧版 zip 混进清单。
- `tools/verify_dist.py` 新增双 SKILL.md 字节一致断言；`verify_all.py` 把平台包构建与验货纳入全量总检（14 → 17 项）。
- `docs/store/01-listing.md` 修正参考文档数量漂移（9 → 11 篇）。

### 版本与文案
- 全仓版本同步到 1.1.1；发布说明、审核自查清单、发布 SOP 与 README 同步。

## 1.1.0（2026-11-29）· WorkBuddy 开放平台上架版

功能与 1.0.0 等价：41 道判据、18 个模板、CLI 契约与退出码零改动。变化只在发行物与平台兼容。

### 平台兼容
- `SKILL.md` frontmatter 从 3 字段补齐官方必填：`display_name` / `display_name_en` / `description_zh` / `description_en` / `author`，并补 `examples_zh/en` 各 3 条。
- `description` 改为「当用户…时使用 / 不适用于…」的触发式写法；输出格式固定为交付清单三数契约。
- 新增 `references/10-degraded-mode.md`：云端无 Python 时按判据 JSON 手工核验，三数口径不变。
- 新增 `tools/build_market.py` / `tools/verify_market.py`：产出顶层 `{skill-name}/` 的官方结构 zip 并干净环境验货。

### 许可与来源一致性
- `huijuan.plugin.json` 的 `license.code` 由 `Apache-2.0` 修正为 `MIT`（与主仓一致）；`entry.cli` 指向真实存在的 `bin/huijuan.mjs`。
- `package.json` 的 `repository.url` 由占位符改为真实仓库；`pyproject.toml` 补 Homepage / Repository / Issues / Changelog。
- 补齐 `COMMERCIAL.md` 与 README 引用但缺失的 `docs/store/` 全部六个文件。
- 新增 `tools/check_store.py`：把 frontmatter 必填、显示名字符集、商店断链、canonical URL、许可一致、价格整数区间变成可失败判据，并纳入 `verify_all.py` 与 CI。

### 工程
- 新增 `SECURITY.md` / `CONTRIBUTING.md` / `SUPPORT.md`、Issue 与 PR 模板、`.github/workflows/release.yml`（打 tag 自动出包发 Release）。
- CI 矩阵补 Python 3.13，新增上架门与上架包验货。

### 商业模式
同源不同交付：GitHub 保留 MIT 全功能，平台付费资产 ¥9 一次性买断，卖云端即用、维护与合规台账，不删功能、不做 DRM。详见 `COMMERCIAL.md` 与 `docs/store/04-release-notes.md`。

## 1.0.0（2026-11-29）· 首个公开发布（可售卖形态）

这是第一个对外版本。内容与 0.2.x 等价，变的是**发行物本身**。

### 结构
- 包名：`core` / `tools` 裸名 → **`huijuan.core` / `huijuan.tools`**（装到用户机不再与同名包冲突）。
- 删除 `bin/huijuan.py`：它与包同名，脚本目录先入 `sys.path` 会遮住 `huijuan` 包（实测 `'huijuan' is not a package`）；统一 `python -m huijuan`。
- 新增 `bin/huijuan.mjs`：Node 包装，`version` 不需要 Python；其余转发 `python -m huijuan`，退出码原样透出。
- 版本单一真源 `huijuan/VERSION`，`tools/sync_version.py --check` 同步 pyproject / package.json / SKILL。
- 模板清单改为生成物 `huijuan/skill/templates/index.json`（消灭「文档 17 / 磁盘 18」这类漂移）。
- 测试目录 `huijuan_tests/` → `tests/`（商店形态要求保留 tests）。

### 许可与合规
- Apache 声明 → **MIT 全文 + 商用授权可选条款**。
- 新增 `NOTICE`、`PROVENANCE.md`（11 条来源，逐条标「只吸收思想、未复制原文」与许可状态）。
- 新增 `tools/license_scan.py`：0 二进制 / 0 盘符 / MIT+NOTICE+PROVENANCE 才放行。

### 内容手术（按「只写模型不知道的」）
- `SKILL.md` **136 行 → 60 行**；description **300 → 120 字符**。
- 删除与 CLI 重复的内容（P0–P9 表、命令表、模板清单、门摘要表），改为「何时用 / 不做什么 / 三条红线 / 对外契约」。
- 与绘梦的边界写成表：出片剪辑归绘梦，本技能只做静态画面与版面。

### 工程门（全部可失败）
- `tools/budget.py --strict`：description / 入口字节 / SKILL 行数 / references 行数。
- `tools/doc_drift.py`：文档声明数字必须等于磁盘事实。
- `tools/templates_index.py --check`：索引未过期。
- `tools/sync_product.py --write|--check`：产品仓 == 真源子集（逐文件 sha256 + 聚合）。
- `tools/make_plugin_mirror.py`：生成 `aigc-plugin/skills/huijuan` 技能形态。
- 样例产物出库（`.gitignore`），只保留 `baseline.json` 等输入。

### 数字（复验）
- 41 门 / 18 模板 / 4 样例 / 10 负控。
- 四形态：漫画 31/31/0、插画 10/10/0、海报 18/18/0、传单 18/18/0。
- `unittest` 36 项、负控 10/10、acceptance 全过、path-leak 0、license_scan 0。

## 0.2.0（2026-11-28）· 四类形态全部可跑

上一版只通漫画：门定义齐了，但模板与装配链只有 comic。补齐插图 / 海报 / 传单。

### 新增
- 模板 5 → **18**：插图 `square-1080` `portrait-4x5` `wide-16x9` `a4-print`；
  海报 `a3-portrait` `a2-portrait` `story-1080x1920` `square-1080` `social-1080x1440`；
  传单 `a5-portrait` `a4-portrait` `dl-card` `trifold-a4-landscape`（累计：漫画 5 / 插画 4 / 海报 5 / 传单 4）。
- 单页装配链 `build_single_page()`：按 `regions` 把主视觉、条目文字、二维码装成满版页；区域→槽位固定映射。
- `init/spec/breakdown/layout` 按 kind 分叉；`init` 从模板带出画布、dpi、出血、安全距、色彩。
- P6 真实现（`tools/qrcheck.py`）：静区模块数、边长 mm/px、单模块像素。
- 样例 3 个（海报/传单/插画）；负控补 N7（传单缺 CTA）、N8（二维码静区 2 模块）。

### 修正（真跑暴露的）
| 编号 | 问题 | 修正 |
|---|---|---|
| D9 | 计划书模板表 13 个且插图为 0 | 补到 18 个（插图是用户第一个点名的形态） |
| D10 | 槽位闭集没有二维码位 | 增加 `QR` 槽（否则 P6 找不到判对象） |
| D11 | P7 拿 px 比 pt | 印刷按 `px×72/dpi` 换算 |
| D12 | P10 用文本框面积算留白 | 改按文字估算面积（窄幅传单不再恒红） |
| D13 | 字体按族名匹配文件名（雅黑是 msyh.ttc） | 补 `FILE_ALIASES` |
| D14 | 二维码/出血四舍五入致 20mm 变 19.98mm | 改向上取整 |

## 0.1.0（M1–M3，2026-11-27）· 骨架与判据

- 骨架：CLI、探测降档（`doctor` exit 3）、阶段机、合同校验、门引擎、判据锁、报告。
- 判据 41 条（U8/C15/S8/P10），`references/05-gates.md` 含旧 23 门**原文全录**与映射表。
- 5 个漫画模板、4 格样例 31/31/0、8 条负控。

### 与计划书不一致之处（显式披露）
| 编号 | 原设计 | 实现 | 为什么 |
|---|---|---|---|
| D1 | U1–U5 判图像产物 | `basis: image｜declared` 双态：P6 判声明物，P8 重跑判真图 | 计划书同时要求「P6 阶段未判定 0」，而那时还没有图 |
| D2 | 旧 G2–G5 待标定 → null；新表给了阈值 | `status_class: provisional`：阈内 PASS、越阈记 null+差值 | 未标定判红会误伤，判绿则假绿 |
| D3 | 旧 G13 人物框 150–300px、G14 气泡 80–100px | C2 只判重复主体；C3 气泡按比例（宽 15–55%、高 8–40%） | 绝对像素只在旧包那张 2480 宽样本上成立 |
| D5 | C6 依据旧 G17「装载率 ≤12% 暂定」 | 按计划书改「溢出率 = 0」硬门，装载率降为附加证据 | 否则 N2（60 字塞爆气泡）只得 null，负控抓不住 |
| D6 | 负控 10 条 | 0.1.0 先 8 条，0.2.0 补齐 N7/N8 | 无模板/无 qrcheck 时硬做只能假测 |
| D7 | 命令 11 条 | `plugin`/`serve` 返回 exit 2 并明说 M4 | 属插件联动阶段 |
| D8 | 目录树含 adapters/modules 等 | 只建实现的目录，不建空壳 | 空目录会让人以为能力已存在 |
