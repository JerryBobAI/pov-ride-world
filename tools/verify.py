#!/usr/bin/env python3
"""
pov-ride-world 冒烟矩阵（单一入口）。

    python3 tools/verify.py            # 全量（~1 分钟）
    python3 tools/verify.py --fast     # 只跑 boot 场景（秒级）

前置：无外部服务——脚本自起随机端口回环静态服务（importmap ./vendor/ 相对
路径需要伺服仓库根；localhost = secure context 才有 navigator.gpu）。
断言口径见 .claude/skills/verify-ride/SKILL.md。
"""
import sys
import threading
import functools
import os
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright

MIME = {
    ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript",
    ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp",
    ".svg": "image/svg+xml", ".json": "application/json", ".webmanifest": "application/manifest+json",
    ".ico": "image/x-icon", ".mp3": "audio/mpeg", ".ogg": "audio/ogg", ".wav": "audio/wav",
    ".mp4": "video/mp4", ".webm": "video/webm", ".wasm": "application/wasm",
    ".glb": "model/gltf-binary", ".hdr": "image/vnd.radiance",
}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def guess_type(self, path):
        ext = os.path.splitext(path)[1].lower()
        return MIME.get(ext, "application/octet-stream")

    def log_message(self, *a):  # 静音访问日志
        pass


def serve():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f" — {detail}" if detail else ""))


def new_page(browser, query):
    """独立 context（LS 隔离）打开 index.html?query；返回 (ctx, page, errors, notfound)。"""
    ctx = browser.new_context(viewport={"width": 960, "height": 600})
    page = ctx.new_page()
    errors, notfound = [], []
    page.on("pageerror", lambda e: errors.append(str(e)[:200]))
    page.on("response", lambda r: notfound.append(r.url)
            if r.status == 404 and "favicon" not in r.url else None)
    q = ("&" if "?" in query else "?")
    base = f"http://127.0.0.1:{srv_port}"
    page.goto(f"{base}/index.html{q if query.startswith('?') else q + query}",
              wait_until="domcontentloaded", timeout=30000)
    return ctx, page, errors, notfound


def wait_ride(page, timeout=30000):
    """等 window.ride 暴露（boot 完成、门页放行后）。"""
    page.wait_for_function("() => window.ride && window.ride._dbg", timeout=timeout)


def real404(notfound):
    return [u for u in notfound if "favicon" not in u]
    # 历史（2026-11-25 已修）：kenney 13 kit 曾有 10 个缺 Textures/colormap.png
    # （GLB 外部贴图引用落空→材质 fallback），当年按根因模式豁免过。修法=从
    # 3d-hub 原包镜像拷 8 个 kit 的原版 colormap（nature/space 的 GLB 零引用
    # 外贴图，不需要）。现在 colormap 404 会照常 FAIL——别再豁免它。


def main():
    fast = "--fast" in sys.argv
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=[
            "--use-angle=metal",        # WebGL/WebGPU 都走硬件渲染；SwiftShader 不可信且吃满 CPU
            "--enable-unsafe-webgpu",   # headless WebGPU 开关（探针 probes/webgpu-headless.mjs 实锤可行）
        ])

        # ── 场景 1：boot 自由骑（WebGPU 主链路）──
        ctx, page, errors, notfound = new_page(browser, "nogate=1")
        try:
            wait_ride(page)
            info = page.evaluate("""async () => {
                const ad = await navigator.gpu?.requestAdapter();
                return { gpu: !!navigator.gpu,
                         adapter: ad ? (ad.info?.vendor + '/' + ad.info?.architecture) : null,
                         backend: window.ride._dbg.renderer
                           ? (window.ride._dbg.renderer.backend?.constructor?.name || 'unknown')
                           : 'no-renderer' };
            }""")
            check("navigator.gpu 存在", info["gpu"])
            check("adapter = apple metal", "apple" in (info["adapter"] or ""), info["adapter"] or "null")
            check("ride._dbg 暴露（boot 完成）", info["backend"] != "no-renderer", info["backend"])
            # 自动骑行推进 + biome 就位
            page.wait_for_timeout(1200)
            st = page.evaluate("() => ({ s: window.ride.s, biome: window.ride.biome })")
            check("camS 推进（自动骑行）", st["s"] > 0, f"s={st['s']:.0f}")
            check("biome 就位", bool(st["biome"]), st["biome"])
            check("无 pageerror", not errors, "; ".join(errors[:2]))
            check("无 404（vendor 链完整）", not real404(notfound), "; ".join(real404(notfound)[:2]))
            # 截帧非纯色（真渲出画）
            shot = page.screenshot()
            px = shot[1000::997][:4000]  # 粗采样亮度通道足够判纯色
            check("截帧非纯色", len(set(px)) > 8, f"distinct={len(set(px))}")
        finally:
            ctx.close()

        if not fast:
            # ── 场景 2：?s= 场景直达（首帧落位，绕跳段竞态）──
            for s_miles, label in ((25000, "段 25"), (47000, "段 47")):
                ctx, page, errors, notfound = new_page(browser, f"nogate=1&s={s_miles}")
                try:
                    wait_ride(page)
                    got = page.evaluate("() => window.ride.biome")
                    check(f"?s={s_miles} 直达 {label}", bool(got), got)
                finally:
                    ctx.close()

            # ── 场景 3：天气/时段强制 ──
            # weatherForce/lightForce 是里程纯函数（evS 求值），设完必须推进
            # 里程触发重求值——直接读 weather.i 读到旧值（i=0）是探针坑不是 bug。
            ctx, page, errors, notfound = new_page(browser, "nogate=1")
            try:
                wait_ride(page)
                page.evaluate("""() => {
                    const r = window.ride;
                    r.setWeather(1); r.setLight(2); r.setS(r.s + 120);
                }""")
                page.wait_for_function(
                    "() => window.ride.weather.i === 1 && window.ride.light.i === 2",
                    timeout=10000)
                w = page.evaluate("() => window.ride.weather.i")
                l = page.evaluate("() => window.ride.light.i")
                check("setWeather(1) 雨 + setLight(2) 月夜生效", w == 1 and l == 2, f"w={w} l={l}")
            finally:
                ctx.close()

            # ── 场景 4：forceWebGL 回落（对照臂：WebGPU 不可用时的降级链路）──
            ctx, page, errors, notfound = new_page(browser, "nogate=1&forceWebGL=1")
            try:
                wait_ride(page)
                page.wait_for_timeout(1200)
                st = page.evaluate("() => ({ s: window.ride.s, biome: window.ride.biome })")
                check("forceWebGL 回落出画", st["s"] > 0 and bool(st["biome"]),
                      f"s={st['s']:.0f} biome={st['biome']}")
                check("回落无 pageerror", not errors, "; ".join(errors[:2]))
            finally:
                ctx.close()

        browser.close()

    fails = [c for c in CHECKS if not c[1]]
    print(f"\n{'VERIFY-PASS' if not fails else 'VERIFY-FAIL'}  ({len(CHECKS) - len(fails)}/{len(CHECKS)})")
    return 1 if fails else 0


srv = serve()
srv_port = srv.server_address[1]
try:
    code = main()
finally:
    srv.shutdown()
sys.exit(code)
