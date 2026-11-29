# 随包样例

本目录是随包样例，供平台包与源码仓共用；无需另行下载。四个样例分别对应四种形态，均带 `project.json` / `spec.json` / `breakdown.json` / `deliver.md` 与 `.huijuan/run.json`，可直接用 `python scripts/run.py run --project examples/<name> --json` 复跑。

| 目录 | 形态 | 三数（应跑 / 实跑 / 未判定） |
|---|---|---|
| `comic-mini` | 漫画，≥2 格 | 31 / 31 / 0 |
| `illust-1` | 插画 | 10 / 10 / 0 |
| `poster-a3` | 海报 A3 | 18 / 18 / 0 |
| `flyer-a5` | 传单 A5 | 18 / 18 / 0 |

这些三数是**演示样例的冻结证据**，不是真实项目的评测成绩；平台包根的 `DEGRADED-BASELINE.json` 是它们的逐门证据副本，标 `demo: true`。用户新项目按 `scripts/huijuan/gates/*.json` 现场判定，不套用这里的数字。

本索引随平台包一并交付，用于满足「包内文档引用的资源必须随包」的审核要求；引用处为 `SKILL.md` 第 5 节与 `references/11-delivery-contract.md` 的三数表。
