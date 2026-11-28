# 02 · 版式系统（槽位 / 坐标 / z 序 / 分层）

## §1 槽位是闭集

| 键 | 含义 |
|---|---|
| `F` | 格框本体（同时是 C10 的必填槽） |
| `S` / `S_2`… | 主体（角色或物件） |
| `TL` | 局部：手、衣袖、饰品、持物、出框局部 |
| `C` / `C_2`… | 文字：气泡、标牌、拟声块 |
| `L` | 光效 / 特效层 |
| `BG` | 背景板 / 场景层 |
| `QR` | 二维码（物料专用；P6 只认这个槽，不猜 `S_2`） |

正则约束：`^[A-Z]+(_[2-9][0-9]*)?$`（小写、中文、无编号的自由名一律报错）。
**每个元素必须挂 `panel` + `slot`**（C5），没有归属即红。

> `QR` 是 1.1.0 补进闭集的（CHANGELOG D10）：海报/传单必须有二维码位，
> 用普通槽位代替会让 P6 找不到判对象。

## §1b 单页物料：区域 → 槽位

插图/海报/传单没有「格」，模板给的是 `regions`，装配层把它们映射成槽位：

| 区域角色 | 槽位 | 说明 |
|---|---|---|
| `visual` | `BG`（+`S`） | 主视觉；`S` 是视觉区内的主体（内缩 6%），有 `subject_desc` 才生成 |
| `title` / `subtitle` / `body` / `body_2` / `cta` / `footer` | `C` / `C_2` / `C_3` / `C_4` / `C_5` / `C_6` | 文字块，内容来自 `breakdown.items` 的同名 role |
| `qr` | `QR` | 带 `qr{modules, quiet_zone_modules, ecc, payload}` |
| `logo` | `S_2` | 标志物 |

满版格 `bbox = [-bleed_px, -bleed_px, w+bleed_px, h+bleed_px]`，`bleed=true`——
所以 `bbox` 允许负坐标（合同层已放开 `minimum: 0`）。

## §2 坐标只允许单向

`归一化 0–1000（输入态） → 绝对像素 xyxy（落盘真值） → 中心化 yxyx（编译产物）`。
反向换算会累积取整误差。**落盘真值只能是整数绝对像素**；归一化出现在 `pages/*.json` 里直接判红（合同校验层挡住）。

`layout` 命令一次做两步：装配 `pages/pNNN.json`（abs/xyxy）+ 编译 `pages/pNNN.compiled.json`（abs_centralized/yxyx）。

## §3 读序 = 数组顺序

`read_direction` 必须显式（`rtl/ltr/ttb`）。`panel` 编号按读序从 1 起，与 `seq` 同值。
C7 只校验「格号连续 + 数组序自洽」，不建 DAG、不要求拓扑唯一（需推断的复杂版式记 null）。

## §4 z 序

有遮挡、叠格、破格、出血时必须写显式 `z`，同格内按绘制顺序单调递增。
**禁止用 y 坐标猜前后**。缺 `z` 时按槽位顺序（F→BG→S→TL→L→C）。

## §5 模板

`templates/<kind>/<id>.json`：

- 漫画：`canvas` `bleed_mm` `margin_px` `gutter_px` `safe_area` `slots[]`（id/box/z/capacity）`panels[]`（id/box/slots）`font_scale`。
- 插图/海报/传单：`canvas` `dpi` `bleed_mm` `bleed_px` `margin_px` `safe_mm` `regions[]`（id/box/z/role/capacity）`font_scale`，`panels` 为空。

模板**不含文案与提示词**——避免「有模板 = 有成品」的偷懒路径。
`init` 会把画布/dpi/出血/安全距/色彩从模板带出；`--size` 与模板画布不符直接拒绝（版面按错尺寸算等于白排）。
