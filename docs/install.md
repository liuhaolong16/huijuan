# 安装与首次运行

## 1. 依赖

- Python **3.9+**，零第三方依赖即可跑 P0–P6。
- 可选：`[image]`（Pillow，图像增强探测）、`[print]`（reportlab/pypdf，PDF 导出，M5）、`[dev]`（pytest/ruff）。

## 2. 三种安装

| 方式 | 命令 | 适用 |
|---|---|---|
| git clone | `git clone <repo> ~/skills/huijuan` | 跟更新 |
| zip | 解压到技能根，目录名 `huijuan` | 非技术用户、内网 |
| pipx | `pipx install .` | 想要全局 `huijuan` 命令 |

## 3. 第一条命令

```bash
python bin/huijuan.py doctor
```

它会报：`mode`（plugin/local/standalone）、缺什么、怎么补。**退出码 3 不是失败**——意思是「已降级，仍可用」。

## 4. 常见问题

| 现象 | 处理 |
|---|---|
| `mode=standalone` | 正常。要出像素需插件或配 `HUIJUAN_COMFY_URL` |
| 字体 `missing` | 装 Noto CJK，或在 `project.json` 写 `font_substitution`（U7 要求留痕） |
| `render` 只出任务包 | 无执行器时的正确行为：`state=queued_text`，不算完成出图 |
