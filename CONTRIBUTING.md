# 贡献指南

## 先跑一遍

```bash
python -m huijuan --version
python -m huijuan run --project examples/comic-mini     # 应跑 31 / 实跑 31 / 未判定 0
python tools/verify_all.py                              # 全量门，提交前必须全绿
```

零第三方运行依赖，Python 3.9+ 标准库即可。可选开发依赖：`pip install -e ".[dev]"`（pytest / ruff）。

## 三条不可协商的规则

1. **改阈值 = 改判据**。阈值只在 `huijuan/gates/*.json`，代码里不许出现硬编码阈值。改任一阈值：版本 `+0.0.1` → 旧门表标「判据已过期」→ `CHANGELOG.md` 记明改了什么、为什么。Agent 不得自行改阈值。
2. **`null` 不是通过**。交付清单固定给「应跑 / 实跑 / 未判定」三数。任何把判不了的门算作通过的改动直接拒绝。
3. **不假「已生成」**。没有出图执行器时 `render` 只产任务包（`state=queued_text`）。

## 变更类型与流程

| 变更 | 必须附带 |
|---|---|
| 判据阈值 / 门定义 | 版本递增、CHANGELOG、新增负控证明新门会红 |
| CLI 契约 / JSON 键 | 先改 `contracts/cli.schema.json`，让契约测试变红再改实现 |
| 模板几何 | 重跑 `tools/templates_index.py`，更新 `index.json` |
| 文档数字 | 跑 `tools/doc_drift.py`（文档声明必须等于磁盘事实） |
| 商店材料 / SKILL.md | 跑 `tools/check_store.py` |
| 第三方思想吸收 | 在 `PROVENANCE.md` 追加台账条目，写明「只吸收思想、未复制原文」 |

## 提交前清单

- [ ] `python tools/verify_all.py` 全绿。
- [ ] 负控 10/10 仍全红。
- [ ] 无二进制素材、无本机绝对路径、无密钥、无第三方原文。
- [ ] `python tools/sync_version.py --check` 版本四处一致。
- [ ] 新增的确定性问题写进了 `scripts/` 或 `tools/`，没有交给模型即兴发挥。
- [ ] `SKILL.md` 的 `description` ≤240 字符、`SKILL.md` ≤500 行、入口层 ≤60 KB（`tools/budget.py --strict`）。

## 关于上架资产

`docs/store/` 下的内容与付费设置属于发布侧资产。按平台现行规则，**付费方式一经发布不可修改、免费资产不能转付费**，所以任何改动 `01-listing.md` 价格或模式字段的 PR 都需要维护者明确确认，不要随手改。

## 行为准则

就事论事，结论先行、证据随后。报告问题请给路径 + 行号 + 可复现命令，不要只给形容词。
