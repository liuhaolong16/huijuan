# -*- coding: utf-8 -*-
"""合同校验：白名单必须真的拒未知字段，归一化坐标必须被判红。"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from huijuan.core import contracts                                      # noqa: E402


def good_page():
    return {
        "page_id": "PG-01", "canvas": {"width": 1080, "height": 1920},
        "read_direction": "ltr", "coord_space": "abs", "bbox_format": "xyxy",
        "panels": [{
            "panel": 1, "seq": 1, "role": "master", "essential": True,
            "bbox": [40, 180, 1040, 590], "area_ratio": 0.2,
            "note": "一格", "desc": "a panel",
            "elements": [{"slot": "F", "type": "panel_frame", "bbox": [40, 180, 1040, 590],
                          "note": "框", "desc": "frame"}],
        }],
    }


class TestContracts(unittest.TestCase):
    def test_合法页通过(self):
        r = contracts.check_page(good_page())
        self.assertTrue(r["ok"], r["errors"])

    def test_未知字段被拒(self):
        p = good_page()
        p["panels"][0]["camera_extra"] = 1
        r = contracts.check_page(p)
        self.assertFalse(r["ok"])
        self.assertTrue(any("未知字段" in e or "camera_extra" in e for e in r["errors"]), r["errors"])

    def test_归一化坐标被判红(self):
        p = good_page()
        p["panels"][0]["bbox"] = [0.1, 0.2, 0.8, 0.9]
        r = contracts.check_page(p)
        self.assertFalse(r["ok"], "归一化坐标不许通过（落盘只允许绝对像素整数）")

    def test_读序缺失被判红(self):
        p = good_page()
        p.pop("read_direction")
        r = contracts.check_page(p)
        self.assertFalse(r["ok"])

    def test_project_必填(self):
        r = contracts.check_project({"schema": "huijuan.project/1", "name": "x"})
        self.assertFalse(r["ok"])

    def test_gate_schema_拒绝非法判决(self):
        rep = {"schema": "huijuan.gate/1", "page": "p001", "kind": "comic",
               "criteria_digest": "sha256:0", "locked_at": "t", "layers": ["u"],
               "counts": {"expected": 1, "ran": 1, "undetermined": 0},
               "entries": [{"gate": "U1", "group": "U", "verdict": "OK", "evidence": {}}]}
        r = contracts.check_gate_report(rep)
        self.assertFalse(r["ok"], "verdict=OK 不是合法枚举")


if __name__ == "__main__":
    unittest.main(verbosity=2)
