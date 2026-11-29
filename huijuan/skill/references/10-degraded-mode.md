# 降级模式：没有 Python / 没有执行器时怎么跑

> 本文件只在「云端环境无法调用 CLI」时读取。输出格式与三数口径**不得改变**。

## 为什么需要这一节

开放平台的付费资产在云端运行并加密防护。运行环境可能没有 Python 3.9+，也可能不允许执行 `scripts/` 下的代码。绘卷的判据是**纯数据与几何约束**，不依赖模型推理，所以即使不能跑 CLI，也必须能给出同样诚实的结果。

## 0. 先读冻结基线

包根 `DEGRADED-BASELINE.json` 是四个随包演示样例的**逐门证据冻结副本**，由 `tools/freeze_baseline.py` 从 `python -m huijuan gate` 实跑导出；`tools/check_degraded_parity.py` 每次验收都会重跑 CLI 并逐门比对，判据或代码变化会判红并要求重新冻结，不会静默漂移。

**先判断当前任务是不是随包演示样例**：

- 是（`examples/comic-mini`、`illust-1`、`poster-a3`、`flyer-a5`）→ 直接进入**冻结回放**：按该样例的 `entries` 逐门输出 `gate | verdict | evidence | attribution | status_class`，三数直接取 `counts`，不重新计算、不凭记忆补写。四个样例的三数由此**确定性复现**：31/31/0、10/10/0、18/18/0、18/18/0。
- 不是（用户自己的项目）→ 走下面的**手工核验模式**，按门表现场判定，结果取决于输入，不得套用上表三数。

> 基线头部 `demo: true` 与 `demo_notice` 是强制标注：这些是演示数据，不是真实项目的评测成绩，不得作为效果宣传或成功记录（公约 2.5.1）。

这一节解决的是「降级模式下能否稳定复现三数」：对随包样例，答案来自**包内可自证的冻结证据 + 本地一致性门**，不需要先在平台云端实测一遍。诚实边界：它证明的是「降级回放与 CLI 同源」，不是「平台一定装了 Python」；云端是否有解释器由平台环境决定，与本判定路径无关。

**跨平台口径（已知且已声明）**：`evidence` 含宿主机环境量 —— U7 的字体名与命中方式（Windows `Microsoft YaHei` / Linux `Noto Sans CJK SC`）、U1 记录的文件字节数等。基线保留生成机器的完整原值供查阅；`tools/check_degraded_parity.py` 对 `counts` / `criteria_digest` / `gate` / `verdict` / `attribution` / `status_class` / 条目数**逐项严格比对**，对 `evidence` 只比「输出契约结构」（键集合 + 是否容器），不比数值与容器长度。CI 实测 U7 字体门的 evidence 连结构都随 OS 变化，故 U7 整门豁免结构比对（只要求非空 dict），其判定字段仍严格锁定，其余 40 门仍比键集合。判据、模板或代码漂移仍会判红，环境量不会造成假阳性。口径写在基线 `evidence_compare`，由第 32 条判据锁定；门的汇总行会列出红项名与差异键，便于 CI 定位。

## 探测顺序

1. 先试平台技能包入口：`python scripts/run.py doctor`。
2. 再试已安装包 / 源码树入口：`python -m huijuan doctor`。
3. 两者都不可用（命令不存在、解释器缺失、沙箱禁止执行）→ 进入降级路径，**不要报错退出，也不要假装跑过**。

`doctor` 返回退出码 3 属于**环境降级**，不是失败，P0–P6 仍可继续。

## 手工核验模式（用户自己的项目）

按以下顺序读包内文件，全部是纯 JSON / Markdown，不需要任何第三方库：

1. `templates/index.json` —— 选模板，取画布、dpi、出血、安全距、色彩空间。
2. `references/01-contracts.md`、`references/02-layout-system.md` —— 三张合同与版面字段口径。
3. `references/05-gates.md` 与 `scripts/huijuan/gates/*.json` —— 41 道门的阈值与判据定义；**阈值只认 JSON，不凭记忆**。每门的 `kinds`、`status_class`、`threshold`、`evidence`、`attribution` 都是声明式字段，可直接按表逐项查值。
4. `references/06-print.md`、`references/07-typography.md`、`references/08-licensing.md` —— 印前、字形容量、许可档位。
5. `references/03-prompt-rules.md` —— 双语提示词写法。
6. `DEGRADED-BASELINE.json` —— 取输出契约范例：逐门字段、三数口径、`criteria_digest` 形态。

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

- 随包四个演示样例：走冻结回放，三数固定为 31/31/0、10/10/0、18/18/0、18/18/0；`tools/check_degraded_parity.py` 保证基线与 CLI 逐门一致。
- 用户新项目：走手工核验，三数如实报出；若无法复现某个数，写出差异与原因，不要抹平。
- 两种模式的输出格式、三数口径、`ai_generated: true` 标识完全一致。
