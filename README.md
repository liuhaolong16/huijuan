# 绘卷 huijuan

静态图像与版面链路：**漫画格序 / 单图插图 / 海报 / 传单**。
自带 41 道判据与工具，零第三方依赖；有插件时升档，没插件也能跑完 P0–P6 出「提示词 + 版式 + 任务包」。

## 安装（三法）

```bash
# 1) 放进技能根
git clone <repo> ~/skills/huijuan

# 2) 解压到技能根，目录名保持 huijuan

# 3) 想要全局命令
pipx install .
```

装完第一步永远是 `huijuan doctor`——它会告诉你「在哪一档、缺什么、怎么补」。

## 四种形态都能跑

```bash
# 漫画（4 格条漫）
python bin/huijuan.py init --name 我的漫画 --kind comic --template comic/strip-4
# 插图（社媒方图）
python bin/huijuan.py init --name 我的插画 --kind illust --template illust/square-1080
# 海报（A3 印刷：300dpi + 3mm 出血 + 2 条 CMYK 假设）
python bin/huijuan.py init --name 我的海报 --kind poster --template poster/a3-portrait
# 传单（A5 印刷）
python bin/huijuan.py init --name 我的传单 --kind flyer --template flyer/a5-portrait
```

`init` 会把画布、dpi、出血、安全距、色彩空间**从模板带出来**（打印稿默认 CMYK，屏幕稿默认 sRGB）。
`--size` 可省；填了就必须与模板画布一致，否则直接拒绝（防止版面按错尺寸算）。

之后五条命令对所有形态一致：

```bash
huijuan spec      --project <项目>
huijuan breakdown --project <项目>          # 出骨架：漫画=格；单页=条目+主视觉(+二维码)
huijuan layout    --project <项目> --page p001
huijuan prompt    --project <项目> --page p001
huijuan gate      --project <项目> --page p001
huijuan render    --project <项目> --page p001 --confirm   # 无执行器 → 任务包
huijuan export    --project <项目> --format html
```

## 自带样例（一条命令看到门禁三数）

```bash
python bin/huijuan.py run --project examples/comic-mini   # 应跑 31 / 实跑 31 / 未判定 0
python bin/huijuan.py run --project examples/poster-a3    # 应跑 18 / 实跑 18 / 未判定 0
python bin/huijuan.py run --project examples/flyer-a5     # 应跑 18 / 实跑 18 / 未判定 0
python bin/huijuan.py run --project examples/illust-1     # 应跑 10 / 实跑 10 / 未判定 0
```

## 模板（17 个，纯几何）

| 类 | 模板 | 画布 |
|---|---|---|
| 漫画 | `comic/strip-4` `strip-6` `strip-8` `page-a4-4` `page-b5-6` | 1080×1920 / 2880 / 3840 / A4@300 / B5@300 |
| 插图 | `illust/square-1080` `portrait-4x5` `wide-16x9` `a4-print` | 方图 / 4:5 / 16:9 / A4 可印 |
| 海报 | `poster/a3-portrait` `a2-portrait` `story-1080x1920` `square-1080` | A3 / A2 / 竖屏社媒 / 方图 |
| 传单 | `flyer/a5-portrait` `a4-portrait` `dl-card` `trifold-a4-landscape` | A5 / A4 / DL 长条 / 三折页 |

海报与传单模板自带二维码区（静区 4 模块）、CTA 区、页脚；`gate` 的 P5/P6 就判这两件事。

## 自测

```bash
python tests/acceptance.py                 # 四件交付 + 四形态 + 负控，逐条取证
python -m unittest discover -s tests       # 单元测试（含四形态门数与三数）
python tests/negcontrol/run_all.py         # 10 条负控必须全红
```

## 目录速览

| 路径 | 作用 |
|---|---|
| `bin/huijuan.py` | CLI 唯一入口（逻辑在 `core/cli.py`） |
| `core/` | 探测与降档、阶段机、合同校验、门引擎、判据锁、报告 |
| `gates/*.json` | **唯一阈值来源**（代码里零阈值） |
| `tools/` | 容量、出血、对比度、图像头、字体、二维码、编译、提示词、任务包 |
| `templates/` | 17 个模板（漫画 5 / 插图 4 / 海报 4 / 传单 4） |
| `references/` | 旧 23 门原文全录 + 新 41 门映射、合同、版式、提示词、模型、印前、字体、许可、接口 |
| `examples/` | 四个可跑样例（漫画 / 插图 / 海报 / 传单） |
| `tests/` | 单元测试、负控、验收脚本、路径泄漏门 |

## 许可

代码 Apache-2.0；文档 CC BY 4.0；字体与模型权重不入库。
