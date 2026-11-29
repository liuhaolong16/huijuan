# Release Notes · 绘卷 1.1.5（2026-11-29）

**定位**：面向 WorkBuddy 开放平台上架的当前推荐版本。功能与此前版本等价，**41 道判据 / 18 模板 / CLI 契约 / ¥9 一次性买断全部零改动**；本版只补发布 SOP 的权威产物约定与两处镜像同步。

## 1.1.5 相对上一版的变化

| 项 | 上一版 | 1.1.5 |
|---|---|---|
| 权威产物定义 | SOP 只要求「上传后下载比对」，未写明以哪份产物为基准 | 第 3 节明确「本地 `dist/` 为唯一权威产物」，第 7 节给出四件 `--clobber` 覆盖动作 |
| 门禁覆盖 | 上架门 42 项，不检查 SOP 是否声明权威产物 | `tools/check_store.py` 新增 1 项（42 → 43） |
| 两处镜像 | 产品仓与插件技能目录停留在旧版本，`sync_product --check` 报漂移 | 用项目自带脚本同步到当前真源，产品仓门由 SKIP 转 PASS |

**买方可见变化**：随包 SOP 与审核清单文字变更；判据、模板、CLI 契约、价格（¥9 一次性买断）完全不变。

---

## 以下为 1.1.4 发行说明（历史）

**定位**：功能与此前版本等价，41 道判据 / 18 模板 / CLI 契约 / ¥9 一次性买断零改动；该版只修随包交付文档的版本漂移、同类死指针，并把「上传后下载比对哈希」固化成门。

## 1.1.4 相对上一版的变化

| 项 | 上一版 | 1.1.4 |
|---|---|---|
| 随包法律文本 | 标的写死为旧版本号，与实际交付版本不符 | 标的与版本号解耦（以平台上架的当前版本为准），不再随补丁版本改动法律文本 |
| 随包 Release Notes | 标题为旧版本存档 | 更新为当前版本，旧版发行说明归入历史段落 |
| 文档死指针 | `docs/gates-howto.md` 仍教用户执行不存在的脚本 | 改为 `huijuan report`，实现见 `huijuan/core/digest.py` |
| 版本一致性门 | 只覆盖四处，随包文档靠手工同步 | 新增 `tools/check_version_drift.py`（锚点 + 正文扫描） |
| 文档命令门 | 无 | 新增 `tools/check_doc_refs.py`，断言文档里的 `python tools/<name>.py` 真实存在 |
| 发布资产校验 | 只有本地 `sha256sum -c`，上传后不回比 | 新增 `tools/verify_release.py`，下载 Release 资产逐件比对字节数与哈希 |
| 全量总检 | 17 项 | 19 项（新增上述两道门） |

**买方可见变化**：随包文档版本与包一致，判据、模板、CLI 契约、价格（¥9 一次性买断）完全不变。

---

## 以下为 1.1.2 发行说明（历史）

**定位**：功能与 1.1.1 等价，41 道判据 / 18 模板 / CLI 契约 / ¥9 一次性买断零改动；该版只修 CI 跨平台红灯。

## 1.1.2 相对 1.1.1 的变化

| 项 | 1.1.1 | 1.1.2 |
|---|---|---|
| Python 3.9 兼容 | 10 处 `write_text(newline=...)` 在 3.9 抛 TypeError，连锁 8 个单测 FAIL | 改 `write_bytes`，AST 全仓扫描 0 处残留 |
| U7 字体门 | 三个样例未声明替代链，Linux 上判 RETRY，ubuntu/3.12 与 3.13 各挂 3 项 | 补 `font_substitution`，判据跨主机一致；负控 N10 仍全红 |
| 路径泄漏门 | 误扫运行时产物，windows/3.12 与 3.13 验收红 | 跳过运行时产物，并在失败时转发命中详情 |
| CI 状态 | release 与 ci 均 failure | 由本版流水线复核 |

**买方可见变化**：无。三数仍为 31/31/0、10/10/0、18/18/0、18/18/0，负控 10/10，价格不变。

---

## 以下为 1.1.1 发行说明（历史）

**定位**：功能与 1.0.0 / 1.1.0 等价，41 道判据与 18 个模板零改动；1.1.1 只补技能结构与验货覆盖，价格与付费方式不变。

## 1.1.1 相对 1.1.0 的变化（本次完善）

| 项 | 1.1.0 | 1.1.1 |
|---|---|---|
| references 导航 | 11 篇仅 2 篇被 `SKILL.md` 引用 | 新增第 9 节按需加载表，11/11 全部按阶段映射，无孤儿 |
| 阈值路径表述 | 统一写 `gates/*.json`，与平台包实际路径不符 | 按形态区分 `scripts/huijuan/gates/` 与 `huijuan/gates/` |
| 技能自检 | 无 | 新增 `tools/verify_skill.py`（21 项，对应 skill-creator 写完自检清单），接入总检与 CI |
| 平台包验货 | 5 项 | 18 项（10 组），新增 name/目录、版本一致、唯一 `SKILL.md`、references 全覆盖、双份 templates 字节一致、包内无路径凭据、run.py 幂等 |
| 上架材料门 | 36 项，只扫 3 个来源文件的引用 | 42 项，扫 9 个来源（含 docs/store 内部互引） |
| 全量总检 | 14 项，不含平台包构建与验货 | 17 项，把 build_market + verify_market 纳入 |
| SHA256SUMS | 纳入 dist 下所有文件，旧版本残留会混入 | 只纳入当前版本产物 |
| 商店文案 | 「9 篇参考文档」 | 修正为 11 篇 |

**买方可见变化**：包内 `SKILL.md` 多了一节按需加载导航表；判据、模板、CLI 契约、价格（¥9 一次性买断）完全不变。

---

## 以下为 1.1.0 发行说明（历史）

## 为什么是 1.1.0 而不是 2.0.0

无破坏性变更：CLI 契约、退出码、JSON 键、判据阈值、模板几何全部未动。按语义化版本，新增平台元数据与文档属于向后兼容的功能补充。

## 变更清单

### P0 · 平台兼容（阻断上架的硬伤）

| 项 | 1.0.0 | 1.1.0 |
|---|---|---|
| `SKILL.md` frontmatter | 3 字段（name / version / description） | 补齐官方必填：`display_name`、`display_name_en`、`description_zh`、`description_en`、`author`，并补 `examples_zh/en` 各 3 条 |
| 触发描述 | 特性描述 | 改为「当用户…时使用 / 不适用于…」，含用户原话触发词 |
| 输出格式 | 散落在正文 | 固定为「交付清单」契约：三数 + 逐门证据 + 未判定原因 + `ai_generated: true` |
| 云端运行 | 依赖本地 Python，无降级路径 | 新增 `references/10-degraded-mode.md`：无 Python 时按判据 JSON 手工核验，输出格式与三数口径不变 |
| 上架 zip | 平铺，无顶层技能目录 | 新增 `tools/build_market.py`，产出 `{skill-name}/` 顶层结构，符合官方技能基础结构 |

### P0 · 许可与来源一致性

| 项 | 1.0.0 | 1.1.0 |
|---|---|---|
| `huijuan.plugin.json` 的 `license.code` | `Apache-2.0`，与 MIT 主仓冲突 | `MIT` |
| `huijuan.plugin.json` 版本 | `1.1.0`，与项目 `1.0.0` 不一致 | 纳入版本一致性校验 |
| `package.json` 的 `repository.url` | `example.invalid` 占位符 | 真实仓库地址 |
| `pyproject.toml` | 无项目 URL | 补 Homepage / Repository / Issues / Changelog |
| 商用材料 | `COMMERCIAL.md:39` 与 `README.md:93` 引用 `docs/store/` 四个不存在的文件 | 四个文件已落地，另补审核自查与发布 SOP |

### P1 · 工业级工程

- 新增 `tools/check_store.py`：可失败地校验官方 frontmatter 必填字段、显示名字符集、商店材料无断链、canonical URL 唯一、价格整数区间、无密钥与绝对路径；纳入 `tools/verify_all.py`。
- 新增 `SECURITY.md`（漏洞披露与响应时限）、`CONTRIBUTING.md`（判据变更规则）、`SUPPORT.md`（社区与付费买家渠道）。
- 新增 `.github/workflows/release.yml`：打 tag 自动构建 zip / wheel / SHA256SUMS 并创建 Release。
- CI 矩阵补 Python 3.13，并新增一道总检步骤。

### 商业模式

采用「同源不同交付」：GitHub 保留 MIT 全功能，平台付费资产为 **¥9 一次性买断**，卖云端即用、维护与合规台账，不删功能、不做 DRM。定价与退款规则见 `COMMERCIAL.md`。

## 未变化 / 已知限制（如实写）

- 出图未实测：无执行器，`render` 只到任务包（`state=queued_text`）。
- 印刷只到判据层：出血/安全区可算，CMYK/ICC 未做实测，打样仍需人工。
- 字形宽度是近似（CJK 1em / ASCII 0.5em），容量估算带 `approx: true`。
- 云端沙箱能否执行 `scripts/` 尚无平台侧实测记录；降级模式即为该风险的兜底。

## 自证

`python tools/verify_all.py` 全量通过（见交付报告）；四个样例三数仍为 31/31/0、10/10/0、18/18/0、18/18/0。
