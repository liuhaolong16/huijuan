# 04 · 模型与许可（三档 + 渲染声明）

## §1 许可三档

| 档 | 含义 | 能进交付吗 |
|---|---|---|
| `apache` | 无条件可商用 | 能 |
| `community` | 有营收门槛（如 <1m USD） | 能，但必须记营收档；越档即失效 |
| `research-only` | 只能试验 | **不能**进商业稿（U8 红 / E_LICENSE） |
| `custom` | 另行约定 | 按约定，须留证据 |

## §2 渲染声明 `render`（C12 判五字段）

| 字段 | 必填 | 例 |
|---|---|---|
| `model_id` | 是 | `moss-image` / `qwen-image-2.1` / `z-image-turbo` |
| `variant` | 是 | `bf16` / `int8-convrot` / `gguf-q8` |
| `seed` | 是 | 复现的最低要求 |
| `license_class` | 是 | 见 §1 |
| `size` | 是 | `1080x1920` |

可选：`colorspace`（U4 判）、`has_alpha`（U5 判）、`state`（`queued_text` / `done`）。

## §3 为什么 render 不进 layout_signature

签名十项记的是**版面语言**，`render` 记的是**生产条件**。混在一起，"版式改了"与"换了模型"
在统计里就分不开，跨集比较直接失效。统计按 `model_id` 分组，不同模型的成品率不得合并。

## §4 本机口径

`doctor` 只报「有没有执行器、能不能连」，**不替你选模型**；模型清单来自插件或本地配置。
M1–M3 不含出图执行，`render` 在无执行器时产任务包（`state=queued_text`）。
