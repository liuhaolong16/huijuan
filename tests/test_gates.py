# -*- coding: utf-8 -*-
"""门体系：41 条齐、裁剪三数、digest 稳定、判不了必须有原因。"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from huijuan.core import gates                                          # noqa: E402
from huijuan.core.digest import criteria_digest, gate_count, load_gates  # noqa: E402


class TestGateRegistry(unittest.TestCase):
    def test_41门齐且分组正确(self):
        self.assertEqual(gate_count(), 41)
        groups = {}
        for g in load_gates():
            groups[g["group"]] = groups.get(g["group"], 0) + 1
        self.assertEqual(groups, {"U": 8, "C": 15, "S": 8, "P": 10})

    def test_每条字段齐且阈值存在(self):
        for g in load_gates():
            for k in ("gate", "group", "name", "layer", "kinds", "status_class",
                      "threshold", "evidence", "on_fail", "attribution"):
                self.assertIn(k, g, "%s 缺字段 %s" % (g.get("gate"), k))
            self.assertIsInstance(g["threshold"], dict, "%s 的 threshold 必须是对象" % g["gate"])
            self.assertIn(g["status_class"], ("frozen", "provisional", "uncalibrated"))
            self.assertIn(g["on_fail"], ("RETRY", "ESCALATE"))

    def test_所有门都有实现(self):
        missing = [g["gate"] for g in load_gates() if g["gate"] not in gates.IMPLEMENTED]
        self.assertEqual(missing, [], "未实现的门：%s" % missing)

    def test_digest稳定且64位十六进制(self):
        d1, d2 = criteria_digest(), criteria_digest()
        self.assertEqual(d1, d2)
        self.assertTrue(d1.startswith("sha256:"))
        self.assertEqual(len(d1.split(":")[1]), 64)


class TestTrim(unittest.TestCase):
    def test_comic四格跑31门(self):
        page = {"panels": [{"panel": i} for i in range(1, 5)]}
        self.assertEqual(len(gates.gates_for("comic", page)), 31)

    def test_comic单格跑23门且说明S不适用(self):
        page = {"panels": [{"panel": 1}]}
        self.assertEqual(len(gates.gates_for("comic", page)), 23)
        rep = gates.run_gates(page, "comic", {})
        self.assertTrue(any("S 组" in n for n in rep.get("notes", [])))

    def test_illust跑10门(self):
        page = {"panels": [{"panel": 1}]}
        ids = gates.gates_for("illust", page)
        self.assertEqual(len(ids), 10)
        self.assertIn("P7", ids)
        self.assertIn("P8", ids)

    def test_poster与flyer各18门(self):
        page = {"panels": [{"panel": 1}]}
        self.assertEqual(len(gates.gates_for("poster", page)), 18)
        self.assertEqual(len(gates.gates_for("flyer", page)), 18)


class TestScorecard(unittest.TestCase):
    def test_空页跑门禁不崩且未判定计入(self):
        rep = gates.run_gates({"page_id": "PG-01", "panels": [{"panel": 1}]}, "comic", {})
        self.assertEqual(rep["counts"]["expected"], rep["counts"]["ran"])
        self.assertEqual(rep["counts"]["undetermined"],
                         sum(1 for e in rep["entries"] if e["verdict"] == "null"))
        score = gates.lint_scorecard(rep)
        self.assertTrue(score["ok"], score["problems"])

    def test_每个null都有原因(self):
        rep = gates.run_gates({"page_id": "PG-01", "panels": [{"panel": 1}]}, "comic", {})
        for e in rep["entries"]:
            if e["verdict"] == "null":
                self.assertTrue((e.get("evidence") or {}).get("reason"), "%s 的 null 没写原因" % e["gate"])


class TestPosterGates(unittest.TestCase):
    """P1/P2 在本轮就要能跑（开工指令：先跑通 C3/C6/U6/P1/P2）。

    注意：海报/传单**模板**属 M5，所以这里直接构造最小物料页来验判据本身，
    不假装有模板。
    """

    def _poster(self, bleed_mm=4, inset=40):
        w, h = 2480, 3508
        bpx = round(bleed_mm / 25.4 * 300)          # 毫米 → 像素（判据是毫米，夹具必须换算）
        box = [-bpx, -bpx, w + bpx, h + bpx] if bleed_mm else [0, 0, w, h]
        return {
            "page_id": "PG-01", "canvas": {"width": w, "height": h},
            "read_direction": "ltr", "panels": [{
                "panel": 1, "seq": 1, "role": "master", "essential": True,
                "bbox": box, "area_ratio": 1.0, "note": "整版", "desc": "poster",
                "bleed": bool(bleed_mm),
                "elements": [
                    {"slot": "F", "type": "panel_frame", "bbox": [0, 0, w, h], "note": "底", "desc": "frame"},
                    {"slot": "C", "type": "text", "bbox": [inset, inset, inset + 400, inset + 120],
                     "note": "标题", "desc": "title", "text": {"content": "标题", "lang": "zh", "font_size": 90}},
                ],
            }],
        }

    def _ctx(self, bleed_mm, safe_mm):
        return {"kind": "poster", "project": {"bleed_mm": bleed_mm, "safe_mm": safe_mm, "dpi": 300},
                "template": None, "spec": {}, "artifacts": [__file__]}

    def test_P1出血达标通过_不足判红(self):
        good = gates.run_gates(self._poster(bleed_mm=4), "poster", self._ctx(4, 5))
        bad = gates.run_gates(self._poster(bleed_mm=1), "poster", self._ctx(1, 5))
        self.assertEqual(gates.__dict__ and [e for e in good["entries"] if e["gate"] == "P1"][0]["verdict"], "PASS")
        self.assertEqual([e for e in bad["entries"] if e["gate"] == "P1"][0]["verdict"], "RETRY")

    def test_P2安全区越界判红(self):
        # inset=2px 远小于 5mm（300dpi 下约 59px）
        bad = gates.run_gates(self._poster(bleed_mm=0, inset=2), "poster", self._ctx(0, 5))
        ok = gates.run_gates(self._poster(bleed_mm=0, inset=200), "poster", self._ctx(0, 5))
        self.assertEqual([e for e in bad["entries"] if e["gate"] == "P2"][0]["verdict"], "RETRY")
        self.assertEqual([e for e in ok["entries"] if e["gate"] == "P2"][0]["verdict"], "PASS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
