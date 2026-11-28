# -*- coding: utf-8 -*-
"""合同校验：自带一个够用的 JSON-Schema 子集校验器（零第三方依赖）。

为什么不引 jsonschema：§8.4 要求「没装任何 extras 也能跑完 P0–P6」。
子集覆盖我们 6 张 schema 用到的全部关键字：type/required/additionalProperties/
properties/items/enum/const/minimum/maximum/minLength/pattern/minItems/maxItems/$ref。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

SCHEMA_DIR = Path(__file__).resolve().parent.parent / "schemas"

_TYPES = {
    "object": dict, "array": list, "string": str, "integer": int,
    "number": (int, float), "boolean": bool, "null": type(None),
}


def load_schema(name: str) -> dict:
    return json.loads((SCHEMA_DIR / ("%s.schema.json" % name)).read_text(encoding="utf-8"))


def _resolve(ref: str, root: dict):
    if not ref.startswith("#/"):
        raise ValueError("只支持本地 $ref：#/...")
    node = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def validate(data, schema: dict, root=None, path="$") -> list:
    """返回错误列表（空 = 通过）。"""
    root = root or schema
    errs = []

    if "$ref" in schema:
        return validate(data, _resolve(schema["$ref"], root), root, path)

    t = schema.get("type")
    if t:
        py = _TYPES.get(t)
        if py is None:
            return ["%s: schema 类型未知 %r" % (path, t)]
        # bool 是 int 的子类，必须单独挡掉
        if t in ("integer", "number") and isinstance(data, bool):
            return ["%s: 期望 %s，实际 bool" % (path, t)]
        if not isinstance(data, py):
            return ["%s: 期望 %s，实际 %s" % (path, t, type(data).__name__)]

    if "const" in schema and data != schema["const"]:
        errs.append("%s: 期望常量 %r，实际 %r" % (path, schema["const"], data))
    if "enum" in schema and data not in schema["enum"]:
        errs.append("%s: %r 不在枚举 %s 内" % (path, data, schema["enum"]))

    if isinstance(data, dict):
        for key in schema.get("required", []):
            if key not in data:
                errs.append("%s: 缺必填字段 %s" % (path, key))
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in data:
                if key not in props:
                    errs.append("%s: 未知字段 %s（白名单外）" % (path, key))
        for key, sub in props.items():
            if key in data:
                errs.extend(validate(data[key], sub, root, "%s.%s" % (path, key)))

    if isinstance(data, list):
        if "minItems" in schema and len(data) < schema["minItems"]:
            errs.append("%s: 至少 %d 项，实际 %d" % (path, schema["minItems"], len(data)))
        if "maxItems" in schema and len(data) > schema["maxItems"]:
            errs.append("%s: 最多 %d 项，实际 %d" % (path, schema["maxItems"], len(data)))
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for i, item in enumerate(data):
                errs.extend(validate(item, item_schema, root, "%s[%d]" % (path, i)))

    if isinstance(data, str):
        if "minLength" in schema and len(data) < schema["minLength"]:
            errs.append("%s: 长度 < %d" % (path, schema["minLength"]))
        if "pattern" in schema and not re.search(schema["pattern"], data):
            errs.append("%s: %r 不匹配 %s" % (path, data, schema["pattern"]))

    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if "minimum" in schema and data < schema["minimum"]:
            errs.append("%s: %r < 最小值 %r" % (path, data, schema["minimum"]))
        if "maximum" in schema and data > schema["maximum"]:
            errs.append("%s: %r > 最大值 %r" % (path, data, schema["maximum"]))

    return errs


# ───────────────────────── 便捷入口（命令层只调这些） ─────────────────────────
def check(name: str, data) -> dict:
    try:
        errs = validate(data, load_schema(name))
    except FileNotFoundError:
        return {"ok": False, "errors": ["缺 schema：%s.schema.json" % name]}
    except Exception as exc:                                     # noqa: BLE001
        return {"ok": False, "errors": ["schema 自身有错：%s" % exc]}
    return {"ok": not errs, "errors": errs}


def check_page(page) -> dict:
    return check("page", page)


def check_project(project) -> dict:
    return check("project", project)


def check_spec(spec) -> dict:
    return check("spec", spec)


def check_breakdown(bd) -> dict:
    return check("breakdown", bd)


def check_gate_report(report) -> dict:
    return check("gate", report)


def check_job(job) -> dict:
    return check("job", job)
