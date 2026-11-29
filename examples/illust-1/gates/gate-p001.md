# 门表 · PG-01（illust）

| 项 | 值 |
|---|---|
| 应跑 | 10 |
| 实跑 | 10 |
| 未判定（null） | **0** |
| PASS | 10 |
| RETRY | 0 |
| ESCALATE | 0 |
| override | 0 |
| criteria_digest | `sha256:d315f8df8f336d2c17762db0f6cc1f8e2bbd9b7d8948c625ca651e51f5cf635d` |
| 判据层 | p,u |

> 未判定不是通过。下面是逐条证据；判不了的门在「判决」列写 `null` 并在证据里给原因。

| 门 | 组 | 判决 | 归因 | 证据（摘要） |
|---|---|---|---|---|
| P7 | P | PASS | layout | rows=[{'role': 'title', 'level': 1, 'value': 64, 'unit': 'px'}, {'role': 'body', 'level': 2, 'value': 32, 'un… |
| P8 | P | PASS | layout | pairs=[{'role': 'title', 'ratio': 16.82, 'required': 3.0}]; worst=None; required=4.5 |
| U1 | U | PASS | param | files=[{'file': 'p001.json', 'exists': True, 'bytes': 2278, 'decode_ok': True}, {'file': 'p001.prompt.json', … |
| U2 | U | PASS | param | declared=[1080, 1080]; actual=[1080, 1080]; px_diff=0; ratio_diff=0.0 |
| U3 | U | PASS | param | min_side=1080; mode=screen; basis=declared |
| U4 | U | PASS | param | colorspace=sRGB; required=sRGB; basis=declared |
| U5 | U | PASS | param | has_alpha=False; basis=declared; background=sRGB |
| U6 | U | PASS | layout | items=[{'text': '雨停之前', 'est_width': 256.0, 'box_width': 972, 'est_lines': 1, 'overflow_ratio': 0.0, 'approx'… |
| U7 | U | PASS | asset | declared=['思源黑体']; found=[{'want': '思源黑体', 'hit': 'Noto Sans CJK SC', 'how': 'substitute'}]; substitution=[{'… |
| U8 | U | PASS | asset | asset_source=[{'slot': 'BG', 'panel': 1, 'asset_source': 'self'}, {'slot': 'S', 'panel': 1, 'asset_source': '… |
