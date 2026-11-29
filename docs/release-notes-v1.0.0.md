# 绘卷 1.0.0 · 静态图像与版面链路

**先钉三张合同（规格书 / 拆格表 / 门表），再按 P0–P9 推进；判不了记 `null`，不假绿。**

四类静态物料全链路可跑：**漫画 / 插画 / 海报 / 传单**。41 道可失败判据、18 个版面模板、4 个可跑样例，Python ≥3.9，**零第三方依赖**。

## 下载哪个

| 资产 | 用途 |
|---|---|
| `huijuan-skill-1.0.0.zip` | **推荐**。技能形态，解压即用（含 `SKILL.md` / 模板 / 判据 / 代码 / 样例 / bin） |
| `huijuan-1.0.0-py3-none-any.whl` | `pip install` 装成命令 |
| `SHA256SUMS` | 校验上面两个文件 |

```bash
# zip
unzip huijuan-skill-1.0.0.zip -d huijuan && cd huijuan
python -m huijuan --version
python -m huijuan run --project examples/comic-mini   # 应跑 31 / 实跑 31 / 未判定 0

# 或 wheel
pip install huijuan-1.0.0-py3-none-any.whl && huijuan --version

# 校验
sha256sum -c SHA256SUMS
```

## 这一版有什么

- **41 道判据**：U 文件与图元 8 · C 漫画面 15 · S 序列镜头 8 · P 物料 10；按形态裁剪（漫画 31 / 单格 23 / 插画 10 / 海报传单 18）。
- **18 个模板**：条漫 4/6/8 格、A4/B5 页漫、方图/4:5/16:9/A4 插画、A3/A2/竖屏/方图/4:3 海报、A5/A4/DL/三折页传单。
- **`null` 不是通过**：判不了的门显形为 `notJudgeable`，交付清单固定给「应跑 / 实跑 / 未判定」三数。
- **没有执行器也诚实**：`render` 只产任务包（`state=queued_text`），不写「已生成」。
- **10 条负控**证明门真的会红（gutter 太小、气泡塞爆、缺 CTA、二维码静区不足、许可越档……）。

## 已知限制（如实写）

- 出图未实测：本机无执行器，`render` 只到任务包。
- 印刷只到判据层：出血/安全区可算，CMYK/ICC 未做实测，打样仍需人工。
- 字形宽度是近似（CJK 1em / ASCII 0.5em），容量估算带 `approx: true`。

## 许可与来源

MIT（见 `LICENSE`）。第三方来源与「只吸收思想、未复制原文」的逐条说明见 `PROVENANCE.md`；可选商用授权见 `COMMERCIAL.md`。不含第三方原文、字体或模型权重。

## 自证

本仓 `python tools/verify_all.py` → **13/13 PASS**（41 单测 / 负控 10/10 / 验收 / 六道门 / 契约 / 打包 / 解压验货 / 产品一致性）。
