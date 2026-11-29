## 改了什么

一句话结论 + 涉及路径。

## 为什么

关联问题或判据编号。

## 变更类型

- [ ] 判据阈值 / 门定义（需版本 `+0.0.1` + CHANGELOG + 新增负控）
- [ ] CLI 契约 / JSON 键（需先改 `contracts/cli.schema.json`）
- [ ] 模板几何（需重跑 `tools/templates_index.py`）
- [ ] 文档 / 商店材料（需跑 `tools/doc_drift.py` 与 `tools/check_store.py`）
- [ ] 第三方思想吸收（需追加 `PROVENANCE.md` 台账）

## 自检

- [ ] `python tools/verify_all.py` 全绿
- [ ] 负控 10/10 仍全红
- [ ] `python tools/sync_version.py --check` 通过
- [ ] 无二进制素材、无本机绝对路径、无密钥、无第三方原文
- [ ] `tools/budget.py --strict` 通过

## 三条红线复核

- [ ] `null` 仍不算通过，三数仍固定输出
- [ ] 无执行器时 `render` 仍只产任务包，不写「已生成」
- [ ] 产物仍不越出项目根
