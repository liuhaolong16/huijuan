# -*- coding: utf-8 -*-
"""验收脚本：按开工指令四件交付逐条取证，打印可复制的数字。

用法：python tests/acceptance.py
退出码 0 = 全过；1 = 有不达标项（会点名是哪件）。
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:                                                # noqa: BLE001
    pass

BIN = ROOT / "bin" / "huijuan.py"
EX = ROOT / "examples" / "comic-mini"
FAILS = []


def run(*args):
    # 统一走模块入口（bin/ 里那个同名脚本会遮住包，已删除）
    import os
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = str(ROOT)
    p = subprocess.run([sys.executable, "-m", "huijuan", *[str(a) for a in args]],
                       capture_output=True, cwd=str(ROOT), env=env)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def check(name, ok, detail):
    print(("  ✓ " if ok else "  ✗ ") + "%s —— %s" % (name, detail))
    if not ok:
        FAILS.append(name)


print("【1】骨架：doctor 在无插件机器上的输出")
code, out, err = run("doctor", "--json", "--no-plugin")
try:
    env = json.loads(out)
except Exception:                                                # noqa: BLE001
    env = {}
check("doctor 退出码=3", code == 3, "exit=%d" % code)
check("env 结构齐", env.get("schema") == "huijuan.env/1" and env.get("mode") == "standalone",
      "schema=%s mode=%s" % (env.get("schema"), env.get("mode")))
check("降级理由具体", all(d.get("reason") for d in env.get("degradations", [])),
      "%d 条降级" % len(env.get("degradations", [])))
check("给了怎么补", bool(env.get("missing")), "%d 条建议" % len(env.get("missing", [])))

print("\n【2】判据：41 门")
sys.path.insert(0, str(ROOT))
from huijuan.core.digest import criteria_digest, load_gates                  # noqa: E402
gs = load_gates()
check("门数=41", len(gs) == 41, "实际 %d" % len(gs))
check("字段齐", all(set(g) >= {"gate", "group", "name", "layer", "kinds", "status_class",
                               "threshold", "evidence", "on_fail", "attribution"} for g in gs),
      "每条含 10 个必需字段")
check("digest 可算", criteria_digest().startswith("sha256:"), criteria_digest()[:24] + "…")

print("\n【3】门引擎：四种形态都要跑通")
KINDS = {"comic": ("comic-mini", 31), "illust": ("illust-1", 10),
         "poster": ("poster-a3", 18), "flyer": ("flyer-a5", 18)}
for kind, (name, expected) in KINDS.items():
    proj = ROOT / "examples" / name
    for step in ("layout", "prompt", "gate"):
        code, out, err = run(step, "--project", proj, "--page", "p001")
        if code != 0 and step != "gate":
            check("链路 %s/%s" % (kind, step), False, (err or out)[:120])
    rep_path = proj / "gates" / "gate-p001.json"
    rep = json.loads(rep_path.read_text(encoding="utf-8")) if rep_path.exists() else {}
    c = rep.get("counts", {})
    check("%s 三数 = %d/%d/0" % (kind, expected, expected),
          (c.get("expected"), c.get("ran"), c.get("undetermined")) == (expected, expected, 0),
          "应跑 %s / 实跑 %s / 未判定 %s" % (c.get("expected"), c.get("ran"), c.get("undetermined")))
    check("%s 无红" % kind, (c.get("retry", 0) + c.get("escalate", 0)) == 0,
          "RETRY %s / ESCALATE %s" % (c.get("retry"), c.get("escalate")))

p = subprocess.run([sys.executable, str(ROOT / "tests" / "negcontrol" / "run_all.py")],
                   capture_output=True, cwd=str(ROOT))
neg_out = p.stdout.decode("utf-8", "replace")
import re as _re
m = _re.search(r"应红 (\d+)，实红 (\d+)，未抓住 (\d+)", neg_out)
if m:
    exp_n, red_n, miss = int(m.group(1)), int(m.group(2)), int(m.group(3))
    check("负控 %d/%d" % (red_n, exp_n), p.returncode == 0 and red_n == exp_n and miss == 0,
          "应红 %d，实红 %d，未抓住 %d" % (exp_n, red_n, miss))
else:
    check("负控可解析", False, "输出里没有统计行")

print("\n【4】跑通链：交付清单")
code, out, err = run("run", "--project", EX, "--page", "p001", "--stop-on-fail")
md = (EX / "deliver.md")
check("deliver.md 存在", md.exists(), str(md.relative_to(ROOT)))
if md.exists():
    text = md.read_text(encoding="utf-8")
    check("清单含三数", all(k in text for k in ("应跑", "实跑", "未判定")), "应跑/实跑/未判定 都在")
    check("标注 ai_generated", "ai_generated" in text, "有")

print("\n【5】额外硬门")
import os
child_env = dict(os.environ)
child_env["PYTHONIOENCODING"] = "utf-8"
p = subprocess.run([sys.executable, str(ROOT / "tests" / "test_path_leak.py")],
                   capture_output=True, cwd=str(ROOT), env=child_env)
leak_out = ((p.stdout or b"") + (p.stderr or b"")).decode("utf-8", "replace")
check("路径泄漏 0 命中", p.returncode == 0,
      "test_path_leak 通过" if p.returncode == 0 else "有命中：" + leak_out.strip()[-700:])

print("\n" + ("全部通过" if not FAILS else "不达标：%s" % "、".join(FAILS)))
sys.exit(0 if not FAILS else 1)
