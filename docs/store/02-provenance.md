# 第三方来源与许可清单 · 给法务的尽调版

> 配套 `PROVENANCE.md`（11 条来源逐条台账）与 `NOTICE`。本文件是**面向买方尽调的汇总结论**，不改变原始台账的任何条目。

## 一句话结论

绘卷的 41 道判据与 18 个模板全部由本项目自行整理为数据与几何约束；对第三方资料**只吸收思想、未复制原文**；分发物内**不含**第三方原文、字体文件、模型权重、图片或二进制素材。

## 分发物边界

| 类别 | 是否随包分发 | 说明 |
|---|---|---|
| 第三方原文 | 否 | 只保留可判的约束条件与换算关系，不保留表述 |
| 字体文件 / 字形数据 | 否 | `U7` 只做系统字体探测与替代链，不内嵌字体 |
| 模型权重 / checkpoint | 否 | 本产品不推理、不出像素 |
| 图片 / 音频 / 视频 | 否 | `tools/license_scan.py` 把二进制扩展名列为可失败判据 |
| 第三方运行期依赖 | 否 | `pyproject.toml` 的 `dependencies = []`；Python 3.9+ 标准库即可跑完 P0–P6 |
| 可选依赖 | 仅开发期 | `image` = Pillow、`print` = reportlab/pypdf、`dev` = pytest/ruff，均不在运行期 |

## 许可一致性核对（v1.1.0 修复项）

| 位置 | v1.0.0 | v1.1.0 | 判定 |
|---|---|---|---|
| `LICENSE` | MIT 全文 | MIT 全文 | 一致 |
| `NOTICE` | MIT | MIT + 仓库地址 | 一致 |
| `pyproject.toml` 的 `license` | MIT | MIT | 一致 |
| `package.json` 的 `license` | MIT | MIT | 一致 |
| `huijuan.plugin.json` 的 `license.code` | **Apache-2.0（冲突）** | **MIT** | 已修复 |
| `README.md` / `COMMERCIAL.md` | MIT | MIT | 一致 |

`huijuan.plugin.json` 是可选的 provider 声明文件，v1.0.0 误写成 Apache-2.0，与主仓 MIT 冲突。v1.1.0 已统一为 MIT，并由 `tools/check_store.py` 纳入自动校验，防止回归。

## 来源台账摘要

完整 11 条见 `PROVENANCE.md`，每条含：来源标识、许可状态、吸收的思想、未复制原文的声明。其中 `S39`、`S71` 标注为「许可未声明」，本项目按**只留思想**处理：不引入其表述、不引入其代码、不引入其数据文件。

`tools/absorb_ledger.py --check` 会校验 11 条是否全部带「只吸收思想、未复制原文」标记；`tools/license_scan.py` 会校验第三方镜像标记、二进制混入与绝对路径。

## 著作权与双许可提示

MIT 授权永久、不可撤回。`v1.0.0` 已依 MIT 发布，任何后续版本都无法追溯收回该版本的权利。若未来要改用双许可或商业专有许可，只能从新主版本起生效，且需先确认全部代码著作权归属，并接受公开仓库中 MIT fork 继续存在的现实。**v1.1.0 不采用双许可。**

## 买方可直接引用的一段

> 本项目按 MIT 许可分发，不含第三方原文、字体、模型权重与二进制素材；运行期零第三方依赖。来源台账见 `PROVENANCE.md`，许可扫描与来源台账检查已纳入 CI，可复现命令为 `python tools/verify_all.py`。
