# -*- coding: utf-8 -*-
"""跑通链：init→spec→breakdown→layout→prompt→gate→render→export，且三数可核。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import _fx as fx                                               # noqa: E402


class TestChain(unittest.TestCase):
    def test_样例项目跑出31门全判定(self):
        p = fx.fresh("chain")
        fx.prep(p)
        code, rep, out, err = fx.gate(p)
        self.assertEqual(code, 0, out + err)
        c = rep["counts"]
        self.assertEqual((c["expected"], c["ran"], c["undetermined"]), (31, 31, 0))
        self.assertEqual(c["retry"] + c["escalate"], 0)
        self.assertTrue((p / "gates" / "gate-p001.json").exists())
        self.assertTrue((p / "gates" / "gate-p001.md").exists())

    def test_交付清单写出三数(self):
        p = fx.fresh("deliver")
        code, out, err = fx.run("run", "--project", p, "--page", "p001", "--stop-on-fail")
        self.assertEqual(code, 0, out + err)
        md = (p / "deliver.md").read_text(encoding="utf-8")
        for key in ("应跑", "实跑", "未判定", "ai_generated"):
            self.assertIn(key, md, "交付清单缺 %s" % key)
        self.assertIn("| 应跑 | **31** |", md)

    def test_全新init能走到提示词(self):
        d = Path(tempfile.mkdtemp(prefix="huijuan-new-")) / "新项目"
        self.assertEqual(fx.run("init", "--name", "新项目", "--kind", "comic",
                                "--size", "1080x1920", "--dir", d)[0], 0)
        self.assertEqual(fx.run("spec", "--project", d)[0], 0)
        self.assertEqual(fx.run("breakdown", "--project", d)[0], 0)
        r = fx.run("layout", "--project", d, "--page", "p001")
        self.assertEqual(r[0], 0, r[2])
        r = fx.run("prompt", "--project", d, "--page", "p001")
        self.assertEqual(r[0], 0, r[2])
        pr = json.loads((d / "pages" / "p001.prompt.json").read_text(encoding="utf-8"))
        self.assertEqual(len(pr["panels"]), 4)

    def test_render无执行器出任务包且不写已生成(self):
        p = fx.fresh("render")
        fx.prep(p)
        code, out, err = fx.run("render", "--project", p, "--page", "p001", "--confirm", "--no-plugin")
        self.assertIn(code, (0, 4), out + err)
        jobs = list((p / "jobs").glob("*.jsonl"))
        self.assertEqual(len(jobs), 1)
        rows = [json.loads(x) for x in jobs[0].read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(r["state"] == "queued_text" for r in rows))
        self.assertNotIn("已生成", out)

    def test_render不confirm只dryRun(self):
        p = fx.fresh("dry")
        fx.prep(p)
        code, out, err = fx.run("render", "--project", p, "--page", "p001", "--no-plugin")
        self.assertEqual(code, 0)
        self.assertIn("dryRun", out)
        self.assertFalse((p / "jobs").exists() and any((p / "jobs").iterdir()))

    def test_export_html成功_pdf降级(self):
        p = fx.fresh("export")
        fx.prep(p)
        code, out, err = fx.run("export", "--project", p, "--format", "html")
        self.assertEqual(code, 0, err)
        self.assertTrue(list((p / "dist").glob("*.html")))
        code2, out2, err2 = fx.run("export", "--project", p, "--format", "pdf")
        self.assertEqual(code2, 3, "pdf 应降级退出 3（环境缺，不阻断）")

    def test_plugin与serve明确未实现(self):
        for cmd in ("plugin", "serve"):
            code, out, err = fx.run(cmd)
            self.assertEqual(code, 2, "%s 应返回 2（M4）" % cmd)
            self.assertIn("M4", err + out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
