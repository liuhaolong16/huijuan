# -*- coding: utf-8 -*-
"""四种形态都要真能跑：漫画 31 / 插图 10 / 海报 18 / 传单 18，且未判定为 0。"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import _fx as fx                                               # noqa: E402

EXPECT = {"comic": 31, "illust": 10, "poster": 18, "flyer": 18}


class TestKinds(unittest.TestCase):
    def _chain(self, kind):
        p = fx.fresh("k-%s" % kind, source=fx.EXAMPLES[kind])
        fx.prep(p)
        code, rep, out, err = fx.gate(p)
        return code, rep, out, err

    def test_四形态门数与三数(self):
        for kind, expected in EXPECT.items():
            with self.subTest(kind=kind):
                code, rep, out, err = self._chain(kind)
                c = rep.get("counts") or {}
                self.assertEqual((c.get("expected"), c.get("ran")), (expected, expected), out + err)
                self.assertEqual(c.get("undetermined"), 0, "%s 有未判定：%s" % (kind, out))
                self.assertEqual(c.get("retry", 0) + c.get("escalate", 0), 0, out)
                self.assertEqual(code, 0, out + err)

    def test_海报与传单跑P组不跑C组(self):
        for kind in ("poster", "flyer"):
            code, rep, out, err = self._chain(kind)
            groups = {e["group"] for e in rep["entries"]}
            self.assertEqual(groups, {"U", "P"}, "%s 应只跑 U+P：%s" % (kind, groups))

    def test_插图不跑二维码与序列门(self):
        code, rep, out, err = self._chain("illust")
        ids = {e["gate"] for e in rep["entries"]}
        self.assertIn("P7", ids)
        self.assertIn("P8", ids)
        self.assertNotIn("P6", ids)
        self.assertNotIn("S1", ids)

    def test_模板齐全且媒体模板有区域(self):
        # 模板随包走（huijuan/skill/templates），测试不许硬编码源码树相对路径
        from huijuan.core.env import skill_root
        tdir = skill_root() / "templates"
        files = sorted(tdir.glob("*/*.json"))
        self.assertGreaterEqual(len(files), 18, "模板数量：%d" % len(files))
        for p in files:
            d = json.loads(p.read_text(encoding="utf-8"))
            self.assertIn("canvas", d)
            if d["kind"] != "comic":
                self.assertTrue(d.get("regions"), "%s 没有 regions" % d["id"])
            else:
                self.assertTrue(d.get("panels"), "%s 没有 panels" % d["id"])

    def test_尺寸与模板不符时拒绝初始化(self):
        import tempfile
        d = Path(tempfile.mkdtemp(prefix="huijuan-size-")) / "x"
        code, out, err = fx.run("init", "--name", "x", "--kind", "poster",
                                "--size", "1080x1920", "--dir", d)
        self.assertEqual(code, 2)
        self.assertIn("绑定画布", err + out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
