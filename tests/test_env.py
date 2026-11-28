# -*- coding: utf-8 -*-
"""环境探测与握手：降档不抛错、理由具体、假插件能升档。"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from huijuan.core import env                                            # noqa: E402


class TestEnv(unittest.TestCase):
    def test_standalone_降档且有理由(self):
        e = env.probe_env(no_plugin=True)
        self.assertEqual(e["schema"], "huijuan.env/1")
        self.assertEqual(e["mode"], "standalone")
        self.assertTrue(e["degradations"], "无插件必须产生降级记录")
        for d in e["degradations"]:
            self.assertTrue(d["reason"], "降级理由不能是空串")
        self.assertEqual(env.env_exit_code(e), 3, "有降级 → 退出码 3")

    def test_假插件可升档(self):
        # 夹具跟着本文件走：tests/ 目录整体搬家时这里不需要再改
        fake = Path(__file__).resolve().parent / "fixtures" / "fake-plugin"
        e = env.probe_env(cli_plugin=str(fake))
        self.assertTrue(e["plugin"]["found"], e["plugin"])
        self.assertEqual(e["mode"], "plugin")
        self.assertIn("render.image", e["plugin"]["detail"]["caps"])

    def test_版本不兼容必须降档(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "huijuan.plugin.json").write_text(json.dumps({
                "schema": "huijuan.plugin/1", "version": "0.9",
                "capabilities": ["render.image"], "compat": {"skill_versions": ">=0.1 <0.5"},
            }, ensure_ascii=False), encoding="utf-8")
            e = env.probe_env(cli_plugin=str(p))
            self.assertFalse(e["plugin"]["found"])
            tried = e["plugin"]["tried"]
            self.assertTrue(any(t.get("reason") == "E_VERSION" for t in tried), tried)

    def test_非本机端点默认拒绝(self):
        e = env.probe_env(cli_plugin="http://10.0.0.5:8080")
        self.assertFalse(e["plugin"]["found"])
        self.assertTrue(any("allow-remote" in str(t.get("detail", "")) for t in e["plugin"]["tried"]))

    def test_配置目录三平台可解析(self):
        d = env.config_dir()
        self.assertTrue(str(d).endswith("huijuan"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
