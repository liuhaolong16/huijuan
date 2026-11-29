# 上架审核自查清单（提交前逐项打勾）

> 官方口径审核约 7 个工作日，走安全扫描 + AI 审核 + 人工抽检三关。提交期间不要反复改包重新上传，会打断流程。**第一版就要把触发条件、输出格式和显示名写死。**

## A. 包结构（解析失败高发区）

- [ ] zip 内**有且仅有一个**顶层目录 `huijuan/`，`SKILL.md` 位于该目录下。
- [ ] 子目录只用 `references/` `scripts/` `templates/` `assets/`（本项目用前三者 + `examples/`）。
- [ ] `SKILL.md` 存在且为合法 YAML frontmatter + Markdown 正文。
- [ ] 无空目录、无 `__pycache__`、无 `.git`、无 `dist/`、无 `node_modules/`。
- [ ] 无 `.png/.jpg/.ttf/.woff/.zip/.mp4` 等二进制素材（图标在开放平台后台单独上传，不放进技能包）。
- [ ] 包内无本机绝对路径、无盘符、无家目录路径、无本地文件协议串。
- [ ] 包内无密钥、token、凭据、私钥、`.env`。

## B. frontmatter（官方必填，缺一即解析失败）

- [ ] `name` = `huijuan`，与顶层目录名一致，纯 ASCII kebab-case。
- [ ] `display_name` = `绘卷`，`display_name_en` = `Huijuan`。
- [ ] 显示名**只含中英文、数字与连字符**：无空格、无 emoji、无标点（付费资产显示名解析后表单只读，改要重新打包）。
- [ ] `description` 写清用途与触发词，且 ≤240 字符（`tools/budget.py` 会判红）。
- [ ] `description_zh`、`description_en` 均已填。
- [ ] `version` = `1.1.5`，与 `VERSION` / `pyproject.toml` / `package.json` / `huijuan.plugin.json` 一致。
- [ ] 随包 `docs/store/` 内不出现「把旧版本当作当前版本」的写法（`tools/check_version_drift.py` 判红）；法律标的与版本号解耦。
- [ ] 文档里出现的 `python tools/<name>.py` 全部真实存在（`tools/check_doc_refs.py` 判红）。
- [ ] `author` 已填。
- [ ] `examples_zh` 与 `examples_en` 各 3 条，是用户会说的原话，不是功能列表。

## C. 内容与路由

- [ ] 「何时使用」写的是用户原话场景，不是特性罗列。
- [ ] 「何时不要使用」明确排除：视频剪辑、剧本正文、审美评判。
- [ ] 输出格式契约固定：三数（应跑 / 实跑 / 未判定）不可省略，`null` 不算通过。
- [ ] `render` 无执行器时只产任务包，不写「已生成」。
- [ ] 云端无 Python 的降级路径已写明，且输出格式与 CLI 一致。
- [ ] 长内容在 `references/`，`SKILL.md` ≤500 行（house ≤80 行，本版 79 行）。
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

## E. 付费设置（不可回头）

- [ ] 首次发布即选「付费」→「一次性付费」；**不选免费，不选按月**。
- [ ] 价格 `9`，为 1–9999 的整数，无小数。
- [ ] 已确认「付费方式发布后不支持修改」「免费资产不能转付费」。
- [ ] 详情页已写明 7 天无理由退款、同一资产最多退款 3 次。
- [ ] 收款账户已完成资料审核 + 微信签约（若后台要求「≥1 个过审资产」，先另发一个免费引流包）。

## F. 自动验收（一条命令）

```bash
python tools/check_store.py          # 上架材料门（43 项，含发布权威产物声明）
python tools/check_version_drift.py  # 随包文档版本漂移（19 项）
python tools/check_doc_refs.py       # 文档命令可执行性（13 项）
python tools/verify_skill.py         # skill-creator 写完自检清单（21 项）
python tools/verify_all.py           # 全量 19 项门（含平台包构建与干净环境验货）
python tools/build_market.py         # 生成平台专用 zip + SHA256SUMS
python tools/verify_market.py        # 干净目录解压验货（18 项判据）
```

全绿后再提交。`tools/check_store.py` 覆盖 A/B/D/E 中可自动判定的部分，`tools/check_version_drift.py` 与 `tools/check_doc_refs.py` 覆盖随包文档的版本与命令一致性，`tools/verify_skill.py` 覆盖 C 中的结构项，`tools/verify_market.py` 按买方环境复验包内事实；仍需人工过一遍的是语义与合规表述。

**发布后（不是发布前）**：
- [ ] SOP 已写明「以本地 `dist/` 为唯一权威产物」；自动发布流水线挂的是 CI 产物，须用本地四件（含 `SHA256SUMS`）`--clobber` 覆盖后才回比。wheel 非确定性构建，CI 清单与本地清单必然不一致。
- [ ] GitHub Release 资产挂完必须跑 `python tools/verify_release.py`，把资产下载回来逐件比对字节数与 sha256。历史事故：曾出现「上传成功但 zip 少 28 字节」，uploaded 状态不等于内容一致。
