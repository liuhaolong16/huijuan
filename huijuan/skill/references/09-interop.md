# 09 · 与插件 / 绘梦 / 小说线的接口

## §1 与 `aigc-plugin`（M4 才接线）

| 事 | 做法 |
|---|---|
| 插件侧入口 | `capabilities/huijuan.json` + `capabilities/handlers/huijuan.mjs`（M4） |
| handler 做什么 | 只做三件事：参数校验 → 起子进程调 `huijuan --json --no-plugin` → 包装输出 |
| 防循环 | ① handler 调技能强制 `--no-plugin`；② 技能回调插件只走 HTTP；③ 调用深度上限 1 层 |
| 技能侧发现 | `huijuan.plugin.json`（provider manifest）+ `huijuan.caps.json` |

本轮只落了 manifest 与 `doctor` 的探测/握手/降档，**没接 handler**（M4）。插件仓 `capabilities/` 路径属 M4 接线内容，不在本技能包内；随包只交付 `huijuan.plugin.json` 与 `huijuan.caps.json` 两份 provider manifest。

## §2 与 `huimeng`（动态影像）

分界：漫画页/插图/海报/传单归绘卷；要动、要声的短剧归绘梦。
交接契约：绘卷交 `pages/*.png` + `page.json`（含 `layout_signature`、`render` 声明、镜头字段）；
绘梦只读 `page.json` 的镜头字段，**不读绘卷内部状态**。

## §3 与 `novel-*`（小说线）

只读。绘卷不改小说正文/世界书/角色卡/伏笔台账。
`note` 的人话标准可借小说线的口径，但不回写。

## §4 执行器档位

`plugin`（插件接管）→ `local`（本地 ComfyUI HTTP / 外部 CLI）→ `text-only`（出任务包）。
降档一律写 `degradations[].reason`，**不报错退出**（退出码 3/4 均为非阻断）。
