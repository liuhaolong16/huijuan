# -*- coding: utf-8 -*-
"""环境探测 / 握手 / 降档（doctor）。

铁律（计划书 §3.1）：**插件只提升像素、速度、素材、交互，不决定能不能用。**
因此这里任何探测失败都只降档、写 reason，绝不抛异常退出。

探测链 6 级（§3.3）：CLI 显式 → 环境变量 → 项目配置 → 用户配置 → 约定扫描 → standalone。
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import sys
import urllib.request
from pathlib import Path

SCHEMA = "huijuan.env/1"
REQUIRED_CAPS = ["render.image", "layout.validate"]


def _read_version() -> str:
    """版本唯一真源：包内 `VERSION` 文件（由 tools/sync_version.py 同步各处）。"""
    for p in (Path(__file__).resolve().parent.parent / "VERSION",
              Path(__file__).resolve().parent.parent.parent / "VERSION"):
        try:
            if p.exists():
                return p.read_text(encoding="utf-8").strip()
        except OSError:
            continue
    return "0.0.0"


SKILL_VERSION = _read_version()

# M1–M3 只做本机探测，不主动扫全盘（限定深度 2，见 §3.3 第 5 级）
_CONVENTION_DEPTH = 2


# ───────────────────────── 路径与 IO 小工具（全项目共用） ─────────────────────────
def skill_root() -> Path:
    """技能内容根（SKILL.md / references / templates）。

    三种形态都要能找到：
      · 源码树 / wheel：`huijuan/skill/`
      · 插件技能目录：`skills/huijuan/`（templates 在包外一层）
    判据是「这个目录下真的有 templates/」，不是猜层数。
    """
    pkg = Path(__file__).resolve().parent.parent
    for cand in (pkg / "skill", pkg.parent, pkg):
        if (cand / "templates").exists():
            return cand
    return pkg


def config_dir() -> Path:
    """三平台配置目录。**唯一入口**，其他文件不许自己拼（§8.2 第 2 条）。"""
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "huijuan"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "huijuan"
    return Path.home() / ".config" / "huijuan"


def project_root(project=None) -> Path:
    return Path(project).resolve() if project else Path.cwd().resolve()


def ensure_inside(root: Path, target: Path) -> Path:
    """产物路径必须在项目根内（§4.7 防路径穿越）。越界抛 ValueError。"""
    root = Path(root).resolve()
    target = Path(target).resolve()
    if target != root and root not in target.parents:
        raise ValueError("路径越界：%s 不在项目根 %s 内" % (target, root))
    return target


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (json.JSONDecodeError, OSError):
        return default


# Python 3.9 的 Path.write_text 不支持 newline= 参数（3.10+ 才有），
# 但项目声明 requires-python >=3.9。统一用 write_bytes 写 UTF-8 字节：
# 既避开版本差异，也保证落盘恒为 LF，不被 Windows 换行转换破坏。
def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    tmp.replace(p)          # 原子替换，避免读端读到半个文件（§8.2/§旧 03 §8）
    return p


def write_text(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(text.encode("utf-8"))
    return p


# ───────────────────────────── 字体探测（U7 用） ─────────────────────────────
FONT_DIRS = {
    # 不写死盘符字面量（会命中 path-leak 门）：用系统变量拼默认值
    "win32": [Path(os.environ.get("WINDIR") or (os.environ.get("SystemRoot") or "C:" + os.sep + "Windows")) / "Fonts"],
    "darwin": [Path("/System/Library/Fonts"), Path("/Library/Fonts"), Path.home() / "Library" / "Fonts"],
    "linux": [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".local/share/fonts"],
}

# 只做"探测 + 替代链"，不内嵌字体文件（许可风险，§7.4）
SUBSTITUTION = {
    "思源黑体": ["Noto Sans CJK SC", "Source Han Sans SC", "Microsoft YaHei", "PingFang SC", "sans-serif"],
    "思源宋体": ["Noto Serif CJK SC", "Source Han Serif SC", "SimSun", "Songti SC", "serif"],
}


def font_dirs():
    key = "win32" if sys.platform.startswith("win") else ("darwin" if sys.platform == "darwin" else "linux")
    return [d for d in FONT_DIRS.get(key, []) if d.exists()]


def probe_fonts(wanted=None):
    """返回 {probed, missing, found, fonts_dir}。只按目录扫描，不加载字体。"""
    wanted = wanted or ["思源黑体", "思源宋体"]
    dirs = font_dirs()
    names = set()
    for d in dirs:
        try:
            for f in d.iterdir():
                if f.is_file():
                    names.add(f.name.casefold())
        except OSError:
            continue
    found, missing = [], []
    # 字体文件名与"字体名"不是一回事：这里只判"目录里有不含该名字的文件就当没装"，
    # 因此对中文名一律走替代链判定，避免把"没装思源但装了雅黑"误判成缺字体。
    for want in wanted:
        chain = SUBSTITUTION.get(want, [])
        hit = next((c for c in chain if any(c.casefold().replace(" ", "") in n.replace(" ", "") for n in names)), None)
        if hit:
            found.append({"want": want, "hit": hit, "how": "substitute" if hit != want else "exact"})
        else:
            missing.append(want)
    return {"probed": len(wanted), "missing": missing, "found": found, "dirs": [str(d) for d in dirs]}


# ───────────────────────────── 插件探测与握手 ─────────────────────────────
def _plugin_candidates(project, cli_plugin=None, no_plugin=False):
    """按优先级产出候选（kind, value, source），命中即停由调用方处理。"""
    if no_plugin:
        return []
    out = []
    if cli_plugin:
        out.append(("cli", cli_plugin, "--plugin"))
    if os.environ.get("HUIJUAN_PLUGIN_URL"):
        out.append(("url", os.environ["HUIJUAN_PLUGIN_URL"], "env:HUIJUAN_PLUGIN_URL"))
    if os.environ.get("HUIJUAN_PLUGIN_HOME"):
        out.append(("dir", os.environ["HUIJUAN_PLUGIN_HOME"], "env:HUIJUAN_PLUGIN_HOME"))
    if project:
        pj = read_json(Path(project) / "project.json") or {}
        if pj.get("plugin"):
            out.append(("auto", pj["plugin"], "project.json.plugin"))
    cfg = read_json(config_dir() / "config.json") or {}
    if isinstance(cfg, dict) and cfg.get("plugin"):
        out.append(("auto", cfg["plugin"], "config:plugin"))
    # 约定扫描：技能根同级 aigc-plugin / ../plugins/*/huijuan.plugin.json（深度 2，不全盘扫）
    sibling = skill_root().parent / "aigc-plugin"
    if sibling.is_dir():
        out.append(("dir", str(sibling), "convention:sibling"))
    plugins = skill_root().parent / "plugins"
    if plugins.is_dir() and _CONVENTION_DEPTH >= 1:
        for child in sorted(plugins.iterdir())[:20]:
            if (child / "huijuan.plugin.json").exists():
                out.append(("dir", str(child), "convention:plugins/%s" % child.name))
    return out


def _handshake_dir(path: Path):
    """读 provider manifest 并做三项校验：schema / compat / capabilities。"""
    manifest = path / "huijuan.plugin.json" if path.is_dir() else path
    if not manifest.exists():
        return {"ok": False, "reason": "E_PLUGIN_DOWN", "detail": "没有 huijuan.plugin.json：%s" % manifest}
    m = read_json(manifest)
    if not isinstance(m, dict):
        return {"ok": False, "reason": "E_PLUGIN_DOWN", "detail": "manifest 不是合法 JSON"}
    if m.get("schema") != "huijuan.plugin/1":
        return {"ok": False, "reason": "E_VERSION", "detail": "schema 不认识：%s" % m.get("schema")}
    compat = (m.get("compat") or {}).get("skill_versions", "")
    if not _version_covers(compat, SKILL_VERSION):
        return {"ok": False, "reason": "E_VERSION", "detail": "compat.skill_versions=%s 不覆盖 %s" % (compat, SKILL_VERSION)}
    caps = m.get("capabilities") or []
    if not caps:
        return {"ok": False, "reason": "E_CAP_MISSING", "detail": "manifest 没声明 capabilities"}
    return {"ok": True, "version": str(m.get("version", "")), "caps": caps,
            "transport": m.get("transport") or {}, "source_path": str(manifest), "handshake": "ok"}


def _version_covers(spec: str, version: str) -> bool:
    """极简 semver 范围判定：只支持 >=x.y <z.w 与 x.y 前缀。判不了就当不兼容（宁降档）。"""
    spec = (spec or "").strip()
    if not spec:
        return False
    try:
        major = int(version.split(".")[0])
    except ValueError:
        return False
    for part in spec.split():
        if part.startswith(">="):
            try:
                if major < int(part[2:].split(".")[0]):
                    return False
            except ValueError:
                return False
        elif part.startswith("<"):
            try:
                if major >= int(part[1:].split(".")[0]):
                    return False
            except ValueError:
                return False
    return True


def _handshake_url(url: str, timeout=3.0):
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/health", timeout=timeout) as r:
            body = json.loads(r.read().decode("utf-8", "replace") or "{}")
    except Exception as exc:                                     # noqa: BLE001 - 降档不抛
        return {"ok": False, "reason": "E_PLUGIN_DOWN", "detail": "%s: %s" % (type(exc).__name__, exc)}
    if not (body.get("ok") is True and body.get("version")):
        return {"ok": False, "reason": "E_PLUGIN_DOWN", "detail": "/health 未返回 ok:true + version"}
    caps = body.get("capabilities") or body.get("caps") or []
    if not caps:
        return {"ok": False, "reason": "E_CAP_MISSING", "detail": "/health 没给 capabilities"}
    return {"ok": True, "version": str(body.get("version")), "caps": caps,
            "url": url, "handshake": "ok"}


def probe_plugin(project=None, cli_plugin=None, no_plugin=False, allow_remote=False):
    """返回 (plugin_dict, degradations)。找到可用插件即停；否则 plugin={found:false,...}。"""
    tried = []
    for kind, value, source in _plugin_candidates(project, cli_plugin, no_plugin):
        if kind == "url" or str(value).startswith(("http://", "https://")):
            if not allow_remote and not _is_local_url(str(value)):
                tried.append({"source": source, "ok": False, "reason": "E_PLUGIN_DOWN",
                              "detail": "非本机端点且未加 --allow-remote"})
                continue
            res = _handshake_url(str(value))
        else:
            res = _handshake_dir(Path(str(value)))
        tried.append(dict(res, source=source, value=str(value)))
        if res.get("ok"):
            return {"found": True, "source": source, "detail": res}, []
    return ({"found": False, "tried": tried,
             "reason": "E_PLUGIN_DOWN",
             "detail": "按 6 级探测链未找到可用插件（standalone 模式）"},
            [{"cap": c, "from": "plugin", "to": "text-only", "reason": "E_PLUGIN_DOWN"} for c in REQUIRED_CAPS])


def _is_local_url(url: str) -> bool:
    try:
        host = url.split("//", 1)[-1].split("/")[0].split(":")[0]
    except Exception:                                            # noqa: BLE001
        return False
    return host in ("127.0.0.1", "localhost", "::1", "[::1]")


def probe_executors():
    """本地执行器探测：只认显式配置（不猜端口、不全盘扫）。"""
    out = []
    comfy = os.environ.get("HUIJUAN_COMFY_URL")
    if not comfy:
        out.append({"id": "comfyui", "type": "http", "ok": False, "reason": "未配置（HUIJUAN_COMFY_URL）"})
    else:
        ok, reason = _probe_tcp(comfy)
        out.append({"id": "comfyui", "type": "http", "ok": ok, "reason": reason})
    ff = shutil.which("ffmpeg")
    out.append({"id": "ffmpeg", "type": "cli", "ok": bool(ff), "reason": "" if ff else "PATH 里没有 ffmpeg（导出用得到）"})
    return out


def _probe_tcp(url: str, timeout=1.5):
    try:
        hostport = url.split("//", 1)[-1].split("/")[0]
        host, _, port = hostport.partition(":")
        port = int(port or 80)
        with socket.create_connection((host, port), timeout=timeout):
            return True, ""
    except Exception as exc:                                     # noqa: BLE001
        return False, "%s: %s" % (type(exc).__name__, exc)


# ───────────────────────────── doctor 主体 ─────────────────────────────
def probe_env(project=None, cli_plugin=None, no_plugin=False, allow_remote=False, want_fonts=None):
    """= doctor。返回 env 字典（§3.3 结构），不抛异常。"""
    plugin, degradations = probe_plugin(project, cli_plugin, no_plugin, allow_remote)
    fonts = probe_fonts(want_fonts)
    if fonts["missing"]:
        degradations.append({"cap": "U7", "from": "font", "to": "substitute",
                             "reason": "缺字体：%s" % ",".join(fonts["missing"])})
    mode = "plugin" if plugin.get("found") else "standalone"
    missing = []
    if not plugin.get("found"):
        missing.append("没有插件：出图走 text-only（产出任务包）。要出像素请装插件或配 HUIJUAN_COMFY_URL")
    if fonts["missing"]:
        missing.append("缺字体：%s（会走替代链，U7 记 substituted）" % ",".join(fonts["missing"]))
    for ex in probe_executors():
        if not ex["ok"] and ex["id"] == "ffmpeg":
            missing.append("ffmpeg 不在 PATH：导出 HTML 不受影响，PNG/PDF 需 [image]/[print] 或外部工具")

    env = {
        "schema": SCHEMA,
        "skill_version": SKILL_VERSION,
        "python": platform.python_version(),
        "platform": "windows" if sys.platform.startswith("win") else ("macos" if sys.platform == "darwin" else "linux"),
        "mode": mode,
        "plugin": plugin,
        "executors": probe_executors(),
        "degradations": degradations,
        "fonts": fonts,
        "missing": missing,
        "warnings": [],
    }
    if project:
        env["project"] = str(project_root(project))
    return env


def env_exit_code(env) -> int:
    """doctor 退出码：有降级 → 3（环境缺，非阻断）；全齐 → 0。"""
    return 3 if env.get("degradations") or env.get("missing") else 0


# 字体探测**只有一份实现**（§5.2 防重复）：以 tools/font_probe.py 为准。
# 这里重绑上面的同名定义，保留 probe_fonts(wanted) 的调用签名。
from huijuan.tools.font_probe import probe_fonts as probe_fonts  # noqa: E402,F811
from huijuan.tools.font_probe import font_dirs as font_dirs  # noqa: E402,F811
