# 降级模式：没有 Python / 没有执行器时怎么跑

> 本文件只在「云端环境无法调用 CLI」时读取。输出格式与三数口径**不得改变**。

## 为什么需要这一节

开放平台的付费资产在云端运行并加密防护。运行环境可能没有 Python 3.9+，也可能不允许执行 `scripts/` 下的代码。绘卷的判据是**纯数据与几何约束**，不依赖模型推理，所以即使不能跑 CLI，也必须能给出同样诚实的结果。

## 探测顺序

1. 先试平台技能包入口：`python scripts/run.py doctor`。
2. 再试已安装包 / 源码树入口：`python -m huijuan doctor`。
3. 两者都不可用（命令不存在、解释器缺失、沙箱禁止执行）→ 进入**手工核验模式**，不要报错退出，也不要假装跑过。

`doctor` 返回退出码 3 属于**环境降级**，不是失败，P0–P6 仍可继续。

## 手工核验模式

按以下顺序读包内文件，全部是纯 JSON / Markdown，不需要任何第三方库：

1. `templates/index.json` —— 选模板，取画布、dpi、出血、安全距、色彩空间。
2. `references/01-contracts.md`、`references/02-layout-system.md` —— 三张合同与版面字段口径。
3. `references/05-gates.md` 与 `scripts/huijuan/gates/*.json` —— 41 道门的阈值与判据定义；**阈值只认 JSON，不凭记忆**。
4. `references/06-print.md`、`references/07-typography.md`、`references/08-licensing.md` —— 印前、字形容量、许可档位。
5. `references/03-prompt-rules.md` —— 双语提示词写法。

## 判定规则（与 CLI 完全一致）

- `status_class = frozen`：可判且越阈 → 判红，写清实测值与阈值。
- `status_class = provisional`：越阈 → 记 `null` 并给出差值，不判绿也不判红。
- `status_class = uncalibrated`：恒 `null`，写明「为什么判不了」。
- **判不了就记 `null`。`null` 不是通过。** 严禁用「看起来没问题」补位。
- 按形态裁剪门数：漫画 ≥2 格 31、单格 23、插画 10、海报/传单 18。

## 输出（固定，不得省略）

```text
运行模式：manual-degraded（原因：…）
应跑 N / 实跑 M / 未判定 K
判据逐条：门号 | 状态 | 证据 | attribution
未判定项：逐条写明原因
```

`实跑` 只统计真正拿到证据的门；手工模式下若全部判据都能读到实测值，`实跑` 才等于 `应跑`。**不许为了让三数好看而把 `null` 计入通过。**

## 没有执行器时

`render` 只产任务包，`state = queued_text`，**不写「已生成」**：本产品不含模型权重，不直接产出像素。任务包里必须包含双语提示词、画布参数与 seed 占位，供下游执行器消费。

## 验收

无论走 CLI 还是手工模式，四个样例的三数口径一致：漫画 31/31/0、插画 10/10/0、海报 18/18/0、传单 18/18/0。若手工模式无法复现某个数，如实写出差异与原因，不要抹平。
