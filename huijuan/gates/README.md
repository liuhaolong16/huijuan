# 判据（gates/*.json）

**唯一阈值来源。** 代码里不写任何阈值；`core/gates.py` 只读这里的 `threshold`。

## 结构

每条：`gate / group / name / layer / kinds / status_class / threshold / evidence / on_fail / attribution / legacy_id / ref`。

## status_class 三态

| 值 | 含义 | 越阈怎么判 |
|---|---|---|
| `frozen` | 已定（有旧包原文或计划书明文支撑） | 按 `on_fail` 判 `RETRY` / `ESCALATE`（红） |
| `provisional` | 有阈值但未标定（旧包标「暂定/待标定」） | 记录差值 → `null` + 原因；**未标定不判红，也不假绿** |
| `uncalibrated` | 连续量，分布未知 | 恒 `null` + 原因 |

本轮 41 门里 `provisional` 4 条（S2–S5）+ 1 条（C6），其余 `frozen`。这是「旧包待标定」与「计划书给了具体阈值」两处的折中，已记录在 CHANGELOG。

## 判据锁

```
criteria_digest = sha256("\n".join(f"{gate}:{json.dumps(threshold, sort_keys=True, ensure_ascii=False)}" for gate in 按 gate 号排序))
```

改 `gates/*.json` = 改判据 → 版本 +0.0.1 → digest 变 → 旧门表标「判据已过期」→ CHANGELOG 记明改了哪条、阈值从多少到多少。**agent 不得自行改阈值**。
