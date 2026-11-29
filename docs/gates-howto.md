# 门禁怎么读、怎么改

## 1. 读一份门表

```bash
python bin/huijuan.py gate --project <项目> --page p001
```

先看三行：**应跑 / 实跑 / 未判定**。再看 `gates/gate-p001.md` 的逐条表。

- `PASS`：达标。
- `RETRY`：可修（同格同门 ≤3 轮）。按 `attribution` 分派：`layout` 改坐标、`param` 改参数、`asset` 换素材、`structure` 回拆格表。
- `ESCALATE`：修不动，带缺陷交付并在返修单写「人该看哪一处」。
- `null`：**判不了**。不是通过；证据里有 `reason`，交付清单会单列。

## 2. 阈值在哪

只在 `gates/{u,c,s,p}.json` 的 `threshold`。代码通过 `T(gate, key)` 读，缺键会抛错——不允许隐式默认值。

## 3. 怎么改判据（唯一合法流程）

1. 在 `gates/*.json` 改 `threshold`；
2. 版本 +0.0.1，`CHANGELOG.md` 记明「哪条门、从多少到多少、为什么」；
3. 重算 `criteria_digest`（执行 `huijuan report`，实现见 `huijuan/core/digest.py` 的 `criteria_digest()`）；
4. 旧门表全部标「判据已过期」——历史统计从此按新版本口径解释。

**agent 不得改阈值。** 判据一改，历史门表就失去可比性，返工半径统计全部失真。

## 4. `provisional` 什么意思

有阈值但未标定（旧包 G2–G5 的连续量）。落在阈内 → `PASS`（证据标 `calibration: provisional`）；
越阈 → `null` + 差值，供标定用。标定完成后把 `status_class` 改 `frozen`，越阈即红。
