# 门表 · PG-01（comic）

| 项 | 值 |
|---|---|
| 应跑 | 31 |
| 实跑 | 31 |
| 未判定（null） | **0** |
| PASS | 31 |
| RETRY | 0 |
| ESCALATE | 0 |
| override | 0 |
| criteria_digest | `sha256:d315f8df8f336d2c17762db0f6cc1f8e2bbd9b7d8948c625ca651e51f5cf635d` |
| 判据层 | c,s,u |

> 未判定不是通过。下面是逐条证据；判不了的门在「判决」列写 `null` 并在证据里给原因。

| 门 | 组 | 判决 | 归因 | 证据（摘要） |
|---|---|---|---|---|
| C1 | C | PASS | layout | checked=1; mismatch=0; detail=[] |
| C2 | C | PASS | structure | dup_subjects=[]; char_bbox_w=[640, 640, 640, 640] |
| C3 | C | PASS | layout | gutter_min_px=20; required=20; overlaps=[]; bubble_ratio=[]; over_by=0; bubble_range={'w': [0.15, 0.55], 'h':… |
| C4 | C | PASS | structure | read_direction=ltr; inversions=0; seq=[1, 2, 3, 4] |
| C5 | C | PASS | structure | elements=15; multi_owner=[]; missing=[] |
| C6 | C | PASS | layout | panel=1; overflow_ratio=0.0; load_ratio=0.0088; load_panel=1; limit=0.0; load_limit=0.12 |
| C7 | C | PASS | structure | panels=[1, 2, 3, 4]; ambiguous=0; detail=[] |
| C8 | C | PASS | layout | min_font_px=24.0; small=[]; clipped=[]; contrast=not_declared |
| C9 | C | PASS | structure | signature={'panels': 4, 'gutter': 20, 'margin': 40, 'aspect': 0.5625, 'density': 1.8582}; baseline={'panels':… |
| C10 | C | PASS | layout | template_slots={'P1': ['BG', 'C', 'F', 'S'], 'P2': ['BG', 'C', 'F', 'S'], 'P3': ['BG', 'C', 'F', 'S'], 'P4': … |
| C11 | C | PASS | layout | panels=4; conflicts=[]; conflicts_count=0 |
| C12 | C | PASS | param | missing=[]; render={'model_id': 'moss-image', 'variant': 'int8-convrot', 'seed': 20261126, 'license_class': '… |
| C13 | C | PASS | structure | master_count=2; cropped=[] |
| C14 | C | PASS | structure | emphasis_count=4; area_ratio=0.312; required=0.08 |
| C15 | C | PASS | structure | pair_intent=['人与物并置：人还在问，物已经回答']; human_review=sample |
| S1 | S | PASS | layout | shots=['FS', 'MS', 'CU', 'WS']; steps=[1, 2, -4]; same_run=1 |
| S2 | S | PASS | asset | eyeline_y=[(1, 806), (2, 806), (3, 806), (4, 806)]; delta=0; ratio=0.0; limit=0.04; calibration=provisional |
| S3 | S | PASS | param | horizon_y=[(1, 1056), (2, 1056), (3, 1056), (4, 1056)]; delta=0; ratio=0.0; limit=0.03; calibration=provision… |
| S4 | S | PASS | structure | panels=[{'panel': 1, 'focus_ratio': 0.312}, {'panel': 2, 'focus_ratio': 0.312}, {'panel': 3, 'focus_ratio': 0… |
| S5 | S | PASS | layout | motion_dirs=[(1, 0), (2, 0), (3, 0), (4, 0)]; conflicts=[]; calibration=provisional |
| S6 | S | PASS | structure | shot_types=[(1, 'normal'), (2, 'normal'), (3, 'normal'), (4, 'normal')]; axis_breaks=[] |
| S7 | S | PASS | param | depth_layers=[{'panel': 1, 'depth_layers': 2, 'surface_count': 3}, {'panel': 2, 'depth_layers': 2, 'surface_c… |
| S8 | S | PASS | structure | camera_height=[(1, 'eye'), (2, 'eye'), (3, 'eye'), (4, 'eye')]; delta=0.0; dutch_panels=[]; limit=0.1 |
| U1 | U | PASS | param | files=[{'file': 'p001.json', 'exists': True, 'bytes': 9696, 'decode_ok': True}, {'file': 'p001.prompt.json', … |
| U2 | U | PASS | param | declared=[1080, 1920]; actual=[1080, 1920]; px_diff=0; ratio_diff=0.0 |
| U3 | U | PASS | param | min_side=1080; mode=screen; basis=declared |
| U4 | U | PASS | param | colorspace=sRGB; required=sRGB; basis=declared |
| U5 | U | PASS | param | has_alpha=False; basis=declared; background=sRGB |
| U6 | U | PASS | layout | items=[{'text': '埃克特？', 'est_width': 120.0, 'box_width': 260, 'est_lines': 1, 'overflow_ratio': 0.0, 'approx'… |
| U7 | U | PASS | asset | declared=['思源黑体']; found=[{'want': '思源黑体', 'hit': 'Noto Sans CJK SC', 'how': 'substitute'}]; substitution=[{'… |
| U8 | U | PASS | asset | asset_source=[{'slot': 'BG', 'panel': 1, 'asset_source': 'self'}, {'slot': 'S', 'panel': 1, 'asset_source': '… |
