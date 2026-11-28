# 绘卷 huijuan

静态图像与版面链路：**漫画 / 插画 / 海报 / 传单**。
自带 **41 道判据**与 **18 个模板**，零第三方依赖；有插件时升档，没插件也能跑完 P0–P6，产出「提示词 + 版式 + 任务包」。

## 安装（三法）

```bash
# 1) 源码/技能目录直接用（不需要安装）
python -m huijuan --version

# 2) 装成命令
pipx install .        # 或 pip install .

# 3) 只要 Node 入口（技能商店形态）
node bin/huijuan.mjs version     # 不需要 Python；其余命令会转发给 python -m huijuan
```

`doctor` 永远是第一条命令：它报「在哪一档、缺什么、怎么补」，缺东西时退出码 3 但**不阻断**。

## 四类形态（4 个可跑样例）

```bash
python -m huijuan init --name 我的漫画 --kind comic  --template comic/strip-4
python -m huijuan init --name 我的插画 --kind illust --template illust/square-1080
python -m huijuan init --name 我的海报 --kind poster --template poster/a3-portrait
python -m huijuan init --name 我的传单 --kind flyer  --template flyer/a5-portrait
```

`init` 从模板带出画布、dpi、出血、安全距、色彩空间（打印稿默认 300dpi + 3mm 出血 + CMYK，屏幕稿 sRGB）。
`--size` 可省；填了必须与模板画布一致，否则直接拒绝——版面按错尺寸算等于白排。

之后五条命令对四类形态完全一致：

```bash
python -m huijuan spec      --project <项目>
python -m huijuan breakdown --project <项目>     # 漫画出格；单页出「条目+主视觉(+二维码)」
python -m huijuan layout    --project <项目> --page p001
python -m huijuan prompt    --project <项目> --page p001
python -m huijuan gate      --project <项目> --page p001
python -m huijuan render    --project <项目> --page p001 --confirm   # 无执行器 → 任务包
python -m huijuan export    --project <项目> --format html
```

## 一条命令看门禁三数

```bash
python -m huijuan run --project examples/comic-mini   # 应跑 31 / 实跑 31 / 未判定 0
python -m huijuan run --project examples/illust-1    # 应跑 10 / 实跑 10 / 未判定 0
python -m huijuan run --project examples/poster-a3   # 应跑 18 / 实跑 18 / 未判定 0
python -m huijuan run --project examples/flyer-a5    # 应跑 18 / 实跑 18 / 未判定 0
```

## 模板（18 个，纯几何，清单见 `templates/index.json`）

| 类 | 模板 | 画布 |
|---|---|---|
| 漫画 | `comic/strip-4` `strip-6` `strip-8` `page-a4-4` `page-b5-6` | 1080×1920 / 2880 / 3840 / A4@300 / B5@300 |
| 插画 | `illust/square-1080` `portrait-4x5` `wide-16x9` `a4-print` | 方图 / 4:5 / 16:9 / A4 可印 |
| 海报 | `poster/a3-portrait` `a2-portrait` `story-1080x1920` `square-1080` `social-1080x1440` | A3 / A2 / 竖屏 / 方图 / 4:3 社媒 |
| 传单 | `flyer/a5-portrait` `a4-portrait` `dl-card` `trifold-a4-landscape` | A5 / A4 / DL 长条 / 三折页 |

海报与传单模板自带二维码区（静区 4 模块）、CTA 区、页脚；`gate` 的 P5/P6 判这两件事。

## 自测与门（交付前必跑）

```bash
python -m unittest discover -s tests          # 36 项单元测试
python tests/negcontrol/run_all.py            # 10 条负控必须全红（门真的会响）
python tests/acceptance.py                    # 四件交付 + 四形态 + 负控，逐条取证
python tools/budget.py --strict               # 预算：description/入口/SKILL 行数/references
python tools/doc_drift.py                     # 文档数字 == 磁盘事实
python tools/license_scan.py                  # 0 二进制、0 盘符、MIT+NOTICE+PROVENANCE
python tools/templates_index.py --check       # 模板索引未过期
python tools/sync_version.py --check          # 版本四处一致
```

## 目录速览

| 路径 | 作用 |
|---|---|
| `huijuan/` | Python 包（唯一顶级包）：`core` 探测/阶段/合同/门/报告，`tools` 计算，`skill/` 技能内容 |
| `huijuan/gates/*.json` | **唯一阈值来源**（代码零阈值） |
| `huijuan/skill/templates/` | 18 个模板 + 生成的 `index.json` |
| `huijuan/skill/references/` | 旧 23 门原文 + 新 41 门映射、合同、版式、提示词、模型、印前、字体、许可、接口 |
| `bin/huijuan.mjs` | Node 包装（商店/插件入口；`version` 不需要 Python） |
| `tests/` `examples/` `docs/` | 测试、四个样例、安装与判据说明 |
| `tools/` | 开发门：预算、漂移、许可、索引、版本、产品同步、插件镜像、分发 |

## 许可

MIT（见 `LICENSE`）。第三方来源与「只吸收思想、未复制原文」的逐条说明见 `PROVENANCE.md`；
不内嵌字体、不提供模型权重。商用授权为可选项（见 LICENSE 末节与 `docs/store/03-license-commercial.md`）。
