# -*- coding: utf-8 -*-
"""预算门的负控：把限额调到会被违反，证明它真的会红。

只测「超额必红」这一件事——不做源码自证，也不改真实文件。
"""
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _load_budget():
    p = ROOT / "tools" / "budget.py"
    spec = importlib.util.spec_from_file_location("hj_budget", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestBudgetNegative(unittest.TestCase):
    def test_限额收紧后必须判红(self):
        b = _load_budget()
        ok = b.measure()
        self.assertTrue(ok["ok"], ok["errors"])          # 现状是绿的（前置条件）

        saved = dict(b.LIMITS)
        try:
            b.LIMITS["desc_chars"] = 10                  # 描述必然超过 10 字符
            bad = b.measure()
            self.assertFalse(bad["ok"], "限额收紧后仍判绿 = 门没生效")
            self.assertTrue(any("description" in e for e in bad["errors"]), bad["errors"])
        finally:
            b.LIMITS.clear()
            b.LIMITS.update(saved)

        self.assertTrue(b.measure()["ok"], "恢复限额后应回到绿")


if __name__ == "__main__":
    unittest.main()
