# 01 · 三张合同与字段表

机器可读真源在 `schemas/*.schema.json`；本文件说清每个字段谁用、缺了会怎样。

## §1 规格书 `spec.json`（唯一需求真值）

争议以它为准。agent 不得自行改画幅、改格数、改美术线。

| 字段 | 取值 | 缺了会怎样 |
|---|---|---|
| `title` | 标题 | 交付物无法归档 |
| `kind` | `comic / illust / poster / flyer` | 门组裁剪不了 |
| `size` | `{width,height}` 像素 | 编译无法进行 |
| `audience` | 受众一句话 | 文案与层级没有依据 |
| `hierarchy[]` | `{level, role, size_px, text?}` | P3/P4/P7 判不了 |
| `constraints[]` | 约束条目 | 负向词无处落 |
| `license_class` | `apache / community / research-only / custom` | U8 判不了 |
| `deliverables[]` | `png/pdf/pdf-print/html` | 导出规格不确定 |
| `colorspace` | `sRGB / CMYK` | U4/P9 判不了 |

三条纪律：① 改画幅 = 重排（C3 的框全部重算）；② `read_direction` 不推断，缺失即红；
③ `size_align` 来自工作流探测，不写死 16。

## §2 拆格表 `breakdown.json`

一格一条。字段分四组：身份与归属（`panel/role/beat_id/slot_kind`）、几何（由 `layout` 按模板生成）、
镜头语言（`shot_size/camera_height/shot_type/eyeline_y/horizon_y/motion_dir/surface_count/depth_layers`）、
人读与文字（`note` 中文一句话 / `desc` 英文喂模型 / `dialogue[]` 逐字原文）。

`note` 与 `desc` 必须分开：同一个字段既给人审又喂模型，必然二选一妥协。

## §3 门表 `gates/gate-pNNN.json`

| 字段 | 说明 |
|---|---|
| `criteria_digest` | 判据锁；与当前不一致 → 该门表标「判据已过期」 |
| `locked_at` | 生成时间 |
| `layers` | 本形态实跑的组（`u/c/s/p`） |
| `counts` | `expected / ran / undetermined / pass / retry / escalate / override` |
| `entries[]` | `{gate, group, verdict, evidence, attribution, status_class, round, override?}` |

`verdict ∈ PASS | RETRY | ESCALATE | null`。**null 不是绿。**
