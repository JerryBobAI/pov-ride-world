"""i613 分享带图探针:X 键→intent URL+同帧合成进剪贴板(image/png 真读回)
用法: python3 -I probes/i613_share_clip.py  (需 localhost:8123 服务在)
"""
import time
from playwright.sync_api import sync_playwright

BASE = "http://localhost:8123/index.html"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--enable-unsafe-webgpu",
                                "--autoplay-policy=no-user-gesture-required"])
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin="http://localhost:8123")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    try:
        page.goto(f"{BASE}?s=600&v={int(time.time())}", wait_until="domcontentloaded", timeout=60000)
        page.wait_for_function("window.ride && window.ride._dbg", timeout=60000)
        ver = page.evaluate("window.__PRW_FACTORY_VER")
        print("VER:", ver)
        page.wait_for_timeout(2500)
        page.evaluate("window.open = (u) => { window.__xurl = u; return null; }")
        page.evaluate("navigator.clipboard.writeText('cleared')")
        page.keyboard.press("x")   # 手势内:window.open(intent)+置 shotClipPending
        page.wait_for_timeout(1000)
        xurl = page.evaluate("window.__xurl || ''")
        tip = page.evaluate("document.getElementById('tips').textContent")
        clip = page.evaluate("""(async () => {
          try {
            const items = await navigator.clipboard.read();
            if (!items.length) return { types: [], size: 0 };
            const t = items[0].types;
            if (!t.includes('image/png')) return { types: t, size: 0 };
            const blob = await items[0].getType('image/png');
            return { types: t, size: blob.size };
          } catch (e) { return { err: String(e) }; }
        })()""")
        print(f"X url: {'OK' if 'intent/tweet' in xurl else xurl[:60]}")
        print(f"tips: {tip[:60]}")
        print(f"clipboard: {clip}")
        copied_tip = ('clipboard' in tip.lower()) or ('copied' in tip.lower()) or ('剪贴板' in tip or '复制' in tip)
        ok = ('intent/tweet' in xurl and isinstance(clip, dict)
              and clip.get('size', 0) > 50000 and copied_tip)
        print("I613", "PASS" if (ok and not errs) else "FAIL",
              "| PAGEERR:", errs[:2] if errs else "none")
    finally:
        page.close()
        b.close()
