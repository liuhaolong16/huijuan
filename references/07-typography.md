# 07 · 字体与排版下限

## §1 字号下限

| 形态 | 下限 | 判据 |
|---|---|---|
| 条漫 / 网漫（1080 宽基准） | 24 px（随画布宽度等比缩放） | C8 |
| 印刷正文 | 7 pt | P7 |
| 屏幕正文 | 16 px | P7 |

## §2 对比度

WCAG AA：正文 ≥ 4.5:1，大字（≥24px 或 ≥18.66px 粗体）≥ 3:1。
判据 C8 / P8。**没有声明前景/背景色对时记 null**，不许猜。

## §3 字体策略

- **只探测、不内嵌**（字体许可风险）。
- 替代链：思源黑体 → Noto Sans CJK SC → Source Han Sans SC → Microsoft YaHei → PingFang SC → sans-serif；
  思源宋体 → Noto Serif CJK SC → Source Han Serif SC → SimSun → Songti SC → serif。
- 探测不到时**不静默用默认字体**：必须把替代写进 `project.font_substitution`，否则 U7 红。
- 容量估算用**实际会用到的字号**（替代字体宽度不同，别拿声明字体估）。

## §4 标题

主标题 ≤ 2 行（P4），层级梯度 ≥ 1.4×（P3）。层级来自 `spec.hierarchy`，不由模板决定。
