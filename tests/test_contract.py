# -*- coding: utf-8 -*-
"""对外 CLI 契约测试：命令 → 允许退出码 + --json 顶层键。

这是唯一保护「插件/商店/第三方适配」不被随手改坏的门。
改 JSON 键名 → 这里先红，然后才允许改 contracts/cli.schema.json。
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import _fx  # noqa: E402

CONTRACT = json.loads((ROOT / "contracts" / "cli.schema.json").read_text(encoding="utf-8"))


class TestCliContract(unittest.TestCase):
    def _json_ok(self, name, code, out, extra_allow=()):
        spec = CONTRACT["commands"][name]
        self.assertIn(code, spec["exit"], "%s 退出码 %d 不在 %s\n%s" % (name, code, spec["exit"], out[:400]))
        obj = json.loads(out)
        missing = [k for k in spec["keys"] if k not in obj]
        self.assertEqual(missing, [], "%s 缺 JSON 键 %s（实有 %s）" % (name, missing, sorted(obj)))
        return obj

    def test_doctor(self):
        code, out, err = _fx.run("doctor", "--json", "--no-plugin")
        obj = self._json_ok("doctor", code, out)
        self.assertEqual(obj["mode"], "standalone")

    def test_新建项目到导出全链路(self):
        with tempfile.TemporaryDirectory(prefix="hj-contract-") as td:
            code, out, err = _fx.run("init", "--name", "契约测", "--kind", "comic",
                                     "--template", "comic/strip-4", "--dir", td, "--json")
            obj = self._json_ok("init", code, out)
            proj = Path(obj["project"])
            self.assertTrue((proj / "project.json").exists(), proj)

            for cmd, extra in (("spec", []), ("breakdown", []), ("layout", ["--page", "p001"]),
                               ("prompt", ["--page", "p001"]), ("gate", ["--page", "p001"])):
                code, out, err = _fx.run(cmd, "--project", proj, *extra, "--json")
                spec = CONTRACT["commands"][cmd]
                self.assertIn(code, spec["exit"], "%s exit=%d\n%s\n%s" % (cmd, code, out[:300], err[:300]))
                o = json.loads(out)
                missing = [k for k in spec["keys"] if k not in o]
                self.assertEqual(missing, [], "%s 缺键 %s（实有 %s）" % (cmd, missing, sorted(o)))

            code, out, err = _fx.run("render", "--project", proj, "--page", "p001",
                                     "--no-plugin", "--json")
            self.assertIn(code, CONTRACT["commands"]["render"]["exit"], err[:300])
            self.assertIn("ok", json.loads(out))

            code, out, err = _fx.run("export", "--project", proj, "--format", "html", "--json")
            o = self._json_ok("export", code, out)
            self.assertEqual(o["format"], "html")

    def test_run_样例三数(self):
        code, out, err = _fx.run("run", "--project", ROOT / "examples" / "comic-mini", "--json")
        obj = self._json_ok("run", code, out)
        c = obj["counts"]
        self.assertEqual((c["expected"], c["ran"], c["undetermined"]), (31, 31, 0), c)

    def test_未实现命令必须明确返回2(self):
        for name in ("plugin", "serve"):
            code, out, err = _fx.run(name)
            self.assertEqual(code, CONTRACT["commands"][name]["exit"][0],
                             "%s 应返回 2（M4 未实现），实际 %d" % (name, code))
            self.assertIn("M4", (out + err), "应说明为什么不可用")


if __name__ == "__main__":
    unittest.main()
