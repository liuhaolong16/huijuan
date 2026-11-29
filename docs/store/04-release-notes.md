# Release Notes · 绘卷 1.1.0（2026-11-29）

**定位**：面向 WorkBuddy 开放平台上架的发行版。功能与 1.0.0 等价，**41 道判据与 18 个模板零改动**；变化集中在平台兼容、许可一致性与商业材料闭环。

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
