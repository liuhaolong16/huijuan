# 上架审核自查清单（提交前逐项打勾）

> 规则来源：官方《技能》`/docs/skill`、《收入变现》`/docs/monetization` 与《WorkBuddy 开放平台开发者公约（试行）》v1.0（2026-10-22）。
> 标注「实测口径」的条目来自第三方开发者复盘，**官方文档未载明**，以后台页面为准：审核含安全扫描、AI 审核与人工抽检，处理时限口径约 7 个工作日。
> 提交期间不要反复改包重新上传，会打断流程。**第一版就要把触发条件、输出格式和显示名写死。**

## A. 包结构（解析失败高发区）

- [ ] zip 内**有且仅有一个**顶层目录 `huijuan/`，`SKILL.md` 位于该目录下。
- [ ] 子目录只用 `references/` `scripts/` `templates/` `assets/`（本项目用前三者 + `examples/`）。
- [ ] `SKILL.md` 存在且为合法 YAML frontmatter + Markdown 正文。
- [ ] 无空目录、无 `__pycache__`、无 `.git`、无 `dist/`、无 `node_modules/`。
- [ ] 无 `.png/.jpg/.ttf/.woff/.zip/.mp4` 等二进制素材（图标在开放平台后台单独上传，不放进技能包）。
- [ ] 包内无本机绝对路径、无盘符、无家目录路径、无本地文件协议串。
- [ ] 包内无密钥、token、凭据、私钥、`.env`。
- [ ] **提交包不含 `docs/store/` 六份内部上架材料**（仓库保留，由 `tools/build_market.py` 排除；公约 2.1.2「不得提交无关材料」）。
- [ ] 包内含 `RUNNING.md`，且 `COMMERCIAL.md` / `SKILL.md` 对它的引用不是死链。

## B. frontmatter（官方必填，缺一即解析失败）

- [ ] `name` = `huijuan`，与顶层目录名一致，纯 ASCII kebab-case。
- [ ] `display_name` = `绘卷-海报条漫排版与印前检查`，`display_name_en` = `Huijuan-Poster-Comic-Layout-Print-Check`。
- [ ] 显示名**只含中英文、数字与连字符**：无空格、无 emoji、无标点（付费资产显示名解析后表单只读，改要重新打包）。
- [ ] **显示名体现具体任务 / 服务对象 / 适用场景**（公约 2.2.1）：品牌词「绘卷」之后必须跟具体服务方向，不得只留品牌词。
- [ ] `description` 写清用途与触发词，且 ≤240 字符（`tools/budget.py` 会判红）。
- [ ] `description_zh`、`description_en` 均已填；按公约 2.2.3 分别写明**服务对象、核心能力、适用场景、主要交付结果**，不用「专业 / 全面 / 智能」等泛化词。
- [ ] `version` = `1.1.11`，与 `VERSION` / `pyproject.toml` / `package.json` / `huijuan.plugin.json` 一致。
- [ ] 仓库内 `docs/store/` 不出现「把旧版本当作当前版本」的写法（`tools/check_version_drift.py` 判红）；法律标的与版本号解耦；这六份内部材料**不进提交包**。
- [ ] 文档里出现的 `python tools/<name>.py` 全部真实存在（`tools/check_doc_refs.py` 判红）。
- [ ] `author` 已填且真实可对应（当前为 GitHub 账号 ID `liuhaolong16`）。公约 2.1.1 要求的是**主体信息真实、有效、及时更新**，并未要求包内 `author` 与后台认证主体显示名逐字一致；后台展示信息按真实主体填写、不与资产名称混淆即可（2.2.1 / 2.2.4）。
- [ ] `examples_zh` 与 `examples_en` 各 3 条，是用户会说的原话，不是功能列表。

## C. 内容与路由

- [ ] 「何时使用」写的是用户原话场景，不是特性罗列。
- [ ] 「何时不要使用」明确排除：视频剪辑、剧本正文、审美评判。
- [ ] 输出格式契约固定：三数（应跑 / 实跑 / 未判定）不可省略，`null` 不算通过。
- [ ] `render` 无执行器时只产任务包，不写「已生成」。
- [ ] 云端无 Python 的降级路径已写明，输出格式与三数口径和 CLI 一致（`references/10-degraded-mode.md`）。
- [ ] 包根 `DEGRADED-BASELINE.json` 随包：四样例冻结逐门证据，三数 31/31/0 等可确定性回放；头部标 `demo: true` 与演示数据说明（公约 2.5.1，不得冒充真实结果）。
- [ ] `tools/check_degraded_parity.py` 已纳入全量总检：重跑 CLI，判定字段与 `criteria_digest` 严格比对、`evidence` 只比输出契约结构且 U7 环境豁免（口径写在基线 `evidence_compare`），判据或代码漂移即判红、基线须重新冻结。
- [ ] `RUNNING.md` 写明运行条件与依赖、权限与写入范围、默认不外联、数据类别 / 用途 / 接收方 / 保留安排、测试方式、收费与额外费用（公约 2.1.2 / 2.3.2 / 2.8.2）。
- [ ] 长内容在 `references/`，`SKILL.md` ≤500 行（house ≤80 行）。
- [ ] `SKILL.md` 第 9 节有「按需加载」导航表，11 篇 references 全部被引用、无孤儿（`tools/verify_skill.py` 判红）。
- [ ] `SKILL.md` 里的阈值路径按形态区分：平台包 `scripts/huijuan/gates/`、开发者包 `huijuan/gates/`。
- [ ] `SKILL.md` + `references/` 合计 ≤60 KB。

## D. 许可与来源（法务尽调）

- [ ] `LICENSE` 为 MIT 全文、`NOTICE` 存在、`PROVENANCE.md` 存在且 ≥8 条来源。
- [ ] 所有声明许可的位置一致：`pyproject.toml` / `package.json` / `huijuan.plugin.json` 均为 MIT。
- [ ] `repository.url` 为真实仓库 `https://github.com/liuhaolong16/huijuan`，无 `example.invalid` 之类占位符。
- [ ] 第三方来源逐条标「只吸收思想、未复制原文」，无镜像标记。
- [ ] 不含字体、模型权重、第三方原文、图片素材。
- [ ] 详情页明示「源码可免费获取，付费不是买功能独占权」。
- [ ] 付费标的只写「免配环境的即用交付 / 版本维护 / 商用合规台账」，**不把平台提供的云端运行、统一退款列成本资产另行收费的内容**（公约 2.3.2 / 2.5.1）。
- [ ] 详情页与 `COMMERCIAL.md` 已按公约 2.6.2 写明**分开交付的必要性及实际差异**；平台内本开发者只有 1 个绘卷资产，不重复铺量。2.6.2 末句「共用品牌、模板、代码或接口，不影响其分别提交有独立服务价值的资产」为直接依据。
- [ ] 差异是**实体文件而非仅改价格**：`PLATFORM-DELIVERY.md`（交付清单 / 必要性 / 实际差异 / 商用台账 / 版本维护）与 `DEGRADED-BASELINE.json` 只在市场包；源码仓无 `PLATFORM-DELIVERY.md` 成品（`tools/check_store.py` 判红）。

## E. 付费设置（不可回头）

- [ ] 首次发布即选「付费」→「一次性付费」；**不选免费，不选按月**。
- [ ] 价格 `9`，为 1–9999 的整数，无小数。
- [ ] 已确认「付费方式发布后不支持修改」「免费资产不能转付费」。
- [ ] 详情页已写明 7 天无理由退款、同一资产最多退款 3 次。
- [ ] 收款账户已完成资料审核 + 微信签约（若后台要求「≥1 个过审资产」，按页面提示补正，另发独立资产；不得改名或镜像本资产绕过）。
- [ ] 后台已上传**图形图标**：非纯文字、不与同一开发者其它资产重复、有合法使用依据（公约 2.2.2）。
- [ ] 开发者认证主体信息真实、有效、及时更新；后台展示信息不与资产名称混淆，无误导性主体表述（公约 2.1.1 / 2.2.1 / 2.2.4）。

## F. 自动验收（一条命令）

```bash
python tools/check_store.py          # 上架材料门（48 项，含开发者公约语义条款）
python tools/check_version_drift.py  # 随包文档版本漂移（19 项）
python tools/check_doc_refs.py       # 文档命令可执行性（15 项）
python tools/verify_skill.py         # skill-creator 写完自检清单（21 项）
python tools/verify_all.py           # 全量 19 项门（含平台包构建与干净环境验货）
python tools/build_market.py         # 生成平台专用 zip + SHA256SUMS
python tools/verify_market.py        # 干净目录解压验货（20 项判据）
```

全绿后再提交。`tools/check_store.py` 覆盖 A/B/D/E 中可自动判定的部分与公约语义条款，`tools/check_version_drift.py` 与 `tools/check_doc_refs.py` 覆盖随包文档的版本与命令一致性，`tools/verify_skill.py` 覆盖 C 中的结构项，`tools/verify_market.py` 按买方环境复验包内事实；仍需人工过一遍的是语义与合规表述、认证签约与图标上传。

**发布后（不是发布前）**：
- [ ] SOP 已写明「以本地 `dist/` 为唯一权威产物」；自动发布流水线挂的是 CI 产物，须用本地四件（含 `SHA256SUMS`）`--clobber` 覆盖后才回比。wheel 非确定性构建，CI 清单与本地清单必然不一致。
- [ ] GitHub Release 资产挂完必须跑 `python tools/verify_release.py`，把资产下载回来逐件比对字节数与 sha256。历史事故：曾出现「上传成功但 zip 少 28 字节」，uploaded 状态不等于内容一致。
