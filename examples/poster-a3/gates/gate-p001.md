# 门表 · PG-01（poster）

| 项 | 值 |
|---|---|
| 应跑 | 18 |
| 实跑 | 18 |
| 未判定（null） | **0** |
| PASS | 18 |
| RETRY | 0 |
| ESCALATE | 0 |
| override | 0 |
| criteria_digest | `sha256:d315f8df8f336d2c17762db0f6cc1f8e2bbd9b7d8948c625ca651e51f5cf635d` |
| 判据层 | p,u |

> 未判定不是通过。下面是逐条证据；判不了的门在「判决」列写 `null` 并在证据里给原因。

| 门 | 组 | 判决 | 归因 | 证据（摘要） |
|---|---|---|---|---|
| P1 | P | PASS | layout | bleed_mm=3.05; edges=[{'left': True, 'top': True, 'right': True, 'bottom': True}]; required=3; dpi=300 |
| P2 | P | PASS | layout | safe_mm=5.0; violations=[] |
| P3 | P | PASS | layout | sizes=[263, 140, 91]; ratios=[1.88, 1.54] |
| P4 | P | PASS | layout | lines=1; weight=bold |
| P5 | P | PASS | structure | cta=True; declared=False |
| P6 | P | PASS | layout | quiet_zone=[{'modules': 25, 'quiet_zone_modules': 4, 'side_px': 284, 'side_mm': 24.05, 'module_px': 8.61, 'qu… |
| P7 | P | PASS | layout | rows=[{'role': 'title', 'level': 1, 'value': 63.1, 'unit': 'pt'}, {'role': 'subtitle', 'level': 2, 'value': 3… |
| P8 | P | PASS | layout | pairs=[{'role': 'title', 'ratio': 18.88, 'required': 3.0}, {'role': 'body', 'ratio': 15.91, 'required': 4.5}]… |
| P9 | P | PASS | param | colorspace=CMYK; required=CMYK; declared=True |
| P10 | P | PASS | layout | items=5; whitespace_ratio=0.422; limit=7; covered_ratio=0.578; required_whitespace=0.25 |
| U1 | U | PASS | param | files=[{'file': 'p001.json', 'exists': True, 'bytes': 4775, 'decode_ok': True}, {'file': 'p001.prompt.json', … |
| U2 | U | PASS | param | declared=[3508, 4961]; actual=[3508, 4961]; px_diff=0; ratio_diff=0.0 |
| U3 | U | PASS | param | dpi=300; min_side=3508; mode=print |
| U4 | U | PASS | param | colorspace=CMYK; required=CMYK; basis=declared |
| U5 | U | PASS | param | has_alpha=False; basis=declared; background=CMYK |
| U6 | U | PASS | layout | items=[{'text': '夜里修表的人', 'est_width': 576.0, 'box_width': 3036, 'est_lines': 1, 'overflow_ratio': 0.0, 'appr… |
| U7 | U | PASS | asset | declared=['思源黑体']; found=[{'want': '思源黑体', 'hit': 'Noto Sans CJK SC', 'how': 'substitute'}]; substitution=[];… |
| U8 | U | PASS | asset | asset_source=[{'slot': 'BG', 'panel': 1, 'asset_source': 'self'}, {'slot': 'C', 'panel': 1, 'asset_source': '… |
